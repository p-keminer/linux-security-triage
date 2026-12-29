import os

import pytest

from linux_security_triage.datastructures.commands import TRUSTED_PATH
from linux_security_triage.datastructures.enums import CommandStatus
from linux_security_triage.helper import controller_helper
from linux_security_triage.logic.collector import Collector
from tests.system_commands import completed, tool_path


def test_lookup_uses_the_configured_trusted_path(program_lookup, monkeypatch):
    monkeypatch.setenv("PATH", "/untrusted-tools")

    assert controller_helper.get_full_path("ip") == tool_path("ip")
    program_lookup.assert_called_once_with(
        cmd="ip", path="/usr/sbin:/usr/bin:/sbin:/bin"
    )


def test_trusted_lookup_ignores_programs_only_on_the_inherited_path(
    tmp_path, monkeypatch
):
    trusted = tmp_path / "trusted"
    untrusted = tmp_path / "untrusted"
    trusted.mkdir()
    untrusted.mkdir()

    trusted_program = trusted / "triage-example"
    for path in (
        trusted_program,
        untrusted / "triage-example",
        untrusted / "triage-not-trusted",
    ):
        path.touch(mode=0o700)

    monkeypatch.setattr(controller_helper, "TRUSTED_PATH", str(trusted))
    monkeypatch.setenv("PATH", str(untrusted))

    assert controller_helper.get_full_path("triage-example") == str(
        trusted_program
    )
    assert controller_helper.get_full_path("triage-not-trusted") is None


@pytest.mark.parametrize(
    "arguments, expected, programs",
    [
        (
            ["cat", "/etc/resolv.conf"],
            [tool_path("cat"), "/etc/resolv.conf"],
            {"cat"},
        ),
        (
            ["sudo", "-v"],
            [tool_path("sudo"), "-v"],
            {"sudo"},
        ),
        (
            ["sudo", "-n", "journalctl", "--output=json", "-n", "100"],
            [
                tool_path("sudo"),
                "-n",
                tool_path("journalctl"),
                "--output=json",
                "-n",
                "100",
            ],
            {"sudo", "journalctl"},
        ),
    ],
    ids=["ordinary", "sudo-authentication", "sudo-command"],
)
def test_resolving_a_command_preserves_its_arguments(
    program_lookup, arguments, expected, programs
):
    original = arguments.copy()

    resolved = controller_helper.resolve_executable(arguments)

    assert resolved == expected
    assert arguments == original
    assert program_lookup.call_count == len(programs)
    assert {
        lookup.kwargs["cmd"] for lookup in program_lookup.call_args_list
    } == programs
    assert all(
        lookup.kwargs["path"] == TRUSTED_PATH
        for lookup in program_lookup.call_args_list
    )


def test_missing_sudo_target_is_unavailable_without_starting_sudo(
    system_commands, missing_programs
):
    missing_programs.add("journalctl")
    system_commands.return_value = completed(
        [tool_path("locale"), "-a"], b"C.utf8\n"
    )
    system_commands.side_effect = None
    collector = Collector()
    collector.init(verbose=True, sudo=True)
    command = ["sudo", "journalctl", "-b"]

    result = collector.execute_command(command)

    assert result.status == CommandStatus.UNAVAILABLE
    assert result.returncode is None
    assert result.command == command
    assert "journalctl" in result.error
    assert system_commands.call_count == 1
    assert system_commands.call_args.args == ([tool_path("locale"), "-a"],)


def test_child_environment_keeps_locale_and_leaves_the_parent_alone(
    system_commands, monkeypatch
):
    monkeypatch.setenv("PATH", "/untrusted-tools")
    monkeypatch.setenv("LC_ALL", "fr_FR.UTF-8")
    monkeypatch.setenv("LANG", "fr_FR.UTF-8")
    monkeypatch.setenv("LANGUAGE", "de:fr")
    monkeypatch.setenv("TRIAGE_TEST_INHERITED", "kept")
    system_commands.side_effect = [
        completed([tool_path("locale"), "-a"], b"C.utf8\n"),
        completed(
            [tool_path("cat"), "/etc/resolv.conf"], b"nameserver 192.0.2.1\n"
        ),
    ]

    collector = Collector()
    collector.init(verbose=False, sudo=False)
    result = collector.execute_command(["cat", "/etc/resolv.conf"])

    assert result.status == CommandStatus.SUCCESS
    probe, command = system_commands.call_args_list
    assert probe.kwargs["env"]["LC_ALL"] == "C"
    child_env = command.kwargs["env"]
    assert child_env["PATH"] == TRUSTED_PATH
    assert child_env["LC_ALL"] == child_env["LANG"] == "C.UTF-8"
    assert child_env["TRIAGE_TEST_INHERITED"] == "kept"
    assert "LANGUAGE" not in child_env
    assert os.environ["PATH"] == "/untrusted-tools"
    assert os.environ["LC_ALL"] == os.environ["LANG"] == "fr_FR.UTF-8"
    assert os.environ["LANGUAGE"] == "de:fr"


def test_locale_probe_uses_the_controlled_child_path(
    system_commands, monkeypatch
):
    monkeypatch.setenv("PATH", "/untrusted-tools")
    system_commands.return_value = completed(
        [tool_path("locale"), "-a"], b"C.utf8\n"
    )
    system_commands.side_effect = None

    collector = Collector()
    collector.init(verbose=False, sudo=False)

    assert system_commands.call_count == 1
    assert system_commands.call_args.args == ([tool_path("locale"), "-a"],)
    assert system_commands.call_args.kwargs["env"]["PATH"] == TRUSTED_PATH
