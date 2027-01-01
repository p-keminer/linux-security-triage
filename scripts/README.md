<a id="top"></a>
<div align="center">

[![Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#entwicklungsinfrastruktur)
[![English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#development-infrastructure)



---

</div>

<div align="center">



# Entwicklungsinfrastruktur

---

Diese Dokumentation beschreibt die Entwicklungsbefehle für Linux Security Triage.

[![Entwicklungsumgebung](https://img.shields.io/badge/Entwicklungsumgebung-24292f?style=for-the-badge)](#entwicklungsumgebung)
[![Abhängigkeiten](https://img.shields.io/badge/Abhängigkeiten-24292f?style=for-the-badge)](#abhängigkeiten-und-reproduzierbarkeit-uv)
[![Ruff](https://img.shields.io/badge/Ruff-24292f?style=for-the-badge)](#python-linting-und-formatierung-ruff)
[![shfmt](https://img.shields.io/badge/shfmt-24292f?style=for-the-badge)](#bash-formatierung-shfmt)
[![Tests](https://img.shields.io/badge/Tests-24292f?style=for-the-badge)](#tests-und-testabdeckung-pytest)
[![Git-Hooks](https://img.shields.io/badge/Git--Hooks-24292f?style=for-the-badge)](#git-hooks-und-commit-qualität-pre-commit)
[![Paketerstellung](https://img.shields.io/badge/Paketerstellung-24292f?style=for-the-badge)](#paketerstellung-und-paketprüfung)
[![Validierung](https://img.shields.io/badge/Validierung-24292f?style=for-the-badge)](#validierung-und-regulärer-entwicklungsablauf)

</div>



---


## Entwicklungsumgebung

>[!NOTE]
> Die Beispiele starten im Projektstammtverzeichnis. Aus anderen Verzeichnissen den vollständigen Skriptpfad angeben.
>
> `init_requirements.sh`, `shell-integration.sh`, `activate.sh` und `deactivate.sh` müssen mit `source` ausgeführt werden.
>
>Für das Aktivieren von Venvs bietet `shell-integration.sh` Funktionen zum gezielten Aktivieren, Deaktivieren und zum leichten Setup der benötigten virtuellen Umgebungen an.

---
### Vorraussetzungen

> Linux mit Git, `curl`, `apt` auf Debian und Ubuntu bzw. `dnf` auf Rocky.

```bash
source scripts/development/init_requirements.sh
setup-venv
```

Das Skript installiert uv und bindet ihr Verzeichnis in `PATH` ein. Es prüft die drei unterstützten Python-Versionen, installiert fehlende nach und lädt `shell-integration.sh` in die aktuelle Shell.

> Für Build, Validierung, Paketprüfung und Setup werden übliche Systemwerkzeuge aus util-linux und GNU Coreutils vorrausgesetzt.
>
>Darüber hinaus wird Internetzugriff für Paketindizes und Hook-Repositories benötigt.

| Just | Direkter Aufruf | Umgebung |
| --- | --- | --- |
| `just setup` | `bash scripts/development/setup.sh` | Alle drei Entwicklungsumgebungen einrichten. |
| `just setup 310` | `bash scripts/development/setup.sh 310` | Nur Python 3.10 einrichten. Auch 311 und 312 sind gültig. |
| `just sync` | `bash scripts/development/sync.sh` | Alle drei Umgebungen anhand von `uv.lock` synchronisieren. |
| `just validate` | `bash scripts/development/validate.sh` | Python 3.10, 3.11 und 3.12 nacheinander prüfen. |
| `just validate 311` | `bash scripts/development/validate.sh 311` | Python 3.11. |
| `just validate 312` | `bash scripts/development/validate.sh 312` | Python 3.12. |
| `just format` | `bash scripts/development/format.sh` | Ruff und shfmt aus `.venv-310`. |
| `just format 312` | `bash scripts/development/format.sh 312` | Ruff und shfmt aus `.venv-312`. Auch 311 ist gültig. |
| `just versions` | `bash scripts/development/pip-versions.sh` | Installierte Pakete in `.venv-310` und verfügbare Versionen für alle drei Python-Versionen. |
| `just build` | `bash scripts/development/build.sh` | Wheel und Sdist mit Python 3.12 bauen. |
| `just validate-packages` | `bash scripts/development/validate-packages.sh` | Twine aus `.venv-310` und Paketmatrix mit 56 Prüfungen. |
| `just` | `just --list` | Verfügbare Rezepte anzeigen. |
| `just packages` | `bash scripts/development/build.sh && bash scripts/development/validate-packages.sh` | Pakete bauen und prüfen. |
| `just check-all` | `bash scripts/development/validate.sh && bash scripts/development/build.sh && bash scripts/development/validate-packages.sh` | Vollständige Validierung; Abbruch bei Fehler. |

| Befehl | Verantwortung |
| --- | --- |
| `source scripts/development/activate.sh 310` | Python-3.10-Umgebung aktivieren (alternativ `311` oder `312`). |
| `source scripts/development/activate.sh` | Standardumgebung mit Python 3.12 aktivieren. |
| `source scripts/development/deactivate.sh` | Aktive Projektumgebung deaktivieren und den vorherigen Suchpfad wiederherstellen. |

>`setup.sh` richtet die Entwicklungsumgebungen, Git-Hooks und `just` als eigenständiges benutzerweites Werkzeug ein.

Für interaktive Arbeit lassen sich Shell-Funktionen laden:

```bash
source scripts/development/shell-integration.sh
setup-venvs
activate-venv 310
deactivate-venv
```

`setup-venvs` startet das Setup als separaten Bash-Prozess. `activate-venv` öffnet ohne Angabe `.venv-312`. `deactivate-venv` beendet die aktive Umgebung.

---
### just

`setup.sh` installiert und prüft `just` 1.60.0 als benutzerweites uv-Werkzeug. `just --list` ist anschließend im Projektstamm auch ohne aktivierte Venv verfügbar. Falls das uv-Werkzeugverzeichnis in `PATH` fehlt, `uv tool update-shell` ausführen und eine neue Shell öffnen.

Die Skripte binden `lib/common.sh` ein.

---

## Abhängigkeiten und Reproduzierbarkeit (uv)

>`pyproject.toml` definiert Laufzeitabhängigkeiten, Entwicklungsgruppen, Werkzeugkonfigurationen und Versionsvorgaben. `uv.lock` enthält die aufgelösten Abhängigkeiten. Bei Änderungen der Abhängigkeiten werden beide Dateien versioniert.

| Befehl | Verantwortung |
| --- | --- |
| `uv --version` | Installierte uv-Version anzeigen. |
| `uv lock` | Lockdatei nach Änderungen der Abhängigkeiten aktualisieren. |
| `uv lock --check` | Übereinstimmung der Lockdatei mit der Projektkonfiguration prüfen. |
| `uv lock --upgrade` | Abhängigkeiten innerhalb der festgelegten Versionsgrenzen aktualisieren. |
| `uv lock --upgrade-package PACKAGE` | Einzelne Abhängigkeit innerhalb ihrer Versionsgrenzen aktualisieren. |
| `uv sync --active --locked` | Zuvor aktivierte Umgebung synchronisieren. Die Lockdatei bleibt unverändert. |
| `uv sync --active --check --locked` | Synchronisationszustand ohne Installation prüfen. |
| `uv pip check` | Konsistenz der installierten Abhängigkeiten prüfen. |
| `uv pip show PACKAGE` | Informationen zu einem installierten Paket anzeigen. |

Bei geänderten Versionsvorgaben die Lockdatei bewusst aktualisieren.

```bash
uv lock
bash scripts/development/sync.sh
```

Exakt festgelegte Paketversionen müssen vor einem Upgrade in der `pyproject.toml` angepasst werden.

---

## Python-Linting und Formatierung (Ruff)

| Befehl | Verantwortung |
| --- | --- |
| `ruff check .` | Python-Code anhand der konfigurierten Linting-Regeln prüfen. |
| `ruff check . --statistics` | Regelverstöße nach Regel zusammenfassen. |
| `ruff check --fix .` | Freigegebene automatische Linting-Korrekturen anwenden. |
| `ruff format --check .` | Python-Formatierung ohne Dateiänderungen prüfen. |
| `ruff format .` | Python-Dateien formatieren. |

Die Ruff-Konfiguration befindet sich in `pyproject.toml`. Unsichere automatische Korrekturen sind deaktiviert. Korrekturen und Formatierungen werden bewusst manuell ausgeführt.

---

## Bash-Formatierung (shfmt)

>shfmt wird über `shfmt-py` in `pyproject.toml` bereitgestellt und mit uv verwaltet. ShellCheck ist als lokale Entwicklungshilfe zu nutzen, unterliegt jedoch keiner verpflichtenden Validierung.
>
> Die Funktion `format_shell()` in `lib/common.sh` legt die Formatierung für Prüfung und Schreibvorgang fest.

| Befehl | Verantwortung |
| --- | --- |
| `shfmt --version` | Installierte Formatter-Version anzeigen. |
| `shellcheck -x scripts/development/*.sh scripts/development/lib/common.sh` | Alle Skripte einschließlich Bibliothek prüfen. |
| `shfmt -d -i 2 -ln bash scripts/development/` | Bash-Formatierung rekursiv prüfen, ohne Dateien zu verändern. |
| `shfmt -w -i 2 -ln bash scripts/development/` | Bash-Skripte rekursiv formatieren. |

`-i 2` Zwei Leerzeichen zur Einrückung, `-ln bash` Bash als Sprachvariante. Die Prüfung ist in `validate.sh` integriert.

---

## Tests und Testabdeckung (pytest)

| Befehl | Verantwortung |
| --- | --- |
| `python -m pytest` | Reguläre Tests mit konfigurierter Testabdeckungsmessung |
| `just tests` | Reguläre Tests |
| `python -m pytest --live -m live` | Ausschließlich Live-Tests  |
| `just live-tests` | Ausschließlich Live-Tests |
| `just all-tests` | Reguläre und Live-Tests |
| `python -m pytest --live` | Reguläre und Live-Tests|
| `python -m pytest tests/test_cli.py` | Einzelne Testdatei |
| `python -m pytest --no-cov` | Tests ohne Messung der Testabdeckung|
| `python -m pytest --cov-report=xml` | XML-Bericht zur Testabdeckung |

---

## Git-Hooks und Commit-Qualität (Pre-Commit)

>Pre-Commit verwaltet Git-Hooks anhand der `.pre-commit-config.yaml`. Hooks werden repositoryweit installiert.

| Befehl | Verantwortung |
| --- | --- |
| `pre-commit install --install-hooks` | Konfigurierte Hook-Typen installieren und deren Umgebungen vorbereiten |
| `pre-commit run --all-files` | Anwendbare Pre-Commit-Prüfungen für alle Dateien|
| `pre-commit run betterleaks --all-files` | Konfigurierten Scanner für Zugangsdaten und andere Secrets |
| `pre-commit run --hook-stage pre-merge-commit --all-files` | Prüfungen vor einem Merge-Commit  |
| `pre-commit run validate --hook-stage pre-push --all-files` | Konfigurierten Pre-Push-Validierungshook manuell |
| `pre-commit run sync --hook-stage post-checkout --all-files` | Synchronisationshook für Checkout |
| `pre-commit run sync --hook-stage post-merge --all-files` | Synchronisationshook für Merge|
| `pre-commit run sync --hook-stage post-rewrite --all-files` | Synchronisationshook für Änderungen der Git-Historie |
| `pre-commit autoupdate` | Versionen externer Hooks aktualisieren  |

### Aufgaben der Hooks

- **pre-commit** grundlegende Dateiprüfungen und Secret-Scanning mit Betterleaks.
- **commit-msg** Prüfung der Commit-Nachrichten nach Conventional Commits durch Commitizen.
- **pre-push** `just validate 310` ausführen.
- **pre-merge-commit** konfigurierte Skriptprüfungen und Secret-Scanning.
- **post-checkout / post-merge / post-rewrite** Synchronisation der Entwicklungsumgebungen.

---

## Paketerstellung und Paketprüfung

| Befehl | Verantwortung |
| --- | --- |
| `bash scripts/development/build.sh` | Mit uv und Setuptools zunächst unter `.build-*/` bauen. Das vorherige `dist/` bleibt bis zum Austausch erhalten. |
| `python -m twine check --strict dist/*.whl dist/*.tar.gz` | Nur die Metadaten beider Pakete prüfen. |
| `bash scripts/development/validate-packages.sh` | Genau ein Wheel und eine Sdist aus `dist/` prüfen. Twine stammt aus `.venv-310`. |

>`build.sh` baut mit Python 3.12 in `.build-*/`. Aktualisiert bestehende build automatisch und versucht bei Fehlschlag einen Rollback auszuführen.
>
>`validate-packages.sh` prüft Wheel und Sdist in einer eigenen Umgebung unter `/tmp/`. Die Installation verwendet das gebaute Paket und die Runtime dependencies aus `uv.lock`.
> 
> `validate-packages.sh` erzwingt ausführung ohne Root-Rechte.

Intern läuft:

1. Umgebung mit `uv venv` erstellen.
2. Wheel bzw. Sdist mit `uv pip install` installieren.
3. Abhängigkeiten mit `uv pip check` prüfen.
4. `triage --help`
5. `linux-security-triage --help`
6. `python -m linux_security_triage --help`
7. `triage --config`
8. `triage --network --output raw-txt`
9. `triage --network --output json`

---


### Validierung, Exitcodes und logs


| Code | Bedeutung |
| --- | --- |
| `0` | Erfolgreich |
| `1` | Fehler bei Ausführung, Prüfung oder Bereinigung. |
| `2` | Ungültiger Aufruf oder fehlende Voraussetzung |
| `129`, `130`, `143` | Abbruch durch HUP, INT bzw. TERM |

>`validate.sh` speichert je ausgewählter Python-Version ausschließlich fehlgeschlagene Prüfungen unter beispielsweise`validation/python-310/`, `validate-packages.sh` nutzt `validation/packages/`.
> 
> Beide Validierungsskripte entfernen beim Start ihre alten Protokolle.
>Nach einem erfolgreichen Lauf entfernen die Skripte ihre Verzeichnisse.
> 
> Sobald `validation/` leer ist, wird der Ordner ebenfalls entfernt

---

<div align="center">

[![⬆ Nach Oben](https://img.shields.io/badge/⬆_Nach_Oben-24292f?style=for-the-badge)](#entwicklungsinfrastruktur)

</div>



<div align="center">

# Development infrastructure

---

This documentation describes the development commands for Linux Security Triage.

[![Development environment](https://img.shields.io/badge/Development_environment-24292f?style=for-the-badge)](#development-environment)
[![Dependencies](https://img.shields.io/badge/Dependencies-24292f?style=for-the-badge)](#dependencies-and-reproducibility-uv)
[![Ruff](https://img.shields.io/badge/Ruff-24292f?style=for-the-badge)](#python-linting-and-formatting-ruff)
[![shfmt](https://img.shields.io/badge/shfmt-24292f?style=for-the-badge)](#bash-formatting-shfmt)
[![Tests](https://img.shields.io/badge/Tests-24292f?style=for-the-badge)](#tests-and-test-coverage-pytest)
[![Git hooks](https://img.shields.io/badge/Git_hooks-24292f?style=for-the-badge)](#git-hooks-and-commit-quality-pre-commit)
[![Packaging](https://img.shields.io/badge/Packaging-24292f?style=for-the-badge)](#package-building-and-package-checks)
[![Validation](https://img.shields.io/badge/Validation-24292f?style=for-the-badge)](#validation-exit-codes-and-logs)

</div>


---

## Development environment

>[!NOTE]
> Examples start in the project root. Use the full script path from other directories.
>
> `init_requirements.sh`, `shell-integration.sh`, `activate.sh` and `deactivate.sh` must be executed with `source`.
>
> `shell-integration.sh` provides functions for activating and deactivating specific virtual environments.

---
### Requirements

> Linux with Git, `curl`, `apt` on Debian and Ubuntu or `dnf` on Rocky.

```bash
source scripts/development/init_requirements.sh
setup-venv
```
The script installs uv and adds its installation directory to PATH. It checks the three supported Python versions, installs any missing versions, and sources shell-integration.sh in the current shell.

> Build, validation, package checks and setup require standard system tools from util-linux and GNU Coreutils.
>
> Internet access to package indexes and hook repositories is also required.

| Just | Direct command | Environment |
| --- | --- | --- |
| `just setup` | `bash scripts/development/setup.sh` | Set up all three development environments. |
| `just setup 310` | `bash scripts/development/setup.sh 310` | Set up Python 3.10 only. 311 and 312 are also valid. |
| `just sync` | `bash scripts/development/sync.sh` | Synchronize all three environments with `uv.lock`. |
| `just validate` | `bash scripts/development/validate.sh` | Validate Python 3.10, 3.11 and 3.12 in sequence. |
| `just validate 311` | `bash scripts/development/validate.sh 311` | Python 3.11. |
| `just validate 312` | `bash scripts/development/validate.sh 312` | Python 3.12. |
| `just format` | `bash scripts/development/format.sh` | Ruff and shfmt from `.venv-310`. |
| `just format 312` | `bash scripts/development/format.sh 312` | Ruff and shfmt from `.venv-312`. 311 is also valid. |
| `just versions` | `bash scripts/development/pip-versions.sh` | Installed packages in `.venv-310` and available versions for all three Python versions. |
| `just build` | `bash scripts/development/build.sh` | Build a wheel and sdist using Python 3.12. |
| `just validate-packages` | `bash scripts/development/validate-packages.sh` | Twine from `.venv-310` and the 56-check package matrix. |
| `just` | `just --list` | List available recipes. |
| `just packages` | `bash scripts/development/build.sh && bash scripts/development/validate-packages.sh` | Build and validate packages. |
| `just check-all` | `bash scripts/development/validate.sh && bash scripts/development/build.sh && bash scripts/development/validate-packages.sh` | Complete validation; stop on failure. |

| Command | Responsibility |
| --- | --- |
| `source scripts/development/activate.sh 310` | Activate the Python 3.10 environment (alternatively `311` or `312`). |
| `source scripts/development/activate.sh` | Activate the default environment with Python 3.12. |
| `source scripts/development/deactivate.sh` | Deactivate the project environment and restore the previous search path. |

>`setup.sh` sets up the development environments, Git hooks and `just` as a standalone user-level tool.

Shell functions can be loaded for interactive work:

```bash
source scripts/development/shell-integration.sh
setup-venvs
activate-venv 310
deactivate-venv
```

`setup-venvs` runs setup in a separate Bash process. `activate-venv` opens `.venv-312` by default. `deactivate-venv` closes the active environment.

---
### just

`setup.sh` installs and verifies `just` 1.60.0 as a user-level uv tool. `just --list` is then available in the project root without an active virtual environment. If the uv tool directory is missing from `PATH`, run `uv tool update-shell` and open a new shell.

The scripts source `lib/common.sh`.

---

## Dependencies and reproducibility (uv)

>`pyproject.toml` defines runtime dependencies, development groups, tool configurations and version requirements. `uv.lock` contains the resolved dependencies. Both files are version-controlled when dependencies change.

| Command | Responsibility |
| --- | --- |
| `uv --version` | Display the installed uv version. |
| `uv lock` | Update the lockfile after dependency changes. |
| `uv lock --check` | Check whether the lockfile matches the project configuration. |
| `uv lock --upgrade` | Update dependencies within the specified version constraints. |
| `uv lock --upgrade-package PACKAGE` | Update an individual dependency within its version constraints. |
| `uv sync --active --locked` | Synchronize the active environment without changing the lockfile. |
| `uv sync --active --check --locked` | Check the synchronization status without installing anything. |
| `uv pip check` | Check the consistency of installed dependencies. |
| `uv pip show PACKAGE` | Display information about an installed package. |

Update the lockfile explicitly after changing version requirements.

```bash
uv lock
bash scripts/development/sync.sh
```

Exactly pinned package versions must be adjusted in `pyproject.toml` before an upgrade.

---

## Python linting and formatting (Ruff)

| Command | Responsibility |
| --- | --- |
| `ruff check .` | Check Python code against the configured linting rules. |
| `ruff check . --statistics` | Summarize violations by rule. |
| `ruff check --fix .` | Apply permitted automatic linting fixes. |
| `ruff format --check .` | Check Python formatting without modifying files. |
| `ruff format .` | Format Python files. |

The Ruff configuration is located in `pyproject.toml`. Unsafe automatic fixes are disabled. Fixes and formatting are deliberately performed manually.

---

## Bash formatting (shfmt)

>shfmt is provided through `shfmt-py` in `pyproject.toml` and managed with uv. ShellCheck is to be used as a local development aid but is not subject to mandatory validation.
> The `format_shell()` function in `lib/common.sh` defines formatting for both checks and writes.

| Command | Responsibility |
| --- | --- |
| `shfmt --version` | Display the installed formatter version. |
| `shellcheck -x scripts/development/*.sh scripts/development/lib/common.sh` | Check all scripts including the library. |
| `shfmt -d -i 2 -ln bash scripts/development/` | Recursively check Bash formatting without modifying files. |
| `shfmt -w -i 2 -ln bash scripts/development/` | Recursively format Bash scripts. |

`-i 2` Two spaces for indentation, `-ln bash` Bash as the language variant. The check is integrated into `validate.sh`.

---

## Tests and test coverage (pytest)

| Command | Responsibility |
| --- | --- |
| `python -m pytest` | Regular tests with configured coverage measurement |
| `just tests` | Regular tests |
| `python -m pytest --live -m live` | Live tests only |
| `just live-tests` | Live tests only |
| `just all-tests` | Regular and live tests |
| `python -m pytest --live` | Regular and live tests |
| `python -m pytest tests/test_cli.py` | Individual test file |
| `python -m pytest --no-cov` | Tests without coverage measurement |
| `python -m pytest --cov-report=xml` | XML coverage report |

---

## Git hooks and commit quality (Pre-Commit)

>Pre-Commit manages Git hooks based on `.pre-commit-config.yaml`. The hooks are installed repository-wide.

| Command | Responsibility |
| --- | --- |
| `pre-commit install --install-hooks` | Install the configured hook types and prepare their environments. |
| `pre-commit run --all-files` | Run applicable Pre-Commit checks for all files. |
| `pre-commit run betterleaks --all-files` | Run the configured scanner for credentials and other secrets. |
| `pre-commit run --hook-stage pre-merge-commit --all-files` | Run checks for merge commits. |
| `pre-commit run validate --hook-stage pre-push --all-files` | Manually run the configured pre-push validation hook. |
| `pre-commit run sync --hook-stage post-checkout --all-files` | Test the synchronization hook for checkout. |
| `pre-commit run sync --hook-stage post-merge --all-files` | Test the synchronization hook for merge. |
| `pre-commit run sync --hook-stage post-rewrite --all-files` | Test the synchronization hook for changes to Git history. |
| `pre-commit autoupdate` | Update versions of external hooks. |

### Hook responsibilities

- **pre-commit** basic file checks and secret scanning with Betterleaks.
- **commit-msg** check commit messages against Conventional Commits using Commitizen.
- **pre-push** run `just validate 310`.
- **pre-merge-commit** configured script checks and secret scanning.
- **post-checkout / post-merge / post-rewrite** synchronization of development environments.

---

## Package building and package checks

| Command | Responsibility |
| --- | --- |
| `bash scripts/development/build.sh` | Build in `.build-*/` with uv and Setuptools. Keep the existing `dist/` until replacement. |
| `python -m twine check --strict dist/*.whl dist/*.tar.gz` | Check the metadata of both packages only. |
| `bash scripts/development/validate-packages.sh` | Check exactly one wheel and one sdist from `dist/`. Twine comes from `.venv-310`. |

>`build.sh` builds with Python 3.12 in `.build-*/`. It automatically updates the existing build and attempts a rollback on failure.
>
>`validate-packages.sh` checks the wheel and sdist in a separate environment under `/tmp/`. Installation uses the built package and runtime dependencies from `uv.lock`.
>
> `validate-packages.sh` enforces execution without root privileges.

Internally, the following steps are performed:

1. Create an environment with `uv venv`.
2. Install the wheel or sdist with `uv pip install`.
3. Check dependencies with `uv pip check`.
4. `triage --help`
5. `linux-security-triage --help`
6. `python -m linux_security_triage --help`
7. `triage --config`
8. `triage --network --output raw-txt`
9. `triage --network --output json`

---


### Validation, exit codes and logs

| Code | Meaning |
| --- | --- |
| `0` | Successful |
| `1` | Execution, validation or cleanup failed. |
| `2` | Invalid arguments or missing prerequisite |
| `129`, `130`, `143` | Termination by HUP, INT or TERM, respectively |

>`validate.sh` stores only failed checks for each selected Python version under, for example, `validation/python-310/`. `validate-packages.sh` uses `validation/packages/`.
>
> Both validation scripts remove their old logs at startup.
> After a successful run, the scripts remove their directories.
>
> Once `validation/` is empty, the directory is also removed.

---

<div align="center">

[![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#entwicklungsinfrastruktur)

</div>
