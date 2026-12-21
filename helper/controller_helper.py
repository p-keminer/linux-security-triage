from datastructures.dictionaries import EXITCODE_MAPPING
from datastructures.enums import CommandStatus, ParsingStatus, FormattingStatus, ProcessingStatus
from datastructures.models import ReportResult, ParsedReportResult


def evaluate_statuses(statuses: list[CommandStatus] | list[ParsingStatus] | list[FormattingStatus] | list[ProcessingStatus],
                      success: CommandStatus | ParsingStatus | FormattingStatus | ProcessingStatus ) -> ProcessingStatus:
    if not statuses: return ProcessingStatus.EMPTY
    if ParsingStatus.PARTIAL in statuses: return ProcessingStatus.PARTIAL
    if all(status != success for status in statuses):
            return ProcessingStatus.FAILED
    if any(status != success for status in statuses):
        return ProcessingStatus.PARTIAL
    return ProcessingStatus.SUCCESS


def evaluate_collection(results: ReportResult) -> ProcessingStatus:
    statuses = []
    for collection in results.raw + results.structured:
        for result in collection.results:
                statuses.append(result.status)
    return evaluate_statuses(statuses, CommandStatus.SUCCESS)


def evaluate_parsing(result: ParsedReportResult) -> ProcessingStatus:
    return evaluate_statuses(result.statuses, ParsingStatus.SUCCESS)

def evaluate_exitcode(statuses: list[ProcessingStatus]) -> int:
    return max([EXITCODE_MAPPING[status] for status in statuses])