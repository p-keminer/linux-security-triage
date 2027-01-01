import math
import re
from typing import NoReturn

from linux_security_triage.datastructures.commands import SUDO_PERMISSIONS
from linux_security_triage.datastructures.enums import (
    ListenersKey,
    LogsKey,
    NetworkKey,
    PackagesKey,
    ProcessesKey,
    ScheduledKey,
    SecurityKey,
    ServicesKey,
    StatusKey,
    UsersKey,
)

# GENERAL HELPER


def reject_constant(value: str) -> NoReturn:
    raise ValueError(f"Invalid JSON number: {value}")


def parse_float(value: str) -> float:
    converted = float(value)
    if not math.isfinite(converted):
        raise ValueError(f"Non-finite float value: {value}")
    return converted


def erase_inline_comments(line: str) -> str:
    return line.split("#", 1)[0].split(";", 1)[0].strip()


def parse_socket_endpoint(value: str) -> dict:
    address, separator, port = value.rpartition(":")
    if not separator:
        raise ValueError
    return dict(
        address=address.removeprefix("[").removesuffix("]"),
        port=int(port) if port.isdecimal() else port,
    )


def find_date_format(fields: list[str]) -> tuple[int, int]:
    for index, field in enumerate(fields):
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", field):
            return index, 1

        if index + 1 < len(fields):
            date = f"{field} {fields[index + 1]}"
            if re.fullmatch(r"[A-Z][a-z]{2}\s+[0-9]{1,2}", date):
                return index, 2

    raise ValueError("No supported date format found")


def build_who_record(fields: list[str]) -> dict[str, str | int | None]:
    date_index, date_length = find_date_format(fields)
    service_detected = date_index == 3  # noqa: PLR2004
    date_splitted = date_length == 2  # noqa: PLR2004
    record = dict(
        user=fields[0],
        service=fields[date_index - 2] if service_detected else None,
        terminal=fields[date_index - 1],
        login_at=(
            fields[date_index] + " " + fields[date_index + 1]
            if not date_splitted
            else fields[date_index]
            + " "
            + fields[date_index + 1]
            + " "
            + fields[date_index + 2]
        ),
        idle=fields[date_index + 2]
        if not date_splitted
        else fields[date_index + 3],
        pid=int(
            fields[date_index + 3]
            if not date_splitted
            else fields[date_index + 4]
        ),
    )
    source_field = 4 if not date_splitted else 5
    if date_index + source_field < len(fields):
        record["source"] = (
            fields[date_index + source_field]
            .removeprefix("(")
            .removesuffix(")")
        )
    return record


RPM_VERIFICATION_ROW = re.compile(
    r"(?P<flags>missing|[S.?][M.?][5.?][D.?][L.?][U.?][G.?][T.?][P.?])"
    r"\s+(?:(?P<kind>[a-z])\s+)?(?P<path>/.*)"
)


# RPM appends strerror(errno) to failed file lookups in the collector's C locale.
RPM_FILE_ERRORS = {
    "Permission denied": "denied",
    "Operation not permitted": "denied",
    "No such file or directory": "missing",
    "Input/output error": "incomplete",
    "Not a directory": "incomplete",
    "Too many levels of symbolic links": "incomplete",
    "File name too long": "incomplete",
    "Value too large for defined data type": "incomplete",
    "Cannot allocate memory": "incomplete",
    "Stale file handle": "incomplete",
}


def is_dnf_progress(line: str) -> bool:
    return line.startswith(
        ("Last metadata expiration check:", "Waiting for process with pid ")
    ) or bool(re.search(r"\s+[kMGT]?B/s\s+\|.*\d+:\d+$", line))


def rpm_verification_lines(output: bytes) -> list[str]:
    return [
        line.strip()
        for line in output.decode("utf-8", errors="replace").splitlines()
        if line.strip()
    ]


def normalize_dnf_repository(
    fields: dict[str, list[str]],
) -> dict[str, int | str | list[str]]:
    result: dict[str, int | str | list[str]] = {
        key: values[0] if len(values) == 1 else values
        for key, values in fields.items()
    }
    for key in ("pkgs", "available_pkgs", "unique_nevras", "excluded"):
        value = result.get(key)
        if isinstance(value, str) and value.replace(",", "").isdecimal():
            result[key] = int(value.replace(",", ""))
    return result


# PARSER KEYHELPER


def remove_sudo(command: list[str]) -> list[str]:
    return (
        command[1:]
        if (command and command[0] == "sudo" and command != SUDO_PERMISSIONS)
        else command
    )


def get_network_key(command: list[str]) -> NetworkKey | None:
    if not command: return None  # fmt: skip

    tool, *args = command
    if tool == "ip":
        return (
            NetworkKey.INTERFACES
            if "address" in args
            else NetworkKey.IPV4_ROUTES
            if "-4" in args
            else NetworkKey.IPV6_ROUTES
            if "-6" in args
            else NetworkKey.NEIGHBORS
            if "neigh" in args
            else NetworkKey.LINK_STATISTICS
            if "link" in args
            else None
        )
    return NetworkKey.DNS if tool == "cat" else None


def get_status_key(command: list[str]) -> StatusKey | None:
    if not command: return None  # fmt: skip

    tool, *args = command
    if tool == "cat":
        return (
            StatusKey.OS_RELEASE
            if "/etc/os-release" in args
            else StatusKey.UPTIME_LOAD
            if "/proc/uptime" in args
            else None
        )

    return {
        "hostnamectl": StatusKey.HOSTNAME,
        "free": StatusKey.MEMORY,
        "df": StatusKey.DISK_USAGE,
        "lsblk": StatusKey.BLOCK_DEVICES,
        "timedatectl": StatusKey.TIME_SETTINGS,
        "uname": StatusKey.KERNEL,
        "lscpu": StatusKey.CPU,
        "findmnt": StatusKey.MOUNTS,
    }.get(tool)


def get_security_key(command: list[str]) -> SecurityKey | None:
    argv = remove_sudo(command)
    if not argv: return None  # fmt: skip

    tool, *args = argv
    if tool == "find":
        return (
            SecurityKey.SUDOERS_FILES
            if "/etc/sudoers.d" in args
            else SecurityKey.PERMISSION_MATCHES
        )
    return {
        "aa-status": SecurityKey.APPARMOR,
        "getenforce": SecurityKey.SELINUX,
        "getent": SecurityKey.SUDO_GROUP,
        "sysctl": SecurityKey.KERNEL_SETTINGS,
        "stat": SecurityKey.FILE_METADATA,
        "systemctl": SecurityKey.SERVICE_PROPERTIES,
        "lsmod": SecurityKey.KERNEL_MODULES,
        "getcap": SecurityKey.FILE_CAPABILITIES,
        "getfacl": SecurityKey.FILE_ACLS,
        "nft": SecurityKey.NFTABLES,
        "ufw": SecurityKey.UFW,
        "firewall-cmd": SecurityKey.FIREWALLD,
        "sshd": SecurityKey.SSHD,
        "fail2ban-client": SecurityKey.FAIL2BAN,
        "visudo": SecurityKey.SUDOERS_VALIDATION,
    }.get(tool)


def get_users_key(command: list[str]) -> UsersKey | None:
    argv = remove_sudo(command)
    if not argv: return None  # fmt: skip

    tool, *args = argv
    if tool == "getent":
        return UsersKey.GROUPS if "group" in args else UsersKey.ACCOUNTS
    if tool == "loginctl":
        return (
            UsersKey.LOGIND_USERS
            if "list-users" in args
            else UsersKey.LOGIND_SESSIONS
        )
    return {
        "id": UsersKey.IDENTITY,
        "last": UsersKey.LOGIN_HISTORY,
        "lastb": UsersKey.FAILED_LOGIN_HISTORY,
        "who": UsersKey.LOGIN_SESSIONS,
        "w": UsersKey.SESSION_ACTIVITY,
        "lastlog": UsersKey.LAST_LOGIN,
        "lastlog2": UsersKey.LAST_LOGIN,
        "journalctl": UsersKey.FAILED_LOGIN_JOURNAL,
        "passwd": UsersKey.PASSWORD_STATUS,
        "sudo": UsersKey.SUDO_PERMISSIONS,
    }.get(tool)


def get_listeners_key(command: list[str]) -> ListenersKey | None:
    argv = remove_sudo(command)
    if not argv or argv[0] != "ss": return None  # fmt: skip

    return (
        ListenersKey.SOCKET_SUMMARY
        if "-s" in argv
        else ListenersKey.ESTABLISHED_TCP
        if "established" in argv
        else ListenersKey.LISTENERS
    )


def get_packages_key(command: list[str]) -> PackagesKey | None:
    argv = remove_sudo(command)
    if not argv: return None  # fmt: skip

    tool, *args = argv
    if tool == "dnf":
        return {
            "check-update": PackagesKey.UPGRADES,
            "check": PackagesKey.PACKAGE_AUDIT,
            "repolist": PackagesKey.PACKAGE_POLICY,
        }.get(next(iter(args), ""))
    if tool == "rpm":
        return (
            PackagesKey.PACKAGE_VERIFICATION
            if "-Va" in args
            else PackagesKey.INSTALLED_PACKAGES
            if "-qa" in args and "--queryformat" in args
            else None
        )
    if tool == "dpkg":
        return (
            PackagesKey.PACKAGE_AUDIT
            if "--audit" in args
            else PackagesKey.PACKAGE_VERIFICATION
        )
    return {
        "apt": PackagesKey.UPGRADES,
        "apt-cache": PackagesKey.PACKAGE_POLICY,
        "dpkg-query": PackagesKey.INSTALLED_PACKAGES,
        "snap": PackagesKey.SNAPS,
        "systemctl": PackagesKey.AUTOMATIC_UPDATES,
    }.get(tool)


def get_scheduled_key(command: list[str]) -> ScheduledKey | None:
    if not command: return None  # fmt: skip

    tool, *args = command
    if tool == "systemctl":
        return (
            ScheduledKey.TIMERS
            if "list-timers" in args
            else ScheduledKey.TIMER_UNIT_FILES
        )
    if tool == "run-parts":
        return {
            "/etc/cron.hourly": ScheduledKey.CRON_HOURLY,
            "/etc/cron.daily": ScheduledKey.CRON_DAILY,
            "/etc/cron.weekly": ScheduledKey.CRON_WEEKLY,
            "/etc/cron.monthly": ScheduledKey.CRON_MONTHLY,
        }.get(command[-1])
    return {
        "crontab": ScheduledKey.USER_CRONTAB,
        "cat": ScheduledKey.SYSTEM_CRONTAB,
        "find": ScheduledKey.STARTUP_FILES,
    }.get(tool)


def get_logs_key(command: list[str]) -> LogsKey | None:
    argv = remove_sudo(command)
    if not argv: return None  # fmt: skip

    tool, *args = argv
    if tool == "cat":
        return LogsKey.AUTHENTICATION_LOG
    if tool != "journalctl": return None  # fmt: skip
    return (
        LogsKey.BOOT_HISTORY
        if "--list-boots" in args
        else LogsKey.JOURNAL_DISK_USAGE
        if "--disk-usage" in args
        else LogsKey.KERNEL_JOURNAL
        if "-k" in args
        else LogsKey.AUTHENTICATION_JOURNAL
        if "SYSLOG_FACILITY=4" in args
        else LogsKey.SSH_JOURNAL
        if "-u" in args
        else LogsKey.JOURNAL_WARNINGS
        if "-p" in args
        else LogsKey.JOURNAL
    )


def get_processes_key(command: list[str]) -> ProcessesKey | None:
    if not command or command[0] != "ps": return None  # fmt: skip
    return (
        ProcessesKey.PROCESS_IDENTITIES
        if any("args=" in item for item in command)
        else ProcessesKey.PROCESSES
    )


def get_services_key(command: list[str]) -> ServicesKey | None:
    if not command: return None  # fmt: skip

    tool, *args = command
    # fmt: off
    if tool == "systemd-delta": return ServicesKey.CONFIGURATION_OVERRIDES
    if tool == "systemd-analyze": return ServicesKey.SERVICE_SECURITY_DETAILS
    # fmt: on
    if tool != "systemctl": return None  # fmt: skip
    return (
        ServicesKey.SOCKET_UNITS
        if "list-sockets" in args
        else ServicesKey.USER_UNIT_FILES
        if "--user" in args
        else ServicesKey.SERVICE_UNIT_FILES
        if "list-unit-files" in args
        else ServicesKey.SERVICE_UNITS
    )
