<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

<a name="uml-datenerfassung"></a>

### Datenerfassung
---
```mermaid
classDiagram
    direction TB

    class Controller {
        +Namespace? args
        +str timestamp
        +Categories categories
        +Collector collector
        +init()
        +check_args()
        +check_sudo()
        +get_timestamp() str
        +run_collector() ReportResult
    }

    class Collector {
        +bool? verbose
        +bool? sudo
        +int timeout
        +dict? env
        +dict executed_commands
        +init(verbose, sudo)
        +collect(category, profile) CollectionResult
        +collect_all(profile) list~CollectionResult~
        +get_metadata() SystemMetaData
        +run_collection(head, commands, category) CollectionResult
        +check_executed(command) CommandResult?
        +safe_results(command, collection)
        +execute_command(command) CommandResult
        +get_command_status(result) CommandStatus
        +get_timeout(command) int
        +get_command_locale() str
        +try_to_set_global_language() dict
        +check_cron_succes(result) bool
        +log_command_error(result)
    }

    class ReportResult {
        +SystemMetaData metadata
        +str timestamp
        +list~CollectionResult~ raw
        +list~CollectionResult~ structured
    }

    class SystemMetaData {
        +str username
        +str hostname
        +str path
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

    class Categories {
        <<enumeration>>
        STATUS
        NETWORK
        LISTENERS
        USERS
        PROCESSES
        SERVICES
        SCHEDULED
        SECURITY
        PACKAGES
        LOGS
    }

    class CommandStatus {
        <<enumeration>>
        SUCCESS
        UNAVAILABLE
        DENIED
        TIMEOUT
        FAILED
    }

    Controller *-- "1" Collector : collector
    Controller ..> ReportResult : erstellt
    Collector ..> SystemMetaData : ermittelt
    Collector ..> CollectionResult : erstellt
    Collector o-- "0..*" CommandResult : executed_commands
    ReportResult --> SystemMetaData : metadata
    ReportResult o-- "0..*" CollectionResult : raw und structured
    CollectionResult "0..*" o-- "0..*" CommandResult : results
    CollectionResult --> Categories : category
    CommandResult --> CommandStatus : status
```

---

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md) [![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_oben-24292f?style=for-the-badge)](#top)

---

<a id="english"></a>

<a id="en-uml-data-collection"></a>

### Data collection
---
```mermaid
classDiagram
    direction TB

    class Controller {
        +Namespace? args
        +str timestamp
        +Categories categories
        +Collector collector
        +init()
        +check_args()
        +check_sudo()
        +get_timestamp() str
        +run_collector() ReportResult
    }

    class Collector {
        +bool? verbose
        +bool? sudo
        +int timeout
        +dict? env
        +dict executed_commands
        +init(verbose, sudo)
        +collect(category, profile) CollectionResult
        +collect_all(profile) list~CollectionResult~
        +get_metadata() SystemMetaData
        +run_collection(head, commands, category) CollectionResult
        +check_executed(command) CommandResult?
        +safe_results(command, collection)
        +execute_command(command) CommandResult
        +get_command_status(result) CommandStatus
        +get_timeout(command) int
        +get_command_locale() str
        +try_to_set_global_language() dict
        +check_cron_succes(result) bool
        +log_command_error(result)
    }

    class ReportResult {
        +SystemMetaData metadata
        +str timestamp
        +list~CollectionResult~ raw
        +list~CollectionResult~ structured
    }

    class SystemMetaData {
        +str username
        +str hostname
        +str path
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

    class Categories {
        <<enumeration>>
        STATUS
        NETWORK
        LISTENERS
        USERS
        PROCESSES
        SERVICES
        SCHEDULED
        SECURITY
        PACKAGES
        LOGS
    }

    class CommandStatus {
        <<enumeration>>
        SUCCESS
        UNAVAILABLE
        DENIED
        TIMEOUT
        FAILED
    }

    Controller *-- "1" Collector : collector
    Controller ..> ReportResult : creates
    Collector ..> SystemMetaData : collects
    Collector ..> CollectionResult : creates
    Collector o-- "0..*" CommandResult : executed_commands
    ReportResult --> SystemMetaData : metadata
    ReportResult o-- "0..*" CollectionResult : raw and structured
    CollectionResult "0..*" o-- "0..*" CommandResult : results
    CollectionResult --> Categories : category
    CommandResult --> CommandStatus : status
```

---

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md) [![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)
