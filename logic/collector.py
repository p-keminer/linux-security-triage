import os
import pwd
import socket
import sys
import subprocess


from logic.datastructures.commands import COMMANDS, CATEGORIES
from logic.datastructures.models import CommandResult, CollectionResult, SystemMetaData


class Collector:
    def __init__(self, verbose=False, sudo=False):
        self.verbose = verbose
        self.sudo = sudo
        self.timeout = 10 if self.sudo else 3
        self.executed_commands: dict[tuple[str, ...], CommandResult] = {}

    # central logic

    def collect(self, category, profile="raw"):

        modes = COMMANDS[profile][category]
        choice = (
            "verbose_sudo" if self.verbose and self.sudo
            else "verbose" if self.verbose
            else "normal"
        )

        return (
            self.run_collection(category.upper() + " " + choice.upper().replace("_", " "), modes[choice])
            if choice in modes else
            self.run_collection(category.upper() + " VERBOSE", modes["verbose"])
        )

    def collect_all(self, profile="raw"):
        return [self.collect(category, profile) for category in CATEGORIES]

    def get_metadata(self):
        return SystemMetaData(username=pwd.getpwuid(os.getuid()).pw_name,
                              hostname=socket.gethostname(),
                              path=os.getcwd()
        )

    def safe_results(self, command, collection):
        result = self.execute_command(command)
        collection.results.append(result)
        self.executed_commands.update({tuple(command): result})

    def check_executed(self, command) -> CommandResult | None :
        return self.executed_commands.get(tuple(command), None)

    def run_collection(self, head, commands):

        if not (isinstance(commands, list) and all(isinstance(command, list) for command in commands)):
            sys.exit("Expected commands in the form: [[...], [...], ...]")

        collection = CollectionResult(title=head)
        for command in commands:
            check = self.check_executed(command)
            collection.results.append(check) if check is not None else self.safe_results(command, collection)
        return collection

    def get_timeout(self, command):
        tool = command[1] if command[0] == "sudo" else command[0]
        if tool == "find": return 60
        if tool == "getcap" and "-r" in command: return 30
        if tool == "systemd-analyze" and "security" in command: return 30
        if tool == "dpkg" and "-V" in command: return 120
        if tool in ("journalctl","snap"): return 15
        if tool == "lsblk": return 10
        return self.timeout

    def execute_command(self, command):
        timeout = self.get_timeout(command)
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                check=False,
                timeout=timeout
            )
        except OSError as e:
            return CommandResult(command=command,
                                 timeout=timeout,
                                 error=str(e)
            )
        except subprocess.TimeoutExpired as e:
            return CommandResult(command=command,
                                 timeout=timeout,
                                 error="Timeout",
                                 stdout=e.stdout or b"",
                                 stderr=e.stderr or b""
            )
        else:
            return CommandResult(command=command,
                                 timeout=timeout,
                                 returncode=result.returncode,
                                 stdout=result.stdout,
                                 stderr=result.stderr
            )


