import logging
import os
import platform
import pwd
import re
import socket
import subprocess
import sys
from pathlib import Path

from linux_security_triage.datastructures.bytes import (
    CRON_SUCCESS,
    DENIED,
    UNAVAILABLE,
)
from linux_security_triage.datastructures.commands import (
    AUTHENTICATION_JOURNAL_RAW,
    AUTHENTICATION_JOURNAL_STRUCTURED,
    CURRENT_USER_CRON,
    DNF_UPDATES_AVAILABLE,
    FAILED_LOGIN_JOURNAL_RAW,
    FAILED_LOGIN_JOURNAL_STRUCTURED,
    SSH_UNIT_PROBE,
)
from linux_security_triage.datastructures.dictionaries import COMMANDS
from linux_security_triage.datastructures.enums import (
    Categories,
    CommandReason,
)
from linux_security_triage.datastructures.models import (
    CollectionResult,
    CommandResult,
    CommandStatus,
    SystemMetaData,
)
from linux_security_triage.helper.controller_helper import (
    change_path,
    get_full_path,
    resolve_executable,
)
from linux_security_triage.helper.parser_helper import (
    RPM_VERIFICATION_ROW,
    remove_sudo,
    rpm_verification_lines,
)

AUTH_LOG_PATHS = ("/var/log/auth.log", "/var/log/secure")
FIREWALLD_NOT_RUNNING = 252
FIREWALLD_NOT_AUTHORIZED = 253


class Collector:
    def __init__(self) -> None:
        self.verbose: bool | None = None
        self.sudo: bool | None = None
        self.timeout = 3
        self.env: dict[str, str] | None = None
        self.logger = logging.getLogger(__name__)
        self.executed_commands: dict[tuple[str, ...], CommandResult] = {}
        self.metadata = self.get_metadata()

    # central logic

    def init(self, verbose: bool, sudo: bool) -> None:
        self.verbose = verbose
        self.sudo = sudo
        self.env = self.set_environment()

    def collect(
        self, category: Categories, profile: str = "raw"
    ) -> CollectionResult:
        category_key = category.value
        if category == Categories.PACKAGES and self.metadata.os_id == "rocky":
            category_key = "packages_rocky"

        modes = COMMANDS[profile][category_key]
        choice = (
            "verbose_sudo"
            if self.verbose and self.sudo
            else "verbose"
            if self.verbose
            else "normal"
        )

        if choice not in modes:
            choice = "verbose"
        commands = [
            self.select_command(command, profile) for command in modes[choice]
        ]
        return self.run_collection(
            category.upper() + " " + choice.upper().replace("_", " "),
            commands,
            category,
        )

    def get_ssh_unit(self) -> str:
        probe = self.check_executed(SSH_UNIT_PROBE)
        if probe is None:
            probe = self.execute_command(SSH_UNIT_PROBE)
            self.log_command_error(probe)
            self.executed_commands[tuple(SSH_UNIT_PROBE)] = probe

        units = []
        if probe.status == CommandStatus.SUCCESS:
            for entry in (
                probe.stdout.decode("utf-8", errors="replace")
                .strip()
                .split("\n\n")
            ):
                fields = dict(
                    line.split("=", 1)
                    for line in entry.splitlines()
                    if "=" in line
                )
                if (
                    fields.get("Id") in ("ssh.service", "sshd.service")
                    and fields.get("LoadState") == "loaded"
                ):
                    units.append(fields)
        if units:
            return max(
                units, key=lambda unit: unit.get("ActiveState") == "active"
            )["Id"]
        return (
            "sshd.service"
            if self.metadata.os_id == "rocky"
            or "rhel" in self.metadata.os_id_like
            else "ssh.service"
        )

    def get_auth_log_path(self) -> str | None:
        paths = AUTH_LOG_PATHS
        if (
            self.metadata.os_id == "rocky"
            or "rhel" in self.metadata.os_id_like
        ):
            paths = paths[::-1]
        for path in paths:
            try:
                if Path(path).is_file():
                    return path
            except OSError:
                # Read inaccessible candidates with the selected privilege and report failures.
                return path
        return None

    def select_command(self, command: list[str], profile: str) -> list[str]:
        argv = remove_sudo(command)
        prefix = command[: len(command) - len(argv)]
        if argv[0] in ("systemctl", "journalctl") and "ssh.service" in argv:
            unit = self.get_ssh_unit()
            return [
                unit if argument == "ssh.service" else argument
                for argument in command
            ]
        if argv == ["cat", "/var/log/auth.log"]:
            path = self.get_auth_log_path()
            source = (
                ["cat", path]
                if path
                else AUTHENTICATION_JOURNAL_RAW
                if profile == "raw"
                else AUTHENTICATION_JOURNAL_STRUCTURED
            )
            return [*prefix, *source]
        if (
            argv == ["lastlog"]
            and not get_full_path("lastlog")
            and get_full_path("lastlog2")
        ):
            return [*prefix, "lastlog2"]
        if argv[0] == "lastb" and not get_full_path("lastb"):
            return [
                *prefix,
                *(
                    FAILED_LOGIN_JOURNAL_RAW
                    if profile == "raw"
                    else FAILED_LOGIN_JOURNAL_STRUCTURED
                ),
            ]
        if (
            argv[0] == "ufw"
            and not get_full_path("ufw")
            and get_full_path("firewall-cmd")
        ):
            return [*prefix, "firewall-cmd", "--state"]
        return command

    def collect_all(self, profile: str = "raw") -> list[CollectionResult]:
        return [self.collect(category, profile) for category in Categories]

    def get_metadata(self) -> SystemMetaData:
        try:
            os_infos = platform.freedesktop_os_release()
        except (OSError, UnicodeError) as error:
            self.logger.debug(
                "Cannot read distribution metadata from os-release: %s", error
            )
            os_infos = {}
        return SystemMetaData(
            username=pwd.getpwuid(os.getuid()).pw_name,
            hostname=socket.gethostname(),
            path=os.getcwd(),
            os_id=os_infos.get("ID", ""),
            os_id_like=os_infos.get("ID_LIKE", "").split(),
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
        if tool in ("dnf", "rpm"): return 120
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

    def has_expected_nonzero_result(  # noqa: PLR0911
        self, result: subprocess.CompletedProcess[bytes], command: list[str]
    ) -> bool:
        if command == CURRENT_USER_CRON:
            return self.check_cron_succes(result)
        if command[:2] == ["dnf", "check-update"]:
            return result.returncode == DNF_UPDATES_AVAILABLE
        if command[:2] == ["getent", "group"] and command[2:] in (
            ["sudo"],
            ["sudo", "wheel"],
        ):
            # getent returns 2 if any requested group is absent.
            return result.returncode == 2 and not result.stderr.strip()  # noqa: PLR2004
        if command == ["firewall-cmd", "--state"]:
            return (
                result.returncode == FIREWALLD_NOT_RUNNING
                and result.stdout.strip() == b"not running"
            )
        if command in (
            FAILED_LOGIN_JOURNAL_RAW,
            FAILED_LOGIN_JOURNAL_STRUCTURED,
        ):
            # journalctl --grep returns 1 for no matches, even with text boot separators.
            return (
                result.returncode == 1
                and not result.stderr.strip()
                and all(
                    line == b"-- No entries --"
                    or re.fullmatch(rb"-- Boot [a-f0-9]{32} --", line)
                    for line in result.stdout.strip().splitlines()
                    if line.strip()
                )
            )
        if command[:2] == ["dnf", "check"]:
            return (
                result.returncode == 1
                and bool(result.stdout.strip())
                and result.stderr.lower()
                .strip()
                .startswith(b"error: check discovered ")
            )
        if result.returncode != 1 or command[:2] != ["rpm", "-Va"]:
            return False
        stderr_lines = rpm_verification_lines(result.stderr)
        return all(
            RPM_VERIFICATION_ROW.fullmatch(line) for line in stderr_lines
        ) and any(
            RPM_VERIFICATION_ROW.fullmatch(line)
            for line in rpm_verification_lines(result.stdout) + stderr_lines
        )

    def get_command_status(
        self, result: subprocess.CompletedProcess[bytes], command: list[str]
    ) -> CommandStatus:
        argv = remove_sudo(command)
        if result.returncode == 0 or self.has_expected_nonzero_result(
            result, argv
        ):
            return CommandStatus.SUCCESS

        stderr = result.stderr.lower()
        # fmt: off
        if argv[:1] == ["aa-status"] and result.returncode == 4: return CommandStatus.DENIED  # noqa: PLR2004
        if argv[:1] == ["firewall-cmd"] and result.returncode == FIREWALLD_NOT_AUTHORIZED: return CommandStatus.DENIED
        if any(message in stderr for message in DENIED): return CommandStatus.DENIED
        if any(message in stderr for message in UNAVAILABLE): return CommandStatus.UNAVAILABLE
        # fmt: on
        return CommandStatus.FAILED

    def get_command_reason(
        self, command: list[str], status: CommandStatus, stderr: bytes
    ) -> CommandReason | None:
        if status == CommandStatus.DENIED:
            return CommandReason.ACCESS_DENIED
        if status != CommandStatus.UNAVAILABLE:
            return None

        diagnostic = stderr.lower()
        if b"command not found" in diagnostic:
            return CommandReason.MISSING_EXECUTABLE
        if b"no such file or directory" in diagnostic:
            return CommandReason.MISSING_FILE
        if (
            remove_sudo(command)[:1] == ["systemctl"]
            and b"unit " in diagnostic
        ):
            return CommandReason.MISSING_UNIT
        return None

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
                reason=CommandReason.MISSING_EXECUTABLE,
            )
        except PermissionError as e:
            return CommandResult(
                command=command,
                timeout=timeout,
                error=str(e),
                status=CommandStatus.DENIED,
                reason=CommandReason.ACCESS_DENIED,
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
            status = self.get_command_status(result, command)
            return CommandResult(
                command=command,
                timeout=timeout,
                returncode=result.returncode,
                stdout=result.stdout,
                stderr=result.stderr,
                status=status,
                reason=self.get_command_reason(command, status, result.stderr),
            )
