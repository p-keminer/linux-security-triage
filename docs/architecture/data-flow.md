<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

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

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md) 
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_Oben-24292f?style=for-the-badge)](#top)

</div>



<a id="english"></a>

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

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md) [![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>