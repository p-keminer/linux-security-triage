<a id="top"></a>

<div align="center">

[![Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

<div align="center">

# Linux Security Triage

---

Linux Security Triage sammelt System-, Netzwerk- und Sicherheitsinformationen eines Linux-Systems strukturiert und roh. Parst die Ergebnisse und ermöglicht den Export dieser als .json- oder .txt-Datei.

Darüber hinaus ist die direkte Ausgabe über die entsprechenden Streams möglich. Linux Security Triage führt dabei konsequent den Status der einzelnen Verarbeitungsschritte mit, wertet diesen aus und übergibt ihn an das Betriebssystem.  

Aktuell wird noch kein Audit, zusammenfassender Bericht, Einlesen vergangener Berichte, oder Baseline-Learning angeboten. Das Projekt befindet sich im Aufbau.   
 






[![Einstieg](https://img.shields.io/badge/Einstieg-24292f?style=for-the-badge)](#einstieg)
[![Klonen](https://img.shields.io/badge/Klonen-24292f?style=for-the-badge)](#repository-klonen)
[![Konfiguration](https://img.shields.io/badge/Konfiguration-24292f?style=for-the-badge)](#konfiguration)
[![Nutzung](https://img.shields.io/badge/Nutzung-24292f?style=for-the-badge)](#nutzung)
[![Struktur](https://img.shields.io/badge/Struktur-24292f?style=for-the-badge)](#struktur)
[![Datenfluss](https://img.shields.io/badge/Datenfluss-24292f?style=for-the-badge)](#datenfluss)
[![Klassendiagramme](https://img.shields.io/badge/Klassendiagramme-24292f?style=for-the-badge)](#klassendiagramme)

---


**Stand: 23.12.2026** - In Bearbeitung
> **Nächster Schritt: Kompatibilitätstest und weitere Entwicklungsinfrastuktur einrichten**
 </div>

---

<a name="einstieg"></a>

## Einstieg

---

<a name="voraussetzungen"></a>

### Voraussetzungen

#### Laufzeitvoraussetzungen

| Voraussetzung | Verwendung |
| --- | --- |
| Linux oder WSL2 | Es werden Linux-Werkzeuge genutzt. Dienste, Sitzungen und Journal hängen von der jeweiligen Systemkonfiguration ab |
| Python ab 3.10 | Getestet unter Ubuntu 24.04 in WSL2 mit Python 3.10, 3.11 und 3.12. Unter Python 3.10 wird `tomli` mitinstalliert |
| Linux-Systemwerkzeuge | Die benötigten Befehle richten sich nach gewählten Kategorien und Optionen |

#### Entwicklungsvoraussetzungen

| Voraussetzung | Verwendung |
| --- | --- |
| Git | Repository klonen |
| `venv` und `pip` | Lokale Umgebung und Paketinstallation |
| `pytest` | Tests ausführen |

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
>Fehlende oder nicht zugängliche Werkzeuge/Quellen erscheinen im Bericht. Die vollständigen Befehlslisten stehen in [datastructures/commands.py](src/linux_security_triage/datastructures/commands.py).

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
<a name="paket-installieren"></a>

### Paket installieren

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

---

<a name="konfiguration"></a>

### Konfiguration

Die Pfade stehen in [config.toml](src/linux_security_triage/config.toml). `reports` und `logs` sind gefordert. Pfade müssen nach Auflösung von ~ absolut sein.

| Eintrag | Standardpfad | Verwendung |
| --- | --- | --- |
| `reports` | `~/.local/share/linux-security-triage/reports` | JSON- und TXT-Exporte |
| `logs` | `~/.local/state/linux-security-triage/logs` | Logdateien pro Lauf |

```bash
triage --config
```

Der Aufruf prüft die Konfiguration lesend und zeigt die Pfade an. Logdateien entstehen beim regulären Lauf, Reportdateien beim Export.

---

<a name="dateiberechtigungen-setzen"></a>

#### Dateiberechtigungen setzen

```bash
chmod 0700 .
chmod 0600 src/linux_security_triage/triage.py
```

| Neu angelegt | Modus | Rechte für Eigentümer, Gruppe und andere |
| --- | --- | --- |
| Report- und Logverzeichnisse sowie `json/` und `txt/` | `0700` | Lesen, Schreiben und Betreten nur für den Eigentümer |
| Exportierte JSON- und TXT-Dateien sowie Logdateien | `0600` | Lesen und Schreiben nur für den Eigentümer |

Die automatischen Berechtigungen gelten bei Neuanlage.

---
<a name="dateiberechtigungen-kontrollieren"></a>

#### Dateiberechtigungen kontrollieren

| Aspekt | Modus | Grund |
| --- | --- | --- |
| Projektverzeichnis | `0700` | Schutz des Verzeichnisses |
| Report- und Logverzeichnisse | `0700` | Schutz der Ausgabe |
| Report- und Logdateien | `0600` | Sensible Systeminformationen |
| `src/linux_security_triage/triage.py` | `0600` | Ausführung über Python |

```bash
stat -c '%a %U:%G %n' . src/linux_security_triage/triage.py
find "$HOME/.local/share/linux-security-triage/reports" \
     "$HOME/.local/state/linux-security-triage/logs" \
     -maxdepth 2 -exec stat -c '%a %U:%G %n' {} +
```
Gegebenenfalls den Eigentümer auf den aktuell angemeldeten Benutzer setzen.

```bash
sudo chown -R "$(id -un):$(id -gn)" .
```

>[!NOTE]
>Für die Programmdateien genügen Leserechte. Für Logdateien und Exporte braucht der Benutzer Schreibrechte an den konfigurierten Pfaden oder in deren übergeordneten Verzeichnissen.

---
<a name="testumgebung-einrichten"></a>

#### Testumgebung einrichten

```bash
python -m pip install -e . --group test
```
---
<a name="testen"></a>

#### Testen
>[!WARNING]
>Live-Tests führen mit installierten Linux-Werkzeugen Erfassung und Parsing für alle Kategorien im normalen und ausführlichen Modus aus. Beide Läufe ohne Root-Rechte.
>Standardtests verwenden Beispieldaten, simulierte Systembefehle und temporäre Exportordner.



```bash
python -m pytest tests 
python -m pytest tests --live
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
| `--config` | `-cc` | Prüft die Konfiguration und zeigt die Pfade an. |
| `--output OPTION [OPTION …]` | `-o` | Gibt die gewählten Berichte im Terminal aus. |
| `--export OPTION [OPTION …]` | `-e` | Speichert die gewählten Berichte im konfigurierten Reportverzeichnis. |

---
<a name="ausgabe-export"></a>

#### Ausgabe und Export

| Format | Inhalt | Unterordner im Reportverzeichnis |
| --- | --- | --- |
| `json` | Geparste Daten und Fehler als getrennte JSON-Berichte. | `json/` |
| `raw-txt` | Unverarbeitete Befehlsausgaben des RAW-Profils als Text. | `txt/` |
| `raw-structured` | Unverarbeitete Befehlsausgaben des STRUCTURED-Profils als Text. | `txt/` |

<a name="beispielaufrufe"></a>

#### Beispielaufrufe

```bash
triage --help
triage --config
triage --status --output json --export json
triage --network --listeners --output raw-structured --export json raw-txt
triage --all --output raw-txt
```
---
# Projektkontext

---

<a name="struktur"></a>

## Struktur

---

```text
linux-security-triage/
├── scripts/
│   ├── development/
│   │   ├── activate.sh
│   │   ├── deactivate.sh
│   │   └── pip-versions.sh
│   └── .gitkeep
├── src/
│   └── linux_security_triage/
│       ├── datastructures/
│       │   ├── __init__.py
│       │   ├── bytes.py
│       │   ├── commands.py
│       │   ├── dictionaries.py
│       │   ├── enums.py
│       │   └── models.py
│       ├── formatter/
│       │   ├── __init__.py
│       │   ├── base_formatter.py
│       │   ├── formatter_controller.py
│       │   ├── json_formatter.py
│       │   └── raw_formatter.py
│       ├── helper/
│       │   ├── __init__.py
│       │   ├── controller_helper.py
│       │   └── parser_helper.py
│       ├── logic/
│       │   ├── __init__.py
│       │   ├── collector.py
│       │   └── controller.py
│       ├── parser/
│       │   ├── __init__.py
│       │   └── parser.py
│       ├── __init__.py
│       ├── __main__.py
│       ├── config.py
│       ├── config.toml
│       └── triage.py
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
│   ├── test_config.py
│   ├── test_formatter.py
│   ├── test_live.py
│   ├── test_results.py
│   └── test_status.py
├── .gitignore
├── LICENSE
├── pyproject.toml
└── README.md
```

---

<a name="datenfluss"></a>

## Datenfluss

---

```mermaid
flowchart TD
    MAIN["triage<br/>linux_security_triage.triage.main()"] --> CONTROL["Controller<br/>Zeitstempel erzeugen<br/>Argumente prüfen<br/>sudo bei Bedarf bestätigen"]
    CONTROL -->|"Argumentfehler oder sudo verweigert"| CLI_ERROR["Exitcode 2 oder 3"]
    CONTROL --> CONFIG["Config<br/>config.toml laden und Pfade prüfen"]
    CONFIG --> CONFIG_RESULT["ConfigResult<br/>paths statuses und missing"]
    CONFIG_RESULT --> CONFIG_ONLY{"--config"}
    CONFIG_ONLY -->|Ja| SHOW_CONFIG["Konfiguration anzeigen"]
    CONFIG_ONLY -->|Nein| CONFIG_VALID{"Konfiguration gültig"}
    CONFIG_VALID -->|Nein| CONFIG_STATUS["Konfigurationsstatus"]
    CONFIG_VALID -->|Ja| LOG["config_logs()<br/>Logdatei mit Zeitstempel im logs Pfad öffnen"]
    SHOW_CONFIG --> CONFIG_STATUS
    LOG --> CONFIG_STATUS
    LOG --> COLLECT["Collector<br/>init(verbose, sudo)<br/>RAW und STRUCTURED erfassen"]
    COMMANDS["datastructures/dictionaries.py<br/>COMMANDS nach Profil Kategorie und Modus"] --> COLLECT
    COLLECT --> CACHE{"Befehl mit denselben Argumenten im Cache"}
    CACHE -->|Treffer| COMMAND["CommandResult"]
    CACHE -->|Kein Treffer| EXECUTE["Linux-Befehl mit Timeout ausführen<br/>CommandResult zwischenspeichern"]
    EXECUTE --> COMMAND
    COMMAND --> COLLECTION["CollectionResult je Kategorie und Profil"]
    COLLECTION --> REPORT["ReportResult<br/>raw und structured<br/>Metadaten und Zeitstempel"]

    REPORT -->|structured| PARSER["TriageParser<br/>Schlüssel über helper/parser_helper.py ermitteln<br/>Parser über get_parsing_methods() auswählen"]
    PARSER --> PARSED["ParsedReportResult<br/>data issues und statuses"]
    REPORT -->|"raw und structured"| FORMAT["FormatterController<br/>Formate aus --output und --export zusammenführen<br/>Berichtstypen über CLI_MAPPING zuordnen"]
    CONFIG_RESULT -. reports .-> FORMAT
    PARSED -->|"data und issues"| FORMAT
    FORMAT -->|"raw-txt und raw-structured"| TXT["RawFormatter<br/>raw oder structured als Text"]
    FORMAT -->|json| JSON["JsonFormatter<br/>data und issues separat als JSON"]
    TXT --> BODY["Formatierter Bericht"]
    JSON --> BODY
    BODY -->|"--output"| TERMINAL["Bericht im Terminal anzeigen"]
    BODY -->|"--export"| EXPORT["UTF-8-Datei im Reportverzeichnis unter json oder txt schreiben"]
    EXPORT --> SUMMARY["ExportResult<br/>Dateipfade und Schreibfehler im Terminal zusammenfassen"]

    REPORT --> COLLECT_STATUS["evaluate_collection()<br/>Status der Erfassung"]
    PARSED --> PARSE_STATUS["evaluate_parsing()<br/>Status des Parsings"]
    TERMINAL --> FORMAT_STATUS["Status der Ausgabe und des Exports"]
    SUMMARY --> FORMAT_STATUS
    FORMAT -->|"Keine Ausgabeoption"| FORMAT_STATUS
    CONFIG_STATUS --> EXIT["evaluate_exitcode()<br/>Höchsten zugeordneten Exitcode verwenden<br/>0 Erfolg oder leer<br/>1 Teilerfolg<br/>3 Fehler"]
    COLLECT_STATUS --> EXIT
    PARSE_STATUS --> EXIT
    FORMAT_STATUS --> EXIT
    EXIT --> RETURN["sys.exit()"]
    CLI_ERROR --> RETURN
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

---

<a id="english"></a>

<div align="center">

# Linux Security Triage

---

Linux Security Triage collects system, network and security information from a Linux system in raw and structured form. It parses the results and supports export as .json or .txt files.

Direct output through the corresponding streams is also available. Linux Security Triage tracks the status of each processing step, evaluates it and passes the resulting exit code to the operating system.

The project is under development. Audits, summary reports, loading past reports and baseline learning are outside the current scope.







[![Getting started](https://img.shields.io/badge/Getting_started-24292f?style=for-the-badge)](#en-getting-started)
[![Clone](https://img.shields.io/badge/Clone-24292f?style=for-the-badge)](#en-clone-repository)
[![Configuration](https://img.shields.io/badge/Configuration-24292f?style=for-the-badge)](#en-configuration)
[![Usage](https://img.shields.io/badge/Usage-24292f?style=for-the-badge)](#en-usage)
[![Structure](https://img.shields.io/badge/Structure-24292f?style=for-the-badge)](#en-structure)
[![Data flow](https://img.shields.io/badge/Data_flow-24292f?style=for-the-badge)](#en-data-flow)
[![Class diagrams](https://img.shields.io/badge/Class_diagrams-24292f?style=for-the-badge)](#en-class-diagrams)

---


**As of 21 December 2026** - Work in progress
> **Next step: test compatibility and set up further development infrastructure**
 </div>

---

<a id="en-getting-started"></a>

## Getting started

---

<a id="en-requirements"></a>

### Requirements

#### Runtime requirements

| Requirement | Purpose |
| --- | --- |
| Linux or WSL2 | The Collector uses Linux tools. Services, sessions and the journal depend on the system configuration |
| Python 3.10 or later | Tested with Python 3.10, 3.11 and 3.12 on Ubuntu 24.04 in WSL2. The package requires `tomli` on Python 3.10 |
| Linux system tools | Required commands depend on the selected categories and options |

#### Development requirements

| Requirement | Purpose |
| --- | --- |
| Git | Clone the repository |
| `venv` and `pip` | Local environment and package installation |
| `pytest` | Run the tests |

---
#### Tools
| Category | Key system tools |
| --- | --- |
| System status and processes | `free`, `df`, `lsblk`, `hostnamectl`, `timedatectl`, `ps` |
| Network and sockets | `ip` and `ss`, from `iproute2` for example |
| Users and sessions | `id`, `who`, `w`, `last`, plus `loginctl` and `getent` depending on the mode |
| Services and logs | `systemctl`, `systemd-analyze`, `systemd-delta` and `journalctl` |
| Scheduled tasks | `systemctl`, `crontab`, `run-parts` and `find` |
| Security | `sysctl`, `aa-status`, `getenforce`, plus `getfacl`, `getcap`, `nft`, `ufw`, `sshd` and `fail2ban-client` depending on the mode |
| Packages | `apt`, `apt-cache`, `dpkg`, `dpkg-query` and `snap` on systems with Snap installed |

>[!TIP]
>Missing or inaccessible tools and sources appear in the report. The full command lists are in [datastructures/commands.py](src/linux_security_triage/datastructures/commands.py).

---

<a id="en-clone-repository"></a>

### Clone the repository

#### GitHub

```bash
git clone https://github.com/p-keminer/linux-security-triage.git
cd linux-security-triage
```

#### THGA GitLab

```bash
git clone https://gitlab.thga.de/philip.keminer/linux-security-triage.git
cd linux-security-triage
```
---
<a id="en-install-package"></a>

### Install the package

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

---

<a id="en-configuration"></a>

### Configuration

The paths are set in [config.toml](src/linux_security_triage/config.toml). `reports` and `logs` are required. Paths must be absolute after `~` is expanded.

| Entry | Default path | Purpose |
| --- | --- | --- |
| `reports` | `~/.local/share/linux-security-triage/reports` | JSON and TXT exports |
| `logs` | `~/.local/state/linux-security-triage/logs` | Log files per run |

```bash
triage --config
```

The command validates and displays the paths in read-only mode. Regular runs create log files. Exports create report files.

---

<a id="en-set-file-permissions"></a>

#### Set file permissions

```bash
chmod 0700 .
chmod 0600 src/linux_security_triage/triage.py
```

| Newly created | Mode | Permissions for owner, group and others |
| --- | --- | --- |
| Report and log directories and `json/` and `txt/` subdirectories | `0700` | Owner-only read, write and traverse |
| Exported JSON and TXT files and log files | `0600` | Owner-only read and write |


The automatic permissions apply at creation.

---
<a id="en-check-file-permissions"></a>

#### Check file permissions

| Item | Mode | Reason |
| --- | --- | --- |
| Project directory | `0700` | Protect the directory |
| Report and log directories | `0700` | Protect output |
| Report and log files | `0600` | Sensitive system information |
| `src/linux_security_triage/triage.py` | `0600` | Run through Python |

```bash
stat -c '%a %U:%G %n' . src/linux_security_triage/triage.py
find "$HOME/.local/share/linux-security-triage/reports" \
     "$HOME/.local/state/linux-security-triage/logs" \
     -maxdepth 2 -exec stat -c '%a %U:%G %n' {} +
```
Set the current user as the owner if needed.

```bash
sudo chown -R "$(id -un):$(id -gn)" .
```

>[!NOTE]
>Read access is enough for the program files. Logs and exports need write access to the configured paths or their parent directories.

---
<a id="en-set-up-test-environment"></a>

#### Set up the test environment

```bash
python -m pip install -e . --group test
```
---
<a id="en-testing"></a>

#### Testing
>[!WARNING]
>Live tests use installed Linux tools for collection and parsing across all ten categories in normal and verbose mode. Both runs use regular user permissions.
>Standard tests use sample data, simulated system commands and temporary export directories.



```bash
python -m pytest tests 
python -m pytest tests --live
```


---

<a id="en-usage"></a>

### Usage


| Option | Short option | Description |
| --- | --- | --- |
| `--help` | `-h` | Shows command-line help. |
| `--status` | `-s` | Collects system status, uptime, memory and disk information. |
| `--network` | `-n` | Collects interfaces, IP addresses and routes. |
| `--listeners` | `-l` | Collects listening sockets and, with `--verbose`, established connections. |
| `--users` | `-u` | Collects sessions and login history. |
| `--processes` | `-p` | Collects running processes. |
| `--services` | `-sv` | Collects information about system services. |
| `--scheduled` | `-sd` | Collects systemd timers and cron jobs. |
| `--security` | `-sc` | Collects selected security settings. |
| `--packages` | `-pk` | Collects package information and available updates. |
| `--logs` | `-lg` | Collects system and security logs. |
| `--all` | `-a` | Runs all checks. |
| `--verbose` | `-v` | Collects more details for the selected categories. |
| `--sudo` | `-su` | Allows additional privileged checks after confirmation with `YES`. |
| `--config` | `-cc` | Validates the configuration and displays the paths. |
| `--output OPTION [OPTION …]` | `-o` | Displays the selected reports in the terminal. |
| `--export OPTION [OPTION …]` | `-e` | Saves the selected reports in the configured report directory. |

---
<a id="en-output-export"></a>

#### Output and export

| Format | Contents | Subdirectory of the report directory |
| --- | --- | --- |
| `json` | Parsed data and errors as separate JSON reports. | `json/` |
| `raw-txt` | Raw command output from the RAW profile as text. | `txt/` |
| `raw-structured` | Raw command output from the STRUCTURED profile as text. | `txt/` |

<a id="en-example-commands"></a>

#### Example commands

```bash
triage --help
triage --config
triage --status --output json --export json
triage --network --listeners --output raw-structured --export json raw-txt
```
---
# Project context

---

<a id="en-structure"></a>

## Structure

---

```text
linux-security-triage/
├── scripts/
│   ├── development/
│   │   ├── activate.sh
│   │   ├── deactivate.sh
│   │   └── pip-versions.sh
│   └── .gitkeep
├── src/
│   └── linux_security_triage/
│       ├── datastructures/
│       │   ├── __init__.py
│       │   ├── bytes.py
│       │   ├── commands.py
│       │   ├── dictionaries.py
│       │   ├── enums.py
│       │   └── models.py
│       ├── formatter/
│       │   ├── __init__.py
│       │   ├── base_formatter.py
│       │   ├── formatter_controller.py
│       │   ├── json_formatter.py
│       │   └── raw_formatter.py
│       ├── helper/
│       │   ├── __init__.py
│       │   ├── controller_helper.py
│       │   └── parser_helper.py
│       ├── logic/
│       │   ├── __init__.py
│       │   ├── collector.py
│       │   └── controller.py
│       ├── parser/
│       │   ├── __init__.py
│       │   └── parser.py
│       ├── __init__.py
│       ├── __main__.py
│       ├── config.py
│       ├── config.toml
│       └── triage.py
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
│   ├── test_config.py
│   ├── test_formatter.py
│   ├── test_live.py
│   ├── test_results.py
│   └── test_status.py
├── .gitignore
├── LICENSE
├── pyproject.toml
└── README.md
```

---

<a id="en-data-flow"></a>

## Data flow

---

```mermaid
flowchart TD
    MAIN["triage<br/>linux_security_triage.triage.main()"] --> CONTROL["Controller<br/>Create timestamp<br/>Validate arguments<br/>Confirm sudo when requested"]
    CONTROL -->|"Invalid arguments or sudo refused"| CLI_ERROR["Exit code 2 or 3"]
    CONTROL --> CONFIG["Config<br/>Load config.toml and validate paths"]
    CONFIG --> CONFIG_RESULT["ConfigResult<br/>paths statuses and missing"]
    CONFIG_RESULT --> CONFIG_ONLY{"--config"}
    CONFIG_ONLY -->|Yes| SHOW_CONFIG["Display configuration"]
    CONFIG_ONLY -->|No| CONFIG_VALID{"Configuration valid"}
    CONFIG_VALID -->|No| CONFIG_STATUS["Configuration status"]
    CONFIG_VALID -->|Yes| LOG["config_logs()<br/>Open timestamped log file under the logs path"]
    SHOW_CONFIG --> CONFIG_STATUS
    LOG --> CONFIG_STATUS
    LOG --> COLLECT["Collector<br/>init(verbose, sudo)<br/>Collect RAW and STRUCTURED"]
    COMMANDS["datastructures/dictionaries.py<br/>COMMANDS by profile category and mode"] --> COLLECT
    COLLECT --> CACHE{"Cached result for the same command and arguments"}
    CACHE -->|Hit| COMMAND["CommandResult"]
    CACHE -->|Miss| EXECUTE["Run Linux command with timeout<br/>Cache CommandResult"]
    EXECUTE --> COMMAND
    COMMAND --> COLLECTION["CollectionResult per category and profile"]
    COLLECTION --> REPORT["ReportResult<br/>raw and structured<br/>Metadata and timestamp"]

    REPORT -->|structured| PARSER["TriageParser<br/>Get key from helper/parser_helper.py<br/>Select parser with get_parsing_methods()"]
    PARSER --> PARSED["ParsedReportResult<br/>data issues and statuses"]
    REPORT -->|"raw and structured"| FORMAT["FormatterController<br/>Combine formats from --output and --export<br/>Map report types with CLI_MAPPING"]
    CONFIG_RESULT -. reports .-> FORMAT
    PARSED -->|"data and issues"| FORMAT
    FORMAT -->|"raw-txt and raw-structured"| TXT["RawFormatter<br/>raw or structured as text"]
    FORMAT -->|json| JSON["JsonFormatter<br/>Separate JSON reports for data and issues"]
    TXT --> BODY["Formatted report"]
    JSON --> BODY
    BODY -->|"--output"| TERMINAL["Show report in terminal"]
    BODY -->|"--export"| EXPORT["Write UTF-8 file under json or txt in the report directory"]
    EXPORT --> SUMMARY["ExportResult<br/>Summarize file paths and write errors in terminal"]

    REPORT --> COLLECT_STATUS["evaluate_collection()<br/>Collection status"]
    PARSED --> PARSE_STATUS["evaluate_parsing()<br/>Parsing status"]
    TERMINAL --> FORMAT_STATUS["Output and export status"]
    SUMMARY --> FORMAT_STATUS
    FORMAT -->|"No output options"| FORMAT_STATUS
    CONFIG_STATUS --> EXIT["evaluate_exitcode()<br/>Use highest mapped exit code<br/>0 Success or empty<br/>1 Partial success<br/>3 Failure"]
    COLLECT_STATUS --> EXIT
    PARSE_STATUS --> EXIT
    FORMAT_STATUS --> EXIT
    EXIT --> RETURN["sys.exit()"]
    CLI_ERROR --> RETURN
```
---
<a id="en-class-diagrams"></a>

## UML class diagrams
---


<a id="en-uml-overview"></a>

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

<a id="en-license"></a>

## License

Copyright (C) 2026 p-keminer

Linux Security Triage is licensed exclusively under version 3 of the GNU General Public License (`GPL-3.0-only`).
The full license text is in [LICENSE](LICENSE).

---

<div align="center">

[![GitHub](https://img.shields.io/badge/GitHub-24292f?style=for-the-badge)](https://github.com/p-keminer/linux-security-triage)
[![GitLab](https://img.shields.io/badge/GitLab-24292f?style=for-the-badge)](https://gitlab.thga.de/philip.keminer/linux-security-triage)
[![Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>
