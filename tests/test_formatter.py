import errno
import json
import os
import stat
from contextlib import contextmanager, redirect_stdout
from io import TextIOWrapper
from pathlib import Path

import pytest

from linux_security_triage.datastructures.enums import (
    Categories,
    CommandStatus,
    FormattingStatus,
    OutputType,
    ProcessingStatus,
    ReportType,
)
from linux_security_triage.datastructures.models import (
    CollectionResult,
    CommandResult,
    ReportResult,
    SystemMetaData,
)
from linux_security_triage.formatter import base_formatter
from linux_security_triage.formatter.formatter_controller import (
    FormatterController,
)
from linux_security_triage.parser.parser import TriageParser


@pytest.fixture
def reports():
    os_release = CommandResult(
        ["cat", "/etc/os-release"],
        3,
        CommandStatus.SUCCESS,
        0,
        stdout='ID=ubuntu\nNAME="Beispiel für Ubuntu"\n'.encode(),
    )
    hostname = CommandResult(
        ["hostnamectl", "--json=short"],
        3,
        CommandStatus.UNAVAILABLE,
        error="hostnamectl not found",
    )
    raw = CollectionResult(Categories.STATUS, "STATUS NORMAL", [os_release])
    structured = CollectionResult(
        Categories.STATUS, "STATUS NORMAL", [os_release, hostname]
    )
    metadata = SystemMetaData("example", "test-host", "/tmp/triage")  # noqa: S108
    collected = ReportResult(
        metadata, "2026-01-02T03:04:05+00:00", [raw], [structured]
    )
    return collected, TriageParser(collected).parse()


@pytest.fixture
def formatter(tmp_path, reports):
    controller = FormatterController(None)
    controller.init(*reports, [], [], report_path=tmp_path)
    return controller


def test_output_and_export_use_the_same_content_once(
    formatter, reports, tmp_path, capsys
):
    formats = [
        OutputType.JSON,
        OutputType.RAW_TXT,
        OutputType.RAW_STRUCTURED,
        OutputType.JSON,
    ]
    formatter.init(*reports, formats, formats, report_path=tmp_path)

    assert formatter.format() == ProcessingStatus.SUCCESS

    terminal = capsys.readouterr().out
    files = {
        path.name.split("-report_", 1)[0]: path
        for path in tmp_path.glob("*/*")
    }
    assert set(files) == {
        "json-data",
        "json-issues",
        "txt-raw",
        "txt-structured",
    }

    report, parsed = reports
    for kind, path in files.items():
        format_name, report_type = kind.split("-", 1)
        heading = (
            f"{format_name.upper()}-{report_type}-Report at {report.timestamp}"
        )
        body = path.read_text(encoding="utf-8")
        assert terminal.count(f"{heading}\n\n{body}\n") == 1
        assert terminal.count(str(path)) == 1
        assert stat.S_IMODE(path.stat().st_mode) & 0o077 == 0
        assert stat.S_IMODE(path.parent.stat().st_mode) & 0o077 == 0

    assert (
        json.loads(files["json-data"].read_text(encoding="utf-8"))
        == parsed.data
    )
    assert (
        json.loads(files["json-issues"].read_text(encoding="utf-8"))
        == parsed.issues
    )
    assert "hostnamectl not found" in files["txt-structured"].read_text(
        encoding="utf-8"
    )
    assert "hostnamectl not found" not in files["txt-raw"].read_text(
        encoding="utf-8"
    )


def test_output_only_succeeds_without_export_files(
    formatter, reports, tmp_path, capsys
):
    formatter.init(*reports, [OutputType.JSON], [], report_path=tmp_path)

    assert formatter.format() == ProcessingStatus.SUCCESS

    terminal = capsys.readouterr().out
    assert "JSON-data-Report" in terminal
    assert "JSON-issues-Report" in terminal
    assert list(tmp_path.iterdir()) == []


def test_export_only_prints_file_names_without_report_bodies(
    formatter, reports, tmp_path, capsys
):
    formatter.init(*reports, [], [OutputType.JSON], report_path=tmp_path)

    assert formatter.format() == ProcessingStatus.SUCCESS

    terminal = capsys.readouterr().out
    files = list((tmp_path / "json").glob("*.json"))
    assert len(files) == 2
    assert all(str(path) in terminal for path in files)
    assert "JSON-data-Report" not in terminal
    assert "JSON-issues-Report" not in terminal


def test_first_export_creates_a_private_report_directory(
    formatter, reports, tmp_path
):
    report_path = tmp_path / "configured-reports"
    formatter.init(*reports, [], [OutputType.JSON], report_path=report_path)

    umask = os.umask(0o022)
    try:
        status = formatter.format()
    finally:
        os.umask(umask)

    assert status == ProcessingStatus.SUCCESS
    assert stat.S_IMODE((report_path / "json").stat().st_mode) == 0o700
    assert stat.S_IMODE(report_path.stat().st_mode) == 0o700


def test_file_in_place_of_export_directory_is_reported(
    formatter, reports, tmp_path, capsys
):
    blocked = tmp_path / "json"
    blocked.write_text("existing data", encoding="utf-8")
    formatter.init(*reports, [], [OutputType.JSON], report_path=tmp_path)

    assert formatter.format() == ProcessingStatus.FAILED

    terminal = capsys.readouterr().out
    assert "Export failed:" in terminal
    assert "json (data)" in terminal
    assert "json (issues)" in terminal
    assert "Output written to:" not in terminal
    assert blocked.read_text(encoding="utf-8") == "existing data"


def test_export_continues_when_one_format_fails(
    formatter, reports, tmp_path, capsys
):
    (tmp_path / "json").touch()
    formatter.init(
        *reports,
        [],
        [OutputType.JSON, OutputType.RAW_TXT],
        report_path=tmp_path,
    )

    assert formatter.format() == ProcessingStatus.PARTIAL

    terminal = capsys.readouterr().out
    assert "Export failed:" in terminal
    assert "Output written to:" in terminal
    files = list((tmp_path / "txt").glob("*.txt"))
    assert len(files) == 1
    assert "ID=ubuntu" in files[0].read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "outputs",
    [[], [OutputType.JSON]],
    ids=["export-only", "display-and-export"],
)
def test_export_files_survive_a_closed_stdout_pipe(
    formatter, reports, tmp_path, caplog, outputs
):
    formatter.init(*reports, outputs, [OutputType.JSON], report_path=tmp_path)
    reader, writer = os.pipe()
    os.close(reader)

    with (
        TextIOWrapper(
            os.fdopen(writer, "wb", buffering=0),
            encoding="utf-8",
            write_through=True,
        ) as stdout,
        redirect_stdout(stdout),
        caplog.at_level("DEBUG", logger=base_formatter.__name__),
    ):
        status = formatter.format()

    assert status == ProcessingStatus.PARTIAL
    assert len(list((tmp_path / "json").glob("*.json"))) == 2
    assert "Failed to write export summary" in caplog.text
    if outputs:
        assert "Failed to write json-data report to stdout" in caplog.text
        assert "Failed to write json-issues report to stdout" in caplog.text


def test_existing_report_is_not_overwritten(formatter):
    json_formatter = formatter.formatter_json
    path = json_formatter.create_file('{"report":"first"}', ReportType.DATA)
    assert path is not None

    assert (
        json_formatter.create_file('{"report":"second"}', ReportType.DATA)
        is None
    )
    assert path.read_text(encoding="utf-8") == '{"report":"first"}'
    assert json_formatter.statuses == [
        FormattingStatus.SUCCESS,
        FormattingStatus.FAILED,
    ]


@pytest.mark.parametrize(
    "cleanup_denied", [False, True], ids=["removed", "permission-denied"]
)
def test_failed_disk_write_reports_failure_and_attempts_cleanup(
    formatter, monkeypatch, tmp_path, caplog, cleanup_denied
):
    json_formatter = formatter.formatter_json
    fdopen = os.fdopen

    @contextmanager
    def fail_on_close(*args, **kwargs):
        with fdopen(*args, **kwargs) as file:
            yield file
        raise OSError(errno.ENOSPC, "No space left on device")

    def deny_unlink(self, *, missing_ok=False):
        raise PermissionError(errno.EACCES, "unlink denied", self)

    with (
        monkeypatch.context() as patch,
        caplog.at_level("DEBUG", logger=base_formatter.__name__),
    ):
        patch.setattr(base_formatter.os, "fdopen", fail_on_close)
        if cleanup_denied:
            patch.setattr(Path, "unlink", deny_unlink)

        assert (
            json_formatter.create_file('{"report":"example"}', ReportType.DATA)
            is None
        )

    files = list((tmp_path / "json").iterdir())
    if cleanup_denied:
        (path,) = files
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        assert f"Created {path} but couldn't delete" in caplog.text
    else:
        assert files == []
    assert "No space left on device" in caplog.text
    assert json_formatter.statuses == [FormattingStatus.FAILED]
