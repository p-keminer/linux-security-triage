import argparse
import sys
import subprocess
from datetime import datetime

from logic import collector
from logic.datastructures.commands import CATEGORIES
from logic.datastructures.models import ReportResult
from logic.collector import Collector
from output.output import output



class Controller:
    def __init__(self):
        self.args = None
        self.categories = CATEGORIES


        self.init()
        self.check_args()
        self.check_sudo()
        self.collector = Collector(self.args.verbose, self.args.sudo)

    def init(self):
        parser = argparse.ArgumentParser(description="Collect Linux system, network, security, and diagnostic information.",
                                         formatter_class=argparse.RawTextHelpFormatter)

        parser.add_argument("--status", "-s", action="store_true",
                            help="Show general system information")
        parser.add_argument("--network", "-n", action="store_true",
                            help="Show network and interface information")
        parser.add_argument("--listeners", "-l", action="store_true",
                            help="Show listening sockets and active connections")
        parser.add_argument("--users", "-u", action="store_true",
                            help="Show user, login, and session information")
        parser.add_argument("--processes", "-p", action="store_true",
                            help="Show running process information")
        parser.add_argument("--services", "-sv", action="store_true",
                            help="Show system service information")
        parser.add_argument("--scheduled", "-sd", action="store_true",
                            help="Show scheduled tasks, timers, and cron jobs")
        parser.add_argument("--security", "-sc", action="store_true",
                            help="Show security-related system information")
        parser.add_argument("--packages", "-pk", action="store_true",
                            help="Show package and update information")
        parser.add_argument("--logs", "-lg", action="store_true",
                            help="Show system and security logs")
        parser.add_argument("--all", "-a", action="store_true",
                            help="Run all available triage checks")
        parser.add_argument("--sudo", "-su", action="store_true",
                            help="Enable privileged checks that require sudo")
        parser.add_argument("--verbose", "-v", action="store_true",
                            help="Collect additional detailed information")
        parser.add_argument("--output",
                            help="Write the collected report to a file")

        self.args = parser.parse_args()

    def check_args(self):

        flags = [ getattr(self.args, categorie) for categorie in self.categories ]

        if self.args.all and any(flags):
            sys.exit("Use --all or individual information flags, not both.")
        if not (self.args.all or any(flags)):
            sys.exit("Choose at least one information flag.")
        if self.args.sudo and not ((self.args.users and self.args.verbose)
                              or (self.args.all and self.args.verbose)
                              or (self.args.security and self.args.verbose)
                              or (self.args.logs and self.args.verbose)):
            sys.exit("--sudo is only supported with verbose user, security, log, or --all checks.")

    def check_sudo(self):
        if self.args.sudo:
            if input("Allow triage to request sudo privileges? [YES/NO] ") != "YES":
                sys.exit("Sudo privileges were not granted.")
            else:
                subprocess.run(["sudo", "-v"], check=True)

    def get_timestamp(self):
        return datetime.now().astimezone().isoformat(timespec="seconds")

    def check_output(self, collections):
        if self.args.output:
            output(*collections, dateiname=self.args.output)




    def run_collector(self):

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


