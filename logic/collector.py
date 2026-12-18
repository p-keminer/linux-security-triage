import os
import pwd
import socket
import sys
import subprocess


import logic.datastructures.commands as c
from logic.datastructures.models import CommandResult, CollectionResult, SystemMetaData


class Collector:
    def __init__(self, verbose=False, sudo=False):
        self.verbose = verbose
        self.sudo = sudo
        self.timeout = 10 if self.sudo else 3

    # central logic

    def get_metadata(self):
        return SystemMetaData(username=pwd.getpwuid(os.getuid()).pw_name,
                              hostname=socket.gethostname(),
                              path=os.getcwd()
        )

    def verbose_choice(self, title, normal, verbose):
        if self.verbose:
            return self.run_collection(title + " VERBOSE", verbose)
        else:
            return self.run_collection(title, normal)

    def sudo_verbose_choice(self, title, normal, verbose, verbose_sudo):
        if self.verbose and self.sudo:
            return self.run_collection(title + " VERBOSE SUDO", verbose_sudo)
        return self.verbose_choice(title, normal, verbose)

    # public interfaces

    def status(self):
        return self.verbose_choice("STATUS", c.STATUS_NORMAL, c.STATUS_VERBOSE)

    def network(self):
        return self.verbose_choice("NETWORKS", c.NETWORK_NORMAL, c.NETWORK_VERBOSE)

    def listeners(self):
        return self.verbose_choice("LISTENERS", c.LISTENERS_NORMAL, c.LISTENERS_VERBOSE)

    def users(self):
        # später beim parsing : loginctl show-session SESSION_ID + loginctl session-status SESSION_ID
        return self.sudo_verbose_choice("USERS", c.USERS_NORMAL, c.USERS_VERBOSE, c.USERS_VERBOSE_SUDO)

    def processes(self):
        return self.verbose_choice("PROCESSES", c.PROCESSES_NORMAL, c.PROCESSES_VERBOSE)

    def services(self):
        return self.verbose_choice("SERVICES", c.SERVICES_NORMAL, c.SERVICES_VERBOSE)

    def scheduled(self):
        return self.verbose_choice("SCHEDULED", c.SCHEDULED_NORMAL, c.SCHEDULED_VERBOSE)

    def security(self):
        return self.sudo_verbose_choice("SECURITY", c.SECURITY_NORMAL, c.SECURITY_VERBOSE, c.SECURITY_VERBOSE_SUDO)

    def packages(self):
        return self.verbose_choice("PACKAGES", c.PACKAGES_NORMAL, c.PACKAGES_VERBOSE)

    def logs(self):
        # später nurnoch anzahl der logs ausgeben und sortiert + output in seperate dateien
        return self.sudo_verbose_choice("LOGS", c.LOGS_NORMAL, c.LOGS_VERBOSE, c.LOGS_VERBOSE_SUDO)

    def allopts(self):
        out = [
            self.status(),
            self.network(),
            self.listeners(),
            self.users(),
            self.processes(),
            self.services(),
            self.scheduled(),
            self.security(),
            self.packages(),
            self.logs()
        ]
        return out

    def run_collection(self, head, commands):

        if not (isinstance(commands, list) and all(isinstance(command, list) for command in commands)):
            sys.exit("Expected commands in the form: [[...], [...], ...]")

        collection = CollectionResult(title=head)
        for command in commands:
            collection.results.append(self.execute_command(command))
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

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=False,
                timeout=self.get_timeout(command)
            )
        except FileNotFoundError as e:
            return CommandResult(command=command,
                                 timeout=self.timeout,
                                 error=str(e)
            )
        except subprocess.TimeoutExpired as e:
            return CommandResult(command=command,
                                 timeout=self.timeout,
                                 error="Timeout",
                                 stdout=e.stdout.decode("utf-8", errors="replace") if e.stdout else "",
                                 stderr=e.stderr.decode("utf-8", errors="replace") if e.stderr else ""
            )
        else:
            return CommandResult(command=command,
                                 timeout=self.timeout,
                                 returncode=result.returncode,
                                 stdout=result.stdout,
                                 stderr=result.stderr
            )