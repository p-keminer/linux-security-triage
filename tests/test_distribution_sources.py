import copy
import json

import pytest

from linux_security_triage.datastructures.enums import (
    Categories,
    CommandStatus,
)
from linux_security_triage.datastructures.models import ReportResult
from linux_security_triage.formatter.json_formatter import JsonFormatter
from linux_security_triage.formatter.raw_formatter import RawFormatter
from linux_security_triage.logic import collector as collector_module
from linux_security_triage.logic.collector import Collector
from linux_security_triage.parser.parser import TriageParser
from tests.system_commands import command_key, completed, with_locale_response


def report_for(collector, category):
    return ReportResult(
        collector.metadata,
        "test",
        raw=[collector.collect(category, "raw")],
        structured=[collector.collect(category, "structured")],
    )


@pytest.mark.parametrize(
    "dist, files, unit, expected",
    [
        ("debian", (), "ssh.service", "journal"),
        ("ubuntu", ("auth.log",), "ssh.service", "auth.log"),
        ("rocky", ("secure",), "sshd.service", "secure"),
        ("rocky", ("auth.log", "secure"), "sshd.service", "secure"),
        ("rocky", ("auth.log",), "sshd.service", "auth.log"),
        ("ubuntu", ("secure",), "sshd.service", "secure"),
    ],
)
def test_logs_choose_a_present_unit_and_authentication_source(
    monkeypatch, tmp_path, system_commands, *, dist, files, unit, expected
):
    for filename in files:
        (tmp_path / filename).touch()
    monkeypatch.setattr(
        collector_module,
        "AUTH_LOG_PATHS",
        tuple(str(tmp_path / filename) for filename in ("auth.log", "secure")),
    )
    monkeypatch.setattr(
        "platform.freedesktop_os_release", lambda: {"ID": dist}
    )

    @with_locale_response
    def execute(command, **_):
        key = command_key(command)
        if key[0] == "systemctl":
            other = "ssh.service" if unit == "sshd.service" else "sshd.service"
            return completed(
                command,
                (
                    f"Id={other}\nLoadState=not-found\nActiveState=inactive\n\n"
                    f"Id={unit}\nLoadState=loaded\nActiveState=active\n"
                ).encode(),
            )
        assert key[:2] == ("sudo", "-n")
        if key[2] == "cat":
            assert key[3] == str(tmp_path / expected)
            return completed(
                command, b"Jan  1 04:00:00 host sshd[51]: Accepted publickey\n"
            )
        assert key[2] == "journalctl"
        if "-u" in key:
            assert key[key.index("-u") + 1] == unit
            return completed(command, b'{"MESSAGE":"SSH started"}\n')
        if "SYSLOG_FACILITY=4" in key:
            assert "SYSLOG_FACILITY=10" in key
            assert "_COMM=sudo" in key
            return completed(command, b'{"MESSAGE":"sudo session opened"}\n')
        if "--disk-usage" in key:
            return completed(
                command, b"Archived and active journals take up 8M on disk.\n"
            )
        return completed(command, b"[]" if "--list-boots" in key else b"")

    system_commands.side_effect = execute
    collector = Collector()
    collector.init(verbose=True, sudo=True)
    report = report_for(collector, Categories.LOGS)
    parsed = TriageParser(report).parse()

    assert parsed.data["logs"]["ssh_journal"] == [{"MESSAGE": "SSH started"}]
    if expected == "journal":
        assert parsed.data["logs"]["authentication_journal"] == [
            {"MESSAGE": "sudo session opened"}
        ]
        assert "authentication_log" not in parsed.data["logs"]
    else:
        assert (
            parsed.data["logs"]["authentication_log"][0]["message"]
            == "Accepted publickey"
        )
        assert "authentication_journal" not in parsed.data["logs"]
    calls = [
        command_key(call.args[0]) for call in system_commands.call_args_list
    ]
    assert sum(key[0] == "systemctl" for key in calls) == 1
    assert not parsed.issues


@pytest.mark.parametrize("with_matches", [False, True])
def test_debian_login_tools_use_separate_journal_fallback(
    monkeypatch, system_commands, missing_programs, with_matches
):
    missing_programs.update(("lastlog", "lastb"))

    @with_locale_response
    def execute(command, **_):
        key = command_key(command)
        if key[0] == "lastlog2":
            return completed(
                command,
                b"Username         Port     From                                       Latest \n"
                b"example          ssh      192.0.2.1                                  Fri Jan  1 04:09:58 +0100 2027\n",
            )
        if key[:3] == ("sudo", "-n", "journalctl"):
            assert any(argument.startswith("--grep=") for argument in key)
            if with_matches:
                return completed(
                    command, b'{"MESSAGE":"Failed password for example"}\n'
                )
            if "--output=json" in key:
                return completed(command, returncode=1)
            return completed(
                command,
                b"-- Boot 805a5f75ae3841358d0b306f8134d3fd --\n",
                returncode=1,
            )
        if key == ("id",):
            return completed(
                command,
                b"uid=1000(example) gid=1000(example) groups=1000(example)\n",
            )
        return completed(command)

    system_commands.side_effect = execute
    monkeypatch.setattr(
        "platform.freedesktop_os_release", lambda: {"ID": "debian"}
    )
    collector = Collector()
    collector.init(verbose=True, sudo=True)
    report = report_for(collector, Categories.USERS)
    parsed = TriageParser(report).parse()

    data = parsed.data["users"]
    assert data["last_login"] == [
        {
            "user": "example",
            "terminal": "ssh",
            "source": "192.0.2.1",
            "last_login": "Fri Jan  1 04:09:58 +0100 2027",
        }
    ]
    assert data["failed_login_journal"] == (
        [{"MESSAGE": "Failed password for example"}] if with_matches else []
    )
    assert "failed_login_history" not in data
    assert not parsed.issues
    for collection in report.raw + report.structured:
        assert all(
            result.status == CommandStatus.SUCCESS
            for result in collection.results
        )


def test_failed_login_journal_retains_command_failure(
    system_commands, missing_programs
):
    missing_programs.add("lastb")

    @with_locale_response
    def execute(command, **_):
        key = command_key(command)
        if key[:3] == ("sudo", "-n", "journalctl"):
            return completed(
                command,
                stderr=b"Failed to open journal files: Permission denied\n",
                returncode=1,
            )
        if key == ("id",):
            return completed(command, b"uid=1000(example) gid=1000(example)\n")
        return completed(command)

    system_commands.side_effect = execute
    collector = Collector()
    collector.init(verbose=True, sudo=True)
    parsed = TriageParser(report_for(collector, Categories.USERS)).parse()

    assert "failed_login_journal" not in parsed.data["users"]
    assert parsed.issues["users"]["failed_login_journal"] == {
        "command_status": "denied",
        "parsing_status": None,
        "returncode": 1,
        "reason": "access_denied",
        "stderr": "Failed to open journal files: Permission denied",
    }


def test_rocky_security_probes_preserve_units_groups_and_firewall_state(
    monkeypatch, system_commands, missing_programs
):
    monkeypatch.setattr(
        "platform.freedesktop_os_release", lambda: {"ID": "rocky"}
    )
    missing_programs.add("ufw")

    @with_locale_response
    def execute(command, **_):
        key = command_key(command)
        if key[0] == "systemctl":
            return completed(
                command,
                b"Id=sshd.service\nLoadState=loaded\nActiveState=active\n",
            )
        if key == ("getent", "group", "sudo", "wheel"):
            return completed(command, b"wheel:x:10:example\n", returncode=2)
        if key == ("sudo", "-n", "firewall-cmd", "--state"):
            return completed(command, b"not running\n", returncode=252)
        if key == ("sudo", "-n", "aa-status", "--json"):
            return completed(command, b'{"profiles":{"demo":"enforce"}}')
        if key[:4] == ("sudo", "-n", "find", "/etc/sudoers.d"):
            return completed(
                command, b"f\x00440\0root\0root\0/etc/sudoers.d/example\0"
            )
        return completed(command)

    system_commands.side_effect = execute
    collector = Collector()
    collector.init(verbose=True, sudo=True)
    report = report_for(collector, Categories.SECURITY)
    parsed = TriageParser(report).parse()
    raw, structured = (
        row.results for row in (report.raw[0], report.structured[0])
    )

    assert any(
        row.command[:3] == ["systemctl", "status", "sshd.service"]
        for row in raw
    )
    assert any(
        row.command[:2] == ["systemctl", "show"]
        and "sshd.service" in row.command
        for row in structured
    )
    assert ["sudo", "ls", "-la", "/etc/sudoers.d"] in [
        row.command for row in raw
    ]
    data = parsed.data["security"]
    assert data["sudo_group"] == [
        {"name": "wheel", "gid": 10, "members": ["example"]}
    ]
    assert data["firewalld"] == {"state": "not running"}
    assert data["apparmor"] == {"profiles": {"demo": "enforce"}}
    assert data["sudoers_files"][0]["path"] == "/etc/sudoers.d/example"
    assert "firewalld" not in parsed.issues.get("security", {})


def test_txt_and_json_distinguish_missing_sources_and_preserve_raw_bytes(
    monkeypatch, system_commands, missing_programs
):
    monkeypatch.setattr(
        "platform.freedesktop_os_release", lambda: {"ID": "debian"}
    )
    monkeypatch.setattr(
        Collector, "get_auth_log_path", lambda _: "/var/log/auth.log"
    )
    missing_programs.add("nft")

    @with_locale_response
    def execute(command, **_):
        key = command_key(command)
        if key[:2] == ("systemctl", "status"):
            return completed(
                command,
                stderr=b"Unit fail2ban.service could not be found.\n",
                returncode=4,
            )
        if key == ("sudo", "-n", "cat", "/var/log/auth.log"):
            return completed(
                command,
                stderr=b"cat: /var/log/auth.log: No such file or directory\n",
                returncode=1,
            )
        if key[:4] == ("sudo", "-n", "find", "/etc/sudoers.d"):
            return completed(
                command, b"d\x00750\0root\0root\0/etc/sudoers.d\0"
            )
        return completed(command)

    system_commands.side_effect = execute
    collector = Collector()
    collector.init(verbose=True, sudo=True)
    report = report_for(collector, Categories.SECURITY)
    logs = collector.collect(Categories.LOGS, "structured")
    report.structured.append(logs)
    before = copy.deepcopy(report)
    parsed = TriageParser(report).parse()
    raw_output = RawFormatter(report, None).format_data(report.raw)
    structured_output = RawFormatter(report, None).format_data(
        report.structured
    )
    issues = json.loads(JsonFormatter(parsed, None).format_data(parsed.issues))

    assert issues["security"]["nftables"]["reason"] == "missing_executable"
    assert "nft" in issues["security"]["nftables"]["error"]
    assert "returncode" not in issues["security"]["nftables"]
    assert issues["logs"]["authentication_log"]["reason"] == "missing_file"
    assert issues["logs"]["authentication_log"]["returncode"] == 1
    assert (
        "status: unavailable\nexit code: 4\nreason: missing_unit" in raw_output
    )
    assert (
        "status: unavailable\nexit code: n/a\nreason: missing_executable"
        in structured_output
    )
    assert r"d\0750\0root\0root\0/etc/sudoers.d\0" in structured_output
    assert "\0" not in structured_output
    assert report == before


def test_rocky_sudo_rpm_verification_is_shared_and_keeps_findings(
    monkeypatch, system_commands
):
    monkeypatch.setattr(
        "platform.freedesktop_os_release", lambda: {"ID": "rocky"}
    )

    @with_locale_response
    def execute(command, **_):
        key = command_key(command)
        if "rpm" in key and "-Va" in key:
            assert key == ("sudo", "-n", "rpm", "-Va", "--noscripts")
            return completed(
                command, b"S.5....T. c /etc/example.conf\n", returncode=1
            )
        return completed(command)

    system_commands.side_effect = execute
    collector = Collector()
    collector.init(verbose=True, sudo=True)
    parsed = TriageParser(report_for(collector, Categories.PACKAGES)).parse()

    assert parsed.data["packages"]["package_verification"] == [
        {
            "flags": "S.5....T.",
            "path": "/etc/example.conf",
            "type": "c",
            "status": "different",
        }
    ]
    assert "package_verification" not in parsed.issues.get("packages", {})
    assert (
        sum(
            command_key(call.args[0])
            == ("sudo", "-n", "rpm", "-Va", "--noscripts")
            for call in system_commands.call_args_list
        )
        == 1
    )
