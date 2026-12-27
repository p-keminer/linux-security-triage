import shutil

from linux_security_triage.datastructures.commands import TRUSTED_PATH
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


def get_full_path(program: str) -> str | None:
    return shutil.which(cmd=program, path=TRUSTED_PATH)


def try_change_path(command: list[str], index: int) -> list[str]:
    if (path := get_full_path(command[index])) is None:
        raise FileNotFoundError(
            f"{command[index]} not found in {TRUSTED_PATH}"
        )
    command[index] = path
    return command


def resolve_executable(command: list[str]) -> list[str]:
    MIN_LENGTH_SUDO = 2
    if command[0] == "sudo" and (
        len(command) > MIN_LENGTH_SUDO and not command[2].startswith("-")
    ):
        return try_change_path(try_change_path(command.copy(), 2), 0)
    return try_change_path(command.copy(), 0)


def change_path(environment: dict[str, str]) -> dict[str, str]:
    environment["PATH"] = TRUSTED_PATH
    return environment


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
