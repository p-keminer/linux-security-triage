import logging
import os
import pwd
import socket
import subprocess
import sys

from linux_security_triage.datastructures.bytes import (
    CRON_SUCCESS,
    DENIED,
    UNAVAILABLE,
)
from linux_security_triage.datastructures.commands import CURRENT_USER_CRON
from linux_security_triage.datastructures.dictionaries import COMMANDS
from linux_security_triage.datastructures.enums import Categories
from linux_security_triage.datastructures.models import (
    CollectionResult,
    CommandResult,
    CommandStatus,
    SystemMetaData,
)
from linux_security_triage.helper.controller_helper import (
    change_path,
    resolve_executable,
)


class Collector:
    def __init__(self) -> None:
        self.verbose: bool | None = None
        self.sudo: bool | None = None
        self.timeout = 3
        self.env: dict[str, str] | None = None
        self.logger = logging.getLogger(__name__)
        self.executed_commands: dict[tuple[str, ...], CommandResult] = {}

    # central logic

    def init(self, verbose: bool, sudo: bool) -> None:
        self.verbose = verbose
        self.sudo = sudo
        self.env = self.set_environment()

    def collect(
        self, category: Categories, profile: str = "raw"
    ) -> CollectionResult:

        modes = COMMANDS[profile][category]
        choice = (
            "verbose_sudo"
            if self.verbose and self.sudo
            else "verbose"
            if self.verbose
            else "normal"
        )

        return (
            self.run_collection(
                category.upper() + " " + choice.upper().replace("_", " "),
                modes[choice],
                category,
            )
            if choice in modes
            else self.run_collection(
                category.upper() + " VERBOSE", modes["verbose"], category
            )
        )

    def collect_all(self, profile: str = "raw") -> list[CollectionResult]:
        return [self.collect(category, profile) for category in Categories]

    def get_metadata(self) -> SystemMetaData:
        return SystemMetaData(
            username=pwd.getpwuid(os.getuid()).pw_name,
            hostname=socket.gethostname(),
            path=os.getcwd(),
        )

    def log_command_error(self, result: CommandResult) -> None:
        if result.status == CommandStatus.SUCCESS: return  # fmt: skip
        self.logger.debug(
            f"Command: {result.command} failed, continued\n"
            f"Status: {result.status.value}\n"
            f"Code: {result.returncode}\n"
            f"stderr: {result.stderr.decode('utf-8', errors='replace')}\n"
            f"Error: {result.error}"
        )

    def safe_results(
        self, command: list[str], collection: CollectionResult
    ) -> None:
        result = self.execute_command(command)
        self.log_command_error(result)
        collection.results.append(result)
        self.executed_commands.update({tuple(command): result})

    def check_executed(self, command: list[str]) -> CommandResult | None:
        return self.executed_commands.get(tuple(command), None)

    def run_collection(
        self, head: str, commands: list[list[str]], category: Categories
    ) -> CollectionResult:

        if not (
            isinstance(commands, list)
            and all(isinstance(command, list) for command in commands)
        ):
            sys.exit("Expected commands in the form: [[...], [...], ...]")

        collection = CollectionResult(title=head, category=category)
        for command in commands:
            check = self.check_executed(command)
            collection.results.append(
                check
            ) if check is not None else self.safe_results(command, collection)
        return collection

    def get_timeout(self, command: list[str]) -> int:  # noqa: PLR0911
        tool = command[1] if command[0] == "sudo" else command[0]
        # fmt: off
        if tool == "find": return 60
        if tool == "getcap" and "-r" in command: return 30
        if tool == "systemd-analyze" and "security" in command: return 30
        if tool == "dpkg" and "-V" in command: return 120
        if tool in ("journalctl","snap"): return 15
        if tool == "lsblk": return 10
        # fmt: on
        return self.timeout

    def get_command_locale(self, environment: dict[str, str]) -> str:
        try:
            result = subprocess.run(  # noqa: S603
                resolve_executable(["locale", "-a"]),
                capture_output=True,
                check=False,
                timeout=self.timeout,
                env={**environment, "LC_ALL": "C"},
            )
        except (OSError, subprocess.TimeoutExpired):
            return "C"

        locales = result.stdout.lower().replace(b"-", b"").split()
        return (
            "C.UTF-8"
            if result.returncode == 0 and b"c.utf8" in locales
            else "C"
        )

    def set_environment(self) -> dict[str, str]:
        return self.try_to_set_global_language(change_path(os.environ.copy()))

    def try_to_set_global_language(
        self, environment: dict[str, str]
    ) -> dict[str, str]:
        environment["LC_ALL"] = environment["LANG"] = self.get_command_locale(
            environment
        )
        environment.pop("LANGUAGE", None)
        # sudo applies its environment policy to the inherited locale.
        return environment

    def check_cron_succes(self, result: subprocess.CompletedProcess) -> bool:
        return (
            result.returncode == 1
            and not result.stdout.strip()
            and CRON_SUCCESS in result.stderr
        )

    def get_command_status(
        self, result: subprocess.CompletedProcess, command: list[str]
    ) -> CommandStatus:
        # fmt: off
        if result.returncode == 0: return CommandStatus.SUCCESS
        if command == CURRENT_USER_CRON and self.check_cron_succes(result): return CommandStatus.SUCCESS
        # fmt: on
        stderr = result.stderr.lower()
        # fmt: off
        if any(message in stderr for message in DENIED): return CommandStatus.DENIED
        if any(message in stderr for message in UNAVAILABLE): return CommandStatus.UNAVAILABLE
        # fmt: on
        return CommandStatus.FAILED

    def execute_command(self, command: list[str]) -> CommandResult:
        execution_command = (
            ["sudo", "-n", *command[1:]] if command[0] == "sudo" else command
        )
        timeout = self.get_timeout(command)
        try:
            result = subprocess.run(  # noqa: S603
                resolve_executable(execution_command),
                capture_output=True,
                check=False,
                timeout=timeout,
                env=self.env,
            )
        except FileNotFoundError as e:
            return CommandResult(
                command=command,
                timeout=timeout,
                error=str(e),
                status=CommandStatus.UNAVAILABLE,
            )
        except PermissionError as e:
            return CommandResult(
                command=command,
                timeout=timeout,
                error=str(e),
                status=CommandStatus.DENIED,
            )
        except OSError as e:
            return CommandResult(
                command=command,
                timeout=timeout,
                error=str(e),
                status=CommandStatus.FAILED,
            )
        except subprocess.TimeoutExpired as e:
            return CommandResult(
                command=command,
                timeout=timeout,
                error=str(e),
                stdout=e.stdout or b"",
                stderr=e.stderr or b"",
                status=CommandStatus.TIMEOUT,
            )
        else:
            return CommandResult(
                command=command,
                timeout=timeout,
                returncode=result.returncode,
                stdout=result.stdout,
                stderr=result.stderr,
                status=self.get_command_status(result, command),
            )
