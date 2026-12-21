import logging
import os
import subprocess
from unittest.mock import Mock

import pytest

from datastructures.dictionaries import COMMANDS
from datastructures.enums import Categories, CommandStatus, ParsingStatus
from datastructures.models import CollectionResult, CommandResult, ParsingResult, ReportResult, SystemMetaData
from helper.parser_helper import get_status_key
from logic.collector import Collector
from parser.parser import TriageParser


@pytest.fixture
def run_command(monkeypatch):
    run = Mock()
    monkeypatch.setattr("logic.collector.subprocess.run", run)
    return run


def completed(command, stdout=b"", stderr=b"", returncode=0):
    return subprocess.CompletedProcess(command, returncode, stdout, stderr)


# COLLECTOR

@pytest.mark.parametrize("locales, expected", [
    (b"C\nC.utf8\nPOSIX\n", "C.UTF-8"),
    (b"C\nC.UTF-8\nPOSIX\n", "C.UTF-8"),
    (b"C\nPOSIX\n", "C"),
], ids=["compact-utf8", "utf8", "posix-only"])
def test_collector_applies_the_available_locale(run_command, locales, expected):
    command = ["locale", "charmap"]
    run_command.side_effect = [
        completed(["locale", "-a"], locales),
        completed(command, b"UTF-8\n" if expected == "C.UTF-8" else b"ANSI_X3.4-1968\n"),
    ]

    result = Collector().execute_command(command)

    assert result.status == CommandStatus.SUCCESS
    probe, execution = run_command.call_args_list
    assert probe.args[0] == ["locale", "-a"]
    assert probe.kwargs["env"]["LC_ALL"] == "C"
    assert execution.kwargs["env"]["LC_ALL"] == expected
    assert execution.kwargs["env"]["LANG"] == expected


@pytest.mark.parametrize("probe", [
    completed(["locale", "-a"], returncode=1),
    FileNotFoundError("locale"),
    subprocess.TimeoutExpired(["locale", "-a"], 3),
], ids=["exit-error", "missing-tool", "timeout"])
def test_collector_falls_back_to_c_when_locale_probe_fails(run_command, probe):
    run_command.side_effect = [probe]

    assert Collector().env["LC_ALL"] == "C"


def test_identical_commands_are_cached_across_profiles(monkeypatch, run_command):
    shared = ["cat", "/etc/resolv.conf"]
    monkeypatch.setenv("LC_ALL", "fr_FR.UTF-8")
    monkeypatch.setenv("LANGUAGE", "de:fr")
    monkeypatch.setenv("TRIAGE_TEST_INHERITED", "kept")

    def respond(command, **kwargs):
        if command == ["locale", "-a"]:
            return completed(command, b"C.utf8\n")
        stdout = b"nameserver 192.0.2.1\n" if command == shared else b"[]"
        return completed(command, stdout)

    run_command.side_effect = respond
    collector = Collector()
    raw = collector.collect(Categories.NETWORK, "raw")
    structured = collector.collect(Categories.NETWORK, "structured")
    raw_dns = next(result for result in raw.results if result.command == shared)
    structured_dns = next(result for result in structured.results if result.command == shared)

    assert raw_dns == structured_dns
    calls = run_command.call_args_list[1:]
    assert sum(call.args[0] == shared for call in calls) == 1
    for call in calls:
        env = call.kwargs["env"]
        assert env["LC_ALL"] == "C.UTF-8"
        assert env["TRIAGE_TEST_INHERITED"] == "kept"
        assert "LANGUAGE" not in env
    assert os.environ["LC_ALL"] == "fr_FR.UTF-8"
    assert os.environ["LANGUAGE"] == "de:fr"


@pytest.mark.parametrize("profile", ["raw", "structured"])
@pytest.mark.parametrize("verbose, sudo, mode", [
    (False, False, "normal"),
    (True, False, "verbose"),
    (True, True, "verbose_sudo"),
], ids=["normal", "verbose", "sudo-verbose"])
def test_collect_all_selects_the_right_commands_in_every_category(run_command, profile, verbose, sudo, mode):
    run_command.side_effect = lambda command, **options: completed(command)
    collections = Collector(verbose=verbose, sudo=sudo).collect_all(profile)

    assert [collection.category for collection in collections] == list(Categories)
    for collection in collections:
        variants = COMMANDS[profile][collection.category]
        selected = mode if mode in variants else "verbose"
        assert [result.command for result in collection.results] == variants[selected]
        assert collection.title == f"{collection.category.upper()} {selected.upper().replace('_', ' ')}"


def test_sudo_command_keeps_its_arguments_and_is_only_run_once(run_command):
    command = ["sudo", "journalctl", "--disk-usage"]
    run_command.side_effect = [completed(["locale", "-a"], b"C.utf8\n"), completed(command, b"ok\n")]
    collector = Collector(verbose=True, sudo=True)

    result = collector.run_collection("LOGS VERBOSE SUDO", [command, command], Categories.LOGS)

    assert len(result.results) == 2
    assert result.results[0] == result.results[1]
    assert run_command.call_count == 2
    assert run_command.call_args.args[0] == command
    assert run_command.call_args.kwargs["env"]["LC_ALL"] == "C.UTF-8"
    assert run_command.call_args.kwargs["timeout"] == 15


@pytest.mark.parametrize("exception, expected_status", [
    (FileNotFoundError("getfacl not found"), CommandStatus.UNAVAILABLE),
    (PermissionError("Permission denied"), CommandStatus.DENIED),
], ids=["missing", "permission-denied"])
def test_collector_classifies_execution_errors(run_command, exception, expected_status):
    command = ["getfacl", "/etc/sudoers"]
    run_command.side_effect = [completed(["locale", "-a"], b"C\n"), exception]

    result = Collector().execute_command(command)

    assert result.command == command
    assert result.status == expected_status
    assert result.returncode is None
    assert result.error == str(exception)
    assert result.stdout == b""


def test_collector_keeps_partial_stdout_and_stderr_on_timeout(run_command):
    command = ["journalctl", "-b", "--output=json"]
    data = b'{"MESSAGE":"service started"}\n'
    warning = b"Failed to read one journal file\n"
    run_command.side_effect = [
        completed(["locale", "-a"], b"C\n"),
        subprocess.TimeoutExpired(command, 15, output=data, stderr=warning),
    ]

    result = Collector().execute_command(command)

    assert result.status == CommandStatus.TIMEOUT
    assert result.timeout == 15
    assert result.returncode is None
    assert result.stdout == data
    assert result.stderr == warning


@pytest.mark.parametrize("command, stderr, status", [
    (["crontab", "-l"], b"no crontab for example\n", CommandStatus.SUCCESS),
    (["cat", "/var/log/auth.log"], b"cat: /var/log/auth.log: Permission denied\n", CommandStatus.DENIED),
    (["cat", "/var/log/auth.log"], b"cat: /var/log/auth.log: No such file or directory\n", CommandStatus.UNAVAILABLE),
    (["systemctl", "show", "ssh.service"], b"Failed to connect to bus\n", CommandStatus.FAILED),
], ids=["no-crontab", "auth-log-denied", "auth-log-missing", "systemd-offline"])
def test_collector_classifies_real_command_diagnostics(run_command, command, stderr, status):
    run_command.side_effect = [completed(["locale", "-a"], b"C\n"), completed(command, stderr=stderr, returncode=1)]

    result = Collector().execute_command(command)

    assert result.status == status
    assert result.returncode == 1
    assert result.stderr == stderr


# PARSER DIAGNOSTICS

def parse_output(category, argv, data):
    command = CommandResult(argv, 3, CommandStatus.SUCCESS, 0, stdout=data)
    collection = CollectionResult(category, "TEST", [command])
    report = ReportResult(SystemMetaData("example", "test-host", "/tmp"), "", structured=[collection])
    return TriageParser(report).parse()


def test_key_value_parser_distinguishes_empty_config_and_invalid_lines(parser, caplog):
    with caplog.at_level(logging.DEBUG, logger="parser.parser"):
        assert parser.parse_key_value(b"  # comment\n\n") == ParsingResult({}, ParsingStatus.SUCCESS)
        assert not caplog.records
        assert parser.parse_key_value(b"  # comment\nmissing delimiter\n") == ParsingResult(None, ParsingStatus.INVALID)

    assert len(caplog.records) == 1
    assert "line 2" in caplog.records[0].getMessage()


def test_key_value_parser_preserves_valid_values_around_a_malformed_line(parser, caplog):
    data = b'INVALID\n KEY = "a=b" \n EMPTY= \n VALUE = one\nVALUE=two\n'

    with caplog.at_level(logging.DEBUG, logger="parser.parser"):
        result = parser.parse_key_value(data)

    assert result == ParsingResult({"KEY": '"a=b"', "EMPTY": "", "VALUE": "two"}, ParsingStatus.PARTIAL)
    assert len(caplog.records) == 1


@pytest.mark.parametrize("key", ["os_release", "time_settings"])
def test_comment_only_status_output_is_not_reported_as_a_failure(key):
    argv = next(cmd for cmd in COMMANDS["structured"]["status"]["normal"] if get_status_key(cmd) == key)

    parsed = parse_output(Categories.STATUS, argv, b"# only a comment\n")
    malformed = parse_output(Categories.STATUS, argv, b"missing delimiter\n")

    assert parsed.data == {Categories.STATUS: {key: {}}}
    assert not parsed.issues
    assert not malformed.data
    assert malformed.issues[Categories.STATUS][key]["parsing_status"] == ParsingStatus.INVALID


@pytest.mark.parametrize("argv, stdout, context", [
    (["cat", "/proc/uptime", "/proc/loadavg"], b"0.0 0.0\n", "Uptime/load lines"),
    (["uname", "-srm"], b"Linux release\n", "uname -srm fields"),
    (["free", "-b"], b"total used free\nMem: 10 2\n", "free fields in Mem row"),
    (["df", "-B1", "--output=size,used,avail,pcent,target"],
     b"1B-blocks Used Avail Use% Mounted on\n20 10 10 50%\n", "df row fields"),
], ids=["uptime", "uname", "memory", "disk"])
def test_truncated_status_output_is_reported_once(argv, stdout, context, caplog):
    with caplog.at_level(logging.DEBUG, logger="parser.parser"):
        parsed = parse_output(Categories.STATUS, argv, stdout)

    assert not parsed.data
    assert len(caplog.records) == 1
    assert context in caplog.records[0].getMessage()


@pytest.mark.parametrize("category, argv, key", [
    (Categories.STATUS, ["hostnamectl", "--json=short"], "hostname"),
    (Categories.NETWORK, ["ip", "-j", "address", "show"], "interfaces"),
], ids=["hostnamectl", "ip"])
def test_truncated_json_records_a_single_parser_failure(category, argv, key, caplog):
    with caplog.at_level(logging.DEBUG, logger="parser.parser"):
        parsed = parse_output(category, argv, b"[")

    assert not parsed.data
    assert parsed.issues[category][key] == {
        "command_status": CommandStatus.SUCCESS, "parsing_status": ParsingStatus.INVALID,
    }
    assert len(caplog.records) == 1
    assert "parsing failed" in caplog.records[0].getMessage()


@pytest.mark.parametrize("data", [b"one\0two\0three\0unfinished", b"one\0two\0three\0"], ids=["truncated", "missing-field"])
def test_incomplete_nul_record_reports_once(parser, data, caplog):
    with caplog.at_level(logging.DEBUG, logger="parser.parser"):
        assert parser.parse_nul(data, 2) == ParsingResult([[b"one", b"two"]], ParsingStatus.PARTIAL)

    assert len(caplog.records) == 1
