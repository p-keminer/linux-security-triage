import logging
from contextlib import contextmanager

import pytest

from linux_security_triage.parser.parser import TriageParser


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
