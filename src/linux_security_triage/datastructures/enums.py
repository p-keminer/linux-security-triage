from enum import Enum


# CONFIG
class ConfigStatus(str, Enum):
    SUCCESS = "success"
    UNAVAILABLE = "unavailable"
    DENIED = "denied"
    INVALID = "invalid"
    FAILED = "failed"


# FORMATTER
class FormattingStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"
    EMPTY = "empty"


class ReportType(str, Enum):
    DATA = "data"
    ISSUES = "issues"
    RAW = "raw"
    STRUCTURED = "structured"


# PARSER


class ParsingStatus(str, Enum):
    SUCCESS = "success"
    PARTIAL = "partial"
    INVALID = "invalid"
    UNSUPPORTED = "unsupported"


class ReportField(str, Enum):
    COMMAND_STATUS = "command_status"
    PARSING_STATUS = "parsing_status"
    STDERR = "stderr"
    ERROR = "error"
    REASON = "reason"
    RETURNCODE = "returncode"


# COLLECTOR


class CommandStatus(str, Enum):
    SUCCESS = "success"
    UNAVAILABLE = "unavailable"
    DENIED = "denied"
    TIMEOUT = "timeout"
    FAILED = "failed"


class CommandReason(str, Enum):
    MISSING_EXECUTABLE = "missing_executable"
    MISSING_FILE = "missing_file"
    MISSING_UNIT = "missing_unit"
    ACCESS_DENIED = "access_denied"


# CONTROLLER


class OutputType(str, Enum):
    JSON = "json"
    RAW_TXT = "raw-txt"
    RAW_STRUCTURED = "raw-structured"

    def __str__(self) -> str:
        return self.value


class ExitCode(int, Enum):
    SUCCESS = 0
    PARTIAL = 1
    INVALID_ARGUMENTS = 2
    FAILED = 3


class ProcessingStatus(str, Enum):
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"
    EMPTY = "empty"


# GENERAL


class Categories(str, Enum):
    STATUS = "status"
    NETWORK = "network"
    LISTENERS = "listeners"
    USERS = "users"
    PROCESSES = "processes"
    SERVICES = "services"
    SCHEDULED = "scheduled"
    SECURITY = "security"
    PACKAGES = "packages"
    LOGS = "logs"


class StatusKey(str, Enum):
    OS_RELEASE = "os_release"
    HOSTNAME = "hostname"
    UPTIME_LOAD = "uptime_load"
    MEMORY = "memory"
    DISK_USAGE = "disk_usage"
    BLOCK_DEVICES = "block_devices"
    TIME_SETTINGS = "time_settings"
    KERNEL = "kernel"
    CPU = "cpu"
    MOUNTS = "mounts"


class NetworkKey(str, Enum):
    INTERFACES = "interfaces"
    IPV4_ROUTES = "ipv4_routes"
    IPV6_ROUTES = "ipv6_routes"
    NEIGHBORS = "neighbors"
    DNS = "dns"
    LINK_STATISTICS = "link_statistics"


class ListenersKey(str, Enum):
    LISTENERS = "listeners"
    ESTABLISHED_TCP = "established_tcp"
    SOCKET_SUMMARY = "socket_summary"


class UsersKey(str, Enum):
    GROUPS = "groups"
    ACCOUNTS = "accounts"
    LOGIND_USERS = "logind_users"
    LOGIND_SESSIONS = "logind_sessions"
    IDENTITY = "identity"
    LOGIN_HISTORY = "login_history"
    FAILED_LOGIN_HISTORY = "failed_login_history"
    FAILED_LOGIN_JOURNAL = "failed_login_journal"
    LOGIN_SESSIONS = "login_sessions"
    SESSION_ACTIVITY = "session_activity"
    LAST_LOGIN = "last_login"
    PASSWORD_STATUS = "password_status"  # noqa: S105
    SUDO_PERMISSIONS = "sudo_permissions"


class ProcessesKey(str, Enum):
    PROCESS_IDENTITIES = "process_identities"
    PROCESSES = "processes"


class ServicesKey(str, Enum):
    CONFIGURATION_OVERRIDES = "configuration_overrides"
    SERVICE_SECURITY_DETAILS = "service_security_details"
    SOCKET_UNITS = "socket_units"
    USER_UNIT_FILES = "user_unit_files"
    SERVICE_UNIT_FILES = "service_unit_files"
    SERVICE_UNITS = "service_units"


class ScheduledKey(str, Enum):
    TIMERS = "timers"
    TIMER_UNIT_FILES = "timer_unit_files"
    USER_CRONTAB = "user_crontab"
    SYSTEM_CRONTAB = "system_crontab"
    STARTUP_FILES = "startup_files"
    CRON_HOURLY = "cron_hourly"
    CRON_DAILY = "cron_daily"
    CRON_WEEKLY = "cron_weekly"
    CRON_MONTHLY = "cron_monthly"


class SecurityKey(str, Enum):
    SUDOERS_FILES = "sudoers_files"
    PERMISSION_MATCHES = "permission_matches"
    APPARMOR = "apparmor"
    SELINUX = "selinux"
    SUDO_GROUP = "sudo_group"
    KERNEL_SETTINGS = "kernel_settings"
    FILE_METADATA = "file_metadata"
    SERVICE_PROPERTIES = "service_properties"
    KERNEL_MODULES = "kernel_modules"
    FILE_CAPABILITIES = "file_capabilities"
    FILE_ACLS = "file_acls"
    NFTABLES = "nftables"
    UFW = "ufw"
    FIREWALLD = "firewalld"
    SSHD = "sshd"
    FAIL2BAN = "fail2ban"
    SUDOERS_VALIDATION = "sudoers_validation"


class PackagesKey(str, Enum):
    PACKAGE_AUDIT = "package_audit"
    PACKAGE_VERIFICATION = "package_verification"
    UPGRADES = "upgrades"
    PACKAGE_POLICY = "package_policy"
    INSTALLED_PACKAGES = "installed_packages"
    SNAPS = "snaps"
    AUTOMATIC_UPDATES = "automatic_updates"


class LogsKey(str, Enum):
    AUTHENTICATION_LOG = "authentication_log"
    AUTHENTICATION_JOURNAL = "authentication_journal"
    BOOT_HISTORY = "boot_history"
    JOURNAL_DISK_USAGE = "journal_disk_usage"
    KERNEL_JOURNAL = "kernel_journal"
    SSH_JOURNAL = "ssh_journal"
    JOURNAL_WARNINGS = "journal_warnings"
    JOURNAL = "journal"
