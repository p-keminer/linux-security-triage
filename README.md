<a name="top"></a>

<div align="center">

# Linux Security Triage

---

Linux Security Triage sammelt System-, Netzwerk- und Sicherheitsinformationen eines Linux-Systems strukturiert und roh. Parst die Ergebnisse und ermöglicht den Export dieser als .json- oder .txt-Datei.

Darüber hinaus ist die direkte Ausgabe über die entsprechenden Streams möglich. Linux Security Triage führt dabei konsequent den Status der einzelnen Verarbeitungsschritte mit, wertet diesen aus und übergibt ihn an das Betriebssystem.  

Aktuell wird noch kein Audit, zusammenfassender Bericht, Einlesen vergangener Berichte, oder Baseline-Learning angeboten. Das Projekt befindet sich im Aufbau.   
 






[![Einstieg](https://img.shields.io/badge/Einstieg-24292f?style=for-the-badge)](#einstieg)
[![Klonen](https://img.shields.io/badge/Klonen-24292f?style=for-the-badge)](#repository-klonen)
[![Nutzung](https://img.shields.io/badge/Nutzung-24292f?style=for-the-badge)](#nutzung)
[![Struktur](https://img.shields.io/badge/Struktur-24292f?style=for-the-badge)](#struktur)
[![Datenfluss](https://img.shields.io/badge/Datenfluss-24292f?style=for-the-badge)](#datenfluss)
[![Klassendiagramme](https://img.shields.io/badge/Klassendiagramme-24292f?style=for-the-badge)](#klassendiagramme)

---


**Stand: 21.12.2026** - In Bearbeitung
> **Nächster Schritt: Kompatibilitätstest und weitere Entwicklungsinfrastuktur einrichten**
 </div>

---

<a name="einstieg"></a>

## Einstieg

---

<a name="voraussetzungen"></a>

### Voraussetzungen

| Voraussetzung | Verwendung |
| --- | --- |
| Linux oder WSL2  | Der Collector nutzt Linux-Werkzeuge. Dienste, Sitzungen und Journal hängen von der jeweiligen Systemkonfiguration ab |
| Python ab 3.10 | Getestet wurden Python 3.10, 3.11 und 3.12 unter Ubuntu 24.04 in WSL2 |
| Git | Repository klonen |
| Linux-Systemwerkzeuge | Die benötigten Befehle richten sich nach den gewählten Kategorien und Optionen |
| `venv`, `pip` und `pytest` | lokale Python-Testumgebung |

---
#### Werkzeuge
| Prüfbereich | Wichtige Systemwerkzeuge |
| --- | --- |
| Systemstatus und Prozesse | `free`, `df`, `lsblk`, `hostnamectl`, `timedatectl`, `ps` |
| Netzwerk und Sockets | `ip` und `ss`, aus beispielsweise `iproute2` |
| Benutzer und Sitzungen | `id`, `who`, `w`, `last`, je nach Modus `loginctl` und `getent` |
| Dienste und Protokolle | `systemctl`, `systemd-analyze`, `systemd-delta` und `journalctl` |
| Geplante Aufgaben | `systemctl`, `crontab`, `run-parts` und `find` |
| Sicherheit | `sysctl`, `aa-status`, `getenforce`, je nach Modus `getfacl`, `getcap`, `nft`, `ufw`, `sshd` und `fail2ban-client` |
| Pakete | `apt`, `apt-cache`, `dpkg`, `dpkg-query` und bei Snap-Installationen `snap` |

>[!TIP]
>Fehlende oder nicht zugängliche Werkzeuge/Quellen erscheinen im Bericht. Die vollständigen Befehlslisten stehen in [datastructures/commands.py](datastructures/commands.py).

---

<a name="repository-klonen"></a>

### Repository klonen

#### GitHub

```bash
git clone https://github.com/p-keminer/linux-security-triage.git
cd linux-security-triage
```

#### GitLab der THGA

```bash
git clone https://gitlab.thga.de/philip.keminer/linux-security-triage.git
cd linux-security-triage
```
---
<a name="dateiberechtigungen-setzen"></a>

#### Dateiberechtigungen setzen

```bash
chmod 0700 . 
chmod 0600 triage.py
```

| Neu angelegt | Modus | Rechte für Eigentümer, Gruppe und andere |
| --- | --- | --- |
| `reports/json/` und `reports/txt/` | `0700` | Lesen, Schreiben, Betreten für den Eigentümer. Keine Rechte für weitere. |
| Exportierte JSON- und TXT-Dateien | `0600` | Lesen und Schreiben für den Eigentümer. Keine Rechte für weitere |
>[!IMPORTANT]
>Die durch Linux Security Triage Automatisch gesetzten Dateiberechtigungen mittels `mkdir(mode=Modus, exist_ok=True)` gelten nur bei Neuerstellung. Bereits vorhandene Verzeichnisse werden nicht nachträglich korrigiert.

---
<a name="dateiberechtigungen-kontrollieren"></a>

#### Dateiberechtigungen kontrollieren


| Aspekt | Modus | Grund |
| --- | --- | --- |
| Projektverzeichnis   | 0700 | Schutz des Verzeichnisses |
| Exportverzeichnis   | 0700 | Schutz des Verzeichnisses |
| Exportdateien    | 0600| sensible Systeminformationen |
| triage.py    | 0600| Ausführung über Python |



```bash
stat -c '%a %U:%G %n' . triage.py
find reports/ -maxdepth 2 -exec stat -c '%a %U:%G %n' {} +
```
gegebenenfalls Eigentümer korrigieren und an den aktuell angemeldeten Benutzer weitergeben:

```bash
sudo chown -R "$(id -un):$(id -gn)" .
```


>[!NOTE]
>Für die Programmdateien genügen Leserechte.
>Python liest das Skript mit `python3 triage.py` direkt. Für `--export` braucht der Benutzer Schreibrechte im Exportordner oder im übergeordneten Verzeichnis, wenn der Exportordner noch oder erneut angelegt werden muss.

---
<a name="testumgebung-einrichten"></a>

#### Testumgebung einrichten

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pytest
```
---
<a name="testen"></a>

#### Testen
>[!WARNING]
>Live-Tests führen mit installierten Linux-Werkzeugen Erfassung und Parsing für alle zehn Kategorien im normalen und ausführlichen Modus aus. Beide Läufe ohne Root-Rechte.
>Standardtests verwenden Beispieldaten, simulierte Systembefehle und temporäre Exportordner.



```bash
python -m pytest tests -v
TRIAGE_LIVE_TESTS=1 python -m pytest tests -v -rx
```


---

<a name="nutzung"></a>

### Nutzung


| Option | Kurzoption | Beschreibung |
| --- | --- | --- |
| `--help` | `-h` | Zeigt die Hilfe zur Kommandozeile an. |
| `--status` | `-s` | Erfasst Systemstatus, Laufzeit, Speicher und Datenträger. |
| `--network` | `-n` | Erfasst Schnittstellen, IP-Adressen und Routen. |
| `--listeners` | `-l` | Erfasst lauschende Sockets und mit `--verbose` auch bestehende Verbindungen. |
| `--users` | `-u` | Erfasst Sitzungen und Anmeldehistorie. |
| `--processes` | `-p` | Erfasst laufende Prozesse. |
| `--services` | `-sv` | Erfasst Informationen zu Systemdiensten. |
| `--scheduled` | `-sd` | Erfasst systemd-Timer und Cronjobs. |
| `--security` | `-sc` | Erfasst ausgewählte Sicherheitseinstellungen. |
| `--packages` | `-pk` | Erfasst Paketinformationen und verfügbare Updates. |
| `--logs` | `-lg` | Erfasst System- und Sicherheitsprotokolle. |
| `--all` | `-a` | Führt alle Prüfbereiche aus. |
| `--verbose` | `-v` | Sammelt weitere Details für die gewählten Prüfbereiche. |
| `--sudo` | `-su` | Erlaubt nach Bestätigung mit `YES` zusätzliche privilegierte Prüfungen. |
| `--output OPTION [OPTION …]` | `-o` | Gibt die gewählten Berichte im Terminal aus. |
| `--export OPTION [OPTION …]` | `-e` | Speichert die gewählten Berichte im Verzeichnis `reports/`. |

---
<a name="ausgabe-export"></a>

#### Ausgabe und Export

| Format | Inhalt | Exportordner |
| --- | --- | --- |
| `json` | Geparste Daten und Fehler als getrennte JSON-Berichte. | `reports/json/` |
| `raw-txt` | Unverarbeitete Befehlsausgaben des RAW-Profils als Text. | `reports/txt/` |
| `raw-structured` | Unverarbeitete Befehlsausgaben des STRUCTURED-Profils als Text. | `reports/txt/` |

<a name="beispielaufrufe"></a>

#### Beispielaufrufe

```bash
python3 triage.py --help
python3 triage.py --status --output json --export json
python3 triage.py --network --listeners --output raw-structured --export json raw-txt
```
---
# Projektkontext

---

<a name="struktur"></a>

## Struktur

---

```text
linux-security-triage/
├── datastructures/
│   ├── bytes.py
│   ├── commands.py
│   ├── dictionaries.py
│   ├── enums.py
│   └── models.py
├── helper/
│   ├── controller_helper.py
│   └── parser_helper.py
├── logic/
│   ├── collector.py
│   ├── controller.py
│   └── formatter_controller.py
├── formatter/
│   ├── base_formatter.py
│   ├── json_formatter.py
│   └── raw_formatter.py
├── parser/
│   └── parser.py
├── tests/
│   ├── fixtures/
│   │   ├── listeners.json
│   │   ├── logs-sudo.json
│   │   ├── logs.json
│   │   ├── packages.json
│   │   ├── processes.json
│   │   ├── scheduled.json
│   │   ├── security-sudo.json
│   │   ├── security.json
│   │   ├── services.json
│   │   ├── users-sudo.json
│   │   └── users.json
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_categories.py
│   ├── test_cli.py
│   ├── test_compat.py
│   ├── test_formatter.py
│   ├── test_live.py
│   ├── test_results.py
│   └── test_status.py
├── .gitignore
├── LICENSE
├── README.md
└── triage.py
```

---

<a name="datenfluss"></a>

## Datenfluss

---

```mermaid
flowchart TD
    MAIN["triage.py<br/>main()"] --> CONTROL["Controller<br/>Argumente prüfen<br/>sudo bei Bedarf bestätigen"]
    CONTROL --> COLLECT["Collector<br/>Einzelne Kategorien oder alle Kategorien<br/>RAW und STRUCTURED erfassen"]
    COMMANDS["dictionaries.py<br/>COMMANDS nach Profil Kategorie und Modus"] --> COLLECT
    COLLECT --> CACHE{"Befehl mit denselben Argumenten im Cache"}
    CACHE -->|Treffer| COMMAND["CommandResult"]
    CACHE -->|Kein Treffer| EXECUTE["Linux-Befehl mit Timeout ausführen<br/>CommandResult zwischenspeichern"]
    EXECUTE --> COMMAND
    COMMAND --> COLLECTION["CollectionResult je Kategorie und Profil"]
    COLLECTION --> REPORT["ReportResult<br/>raw und structured<br/>Metadaten und Zeitstempel"]

    REPORT -->|structured| PARSER["TriageParser<br/>Schlüssel über helper/parser_helper.py ermitteln<br/>Parser über get_parsing_methods() auswählen"]
    PARSER --> PARSED["ParsedReportResult<br/>data issues und statuses"]
    REPORT -->|"raw und structured"| FORMAT["FormatterController<br/>Formate aus --output und --export zusammenführen<br/>Berichtstypen über CLI_MAPPING zuordnen"]
    PARSED -->|"data und issues"| FORMAT
    FORMAT -->|raw-txt und raw-structured| TXT["RawFormatter<br/>raw oder structured als Text"]
    FORMAT -->|json| JSON["JsonFormatter<br/>data und issues separat als JSON"]
    TXT --> BODY["Formatierter Bericht"]
    JSON --> BODY
    BODY -->|--output| TERMINAL["Bericht im Terminal anzeigen"]
    BODY -->|--export| EXPORT["UTF-8-Datei unter reports/txt oder reports/json schreiben"]
    EXPORT --> SUMMARY["ExportResult<br/>Dateipfade und Schreibfehler im Terminal zusammenfassen"]

    REPORT --> COLLECT_STATUS["evaluate_collection()<br/>Status der Erfassung"]
    PARSED --> PARSE_STATUS["evaluate_parsing()<br/>Status des Parsings"]
    TERMINAL --> FORMAT_STATUS["Status der Ausgabe und des Exports"]
    SUMMARY --> FORMAT_STATUS
    FORMAT -->|Keine Ausgabeoption| FORMAT_STATUS
    COLLECT_STATUS --> EXIT["evaluate_exitcode()<br/>Höchsten zugeordneten Exitcode verwenden<br/>0 Erfolg oder leer<br/>1 Teilerfolg<br/>3 Fehler"]
    PARSE_STATUS --> EXIT
    FORMAT_STATUS --> EXIT
    EXIT --> RETURN["sys.exit()"]
```
---
<a name="klassendiagramme"></a>

## UML-Klassendiagramme
---


<a name="uml-gesamtuebersicht"></a>

### Gesamtübersicht
---
```mermaid
classDiagram
    direction TB

    class Controller {
        +Collector collector
        +TriageParser parser
        +FormatterController formatter
        +run_collector() ReportResult
        +run() int
    }

    class Collector {
        +dict executed_commands
        +collect(category, profile) CollectionResult
    }

    class TriageParser {
        +set_result(result)
        +parse() ParsedReportResult
    }

    class FormatterController {
        +init(collection_results, parsed_results, output, export_arguments)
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
<a name="uml-datenerfassung"></a>

### Datenerfassung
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
<a name="uml-ausgabe-export"></a>

### Ausgabe und Export
---
```mermaid
classDiagram
    direction TB

    class FormatterController {
        +RawFormatter formatter_raw
        +JsonFormatter formatter_json
        +list~OutputType~ output_arguments
        +list~OutputType~ export_arguments
        +init(collection_results, parsed_results, output, export_arguments)
        +get_output_and_export_arguments() list
        +format() ProcessingStatus
    }

    class Formatter {
        <<abstract>>
        +result
        +str format
        +Path report_path
        +list~FormattingStatus~ statuses
        +set_result(result)
        +set_format() str
        +format_data(data) str
        +run(typ) str?
        +print_output(data, typ)
        +set_path() Path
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
<a name="uml-status-exitcodes"></a>

### Status und Exitcodes
---
```mermaid
classDiagram
    direction TB

    class Controller {
        +run() int
    }

    class FormatterController {
        +format() ProcessingStatus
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
    CommandResult --> CommandStatus : status
    ParsedReportResult --> "0..*" ParsingStatus : statuses
    Formatter --> "0..*" FormattingStatus : statuses
    FormatterController ..> FormattingStatus : wertet aus
    FormatterController ..> ProcessingStatus : liefert
    Controller ..> ProcessingStatus : wertet aus
    Controller ..> ExitCode : EXITCODE_MAPPING
```


---

<a name="lizenz"></a>

## Lizenz

Copyright (C) 2026 p-keminer

Linux Security Triage steht ausschließlich unter Version 3 der GNU General Public License (`GPL-3.0-only`).
Der vollständige Lizenztext steht in [LICENSE](LICENSE).

---

<div align="center">

[![GitHub](https://img.shields.io/badge/GitHub-24292f?style=for-the-badge)](https://github.com/p-keminer/linux-security-triage)
[![GitLab](https://img.shields.io/badge/GitLab-24292f?style=for-the-badge)](https://gitlab.thga.de/philip.keminer/linux-security-triage)
[![⬆_Nach_oben](https://img.shields.io/badge/⬆_Nach_Oben-24292f?style=for-the-badge)](#top)

</div>
