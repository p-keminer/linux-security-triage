import pytest

from parser.parser import TriageParser


@pytest.fixture
def parser():
    return TriageParser(None)
