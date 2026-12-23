from linux_security_triage.datastructures.dictionaries import EXITCODE_MAPPING
from linux_security_triage.datastructures.enums import (
    CommandStatus,
    ConfigStatus,
    FormattingStatus,
    ParsingStatus,
    ProcessingStatus,
)
from linux_security_triage.datastructures.models import (
    ParsedReportResult,
    ReportResult,
)


def evaluate_statuses(
    statuses: list[CommandStatus]
    | list[ParsingStatus]
    | list[FormattingStatus]
    | list[ProcessingStatus]
    | list[ConfigStatus],
    success: CommandStatus
    | ParsingStatus
    | FormattingStatus
    | ProcessingStatus
    | ConfigStatus,
) -> ProcessingStatus:
    # fmt: off
    if not statuses: return ProcessingStatus.EMPTY
    if ParsingStatus.PARTIAL in statuses: return ProcessingStatus.PARTIAL
    # fmt: on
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
