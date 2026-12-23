import copy
import logging

import pytest

from linux_security_triage.datastructures.dictionaries import COMMANDS
from linux_security_triage.datastructures.enums import (
    Categories,
    CommandStatus,
    ParsingStatus,
)
from linux_security_triage.datastructures.models import (
    CollectionResult,
    CommandResult,
    ParsedReportResult,
    ParsingResult,
    ReportResult,
    SystemMetaData,
)
from linux_security_triage.helper import parser_helper
from linux_security_triage.parser.parser import TriageParser

SUCCESS = ParsingStatus.SUCCESS
PARTIAL = ParsingStatus.PARTIAL
INVALID = ParsingStatus.INVALID


@pytest.mark.parametrize("category", list(Categories))
def test_structured_sources_keep_an_issue_when_a_tool_is_unavailable(category):
    get_key = getattr(parser_helper, f"get_{category.value}_key")
    metadata = SystemMetaData("example", "test-host", "/tmp")  # noqa: S108

    for mode, commands in COMMANDS["structured"][category].items():
        keys = {get_key(command) for command in commands}
        assert None not in keys, (category, mode)

        results = [
            CommandResult(command, 3, CommandStatus.UNAVAILABLE)
            for command in commands
        ]
        collection = CollectionResult(category, mode, results)
        parsed = TriageParser(
            ReportResult(metadata, "", structured=[collection])
        ).parse()

        assert not parsed.data
        assert parsed.issues.get(category, {}) == {
            key: {
                "command_status": CommandStatus.UNAVAILABLE,
                "parsing_status": None,
            }
            for key in keys
        }


@pytest.mark.parametrize(
    "method_name, args, good, separator",
    [
        pytest.param(
            "parse_properties",
            (),
            b"Id=example\nMainPID=43",
            b"\n\n",
            id="systemctl-show",
        ),
        pytest.param(
            "parse_kernel_modules", (), b"dummy 12 1 mod", b"\n", id="lsmod"
        ),
        pytest.param(
            "parse_file_capabilities",
            (),
            b"/file cap_net_raw=ep",
            b"\n",
            id="getcap",
        ),
        pytest.param(
            "parse_file_acls",
            (),
            b"# file: a\nuser::rw-",
            b"\n\n",
            id="getfacl",
        ),
        pytest.param(
            "parse_sudo_group", (), b"sudo:x:27:a,b", b"\n", id="sudo-group"
        ),
        pytest.param(
            "parse_account_database",
            (),
            b"name:x:1:2:descr:/home/name:/bin/sh",
            b"\n",
            id="passwd",
        ),
        pytest.param(
            "parse_account_database", (True,), b"name:x:1:a", b"\n", id="group"
        ),
        pytest.param(
            "parse_login_history",
            (),
            b"abc pts/1 2026-03-20T13:29:00+00:00 still logged in",
            b"\n",
            id="last",
        ),
        pytest.param(
            "parse_user_sessions",
            ("who",),
            b"a pts/1 2026-03-20 13:15 . 64",
            b"\n",
            id="who",
        ),
        pytest.param(
            "parse_user_sessions",
            ("w",),
            b"a pts/1 - 14:02 6 1 4 a command",
            b"\n",
            id="w",
        ),
        pytest.param(
            "parse_user_sessions",
            ("list-users",),
            b"1 name online",
            b"\n",
            id="loginctl-users",
        ),
        pytest.param(
            "parse_user_sessions",
            ("list-sessions",),
            b"3 4 a - pts/1",
            b"\n",
            id="loginctl-sessions",
        ),
        pytest.param(
            "parse_last_login",
            (),
            b"name  **Never logged in**",
            b"\n",
            id="lastlog",
        ),
        pytest.param(
            "parse_password_status",
            (),
            b"a P 01/01/2026 0 99999 7 -1",
            b"\n",
            id="password-status",
        ),
        pytest.param(
            "parse_socket_rows",
            (False,),
            b"tcp LISTEN 1 20 [::]:1 *:*",
            b"\n",
            id="ss-listeners",
        ),
        pytest.param(
            "parse_socket_rows",
            (True,),
            b"0 1 127.0.0.1:42 127.0.0.1:12",
            b"\n",
            id="ss-established",
        ),
        pytest.param(
            "parse_package_upgrades",
            (),
            b"test/stable 1.0 all",
            b"\n",
            id="apt-upgrades",
        ),
        pytest.param(
            "parse_installed_packages",
            (),
            b"test\t1.1\tinstalled\tamd64",
            b"\n",
            id="dpkg-query",
        ),
        pytest.param(
            "parse_snap_packages",
            (),
            b"a 1.0 3 stable author -",
            b"\n",
            id="snap-list",
        ),
        pytest.param(
            "parse_package_verification",
            (),
            b"missing /usr/test",
            b"\n",
            id="dpkg-verify",
        ),
        pytest.param(
            "parse_crontab",
            (True,),
            b"@reboot root echo ok",
            b"\n",
            id="system-crontab",
        ),
        pytest.param(
            "parse_crontab",
            (False,),
            b"0 12 * * * echo hi",
            b"\n",
            id="user-crontab",
        ),
        pytest.param(
            "parse_process_rows", (), b"1 0 2 3 S 2.5 0.1 abc", b"\n", id="ps"
        ),
        pytest.param(
            "parse_process_rows",
            (True,),
            b"1 0 2 3 2 3 abc",
            b"\n",
            id="ps-identities",
        ),
        pytest.param("parse_ndjson", (), b'{"a":1}', b"\n", id="journalctl"),
    ],
)
def test_record_parsers_keep_valid_rows_after_a_damaged_record(
    parser, caplog, *, method_name, args, good, separator
):
    parse = getattr(parser, method_name)
    broken = b"incomplete"

    with caplog.at_level(logging.DEBUG, logger=TriageParser.__module__):
        success = parse(good, *args)
        assert success.status is SUCCESS
        assert len(success.data) == 1
        assert parse(b"", *args) == ParsingResult([], SUCCESS)
        assert not caplog.records

        assert parse(
            separator.join([good, broken, good]), *args
        ) == ParsingResult(success.data * 2, PARTIAL)

    assert [record.levelno for record in caplog.records] == [logging.DEBUG]
    assert parse(broken, *args) == ParsingResult(None, INVALID)
    assert parse(good, *args) == success


@pytest.mark.parametrize(
    "metadata, fields",
    [
        (True, [b"/abc", b"81a4", b"1", b"2", b"3", b"4"]),
        (False, [b"f", b"644", b"a", b"b", b"/abc"]),
    ],
    ids=["stat", "find"],
)
def test_nul_records_keep_complete_entries_after_truncated_output(
    parser, caplog, metadata, fields
):
    good = b"\0".join(fields) + b"\0"
    success = parser.parse_file_records(good, metadata)

    assert success.status is SUCCESS
    assert success.data[0]["path"] == "/abc"
    assert parser.parse_file_records(b"", metadata) == ParsingResult(
        [], SUCCESS
    )

    for broken in (good[:-1], good.replace(b"/abc", b"\xff")):
        caplog.clear()
        with caplog.at_level(logging.DEBUG, logger=TriageParser.__module__):
            assert parser.parse_file_records(
                good + broken, metadata
            ) == ParsingResult(success.data, PARTIAL)

        assert [record.levelno for record in caplog.records] == [logging.DEBUG]
        assert parser.parse_file_records(broken, metadata) == ParsingResult(
            None, INVALID
        )


@pytest.mark.parametrize(
    "name, good, broken, empty",
    [
        ("parse_os_release", b'ID="test"', b"bad", {}),
        ("parse_kernel_settings", b"kernel.example=2", b"bad", {}),
        (
            "parse_fail2ban_status",
            b"Jail list: test",
            b"Number of jail: abc",
            {},
        ),
        ("parse_dns", b"nameserver 192.0.2.1", b"nameserver", {}),
        ("parse_sshd_config", b"port 22", b"malformed", {}),
        (
            "parse_ufw_status",
            b"Status: inactive",
            b"bad",
            {"settings": {}, "rules": []},
        ),
        (
            "parse_package_policy",
            b"100 testing",
            b"bad",
            {"sources": [], "pinned_packages": []},
        ),
        ("parse_socket_summary", b"Total: 12", b"bad", {}),
        (
            "parse_systemd_overrides",
            b"[OVERRIDDEN] /run/example -> /etc/example",
            b"bad",
            [],
        ),
    ],
    ids=[
        "os-release",
        "sysctl",
        "fail2ban",
        "resolv-conf",
        "sshd",
        "ufw",
        "apt-policy",
        "ss-summary",
        "systemd-delta",
    ],
)
def test_parsers_distinguish_empty_partial_and_invalid_output(
    parser, name, good, broken, empty
):
    parse = getattr(parser, name)
    success = parse(good)

    assert parse(b"") == ParsingResult(empty, SUCCESS)
    assert success.status is SUCCESS
    assert parse(broken + b"\n" + good) == ParsingResult(success.data, PARTIAL)
    assert parse(broken) == ParsingResult(None, INVALID)


@pytest.mark.parametrize(
    "method_name",
    [
        "parse_lines",
        "parse_selinux_mode",
        "parse_journal_disk_usage",
        "parse_identity",
        "parse_authentication_log",
        "parse_uptime_load",
        "parse_sshd_config",
        "parse_kernel",
        "parse_file_acls",
    ],
)
def test_non_utf8_command_output_has_a_single_diagnostic(
    parser, caplog, method_name
):
    with caplog.at_level(logging.DEBUG, logger=TriageParser.__module__):
        assert getattr(parser, method_name)(b"\xff") == ParsingResult(
            None, INVALID
        )

    assert [record.levelno for record in caplog.records] == [logging.DEBUG]


def test_report_preserves_command_and_parsing_status_separately():
    collection = CollectionResult(
        Categories.STATUS,
        "STATUS NORMAL",
        [
            CommandResult(
                ["cat", "/etc/os-release"],
                3,
                CommandStatus.SUCCESS,
                0,
                stdout=b"bad\nID=ubuntu",
            ),
            CommandResult(
                ["free", "-b"], 3, CommandStatus.SUCCESS, 0, stdout=b"broken"
            ),
            CommandResult(
                ["hostnamectl", "--json=short"],
                3,
                CommandStatus.SUCCESS,
                0,
                stdout=b"{}",
            ),
            CommandResult(
                ["uname", "-srm"],
                3,
                CommandStatus.TIMEOUT,
                stdout=b"Linux 6.1 amd64",
            ),
            CommandResult(
                ["timedatectl", "show"], 3, CommandStatus.UNAVAILABLE
            ),
        ],
    )
    metadata = SystemMetaData("example", "test-host", "/tmp")  # noqa: S108
    parser = TriageParser(
        ReportResult(metadata, "first", structured=[collection])
    )
    before = copy.deepcopy(collection)
    report = parser.parse()

    assert report.data["status"] == {
        "os_release": {"ID": "ubuntu"},
        "hostname": {},
        "kernel": {"name": "Linux", "release": "6.1", "architecture": "amd64"},
    }
    assert report.issues["status"] == {
        "os_release": {"parsing_status": PARTIAL, "command_status": "success"},
        "memory": {"parsing_status": INVALID, "command_status": "success"},
        "kernel": {"parsing_status": SUCCESS, "command_status": "timeout"},
        "time_settings": {
            "parsing_status": None,
            "command_status": "unavailable",
        },
    }
    assert collection == before

    parser.set_result(ReportResult(metadata, "second"))
    second = parser.parse()
    assert second == ParsedReportResult(metadata, "second")
    assert report.timestamp == "first"
    assert (
        report.issues["status"]["kernel"]["command_status"]
        == CommandStatus.TIMEOUT
    )


def test_combined_report_keeps_categories_separate():
    status = CollectionResult(
        Categories.STATUS,
        "STATUS NORMAL",
        [
            CommandResult(
                ["cat", "/etc/os-release"],
                3,
                CommandStatus.SUCCESS,
                0,
                stdout=b"ID=ubuntu",
            ),
        ],
    )
    network = CollectionResult(
        Categories.NETWORK,
        "NETWORK NORMAL",
        [
            CommandResult(
                ["cat", "/etc/resolv.conf"],
                3,
                CommandStatus.SUCCESS,
                0,
                stdout=b"nameserver 192.0.2.1\n",
            ),
        ],
    )
    report = ReportResult(
        SystemMetaData("example", "test-host", "/tmp"),  # noqa: S108
        "",
        structured=[status, network],
    )

    parsed = TriageParser(report).parse()

    assert parsed.data == {
        Categories.STATUS: {"os_release": {"ID": "ubuntu"}},
        Categories.NETWORK: {"dns": {"nameservers": ["192.0.2.1"]}},
    }
    assert not parsed.issues
