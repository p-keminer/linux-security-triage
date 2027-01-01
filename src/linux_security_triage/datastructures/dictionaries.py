from typing import TYPE_CHECKING

from linux_security_triage.datastructures import commands
from linux_security_triage.datastructures.enums import (
    Categories,
    ExitCode,
    ListenersKey,
    LogsKey,
    NetworkKey,
    OutputType,
    PackagesKey,
    ProcessesKey,
    ProcessingStatus,
    ReportType,
    ScheduledKey,
    SecurityKey,
    ServicesKey,
    StatusKey,
    UsersKey,
)

if TYPE_CHECKING:
    from linux_security_triage.formatter.formatter_controller import (
        FormatterController,
    )
    from linux_security_triage.formatter.json_formatter import JsonFormatter
    from linux_security_triage.formatter.raw_formatter import RawFormatter
    from linux_security_triage.parser.parser import TriageParser

# COMMANDS

COMMANDS = {}
for profile in ["raw", "structured"]:
    COMMANDS[profile] = {}
    for category in [*Categories, "packages_rocky"]:
        COMMANDS[profile][category] = {}
        for mode in ["normal", "verbose", "verbose_sudo"]:
            name = (
                category.upper() + "_" + mode.upper() + "_" + profile.upper()
            )
            if mode == "verbose_sudo" and not hasattr(commands, name): continue  # fmt: skip
            COMMANDS[profile][category][mode] = getattr(commands, name)


# ENUMS

CLI_MAPPING = {
    OutputType.JSON: (ReportType.DATA, ReportType.ISSUES),
    OutputType.RAW_TXT: (ReportType.RAW,),
    OutputType.RAW_STRUCTURED: (ReportType.STRUCTURED,),
}


# CONTROLLER


def get_formatter_types(
    controller_instance: "FormatterController",
) -> "dict[OutputType, RawFormatter | JsonFormatter]":
    return {
        OutputType.RAW_TXT: controller_instance.formatter_raw,
        OutputType.RAW_STRUCTURED: controller_instance.formatter_raw,
        OutputType.JSON: controller_instance.formatter_json,
    }


EXITCODE_MAPPING = {
    ProcessingStatus.SUCCESS: ExitCode.SUCCESS,
    ProcessingStatus.EMPTY: ExitCode.SUCCESS,
    ProcessingStatus.PARTIAL: ExitCode.PARTIAL,
    ProcessingStatus.FAILED: ExitCode.FAILED,
}


# PARSER


def get_parsing_methods(parser_instance: "TriageParser") -> dict:
    return {
        Categories.STATUS: {
            StatusKey.OS_RELEASE: parser_instance.parse_os_release,
            StatusKey.UPTIME_LOAD: parser_instance.parse_uptime_load,
            StatusKey.MEMORY: parser_instance.parse_memory,
            StatusKey.DISK_USAGE: parser_instance.parse_disk_usage,
            StatusKey.TIME_SETTINGS: parser_instance.parse_key_value,
            StatusKey.KERNEL: parser_instance.parse_kernel,
            StatusKey.HOSTNAME: parser_instance.parse_json,
            StatusKey.BLOCK_DEVICES: parser_instance.parse_json,
            StatusKey.CPU: parser_instance.parse_json,
            StatusKey.MOUNTS: parser_instance.parse_json,
        },
        Categories.NETWORK: {
            NetworkKey.DNS: parser_instance.parse_dns,
            NetworkKey.INTERFACES: parser_instance.parse_json,
            NetworkKey.IPV4_ROUTES: parser_instance.parse_json,
            NetworkKey.IPV6_ROUTES: parser_instance.parse_json,
            NetworkKey.NEIGHBORS: parser_instance.parse_json,
            NetworkKey.LINK_STATISTICS: parser_instance.parse_json,
        },
        Categories.LISTENERS: {
            ListenersKey.LISTENERS: lambda data: (
                parser_instance.parse_socket_rows(data, False)
            ),
            ListenersKey.ESTABLISHED_TCP: lambda data: (
                parser_instance.parse_socket_rows(data, True)
            ),
            ListenersKey.SOCKET_SUMMARY: parser_instance.parse_socket_summary,
        },
        Categories.USERS: {
            UsersKey.IDENTITY: parser_instance.parse_identity,
            UsersKey.LOGIN_HISTORY: parser_instance.parse_login_history,
            UsersKey.FAILED_LOGIN_HISTORY: parser_instance.parse_login_history,
            UsersKey.FAILED_LOGIN_JOURNAL: parser_instance.parse_ndjson,
            UsersKey.LOGIN_SESSIONS: lambda data: (
                parser_instance.parse_user_sessions(data, "who")
            ),
            UsersKey.SESSION_ACTIVITY: lambda data: (
                parser_instance.parse_user_sessions(data, "w")
            ),
            UsersKey.ACCOUNTS: parser_instance.parse_account_database,
            UsersKey.GROUPS: lambda data: (
                parser_instance.parse_account_database(data, True)
            ),
            UsersKey.LOGIND_SESSIONS: lambda data: (
                parser_instance.parse_user_sessions(data, "list-sessions")
            ),
            UsersKey.LOGIND_USERS: lambda data: (
                parser_instance.parse_user_sessions(data, "list-users")
            ),
            UsersKey.LAST_LOGIN: parser_instance.parse_last_login,
            UsersKey.PASSWORD_STATUS: parser_instance.parse_password_status,
            UsersKey.SUDO_PERMISSIONS: parser_instance.parse_text_lines,
        },
        Categories.PROCESSES: {
            ProcessesKey.PROCESSES: parser_instance.parse_process_rows,
            ProcessesKey.PROCESS_IDENTITIES: lambda data: (
                parser_instance.parse_process_rows(data, True)
            ),
        },
        Categories.SERVICES: {
            ServicesKey.SERVICE_UNITS: parser_instance.parse_json,
            ServicesKey.SOCKET_UNITS: parser_instance.parse_json,
            ServicesKey.SERVICE_UNIT_FILES: parser_instance.parse_json,
            ServicesKey.USER_UNIT_FILES: parser_instance.parse_json,
            ServicesKey.SERVICE_SECURITY_DETAILS: parser_instance.parse_json,
            ServicesKey.CONFIGURATION_OVERRIDES: parser_instance.parse_systemd_overrides,
        },
        Categories.SCHEDULED: {
            ScheduledKey.TIMERS: parser_instance.parse_json,
            ScheduledKey.TIMER_UNIT_FILES: parser_instance.parse_json,
            ScheduledKey.USER_CRONTAB: lambda data: (
                parser_instance.parse_crontab(data, False)
            ),
            ScheduledKey.SYSTEM_CRONTAB: lambda data: (
                parser_instance.parse_crontab(data, True)
            ),
            ScheduledKey.STARTUP_FILES: parser_instance.parse_file_records,
            ScheduledKey.CRON_HOURLY: parser_instance.parse_text_lines,
            ScheduledKey.CRON_DAILY: parser_instance.parse_text_lines,
            ScheduledKey.CRON_WEEKLY: parser_instance.parse_text_lines,
            ScheduledKey.CRON_MONTHLY: parser_instance.parse_text_lines,
        },
        Categories.SECURITY: {
            SecurityKey.APPARMOR: parser_instance.parse_json,
            SecurityKey.SELINUX: parser_instance.parse_selinux_mode,
            SecurityKey.SUDO_GROUP: parser_instance.parse_sudo_group,
            SecurityKey.KERNEL_SETTINGS: parser_instance.parse_kernel_settings,
            SecurityKey.FILE_METADATA: lambda data: (
                parser_instance.parse_file_records(data, metadata=True)
            ),
            SecurityKey.SERVICE_PROPERTIES: parser_instance.parse_properties,
            SecurityKey.KERNEL_MODULES: parser_instance.parse_kernel_modules,
            SecurityKey.FILE_CAPABILITIES: parser_instance.parse_file_capabilities,
            SecurityKey.FILE_ACLS: parser_instance.parse_file_acls,
            SecurityKey.SUDOERS_FILES: parser_instance.parse_file_records,
            SecurityKey.PERMISSION_MATCHES: parser_instance.parse_file_records,
            SecurityKey.NFTABLES: parser_instance.parse_json,
            SecurityKey.UFW: parser_instance.parse_ufw_status,
            SecurityKey.FIREWALLD: parser_instance.parse_firewalld_state,
            SecurityKey.SSHD: parser_instance.parse_sshd_config,
            SecurityKey.FAIL2BAN: parser_instance.parse_fail2ban_status,
            SecurityKey.SUDOERS_VALIDATION: parser_instance.parse_text_lines,
        },
        Categories.PACKAGES: {
            PackagesKey.UPGRADES: parser_instance.parse_package_upgrades,
            PackagesKey.PACKAGE_AUDIT: parser_instance.parse_text_lines,
            PackagesKey.PACKAGE_POLICY: parser_instance.parse_package_policy,
            PackagesKey.INSTALLED_PACKAGES: parser_instance.parse_installed_packages,
            PackagesKey.AUTOMATIC_UPDATES: parser_instance.parse_properties,
            PackagesKey.SNAPS: parser_instance.parse_snap_packages,
            PackagesKey.PACKAGE_VERIFICATION: parser_instance.parse_package_verification,
            (PackagesKey.UPGRADES, "dnf"): parser_instance.parse_dnf_upgrades,
            (
                PackagesKey.PACKAGE_POLICY,
                "dnf",
            ): parser_instance.parse_dnf_repositories,
            (
                PackagesKey.INSTALLED_PACKAGES,
                "rpm",
            ): parser_instance.parse_rpm_packages,
            (
                PackagesKey.PACKAGE_VERIFICATION,
                "rpm",
            ): parser_instance.parse_rpm_verification,
        },
        Categories.LOGS: {
            LogsKey.JOURNAL: parser_instance.parse_ndjson,
            LogsKey.JOURNAL_WARNINGS: parser_instance.parse_ndjson,
            LogsKey.KERNEL_JOURNAL: parser_instance.parse_ndjson,
            LogsKey.SSH_JOURNAL: parser_instance.parse_ndjson,
            LogsKey.BOOT_HISTORY: parser_instance.parse_boot_history,
            LogsKey.JOURNAL_DISK_USAGE: parser_instance.parse_journal_disk_usage,
            LogsKey.AUTHENTICATION_LOG: parser_instance.parse_authentication_log,
            LogsKey.AUTHENTICATION_JOURNAL: parser_instance.parse_ndjson,
        },
    }
