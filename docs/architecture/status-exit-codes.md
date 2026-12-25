<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

<a name="uml-status-exitcodes"></a>

### Status und Exitcodes
---
```mermaid
classDiagram
    direction TB

    class Controller {
        +check_continuation(config_results) int?
        +run() int
    }

    class FormatterController {
        +format() ProcessingStatus
    }

    class ConfigResult {
        +dict paths
        +list~ConfigStatus~ statuses
        +set~str~ missing
    }

    class CommandResult {
        +CommandStatus status
    }

    class ParsedReportResult {
        +list~ParsingStatus~ statuses
    }

    class Formatter {
        <<abstract>>
        +list~FormattingStatus~ statuses
    }

    class ConfigStatus {
        <<enumeration>>
        SUCCESS
        UNAVAILABLE
        DENIED
        INVALID
        FAILED
    }

    class CommandStatus {
        <<enumeration>>
        SUCCESS
        UNAVAILABLE
        DENIED
        TIMEOUT
        FAILED
    }

    class ParsingStatus {
        <<enumeration>>
        SUCCESS
        PARTIAL
        INVALID
        UNSUPPORTED
    }

    class FormattingStatus {
        <<enumeration>>
        SUCCESS
        FAILED
        EMPTY
    }

    class ProcessingStatus {
        <<enumeration>>
        SUCCESS
        PARTIAL
        FAILED
        EMPTY
    }

    class ExitCode {
        <<enumeration>>
        SUCCESS = 0
        PARTIAL = 1
        INVALID_ARGUMENTS = 2
        FAILED = 3
    }

    Controller *-- "1" FormatterController : formatter
    ConfigResult --> "0..*" ConfigStatus : statuses
    Controller ..> ConfigResult : wertet aus
    CommandResult --> CommandStatus : status
    ParsedReportResult --> "0..*" ParsingStatus : statuses
    Formatter --> "0..*" FormattingStatus : statuses
    FormatterController ..> FormattingStatus : wertet aus
    FormatterController ..> ProcessingStatus : liefert
    Controller ..> ProcessingStatus : wertet aus
    Controller ..> ExitCode : EXITCODE_MAPPING
```


---
<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md) 
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_Oben-24292f?style=for-the-badge)](#top)

</div>


<a id="english"></a>

<a id="en-uml-status-exit-codes"></a>

### Status and exit codes
---
```mermaid
classDiagram
    direction TB

    class Controller {
        +check_continuation(config_results) int?
        +run() int
    }

    class FormatterController {
        +format() ProcessingStatus
    }

    class ConfigResult {
        +dict paths
        +list~ConfigStatus~ statuses
        +set~str~ missing
    }

    class CommandResult {
        +CommandStatus status
    }

    class ParsedReportResult {
        +list~ParsingStatus~ statuses
    }

    class Formatter {
        <<abstract>>
        +list~FormattingStatus~ statuses
    }

    class ConfigStatus {
        <<enumeration>>
        SUCCESS
        UNAVAILABLE
        DENIED
        INVALID
        FAILED
    }

    class CommandStatus {
        <<enumeration>>
        SUCCESS
        UNAVAILABLE
        DENIED
        TIMEOUT
        FAILED
    }

    class ParsingStatus {
        <<enumeration>>
        SUCCESS
        PARTIAL
        INVALID
        UNSUPPORTED
    }

    class FormattingStatus {
        <<enumeration>>
        SUCCESS
        FAILED
        EMPTY
    }

    class ProcessingStatus {
        <<enumeration>>
        SUCCESS
        PARTIAL
        FAILED
        EMPTY
    }

    class ExitCode {
        <<enumeration>>
        SUCCESS = 0
        PARTIAL = 1
        INVALID_ARGUMENTS = 2
        FAILED = 3
    }

    Controller *-- "1" FormatterController : formatter
    ConfigResult --> "0..*" ConfigStatus : statuses
    Controller ..> ConfigResult : evaluates
    CommandResult --> CommandStatus : status
    ParsedReportResult --> "0..*" ParsingStatus : statuses
    Formatter --> "0..*" FormattingStatus : statuses
    FormatterController ..> FormattingStatus : evaluates
    FormatterController ..> ProcessingStatus : returns
    Controller ..> ProcessingStatus : evaluates
    Controller ..> ExitCode : EXITCODE_MAPPING
```


---
<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md) [![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>