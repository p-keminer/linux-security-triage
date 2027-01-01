import argparse
import logging
import os
import subprocess
import sys
from datetime import datetime

from linux_security_triage.config import Config
from linux_security_triage.datastructures.commands import TRUSTED_PATH
from linux_security_triage.datastructures.enums import (
    Categories,
    ConfigStatus,
    ExitCode,
    OutputType,
    ProcessingStatus,
)
from linux_security_triage.datastructures.models import (
    ConfigResult,
    ReportResult,
)
from linux_security_triage.formatter.formatter_controller import (
    FormatterController,
)
from linux_security_triage.helper.controller_helper import (
    change_path,
    evaluate_collection,
    evaluate_exitcode,
    evaluate_parsing,
    evaluate_statuses,
    resolve_executable,
)
from linux_security_triage.logic.collector import Collector
from linux_security_triage.parser.parser import TriageParser


class Controller:
    def __init__(self) -> None:
        self.timestamp = self.get_timestamp()
        self.configuration = Config(self.timestamp)

        self.args: argparse.Namespace | None = None
        self.categories = Categories
        self.logger = logging.getLogger(__name__)

        self.collector = Collector()
        self.init()
        self.formatter = FormatterController()
        self.parser = TriageParser()

    def init(self) -> None:
        parser = argparse.ArgumentParser(
            description="Collect Linux system, network, security, and diagnostic information.",
            formatter_class=argparse.RawTextHelpFormatter,
            prog="triage",
        )

        parser.add_argument(
            "--status",
            "-s",
            action="store_true",
            help="Show general system information",
        )
        parser.add_argument(
            "--network",
            "-n",
            action="store_true",
            help="Show network and interface information",
        )
        parser.add_argument(
            "--listeners",
            "-l",
            action="store_true",
            help="Show listening sockets and active connections",
        )
        parser.add_argument(
            "--users",
            "-u",
            action="store_true",
            help="Show user, login, and session information",
        )
        parser.add_argument(
            "--processes",
            "-p",
            action="store_true",
            help="Show running process information",
        )
        parser.add_argument(
            "--services",
            "-sv",
            action="store_true",
            help="Show system service information",
        )
        parser.add_argument(
            "--scheduled",
            "-sd",
            action="store_true",
            help="Show scheduled tasks, timers, and cron jobs",
        )
        parser.add_argument(
            "--security",
            "-sc",
            action="store_true",
            help="Show security-related system information",
        )
        parser.add_argument(
            "--packages",
            "-pk",
            action="store_true",
            help="Show package and update information",
        )
        parser.add_argument(
            "--logs",
            "-lg",
            action="store_true",
            help="Show system and security logs",
        )
        parser.add_argument(
            "--all",
            "-a",
            action="store_true",
            help="Run all available triage checks",
        )
        parser.add_argument(
            "--sudo",
            "-su",
            action="store_true",
            help="Enable privileged checks that require sudo",
        )
        parser.add_argument(
            "--verbose",
            "-v",
            action="store_true",
            help="Collect additional detailed information",
        )
        parser.add_argument(
            "--config",
            "-cc",
            action="store_true",
            help="Validate configuration file and display configuration",
        )
        parser.add_argument(
            "--output",
            "-o",
            choices=list(OutputType),
            type=OutputType,
            nargs="+",
            default=[],
            metavar="OPTION",
            help="Display selected reports in the terminal \nOPTIONS: json, raw-txt, raw-structured",
        )
        parser.add_argument(
            "--export",
            "-e",
            choices=list(OutputType),
            type=OutputType,
            nargs="+",
            default=[],
            metavar="OPTION",
            help="Export selected reports to files \nOPTIONS: json, raw-txt, raw-structured",
        )

        self.args = parser.parse_args()
        self.check_args()
        self.check_sudo()

    def check_args(self) -> None:

        categorie_flags = [
            getattr(self.args, categorie) for categorie in self.categories
        ]
        other_flags_excluded_config = [
            *categorie_flags,
            self.args.all,
            self.args.export,
            self.args.output,
            self.args.verbose,
            self.args.sudo,
        ]

        if self.args.config and any(other_flags_excluded_config):
            print("Use --config alone, without other flags.", file=sys.stderr)
            sys.exit(ExitCode.INVALID_ARGUMENTS)
        if self.args.all and any(categorie_flags):
            print(
                "Use --all or individual information flags, not both.",
                file=sys.stderr,
            )
            sys.exit(ExitCode.INVALID_ARGUMENTS)
        if not (self.args.all or any(categorie_flags) or self.args.config):
            print("Choose at least one information flag.", file=sys.stderr)
            sys.exit(ExitCode.INVALID_ARGUMENTS)
        if self.args.sudo and not (
            (self.args.users and self.args.verbose)
            or (self.args.all and self.args.verbose)
            or (self.args.security and self.args.verbose)
            or (self.args.logs and self.args.verbose)
            or (self.args.listeners and self.args.verbose)
            or (
                self.args.packages
                and self.args.verbose
                and self.collector.metadata.os_id == "rocky"
            )
        ):
            print(
                "--sudo is only supported with verbose user, security, log, listener, Rocky package, or --all checks.",
                file=sys.stderr,
            )
            sys.exit(ExitCode.INVALID_ARGUMENTS)

    def check_sudo(self) -> None:
        if not self.args.sudo:
            return

        try:
            print(
                "Allow triage to request sudo privileges? [YES/NO] ",
                file=sys.stderr,
                end="",
                flush=True,
            )
            env = os.environ.copy()
            env["PATH"] = TRUSTED_PATH
            if input() == "YES":
                subprocess.run(  # noqa: S603
                    resolve_executable(["sudo", "-v"]),
                    check=True,
                    env=change_path(os.environ.copy()),
                )
                return

            message = "Sudo privileges were not granted"
        except EOFError as e:
            message = (
                "Cannot confirm sudo privileges, standard input is closed"
            )
            self.logger.debug(
                f"Error: {e}\nCannot confirm sudo privileges, standard input is closed"
            )
        except FileNotFoundError as e:
            message = "Sudo executable was not found"
            self.logger.debug(f"Error: {e}\nSudo executable was not found")
        except subprocess.CalledProcessError as e:
            message = "Could not validate sudo privileges"
            self.logger.debug(
                f"Error: {e}\nCould not validate sudo privileges"
            )

        print(message, file=sys.stderr)
        sys.exit(ExitCode.FAILED.value)

    def check_config(self, config_results: ConfigResult) -> None:

        if (
            status := evaluate_statuses(
                config_results.statuses, ConfigStatus.SUCCESS
            )
        ) != ProcessingStatus.SUCCESS:
            print(f"Configuration: {status.value}")
            if config_results.missing:
                print(
                    f"\n\nMissing required directory entries: {', '.join(sorted(config_results.missing))}"
                )
            return
        print(f"Configuration: {status.value}\n\nConfigured directories:\n")
        for name, entry in config_results.paths.items():
            print(f"  {name:<12}:  {entry}")

    def get_timestamp(self) -> str:
        return datetime.now().astimezone().isoformat(timespec="microseconds")

    def run_collector(self) -> ReportResult:

        result = ReportResult(
            timestamp=self.timestamp, metadata=self.collector.metadata
        )

        self.collector.executed_commands.clear()
        if self.args.all:
            result.raw = self.collector.collect_all()
            result.structured = self.collector.collect_all("structured")
            return result

        for category in self.categories:
            if getattr(self.args, category):
                result.raw.append(self.collector.collect(category))
                result.structured.append(
                    self.collector.collect(category, "structured")
                )
        return result

    def check_continuation(self, config_results: ConfigResult) -> int | None:
        status = evaluate_statuses(
            config_results.statuses, ConfigStatus.SUCCESS
        )

        if self.args.config:
            self.check_config(config_results)
            return evaluate_exitcode([status])

        if status != ProcessingStatus.SUCCESS:
            print(
                "Configuration failed. Use --config for details.",
                file=sys.stderr,
            )
            return evaluate_exitcode([status])

        return None

    def run(self) -> int:
        exitcodes = []

        #  CONFIGURATION CHECK

        config_results = self.configuration.config()
        if (exitcode := self.check_continuation(config_results)) is not None:
            return exitcode

        # CONFIGURATE LOGS

        self.configuration.config_logs(config_results.paths["logs"])
        exitcodes.append(
            evaluate_statuses(config_results.statuses, ConfigStatus.SUCCESS)
        )

        # COLLECTOR

        self.collector.init(self.args.verbose, self.args.sudo)
        collector_result = self.run_collector()
        exitcodes.append(evaluate_collection(collector_result))

        # PARSER

        self.parser.set_result(collector_result)
        parsed_result = self.parser.parse()
        exitcodes.append(evaluate_parsing(parsed_result))

        # FORMATTER

        self.formatter.init(
            collector_result,
            parsed_result,
            self.args.output,
            self.args.export,
            config_results.paths["reports"],
        )
        exitcodes.append(self.formatter.format())

        # EVALUATION

        return evaluate_exitcode(exitcodes)
