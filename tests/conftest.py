import logging
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from linux_security_triage.helper import controller_helper
from linux_security_triage.logic import collector
from linux_security_triage.parser.parser import TriageParser
from tests.system_commands import tool_path


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--live",
        action="store_true",
        default=False,
        help="Executes live tests with real linux commands",
    )


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    if config.getoption("--live"): return  # fmt: skip
    for test in items:
        if "live" in test.keywords:
            test.add_marker(pytest.mark.skip(reason="Requires --live"))


@pytest.fixture
def parser():
    return TriageParser(None)


@pytest.fixture
def isolated_logging():
    @contextmanager
    def isolate():
        root = logging.getLogger()
        handlers, level = root.handlers, root.level
        root.handlers = []
        try:
            yield
        finally:
            for handler in root.handlers:
                handler.close()
            root.handlers = handlers
            root.setLevel(level)

    return isolate


@pytest.fixture
def missing_programs():
    return set()


@pytest.fixture
def program_lookup(monkeypatch, missing_programs):
    def lookup(*, cmd, path):
        if cmd in missing_programs or cmd.startswith("-"):
            return None
        return tool_path(cmd)

    which = Mock(side_effect=lookup)
    monkeypatch.setattr(
        controller_helper, "shutil", SimpleNamespace(which=which)
    )
    return which


@pytest.fixture
def system_commands(monkeypatch, program_lookup):
    def unexpected(command, **options):
        pytest.fail(f"Unexpected system command: {command[0]}")

    run = Mock(side_effect=unexpected)
    monkeypatch.setattr(collector.subprocess, "run", run)
    return run
