<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

<a name="uml-datenverarbeitung"></a>

### Datenverarbeitung
---
```mermaid
classDiagram
    direction TB

    class ReportResult {
        +SystemMetaData metadata
        +str timestamp
        +list~CollectionResult~ structured
    }

    class CollectionResult {
        +Categories category
        +str title
        +list~CommandResult~ results
    }

    class CommandResult {
        +list~str~ command
        +CommandStatus status
        +bytes stdout
    }

    class TriageParser {
        +ReportResult? results
        +dict parsing_methods
        +ParsedReportResult? report
        +init_report()
        +set_result(result)
        +parse() ParsedReportResult
        +parse_collection(results)
        +parse_records(records, convert, context) ParsingResult
        +get_parsing_result(data, malformed) ParsingResult
        +add_data(category, key, result)
        +add_issue(category, key, result, parsing_status)
    }

    class ParsingResult {
        +data
        +ParsingStatus status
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

    class ParsingStatus {
        <<enumeration>>
        SUCCESS
        PARTIAL
        INVALID
        UNSUPPORTED
    }

    class ReportField {
        <<enumeration>>
        COMMAND_STATUS
        PARSING_STATUS
    }

    TriageParser --> "0..1" ReportResult : results
    TriageParser --> "0..1" ParsedReportResult : report
    ReportResult o-- "0..*" CollectionResult : structured
    CollectionResult "0..*" o-- "0..*" CommandResult : results
    TriageParser ..> ParsingResult : verarbeitet
    ReportResult --> SystemMetaData : metadata
    ParsedReportResult --> SystemMetaData : metadata
    ParsingResult --> ParsingStatus : status
    ParsedReportResult --> "0..*" ParsingStatus : statuses
    ParsedReportResult ..> ReportField : Schlüssel für issues
```

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md) 
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_Oben-24292f?style=for-the-badge)](#top)

</div>


<a id="english"></a>

<a id="en-uml-data-processing"></a>

### Data processing
---
```mermaid
classDiagram
    direction TB

    class ReportResult {
        +SystemMetaData metadata
        +str timestamp
        +list~CollectionResult~ structured
    }

    class CollectionResult {
        +Categories category
        +str title
        +list~CommandResult~ results
    }

    class CommandResult {
        +list~str~ command
        +CommandStatus status
        +bytes stdout
    }

    class TriageParser {
        +ReportResult? results
        +dict parsing_methods
        +ParsedReportResult? report
        +init_report()
        +set_result(result)
        +parse() ParsedReportResult
        +parse_collection(results)
        +parse_records(records, convert, context) ParsingResult
        +get_parsing_result(data, malformed) ParsingResult
        +add_data(category, key, result)
        +add_issue(category, key, result, parsing_status)
    }

    class ParsingResult {
        +data
        +ParsingStatus status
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

    class ParsingStatus {
        <<enumeration>>
        SUCCESS
        PARTIAL
        INVALID
        UNSUPPORTED
    }

    class ReportField {
        <<enumeration>>
        COMMAND_STATUS
        PARSING_STATUS
    }

    TriageParser --> "0..1" ReportResult : results
    TriageParser --> "0..1" ParsedReportResult : report
    ReportResult o-- "0..*" CollectionResult : structured
    CollectionResult "0..*" o-- "0..*" CommandResult : results
    TriageParser ..> ParsingResult : processes
    ReportResult --> SystemMetaData : metadata
    ParsedReportResult --> SystemMetaData : metadata
    ParsingResult --> ParsingStatus : status
    ParsedReportResult --> "0..*" ParsingStatus : statuses
    ParsedReportResult ..> ReportField : issue keys
```

---
<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md) [![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>