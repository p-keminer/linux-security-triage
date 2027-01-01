import logging

import pytest

from linux_security_triage.datastructures.bytes import DECODING_ERROR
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
from linux_security_triage.parser.parser import TriageParser

SUCCESS = ParsingStatus.SUCCESS
PARTIAL = ParsingStatus.PARTIAL
INVALID = ParsingStatus.INVALID


def test_parse_lines_preserves_marker_position_and_empty_results(parser):
    text = parser.decode_utf8_lines(b"first\r\nbad\xff\r\nlast\n")
    assert text == f"first\n{DECODING_ERROR}\nlast"
    assert parser.evaluate_decoding_error(text) == ParsingResult(
        ["first", DECODING_ERROR, "last"], PARTIAL
    )
    assert parser.parse_lines(b"first\nbad\xff\nlast\n") == ParsingResult(
        ["first", DECODING_ERROR, "last"], PARTIAL
    )
    assert parser.parse_lines(b" \r\n\t") == ParsingResult([], SUCCESS)
    assert parser.parse_lines(b"\xff\n\n\xfe") == ParsingResult(None, INVALID)


def test_literal_old_marker_is_valid_text_even_next_to_a_decoding_error(
    parser,
):
    literal = "<<<<<<<< # DECODING-ERROR IN TRIAGE-PARSER # >>>>>>>>"
    assert parser.parse_authentication_log(literal.encode()) == ParsingResult(
        [{"message": literal}], SUCCESS
    )
    assert parser.parse_authentication_log(
        literal.encode() + b"\n\xff"
    ) == ParsingResult([{"message": literal}], PARTIAL)


def test_bom_is_removed_only_at_start_of_command_output(parser):
    assert parser.parse_authentication_log(
        b"\xef\xbb\xbfStarting\n\xef\xbb\xbfcontinued"
    ) == ParsingResult(
        [{"message": "Starting"}, {"message": "\ufeffcontinued"}], SUCCESS
    )
    assert parser.parse_crontab(
        b"SHELL=/bin/sh\n\xef\xbb\xbf@reboot /opt/backup", False
    ) == ParsingResult([{"variable": "SHELL", "value": "/bin/sh"}], PARTIAL)


@pytest.mark.parametrize(
    ("method", "args", "data", "expected"),
    [
        (
            "parse_file_capabilities",
            (),
            b"/usr/bin/ping cap_net_raw=ep\n/usr/bin/sample\xff cap_net_raw=ep",
            [{"path": "/usr/bin/ping", "capabilities": "cap_net_raw=ep"}],
        ),
        (
            "parse_sshd_config",
            (),
            b"port 22\nbanner /etc/ba\xffnner\npermitrootlogin no",
            {"port": ["22"], "permitrootlogin": ["no"]},
        ),
        (
            "parse_snap_packages",
            (),
            b"Name Version Rev Tracking Publisher Notes\n"
            b"bad\xff\ncore22 1.0 123 latest/stable canonical base",
            [
                {
                    "name": "core22",
                    "version": "1.0",
                    "revision": "123",
                    "channel": "latest/stable",
                    "publisher": "canonical",
                    "notes": "base",
                }
            ],
        ),
        (
            "parse_package_verification",
            (),
            b"missing /usr/bin/test\n??5?????? c /etc/sam\xffple",
            [{"flags": "missing", "path": "/usr/bin/test"}],
        ),
        (
            "parse_crontab",
            (False,),
            b"@reboot /opt/sam\xffple\n0 3 * * * /opt/backup",
            [{"schedule": "0 3 * * *", "command": "/opt/backup"}],
        ),
        (
            "parse_crontab",
            (True,),
            b"0 3 * * * root /opt/backup\n@reboot root /opt/sam\xffple",
            [
                {
                    "schedule": "0 3 * * *",
                    "user": "root",
                    "command": "/opt/backup",
                }
            ],
        ),
        (
            "parse_authentication_log",
            (),
            b"Mar 20 13:29:00 host sshd[112]: opened\n"
            b"Mar 20 13:30:00 host sshd[112]: failed \xff\n"
            b"Mar 20 13:31:00 host sshd[112]: closed",
            [
                {
                    "timestamp": "Mar 20 13:29:00",
                    "host": "host",
                    "program": "sshd",
                    "pid": 112,
                    "message": "opened",
                },
                {
                    "timestamp": "Mar 20 13:31:00",
                    "host": "host",
                    "program": "sshd",
                    "pid": 112,
                    "message": "closed",
                },
            ],
        ),
    ],
)
def test_decoding_marker_never_becomes_a_record(
    parser, method, args, data, expected
):
    assert getattr(parser, method)(data, *args) == ParsingResult(
        expected, PARTIAL
    )


@pytest.mark.parametrize(
    ("method", "args", "data"),
    [
        ("parse_file_capabilities", (), b"bad\n\xff"),
        ("parse_sshd_config", (), b"port\n\xff"),
        (
            "parse_snap_packages",
            (),
            b"Name Version Rev Tracking Publisher Notes\n\xff",
        ),
        ("parse_package_verification", (), b"bad\n\xff"),
        ("parse_crontab", (False,), b"# jobs\n\xff"),
        ("parse_crontab", (True,), b"# jobs\n\xff"),
        (
            "parse_package_policy",
            (),
            b"Pinned packages:\nfoo -> 1.\xff with priority 990",
        ),
    ],
)
def test_decoding_marker_cannot_make_unusable_output_partial(
    parser, method, args, data
):
    assert getattr(parser, method)(data, *args) == ParsingResult(None, INVALID)


def test_policy_does_not_assign_metadata_across_a_damaged_source_line(
    parser, caplog
):
    with caplog.at_level(logging.DEBUG, logger=TriageParser.__module__):
        result = parser.parse_package_policy(
            b"Package files:\n"
            b"500 https://one.example noble/main amd64 Packages\n"
            b" release a=noble\n origin one.example\n"
            b"500 https://tw\xff.example noble-updates/main amd64 Packages\n"
            b" release a=noble-updates\n origin two.example\n"
            b"100 /var/lib/dpkg/status\n release a=now\nPinned packages:\n"
        )

    assert result == ParsingResult(
        {
            "sources": [
                {
                    "priority": 500,
                    "source": "https://one.example noble/main amd64 Packages",
                    "release": "a=noble",
                    "origin": "one.example",
                },
                {
                    "priority": 100,
                    "source": "/var/lib/dpkg/status",
                    "release": "a=now",
                },
            ],
            "pinned_packages": [],
        },
        PARTIAL,
    )
    assert len(caplog.records) == 1
    assert "Invalid UTF-8" in caplog.text


@pytest.mark.parametrize(
    "heading", [b"Pinned packages:", b"Pinned packag\xffs:"]
)
def test_policy_keeps_identifiable_pins_with_decoding_damage(parser, heading):
    assert parser.parse_package_policy(
        b"Package files:\n" + heading + b"\n"
        b" openssh-server -> 1:9.6p1 with priority 990\n"
        b" curl -> 8.\xff with priority 990\n"
    ) == ParsingResult(
        {
            "sources": [],
            "pinned_packages": ["openssh-server -> 1:9.6p1 with priority 990"],
        },
        PARTIAL,
    )


@pytest.mark.parametrize(
    ("method", "line", "expected"),
    [
        ("parse_selinux_mode", b"Enforcing", {"mode": "enforcing"}),
        (
            "parse_identity",
            b"uid=1000(anna) gid=1000(anna)",
            {
                "uid": {"id": 1000, "name": "anna"},
                "gid": {"id": 1000, "name": "anna"},
            },
        ),
        (
            "parse_journal_disk_usage",
            b"Archived and active journals take up 8.0M in the file system.",
            {"amount": 8.0, "unit": "M"},
        ),
    ],
)
def test_single_line_parsers_use_the_only_readable_line(
    parser, caplog, method, line, expected
):
    with caplog.at_level(logging.DEBUG, logger=TriageParser.__module__):
        result = getattr(parser, method)(b"\xff\n" + line)

    assert result == ParsingResult(expected, PARTIAL)
    assert len(caplog.records) == 1
    assert "Invalid UTF-8" in caplog.text


@pytest.mark.parametrize(
    "data",
    [
        b"Total: 7\nTransp\xffrt Total IP IPv6\nTCP 3 2 1\nUDP 2 1 1",
        b"Total: 7\nTransport Total IP IPv6\nTCP 3 2 1\nRAW \xff 0 0\nUDP 2 1 1",
    ],
)
def test_socket_summary_keeps_readable_transport_rows(parser, caplog, data):
    with caplog.at_level(logging.DEBUG, logger=TriageParser.__module__):
        result = parser.parse_socket_summary(data)

    assert result == ParsingResult(
        {
            "total": {"total": 7},
            "transports": {
                "TCP": {"total": 3, "ip": 2, "ipv6": 1},
                "UDP": {"total": 2, "ip": 1, "ipv6": 1},
            },
        },
        PARTIAL,
    )
    assert len(caplog.records) == 1
    assert "Invalid UTF-8" in caplog.text


@pytest.mark.parametrize(
    ("category", "command", "key", "good", "other"),
    [
        (
            Categories.USERS,
            ["sudo", "-l"],
            "sudo_permissions",
            b"User anna may run the following commands on host:",
            b"(ALL : ALL) ALL",
        ),
        (
            Categories.SECURITY,
            ["sudo", "visudo", "-c"],
            "sudoers_validation",
            b"/etc/sudoers: parsed OK",
            b"/etc/sudoers.d/README: parsed OK",
        ),
        (
            Categories.PACKAGES,
            ["dpkg", "--audit"],
            "package_audit",
            b"The following packages have been unpacked but not yet configured:",
            b"openssh-client",
        ),
        *[
            (
                Categories.SCHEDULED,
                ["run-parts", "--test", f"/etc/cron.{period}"],
                f"cron_{period}",
                f"/etc/cron.{period}/backup".encode(),
                f"/etc/cron.{period}/cleanup".encode(),
            )
            for period in ("hourly", "daily", "weekly", "monthly")
        ],
    ],
)
def test_text_reports_keep_readable_lines_and_status(
    category, command, key, good, other
):
    stdout = good + b"\n\xff\n" + other
    result = CommandResult(command, 3, CommandStatus.SUCCESS, 0, stdout=stdout)
    report = TriageParser(
        ReportResult(
            SystemMetaData("anna", "host", "/home/anna"),
            "",
            structured=[CollectionResult(category, "TEST", [result])],
        )
    ).parse()

    assert report.data == {category: {key: [good.decode(), other.decode()]}}
    assert report.issues == {
        category: {
            key: {
                "command_status": CommandStatus.SUCCESS,
                "parsing_status": PARTIAL,
                "returncode": 0,
            },
        }
    }
    assert result.stdout == stdout


@pytest.mark.parametrize(
    ("method", "good", "args"),
    [
        pytest.param(
            "parse_kernel_modules",
            b"bridge 331776 1 br_netfilter\n",
            (),
            id="kernel-modules",
        ),
        pytest.param(
            "parse_sudo_group", b"sudo:x:27:anna\n", (), id="sudo-group"
        ),
        pytest.param(
            "parse_ufw_status",
            b"Status: active\n22/tcp  ALLOW  Anywhere\n",
            (),
            id="ufw",
        ),
        pytest.param(
            "parse_account_database",
            b"anna:x:1000:1000:Anna:/home/anna:/bin/bash\n",
            (),
            id="accounts",
        ),
        pytest.param(
            "parse_account_database", b"sudo:x:27:anna\n", (True,), id="groups"
        ),
        pytest.param(
            "parse_login_history",
            b"anna pts/0 2026-03-20T13:29:00+00:00 still logged in\n",
            (),
            id="login-history",
        ),
        pytest.param(
            "parse_login_history",
            b"anna ssh:notty 192.0.2.1 2026-03-20T13:29:00+00:00\n",
            (),
            id="failed-login-history",
        ),
        pytest.param(
            "parse_user_sessions",
            b"anna pts/1 2026-03-20 13:15 . 64\n",
            ("who",),
            id="login-sessions",
        ),
        pytest.param(
            "parse_user_sessions",
            b"anna pts/1 - 14:02 6 1 4 bash\n",
            ("w",),
            id="session-activity",
        ),
        pytest.param(
            "parse_user_sessions",
            b"3 1000 anna - pts/1\n",
            ("list-sessions",),
            id="logind-sessions",
        ),
        pytest.param(
            "parse_user_sessions",
            b"1000 anna online\n",
            ("list-users",),
            id="logind-users",
        ),
        pytest.param(
            "parse_last_login",
            b"anna  **Never logged in**\n",
            (),
            id="last-login",
        ),
        pytest.param(
            "parse_password_status",
            b"anna P 01/01/2026 0 99999 7 -1\n",
            (),
            id="password-status",
        ),
        pytest.param(
            "parse_socket_rows",
            b"tcp LISTEN 0 128 127.0.0.1:22 0.0.0.0:*\n",
            (False,),
            id="listeners",
        ),
        pytest.param(
            "parse_socket_rows",
            b"0 0 127.0.0.1:22 127.0.0.1:48634\n",
            (True,),
            id="established-tcp",
        ),
        pytest.param(
            "parse_package_upgrades",
            b"openssh-client/noble 1:9.6p1 amd64\n",
            (),
            id="upgrades",
        ),
        pytest.param(
            "parse_installed_packages",
            b"bash\t5.2\tinstalled\tamd64\n",
            (),
            id="installed-packages",
        ),
        pytest.param(
            "parse_process_rows",
            b"1 0 0 0 Ss 0.1 0.2 systemd\n",
            (),
            id="processes",
        ),
        pytest.param(
            "parse_process_rows",
            b"1 0 0 0 0 0 /sbin/init\n",
            (True,),
            id="process-identities",
        ),
    ],
)
def test_record_parsers_keep_readable_rows_without_a_second_diagnostic(
    parser, caplog, method, good, args
):
    parse = getattr(parser, method)
    clean = parse(good, *args)
    assert clean.status == SUCCESS and clean.data

    with caplog.at_level(logging.DEBUG, logger=TriageParser.__module__):
        mixed = parse(b"\xff\n" + good, *args)

    assert mixed == ParsingResult(clean.data, PARTIAL)
    assert len(caplog.records) == 1
    assert "Invalid UTF-8" in caplog.text
