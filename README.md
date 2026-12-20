<a name="top"></a>

<div align="center">

# Linux Security Triage

---

Linux Security Triage sammelt System-, Netzwerk- und Sicherheitsinformationen eines Linux-Systems. Die Ergebnisse erscheinen bisher leidglich roh im Terminal und können als Textbericht gespeichert werden.  

 Aktuell wird noch kein Audit, zusammenfassender Bericht, strukturierter Datentyp oder JSON-Output angeboten, das Projekt befindet sich im Aufbau.   
 






[![Einstieg](https://img.shields.io/badge/Einstieg-24292f?style=for-the-badge)](#einstieg)
[![Struktur](https://img.shields.io/badge/Struktur-24292f?style=for-the-badge)](#struktur)
[![Datenfluss](https://img.shields.io/badge/Datenfluss-24292f?style=for-the-badge)](#datenfluss)
[![Klassendiagramme](https://img.shields.io/badge/Klassendiagramme-24292f?style=for-the-badge)](#klassendiagramme)

---


**Stand: 20.12.2026** - In Bearbeitung
> **Nächster Schritt: Output zu Debugzwecken freischalten, lokale Kompatibilitätstest des Parser und weitere Entwicklungsinfrastuktur einrichten**
 </div>

---

<a name="einstieg"></a>

## Einstieg

---

### Voraussetzungen

Python 3 unter Linux und die Systemwerkzeuge der auszuwählenden Prüfbereiche.

---

### Nutzung


| Aufruf | Kurzoption | Beschreibung |
| --- | --- | --- |
| `python3 triage.py --help` | `-h` | Zeigt Hilfe mit allen Optionen an. |
| `python3 triage.py --status` | `-s` | Zeigt Systemstatus, Laufzeit, Speicher und Datenträger an. |
| `python3 triage.py --network` | `-n` | Zeigt Netzwerkschnittstellen, IP-Adressen und Routen an. |
| `python3 triage.py --listeners` | `-l` | Zeigt lauschende Sockets an und listet mit `--verbose` auch bestehende Verbindungen auf. |
| `python3 triage.py --users` | `-u` | Zeigt Sitzungen und Anmeldehistorie an. |
| `python3 triage.py --processes` | `-p` | Listet laufende Prozesse auf. |
| `python3 triage.py --services` | `-sv` | Zeigt Informationen zu Systemdiensten an. |
| `python3 triage.py --scheduled` | `-sd` | Listet systemd-Timer und Cronjobs auf. |
| `python3 triage.py --security` | `-sc` | Liest ausgewählte Sicherheitseinstellungen aus. |
| `python3 triage.py --packages` | `-pk` | Zeigt Paketinformationen und verfügbare Updates an. |
| `python3 triage.py --logs` | `-lg` | Liest System- und Sicherheitsprotokolle aus. |
| `python3 triage.py --all` | `-a` | Führt alle Prüfbereiche aus. |
| `python3 triage.py --status --verbose` | `-v` | Sammelt zusätzliche Details für die gewählten Prüfbereiche. |
| `python3 triage.py --users --verbose --sudo` | `-su` | Führt nach Bestätigung mit `YES` zusätzliche Abfragen mit `sudo` aus. |
| `python3 triage.py --network --listeners --output bericht.txt` | – | Speichert Terminalausgabe zusätzlich als Textbericht. |

Einzelprüfungen lassen sich miteinander kombinieren. `--users`, `--security`, `--logs` oder `--all` setzen `--sudo` voraus.

---

<a name="struktur"></a>

## Struktur

---

```text
triage/
├── datastructures/
│   ├── bytes.py
│   ├── commands.py
│   ├── enums.py
│   └── models.py
├── logic/
│   ├── collector.py
│   └── controller.py
├── output/
│   └── output.py
├── parser/
│   ├── parser.py
│   ├── parser_helper.py
│   └── parser_key_helper.py
├── .gitignore
├── README.md
└── triage.py
```

---

<a name="datenfluss"></a>

## Datenfluss

---

```mermaid
flowchart TD
    MAIN["triage.py<br/>main()"] --> CONTROL["Controller<br/>CLI-Argumente prüfen<br/>sudo bei Bedarf bestätigen"]
    CONTROL --> RUN["run_collector()<br/>Befehlscache für den Report leeren"]
    RUN -->|"Einzelne Kategorien"| COLLECT["Collector<br/>collect() für RAW und STRUCTURED"]
    RUN -->|"--all"| ALL["collect_all() je Profil"]
    ALL -->|"Je Kategorie"| COLLECT
    COMMANDS["commands.py<br/>COMMANDS[profile][category][mode]"] --> COLLECT
    COLLECT --> CACHE["run_collection()<br/>Befehl mit Argumenten im Cache suchen"]
    CACHE -->|Treffer| REUSE["CommandResult wiederverwenden"]
    CACHE -->|Kein Treffer| EXEC["execute_command()<br/>Linux-Befehl mit Timeout ausführen"]
    EXEC --> SAVE["CommandResult im Cache speichern"]
    REUSE --> COLLECTION["CollectionResult je Kategorie und Profil"]
    SAVE --> COLLECTION
    COLLECTION --> REPORT["ReportResult<br/>Zeitstempel und SystemMetaData<br/>raw und structured"]
    REPORT -->|"raw und Metadaten"| OUTPUT["print_output()<br/>Rohdaten im Terminal ausgeben"]
    REPORT -->|"structured bei separatem Aufruf"| PARSE["TriageParser<br/>parse() und parse_collection()"]
    PARSE --> KEY["parser_key_helper.py<br/>Ergebnisschlüssel zum Befehl ermitteln"]
    KEY -->|"Schlüssel bekannt"| METHOD["parser_helper.py<br/>Parsing-Methode nach Kategorie und Schlüssel auswählen"]
    METHOD -->|"stdout verarbeiten"| RESULT["ParsingResult<br/>Daten und Parsingstatus"]
    METHOD -->|"Keine Methode oder Befehlsfehler ohne stdout"| ISSUES["issues"]
    RESULT -->|"Verwertbare Daten"| DATA["data"]
    RESULT -->|"Befehlsfehler oder Parsingfehler"| ISSUES
    DATA --> PARSED["ParsedReportResult"]
    ISSUES --> PARSED
```
---
<a name="klassendiagramme"></a>

## UML-Klassendiagramme
---

### Gesamtübersicht
---
```mermaid
classDiagram
    direction TB

    class Controller {
        +Collector collector
        +run_collector() ReportResult
    }

    class Collector {
        +bool verbose
        +bool sudo
        +dict executed_commands
        +collect(category, profile) CollectionResult
        +collect_all(profile) list~CollectionResult~
        +get_metadata() SystemMetaData
        +execute_command(command) CommandResult
    }

    class ReportResult {
        +str timestamp
        +SystemMetaData metadata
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

    class TriageParser {
        +ReportResult results
        +dict parsing_methods
        +ParsedReportResult report
        +parse() ParsedReportResult
        +parse_collection(results)
        +add_data(category, key, result)
        +add_issue(category, key, result, parsing_status)
    }

    class ParsingResult {
        +data
        +ParsingStatus status
    }

    class ParsedReportResult {
        +dict data
        +dict issues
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
        FAILED
        TIMEOUT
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

    Controller *-- "1" Collector : collector
    Controller --> ReportResult : erstellt
    Collector --> SystemMetaData : ermittelt
    Collector --> CollectionResult : erstellt
    Collector --> "*" CommandResult : speichert im Cache
    ReportResult *-- "1" SystemMetaData : metadata
    ReportResult *-- "*" CollectionResult : raw
    ReportResult *-- "*" CollectionResult : structured
    CollectionResult --> Categories : category
    CollectionResult "*" o-- "*" CommandResult : results
    CommandResult --> CommandStatus : status

    TriageParser --> "1" ReportResult : liest structured
    TriageParser --> ParsingResult : verarbeitet
    TriageParser --> ParsedReportResult : erstellt
    ParsingResult --> ParsingStatus : status
    ParsedReportResult --> ReportField : Schlüssel für issues
```
---
### Collection
---
```mermaid
classDiagram
    direction TB

    class Controller {
        +Namespace args
        +Categories categories
        +Collector collector
        +init()
        +check_args()
        +check_sudo()
        +get_timestamp() str
        +check_output(collections)
        +run_collector() ReportResult
    }

    class Collector {
        +bool verbose
        +bool sudo
        +int timeout
        +dict env
        +dict executed_commands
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
        +str timestamp
        +SystemMetaData metadata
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

    class CommandStatus {
        <<enumeration>>
        SUCCESS
        UNAVAILABLE
        DENIED
        FAILED
        TIMEOUT
    }

    Controller *-- "1" Collector : collector
    Controller --> ReportResult : erstellt
    ReportResult *-- "1" SystemMetaData : metadata
    ReportResult *-- "*" CollectionResult : raw
    ReportResult *-- "*" CollectionResult : structured
    Collector --> CollectionResult : erstellt
    Collector --> "*" CommandResult : speichert im Cache
    CollectionResult "*" o-- "*" CommandResult : results
    CommandResult --> CommandStatus : status
```
---
### Parser
---
```mermaid
classDiagram
    direction TB

    class ReportResult {
        +list~CollectionResult~ structured
    }

    class CollectionResult {
        +Categories category
        +list~CommandResult~ results
    }

    class CommandResult {
        +list~str~ command
        +CommandStatus status
        +bytes stdout
    }

    class TriageParser {
        +ReportResult results
        +dict parsing_methods
        +ParsedReportResult report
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

    class ParsingStatus {
        <<enumeration>>
        SUCCESS
        PARTIAL
        INVALID
        UNSUPPORTED
    }

    class ParsedReportResult {
        +dict data
        +dict issues
    }

    class ReportField {
        <<enumeration>>
        COMMAND_STATUS
        PARSING_STATUS
    }

    TriageParser --> "1" ReportResult : liest
    ReportResult *-- "*" CollectionResult : structured
    CollectionResult "*" o-- "*" CommandResult : results
    TriageParser --> ParsingResult : verarbeitet
    ParsingResult --> ParsingStatus : status
    TriageParser --> ParsedReportResult : erstellt
    ParsedReportResult --> ReportField : Schlüssel für issues
```


---

<div align="center">

[![GitHub](https://img.shields.io/badge/GitHub-24292f?style=for-the-badge)](https://github.com/p-keminer/linux-security-triage)
[![GitLab](https://img.shields.io/badge/GitLab-24292f?style=for-the-badge)](https://gitlab.thga.de/philip.keminer/linux-security-triage)
[![⬆_Nach_oben](https://img.shields.io/badge/⬆_Nach_Oben-24292f?style=for-the-badge)](#top)

</div>
