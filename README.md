<a name="top"></a>

<div align="center">

# Linux Security Triage

---

Linux Security Triage sammelt System-, Netzwerk- und Sicherheitsinformationen eines Linux-Systems. Die Ergebnisse erscheinen bisher leidglich roh im Terminal und können als Textbericht gespeichert werden.  

> Aktuell wird noch kein Audit, zusammenfassender Bericht, strukturierter Datentyp oder JSON-Output angeboten, das Projekt befindet sich im Aufbau.   
> **Nächster Schritt: Weitestgehender Umbau der bisherigen Architektur auf einen Objektorientierten Ansatz und Ergänzungen des Collectors**

[![Einstieg](https://img.shields.io/badge/Einstieg-24292f?style=for-the-badge)](#einstieg)
[![Struktur](https://img.shields.io/badge/Struktur-24292f?style=for-the-badge)](#struktur)
[![Datenfluss](https://img.shields.io/badge/Datenfluss-24292f?style=for-the-badge)](#datenfluss)

---
**Stand: 17.12.2026** - In Bearbeitung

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
├── logik/
│   ├── adapter.py
│   ├── collectors.py
│   └── commands.py
├── output/
│   ├── output.py
│   └── parser.py
├── .gitignore
├── README.md
├── starter.py
└── triage.py
```

---

<a name="datenfluss"></a>

## Datenfluss

---

```mermaid
flowchart TD
    CLI["Kommandozeilenargumente"] --> START["starter.py<br/>Argumente einlesen und prüfen<br/>sudo bei Bedarf bestätigen und validieren"]
    START -->|Geprüfte Optionen| MAIN["triage.py<br/> main()"]
    MAIN -->|"Einzelprüfungen oder --all"| SELECT["logik/collectors.py<br/>Befehlsliste je Prüfbereich und Moduswahl"]
    COMMANDS["logik/commands.py<br/>Vordefinierte Befehlslisten"] --> SELECT
    SELECT -->|Abschnittstitel und Befehle| ADAPTER["logik/adapter.py<br/>run_collection()"]
    ADAPTER -->|Befehle nacheinander| EXEC["execute_command()<br/>subprocess.run() mit Timeout"]
    EXEC -->|Programm und Argumente| LINUX["Lokale Linux-Werkzeuge"]
    LINUX -->|Standardausgabe, Fehlerausgabe und Exit-Code| EXEC
    ADAPTER -->|Abschnittstitel| FORMAT["output/output.py<br/>print_section() und print_output()"]
    EXEC -->|Ergebnis oder Fehlermeldung| FORMAT
    FORMAT -->|Sofort ausgeben| TERMINAL["Terminal"]
    FORMAT -->|Textbausteine zurückgeben| ADAPTER
    ADAPTER -->|Liste mit Titel und Ergebnissen| JOIN["logik/collectors.py<br/>Abschnitt zu einem String zusammenfügen"]
    JOIN -->|Ein String je Abschnitt| REPORT["triage.py<br/>Liste outs"]
    REPORT -->|"Nur mit --output DATEI"| WRITE["output/output.py<br/>Abschnitte als UTF-8 schreiben"]
    WRITE --> FILE["Textbericht"]
    WRITE -->|Erfolgsmeldung| TERMINAL
```


---

<div align="center">

[![GitHub](https://img.shields.io/badge/GitHub-24292f?style=for-the-badge)](https://github.com/p-keminer/linux-security-triage)
[![GitLab](https://img.shields.io/badge/GitLab-24292f?style=for-the-badge)](https://gitlab.thga.de/philip.keminer/linux-security-triage)
[![⬆_Nach_oben](https://img.shields.io/badge/⬆_Nach_Oben-24292f?style=for-the-badge)](#top)

</div>
