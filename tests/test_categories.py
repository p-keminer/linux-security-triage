import copy
import json
import logging
from pathlib import Path

import pytest

from linux_security_triage.datastructures.enums import (
    Categories,
    CommandStatus,
    ParsingStatus,
)
from linux_security_triage.datastructures.models import (
    CollectionResult,
    CommandResult,
    ParsedReportResult,
    ReportResult,
    SystemMetaData,
)
from linux_security_triage.parser.parser import TriageParser

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def cmd():
    def command_result(
        *argv,
        data=b"",
        rc=0,
        stderr=b"",
        error="",
        status=CommandStatus.SUCCESS,
    ):
        return CommandResult(
            list(argv),
            3,
            status,
            returncode=rc,
            stdout=data,
            stderr=stderr,
            error=error,
        )

    return command_result


def parse(category, *rows, mode="VERBOSE"):
    collection = CollectionResult(
        Categories(category), f"{category.upper()} {mode}", list(rows)
    )
    report = ReportResult(
        SystemMetaData("example", "test-host", "/tmp"),  # noqa: S108
        "",
        structured=[collection],
    )
    parsed = TriageParser(report).parse()
    return parsed.data.get(category, {}), parsed.issues.get(category, {})


@pytest.mark.parametrize(
    "category, fixture, mode",
    [
        ("security", "security", "VERBOSE"),
        ("users", "users", "VERBOSE"),
        ("listeners", "listeners", "VERBOSE"),
        ("packages", "packages", "VERBOSE"),
        ("scheduled", "scheduled", "VERBOSE"),
        ("logs", "logs", "VERBOSE"),
        ("processes", "processes", "VERBOSE"),
        ("services", "services", "VERBOSE"),
        ("security", "security-sudo", "VERBOSE SUDO"),
        ("users", "users-sudo", "VERBOSE SUDO"),
        ("logs", "logs-sudo", "VERBOSE SUDO"),
    ],
    ids=[
        "security",
        "users",
        "listeners",
        "packages",
        "scheduled",
        "logs",
        "processes",
        "services",
        "security-sudo",
        "users-sudo",
        "logs-sudo",
    ],
)
def test_sample_outputs_keep_all_data_or_source_issues(
    cmd, category, fixture, mode
):
    rows = json.loads(
        (FIXTURES / f"{fixture}.json").read_text(encoding="utf-8")
    )
    results = [
        cmd(
            *row["command"],
            data=row["stdout"].encode(),
            rc=row["returncode"],
            stderr=row["stderr"].encode(),
            status=CommandStatus(row["status"])
            if row["returncode"]
            else CommandStatus.SUCCESS,
        )
        for row in rows
    ]
    before = copy.deepcopy(results)

    data, issues = parse(category, *results, mode=mode)

    assert data
    assert results == before
    assert len(data.keys() | issues.keys()) == len(results)
    assert all(
        issue["parsing_status"] != ParsingStatus.INVALID
        for issue in issues.values()
    )


def test_security_preserves_valid_settings_from_a_failed_source(cmd):
    data, issues = parse(
        "security",
        cmd(
            "sysctl",
            "kernel.some",
            rc=1,
            data=b"kernel.some = 2\n",
            stderr=b"No such file or directory",
            status=CommandStatus.UNAVAILABLE,
        ),
        cmd(
            "stat",
            "--printf=...",
            data=b"/test\0a1ff\0" + b"5\x006\x007\x008\x00",
        ),
        cmd(
            "sudo",
            "nft",
            "-j",
            "list",
            "ruleset",
            data=b'{"nftables":[{"metainfo":{"version":"1"}}]}',
        ),
        cmd(
            "sudo",
            "fail2ban-client",
            "status",
            data=b"Status\n|- Number of jail:\t2\n"
            + bytes([96])
            + b"- Jail list:\tsshd, app\n",
        ),
        cmd(
            "sudo",
            "ufw",
            "status",
            "verbose",
            data=b"Status: active\nTo    Action    From\n--    ------    ----\n22/tcp    ALLOW IN    Anywhere\n",
        ),
        cmd("sudo", "sshd", "-T", data=b"port 22\nport 2222\n"),
        cmd("sudo", "visudo", "-c", data=b"/etc/sudoers: parsed OK\n"),
    )

    assert issues == {
        "kernel_settings": {
            "command_status": "unavailable",
            "parsing_status": "success",
            "returncode": 1,
            "stderr": "No such file or directory",
        }
    }
    assert data["kernel_settings"]["kernel.some"] == 2
    assert data["file_metadata"][0]["mode"] == "0777"
    assert data["file_metadata"][0]["modified_timestamp"] == 8
    assert data["fail2ban"] == {"jail_count": 2, "jails": ["sshd", "app"]}
    assert data["ufw"]["rules"][0]["action"] == "ALLOW IN"
    assert data["sshd"]["port"] == ["22", "2222"]
    assert data["nftables"]["nftables"][0]["metainfo"]["version"] == "1"
    assert data["sudoers_validation"] == ["/etc/sudoers: parsed OK"]


def test_security_preserves_namespaced_caps_and_effective_acl_entries(cmd):
    data, issues = parse(
        "security",
        cmd(
            "getcap",
            "-n",
            "-r",
            "/usr",
            data=(
                b"/usr/bin/sample cap_net_bind_service=ep [rootid=100000]\n"
                b"/usr/bin/ping cap_net_raw=ep\n"
            ),
        ),
        cmd(
            "getfacl",
            "-n",
            "-p",
            "/srv/app",
            "/srv/cache",
            data=(
                b"# file: /srv/app\n# owner: 0\n"
                b"user::rwx\ngroup:1001:rwx\t#effective:r-x\n"
                b"mask::r-x\nother::---\n\n"
                b"# file\nuser::rw-\n"
            ),
        ),
    )

    assert data["file_capabilities"] == [
        {
            "path": "/usr/bin/sample",
            "capabilities": "cap_net_bind_service=ep",
            "root_id": 100000,
        },
        {"path": "/usr/bin/ping", "capabilities": "cap_net_raw=ep"},
    ]
    assert data["file_acls"] == [
        {
            "path": "/srv/app",
            "owner": "0",
            "entries": [
                {"kind": "user", "qualifier": "", "permissions": "rwx"},
                {
                    "kind": "group",
                    "qualifier": "1001",
                    "permissions": "rwx",
                    "effective": "r-x",
                },
                {"kind": "mask", "qualifier": "", "permissions": "r-x"},
                {"kind": "other", "qualifier": "", "permissions": "---"},
            ],
        }
    ]
    assert issues == {
        "file_acls": {
            "command_status": CommandStatus.SUCCESS,
            "parsing_status": ParsingStatus.PARTIAL,
            "returncode": 0,
        }
    }


def test_users_parses_login_history_groups_and_password_status(cmd):
    data, issues = parse(
        "users",
        cmd(
            "sudo",
            "lastb",
            "-w",
            data=b"example pts/4 192.0.2.1 2026-01-01T10:10:00+00:00 - 2026-01-01T10:10:01+00:00 (00:00)\n",
        ),
        cmd(
            "sudo",
            "passwd",
            "-Sa",
            data=b"example L 01/01/2026 0 99999 7 -1\n",
        ),
        cmd("sudo", "-l", data=b"(ALL) /bin/echo\n"),
        cmd("getent", "group", data=b"staff:x:4:x,y\n"),
        cmd("loginctl", "list-users", data=b"1000 example online\n"),
    )

    assert not issues
    assert data["failed_login_history"][0]["source"] == "192.0.2.1"
    assert data["password_status"][0]["inactive_days"] == -1
    assert data["groups"][0]["members"] == ["x", "y"]
    assert data["logind_users"][0]["uid"] == 1000


def test_users_preserves_boot_and_remote_login_details(cmd):
    data, issues = parse(
        "users",
        cmd(
            "last",
            "-w",
            "--time-format",
            "iso",
            data=(
                b"reboot system boot 6.8.0-60-generic "
                b"2025-01-02T03:04:05+00:00 still running\n"
            ),
        ),
        cmd(
            "who",
            "-u",
            data=b"operator pts/3 2025-01-02 03:06 . 1142 (192.0.2.3)\n",
        ),
        cmd(
            "lastlog",
            data=(
                b"Username Port From Latest\n"
                b"operator pts/3 192.0.2.3 Thu Jan  2 03:06:00 +0000 2025\n"
                b"backup **Never logged in**\n"
            ),
        ),
    )

    assert not issues
    assert data["login_history"] == [
        {
            "user": "reboot",
            "terminal": "system boot",
            "source": "6.8.0-60-generic",
            "login_at": "2025-01-02T03:04:05+00:00",
            "status": "still running",
        }
    ]
    assert data["login_sessions"] == [
        {
            "user": "operator",
            "service": None,
            "terminal": "pts/3",
            "login_at": "2025-01-02 03:06",
            "idle": ".",
            "pid": 1142,
            "source": "192.0.2.3",
        }
    ]
    assert data["last_login"] == [
        {
            "user": "operator",
            "terminal": "pts/3",
            "source": "192.0.2.3",
            "last_login": "Thu Jan  2 03:06:00 +0000 2025",
        },
        {"user": "backup", "last_login": None},
    ]


def test_listeners_keeps_valid_ipv6_and_established_connections(cmd):
    data, issues = parse(
        "listeners",
        cmd(
            "ss",
            "-H",
            "-O",
            "-tuln",
            data=b'tcp LISTEN 0 4096 [::]:443 [::]:* users:(("web",pid=20,fd=7)) uid:1\nbad\n',
        ),
        cmd(
            "ss",
            "-H",
            "-O",
            "-tnp",
            "state",
            "established",
            data=b"0 1 127.0.0.1:42 127.0.0.1:12\n",
        ),
    )

    assert data["listeners"][0]["local"] == {"address": "::", "port": 443}
    assert data["listeners"][0]["processes"][0]["pid"] == 20
    assert data["established_tcp"][0]["state"] == "ESTAB"
    assert issues == {
        "listeners": {
            "command_status": "success",
            "parsing_status": "partial",
            "returncode": 0,
        }
    }


def test_listeners_keep_socket_metadata_and_counters_after_truncation(cmd):
    data, issues = parse(
        "listeners",
        cmd(
            "ss",
            "-H",
            "-O",
            "-tulpne",
            data=(
                b"tcp LISTEN 0 128 127.0.0.1:8080 *:* uid:1001 ino:1423 sk:1\n"
                b"tcp LISTEN 0 128 127.0.0.1:3306 0.0.0.0"
            ),
        ),
        cmd(
            "ss",
            "-s",
            data=(
                b"Total: 7\nTCP: 4 (estab 1, closed 0)\n"
                b"Transport Total IP IPv6\nTCP 4 2 2\nRAW 1 - 1\nUDP 2 2"
            ),
        ),
    )

    assert data["listeners"] == [
        {
            "protocol": "tcp",
            "state": "LISTEN",
            "receive_queue": 0,
            "send_queue": 128,
            "local": {"address": "127.0.0.1", "port": 8080},
            "peer": {"address": "*", "port": "*"},
            "uid": 1001,
            "ino": 1423,
            "sk": "1",
            "details": "uid:1001 ino:1423 sk:1",
        }
    ]
    assert data["socket_summary"] == {
        "total": {"total": 7},
        "tcp": {"total": 4, "estab": 1, "closed": 0},
        "transports": {
            "TCP": {"total": 4, "ip": 2, "ipv6": 2},
            "RAW": {"total": 1, "ipv6": 1},
        },
    }
    assert issues == {
        "listeners": {
            "command_status": "success",
            "parsing_status": "partial",
            "returncode": 0,
        },
        "socket_summary": {
            "command_status": "success",
            "parsing_status": "partial",
            "returncode": 0,
        },
    }


def test_packages_distinguishes_empty_audit_from_missing_snap(cmd):
    data, issues = parse(
        "packages",
        cmd(
            "dpkg",
            "-V",
            data=b"??5?????? c /etc/a file\nmissing     /usr/file\n",
        ),
        cmd(
            "snap",
            "list",
            rc=None,
            status=CommandStatus.UNAVAILABLE,
            error="[Errno 2] No such file or directory: 'snap'",
        ),
        cmd("dpkg", "--audit"),
    )

    assert data["package_verification"][0]["path"] == "/etc/a file"
    assert data["package_verification"][1]["flags"] == "missing"
    assert data["package_audit"] == []
    assert issues == {
        "snaps": {
            "command_status": "unavailable",
            "parsing_status": None,
            "error": "[Errno 2] No such file or directory: 'snap'",
        }
    }


def test_packages_preserve_pins_and_valid_records_around_truncation(cmd):
    data, issues = parse(
        "packages",
        cmd(
            "apt-cache",
            "policy",
            data=(
                b"Package files:\n 100 /var/lib/dpkg/status\n"
                b"     release a=now\nPinned packages:\n"
                b"     sample -> 2.0 with priority 1001\n"
            ),
        ),
        cmd(
            "snap",
            "list",
            data=(
                b"Name Version Rev Tracking Publisher Notes\n"
                b"core22 20250102 1234 latest/stable canonical** base\n"
                b"lxd 5.21"
            ),
        ),
        cmd(
            "dpkg",
            "-V",
            data=b"missing     /usr/bin/sample\n??5?????? c",
        ),
    )

    assert data["package_policy"] == {
        "sources": [
            {
                "priority": 100,
                "source": "/var/lib/dpkg/status",
                "release": "a=now",
            }
        ],
        "pinned_packages": ["sample -> 2.0 with priority 1001"],
    }
    assert data["snaps"] == [
        {
            "name": "core22",
            "version": "20250102",
            "revision": "1234",
            "channel": "latest/stable",
            "publisher": "canonical**",
            "notes": "base",
        }
    ]
    assert data["package_verification"] == [
        {"flags": "missing", "path": "/usr/bin/sample"}
    ]
    assert issues == {
        "snaps": {
            "command_status": "success",
            "parsing_status": "partial",
            "returncode": 0,
        },
        "package_verification": {
            "command_status": "success",
            "parsing_status": "partial",
            "returncode": 0,
        },
    }


def test_scheduled_distinguishes_empty_crontab_from_missing_directory(cmd):
    data, issues = parse(
        "scheduled",
        cmd("crontab", "-l", rc=1, stderr=b"no crontab for example"),
        cmd(
            "cat",
            "/etc/crontab",
            data=b"SHELL=/bin/bash\n@reboot root echo hello\n0 1 * * * user echo bye\n",
        ),
        cmd(
            "run-parts",
            "--test",
            "/etc/cron.monthly",
            rc=1,
            stderr=b"No such file or directory",
            status=CommandStatus.UNAVAILABLE,
        ),
    )

    assert data["user_crontab"] == []
    assert data["system_crontab"][1] == {
        "schedule": "@reboot",
        "user": "root",
        "command": "echo hello",
    }
    assert issues == {
        "cron_monthly": {
            "command_status": "unavailable",
            "parsing_status": None,
            "returncode": 1,
            "stderr": "No such file or directory",
        }
    }


def test_logs_keep_journal_entries_around_a_malformed_line(cmd):
    data, issues = parse(
        "logs",
        cmd(
            "journalctl",
            "--output=json",
            "-b",
            data=(
                b'{"MESSAGE":[12,34],"TIME":null}\n\n'
                b"malformed\n[]\n"
                b'{"MESSAGE":"Reached target Multi-User System"}\n'
            ),
        ),
        cmd(
            "sudo",
            "journalctl",
            "--list-boots",
            "--output=json",
            data=b'[{"boot_id":"test"}]',
        ),
        cmd(
            "sudo",
            "cat",
            "/var/log/auth.log",
            data=b"Jan 12 12:34:12 host sshd[23]: test message\n",
        ),
    )

    assert data["journal"] == [
        {"MESSAGE": [12, 34], "TIME": None},
        {"MESSAGE": "Reached target Multi-User System"},
    ]
    assert data["boot_history"] == [{"boot_id": "test"}]
    assert data["authentication_log"][0]["pid"] == 23
    assert issues == {
        "journal": {
            "command_status": "success",
            "parsing_status": "partial",
            "returncode": 0,
        }
    }


def test_logs_keep_pidless_and_unstructured_authentication_entries(cmd):
    data, issues = parse(
        "logs",
        cmd(
            "cat",
            "/var/log/auth.log",
            data=(
                b"2025-01-02T03:06:00+00:00 host sudo: operator requested a session\n"
                b"  session audit continuation\n"
            ),
        ),
        cmd("journalctl", "--disk-usage"),
    )

    assert data == {
        "authentication_log": [
            {
                "timestamp": "2025-01-02T03:06:00+00:00",
                "host": "host",
                "program": "sudo",
                "message": "operator requested a session",
            },
            {"message": "session audit continuation"},
        ]
    }
    assert issues == {
        "journal_disk_usage": {
            "command_status": CommandStatus.SUCCESS,
            "parsing_status": ParsingStatus.INVALID,
            "returncode": 0,
        }
    }


def test_processes_preserve_command_arguments_and_numeric_usage(cmd):
    data, issues = parse(
        "processes",
        cmd(
            "ps",
            "-ww",
            "-eo",
            "pid=,ppid=,euid=,egid=,stat=,pcpu=,pmem=,comm=",
            data=b"1 0 2 3 S 2.5 0.1 a program\n",
        ),
        cmd(
            "ps",
            "-ww",
            "-eo",
            "pid=,ppid=,ruid=,rgid=,euid=,egid=,args=",
            data=b"1 0 2 3 2 3 program --arg a b\n",
        ),
    )

    assert not issues
    assert data["processes"][0]["cpu_percent"] == 2.5
    assert data["processes"][0]["command"] == "a program"
    assert data["process_identities"][0]["arguments"] == "program --arg a b"


def test_services_preserve_nested_socket_data_and_override_diff(cmd):
    data, issues = parse(
        "services",
        cmd(
            "systemctl",
            "list-sockets",
            data=b'[{"unit":"a.socket","activates":["a","b"]}]',
        ),
        cmd(
            "systemd-delta",
            data="[OVERRIDDEN] /run/a → /etc/b\n+ line\n\n1 overridden configuration files found.\n".encode(),
        ),
    )

    assert not issues
    assert data["socket_units"][0]["activates"] == ["a", "b"]
    assert data["configuration_overrides"][0]["target"] == "/etc/b"
    assert data["configuration_overrides"][0]["diff"] == ["+ line"]


def test_services_preserve_override_paths_in_partial_stdout():
    command = CommandResult(
        ["systemd-delta", "--no-pager"],
        3,
        CommandStatus.TIMEOUT,
        stdout=(
            b"[OVERRIDDEN] /etc/systemd/system/a.service"
            b" -> /usr/lib/systemd/system/a.service\n"
            b"[EXTENDED] /etc/systemd/system/b.service"
        ),
    )

    data, issues = parse("services", command)

    assert data["configuration_overrides"] == [
        {
            "status": "overridden",
            "path": "/etc/systemd/system/a.service",
            "target": "/usr/lib/systemd/system/a.service",
        },
        {"status": "extended", "path": "/etc/systemd/system/b.service"},
    ]
    assert issues == {
        "configuration_overrides": {
            "command_status": CommandStatus.TIMEOUT,
            "parsing_status": ParsingStatus.SUCCESS,
        }
    }


def test_parser_keeps_metadata_and_ignores_raw_only_report(cmd):
    metadata = SystemMetaData("example", "test-host", "/tmp/triage")  # noqa: S108
    timestamp = "2026-01-02T03:04:05+00:00"
    raw = CollectionResult(
        Categories.STATUS,
        "STATUS NORMAL",
        [
            cmd("cat", "/etc/os-release", data=b"ID=ignored"),
        ],
    )

    assert TriageParser(
        ReportResult(metadata, timestamp, raw=[raw])
    ).parse() == ParsedReportResult(metadata, timestamp)


@pytest.mark.parametrize("category", list(Categories))
def test_unsupported_command_is_logged_without_fabricating_data(
    cmd, category, caplog
):
    with caplog.at_level(logging.DEBUG, logger=TriageParser.__module__):
        data, issues = parse(
            category,
            cmd("no_such_tool", rc=127, status=CommandStatus.FAILED),
            mode="NORMAL",
        )

    assert not data
    assert issues == {
        "no_such_tool": {
            "command_status": CommandStatus.FAILED,
            "parsing_status": ParsingStatus.UNSUPPORTED,
            "returncode": 127,
        }
    }
    messages = [record.getMessage() for record in caplog.records]
    assert len(messages) == 1
    assert "unsupported command" in messages[0]
    assert "no_such_tool" in messages[0]
