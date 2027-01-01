import copy
import json

import pytest

from linux_security_triage.datastructures.dictionaries import COMMANDS
from linux_security_triage.datastructures.enums import (
    Categories,
    CommandStatus,
    ParsingStatus,
)
from linux_security_triage.datastructures.models import (
    CollectionResult,
    ParsingResult,
    ReportResult,
)
from linux_security_triage.formatter.json_formatter import JsonFormatter
from linux_security_triage.logic.collector import Collector
from linux_security_triage.parser.parser import TriageParser
from tests.system_commands import command_key, completed, with_locale_response

SUCCESS = ParsingStatus.SUCCESS
PARTIAL = ParsingStatus.PARTIAL
INVALID = ParsingStatus.INVALID


@pytest.mark.parametrize(
    "stdout, expected",
    [
        (b"", ParsingResult([], SUCCESS)),
        (
            b"Waiting for process with pid 128 to finish.\n"
            b"Last metadata expiration check: 0:01:00 ago on Wed 01 Jan 2027.\n",
            ParsingResult([], SUCCESS),
        ),
        (
            b"cryptsetup-libs.x86_64   2:2.7.5-2.el10   baseos\n"
            b"truncated-package.x86_64  1.0-1.el10\n",
            ParsingResult(
                [
                    {
                        "package": "cryptsetup-libs",
                        "architecture": "x86_64",
                        "version": "2:2.7.5-2.el10",
                        "source": "baseos",
                    }
                ],
                PARTIAL,
            ),
        ),
        (b"Error: failed to download metadata", ParsingResult(None, INVALID)),
    ],
)
def test_dnf_upgrades(parser, stdout, expected):
    assert parser.parse_dnf_upgrades(stdout) == expected


def test_dnf_upgrades_preserve_replacement_relationships(parser):
    parsed = parser.parse_dnf_upgrades(
        b"Obsoleting Packages\n"
        b"new-tool.x86_64       2.0-2.el10      baseos\n"
        b"    old-tool.x86_64   1.0-1.el9       @System\n"
    )

    assert parsed == ParsingResult(
        [
            {
                "package": "new-tool",
                "architecture": "x86_64",
                "version": "2.0-2.el10",
                "source": "baseos",
                "obsoletes": [
                    {
                        "package": "old-tool",
                        "architecture": "x86_64",
                        "version": "1.0-1.el9",
                        "source": "@System",
                    }
                ],
            }
        ],
        SUCCESS,
    )


def test_dnf_repositories_keep_multiple_tags_and_valid_repository_blocks(
    parser,
):
    parsed = parser.parse_dnf_repositories(
        b"DNF version: 4.20.0\n"
        b"Repo-id            : baseos\n"
        b"Repo-name          : Rocky Linux - BaseOS\n"
        b"                     for x86_64\n"
        b"Repo-distro-tags   : [cpe:/o:rocky:rocky:10]: Rocky, Linux\n"
        b"Repo-distro-tags   : [cpe:/o:rocky:rocky:10.3]: Rocky\n"
        b"Repo-pkgs          : 1,973\n"
        b"unexpected line\n"
        b"Repo-id            : extras\n"
        b"Repo-filename      : /etc/yum.repos.d/rocky-extras.repo\n"
        b"Total packages: 1,974\n"
    )

    assert parsed == ParsingResult(
        {
            "sources": [
                {
                    "id": "baseos",
                    "name": "Rocky Linux - BaseOS for x86_64",
                    "distro_tags": [
                        "[cpe:/o:rocky:rocky:10]: Rocky, Linux",
                        "[cpe:/o:rocky:rocky:10.3]: Rocky",
                    ],
                    "pkgs": 1973,
                },
                {
                    "id": "extras",
                    "filename": "/etc/yum.repos.d/rocky-extras.repo",
                },
            ],
            "total_packages": 1974,
        },
        PARTIAL,
    )


@pytest.mark.parametrize(
    "stdout, expected",
    [
        (
            b"Loaded plugins: config-manager\nTotal packages: 0\n",
            ParsingResult({"sources": [], "total_packages": 0}, SUCCESS),
        ),
        (b"Repo-name: No repository identifier", ParsingResult(None, INVALID)),
    ],
)
def test_dnf_repositories_distinguish_empty_and_unusable_output(
    parser, stdout, expected
):
    assert parser.parse_dnf_repositories(stdout) == expected


def test_rpm_query_preserves_versions_and_skips_malformed_rows(parser):
    assert parser.parse_rpm_packages(
        b"kernel\t6.12.0-1.el10\tx86_64\n"
        b"kernel\t2:6.12.0-2.el10\tx86_64\n"
        b"kernel-tools\t6.12.0-2.el10\n"
    ) == ParsingResult(
        [
            {
                "package": "kernel",
                "version": "6.12.0-1.el10",
                "architecture": "x86_64",
            },
            {
                "package": "kernel",
                "version": "2:6.12.0-2.el10",
                "architecture": "x86_64",
            },
        ],
        PARTIAL,
    )


def test_rpm_verification_distinguishes_file_findings_and_incomplete_checks(
    parser,
):
    assert parser.parse_rpm_verification(
        b"missing   c /etc/example/actual missing.conf\n"
        b"missing   c /etc/example/private.conf (Permission denied)\n"
        b"missing     /usr/share/example/data (Input/output error)\n"
        b"..?......  c /etc/example/unreadable.conf\n"
        b"S.5....T.  c /etc/example/changed.conf\n"
        b"S.5....T.  c\n"
    ) == ParsingResult(
        [
            {
                "flags": "missing",
                "path": "/etc/example/actual missing.conf",
                "type": "c",
                "status": "missing",
            },
            {
                "flags": "missing",
                "path": "/etc/example/private.conf",
                "reason": "Permission denied",
                "type": "c",
                "status": "denied",
            },
            {
                "flags": "missing",
                "path": "/usr/share/example/data",
                "reason": "Input/output error",
                "status": "incomplete",
            },
            {
                "flags": "..?......",
                "path": "/etc/example/unreadable.conf",
                "type": "c",
                "status": "incomplete",
            },
            {
                "flags": "S.5....T.",
                "path": "/etc/example/changed.conf",
                "type": "c",
                "status": "different",
            },
        ],
        PARTIAL,
    )


@pytest.mark.parametrize(
    "method, stdout, expected",
    [
        ("parse_rpm_packages", b"", ParsingResult([], SUCCESS)),
        (
            "parse_rpm_packages",
            b"error: cannot open database",
            ParsingResult(None, INVALID),
        ),
        ("parse_rpm_verification", b"", ParsingResult([], SUCCESS)),
        ("parse_rpm_verification", b"missing c", ParsingResult(None, INVALID)),
    ],
)
def test_rpm_empty_and_invalid_output(parser, method, stdout, expected):
    assert getattr(parser, method)(stdout) == expected


@pytest.mark.parametrize(
    "command, returncode, stdout, stderr, status",
    [
        (
            ["dnf", "check-update"],
            100,
            b"example.noarch 2-1 baseos\n",
            b"",
            CommandStatus.SUCCESS,
        ),
        (
            ["dnf", "check"],
            1,
            b"example has missing requires of dependency\n",
            b"Error: Check discovered 1 problem(s)\n",
            CommandStatus.SUCCESS,
        ),
        (
            ["dnf", "check"],
            1,
            b"",
            b"Error: cannot open database",
            CommandStatus.FAILED,
        ),
        (["dnf", "check"], 100, b"", b"", CommandStatus.FAILED),
        (
            ["rpm", "-Va"],
            1,
            b"",
            b"missing c /etc/example.conf\n",
            CommandStatus.SUCCESS,
        ),
        (
            ["rpm", "-Va"],
            1,
            b"",
            b"error: cannot open Packages database",
            CommandStatus.FAILED,
        ),
        (
            ["rpm", "-Va"],
            1,
            b"",
            b"error: Permission denied opening database",
            CommandStatus.DENIED,
        ),
        (
            ["rpm", "-Va"],
            -9,
            b"missing /etc/example.conf\n",
            b"",
            CommandStatus.FAILED,
        ),
        (["getent", "group", "sudo"], 2, b"", b"", CommandStatus.SUCCESS),
        (
            ["aa-status", "--json"],
            4,
            b"",
            b"You do not have enough privilege to read the profile set.\n",
            CommandStatus.DENIED,
        ),
    ],
)
def test_collector_preserves_command_specific_meaning(
    system_commands, command, returncode, stdout, stderr, *, status
):
    system_commands.return_value = completed(
        command, stdout, stderr, returncode
    )
    system_commands.side_effect = None

    result = Collector().execute_command(command)

    assert result.status == status
    assert (result.returncode, result.stdout, result.stderr) == (
        returncode,
        stdout,
        stderr,
    )


def test_rocky_commands_reach_json_reports_without_changing_collected_results(
    monkeypatch, system_commands
):
    monkeypatch.setattr(
        "platform.freedesktop_os_release",
        lambda: {"ID": "rocky", "ID_LIKE": "rhel centos fedora"},
    )

    @with_locale_response
    def execute(command, **_):
        key = command_key(command)
        if key == ("dnf", "check-update"):
            return completed(
                command,
                b"kernel.x86_64 6.12.0-2.el10 baseos\n",
                returncode=100,
            )
        if key == ("dnf", "check"):
            return completed(command)
        if key == ("dnf", "repolist", "-v"):
            return completed(command, b"Repo-id: baseos\nRepo-name: BaseOS\n")
        if key[:3] == ("rpm", "-qa", "--queryformat"):
            assert key[3] == "%{NAME}\t%{EVR}\t%{ARCH}\n"
            return completed(command, b"kernel\t2:6.12.0-1.el10\tx86_64\n")
        if key == ("rpm", "-Va", "--noscripts"):
            return completed(
                command,
                stderr=b"missing c /etc/example.conf (Permission denied)\n",
                returncode=1,
            )
        if key[:2] == ("systemctl", "show"):
            return completed(command, b"LoadState=not-found\n")
        if key == ("snap", "list"):
            raise FileNotFoundError("snap")
        pytest.fail(f"Unexpected package command: {key}")

    system_commands.side_effect = execute
    collector = Collector()
    collector.init(verbose=True, sudo=False)
    collected = collector.collect(Categories.PACKAGES, "structured")
    before = copy.deepcopy(collected)
    report = TriageParser(
        ReportResult(collector.metadata, "", structured=[collected])
    ).parse()
    formatter = JsonFormatter(report, None)

    packages = json.loads(formatter.format_data(report.data))["packages"]
    assert packages["upgrades"][0]["version"] == "6.12.0-2.el10"
    assert packages["package_audit"] == []
    assert packages["package_policy"]["sources"] == [
        {"id": "baseos", "name": "BaseOS"}
    ]
    assert packages["installed_packages"][0]["version"] == "2:6.12.0-1.el10"
    assert packages["automatic_updates"] == [{"LoadState": "not-found"}]
    assert packages["package_verification"][0]["status"] == "denied"
    assert json.loads(formatter.format_data(report.issues))["packages"] == {
        "package_verification": {
            "command_status": "success",
            "parsing_status": "partial",
            "stderr": "missing c /etc/example.conf (Permission denied)",
            "returncode": 1,
        },
        "snaps": {
            "command_status": "unavailable",
            "parsing_status": None,
            "error": "snap",
            "reason": "missing_executable",
        },
    }
    assert collected == before


def test_update_code_without_update_rows_is_not_an_empty_success(
    system_commands,
):
    command = ["dnf", "check-update"]
    system_commands.side_effect = [
        completed(
            command,
            b"Last metadata expiration check: 0:01:00 ago.\n",
            returncode=100,
        )
    ]
    collector = Collector()
    result = collector.execute_command(command)
    collection = CollectionResult(
        Categories.PACKAGES, "PACKAGES NORMAL", [result]
    )

    parsed = TriageParser(
        ReportResult(collector.metadata, "", structured=[collection])
    ).parse()

    assert not parsed.data
    assert parsed.issues["packages"]["upgrades"] == {
        "command_status": CommandStatus.SUCCESS,
        "parsing_status": INVALID,
        "returncode": 100,
    }


@pytest.mark.parametrize("profile", ["raw", "structured"])
@pytest.mark.parametrize("mode", ["verbose", "verbose_sudo"])
def test_rpm_commands_use_full_versions_and_skip_verify_scripts(profile, mode):
    commands = COMMANDS[profile]["packages_rocky"][mode]
    (verify,) = (argv for argv in commands if "-Va" in argv)
    (query,) = (argv for argv in commands if "-qa" in argv)

    assert "--noscripts" in verify
    assert (verify[0] == "sudo") == (mode == "verbose_sudo")
    assert "%{EVR}" in query[query.index("--queryformat") + 1]


def test_rpm_missing_preserves_parenthesized_filenames(parser):
    parsed = parser.parse_rpm_verification(
        b"missing c /etc/example (backup)\n"
        b"missing c /etc/example (previous) (Permission denied)\n"
    )

    assert parsed == ParsingResult(
        [
            {
                "flags": "missing",
                "path": "/etc/example (backup)",
                "type": "c",
                "status": "missing",
            },
            {
                "flags": "missing",
                "path": "/etc/example (previous)",
                "reason": "Permission denied",
                "type": "c",
                "status": "denied",
            },
        ],
        PARTIAL,
    )
