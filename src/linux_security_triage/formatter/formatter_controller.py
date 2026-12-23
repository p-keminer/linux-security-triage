from pathlib import Path

from linux_security_triage.datastructures.dictionaries import (
    CLI_MAPPING,
    get_formatter_types,
)
from linux_security_triage.datastructures.enums import (
    FormattingStatus,
    OutputType,
    ProcessingStatus,
)
from linux_security_triage.datastructures.models import (
    ExportResult,
    ParsedReportResult,
    ReportResult,
)
from linux_security_triage.formatter.base_formatter import print_results
from linux_security_triage.formatter.json_formatter import JsonFormatter
from linux_security_triage.formatter.raw_formatter import RawFormatter
from linux_security_triage.helper.controller_helper import evaluate_statuses


class FormatterController:
    def __init__(self, report_path: Path | None = None) -> None:
        self.formatter_raw = RawFormatter(None, report_path=report_path)
        self.formatter_json = JsonFormatter(None, report_path=report_path)
        self.output_arguments: list[OutputType]
        self.export_arguments: list[OutputType]

    def init(
        self,
        collection_results: ReportResult,
        parsed_results: ParsedReportResult,
        output: list[OutputType],
        export_arguments: list[OutputType],
        report_path: Path,
    ) -> None:

        self.formatter_raw.statuses.clear()
        self.formatter_json.statuses.clear()
        self.formatter_raw.set_result(collection_results)
        self.formatter_json.set_result(parsed_results)
        self.set_report_path(report_path)
        self.output_arguments = output
        self.export_arguments = export_arguments

    def set_report_path(self, report_path: Path) -> None:
        self.formatter_json.set_report_path(report_path)
        self.formatter_raw.set_report_path(report_path)

    def format(self) -> ProcessingStatus:
        if not (arguments := self.get_output_and_export_arguments()):
            return ProcessingStatus.EMPTY
        formatter_types = get_formatter_types(self)

        filenames = []
        errors = []
        for argument_typ in arguments:
            formatter = formatter_types[argument_typ]
            for mapped_argument in CLI_MAPPING[argument_typ]:
                if (data := formatter.run(mapped_argument)) is None:
                    continue
                if argument_typ in self.output_arguments:
                    formatter.print_output(data, mapped_argument)
                if argument_typ in self.export_arguments:
                    if (
                        filepath := formatter.create_file(
                            data, mapped_argument
                        )
                    ) is not None:
                        filenames.append(filepath)
                    else:
                        errors.append((argument_typ, mapped_argument))

        statuses = self.formatter_raw.statuses + self.formatter_json.statuses
        if filenames or errors:  # noqa: SIM102
            if (
                summary_status := print_results(
                    ExportResult(filenames=filenames, errors=errors)
                )
            ) == FormattingStatus.FAILED:
                statuses.append(summary_status)
        return evaluate_statuses(statuses, FormattingStatus.SUCCESS)

    def get_output_and_export_arguments(self) -> list:
        combined = self.output_arguments + self.export_arguments
        return list(dict.fromkeys(combined))
