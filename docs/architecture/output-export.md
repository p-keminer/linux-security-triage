<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

<a name="uml-ausgabe-export"></a>

### Ausgabe und Export
---
```mermaid
classDiagram
    direction TB

    class Controller {
        +run() int
    }

    class FormatterController {
        +RawFormatter formatter_raw
        +JsonFormatter formatter_json
        +list~OutputType~ output_arguments
        +list~OutputType~ export_arguments
        +init(collection_results, parsed_results, output, export_arguments, report_path)
        +set_report_path(report_path)
        +get_output_and_export_arguments() list
        +format() ProcessingStatus
    }

    class Formatter {
        <<abstract>>
        +result
        +str format
        +Path? report_path
        +list~FormattingStatus~ statuses
        +set_result(result)
        +set_report_path(report_path)
        +set_format() str
        +format_data(data) str
        +run(typ) str?
        +print_output(data, typ)
        +get_filepath() Path
        +create_out_directory()
        +create_file(data, typ) Path?
    }

    class RawFormatter {
        +get_commandline(result) str?
        +set_format() str
        +format_data(data) str
    }

    class JsonFormatter {
        +set_format() str
        +format_data(data) str
    }

    class ExportResult {
        +list filenames
        +list~tuple~ errors
    }

    class ReportResult {
        +list~CollectionResult~ raw
        +list~CollectionResult~ structured
    }

    class ParsedReportResult {
        +dict data
        +dict issues
    }

    class ConfigResult {
        +dict paths
        +list~ConfigStatus~ statuses
        +set~str~ missing
    }

    class OutputType {
        <<enumeration>>
        JSON
        RAW_TXT
        RAW_STRUCTURED
    }

    class ReportType {
        <<enumeration>>
        DATA
        ISSUES
        RAW
        STRUCTURED
    }

    class FormattingStatus {
        <<enumeration>>
        SUCCESS
        FAILED
        EMPTY
    }

    Controller *-- "1" FormatterController : formatter
    Controller ..> ConfigResult : reports Pfad
    FormatterController *-- "1" RawFormatter : formatter_raw
    FormatterController *-- "1" JsonFormatter : formatter_json
    Formatter <|-- RawFormatter
    Formatter <|-- JsonFormatter
    RawFormatter --> "0..1" ReportResult : result
    JsonFormatter --> "0..1" ParsedReportResult : result
    FormatterController ..> ExportResult : erstellt
    FormatterController --> "0..*" OutputType : Ausgabeoptionen
    FormatterController ..> ReportType : CLI_MAPPING
    Formatter --> "0..*" FormattingStatus : statuses
    ExportResult ..> OutputType : errors
    ExportResult ..> ReportType : errors
```

---
<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md) 
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_Oben-24292f?style=for-the-badge)](#top)

</div>


<a id="english"></a>

<a id="en-uml-output-export"></a>

### Output and export
---
```mermaid
classDiagram
    direction TB

    class Controller {
        +run() int
    }

    class FormatterController {
        +RawFormatter formatter_raw
        +JsonFormatter formatter_json
        +list~OutputType~ output_arguments
        +list~OutputType~ export_arguments
        +init(collection_results, parsed_results, output, export_arguments, report_path)
        +set_report_path(report_path)
        +get_output_and_export_arguments() list
        +format() ProcessingStatus
    }

    class Formatter {
        <<abstract>>
        +result
        +str format
        +Path? report_path
        +list~FormattingStatus~ statuses
        +set_result(result)
        +set_report_path(report_path)
        +set_format() str
        +format_data(data) str
        +run(typ) str?
        +print_output(data, typ)
        +get_filepath() Path
        +create_out_directory()
        +create_file(data, typ) Path?
    }

    class RawFormatter {
        +get_commandline(result) str?
        +set_format() str
        +format_data(data) str
    }

    class JsonFormatter {
        +set_format() str
        +format_data(data) str
    }

    class ExportResult {
        +list filenames
        +list~tuple~ errors
    }

    class ReportResult {
        +list~CollectionResult~ raw
        +list~CollectionResult~ structured
    }

    class ParsedReportResult {
        +dict data
        +dict issues
    }

    class ConfigResult {
        +dict paths
        +list~ConfigStatus~ statuses
        +set~str~ missing
    }

    class OutputType {
        <<enumeration>>
        JSON
        RAW_TXT
        RAW_STRUCTURED
    }

    class ReportType {
        <<enumeration>>
        DATA
        ISSUES
        RAW
        STRUCTURED
    }

    class FormattingStatus {
        <<enumeration>>
        SUCCESS
        FAILED
        EMPTY
    }

    Controller *-- "1" FormatterController : formatter
    Controller ..> ConfigResult : reports path
    FormatterController *-- "1" RawFormatter : formatter_raw
    FormatterController *-- "1" JsonFormatter : formatter_json
    Formatter <|-- RawFormatter
    Formatter <|-- JsonFormatter
    RawFormatter --> "0..1" ReportResult : result
    JsonFormatter --> "0..1" ParsedReportResult : result
    FormatterController ..> ExportResult : creates
    FormatterController --> "0..*" OutputType : output options
    FormatterController ..> ReportType : CLI_MAPPING
    Formatter --> "0..*" FormattingStatus : statuses
    ExportResult ..> OutputType : errors
    ExportResult ..> ReportType : errors
```

---
<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md) [![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>