<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

<a name="uml-konfiguration"></a>

### Konfiguration
---
```mermaid
classDiagram
    direction TB

    class Controller {
        +str timestamp
        +Config configuration
        +check_config(config_results)
        +check_continuation(config_results) int?
        +run() int
    }

    class Config {
        +str timestamp
        +Path config_path
        +dict dirs
        +ConfigResult result
        +list~str~ allowed_dir_names
        +list~str~ required_dirs
        +config() ConfigResult
        +load_config() bool
        +validate_config()
        +check_required_dirs() set
        +config_logs(log_path)
        +create_log_dir_and_file(log_path) Path?
    }

    class ConfigResult {
        +dict paths
        +list~ConfigStatus~ statuses
        +set~str~ missing
    }

    class ConfigStatus {
        <<enumeration>>
        SUCCESS
        UNAVAILABLE
        DENIED
        INVALID
        FAILED
    }

    Controller *-- "1" Config : configuration
    Config *-- "1" ConfigResult : result
    Controller ..> ConfigResult : Pfade und Status
    ConfigResult --> "0..*" ConfigStatus : statuses
```

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md) 
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_Oben-24292f?style=for-the-badge)](#top)

</div>



<a id="english"></a>

<a id="en-uml-configuration"></a>

### Configuration
---
```mermaid
classDiagram
    direction TB

    class Controller {
        +str timestamp
        +Config configuration
        +check_config(config_results)
        +check_continuation(config_results) int?
        +run() int
    }

    class Config {
        +str timestamp
        +Path config_path
        +dict dirs
        +ConfigResult result
        +list~str~ allowed_dir_names
        +list~str~ required_dirs
        +config() ConfigResult
        +load_config() bool
        +validate_config()
        +check_required_dirs() set
        +config_logs(log_path)
        +create_log_dir_and_file(log_path) Path?
    }

    class ConfigResult {
        +dict paths
        +list~ConfigStatus~ statuses
        +set~str~ missing
    }

    class ConfigStatus {
        <<enumeration>>
        SUCCESS
        UNAVAILABLE
        DENIED
        INVALID
        FAILED
    }

    Controller *-- "1" Config : configuration
    Config *-- "1" ConfigResult : result
    Controller ..> ConfigResult : paths and status
    ConfigResult --> "0..*" ConfigStatus : statuses
```

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md) [![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>