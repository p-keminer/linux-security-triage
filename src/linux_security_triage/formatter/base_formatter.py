import logging
import os
import sys
from abc import ABC, abstractmethod
from logging import getLogger
from pathlib import Path

from linux_security_triage.datastructures.enums import (
    FormattingStatus,
    ReportType,
)

# from shutil import get_terminal_size
from linux_security_triage.datastructures.models import (
    ExportResult,
    ParsedReportResult,
    ReportResult,
)


class Formatter(ABC):
    def __init__(
        self,
        result: ParsedReportResult | ReportResult | None,
        report_path: Path | None,
    ) -> None:
        self.result = result
        self.format = self.set_format()
        self.report_path = report_path
        self.logger = getLogger(__name__)
        self.statuses: list[FormattingStatus] = []

    def set_result(self, result: ParsedReportResult | ReportResult) -> None:
        self.result = result

    @abstractmethod
    def set_format(self) -> str:
        pass

    @abstractmethod
    def format_data(self, data: dict | list) -> str:
        pass

    def set_report_path(self, report_path: Path) -> None:
        self.report_path = report_path

    def print_output(self, data: str, typ: ReportType) -> None:
        try:
            print(
                f"{self.format.upper()}-{typ.value}-Report at {self.result.timestamp}\n"
            )
            print(data, end="\n\n")
            sys.stdout.flush()
        except (OSError, UnicodeError) as e:
            self.logger.debug(
                f"Failed to write {self.format}-{typ.value} report to stdout: {e}, returned"
            )
            self.statuses.append(FormattingStatus.FAILED)
            return
        self.statuses.append(FormattingStatus.SUCCESS)

    def get_filepath(self) -> Path:
        return self.report_path / self.format

    def create_out_directory(self) -> None:
        self.report_path.mkdir(mode=0o700, exist_ok=True, parents=True)
        self.get_filepath().mkdir(mode=0o700, exist_ok=True)

    def create_file(self, data: str, typ: ReportType) -> Path | None:
        filename = f"{self.format}-{typ.value}-report_{self.result.timestamp}.{self.format}"
        filepath = self.get_filepath() / filename
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL

        created = False
        try:
            self.create_out_directory()
            filedescriptor = os.open(filepath, flags, 0o600)
            created = True
            with os.fdopen(filedescriptor, "w", encoding="utf-8") as file:
                file.write(data)
        except (OSError, UnicodeError) as write_error:
            self.logger.debug(
                f"Error: {write_error}\n"
                f"Incomplete or no Output was written to {filepath},"
                "Attempting cleanup if file was created..."
                "Returning None instead of filepath"
            )
            if created:
                try:
                    filepath.unlink(missing_ok=True)
                except OSError as cleanup_error:
                    self.logger.debug(
                        f"Error: {cleanup_error}\n"
                        f"Created {filepath} but couldn't delete, continued"
                    )
            self.statuses.append(FormattingStatus.FAILED)
            return None

        self.statuses.append(FormattingStatus.SUCCESS)
        return filepath

    def run(self, typ: ReportType) -> str | None:
        data = getattr(self.result, typ.value)
        try:
            return self.format_data(data)
        except ValueError as e:
            self.logger.debug(
                f"Error: {e}\n"
                f"Failed to format {self.format}-{typ.value}, returned None -> continued"
            )
        return None


# HELPER


def get_section(title: str) -> str:
    return f"───── [ {title} ] ".ljust(108, "─") + "\n"


def print_results(results: ExportResult) -> FormattingStatus:
    logger = logging.getLogger(__name__)
    try:
        print("────── [ EXPORT ] ".ljust(108, "─") + "\n")
        if results.errors:
            print("Export failed:\n")
            for output_type, report_type in results.errors:
                print(f"{output_type.value} ({report_type.value})")
            print("\nSee debug log for further information\n")

        if results.filenames:
            print("Output written to:\n")
            for filename in results.filenames:
                print(f"{filename}")
        sys.stdout.flush()
    except (OSError, UnicodeError) as e:
        logger.debug(
            f"Failed to write export summary to stdout: {e}, returned"
        )
        return FormattingStatus.FAILED
    return FormattingStatus.SUCCESS
