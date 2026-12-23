import math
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
        "passwd": UsersKey.PASSWORD_STATUS,
        "sudo": UsersKey.SUDO_PERMISSIONS,
    }.get(tool)


def get_listeners_key(command: list[str]) -> ListenersKey | None:
    if not command or command[0] != "ss": return None  # fmt: skip

    return (
        ListenersKey.SOCKET_SUMMARY
        if "-s" in command
        else ListenersKey.ESTABLISHED_TCP
        if "established" in command
        else ListenersKey.LISTENERS
    )


def get_packages_key(command: list[str]) -> PackagesKey | None:
    if not command: return None  # fmt: skip

    tool, *args = command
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
