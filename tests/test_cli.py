import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

from linux_security_triage import triage
from linux_security_triage.config import Config
from linux_security_triage.datastructures.commands import TRUSTED_PATH
from linux_security_triage.datastructures.enums import Categories, ExitCode
from linux_security_triage.datastructures.models import ReportResult
from linux_security_triage.logic import controller
from linux_security_triage.logic.controller import Controller
from tests.system_commands import (
    command_key,
    completed,
    tool_path,
    with_locale_response,
)

ROOT = Path(__file__).resolve().parents[1]
SUDO_ARGS = ("--users", "--verbose", "--sudo")


def run_cli(*arguments):
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    return subprocess.run(  # noqa: S603
        [sys.executable, "-B", "-m", triage.__package__, *arguments],
        cwd=ROOT,
        env=env,
        capture_output=True,
        encoding="utf-8",
        timeout=10,
        check=False,
    )


@pytest.fixture
def cli_config(monkeypatch, tmp_path):
    path = tmp_path / "config.toml"
    reports = json.dumps(str(tmp_path / "configured-reports"))
    logs = json.dumps(str(tmp_path / "configured-logs"))
    path.write_text(
        f"[paths]\nreports = {reports}\nlogs = {logs}\n", encoding="utf-8"
    )

    def get_config(timestamp):
        configuration = Config(timestamp)
        configuration.config_path = path
        return configuration

    monkeypatch.setattr(controller, "Config", get_config)
    return path


@pytest.fixture
def invoke(monkeypatch, cli_config, isolated_logging):
    def main(*arguments):
        monkeypatch.setattr(sys, "argv", [triage.__name__, *arguments])
        with isolated_logging(), pytest.raises(SystemExit) as stopped:
            triage.main()
        return stopped.value.code

    return main


@with_locale_response
def network_result(command, **options):
    key = command_key(command)
    if key == ("cat", "/etc/resolv.conf"):
        return completed(command, b"nameserver 192.0.2.1\n")
    if key[0] == "ip":
        return completed(command, b"[]")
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


@pytest.mark.parametrize(
    "arguments, message",
    [
        (["--network", "--export", "yaml"], "yaml"),
        (["--network", "--output"], "expected at least one argument"),
    ],
    ids=["unknown-format", "missing-format"],
)
def test_invalid_report_formats_return_argument_exit_code(arguments, message):
    result = run_cli(*arguments)

    assert result.returncode == ExitCode.INVALID_ARGUMENTS
    assert message in result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize(
    "arguments, message",
    [
        (["--output", "json"], "Choose at least one information flag."),
        (
            ["--all", "--network", "--export", "json"],
            "Use --all or individual information flags",
        ),
        (
            ["--network", "--verbose", "--sudo", "--output", "json"],
            "--sudo is only supported",
        ),
        (["--config", "--all"], "Use --config alone"),
        (["--config", "--network"], "Use --config alone"),
    ],
    ids=[
        "missing-category",
        "all-and-category",
        "sudo-category",
        "config-and-all",
        "config-and-category",
    ],
)
def test_invalid_selection_stops_before_running_commands(
    capsys, invoke, system_commands, arguments, message
):
    outcome = invoke(*arguments)

    captured = capsys.readouterr()
    assert outcome == ExitCode.INVALID_ARGUMENTS
    assert message in captured.err
    system_commands.assert_not_called()


# CONFIGURATION


def test_config_only_displays_paths_without_creating_them(
    invoke, system_commands, tmp_path, capsys
):
    system_commands.side_effect = network_result

    outcome = invoke("--config")

    terminal = capsys.readouterr().out
    assert "Configuration: success" in terminal
    assert str(tmp_path / "configured-reports") in terminal
    assert str(tmp_path / "configured-logs") in terminal
    assert not (tmp_path / "configured-reports").exists()
    assert not (tmp_path / "configured-logs").exists()
    system_commands.assert_not_called()
    assert outcome == ExitCode.SUCCESS


@pytest.mark.parametrize("missing", ["reports", "logs"])
def test_config_only_reports_missing_required_paths(
    invoke, cli_config, system_commands, missing, capsys
):
    lines = cli_config.read_text(encoding="utf-8").splitlines()
    cli_config.write_text(
        "\n".join(
            line for line in lines if not line.startswith(f"{missing} =")
        )
        + "\n",
        encoding="utf-8",
    )
    system_commands.side_effect = network_result

    outcome = invoke("--config")

    terminal = capsys.readouterr().out
    assert f"Missing required directory entries: {missing}" in terminal
    assert sorted(path.name for path in cli_config.parent.iterdir()) == [
        "config.toml"
    ]
    assert outcome != ExitCode.SUCCESS


@pytest.mark.parametrize("argument", ["--config", "--status"])
def test_missing_configuration_stops_before_creating_reports(
    invoke, cli_config, system_commands, capsys, argument
):
    cli_config.unlink()

    assert invoke(argument) == ExitCode.FAILED

    terminal = capsys.readouterr().out
    if argument == "--config":
        assert "Configuration: failed" in terminal
    assert "Configured directories" not in terminal
    assert list(cli_config.parent.iterdir()) == []
    system_commands.assert_not_called()


# SUDO


def test_declining_sudo_does_not_run_authentication(
    invoke, system_commands, monkeypatch, capsys
):
    prompt = "Allow triage to request sudo privileges? [YES/NO]"

    def decline():
        captured = capsys.readouterr()
        assert prompt in captured.err
        assert prompt not in captured.out
        return "NO"

    monkeypatch.setattr("builtins.input", decline)

    outcome = invoke(*SUDO_ARGS, "--output", "json")

    assert outcome == ExitCode.FAILED
    captured = capsys.readouterr()
    assert "Sudo privileges were not granted" in captured.err
    assert prompt not in captured.out
    system_commands.assert_not_called()


def test_sudo_authentication_runs_before_the_collector(
    system_commands, monkeypatch, cli_config, isolated_logging
):
    monkeypatch.setattr(sys, "argv", [triage.__name__, *SUDO_ARGS])
    monkeypatch.setattr("builtins.input", lambda: "YES")
    monkeypatch.setenv("PATH", "/untrusted-tools")
    system_commands.side_effect = [
        completed([tool_path("sudo"), "-v"]),
        completed([tool_path("locale"), "-a"], b"C.utf8\n"),
    ]

    controller = Controller()
    report = ReportResult(
        controller.collector.get_metadata(), controller.timestamp
    )
    monkeypatch.setattr(controller, "run_collector", lambda: report)

    with isolated_logging():
        assert controller.run() == ExitCode.SUCCESS

    assert controller.collector.sudo
    authentication, locale = system_commands.call_args_list
    assert authentication.args == ([tool_path("sudo"), "-v"],)
    assert authentication.kwargs["check"] is True
    assert authentication.kwargs["env"]["PATH"] == TRUSTED_PATH
    assert command_key(locale.args[0]) == ("locale", "-a")
    assert os.environ["PATH"] == "/untrusted-tools"


def test_sudo_without_stdin_exits_cleanly(
    invoke, system_commands, monkeypatch, capsys
):
    monkeypatch.setattr("builtins.input", Mock(side_effect=EOFError))

    assert invoke(*SUDO_ARGS, "--export", "json") == ExitCode.FAILED
    assert "standard input is closed" in capsys.readouterr().err
    system_commands.assert_not_called()


@pytest.mark.parametrize(
    "error, message",
    [
        pytest.param(
            subprocess.CalledProcessError(1, [tool_path("sudo"), "-v"]),
            "Could not validate sudo privileges",
            id="authentication-fails",
        ),
        pytest.param(
            FileNotFoundError("sudo"),
            "Sudo executable was not found",
            id="sudo-disappeared-before-execution",
        ),
    ],
)
def test_sudo_authentication_failure_exits_cleanly(
    invoke, system_commands, monkeypatch, capsys, *, error, message
):
    monkeypatch.setattr("builtins.input", lambda: "YES")
    system_commands.side_effect = error

    assert invoke(*SUDO_ARGS, "--export", "json") == ExitCode.FAILED
    assert message in capsys.readouterr().err
    assert system_commands.call_count == 1
    assert system_commands.call_args.args == ([tool_path("sudo"), "-v"],)
    assert system_commands.call_args.kwargs["check"] is True


def test_sudo_lookup_failure_stops_before_execution(
    invoke, system_commands, missing_programs, monkeypatch, capsys
):
    missing_programs.add("sudo")
    monkeypatch.setattr("builtins.input", lambda: "YES")

    assert invoke(*SUDO_ARGS, "--export", "json") == ExitCode.FAILED
    assert "Sudo executable was not found" in capsys.readouterr().err
    system_commands.assert_not_called()


# REPORTS AND EXIT CODES


def test_cli_can_display_and_export_multiple_formats(
    invoke, system_commands, tmp_path, capsys
):
    system_commands.side_effect = network_result

    outcome = invoke(
        "--network", "-o", "json", "raw-txt", "-e", "json", "raw-structured"
    )

    assert outcome == ExitCode.SUCCESS
    terminal = capsys.readouterr().out
    assert "JSON-data-Report" in terminal
    assert "}\n\nJSON-issues-Report" in terminal
    assert "TXT-raw-Report" in terminal
    assert "TXT-structured-Report" not in terminal

    reports_path = tmp_path / "configured-reports"
    json_reports = list((reports_path / "json").glob("*.json"))
    assert len(json_reports) == 2
    data_file = next(
        path for path in json_reports if path.name.startswith("json-data")
    )
    data = json.loads(data_file.read_text(encoding="utf-8"))
    assert data["network"]["dns"] == {"nameservers": ["192.0.2.1"]}
    structured_files = list(
        (reports_path / "txt").glob("txt-structured-*.txt")
    )
    assert len(structured_files) == 1
    assert "nameserver 192.0.2.1" in structured_files[0].read_text(
        encoding="utf-8"
    )
    assert not list((reports_path / "txt").glob("txt-raw-*.txt"))

    (log_file,) = (tmp_path / "configured-logs").glob("log_*.log")
    timestamp = log_file.stem.removeprefix("log_")
    assert timestamp
    assert all(
        path.stem.endswith(f"-report_{timestamp}")
        for path in json_reports + structured_files
    )
    assert f"JSON-data-Report at {timestamp}" in terminal


def test_listeners_and_services_have_raw_text_and_structured_data(
    invoke, system_commands, tmp_path, capsys
):
    raw_outputs = {
        ("ss", "-tuln"): (
            b"Netid State Local Address:Port\ntcp LISTEN 127.0.0.1:8080\n"
        ),
        (
            "systemctl",
            "list-units",
            "--type=service",
            "--state=running",
            "--no-pager",
        ): b"example.service loaded active running Example service\n",
        ("systemctl", "--failed", "--type=service", "--no-pager"): (
            b"backup.service loaded failed failed Backup service\n"
        ),
        ("systemctl", "list-sockets", "--all", "--no-pager"): (
            b"/run/example.sock example.socket example.service\n"
        ),
    }
    structured_outputs = {
        ("ss", "-H", "-O", "-tuln"): b"tcp LISTEN 0 128 127.0.0.1:8080 *:*\n",
        (
            "systemctl",
            "--no-pager",
            "--no-legend",
            "--plain",
            "--full",
            "--output=json",
            "list-units",
            "--type=service",
            "--all",
        ): b'[{"unit":"example.service","active":"active","sub":"running"}]\n',
        (
            "systemctl",
            "--no-pager",
            "--no-legend",
            "--plain",
            "--full",
            "--output=json",
            "list-sockets",
            "--all",
        ): b'[{"unit":"example.socket","activates":["example.service"]}]\n',
    }
    responses = {**raw_outputs, **structured_outputs}

    @with_locale_response
    def execute(command, **options):
        key = command_key(command)
        assert key in responses, key
        return completed(command, responses[key])

    system_commands.side_effect = execute
    outcome = invoke(
        "--listeners",
        "--services",
        "-o",
        "raw-txt",
        "-e",
        "raw-structured",
        "json",
    )

    assert outcome == ExitCode.SUCCESS
    terminal = capsys.readouterr().out
    assert "LISTENERS NORMAL" in terminal
    assert "SERVICES NORMAL" in terminal
    for output in raw_outputs.values():
        assert output.decode() in terminal

    reports_path = tmp_path / "configured-reports"
    (structured_file,) = (reports_path / "txt").glob("txt-structured-*.txt")
    structured_text = structured_file.read_text(encoding="utf-8")
    for output in structured_outputs.values():
        assert output.decode() in structured_text
        assert output.decode() not in terminal
    for output in raw_outputs.values():
        assert output.decode() not in structured_text

    (data_file,) = (reports_path / "json").glob("json-data-*.json")
    assert json.loads(data_file.read_text(encoding="utf-8")) == {
        "listeners": {
            "listeners": [
                {
                    "protocol": "tcp",
                    "state": "LISTEN",
                    "receive_queue": 0,
                    "send_queue": 128,
                    "local": {"address": "127.0.0.1", "port": 8080},
                    "peer": {"address": "*", "port": "*"},
                }
            ]
        },
        "services": {
            "service_units": [
                {
                    "unit": "example.service",
                    "active": "active",
                    "sub": "running",
                }
            ],
            "socket_units": [
                {"unit": "example.socket", "activates": ["example.service"]}
            ],
        },
    }


def test_all_exports_both_profiles_across_categories(
    invoke, system_commands, tmp_path, capsys
):
    stdout = {
        ("cat", "/etc/resolv.conf"): b"nameserver 192.0.2.1\n",
        ("ss", "-tuln"): b"tcp LISTEN 127.0.0.1:8080\n",
        ("ss", "-H", "-O", "-tuln"): b"tcp LISTEN 0 128 127.0.0.1:8080 *:*\n",
    }

    @with_locale_response
    def execute(command, **options):
        key = command_key(command)
        if key not in stdout:
            raise FileNotFoundError(key[0])
        return completed(command, stdout[key])

    system_commands.side_effect = execute
    outcome = invoke("--all", "--export", "json", "raw-txt", "raw-structured")
    assert outcome == ExitCode.PARTIAL

    reports = tmp_path / "configured-reports"
    (raw_file,) = (reports / "txt").glob("txt-raw-*.txt")
    (structured_file,) = (reports / "txt").glob("txt-structured-*.txt")
    raw = raw_file.read_text(encoding="utf-8")
    structured = structured_file.read_text(encoding="utf-8")
    for category in Categories:
        assert f"[ {category.value.upper()} NORMAL ]" in raw
        assert f"[ {category.value.upper()} NORMAL ]" in structured
    assert "tcp LISTEN 127.0.0.1:8080" in raw
    assert "tcp LISTEN 0 128 127.0.0.1:8080 *:*" in structured
    assert "Output written to:" in capsys.readouterr().out

    (data_file,) = (reports / "json").glob("json-data-*.json")
    (issues_file,) = (reports / "json").glob("json-issues-*.json")
    data = json.loads(data_file.read_text(encoding="utf-8"))
    issues = json.loads(issues_file.read_text(encoding="utf-8"))
    assert set(data) == {"network", "listeners"}
    assert data["network"]["dns"] == {"nameservers": ["192.0.2.1"]}
    assert data["listeners"]["listeners"][0]["local"] == {
        "address": "127.0.0.1",
        "port": 8080,
    }
    assert issues["status"]["hostname"] == {
        "command_status": "unavailable",
        "parsing_status": None,
        "error": "hostnamectl",
        "reason": "missing_executable",
    }


def test_partial_journal_exports_data_and_preserves_source_errors(
    invoke, system_commands, tmp_path, capsys
):
    entry = b'{"MESSAGE":"Started OpenSSH server","PRIORITY":"6"}\n'
    truncated = b'{"MESSAGE":"Starting'
    timeout_warning = b"Journal read stalled\n"
    denial = b"Failed to open journal files: Permission denied\n"

    @with_locale_response
    def execute(command, **options):
        key = command_key(command)
        assert key[0] == "journalctl"
        if "--output=json" not in key:
            return completed(command)
        if "-p" in key:
            return completed(command, stderr=denial, returncode=1)
        raise subprocess.TimeoutExpired(
            command,
            options["timeout"],
            output=entry + truncated,
            stderr=timeout_warning,
        )

    system_commands.side_effect = execute
    outcome = invoke("--logs", "--export", "json", "raw-structured")
    assert outcome == ExitCode.PARTIAL

    reports = tmp_path / "configured-reports"
    (data_file,) = (reports / "json").glob("json-data-*.json")
    (issues_file,) = (reports / "json").glob("json-issues-*.json")
    (raw_file,) = (reports / "txt").glob("txt-structured-*.txt")
    assert json.loads(data_file.read_text(encoding="utf-8")) == {
        "logs": {
            "journal": [{"MESSAGE": "Started OpenSSH server", "PRIORITY": "6"}]
        }
    }
    issues = json.loads(issues_file.read_text(encoding="utf-8"))["logs"]
    journal_diagnostic = issues["journal"].pop("error")
    assert "timed out after 15 seconds" in journal_diagnostic
    assert issues == {
        "journal": {
            "command_status": "timeout",
            "parsing_status": "partial",
            "stderr": "Journal read stalled",
        },
        "journal_warnings": {
            "command_status": "denied",
            "parsing_status": None,
            "returncode": 1,
            "reason": "access_denied",
            "stderr": "Failed to open journal files: Permission denied",
        },
    }
    raw = raw_file.read_text(encoding="utf-8")
    assert (entry + truncated).decode() in raw
    assert f"stderr:\n{timeout_warning.decode()}" in raw
    assert f"stderr:\n{denial.decode()}" in raw
    assert "Output written to:" in capsys.readouterr().out


def test_missing_ip_preserves_dns_and_reports_partial_success(
    invoke, system_commands, missing_programs, capsys
):
    missing_programs.add("ip")
    system_commands.side_effect = network_result

    assert invoke("--network", "--output", "json") == ExitCode.PARTIAL
    terminal = capsys.readouterr().out
    assert "192.0.2.1" in terminal
    assert '"interfaces"' in terminal
    assert '"command_status": "unavailable"' in terminal


def test_truncated_ip_json_produces_a_partial_exit_code(
    invoke, system_commands, capsys
):
    def execute(command, **options):
        if command_key(command) == ("ip", "-j", "address", "show"):
            return completed(command, b"[")
        return network_result(command, **options)

    system_commands.side_effect = execute

    assert invoke("--network", "--output", "json") == ExitCode.PARTIAL
    terminal = capsys.readouterr().out
    assert "192.0.2.1" in terminal
    assert '"parsing_status": "invalid"' in terminal


def test_missing_ss_reports_failed_collection(
    invoke, system_commands, missing_programs, capsys
):
    missing_programs.add("ss")
    system_commands.side_effect = network_result

    assert invoke("--listeners", "--output", "json") == ExitCode.FAILED
    terminal = capsys.readouterr().out
    assert '"listeners"' in terminal
    assert '"command_status": "unavailable"' in terminal


def test_blocked_export_produces_a_failed_exit_code(
    invoke, system_commands, tmp_path, capsys
):
    blocked = tmp_path / "configured-reports"
    blocked.touch()
    system_commands.side_effect = network_result

    assert invoke("--network", "--export", "json") == ExitCode.FAILED
    terminal = capsys.readouterr().out
    assert "Export failed:" in terminal
    assert "Output written to:" not in terminal


@pytest.mark.parametrize(
    "flag, dist", [("--listeners", "debian"), ("--packages", "rocky")]
)
def test_standalone_privileged_categories_validate_sudo(
    system_commands, monkeypatch, flag, dist
):
    monkeypatch.setattr(
        "platform.freedesktop_os_release", lambda: {"ID": dist}
    )
    monkeypatch.setattr(sys, "argv", ["triage", flag, "--verbose", "--sudo"])
    monkeypatch.setattr("builtins.input", lambda: "YES")
    system_commands.side_effect = lambda command, **_: completed(command)

    controller = Controller()

    assert controller.args.sudo
    assert command_key(system_commands.call_args.args[0]) == ("sudo", "-v")
    assert system_commands.call_count == 1


@pytest.mark.parametrize("error_type", [FileNotFoundError, PermissionError])
def test_unreadable_os_release_preserves_cli_help_and_other_checks(
    error_type, monkeypatch, invoke, system_commands, capsys
):
    def read_os_release():
        raise error_type("os-release")

    monkeypatch.setattr("platform.freedesktop_os_release", read_os_release)
    assert invoke("--help") == ExitCode.SUCCESS
    assert "--export" in capsys.readouterr().out
    system_commands.assert_not_called()

    system_commands.side_effect = network_result
    assert invoke("--network", "--output", "json") == ExitCode.SUCCESS
    assert "192.0.2.1" in capsys.readouterr().out
