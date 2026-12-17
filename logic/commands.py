
###########################
""" collector.status() """
###########################

STATUS_NORMAL = [
    ["hostnamectl"],
    ["uptime"],
    ["free"],
    ["df"],
    ["lsblk"],
    ["timedatectl"]
]

STATUS_VERBOSE = [
    ["hostnamectl"],
    ["uptime"],
    ["free", "-h"],
    ["df", "-h"],
    ["lsblk"],
    ["timedatectl"],
    ["uname", "-a"],
    ["lscpu"],
    ["findmnt"]
]


############################
""" collector.network() """
############################

NETWORK_NORMAL = [
    ["ip", "-brief", "addr"],
    ["ip", "link"],
    ["ip", "route"],
    ["ip", "neigh"],
    ["cat", "/etc/resolv.conf"]
]

NETWORK_VERBOSE = [
    ["ip", "addr"],
    ["ip", "-s", "link"],
    ["ip", "route"],
    ["ip", "neigh"],
    ["cat", "/etc/resolv.conf"]
]


#############################
""" collector.listeners() """
#############################

LISTENERS_NORMAL = [
    ["ss", "-tuln"]
]

LISTENERS_VERBOSE = [
    ["ss", "-tulpne"],
    ["ss", "-s"],
    ["ss", "-tnp", "state", "established"]
]


#########################
""" collector.users() """
#########################

USERS_NORMAL = [
    ["who", "-uH"],
    ["w"],
    ["last", "-n", "20"]
]

USERS_VERBOSE = [
    ["who", "-uH"],
    ["w"],
    ["last", "-n", "50"],
    ["getent", "passwd"],
    ["getent", "group"],
    ["loginctl", "list-sessions"]
]

USERS_VERBOSE_SUDO = [
    ["who", "-uH"],
    ["w"],
    ["last", "-n", "50"],
    ["sudo", "lastb", "-n", "50"],
    ["getent", "passwd"],
    ["getent", "group"],
    ["loginctl", "list-users"],
    ["loginctl", "list-sessions"]
]



#############################
""" collector.processes() """
#############################

PROCESSES_NORMAL = [
    ["ps", "-eo", "pid,user,stat,%cpu,%mem,comm", "--sort=-%cpu"]
]

PROCESSES_VERBOSE = [
    ["ps", "-eo", "pid,user,stat,%cpu,%mem,comm", "--sort=-%cpu"],
    ["ps", "-eo", "pid,ppid,user,stat,%cpu,%mem,comm", "--forest"]
]


############################
""" collector.services() """
############################

SERVICES_NORMAL = [
    ["systemctl", "list-unit-files", "--type=service", "--state=running", "--no-pager"],
    ["systemctl", "--failed", "--type=service", "--no-pager"]
]

SERVICES_VERBOSE = [
    ["systemctl", "list-units", "--type=service", "--state=running", "--no-pager"],
    ["systemctl", "--failed", "--type=service", "--no-pager"],
    ["systemctl", "list-units", "--type=service", "--all", "--no-pager"],
    ["systemctl", "list-unit-files", "--type=service", "--state=enabled", "--no-pager"]
]


#############################
""" collector.scheduled() """
#############################

SCHEDULED_NORMAL = [
    ["systemctl", "list-timers", "--all", "--no-pager"],
    ["crontab", "-l"],
    ["cat", "/etc/crontab"]
]

SCHEDULED_VERBOSE = [
    ["systemctl", "list-timers", "--all", "--no-pager"],
    ["systemctl", "list-unit-files", "--type=timer", "--no-pager"],
    ["crontab", "-l"],
    ["cat", "/etc/crontab"],
    ["run-parts", "--test", "/etc/cron.hourly"],
    ["run-parts", "--test", "/etc/cron.daily"],
    ["run-parts", "--test", "/etc/cron.weekly"],
    ["run-parts", "--test", "/etc/cron.monthly"],
    ["ls", "-l", "/etc/cron.d"]
]


############################
""" collector.security() """
############################

SECURITY_NORMAL = [
    ["aa-status"],
    ["getent", "group", "sudo"],
    ["sysctl", "kernel.randomize_va_space"],
    ["sysctl", "kernel.kptr_restrict"],
    ["sysctl", "kernel.dmesg_restrict"],
    ["sysctl", "fs.protected_hardlinks"],
    ["sysctl", "fs.protected_symlinks"],
    ["sysctl", "net.ipv4.tcp_syncookies"],
    ["sysctl", "net.ipv4.icmp_echo_ignore_broadcasts"]
]

SECURITY_VERBOSE = [
    ["aa-status"],
    ["getent", "group", "sudo"],
    ["sysctl", "kernel.randomize_va_space"],
    ["sysctl", "kernel.kptr_restrict"],
    ["sysctl", "kernel.dmesg_restrict"],
    ["sysctl", "fs.protected_hardlinks"],
    ["sysctl", "fs.protected_symlinks"],
    ["sysctl", "net.ipv4.tcp_syncookies"],
    ["sysctl", "net.ipv4.icmp_echo_ignore_broadcasts"],
    ["stat", "/etc/passwd", "/etc/shadow", "/etc/sudoers"],
    ["systemctl", "status", "ssh", "--no-pager"],
    ["systemctl", "status", "fail2ban", "--no-pager"]
]

SECURITY_VERBOSE_SUDO = [
    ["aa-status"],
    ["getent", "group", "sudo"],
    ["sysctl", "kernel.randomize_va_space"],
    ["sysctl", "kernel.kptr_restrict"],
    ["sysctl", "kernel.dmesg_restrict"],
    ["sysctl", "fs.protected_hardlinks"],
    ["sysctl", "fs.protected_symlinks"],
    ["sysctl", "net.ipv4.tcp_syncookies"],
    ["sysctl", "net.ipv4.icmp_echo_ignore_broadcasts"],
    ["stat", "/etc/passwd", "/etc/shadow", "/etc/sudoers"],
    ["systemctl", "status", "ssh", "--no-pager"],
    ["systemctl", "status", "fail2ban", "--no-pager"],
    ["sudo", "nft", "list", "ruleset"],
    ["sudo", "ufw", "status", "verbose"],
    ["sudo", "sshd", "-T"],
    ["sudo", "fail2ban-client", "status"]
]


############################
""" collector.packages() """
############################

PACKAGES_NORMAL = [
    ["apt", "list", "--upgradable"],
    ["dpkg", "--audit"],
    ["apt-cache", "policy"]
]

PACKAGES_VERBOSE = [
    ["apt", "list", "--upgradable"],
    ["dpkg", "--audit"],
    ["apt-cache", "policy"],
    ["dpkg-query", "-W", "-f=${binary:Package}\t${Version}\n"],
    ["systemctl", "status", "unattended-upgrades", "--no-pager"],
    ["snap", "list"]
]


########################
""" collector.logs() """
########################

LOGS_NORMAL = [
    ["journalctl", "-b", "-n", "100", "--no-pager"],
    ["journalctl", "-b", "-p", "warning", "-n", "100", "--no-pager"]
] 

LOGS_VERBOSE = [
    ["journalctl", "-b", "-n", "100", "--no-pager"],
    ["journalctl", "-b", "-p", "warning", "-n", "100", "--no-pager"],
    ["journalctl", "-k", "-b", "--no-pager"],
    ["journalctl", "--disk-usage"],
    ["journalctl", "--list-boots", "--no-pager"],
    ["journalctl", "-u", "ssh", "--no-pager"],
    ["cat", "/var/log/auth.log"]
]

LOGS_VERBOSE_SUDO = [
    ["sudo", "journalctl", "-b", "-n", "100", "--no-pager"],
    ["sudo", "journalctl", "-b", "-p", "warning", "-n", "100", "--no-pager"],
    ["sudo", "journalctl", "-k", "-b", "--no-pager"],
    ["sudo", "journalctl", "--disk-usage"],
    ["sudo", "journalctl", "--list-boots", "--no-pager"],
    ["sudo", "journalctl", "-u", "ssh", "--no-pager"],
    ["sudo", "cat", "/var/log/auth.log"]
]
  