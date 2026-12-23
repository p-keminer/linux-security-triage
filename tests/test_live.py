import json
import os
import shutil

import pytest

from linux_security_triage.datastructures.dictionaries import COMMANDS
from linux_security_triage.datastructures.enums import (
    Categories,
    CommandStatus,
    ReportField,
)
from linux_security_triage.datastructures.models import ReportResult
from linux_security_triage.helper import parser_helper
from linux_security_triage.logic.collector import Collector
from linux_security_triage.parser.parser import TriageParser

pytestmark = pytest.mark.live


@pytest.fixture(scope="module", autouse=True)
def unprivileged_user():
    if os.geteuid() == 0:
        pytest.skip("Run live checks as an unprivileged user")


def assert_status_data(data):
    if "os_release" in data:
        assert data["os_release"]["ID"]
    for row in (*data.get("memory", {}).values(), *data.get("disk_usage", [])):
        assert all(
            isinstance(value, int)
            for key, value in row.items()
            if key != "mountpoint"
        )


@pytest.mark.parametrize("verbose", [False, True], ids=["normal", "verbose"])
@pytest.mark.parametrize(
    "category, sample_key, data_type",
    [
        (Categories.STATUS, "os_release", dict),
        (Categories.NETWORK, "interfaces", list),
        (Categories.LISTENERS, "listeners", list),
        (Categories.USERS, "identity", dict),
        (Categories.PROCESSES, "processes", list),
        (Categories.SERVICES, "service_units", list),
        (Categories.SCHEDULED, "user_crontab", list),
        (Categories.SECURITY, "kernel_settings", dict),
        (Categories.PACKAGES, "upgrades", list),
        (Categories.LOGS, "journal", list),
    ],
    ids=[category.value for category in Categories],
)
def test_live_category_preserves_data_and_source_failures(
    category, sample_key, data_type, verbose
):
    mode = "verbose" if verbose else "normal"
    commands = COMMANDS["structured"][category][mode]
    assert all(command[0] != "sudo" for command in commands)

    collector = Collector()
    collector.init(verbose=verbose, sudo=False)
    collected = collector.collect(category, "structured")
    report = ReportResult(collector.get_metadata(), "", structured=[collected])
    parsed = TriageParser(report).parse()
    data = parsed.data.get(category, {})
    issues = parsed.issues.get(category, {})
    get_key = getattr(parser_helper, f"get_{category.value}_key")
    parse_failures = []

    for result in collected.results:
        key = get_key(result.command)
        assert key is not None, result.command[0]
        if result.status == CommandStatus.SUCCESS:
            if key in issues or key not in data:
                parse_failures.append(
                    (key, result.command[0], issues.get(key))
                )
        else:
            assert issues[key][ReportField.COMMAND_STATUS] == result.status
            if not result.stdout.strip():
                assert key not in data
                assert issues[key][ReportField.PARSING_STATUS] is None

    assert not parse_failures, (
        f"Successful commands with unusable or partially parsed output: {parse_failures}"
    )
    if not data:
        unavailable = ", ".join(
            f"{row.command[0]} ({row.status.value})"
            for row in collected.results
        )
        pytest.skip(
            f"No usable live source for {category.value}: {unavailable}"
        )

    if sample_key in data:
        assert isinstance(data[sample_key], data_type)

    if category == Categories.STATUS:
        assert_status_data(data)

    for result in collected.results:
        key = get_key(result.command)
        native_status = category == Categories.STATUS and key in {
            "hostname",
            "block_devices",
            "cpu",
            "mounts",
        }
        native_network = (
            category == Categories.NETWORK and result.command[0] == "ip"
        )
        if result.status == CommandStatus.SUCCESS and (
            native_status or native_network
        ):
            assert data[key] == json.loads(result.stdout)


def test_live_child_uses_the_collector_locale(monkeypatch):
    if not shutil.which("locale"):
        pytest.skip("locale is unavailable")

    monkeypatch.setenv("LANG", "C")
    monkeypatch.setenv("LC_ALL", "C")
    monkeypatch.setenv("LANGUAGE", "de")

    collector = Collector()
    collector.init(verbose=False, sudo=False)
    result = collector.execute_command(["locale", "charmap"])

    assert result.status == CommandStatus.SUCCESS
    encoding = (
        b"UTF-8" if collector.env["LC_ALL"] == "C.UTF-8" else b"ANSI_X3.4-1968"
    )
    assert result.stdout.strip() == encoding
    assert os.environ["LC_ALL"] == "C"
