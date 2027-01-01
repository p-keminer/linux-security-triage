TRUSTED_PATH = "/usr/sbin:/usr/bin:/sbin:/bin"

##################
# STATUSCOMMANDS #
##################


STATUS_NORMAL_RAW = [
    ["hostnamectl"],  # Host and operating system information
    ["uptime"],  # Uptime and load averages
    ["free"],  # Memory and swap usage
    ["df"],  # Filesystem disk usage
    ["lsblk"],  # Block devices
    ["timedatectl"]  # System time and synchronization
]

STATUS_VERBOSE_RAW = [
    ["hostnamectl"],  # Host and operating system information
    ["uptime"],  # Uptime and load averages
    ["free", "-h"],  # Human-readable memory and swap usage
    ["df", "-h"],  # Human-readable disk usage
    ["lsblk"],  # Block devices
    ["timedatectl"],  # System time and synchronization
    ["uname", "-a"],  # Kernel and architecture information
    ["lscpu"],  # CPU architecture and topology
    ["findmnt"]  # Mounted filesystems
]

STATUS_NORMAL_STRUCTURED = [
    ["cat", "/etc/os-release"],  # Linux distribution and release
    ["hostnamectl", "--json=short"],  # Host and OS details in JSON
    ["cat", "/proc/uptime", "/proc/loadavg"],  # Uptime and load averages
    ["free", "-b"],  # Memory and swap in bytes
    ["df", "-B1", "--output=size,used,avail,pcent,target"],  # Disk usage in bytes by mount point
    ["lsblk", "-J", "-b", "-o", "NAME,TYPE,SIZE,FSTYPE,RO,RM,MOUNTPOINTS"],  # Block device metadata in JSON
    [
        "timedatectl", "show", "--all",
        "-p", "Timezone", "-p", "LocalRTC", "-p", "NTP", "-p", "NTPSynchronized"
    ]  # Timezone and NTP state
]

STATUS_VERBOSE_STRUCTURED = [
    *STATUS_NORMAL_STRUCTURED,
    ["uname", "-srm"],  # Kernel name, release and architecture
    ["lscpu", "-J"],  # CPU topology in JSON
    ["findmnt", "-J", "-o", "TARGET,SOURCE,FSTYPE,OPTIONS"]  # Mounts and options in JSON
]


###################
# NETWORKCOMMANDS #
###################

NETWORK_NORMAL_RAW = [
    ["ip", "-brief", "addr"],  # Compact interface addresses
    ["ip", "link"],  # Network interface state
    ["ip", "route"],  # IPv4 routing table
    ["ip", "neigh"],  # Neighbor cache
    ["cat", "/etc/resolv.conf"]  # DNS resolver configuration
]

NETWORK_VERBOSE_RAW = [
    ["ip", "addr"],  # Detailed interface addresses
    ["ip", "-s", "link"],  # Interface state and statistics
    ["ip", "route"],  # IPv4 routing table
    ["ip", "neigh"],  # Neighbor cache
    ["cat", "/etc/resolv.conf"]  # DNS resolver configuration
]

NETWORK_NORMAL_STRUCTURED = [
    ["ip", "-j", "address", "show"],  # Interface addresses in JSON
    ["ip", "-j", "-4", "route", "show"],  # IPv4 routes in JSON
    ["ip", "-j", "-6", "route", "show"],  # IPv6 routes in JSON
    ["ip", "-j", "neigh", "show"],  # Neighbor cache in JSON
    ["cat", "/etc/resolv.conf"]  # DNS resolver configuration
]

NETWORK_VERBOSE_STRUCTURED = [
    *NETWORK_NORMAL_STRUCTURED,
    ["ip", "-j", "-s", "link", "show"]  # Interface counters in JSON
]


####################
# LISTENERCOMMANDS #
####################

LISTENERS_NORMAL_RAW = [
    ["ss", "-tuln"]  # Listening TCP and UDP sockets
]

LISTENERS_VERBOSE_RAW = [
    ["ss", "-tulpne"],  # Listening sockets with process and extended details
    ["ss", "-s"],  # Socket statistics
    ["ss", "-tnp", "state", "established"]  # Established TCP connections
]

LISTENERS_VERBOSE_SUDO_RAW = [
    ["sudo", "ss", "-tulpne"],  # Listening sockets with process details
    ["ss", "-s"],  # Socket statistics
    ["sudo", "ss", "-tnp", "state", "established"]  # Established TCP connections and processes
]

LISTENERS_NORMAL_STRUCTURED = [
    ["ss", "-H", "-O", "-tuln"]  # One row per TCP or UDP listener
]

LISTENERS_VERBOSE_STRUCTURED = [
    ["ss", "-H", "-O", "-tulpne"],  # Listeners with process and socket details
    ["ss", "-s"],  # Socket statistics
    ["ss", "-H", "-O", "-tnp", "state", "established"]  # Established TCP connections and processes
]


LISTENERS_VERBOSE_SUDO_STRUCTURED = [
    ["sudo", "ss", "-H", "-O", "-tulpne"],  # Listeners with privileged process attribution
    ["ss", "-s"],  # Socket statistics
    ["sudo", "ss", "-H", "-O", "-tnp", "state", "established"]  # Established TCP connections and processes
]


################
# USERCOMMANDS #
################

USERS_NORMAL_RAW = [
    ["id"],  # Current user and group IDs
    ["who", "-uH"],  # Login sessions with idle times and process IDs
    ["w"],  # Active users and their activities
    ["last", "-n", "20"]  # Last 20 login records
]

USERS_VERBOSE_RAW = [
    ["id"],  # Current user and group IDs
    ["who", "-uH"],  # Login sessions with idle times and process IDs
    ["w"],  # Active users and their activities
    ["last", "-n", "50"],  # Last 50 login records
    ["getent", "passwd"],  # User account database
    ["getent", "group"],  # Group database
    ["loginctl", "list-sessions"],  # Login sessions
    ["lastlog"]  # Last recorded login per user
]

SUDO_PERMISSIONS = ["sudo", "-l"] # Current user's permitted sudo commands

USERS_VERBOSE_SUDO_RAW = [
    *USERS_VERBOSE_RAW,
    ["sudo", "lastb", "-n", "50"],  # Last 50 failed login records
    ["loginctl", "list-users"],  # Users tracked by systemd-logind
    SUDO_PERMISSIONS,
    ["sudo", "passwd", "-Sa"]  # Password status of all local accounts
]

USERS_NORMAL_STRUCTURED = [
    ["id"],  # Current user and group IDs
    ["who", "-u"],  # Session records without a header
    ["last", "-w", "--time-format", "iso", "-n", "20"]  # Last 20 login records
]

USERS_VERBOSE_STRUCTURED = [
    ["id"],  # Current user and group IDs
    ["who", "-u"],  # Session records without a header
    ["last", "-w", "--time-format", "iso", "-n", "50"],  # Last 50 login records
    ["w", "-h"],  # Session activity without a header
    ["getent", "passwd"],  # User account database
    ["getent", "group"],  # Group database
    ["loginctl", "--no-legend", "--no-pager", "list-sessions"],  # Logind sessions
    ["lastlog"]  # Last recorded login per user
]

USERS_VERBOSE_SUDO_STRUCTURED = [
    *USERS_VERBOSE_STRUCTURED,
    ["sudo", "lastb", "-w", "--time-format", "iso", "-n", "50"],  # Last 50 failed logins with ISO timestamps
    ["loginctl", "--no-legend", "--no-pager", "list-users"],  # Users tracked by logind
    SUDO_PERMISSIONS,
    ["sudo", "passwd", "-Sa"]  # Password status of all local accounts
]


###################
# PROCESSCOMMANDS #
###################

PROCESSES_NORMAL_RAW = [
    ["ps", "-eo", "pid,user,stat,%cpu,%mem,comm", "--sort=-%cpu"]  # Processes sorted by CPU usage
]

PROCESSES_VERBOSE_RAW = [
    *PROCESSES_NORMAL_RAW,
    ["ps", "-eo", "pid,ppid,user,stat,%cpu,%mem,comm", "--forest"],  # Process hierarchy
    ["ps", "-eo", "pid,ppid,user,group,euid,egid,args"]  # Process identities and command lines
]

PROCESSES_NORMAL_STRUCTURED = [
    ["ps", "-ww", "-eo", "pid=,ppid=,euid=,egid=,stat=,pcpu=,pmem=,comm=", "--sort=pid"]  # Process IDs and usage
]

PROCESSES_VERBOSE_STRUCTURED = [
    *PROCESSES_NORMAL_STRUCTURED,
    ["ps", "-ww", "-eo", "pid=,ppid=,ruid=,rgid=,euid=,egid=,args=", "--sort=pid"]  # Process identities and arguments
]


###################
# SERVICECOMMANDS #
###################

SERVICES_NORMAL_RAW = [
    ["systemctl", "list-units", "--type=service", "--state=running", "--no-pager"],  # Running services
    ["systemctl", "--failed", "--type=service", "--no-pager"],  # Failed services
    ["systemctl", "list-sockets", "--all", "--no-pager"]  # Socket units
]

SERVICES_VERBOSE_RAW = [
    *SERVICES_NORMAL_RAW,
    ["systemctl", "list-units", "--type=service", "--all", "--no-pager"],  # Loaded service units
    ["systemctl", "list-unit-files", "--type=service", "--state=enabled", "--no-pager"],  # Enabled services
    ["systemd-analyze", "security", "--no-pager"],  # Service security assessment
    ["systemd-delta", "--no-pager"],  # Local systemd configuration overrides
    ["systemctl", "--user", "list-unit-files", "--no-pager"]  # User-level unit files
]

SERVICES_NORMAL_STRUCTURED = [
    [
        "systemctl", "--no-pager", "--no-legend", "--plain", "--full", "--output=json",
        "list-units", "--type=service", "--all"
    ],  # Loaded service units and states
    [
        "systemctl", "--no-pager", "--no-legend", "--plain", "--full", "--output=json",
        "list-sockets", "--all"
    ]  # Loaded socket units
]

SERVICES_VERBOSE_STRUCTURED = [
    *SERVICES_NORMAL_STRUCTURED,
    [
        "systemctl", "--no-pager", "--no-legend", "--plain", "--full", "--output=json",
        "list-unit-files", "--type=service"
    ],  # Installed services and enablement
    ["systemd-analyze", "security", "--json=short", "--no-pager"],  # Service sandboxing scores in JSON
    ["systemd-delta", "--no-pager"],  # Local systemd configuration overrides
    [
        "systemctl", "--user", "--no-pager", "--no-legend", "--plain", "--full", "--output=json",
        "list-unit-files"
    ]  # User unit files and enablement
]


#####################
# SCHEDULEDCOMMANDS #
#####################

SCHEDULED_NORMAL_RAW = [
    ["systemctl", "list-timers", "--all", "--no-pager"],  # Systemd timers
    ["crontab", "-l"],  # Current user's cron jobs
    ["cat", "/etc/crontab"]  # System-wide crontab
]

SCHEDULED_VERBOSE_RAW = [
    ["systemctl", "list-timers", "--all", "--no-pager"],  # Systemd timers
    ["systemctl", "list-unit-files", "--type=timer", "--no-pager"],  # Installed timer unit files
    ["crontab", "-l"],  # Current user's cron jobs
    ["cat", "/etc/crontab"],  # System-wide crontab
    ["run-parts", "--test", "/etc/cron.hourly"],  # Eligible hourly cron scripts
    ["run-parts", "--test", "/etc/cron.daily"],  # Eligible daily cron scripts
    ["run-parts", "--test", "/etc/cron.weekly"],  # Eligible weekly cron scripts
    ["run-parts", "--test", "/etc/cron.monthly"],  # Eligible monthly cron scripts
    ["ls", "-l", "/etc/cron.d"],  # Additional system cron definitions
    ["ls", "-la", "/etc/profile.d"]  # System-wide shell initialization scripts
]

CURRENT_USER_CRON = ["crontab", "-l"]

SCHEDULED_NORMAL_STRUCTURED = [
    [
        "systemctl", "--no-pager", "--no-legend", "--plain", "--full", "--output=json",
        "list-timers", "--all"
    ],  # Loaded timers and next run times
    CURRENT_USER_CRON,  # Current user's cron jobs
    ["cat", "/etc/crontab"]  # System-wide crontab
]

SCHEDULED_VERBOSE_STRUCTURED = [
    *SCHEDULED_NORMAL_STRUCTURED,
    [
        "systemctl", "--no-pager", "--no-legend", "--plain", "--full", "--output=json",
        "list-unit-files", "--type=timer"
    ],  # Installed timers and enablement
    ["run-parts", "--test", "/etc/cron.hourly"],  # Eligible hourly cron scripts
    ["run-parts", "--test", "/etc/cron.daily"],  # Eligible daily cron scripts
    ["run-parts", "--test", "/etc/cron.weekly"],  # Eligible weekly cron scripts
    ["run-parts", "--test", "/etc/cron.monthly"],  # Eligible monthly cron scripts
    [
        "find", "/etc/cron.d", "/etc/profile.d", "-maxdepth", "1", "-printf", r"%y\0%m\0%U\0%G\0%p\0"
    ]  # Cron and profile file metadata
]


####################
# SECURITYCOMMANDS #
####################

SSH_UNIT_PROBE = ["systemctl", "show", "--no-pager", "-p", "Id", "-p", "LoadState", "-p", "ActiveState", "ssh.service", "sshd.service"]

SECURITY_NORMAL_RAW = [
    ["aa-status"],  # AppArmor status and profiles
    ["getenforce"],  # SELinux enforcement mode
    ["getent", "group", "sudo", "wheel"],  # Members of common administrative groups
    [
        "sysctl",
        "kernel.randomize_va_space",
        "kernel.kptr_restrict",
        "kernel.dmesg_restrict",
        "fs.protected_hardlinks",
        "fs.protected_symlinks",
        "net.ipv4.tcp_syncookies",
        "net.ipv4.icmp_echo_ignore_broadcasts",
        "kernel.yama.ptrace_scope",
        "kernel.unprivileged_bpf_disabled",
        "fs.protected_fifos",
        "fs.protected_regular"
    ]  # Kernel hardening settings
]

SECURITY_VERBOSE_RAW = [
    *SECURITY_NORMAL_RAW,
    ["stat", "/etc/passwd", "/etc/shadow", "/etc/sudoers"],  # Sensitive file metadata and permissions
    ["systemctl", "status", "ssh.service", "--no-pager"],  # SSH service status
    ["systemctl", "status", "fail2ban", "--no-pager"],  # Fail2ban service status
    ["lsmod"],  # Loaded kernel modules
    ["getcap", "-n", "-r", "/usr", "/opt"],  # File capabilities with namespace root IDs
    ["getfacl", "/etc/passwd", "/etc/shadow", "/etc/sudoers"],  # Sensitive file ACLs
    ["ls", "-la", "/etc/sudoers.d"]  # Additional sudo configuration files
]

SECURITY_VERBOSE_SUDO_RAW = [
    ["sudo", "aa-status"],  # AppArmor status and profiles
    *SECURITY_VERBOSE_RAW[1:-1],
    ["sudo", "ls", "-la", "/etc/sudoers.d"],  # Additional sudo configuration files
    ["sudo", "nft", "list", "ruleset"],  # nftables firewall rules
    ["sudo", "ufw", "status", "verbose"],  # UFW firewall configuration
    ["sudo", "sshd", "-T"],  # Effective SSH server configuration
    ["sudo", "fail2ban-client", "status"],  # Fail2ban jail status
    ["sudo", "find", "/", "-xdev", "-type", "f", "-perm", "-4000"],  # SUID files on root filesystem
    ["sudo", "find", "/", "-xdev", "-type", "f", "-perm", "-2000"],  # SGID files on root filesystem
    ["sudo", "find", "/", "-xdev", "-type", "f", "-perm", "-0002"],  # World-writable files on root filesystem
    ["sudo", "find", "/", "-xdev", "-type", "d", "-perm", "-0002"],  # World-writable directories on root filesystem
    ["sudo", "visudo", "-c"]  # Validate sudo configuration
]

SECURITY_NORMAL_STRUCTURED = [
    ["aa-status", "--json"],  # AppArmor enforcement status in JSON
    ["getenforce"],  # SELinux enforcement mode
    ["getent", "group", "sudo", "wheel"],  # Members of common administrative groups
    [
        "sysctl",
        "kernel.randomize_va_space",
        "kernel.kptr_restrict",
        "kernel.dmesg_restrict",
        "fs.protected_hardlinks",
        "fs.protected_symlinks",
        "net.ipv4.tcp_syncookies",
        "net.ipv4.icmp_echo_ignore_broadcasts",
        "kernel.yama.ptrace_scope",
        "kernel.unprivileged_bpf_disabled",
        "fs.protected_fifos",
        "fs.protected_regular"
    ]  # Kernel hardening settings
]

SECURITY_VERBOSE_STRUCTURED = [
    *SECURITY_NORMAL_STRUCTURED,
    [
        "stat", r"--printf=%n\0%f\0%u\0%g\0%s\0%Y\0", "/etc/passwd", "/etc/shadow", "/etc/sudoers"
    ],  # NUL-terminated security file metadata
    [
        "systemctl", "show", "--all", "--no-pager",
        "-p", "Id", "-p", "LoadState", "-p", "ActiveState",
        "-p", "SubState", "-p", "UnitFileState", "-p", "FragmentPath",
        "-p", "MainPID", "-p", "Result", "-p", "ExecMainStatus",
        "ssh.service", "fail2ban.service"
    ],  # SSH and Fail2ban service properties
    ["lsmod"],  # Loaded kernel modules
    ["getcap", "-n", "-r", "/usr", "/opt"],  # File capabilities with namespace root IDs
    ["getfacl", "-n", "-p", "/etc/passwd", "/etc/shadow", "/etc/sudoers"],  # ACLs with numeric IDs and full paths
    ["find", "/etc/sudoers.d", "-maxdepth", "1", "-printf", r"%y\0%m\0%U\0%G\0%p\0"]  # Sudo policy file metadata
]

SECURITY_VERBOSE_SUDO_STRUCTURED = [
    ["sudo", "aa-status", "--json"],  # Privileged AppArmor profile details in JSON
    *SECURITY_VERBOSE_STRUCTURED[1:-1],
    ["sudo", "find", "/etc/sudoers.d", "-maxdepth", "1", "-printf", r"%y\0%m\0%U\0%G\0%p\0"],  # Sudo policy file metadata
    ["sudo", "nft", "-j", "list", "ruleset"],  # Active nftables ruleset in JSON
    ["sudo", "ufw", "status", "verbose"],  # UFW firewall configuration
    ["sudo", "sshd", "-T"],  # Effective SSH server configuration
    ["sudo", "fail2ban-client", "status"],  # Fail2ban jail status
    [
        "sudo", "find", "/", "-xdev",
        "(",
        "-type", "f", "(",
        "-perm", "-4000", "-o", "-perm", "-2000", "-o", "-perm", "-0002",
        ")",
        "-o", "-type", "d", "-perm", "-0002",
        ")",
        "-printf", r"%y\0%m\0%U\0%G\0%p\0"
    ],  # Set-ID files or world-writable paths
    ["sudo", "visudo", "-c"]  # Validate sudo configuration
]


###################
# PACKAGECOMMANDS #
###################

DNF_UPDATES_AVAILABLE = 100

PACKAGES_NORMAL_RAW = [
    ["apt", "list", "--upgradable"],  # Available package upgrades
    ["dpkg", "--audit"],  # Incomplete or inconsistent package installations
    ["apt-cache", "policy"]  # Package sources and priorities
]

PACKAGES_ROCKY_NORMAL_RAW = [
    ["dnf", "check-update"],    # Available package upgrades
    ["dnf", "check"],   # Incomplete or inconsistent package installations
    ["dnf", "repolist", "-v"],  # Package sources and priorities
]

PACKAGES_VERBOSE_RAW = [
    *PACKAGES_NORMAL_RAW,
    [
        "dpkg-query", "-W", "-f=${binary:Package}\t${Version}\t${db:Status-Status}\t${Architecture}\n"
    ],  # Package name, version, status and architecture as TSV
    ["systemctl", "status", "unattended-upgrades", "--no-pager"],  # Automatic upgrade service status
    ["snap", "list"],  # Installed Snap packages
    ["dpkg", "-V"]  # Verify package files against available metadata
]

PACKAGES_ROCKY_VERBOSE_RAW = [
    *PACKAGES_ROCKY_NORMAL_RAW,
    ["rpm", "-qa", "--queryformat", "%{NAME}-%{EVR}.%{ARCH}\n"],  # Installed packages with full versions
    ["systemctl", "status", "dnf-automatic.timer", "--no-pager"],   # Automatic upgrade service status
    ["snap", "list"],   # Installed Snap packages
    ["rpm", "-Va", "--noscripts"], # Verify package files against available metadata
]

PACKAGES_ROCKY_VERBOSE_SUDO_RAW = [
    *PACKAGES_ROCKY_VERBOSE_RAW[:-1],
    ["sudo", "rpm", "-Va", "--noscripts"]  # Verify protected package files without scriptlets
]

PACKAGES_NORMAL_STRUCTURED = [
    ["apt", "list", "--upgradable"],  # Available package upgrades
    ["dpkg", "--audit"],  # Incomplete or inconsistent package installations
    ["apt-cache", "policy"]  # Package sources and priorities
]

PACKAGES_ROCKY_NORMAL_STRUCTURED = [
    *PACKAGES_ROCKY_NORMAL_RAW,
]

PACKAGES_VERBOSE_STRUCTURED = [
    *PACKAGES_NORMAL_STRUCTURED,
    [
        "dpkg-query", "-W", "-f=${binary:Package}\t${Version}\t${db:Status-Status}\t${Architecture}\n"
    ],  # Package name, version, status and architecture as TSV
    [
        "systemctl", "show", "--all", "--no-pager",
        "-p", "Id", "-p", "LoadState", "-p", "ActiveState",
        "-p", "SubState", "-p", "UnitFileState", "-p", "FragmentPath",
        "-p", "MainPID", "-p", "Result", "-p", "ExecMainStatus",
        "unattended-upgrades.service"
    ],  # Automatic updates service properties
    ["snap", "list"],  # Installed Snap packages
    ["dpkg", "-V"]  # Verify package files against available metadata
]


PACKAGES_ROCKY_VERBOSE_STRUCTURED = [
    *PACKAGES_ROCKY_NORMAL_STRUCTURED,
    [
        "rpm", "-qa",
        "--queryformat",
        "%{NAME}\t%{EVR}\t%{ARCH}\n"
    ],  # Package name, version, status and architecture as TSV
    [
        "systemctl", "show", "--all", "--no-pager",
        "-p", "Id", "-p", "LoadState", "-p", "ActiveState",
        "-p", "SubState", "-p", "UnitFileState",
        "-p", "FragmentPath",
        "dnf-automatic.timer"
    ],  # Automatic updates service properties
    ["snap", "list"],   # Installed Snap packages
    ["rpm", "-Va", "--noscripts"],    # Verify package files against available metadata
]


PACKAGES_ROCKY_VERBOSE_SUDO_STRUCTURED = [
    *PACKAGES_ROCKY_VERBOSE_STRUCTURED[:-1],
    ["sudo", "rpm", "-Va", "--noscripts"]  # Verify protected package files without scriptlets
]


###############
# LOGCOMMANDS #
###############

LOGS_NORMAL_RAW = [
    ["journalctl", "-b", "-n", "100", "--no-pager"],  # Last 100 entries of current boot
    ["journalctl", "-b", "-p", "warning", "-n", "100", "--no-pager"]  # Recent warnings and higher priorities
]

LOGS_VERBOSE_RAW = [
    *LOGS_NORMAL_RAW,
    ["journalctl", "-k", "-b", "--no-pager"],  # Kernel logs of current boot
    ["journalctl", "--disk-usage"],  # Journal disk usage
    ["journalctl", "--list-boots", "--no-pager"],  # Recorded boot sessions
    ["journalctl", "-u", "ssh.service", "--no-pager"],  # SSH service logs
    ["cat", "/var/log/auth.log"]  # Authentication log
]

LOGS_VERBOSE_SUDO_RAW = [
    ["sudo", "journalctl", "-b", "-n", "100", "--no-pager"],  # Privileged recent boot logs
    ["sudo", "journalctl", "-b", "-p", "warning", "-n", "100", "--no-pager"],  # Privileged warnings and higher priorities
    ["sudo", "journalctl", "-k", "-b", "--no-pager"],  # Privileged kernel log access
    ["sudo", "journalctl", "--disk-usage"],  # Journal disk usage with elevated privileges
    ["sudo", "journalctl", "--list-boots", "--no-pager"],  # Boot history with elevated privileges
    ["sudo", "journalctl", "-u", "ssh.service", "--no-pager"],  # Privileged SSH log access
    ["sudo", "cat", "/var/log/auth.log"]  # Privileged authentication log access
]

LOGS_NORMAL_STRUCTURED = [
    [
        "journalctl", "--no-pager", "--all", "--output=json",
        "--output-fields=MESSAGE,MESSAGE_ID,PRIORITY,SYSLOG_IDENTIFIER,"
        "_SYSTEMD_UNIT,_SYSTEMD_USER_UNIT,_TRANSPORT,_PID,_UID,_COMM,_EXE,_AUDIT_LOGINUID,_AUDIT_SESSION",
        "-b", "-n", "100"
    ],  # Last 100 boot entries in NDJSON
    [
        "journalctl", "--no-pager", "--all", "--output=json",
        "--output-fields=MESSAGE,MESSAGE_ID,PRIORITY,SYSLOG_IDENTIFIER,"
        "_SYSTEMD_UNIT,_SYSTEMD_USER_UNIT,_TRANSPORT,_PID,_UID,_COMM,_EXE,_AUDIT_LOGINUID,_AUDIT_SESSION",
        "-b", "-p", "warning", "-n", "100"
    ]  # Last 100 warnings or higher in NDJSON
]

LOGS_VERBOSE_STRUCTURED = [
    *LOGS_NORMAL_STRUCTURED,
    [
        "journalctl", "--no-pager", "--all", "--output=json",
        "--output-fields=MESSAGE,MESSAGE_ID,PRIORITY,SYSLOG_IDENTIFIER,"
        "_SYSTEMD_UNIT,_SYSTEMD_USER_UNIT,_TRANSPORT,_PID,_UID,_COMM,_EXE,_AUDIT_LOGINUID,_AUDIT_SESSION",
        "-k", "-b"
    ],  # Kernel log in NDJSON
    ["journalctl", "--disk-usage"],  # Journal disk usage
    ["journalctl", "--list-boots", "--no-pager", "--utc", "--output=json"],  # Boot history in JSON
    [
        "journalctl", "--no-pager", "--all", "--output=json",
        "--output-fields=MESSAGE,MESSAGE_ID,PRIORITY,SYSLOG_IDENTIFIER,"
        "_SYSTEMD_UNIT,_SYSTEMD_USER_UNIT,_TRANSPORT,_PID,_UID,_COMM,_EXE,_AUDIT_LOGINUID,_AUDIT_SESSION",
        "-u", "ssh.service"
    ],  # SSH log in NDJSON
    ["cat", "/var/log/auth.log"]  # Authentication log
]

LOGS_VERBOSE_SUDO_STRUCTURED = [
    *[["sudo", *command] for command in LOGS_NORMAL_STRUCTURED],
    # Privileged recent boot logs and warnings,
    [
        "sudo", "journalctl", "--no-pager", "--all", "--output=json",
        "--output-fields=MESSAGE,MESSAGE_ID,PRIORITY,SYSLOG_IDENTIFIER,"
        "_SYSTEMD_UNIT,_SYSTEMD_USER_UNIT,_TRANSPORT,_PID,_UID,_COMM,_EXE,_AUDIT_LOGINUID,_AUDIT_SESSION",
        "-k", "-b"
    ],  # Privileged kernel log in NDJSON
    ["sudo", "journalctl", "--disk-usage"],  # Journal disk usage with elevated privileges
    ["sudo", "journalctl", "--list-boots", "--no-pager", "--utc", "--output=json"],  # Privileged boot history in JSON
    [
        "sudo", "journalctl", "--no-pager", "--all", "--output=json",
        "--output-fields=MESSAGE,MESSAGE_ID,PRIORITY,SYSLOG_IDENTIFIER,"
        "_SYSTEMD_UNIT,_SYSTEMD_USER_UNIT,_TRANSPORT,_PID,_UID,_COMM,_EXE,_AUDIT_LOGINUID,_AUDIT_SESSION",
        "-u", "ssh.service"
    ],  # Privileged SSH log in NDJSON
    ["sudo", "cat", "/var/log/auth.log"]  # Privileged authentication log access
]

AUTHENTICATION_JOURNAL_RAW = [
    "journalctl", "--no-pager", "-n", "500",
    "SYSLOG_FACILITY=4", "SYSLOG_FACILITY=10", "+", "_COMM=sshd", "_COMM=sshd-session", "_COMM=sudo",  # Authentication messages when no log file exists
]

AUTHENTICATION_JOURNAL_STRUCTURED = [
    "journalctl", "--no-pager", "--all", "--output=json", "-n", "500",
    "SYSLOG_FACILITY=4", "SYSLOG_FACILITY=10", "+", "_COMM=sshd", "_COMM=sshd-session", "_COMM=sudo",  # Authentication journal records in NDJSON
]

FAILED_LOGIN_JOURNAL_RAW = [
    "journalctl", "--no-pager", "-n", "50",
    "--grep=Failed (password|publickey|keyboard-interactive)|Invalid user|authentication failure|FAILED LOGIN",
    "--case-sensitive=no", "_COMM=sshd", "_COMM=sshd-session", "_COMM=login",  # SSH and login authentication failures
]

FAILED_LOGIN_JOURNAL_STRUCTURED = [
    "journalctl", "--no-pager", "--all", "--output=json", "-n", "50",
    "--grep=Failed (password|publickey|keyboard-interactive)|Invalid user|authentication failure|FAILED LOGIN",
    "--case-sensitive=no", "_COMM=sshd", "_COMM=sshd-session", "_COMM=login",  # SSH and login authentication failures in NDJSON
]
