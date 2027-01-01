import errno
import logging
import os
import shlex
import subprocess

import pytest

from linux_security_triage.datastructures.commands import SSH_UNIT_PROBE
from linux_security_triage.datastructures.dictionaries import COMMANDS
from linux_security_triage.datastructures.enums import (
    Categories,
    CommandStatus,
    ParsingStatus,
)
from linux_security_triage.datastructures.models import (
    CollectionResult,
    CommandResult,
    ParsingResult,
    ReportResult,
    SystemMetaData,
)
from linux_security_triage.helper.parser_helper import get_status_key
from linux_security_triage.logic.collector import Collector
from linux_security_triage.parser.parser import TriageParser
from tests.system_commands import (
    command_key,
    completed,
    tool_path,
    with_locale_response,
)

# COLLECTOR


@pytest.fixture
def debian_sources(monkeypatch):
    monkeypatch.setattr(
        "platform.freedesktop_os_release",
        lambda: {"ID": "debian", "ID_LIKE": "debian"},
    )
    monkeypatch.setattr(
        Collector, "get_auth_log_path", lambda _: "/var/log/auth.log"
    )


def configured_collector(verbose=False, sudo=False):
    instance = Collector()
    instance.init(verbose, sudo)
    return instance


@pytest.mark.parametrize(
    "locales, expected",
    [
        (b"C\nC.utf8\nPOSIX\n", "C.UTF-8"),
        (b"C\nC.UTF-8\nPOSIX\n", "C.UTF-8"),
        (b"C\nPOSIX\n", "C"),
    ],
    ids=["compact-utf8", "utf8", "posix-only"],
)
def test_collector_applies_the_available_locale(
    system_commands, locales, expected
):
    command = ["locale", "charmap"]
    system_commands.side_effect = [
        completed([tool_path("locale"), "-a"], locales),
        completed(
            [tool_path("locale"), "charmap"],
            b"UTF-8\n" if expected == "C.UTF-8" else b"ANSI_X3.4-1968\n",
        ),
    ]

    result = configured_collector().execute_command(command)

    assert result.status == CommandStatus.SUCCESS
    probe, execution = system_commands.call_args_list
    assert command_key(probe.args[0]) == ("locale", "-a")
    assert probe.kwargs["env"]["LC_ALL"] == "C"
    assert execution.kwargs["env"]["LC_ALL"] == expected
    assert execution.kwargs["env"]["LANG"] == expected


@pytest.mark.parametrize(
    "probe",
    [
        completed([tool_path("locale"), "-a"], returncode=1),
        FileNotFoundError("locale"),
        subprocess.TimeoutExpired(["locale", "-a"], 3),
    ],
    ids=["exit-error", "missing-tool", "timeout"],
)
def test_collector_falls_back_to_c_when_locale_probe_fails(
    system_commands, probe
):
    system_commands.side_effect = [probe]

    assert configured_collector().env["LC_ALL"] == "C"


def test_identical_commands_are_cached_across_profiles(
    monkeypatch, system_commands
):
    shared = ["cat", "/etc/resolv.conf"]
    monkeypatch.setenv("LC_ALL", "fr_FR.UTF-8")
    monkeypatch.setenv("LANGUAGE", "de:fr")
    monkeypatch.setenv("TRIAGE_TEST_INHERITED", "kept")

    @with_locale_response
    def respond(command, **kwargs):
        key = command_key(command)
        stdout = b"nameserver 192.0.2.1\n" if key == tuple(shared) else b"[]"
        return completed(command, stdout)

    system_commands.side_effect = respond
    collector = configured_collector()
    raw = collector.collect(Categories.NETWORK, "raw")
    structured = collector.collect(Categories.NETWORK, "structured")
    raw_dns = next(
        result for result in raw.results if result.command == shared
    )
    structured_dns = next(
        result for result in structured.results if result.command == shared
    )

    assert raw_dns == structured_dns
    calls = [
        call
        for call in system_commands.call_args_list
        if command_key(call.args[0])[0] != "locale"
    ]
    assert (
        sum(command_key(call.args[0]) == tuple(shared) for call in calls) == 1
    )
    for call in calls:
        env = call.kwargs["env"]
        assert env["LC_ALL"] == "C.UTF-8"
        assert env["TRIAGE_TEST_INHERITED"] == "kept"
        assert "LANGUAGE" not in env
    assert os.environ["LC_ALL"] == "fr_FR.UTF-8"
    assert os.environ["LANGUAGE"] == "de:fr"


@pytest.mark.parametrize("profile", ["raw", "structured"])
@pytest.mark.parametrize(
    "verbose, sudo, mode",
    [
        (False, False, "normal"),
        (True, False, "verbose"),
        (True, True, "verbose_sudo"),
    ],
    ids=["normal", "verbose", "sudo-verbose"],
)
def test_collect_all_selects_the_right_commands_in_every_category(
    system_commands, profile, verbose, sudo, mode, *, debian_sources
):
    system_commands.side_effect = lambda command, **options: completed(command)
    collections = configured_collector(verbose=verbose, sudo=sudo).collect_all(
        profile
    )

    assert [collection.category for collection in collections] == list(
        Categories
    )
    for collection in collections:
        variants = COMMANDS[profile][collection.category]
        selected = mode if mode in variants else "verbose"
        assert [result.command for result in collection.results] == variants[
            selected
        ]
        assert (
            collection.title
            == f"{collection.category.upper()} {selected.upper().replace('_', ' ')}"
        )


EXPECTED_RAW_NORMAL = {
    Categories.STATUS: (
        "hostnamectl",
        "uptime",
        "free",
        "df",
        "lsblk",
        "timedatectl",
    ),
    Categories.NETWORK: (
        "ip -brief addr",
        "ip link",
        "ip route",
        "ip neigh",
        "cat /etc/resolv.conf",
    ),
    Categories.LISTENERS: ("ss -tuln",),
    Categories.USERS: ("id", "who -uH", "w", "last -n 20"),
    Categories.PROCESSES: (
        "ps -eo pid,user,stat,%cpu,%mem,comm --sort=-%cpu",
    ),
    Categories.SERVICES: (
        "systemctl list-units --type=service --state=running --no-pager",
        "systemctl --failed --type=service --no-pager",
        "systemctl list-sockets --all --no-pager",
    ),
    Categories.SCHEDULED: (
        "systemctl list-timers --all --no-pager",
        "crontab -l",
        "cat /etc/crontab",
    ),
    Categories.SECURITY: (
        "aa-status",
        "getenforce",
        "getent group sudo wheel",
        "sysctl kernel.randomize_va_space kernel.kptr_restrict "
        "kernel.dmesg_restrict fs.protected_hardlinks fs.protected_symlinks "
        "net.ipv4.tcp_syncookies net.ipv4.icmp_echo_ignore_broadcasts "
        "kernel.yama.ptrace_scope kernel.unprivileged_bpf_disabled "
        "fs.protected_fifos fs.protected_regular",
    ),
    Categories.PACKAGES: (
        "apt list --upgradable",
        "dpkg --audit",
        "apt-cache policy",
    ),
    Categories.LOGS: (
        "journalctl -b -n 100 --no-pager",
        "journalctl -b -p warning -n 100 --no-pager",
    ),
}

VERBOSE_RAW_REPLACEMENTS = {
    "free": "free -h",
    "df": "df -h",
    "ip -brief addr": "ip addr",
    "ip link": "ip -s link",
    "ss -tuln": "ss -tulpne",
    "last -n 20": "last -n 50",
}

VERBOSE_RAW_ADDITIONS = {
    Categories.STATUS: ("uname -a", "lscpu", "findmnt"),
    Categories.LISTENERS: ("ss -s", "ss -tnp state established"),
    Categories.USERS: (
        "getent passwd",
        "getent group",
        "loginctl list-sessions",
        "lastlog",
    ),
    Categories.PROCESSES: (
        "ps -eo pid,ppid,user,stat,%cpu,%mem,comm --forest",
        "ps -eo pid,ppid,user,group,euid,egid,args",
    ),
    Categories.SERVICES: (
        "systemctl list-units --type=service --all --no-pager",
        "systemctl list-unit-files --type=service --state=enabled --no-pager",
        "systemd-analyze security --no-pager",
        "systemd-delta --no-pager",
        "systemctl --user list-unit-files --no-pager",
    ),
    Categories.SCHEDULED: (
        "systemctl list-unit-files --type=timer --no-pager",
        "run-parts --test /etc/cron.hourly",
        "run-parts --test /etc/cron.daily",
        "run-parts --test /etc/cron.weekly",
        "run-parts --test /etc/cron.monthly",
        "ls -l /etc/cron.d",
        "ls -la /etc/profile.d",
    ),
    Categories.SECURITY: (
        "stat /etc/passwd /etc/shadow /etc/sudoers",
        "systemctl status ssh.service --no-pager",
        "systemctl status fail2ban --no-pager",
        "lsmod",
        "getcap -n -r /usr /opt",
        "getfacl /etc/passwd /etc/shadow /etc/sudoers",
        "ls -la /etc/sudoers.d",
    ),
    Categories.PACKAGES: (
        "dpkg-query -W '-f=${binary:Package}\t${Version}\t"
        "${db:Status-Status}\t${Architecture}\n'",
        "systemctl status unattended-upgrades --no-pager",
        "snap list",
        "dpkg -V",
    ),
    Categories.LOGS: (
        "journalctl -k -b --no-pager",
        "journalctl --disk-usage",
        "journalctl --list-boots --no-pager",
        "journalctl -u ssh.service --no-pager",
        "cat /var/log/auth.log",
    ),
}

SUDO_RAW_ADDITIONS = {
    Categories.USERS: (
        "sudo lastb -n 50",
        "loginctl list-users",
        "sudo -l",
        "sudo passwd -Sa",
    ),
    Categories.SECURITY: (
        "sudo nft list ruleset",
        "sudo ufw status verbose",
        "sudo sshd -T",
        "sudo fail2ban-client status",
        "sudo find / -xdev -type f -perm -4000",
        "sudo find / -xdev -type f -perm -2000",
        "sudo find / -xdev -type f -perm -0002",
        "sudo find / -xdev -type d -perm -0002",
        "sudo visudo -c",
    ),
}


@pytest.mark.parametrize("category", list(Categories))
@pytest.mark.parametrize(
    "verbose, sudo",
    [(False, False), (True, False), (True, True)],
    ids=["normal", "verbose", "sudo-verbose"],
)
def test_raw_profiles_cover_expected_commands(
    system_commands, category, verbose, sudo, debian_sources
):
    expected = EXPECTED_RAW_NORMAL[category]
    if verbose:
        expected = tuple(
            VERBOSE_RAW_REPLACEMENTS.get(command, command)
            for command in expected
        ) + VERBOSE_RAW_ADDITIONS.get(category, ())
    if sudo:
        expected += SUDO_RAW_ADDITIONS.get(category, ())
    if sudo and category == Categories.LOGS:
        expected = tuple(f"sudo {command}" for command in expected)
    if sudo and category == Categories.LISTENERS:
        expected = (
            "sudo ss -tulpne",
            "ss -s",
            "sudo ss -tnp state established",
        )
    if sudo and category == Categories.SECURITY:
        expected = tuple(
            f"sudo {command}"
            if command in ("aa-status", "ls -la /etc/sudoers.d")
            else command
            for command in expected
        )

    system_commands.side_effect = lambda command, **options: completed(command)
    collection = configured_collector(verbose=verbose, sudo=sudo).collect(
        category, "raw"
    )

    actual = [tuple(result.command) for result in collection.results]
    assert set(actual) == {tuple(shlex.split(command)) for command in expected}
    assert len(actual) == len(expected)
    executed = [
        ("sudo", "-n", *command[1:]) if command[0] == "sudo" else command
        for command in actual
    ]
    assert [
        key
        for call in system_commands.call_args_list
        if (key := command_key(call.args[0]))[0] != "locale"
    ] == (
        [tuple(SSH_UNIT_PROBE)]
        if any("ssh.service" in argv for argv in actual)
        else []
    ) + executed


def test_sudo_command_keeps_its_arguments_and_is_only_run_once(
    system_commands,
):
    command = ["sudo", "journalctl", "--disk-usage"]
    original = command.copy()
    executed = [
        tool_path("sudo"),
        "-n",
        tool_path("journalctl"),
        "--disk-usage",
    ]
    system_commands.side_effect = [
        completed([tool_path("locale"), "-a"], b"C.utf8\n"),
        completed(executed, b"ok\n"),
    ]
    collector = configured_collector(verbose=True, sudo=True)

    result = collector.run_collection(
        "LOGS VERBOSE SUDO", [command, command], Categories.LOGS
    )

    assert len(result.results) == 2
    assert result.results[0] is result.results[1]
    assert command == original
    assert result.results[0].command == original
    assert set(collector.executed_commands) == {tuple(original)}
    assert collector.executed_commands[tuple(original)] is result.results[0]
    assert system_commands.call_count == 2
    assert system_commands.call_args.args[0] == executed
    assert system_commands.call_args.kwargs["env"]["LC_ALL"] == "C.UTF-8"
    assert system_commands.call_args.kwargs["timeout"] == 15


def test_sudo_structured_journal_keeps_json_arguments(
    system_commands, debian_sources
):
    modes = COMMANDS["structured"][Categories.LOGS]
    boot, warnings = modes["normal"]
    original = [command.copy() for command in modes["verbose_sudo"]]
    system_commands.side_effect = lambda command, **options: completed(command)
    collector = configured_collector(verbose=True, sudo=True)

    result = collector.collect(Categories.LOGS, "structured")

    assert modes["verbose_sudo"] == original
    assert [entry.command for entry in result.results] == original
    assert boot[-3:] == ["-b", "-n", "100"]
    assert warnings[-5:] == ["-b", "-p", "warning", "-n", "100"]
    calls = [
        command_key(call.args[0]) for call in system_commands.call_args_list
    ]
    for query in (boot, warnings):
        assert query[0] == "journalctl"
        assert "--output=json" in query
        assert any(option.startswith("--output-fields=") for option in query)
        assert calls.count(("sudo", "-n", *query)) == 1
        assert tuple(query) not in calls


def test_sudo_without_cached_authorization_is_denied(system_commands):
    command = ["sudo", "journalctl", "--disk-usage"]
    executed = [
        tool_path("sudo"),
        "-n",
        tool_path("journalctl"),
        "--disk-usage",
    ]
    stderr = b"sudo: a password is required\n"
    system_commands.side_effect = [
        completed([tool_path("locale"), "-a"], b"C\n"),
        completed(executed, stderr=stderr, returncode=1),
    ]

    result = configured_collector(verbose=True, sudo=True).execute_command(
        command
    )

    assert system_commands.call_args.args[0] == executed
    assert result.command == command
    assert result.status == CommandStatus.DENIED
    assert result.returncode == 1
    assert result.stderr == stderr


@pytest.mark.parametrize(
    "exception, expected_status",
    [
        (FileNotFoundError("getfacl not found"), CommandStatus.UNAVAILABLE),
        (PermissionError("Permission denied"), CommandStatus.DENIED),
        (OSError(errno.EIO, "Input/output error"), CommandStatus.FAILED),
    ],
    ids=["missing", "permission-denied", "io-error"],
)
def test_collector_classifies_execution_errors(
    system_commands, exception, expected_status
):
    command = ["getfacl", "/etc/sudoers"]

    @with_locale_response
    def execute(argv, **options):
        raise exception

    system_commands.side_effect = execute

    result = configured_collector().execute_command(command)

    assert result.command == command
    assert result.status == expected_status
    assert result.returncode is None
    assert result.error == str(exception)
    assert result.stdout == b""


def test_collector_keeps_partial_stdout_and_stderr_on_timeout(system_commands):
    command = ["journalctl", "-b", "--output=json"]
    data = b'{"MESSAGE":"service started"}\n'
    warning = b"Failed to read one journal file\n"

    @with_locale_response
    def execute(argv, **options):
        raise subprocess.TimeoutExpired(
            argv, options["timeout"], output=data, stderr=warning
        )

    system_commands.side_effect = execute

    result = configured_collector().execute_command(command)

    assert result.status == CommandStatus.TIMEOUT
    assert result.timeout == 15
    assert result.returncode is None
    assert result.stdout == data
    assert result.stderr == warning


@pytest.mark.parametrize(
    "command, stderr, status",
    [
        (
            ["crontab", "-l"],
            b"no crontab for example\n",
            CommandStatus.SUCCESS,
        ),
        (
            ["cat", "/var/log/auth.log"],
            b"cat: /var/log/auth.log: Permission denied\n",
            CommandStatus.DENIED,
        ),
        (
            ["cat", "/var/log/auth.log"],
            b"cat: /var/log/auth.log: No such file or directory\n",
            CommandStatus.UNAVAILABLE,
        ),
        (
            ["systemctl", "show", "ssh.service"],
            b"Failed to connect to bus\n",
            CommandStatus.FAILED,
        ),
    ],
    ids=[
        "no-crontab",
        "auth-log-denied",
        "auth-log-missing",
        "systemd-offline",
    ],
)
def test_collector_classifies_real_command_diagnostics(
    system_commands, command, stderr, status
):
    @with_locale_response
    def respond(argv, **options):
        assert command_key(argv) == tuple(command)
        return completed(argv, stderr=stderr, returncode=1)

    system_commands.side_effect = respond
    result = configured_collector().execute_command(command)

    assert result.status == status
    assert result.returncode == 1
    assert result.stderr == stderr


# PARSER DIAGNOSTICS


def parse_output(category, argv, data):
    command = CommandResult(argv, 3, CommandStatus.SUCCESS, 0, stdout=data)
    collection = CollectionResult(category, "TEST", [command])
    report = ReportResult(
        SystemMetaData("example", "test-host", "/tmp"),  # noqa: S108
        "",
        structured=[collection],
    )
    return TriageParser(report).parse()


def test_key_value_parser_distinguishes_empty_config_and_invalid_lines(
    parser, caplog
):
    with caplog.at_level(logging.DEBUG, logger=TriageParser.__module__):
        assert parser.parse_key_value(b"  # comment\n\n") == ParsingResult(
            {}, ParsingStatus.SUCCESS
        )
        assert not caplog.records
        assert parser.parse_key_value(
            b"  # comment\nmissing delimiter\n"
        ) == ParsingResult(None, ParsingStatus.INVALID)

    assert len(caplog.records) == 1
    assert "line 2" in caplog.records[0].getMessage()


def test_key_value_parser_preserves_valid_values_around_a_malformed_line(
    parser, caplog
):
    data = b'INVALID\n KEY = "a=b" \n EMPTY= \n VALUE = one\nVALUE=two\n'

    with caplog.at_level(logging.DEBUG, logger=TriageParser.__module__):
        result = parser.parse_key_value(data)

    assert result == ParsingResult(
        {"KEY": '"a=b"', "EMPTY": "", "VALUE": "two"}, ParsingStatus.PARTIAL
    )
    assert len(caplog.records) == 1


@pytest.mark.parametrize("key", ["os_release", "time_settings"])
def test_comment_only_status_output_is_not_reported_as_a_failure(key):
    argv = next(
        cmd
        for cmd in COMMANDS["structured"]["status"]["normal"]
        if get_status_key(cmd) == key
    )

    parsed = parse_output(Categories.STATUS, argv, b"# only a comment\n")
    malformed = parse_output(Categories.STATUS, argv, b"missing delimiter\n")

    assert parsed.data == {Categories.STATUS: {key: {}}}
    assert not parsed.issues
    assert not malformed.data
    assert (
        malformed.issues[Categories.STATUS][key]["parsing_status"]
        == ParsingStatus.INVALID
    )


@pytest.mark.parametrize(
    "argv, stdout, context",
    [
        (
            ["cat", "/proc/uptime", "/proc/loadavg"],
            b"0.0 0.0\n",
            "Uptime/load lines",
        ),
        (["uname", "-srm"], b"Linux release\n", "uname -srm fields"),
        (
            ["free", "-b"],
            b"total used free\nMem: 10 2\n",
            "free fields in Mem row",
        ),
        (
            ["df", "-B1", "--output=size,used,avail,pcent,target"],
            b"1B-blocks Used Avail Use% Mounted on\n20 10 10 50%\n",
            "df row fields",
        ),
    ],
    ids=["uptime", "uname", "memory", "disk"],
)
def test_truncated_status_output_is_reported_once(
    argv, stdout, context, caplog
):
    with caplog.at_level(logging.DEBUG, logger=TriageParser.__module__):
        parsed = parse_output(Categories.STATUS, argv, stdout)

    assert not parsed.data
    assert len(caplog.records) == 1
    assert context in caplog.records[0].getMessage()


@pytest.mark.parametrize(
    "category, argv, key",
    [
        (Categories.STATUS, ["hostnamectl", "--json=short"], "hostname"),
        (Categories.NETWORK, ["ip", "-j", "address", "show"], "interfaces"),
    ],
    ids=["hostnamectl", "ip"],
)
def test_truncated_json_records_a_single_parser_failure(
    category, argv, key, caplog
):
    with caplog.at_level(logging.DEBUG, logger=TriageParser.__module__):
        parsed = parse_output(category, argv, b"[")

    assert not parsed.data
    assert parsed.issues[category][key] == {
        "command_status": CommandStatus.SUCCESS,
        "parsing_status": ParsingStatus.INVALID,
        "returncode": 0,
    }
    assert len(caplog.records) == 1
    assert "parsing failed" in caplog.records[0].getMessage()


@pytest.mark.parametrize(
    "data",
    [b"one\0two\0three\0unfinished", b"one\0two\0three\0"],
    ids=["truncated", "missing-field"],
)
def test_incomplete_nul_record_reports_once(parser, data, caplog):
    with caplog.at_level(logging.DEBUG, logger=TriageParser.__module__):
        assert parser.parse_nul(data, 2) == ParsingResult(
            [[b"one", b"two"]], ParsingStatus.PARTIAL
        )

    assert len(caplog.records) == 1
