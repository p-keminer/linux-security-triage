import argparse
import sys
import subprocess
import logging
from datetime import datetime

from helper.controller_helper import evaluate_exitcode
from helper.controller_helper import evaluate_parsing, evaluate_collection
from datastructures.enums import Categories, OutputType, ExitCode

from datastructures.models import ReportResult
from logic.formatter_controller import FormatterController

from logic.collector import Collector
from parser.parser import TriageParser


class Controller:
    def __init__(self):
        self.args = None
        self.categories = Categories


        self.init()
        self.check_args()
        self.check_sudo()
        self.collector = Collector(self.args.verbose, self.args.sudo)
        self.logger = logging.getLogger(__name__)
        self.formatter = FormatterController()
        self.parser = TriageParser(None)


    def init(self):
        parser = argparse.ArgumentParser(description="Collect Linux system, network, security, and diagnostic information.",
                                         formatter_class=argparse.RawTextHelpFormatter)

        parser.add_argument(
            "--status", "-s", action="store_true",
            help="Show general system information"
        )
        parser.add_argument(
            "--network", "-n", action="store_true",
            help="Show network and interface information"
        )
        parser.add_argument(
            "--listeners", "-l", action="store_true",
            help="Show listening sockets and active connections"
        )
        parser.add_argument(
            "--users", "-u", action="store_true",
            help="Show user, login, and session information"
        )
        parser.add_argument(
            "--processes", "-p", action="store_true",
             help="Show running process information"
        )
        parser.add_argument(
            "--services", "-sv", action="store_true",
            help="Show system service information"
        )
        parser.add_argument(
            "--scheduled", "-sd", action="store_true",
            help="Show scheduled tasks, timers, and cron jobs"
        )
        parser.add_argument(
            "--security", "-sc", action="store_true",
            help="Show security-related system information"
        )
        parser.add_argument(
            "--packages", "-pk", action="store_true",
            help="Show package and update information"
        )
        parser.add_argument(
            "--logs", "-lg", action="store_true",
            help="Show system and security logs"
        )
        parser.add_argument(
            "--all", "-a", action="store_true",
            help="Run all available triage checks"
        )
        parser.add_argument(
            "--sudo", "-su", action="store_true",
            help="Enable privileged checks that require sudo"
        )
        parser.add_argument(
            "--verbose", "-v", action="store_true",
            help="Collect additional detailed information"
        )
        parser.add_argument(
            "--formatter", "-o",
            choices=list(OutputType),
            type=OutputType,
            nargs="+",
            default=[],
            metavar="OPTION",
            help="Display selected reports in the terminal \nOPTIONS: json, raw-txt, raw-structured"
        )
        parser.add_argument(
            "--export", "-e",
            choices=list(OutputType),
            type=OutputType,
            nargs="+",
            default=[],
            metavar="OPTION",
            help="Export selected reports to files \nOPTIONS: json, raw-txt, raw-structured"
        )

        self.args = parser.parse_args()

    def check_args(self):

        flags = [getattr(self.args, categorie) for categorie in self.categories]

        if self.args.all and any(flags):
            sys.exit("Use --all or individual information flags, not both.")
        if not (self.args.all or any(flags)):
            sys.exit("Choose at least one information flag.")
        if self.args.sudo and not ((self.args.users and self.args.verbose)
                              or (self.args.all and self.args.verbose)
                              or (self.args.security and self.args.verbose)
                              or (self.args.logs and self.args.verbose)):
            sys.exit("--sudo is only supported with verbose user, security, log, or --all checks.")

    def check_sudo(self) -> None :
            if not self.args.sudo:
                return

            try:
                if input("Allow triage to request sudo privileges? [YES/NO] ") == "YES":
                    subprocess.run(["sudo", "-v"], check=True)
                    return

                message = "Sudo privileges were not granted"
            except EOFError as e:
                message = "Cannot confirm sudo privileges, standard input is closed"
                self.logger.debug(f"Error: {e}\nCannot confirm sudo privileges, standard input is closed")
            except FileNotFoundError as e:
                message = "Sudo executable was not found"
                self.logger.debug(f"Error: {e}\nSudo executable was not found")
            except subprocess.CalledProcessError as e:
                message = "Could not validate sudo privileges"
                self.logger.debug(f"Error: {e}\nCould not validate sudo privileges")

            print(message, file=sys.stderr)
            sys.exit(ExitCode.FAILED.value)

    def get_timestamp(self) -> str:
        return datetime.now().astimezone().isoformat(timespec="microseconds")


    def run_collector(self) -> ReportResult:

        result = ReportResult(timestamp=self.get_timestamp(),
                            metadata=self.collector.get_metadata())

        self.collector.executed_commands.clear()
        if self.args.all:
            result.raw = self.collector.collect_all()
            result.structured = self.collector.collect_all("structured")
            return result

        for category in self.categories:
            if getattr(self.args, category):
                result.raw.append(self.collector.collect(category))
                result.structured.append(self.collector.collect(category, "structured"))
        return result


    def run(self) -> int:
        exitcodes = []
        result = self.run_collector()
        exitcodes.append(evaluate_collection(result))

        self.parser.set_result(result)

        parsed_result = self.parser.parse()
        exitcodes.append(evaluate_parsing(parsed_result))

        self.formatter.init(result, parsed_result, self.args.output, self.args.export)

        exitcodes.append(self.formatter.format())

        return evaluate_exitcode(exitcodes)

