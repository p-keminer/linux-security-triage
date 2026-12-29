<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

<a name="uml-gesamtuebersicht"></a>

### Gesamtübersicht
---
```mermaid
classDiagram
    direction TB

    class Controller {
        +str timestamp
        +Config configuration
        +Collector collector
        +TriageParser parser
        +FormatterController formatter
        +run_collector() ReportResult
        +run() int
    }

    class Config {
        +str timestamp
        +Path config_path
        +config() ConfigResult
        +config_logs(log_path)
    }

    class ConfigResult {
        +dict paths
        +list~ConfigStatus~ statuses
        +set~str~ missing
    }

    class Collector {
        +dict executed_commands
        +init(verbose, sudo)
        +collect(category, profile) CollectionResult
    }

    class TriageParser {
        +set_result(result)
        +parse() ParsedReportResult
    }

    class FormatterController {
        +init(collection_results, parsed_results, output, export_arguments, report_path)
        +format() ProcessingStatus
    }

    class Formatter {
        <<abstract>>
        +run(typ) str?
        +print_output(data, typ)
        +create_file(data, typ) Path?
    }

    class RawFormatter {
        +format_data(data) str
    }

    class JsonFormatter {
        +format_data(data) str
    }

    class ReportResult {
        +SystemMetaData metadata
        +str timestamp
        +list~CollectionResult~ raw
        +list~CollectionResult~ structured
    }

    class ParsedReportResult {
        +SystemMetaData metadata
        +str timestamp
        +dict data
        +dict issues
        +list~ParsingStatus~ statuses
    }

    class SystemMetaData {
        +str username
        +str hostname
        +str path
    }

    class ParsingResult {
        +data
        +ParsingStatus status
    }

    class CollectionResult {
        +Categories category
        +str title
        +list~CommandResult~ results
    }

    class CommandResult {
        +list~str~ command
        +int timeout
        +CommandStatus status
        +int? returncode
        +str error
        +bytes stderr
        +bytes stdout
    }

    class ExportResult {
        +list filenames
        +list~tuple~ errors
    }

    Controller *-- "1" Config : configuration
    Config *-- "1" ConfigResult : result
    Controller ..> ConfigResult : Pfade und Status
    Controller *-- "1" Collector : collector
    Controller *-- "1" TriageParser : parser
    Controller *-- "1" FormatterController : formatter
    Controller ..> ReportResult : erstellt
    Collector ..> CollectionResult : erstellt
    ReportResult --> SystemMetaData : metadata
    ReportResult o-- "0..*" CollectionResult : raw und structured
    CollectionResult "0..*" o-- "0..*" CommandResult : results
    TriageParser --> "0..1" ReportResult : results
    TriageParser --> "0..1" ParsedReportResult : report
    TriageParser ..> ParsingResult : verarbeitet
    ParsedReportResult --> SystemMetaData : metadata
    FormatterController *-- "1" RawFormatter : formatter_raw
    FormatterController *-- "1" JsonFormatter : formatter_json
    Formatter <|-- RawFormatter
    Formatter <|-- JsonFormatter
    RawFormatter --> "0..1" ReportResult : result
    JsonFormatter --> "0..1" ParsedReportResult : result
    FormatterController ..> ExportResult : erstellt
```

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md)
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_Oben-24292f?style=for-the-badge)](#top)

</div>



<a id="english"></a>


### Overview
---
```mermaid
classDiagram
    direction TB

    class Controller {
        +str timestamp
        +Config configuration
        +Collector collector
        +TriageParser parser
        +FormatterController formatter
        +run_collector() ReportResult
        +run() int
    }

    class Config {
        +str timestamp
        +Path config_path
        +config() ConfigResult
        +config_logs(log_path)
    }

    class ConfigResult {
        +dict paths
        +list~ConfigStatus~ statuses
        +set~str~ missing
    }

    class Collector {
        +dict executed_commands
        +init(verbose, sudo)
        +collect(category, profile) CollectionResult
    }

    class TriageParser {
        +set_result(result)
        +parse() ParsedReportResult
    }

    class FormatterController {
        +init(collection_results, parsed_results, output, export_arguments, report_path)
        +format() ProcessingStatus
    }

    class Formatter {
        <<abstract>>
        +run(typ) str?
        +print_output(data, typ)
        +create_file(data, typ) Path?
    }

    class RawFormatter {
        +format_data(data) str
    }

    class JsonFormatter {
        +format_data(data) str
    }

    class ReportResult {
        +SystemMetaData metadata
        +str timestamp
        +list~CollectionResult~ raw
        +list~CollectionResult~ structured
    }

    class ParsedReportResult {
        +SystemMetaData metadata
        +str timestamp
        +dict data
        +dict issues
        +list~ParsingStatus~ statuses
    }

    class SystemMetaData {
        +str username
        +str hostname
        +str path
    }

    class ParsingResult {
        +data
        +ParsingStatus status
    }

    class CollectionResult {
        +Categories category
        +str title
        +list~CommandResult~ results
    }

    class CommandResult {
        +list~str~ command
        +int timeout
        +CommandStatus status
        +int? returncode
        +str error
        +bytes stderr
        +bytes stdout
    }

    class ExportResult {
        +list filenames
        +list~tuple~ errors
    }

    Controller *-- "1" Config : configuration
    Config *-- "1" ConfigResult : result
    Controller ..> ConfigResult : paths and status
    Controller *-- "1" Collector : collector
    Controller *-- "1" TriageParser : parser
    Controller *-- "1" FormatterController : formatter
    Controller ..> ReportResult : creates
    Collector ..> CollectionResult : creates
    ReportResult --> SystemMetaData : metadata
    ReportResult o-- "0..*" CollectionResult : raw and structured
    CollectionResult "0..*" o-- "0..*" CommandResult : results
    TriageParser --> "0..1" ReportResult : results
    TriageParser --> "0..1" ParsedReportResult : report
    TriageParser ..> ParsingResult : processes
    ParsedReportResult --> SystemMetaData : metadata
    FormatterController *-- "1" RawFormatter : formatter_raw
    FormatterController *-- "1" JsonFormatter : formatter_json
    Formatter <|-- RawFormatter
    Formatter <|-- JsonFormatter
    RawFormatter --> "0..1" ReportResult : result
    JsonFormatter --> "0..1" ParsedReportResult : result
    FormatterController ..> ExportResult : creates
```

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md) [![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>