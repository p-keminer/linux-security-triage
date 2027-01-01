<a id="top"></a>

<div align="center">

[![Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#linux-security-triage)
[![English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#linux-security-triage-1)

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
[![Entwicklung](https://img.shields.io/badge/Entwicklung-24292f?style=for-the-badge)](scripts/README.md)
[![Dokumentation](https://img.shields.io/badge/Dokumentation-24292f?style=for-the-badge)](docs/README.md)
[![Struktur](https://img.shields.io/badge/Struktur-24292f?style=for-the-badge)](docs/architecture/structure.md)
[![Datenfluss](https://img.shields.io/badge/Datenfluss-24292f?style=for-the-badge)](docs/architecture/data-flow.md)
[![Klassendiagramme](https://img.shields.io/badge/Klassendiagramme-24292f?style=for-the-badge)](docs/architecture/README.md)

---


**Stand: 01.01.2027** - In Bearbeitung
> **Nächster Schritt: Entwicklung des Analyzers auf den bestehenden Datenquellen**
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
| Bash, uv und uvx | Entwicklungsumgebungen und Werkzeuge verwalten |
| Python 3.10, 3.11 und 3.12 | Kompatibilitätsprüfungen |

Weitere Voraussetzungen: [Entwicklungsinfrastruktur](scripts/README.md).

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

zur Nutzung ohne Entwicklungswerkzeuge:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

zur Nutzung mit Entwicklungswerkzeugen:

```bash
source scripts/development/shell-integration.sh
setup-venvs
just --list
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
<a name="testen"></a>

#### Testen
>[!WARNING]
>Live-Tests führen mit installierten Linux-Werkzeugen Erfassung und Parsing für alle Kategorien im normalen und ausführlichen Modus aus. Beide Läufe ohne Root-Rechte.
>Standardtests verwenden Beispieldaten, simulierte Systembefehle und temporäre Exportordner.



```bash
just tests
just live-tests
just all-tests
just check-all
```

Alle Entwicklungsbefehle: [Entwicklungsinfrastruktur](scripts/README.md).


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
[![⬆_Nach_oben](https://img.shields.io/badge/⬆_Nach_Oben-24292f?style=for-the-badge)](#linux-security-triage)

</div>

---

<a id="english"></a>

<div align="center">

# Linux Security Triage

---

Linux Security Triage collects system, network and security information from a Linux system in raw and structured form. It parses the results and supports export as .json or .txt files.

Direct output through the corresponding streams is also available. Linux Security Triage tracks the status of each processing step, evaluates it and passes the resulting exit code to the operating system.

The project is under development. Audits, summary reports, loading past reports and baseline learning are outside the current scope.







[![Getting started](https://img.shields.io/badge/Getting_started-24292f?style=for-the-badge)](#getting-started)
[![Clone](https://img.shields.io/badge/Clone-24292f?style=for-the-badge)](#clone-the-repository)
[![Configuration](https://img.shields.io/badge/Configuration-24292f?style=for-the-badge)](#configuration)
[![Usage](https://img.shields.io/badge/Usage-24292f?style=for-the-badge)](#usage)
[![Development](https://img.shields.io/badge/Development-24292f?style=for-the-badge)](scripts/README.md)
[![Documentation](https://img.shields.io/badge/Documentation-24292f?style=for-the-badge)](docs/README.md)
[![Structure](https://img.shields.io/badge/Structure-24292f?style=for-the-badge)](docs/architecture/structure.md)
[![Data flow](https://img.shields.io/badge/Data_flow-24292f?style=for-the-badge)](docs/architecture/data-flow.md)
[![Class diagrams](https://img.shields.io/badge/Class_diagrams-24292f?style=for-the-badge)](docs/architecture/README.md)

---


**As of 27 December 2026** - Work in progress
> **Next step: set up Linux test environments and CI/CD**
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
| Bash, uv and uvx | Manage development environments and tools |
| Python 3.10, 3.11 and 3.12 | Compatibility checks |

Further requirements: [Development infrastructure](scripts/README.md).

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

For use without development tools:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

For use with development tools:

```bash
source scripts/development/shell-integration.sh
setup-venvs
just --list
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
<a id="en-testing"></a>

#### Testing
>[!WARNING]
>Live tests use installed Linux tools for collection and parsing across all ten categories in normal and verbose mode. Both runs use regular user permissions.
>Standard tests use sample data, simulated system commands and temporary export directories.



```bash
just tests
just live-tests
just all-tests
just check-all
```

All development commands: [Development infrastructure](scripts/README.md).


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
triage --all --output raw-txt
```
---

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
[![Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#linux-security-triage)

</div>
