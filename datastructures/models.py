from dataclasses import dataclass, field
from datastructures.enums import CommandStatus, ParsingStatus, Categories, OutputType, ReportType



# CONTROLLER

@dataclass
class ExportResult:
    filenames: list[str]
    errors:list[tuple[OutputType,ReportType]]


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

