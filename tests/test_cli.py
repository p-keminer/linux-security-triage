import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock, call

import pytest

import triage
from datastructures.enums import ExitCode
from logic.controller import Controller
from output.base_formatter import Formatter


ROOT = Path(__file__).resolve().parents[1]
SUDO_ARGS = ("--users", "--verbose", "--sudo")


def run_cli(*arguments):
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    return subprocess.run(
        [sys.executable, "-B", "triage.py", *arguments],
        cwd=ROOT, env=env, capture_output=True, encoding="utf-8", timeout=10,
    )


@pytest.fixture
def commands(monkeypatch):
    def unexpected(command, **options):
        pytest.fail(f"Unexpected system command: {command[0]}")

    run = Mock(side_effect=unexpected)
    monkeypatch.setattr("logic.collector.subprocess.run", run)
    return run


@pytest.fixture
def invoke(monkeypatch):
    def main(*arguments):
        monkeypatch.setattr(sys, "argv", ["triage.py", *arguments])
        monkeypatch.setattr(triage, "config_logs", lambda: None)
        with pytest.raises(SystemExit) as stopped:
            triage.main()
        return stopped.value.code

    return main


def network_result(command, **options):
    if command == ["locale", "-a"]:
        return subprocess.CompletedProcess(command, 0, b"C.utf8\n", b"")
    if command == ["cat", "/etc/resolv.conf"]:
        return subprocess.CompletedProcess(command, 0, b"nameserver 192.0.2.1\n", b"")
    if command[0] == "ip":
        return subprocess.CompletedProcess(command, 0, b"[]", b"")
    pytest.fail(f"Unexpected system command: {command[0]}")


# COMMAND LINE

def test_help_lists_each_format_once_per_option():
    result = run_cli("--help")

    assert result.returncode == ExitCode.SUCCESS, result.stderr
    options = result.stdout.split("\noptions:\n", 1)[-1]
    output, export = options.split("\n  --export", 1)
    output = output.split("\n  --output", 1)[-1]
    for section in (output, export):
        for name in ("json", "raw-txt", "raw-structured"):
            assert section.count(name) == 1


@pytest.mark.parametrize("arguments, message", [
    (["--network", "--export", "yaml"], "yaml"),
    (["--network", "--output"], "expected at least one argument"),
], ids=["unknown-format", "missing-format"])
def test_invalid_report_formats_return_argument_exit_code(arguments, message):
    result = run_cli(*arguments)

    assert result.returncode == ExitCode.INVALID_ARGUMENTS
    assert message in result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize("arguments, message", [
    (["--output", "json"], "Choose at least one information flag."),
    (["--all", "--network", "--export", "json"], "Use --all or individual information flags"),
    (["--network", "--verbose", "--sudo", "--output", "json"], "--sudo is only supported"),
], ids=["missing-category", "all-and-category", "sudo-category"])
def test_invalid_selection_stops_before_running_commands(invoke, commands, arguments, message):
    outcome = invoke(*arguments)

    assert outcome != ExitCode.SUCCESS
    assert message in str(outcome)
    commands.assert_not_called()


# SUDO

def test_declining_sudo_does_not_run_authentication(invoke, commands, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda prompt: "NO")

    outcome = invoke(*SUDO_ARGS, "--output", "json")

    assert outcome != ExitCode.SUCCESS
    assert "Sudo privileges were not granted." in str(outcome)
    commands.assert_not_called()


def test_sudo_authentication_runs_before_the_collector(commands, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["triage.py", *SUDO_ARGS])
    monkeypatch.setattr("builtins.input", lambda prompt: "YES")
    commands.side_effect = [
        subprocess.CompletedProcess(["sudo", "-v"], 0),
        subprocess.CompletedProcess(["locale", "-a"], 0, b"C.utf8\n", b""),
    ]

    controller = Controller()

    assert controller.collector.sudo
    assert commands.call_args_list[0] == call(["sudo", "-v"], check=True)
    assert commands.call_args_list[1].args[0] == ["locale", "-a"]


@pytest.mark.xfail(strict=True, raises=EOFError, reason="Sudo confirmation currently propagates EOF on closed stdin")
def test_sudo_without_stdin_exits_cleanly(invoke, commands, monkeypatch):
    monkeypatch.setattr("builtins.input", Mock(side_effect=EOFError))

    assert invoke(*SUDO_ARGS, "--export", "json") != ExitCode.SUCCESS
    commands.assert_not_called()


@pytest.mark.parametrize("error", [
    pytest.param(
        subprocess.CalledProcessError(1, ["sudo", "-v"]),
        marks=pytest.mark.xfail(strict=True, raises=subprocess.CalledProcessError,
                                reason="Failed sudo authentication currently raises CalledProcessError"),
        id="authentication-fails",
    ),
    pytest.param(
        FileNotFoundError("sudo"),
        marks=pytest.mark.xfail(strict=True, raises=FileNotFoundError,
                                reason="A missing sudo executable currently raises FileNotFoundError"),
        id="sudo-missing",
    ),
])
def test_sudo_authentication_failure_exits_cleanly(invoke, commands, monkeypatch, error):
    monkeypatch.setattr("builtins.input", lambda prompt: "YES")
    commands.side_effect = error

    assert invoke(*SUDO_ARGS, "--export", "json") != ExitCode.SUCCESS
    commands.assert_called_once_with(["sudo", "-v"], check=True)


# REPORTS AND EXIT CODES

def test_cli_can_display_and_export_multiple_formats(invoke, commands, monkeypatch, tmp_path, capsys):
    commands.side_effect = network_result
    monkeypatch.setattr(Formatter, "set_path", lambda self: tmp_path / self.format)

    outcome = invoke("--network", "-o", "json", "raw-txt", "-e", "json", "raw-structured")

    assert outcome == ExitCode.SUCCESS
    terminal = capsys.readouterr().out
    assert "JSON-data-Report" in terminal
    assert "TXT-raw-Report" in terminal
    assert "TXT-structured-Report" not in terminal

    json_reports = list((tmp_path / "json").glob("*.json"))
    assert len(json_reports) == 2
    data_file = next(path for path in json_reports if path.name.startswith("json-data"))
    data = json.loads(data_file.read_text(encoding="utf-8"))
    assert data["network"]["dns"] == {"nameservers": ["192.0.2.1"]}
    structured_files = list((tmp_path / "txt").glob("txt-structured-*.txt"))
    assert len(structured_files) == 1
    assert "nameserver 192.0.2.1" in structured_files[0].read_text(encoding="utf-8")
    assert not list((tmp_path / "txt").glob("txt-raw-*.txt"))


def test_missing_ip_preserves_dns_and_reports_partial_success(invoke, commands, capsys):
    def execute(command, **options):
        if command[0] == "ip":
            raise FileNotFoundError("ip not found")
        return network_result(command, **options)

    commands.side_effect = execute

    assert invoke("--network", "--output", "json") == ExitCode.PARTIAL
    terminal = capsys.readouterr().out
    assert "192.0.2.1" in terminal
    assert '"interfaces"' in terminal
    assert '"command_status": "unavailable"' in terminal


def test_truncated_ip_json_produces_a_partial_exit_code(invoke, commands, capsys):
    def execute(command, **options):
        if command == ["ip", "-j", "address", "show"]:
            return subprocess.CompletedProcess(command, 0, b"[", b"")
        return network_result(command, **options)

    commands.side_effect = execute

    assert invoke("--network", "--output", "json") == ExitCode.PARTIAL
    terminal = capsys.readouterr().out
    assert "192.0.2.1" in terminal
    assert '"parsing_status": "invalid"' in terminal


def test_missing_ss_reports_failed_collection(invoke, commands, capsys):
    def execute(command, **options):
        if command[0] == "ss":
            raise FileNotFoundError("ss not found")
        return network_result(command, **options)

    commands.side_effect = execute

    assert invoke("--listeners", "--output", "json") == ExitCode.FAILED
    terminal = capsys.readouterr().out
    assert '"listeners"' in terminal
    assert '"command_status": "unavailable"' in terminal


def test_blocked_export_produces_a_failed_exit_code(invoke, commands, monkeypatch, tmp_path, capsys):
    blocked = tmp_path / "reports"
    blocked.touch()
    monkeypatch.setattr(Formatter, "set_path", lambda self: blocked)
    commands.side_effect = network_result

    assert invoke("--network", "--export", "json") == ExitCode.FAILED
    terminal = capsys.readouterr().out
    assert "Export failed:" in terminal
    assert "Output written to:" not in terminal
