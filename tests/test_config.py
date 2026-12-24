import errno
import json
import logging
import stat
from pathlib import Path
from unittest.mock import Mock

import pytest

from linux_security_triage.config import Config
from linux_security_triage.datastructures.enums import ConfigStatus
from linux_security_triage.datastructures.models import ConfigResult

TIMESTAMP = "2026-01-02T03:04:05.123456+00:00"


@pytest.fixture
def config(tmp_path):
    configuration = Config(TIMESTAMP)
    configuration.config_path = tmp_path / "config.toml"
    return configuration


# CONFIGURATION


def test_packaged_configuration_loads_and_expands_paths():
    configuration = Config(TIMESTAMP)

    assert configuration.load_config()
    configuration.validate_config()

    assert configuration.result.statuses == [
        ConfigStatus.SUCCESS,
        ConfigStatus.SUCCESS,
    ]
    assert not configuration.result.missing
    assert {"reports", "logs"} <= configuration.result.paths.keys()
    for name in ("reports", "logs"):
        assert (
            configuration.result.paths[name]
            == Path(configuration.dirs["paths"][name]).expanduser()
        )
        assert configuration.result.paths[name].is_absolute()


def test_validating_absolute_paths_has_no_filesystem_side_effects(
    config, tmp_path
):
    paths = {name: tmp_path / name for name in ("reports", "logs", "history")}
    entries = [
        f"{name} = {json.dumps(str(path))}" for name, path in paths.items()
    ]
    config.config_path.write_text(
        "\n".join(["[paths]", *entries]) + "\n", encoding="utf-8"
    )

    assert config.load_config()
    config.validate_config()

    assert config.result == ConfigResult(
        paths=paths,
        statuses=[ConfigStatus.SUCCESS, ConfigStatus.SUCCESS],
    )
    assert list(tmp_path.iterdir()) == [config.config_path]


@pytest.mark.parametrize(
    "data, status",
    [
        (None, ConfigStatus.UNAVAILABLE),
        (b"[paths\n", ConfigStatus.INVALID),
        (b'[paths]\nlogs = "/tmp/logs\xff"\n', ConfigStatus.INVALID),
    ],
    ids=["missing-file", "invalid-toml", "invalid-utf8"],
)
def test_load_config_records_missing_or_invalid_files(config, data, status):
    if data is not None:
        config.config_path.write_bytes(data)

    assert config.load_config() is False
    assert config.result == ConfigResult(statuses=[status])


@pytest.mark.parametrize(
    "error, status",
    [
        (
            PermissionError(errno.EACCES, "permission denied"),
            ConfigStatus.DENIED,
        ),
        (OSError(errno.EIO, "read error"), ConfigStatus.FAILED),
    ],
    ids=["permission-denied", "io-error"],
)
def test_load_config_classifies_read_errors(
    config, monkeypatch, error, status
):
    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", Mock(side_effect=error))
        loaded = config.load_config()

    assert loaded is False
    assert config.result == ConfigResult(statuses=[status])


@pytest.mark.parametrize(
    "data",
    ["other = 1\n", "paths = []\n"],
    ids=["missing-paths", "wrong-type"],
)
def test_validation_rejects_missing_or_invalid_paths_section(config, data):
    config.config_path.write_text(data, encoding="utf-8")

    assert config.load_config()
    config.validate_config()

    assert config.result.paths == {}
    assert config.result.statuses == [
        ConfigStatus.SUCCESS,
        ConfigStatus.INVALID,
    ]


@pytest.mark.parametrize(
    "entry",
    [
        'unknown = "/tmp/unused"',
        "analysis = 42",
        'history = "relative/history"',
    ],
    ids=["unknown-name", "wrong-type", "relative-path"],
)
def test_validation_keeps_valid_paths_when_an_extra_entry_is_invalid(
    config, tmp_path, entry
):
    reports, logs = (tmp_path / name for name in ("reports", "logs"))
    config.config_path.write_text(
        f"[paths]\nreports = {json.dumps(str(reports))}\nlogs = {json.dumps(str(logs))}\n{entry}\n",
        encoding="utf-8",
    )

    assert config.load_config()
    config.validate_config()

    assert config.result.paths == {"reports": reports, "logs": logs}
    assert not config.result.missing
    assert ConfigStatus.INVALID in config.result.statuses


@pytest.mark.parametrize("missing", ["reports", "logs"])
def test_validation_lists_missing_required_entries(config, tmp_path, missing):
    supplied = "reports" if missing == "logs" else "logs"
    directory = tmp_path / supplied
    config.config_path.write_text(
        f"[paths]\n{supplied} = {json.dumps(str(directory))}\n",
        encoding="utf-8",
    )

    assert config.load_config()
    config.validate_config()

    assert config.result.paths == {supplied: directory}
    assert config.result.missing == {missing}
    assert ConfigStatus.INVALID in config.result.statuses


# LOGGING


def test_logging_creates_a_private_timestamped_utf8_file(
    config, tmp_path, isolated_logging
):
    logs = tmp_path / "logs"

    with isolated_logging():
        config.config_logs(logs)
        logging.getLogger(__name__).debug("Diagnose für System")

    path = logs / f"log_{TIMESTAMP}.log"
    assert "Diagnose für System" in path.read_text(encoding="utf-8")
    assert stat.S_IMODE(logs.stat().st_mode) == 0o700
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert config.result.statuses == [
        ConfigStatus.SUCCESS,
        ConfigStatus.SUCCESS,
    ]


def test_logging_keeps_an_existing_log_file(
    config, tmp_path, isolated_logging
):
    logs = tmp_path / "logs"
    logs.mkdir()
    path = logs / f"log_{TIMESTAMP}.log"
    path.write_text("existing log", encoding="utf-8")

    with isolated_logging():
        config.config_logs(logs)

    assert path.read_text(encoding="utf-8") == "existing log"
    assert config.result.statuses == [ConfigStatus.UNAVAILABLE]


def test_logging_reports_a_file_blocking_the_log_directory(
    config, tmp_path, isolated_logging
):
    logs = tmp_path / "logs"
    logs.write_text("existing data", encoding="utf-8")

    with isolated_logging():
        config.config_logs(logs)

    assert logs.read_text(encoding="utf-8") == "existing data"
    assert config.result.statuses == [ConfigStatus.UNAVAILABLE]


@pytest.mark.parametrize(
    "operation",
    ["FileHandler", "basicConfig"],
    ids=["open-handler", "configure-logging"],
)
def test_logging_removes_a_new_file_after_initialization_failure(
    config,
    tmp_path,
    isolated_logging,
    monkeypatch,
    operation,
):
    logs = tmp_path / "logs"
    failure = Mock(
        side_effect=OSError(errno.EIO, "logging initialization failed")
    )
    monkeypatch.setattr(logging, operation, failure)

    with isolated_logging():
        config.config_logs(logs)

    failure.assert_called_once()
    assert list(logs.iterdir()) == []
    assert config.result.statuses == [
        ConfigStatus.SUCCESS,
        ConfigStatus.UNAVAILABLE,
    ]


def test_failed_log_cleanup_is_reported(config, tmp_path, monkeypatch, caplog):
    logs = tmp_path / "logs"
    path = logs / f"log_{TIMESTAMP}.log"
    with (
        monkeypatch.context() as patch,
        caplog.at_level(logging.DEBUG, logger=Config.__module__),
    ):
        patch.setattr(
            logging,
            "FileHandler",
            Mock(side_effect=OSError(errno.EIO, "logging open failed")),
        )
        patch.setattr(
            Path,
            "unlink",
            Mock(side_effect=PermissionError(errno.EACCES, "unlink denied")),
        )
        config.config_logs(logs)

    assert config.result.statuses == [
        ConfigStatus.SUCCESS,
        ConfigStatus.UNAVAILABLE,
        ConfigStatus.FAILED,
    ]
    assert path.read_bytes() == b""
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert "unlink denied" in caplog.text
    assert f"Created {path} but couldn't delete" in caplog.text
