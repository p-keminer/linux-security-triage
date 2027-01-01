from dataclasses import dataclass, field
from pathlib import Path

from linux_security_triage.datastructures.enums import (
    Categories,
    CommandReason,
    CommandStatus,
    ConfigStatus,
    OutputType,
    ParsingStatus,
    ReportType,
)

# CONFIG


@dataclass
class ConfigResult:
    paths: dict[str, Path] = field(default_factory=dict)
    statuses: list[ConfigStatus] = field(default_factory=list)
    missing: set[str] = field(default_factory=set)


# CONTROLLER


@dataclass
class ExportResult:
    filenames: list[Path]
    errors: list[tuple[OutputType, ReportType]]


# COLLECTOR


@dataclass
class CommandResult:
    command: list[str]
    timeout: int
    status: CommandStatus
    returncode: int | None = None
    error: str = ""
    stderr: bytes = b""
    stdout: bytes = b""
    reason: CommandReason | None = None


@dataclass
class CollectionResult:
    category: Categories
    title: str
    results: list[CommandResult] = field(default_factory=list)


@dataclass(frozen=True)
class SystemMetaData:
    username: str
    hostname: str
    path: str
    os_id: str = ""
    os_id_like: list[str] = field(default_factory=list)


@dataclass
class ReportResult:
    metadata: SystemMetaData
    timestamp: str
    raw: list[CollectionResult] = field(default_factory=list)
    structured: list[CollectionResult] = field(default_factory=list)


# PARSER


@dataclass
class ParsingResult:
    data: dict | list | None
    status: ParsingStatus


@dataclass
class ParsedReportResult:
    metadata: SystemMetaData
    timestamp: str
    data: dict = field(default_factory=dict)
    issues: dict = field(default_factory=dict)
    statuses: list[ParsingStatus] = field(default_factory=list)
