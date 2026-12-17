import argparse
import sys
import subprocess

def init():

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
    
    args = parser.parse_args()
    return args

def check_args(args):

    flags=[
        args.network,
        args.listeners,
        args.users,
        args.status,
        args.processes,
        args.services,
        args.scheduled,
        args.security,
        args.packages,
        args.logs
    ]
    
    if args.all and any(flags):
        sys.exit("Use --all or individual information flags, not both.")
    if not (args.all or any(flags)):
        sys.exit("Choose at least one information flag.")
    if args.sudo and not ((args.users and args.verbose)
                          or (args.all and args.verbose)
                          or (args.security and args.verbose)
                          or (args.logs and args.verbose)):
        sys.exit("--sudo is only supported with verbose user, security, log, or --all checks.")

def check_sudo(sudo):
    if sudo:
        if (input("Allow triage to request sudo privileges? [YES/NO] ") != "YES"):
            sys.exit("Sudo privileges were not granted.")
        else:
            subprocess.run(["sudo", "-v"], check=True)
        