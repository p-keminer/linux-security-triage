import copy
import json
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


@pytest.mark.parametrize("profile_category", [*Categories, "packages_rocky"])
def test_structured_sources_keep_an_issue_when_a_tool_is_unavailable(
    profile_category,
):
    category = (
        Categories.PACKAGES
        if profile_category == "packages_rocky"
        else profile_category
    )
    get_key = getattr(parser_helper, f"get_{category.value}_key")
    metadata = SystemMetaData("example", "test-host", "/tmp")  # noqa: S108

    for mode, commands in COMMANDS["structured"][profile_category].items():
        keys = {get_key(command) for command in commands}
        assert None not in keys, (profile_category, mode)
        assert len(keys) == len(commands), (profile_category, mode)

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
    ("stdout", "expected"),
    [
        pytest.param(b"", ParsingResult(None, INVALID), id="empty"),
        pytest.param(
            b"Status\n|- Number of jail",
            ParsingResult(None, INVALID),
            id="truncated-without-values",
        ),
        pytest.param(
            b"Status\n|- Number of jail:\t0\n",
            ParsingResult({"jail_count": 0}, PARTIAL),
            id="missing-list-keeps-zero-count",
        ),
        pytest.param(
            b"Status\n|- Number of jail\n\x60- Jail list:\tsshd, app\n",
            ParsingResult({"jails": ["sshd", "app"]}, PARTIAL),
            id="missing-count-keeps-list",
        ),
        pytest.param(
            b"Status\n|- Number of jail:\tabc\n",
            ParsingResult(None, INVALID),
            id="invalid-count-without-list",
        ),
        pytest.param(
            b"Status\n|- Number of jail:\tabc\n\x60- Jail list:\tsshd\n",
            ParsingResult({"jails": ["sshd"]}, PARTIAL),
            id="invalid-count-keeps-list",
        ),
        pytest.param(
            b"Status\n|- Number of jail:\t0\n\x60- Jail list:\t\n",
            ParsingResult({"jail_count": 0, "jails": []}, SUCCESS),
            id="explicitly-empty-list",
        ),
        pytest.param(
            b"Status\n|- Number of jail:\t2\n\x60- Jail list:\tsshd, app\n",
            ParsingResult(
                {"jail_count": 2, "jails": ["sshd", "app"]}, SUCCESS
            ),
            id="complete-status",
        ),
    ],
)
def test_fail2ban_requires_both_status_fields(parser, stdout, expected):
    assert parser.parse_fail2ban_status(stdout) == expected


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
        "parse_ufw_status",
        "parse_systemd_overrides",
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


@pytest.mark.parametrize(
    "method_name, stdout",
    [
        pytest.param(
            "parse_dns", b"search b\xc3", id="resolver-search-domain"
        ),
        pytest.param(
            "parse_fail2ban_status",
            b"Status\n\x60- Jail list:\tapp-\xc3",
            id="fail2ban-jail-list",
        ),
        pytest.param(
            "parse_package_policy",
            b"Package files:\n   500 file:/srv/d\xc3",
            id="local-apt-source",
        ),
    ],
)
def test_truncated_utf8_source_does_not_invent_values(
    parser, method_name, stdout
):
    assert getattr(parser, method_name)(stdout) == ParsingResult(None, INVALID)


def test_dns_retains_nameservers_around_a_malformed_resolver_line(parser):
    assert parser.parse_dns(
        b"nameserver 192.0.2.1\n"
        b"nameserver 192.0.2.2 192.0.2.3\n"
        b"nameserver 2001:db8::53\n"
        b"search example.test\n"
    ) == ParsingResult(
        {
            "nameservers": ["192.0.2.1", "2001:db8::53"],
            "search": ["example.test"],
        },
        PARTIAL,
    )


@pytest.mark.parametrize(
    "stdout, expected",
    [
        (b"Enforcing\n", ParsingResult({"mode": "enforcing"}, SUCCESS)),
        (b"Permissive\n", ParsingResult({"mode": "permissive"}, SUCCESS)),
        (b"Disabled\n", ParsingResult({"mode": "disabled"}, SUCCESS)),
        (b"", ParsingResult(None, INVALID)),
        (b"Enforc", ParsingResult(None, INVALID)),
    ],
    ids=["enforcing", "permissive", "disabled", "empty", "truncated"],
)
def test_selinux_mode_preserves_explicit_state(parser, stdout, expected):
    assert parser.parse_selinux_mode(stdout) == expected


@pytest.mark.parametrize("stdout", [b"", b"uid="], ids=["empty", "truncated"])
def test_identity_without_numeric_fields_is_invalid(parser, stdout):
    assert parser.parse_identity(stdout) == ParsingResult(None, INVALID)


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
        "os_release": {
            "parsing_status": PARTIAL,
            "command_status": "success",
            "returncode": 0,
        },
        "memory": {
            "parsing_status": INVALID,
            "command_status": "success",
            "returncode": 0,
        },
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


@pytest.fixture(
    params=["verbose", "verbose_sudo"], ids=["unprivileged", "sudo"]
)
def boot_history_report(request):
    mode = request.param
    (argv,) = (
        command
        for command in COMMANDS["structured"][Categories.LOGS][mode]
        if "--list-boots" in command
    )
    assert (argv[0] == "sudo") == (mode == "verbose_sudo")
    command = CommandResult(argv, 15, CommandStatus.SUCCESS, returncode=0)
    collection = CollectionResult(Categories.LOGS, mode, [command])
    metadata = SystemMetaData("example", "test-host", "/tmp")  # noqa: S108
    report = ReportResult(metadata, "", structured=[collection])
    return TriageParser(report), command


def test_only_boot_history_accepts_empty_json_stdout(parser):
    assert parser.parse_boot_history(b"") == ParsingResult([], SUCCESS)
    assert parser.parse_json(b"") == ParsingResult(None, INVALID)


@pytest.mark.parametrize(
    "stdout",
    [
        pytest.param(b"", id="empty-stdout"),
        pytest.param(b"[]", id="empty-json-array"),
        pytest.param(
            b'[{"index":-1,"boot_id":"946c211e29314eaab743fde722185cd3",'
            b'"first_entry":1704067200000000,"last_entry":1704070800000000},'
            b'{"index":0,"boot_id":"c5285632e39944dfb20dfeeb5b89736e",'
            b'"first_entry":1704070860000000,"last_entry":1704074400000000}]',
            id="boot-entries",
        ),
    ],
)
def test_report_preserves_successful_boot_history(boot_history_report, stdout):
    parser, command = boot_history_report
    command.stdout = stdout

    parsed = parser.parse()

    assert parsed.statuses == [SUCCESS]
    assert parsed.data == {
        Categories.LOGS: {"boot_history": json.loads(stdout or b"[]")}
    }
    assert not parsed.issues


def test_report_rejects_malformed_boot_history(boot_history_report):
    parser, command = boot_history_report
    command.stdout = b'[{"index":0,"boot_id":'

    parsed = parser.parse()

    assert parsed.statuses == [INVALID]
    assert not parsed.data
    assert parsed.issues == {
        Categories.LOGS: {
            "boot_history": {
                "command_status": CommandStatus.SUCCESS,
                "parsing_status": INVALID,
                "returncode": 0,
            }
        }
    }


def test_report_keeps_failed_boot_history_without_parsing(boot_history_report):
    parser, command = boot_history_report
    command.status = CommandStatus.DENIED
    command.returncode = 1
    command.stderr = b"Failed to open journal files: Permission denied\n"

    parsed = parser.parse()

    assert not parsed.statuses
    assert not parsed.data
    assert parsed.issues == {
        Categories.LOGS: {
            "boot_history": {
                "command_status": CommandStatus.DENIED,
                "parsing_status": None,
                "returncode": 1,
                "stderr": "Failed to open journal files: Permission denied",
            }
        }
    }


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
