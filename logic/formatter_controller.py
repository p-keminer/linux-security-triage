from helper.controller_helper import evaluate_statuses
from datastructures.dictionaries import get_formatter_types, CLI_MAPPING
from datastructures.enums import OutputType, FormattingStatus, ProcessingStatus
from datastructures.models import ExportResult, ReportResult, ParsedReportResult
from formatter.base_formatter import print_results
from formatter.json_formatter import JsonFormatter
from formatter.raw_formatter import RawFormatter


class FormatterController:
    def __init__(self):
        self.formatter_raw = RawFormatter(None)
        self.formatter_json = JsonFormatter(None)
        self.output_arguments = []
        self.export_arguments = []

    def init(self, collection_results: ReportResult, parsed_results: ParsedReportResult,
             output: list[OutputType], export_arguments: list[OutputType]):

        self.formatter_raw.statuses.clear()
        self.formatter_json.statuses.clear()
        self.formatter_raw.set_result(collection_results)
        self.formatter_json.set_result(parsed_results)
        self.output_arguments = output
        self.export_arguments = export_arguments

    def format(self) -> ProcessingStatus:
        if not (arguments := self.get_output_and_export_arguments()): return ProcessingStatus.EMPTY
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
                    if (filepath := formatter.create_file(data, mapped_argument)) is not None:
                        filenames.append(filepath)
                    else:
                        errors.append((argument_typ, mapped_argument))

        statuses = self.formatter_raw.statuses + self.formatter_json.statuses
        if filenames or errors:
            if (summary_status := print_results(ExportResult(filenames=filenames, errors=errors))) == FormattingStatus.FAILED:
                statuses.append(summary_status)
        return evaluate_statuses(statuses, FormattingStatus.SUCCESS)


    def get_output_and_export_arguments(self) -> list:
        combined = self.output_arguments + self.export_arguments
        return list(dict.fromkeys(combined))

