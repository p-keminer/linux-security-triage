CATEGORIES = [
    "status",
    "network",
    "listeners",
    "users",
    "processes",
    "services",
    "scheduled",
    "security",
    "packages",
    "logs"
]

##################
# STATUSCOMMANDS #
##################

STATUS_NORMAL = [
    ["hostnamectl"],  # Host and operating system information
    ["uptime"],  # Uptime and load averages
    ["free"],  # Memory and swap usage
    ["df"],  # Filesystem disk usage
    ["lsblk"],  # Block devices
    ["timedatectl"]  # System time and synchronization
]

STATUS_VERBOSE = [
    ["hostnamectl"],  # Host and operating system information
    ["uptime"],  # Uptime and load averages
    ["free", "-h"],  # Human-readable memory usage
    ["df", "-h"],  # Human-readable disk usage
    ["lsblk"],  # Block devices
    ["timedatectl"],  # System time and synchronization
    ["uname", "-a"],  # Kernel and architecture information
    ["lscpu"],  # CPU architecture and topology
    ["findmnt"]  # Mounted filesystems
]


###################
# NETWORKCOMMANDS #
###################

NETWORK_NORMAL = [
    ["ip", "-brief", "addr"],  # Compact interface addresses
    ["ip", "link"],  # Network interface state
    ["ip", "route"],  # Routing table
    ["ip", "neigh"],  # Neighbor cache
    ["cat", "/etc/resolv.conf"]  # DNS resolver configuration
]

NETWORK_VERBOSE = [
    ["ip", "addr"],  # Detailed interface addresses
    ["ip", "-s", "link"],  # Interface statistics
    ["ip", "route"],  # Routing table
    ["ip", "neigh"],  # Neighbor cache
    ["cat", "/etc/resolv.conf"]  # DNS resolver configuration
]


####################
# LISTENERCOMMANDS #
####################

LISTENERS_NORMAL = [
    ["ss", "-tuln"]  # Listening TCP and UDP sockets
]

LISTENERS_VERBOSE = [
    ["ss", "-tulpne"],  # Listening sockets with process and extended details
    ["ss", "-s"],  # Socket statistics
    ["ss", "-tnp", "state", "established"]  # Established TCP connections
]


################
# USERCOMMANDS #
################

USERS_NORMAL = [
    ["id"],  # Current user and group IDs
    ["who", "-uH"],  # Logged-in users and idle times
    ["w"],  # Active users and their activities
    ["last", "-n", "20"]  # Last 20 login records
]

USERS_VERBOSE = [
    ["id"],  # Current user and group IDs
    ["who", "-uH"],  # Logged-in users and idle times
    ["w"],  # Active users and their activities
    ["last", "-n", "50"],  # Last 50 login records
    ["getent", "passwd"],  # User account database
    ["getent", "group"],  # Group database
    ["loginctl", "list-sessions"],  # Login sessions
    ["lastlog"]  # Last recorded login per user
]

USERS_VERBOSE_SUDO = USERS_VERBOSE + [
    ["sudo", "lastb", "-n", "50"],  # Last 50 failed login records
    ["loginctl", "list-users"],  # Users tracked by systemd-logind
    ["sudo", "-l"],  # Current user's permitted sudo commands
    ["sudo", "passwd", "-Sa"]  # Password status of all local accounts
]


###################
# PROCESSCOMMANDS #
###################

PROCESSES_NORMAL = [
    ["ps", "-eo", "pid,user,stat,%cpu,%mem,comm", "--sort=-%cpu"]  # Processes sorted by CPU usage
]

PROCESSES_VERBOSE = PROCESSES_NORMAL + [
    ["ps", "-eo", "pid,ppid,user,stat,%cpu,%mem,comm", "--forest"],  # Process hierarchy
    ["ps", "-eo", "pid,ppid,user,group,euid,egid,args"]  # Process identities and command lines
]


###################
# SERVICECOMMANDS #
###################

SERVICES_NORMAL = [
    ["systemctl", "list-units", "--type=service", "--state=running", "--no-pager"],  # Running services
    ["systemctl", "--failed", "--type=service", "--no-pager"],  # Failed services
    ["systemctl", "list-sockets", "--all", "--no-pager"]  # Socket units
]

SERVICES_VERBOSE = SERVICES_NORMAL + [
    ["systemctl", "list-units", "--type=service", "--all", "--no-pager"],  # Loaded service units
    ["systemctl", "list-unit-files", "--type=service", "--state=enabled", "--no-pager"],  # Enabled services
    ["systemd-analyze", "security", "--no-pager"],  # Service sandboxing and exposure assessment
    ["systemd-delta", "--no-pager"],  # Local systemd configuration overrides
    ["systemctl", "--user", "list-unit-files", "--no-pager"]  # User-level unit files
]


#####################
# SCHEDULEDCOMMANDS #
#####################

SCHEDULED_NORMAL = [
    ["systemctl", "list-timers", "--all", "--no-pager"],  # Systemd timers
    ["crontab", "-l"],  # Current user's cron jobs
    ["cat", "/etc/crontab"]  # System-wide crontab
]

SCHEDULED_VERBOSE = [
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


####################
# SECURITYCOMMANDS #
####################

SECURITY_NORMAL = [
    ["aa-status"],  # AppArmor status and profiles
    ["getenforce"],  # SELinux enforcement mode
    ["getent", "group", "sudo"],  # Members of the sudo group
    ["sysctl", "kernel.randomize_va_space"],  # Address space randomization
    ["sysctl", "kernel.kptr_restrict"],  # Kernel pointer exposure restrictions
    ["sysctl", "kernel.dmesg_restrict"],  # Kernel log access restrictions
    ["sysctl", "fs.protected_hardlinks"],  # Hardlink protection
    ["sysctl", "fs.protected_symlinks"],  # Symlink protection
    ["sysctl", "net.ipv4.tcp_syncookies"],  # TCP SYN flood mitigation
    ["sysctl", "net.ipv4.icmp_echo_ignore_broadcasts"],  # Broadcast ICMP echo handling
    ["sysctl", "kernel.yama.ptrace_scope"],  # Process tracing restrictions
    ["sysctl", "kernel.unprivileged_bpf_disabled"],  # Unprivileged BPF restrictions
    ["sysctl", "fs.protected_fifos"],  # FIFO protection in sticky directories
    ["sysctl", "fs.protected_regular"]  # Regular file protection in sticky directories
]

SECURITY_VERBOSE = SECURITY_NORMAL + [
    ["stat", "/etc/passwd", "/etc/shadow", "/etc/sudoers"],  # Sensitive file metadata and permissions
    ["systemctl", "status", "ssh", "--no-pager"],  # SSH service status
    ["systemctl", "status", "fail2ban", "--no-pager"],  # Fail2ban service status
    ["lsmod"],  # Loaded kernel modules
    ["getcap", "-r", "/usr", "/opt"],  # File capabilities under selected directories
    ["getfacl", "/etc/passwd", "/etc/shadow", "/etc/sudoers"],  # Sensitive file ACLs
    ["ls", "-la", "/etc/sudoers.d"]  # Additional sudo configuration files
]

SECURITY_VERBOSE_SUDO = SECURITY_VERBOSE + [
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


###################
# PACKAGECOMMANDS #
###################

PACKAGES_NORMAL = [
    ["apt", "list", "--upgradable"],  # Available package upgrades
    ["dpkg", "--audit"],  # Incomplete or inconsistent package installations
    ["apt-cache", "policy"]  # Package sources and priorities
]

PACKAGES_VERBOSE = PACKAGES_NORMAL + [
    ["dpkg-query", "-W", "-f=${binary:Package}\t${Version}\n"],  # Installed package names and versions
    ["systemctl", "status", "unattended-upgrades", "--no-pager"],  # Automatic upgrade service status
    ["snap", "list"],  # Installed Snap packages
    ["dpkg", "-V"]  # Verify package files against available metadata
]


###############
# LOGCOMMANDS #
###############

LOGS_NORMAL = [
    ["journalctl", "-b", "-n", "100", "--no-pager"],  # Last 100 entries of current boot
    ["journalctl", "-b", "-p", "warning", "-n", "100", "--no-pager"]  # Recent warnings and higher priorities
]

LOGS_VERBOSE = LOGS_NORMAL + [
    ["journalctl", "-k", "-b", "--no-pager"],  # Kernel logs of current boot
    ["journalctl", "--disk-usage"],  # Journal disk usage
    ["journalctl", "--list-boots", "--no-pager"],  # Recorded boot sessions
    ["journalctl", "-u", "ssh", "--no-pager"],  # SSH service logs
    ["cat", "/var/log/auth.log"]  # Authentication log
]

LOGS_VERBOSE_SUDO = LOGS_NORMAL + [
    ["sudo", "journalctl", "-k", "-b", "--no-pager"],  # Privileged kernel log access
    ["sudo", "journalctl", "--disk-usage"],  # Journal disk usage with elevated privileges
    ["sudo", "journalctl", "--list-boots", "--no-pager"],  # Boot history with elevated privileges
    ["sudo", "journalctl", "-u", "ssh", "--no-pager"],  # Privileged SSH log access
    ["sudo", "cat", "/var/log/auth.log"]  # Privileged authentication log access
]
