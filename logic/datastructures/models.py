from dataclasses import dataclass, field

@dataclass
class CommandResult:
    command: list[str]
    timeout: int
    returncode: int | None = None
    error: str = ""
    stderr: str = ""
    stdout: str = ""

@dataclass
class CollectionResult:
    title: str
    results: list[CommandResult] = field(default_factory=list)

@dataclass
class SystemMetaData:
    username: str
    hostname: str
    path: str

@dataclass
class ReportResult:
    metadata: SystemMetaData
    timestamp: str
    collections: list[CollectionResult] = field(default_factory=list)
