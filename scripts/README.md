<a id="top"></a>

<div align="center">

[![Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)



---

</div>

<a id="deutsch"></a>

<div align="center">



# Entwicklungsinfrastruktur

---

Diese Dokumentation beschreibt die Entwicklungsbefehle für Linux Security Triage.

[![Entwicklungsumgebung](https://img.shields.io/badge/Entwicklungsumgebung-24292f?style=for-the-badge)](#entwicklungsumgebung)
[![Abhängigkeiten](https://img.shields.io/badge/Abhängigkeiten-24292f?style=for-the-badge)](#abhaengigkeiten)
[![Ruff](https://img.shields.io/badge/Ruff-24292f?style=for-the-badge)](#ruff)
[![shfmt](https://img.shields.io/badge/shfmt-24292f?style=for-the-badge)](#shfmt)
[![Tests](https://img.shields.io/badge/Tests-24292f?style=for-the-badge)](#tests)
[![Git-Hooks](https://img.shields.io/badge/Git--Hooks-24292f?style=for-the-badge)](#git-hooks)
[![Paketerstellung](https://img.shields.io/badge/Paketerstellung-24292f?style=for-the-badge)](#paketerstellung)
[![Validierung](https://img.shields.io/badge/Validierung-24292f?style=for-the-badge)](#validierung)

</div>



---


<a id="entwicklungsumgebung"></a>

## Entwicklungsumgebung

>[!IMPORTANT]
> Die Befehle werden aus dem Projektstammverzeichnis ausgeführt.
> 

| Befehl | Verantwortung |
| --- | --- |
| `bash scripts/development/setup.sh` | Alle drei virtuellen Umgebungen einrichten und Git-Hooks installieren. |
| `bash scripts/development/setup.sh 310` | Eine einzelne Umgebung einrichten (alternativ `311` oder `312`). |
| `source scripts/development/activate.sh 310` | Python-3.10-Umgebung aktivieren (alternativ `311` oder `312`). |
| `source scripts/development/activate.sh` | Standardumgebung mit Python 3.12 aktivieren. |
| `source scripts/development/deactivate.sh` | Umgebung deaktivieren und projektspezifische Shell-Variablen und Funktionen bereinigen. |
| `bash scripts/development/sync.sh` | Alle Umgebungen anhand der Lockdatei synchronisieren und fehlende Umgebungen erstellen. |
| `bash scripts/development/validate.sh` | Zentrale Validierung in der aktiven Umgebung durchführen. |
| `bash scripts/development/format.sh` | Zentrale Formatierung über Ruff und shfmt. |
| `bash scripts/development/pip-versions.sh` | Verfügbare Paketversionen für die unterstützten Python-Versionen sowie installierte Versionen der aktiven Umgebung prüfen. |
`lib/common.sh` stellt gemeinsam genutzte Funktionen bereit und wird nicht eigenständig ausgeführt.

---

<a id="abhaengigkeiten"></a>

## Abhängigkeiten und Reproduzierbarkeit (uv)

>`pyproject.toml` definiert Laufzeitabhängigkeiten, Entwicklungsgruppen, Werkzeugkonfigurationen und Versionsvorgaben. `uv.lock` enthält die aufgelösten Abhängigkeiten. Bei Änderungen der Abhängigkeiten werden beide Dateien versioniert.

| Befehl | Verantwortung |
| --- | --- |
| `uv --version` | Installierte uv-Version anzeigen. |
| `uv lock` | Lockdatei nach Änderungen der Abhängigkeiten aktualisieren. |
| `uv lock --check` | Übereinstimmung der Lockdatei mit der Projektkonfiguration prüfen. |
| `uv lock --upgrade` | Abhängigkeiten innerhalb der festgelegten Versionsgrenzen aktualisieren. |
| `uv lock --upgrade-package PACKAGE` | Einzelne Abhängigkeit innerhalb ihrer Versionsgrenzen aktualisieren. |
| `uv sync --locked` | Konfigurierte Projektumgebung synchronisieren, ohne die Lockdatei zu ändern. Zuvor das Aktivierungsskript verwenden. |
| `uv sync --check --locked` | Synchronisationszustand ohne Installation prüfen. |
| `uv pip check` | Konsistenz der installierten Abhängigkeiten prüfen. |
| `uv pip show PACKAGE` | Informationen zu einem installierten Paket anzeigen. |

Nach Änderungen der Versionsvorgaben:

```bash
uv lock
bash scripts/development/sync.sh
```

Exakt festgelegte Paketversionen müssen vor einem Upgrade in der `pyproject.toml` angepasst werden.

---

<a id="ruff"></a>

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

<a id="shfmt"></a>

## Bash-Formatierung (shfmt)

>shfmt wird über `shfmt-py` in `pyproject.toml` bereitgestellt und mit uv verwaltet. ShellCheck ist als lokale Entwicklungshilfe zu nutzen, unterliegt jedoch keiner verpflichtenden Validierung.
> 
> Formatierugregeln werden zentral in `lib/common.sh` über `SHFMT_ARGS` verwaltet

| Befehl | Verantwortung |
| --- | --- |
| `shfmt --version` | Installierte Formatter-Version anzeigen. |
| `shfmt -d -i 2 -ln bash scripts/development/` | Bash-Formatierung rekursiv prüfen, ohne Dateien zu verändern. |
| `shfmt -w -i 2 -ln bash scripts/development/` | Bash-Skripte rekursiv formatieren. |

`-i 2` Zwei Leerzeichen zur Einrückung, `-ln bash` Bash als Sprachvariante. Die Prüfung ist in `validate.sh` integriert.

---

<a id="tests"></a>

## Tests und Testabdeckung (pytest)

| Befehl | Verantwortung |
| --- | --- |
| `python -m pytest` | Standardtests mit konfigurierter Testabdeckungsmessung ausführen. |
| `python -m pytest --live` | Tests mit aktivierten Live-Tests ausführen. |
| `python -m pytest tests/test_cli.py` | Einzelne Testdatei ausführen. |
| `python -m pytest -k EXPRESSION` | Tests anhand eines Namensausdrucks auswählen. |
| `python -m pytest --no-cov` | Tests ohne Messung der Testabdeckung ausführen. |
| `python -m pytest --cov-report=xml` | XML-Bericht zur Testabdeckung erzeugen. |

Testabdeckung wird in `pyproject.toml` konfiguriert: Branch Coverage, Mindestabdeckung 90 %. HTML-Bericht unter `coverage/html/`, bei Anforderung XML-Bericht unter `coverage/xml/coverage.xml`.
`--no-cov` dient der gezielten Fehlersuche.

---

<a id="git-hooks"></a>

## Git-Hooks und Commit-Qualität (Pre-Commit)

>Pre-Commit verwaltet Git-Hooks anhand der `.pre-commit-config.yaml`. Die Hooks werden repositoryweit installiert.

| Befehl | Verantwortung |
| --- | --- |
| `pre-commit install --install-hooks` | Konfigurierte Hook-Typen installieren und deren Umgebungen vorbereiten. |
| `pre-commit run --all-files` | Anwendbare Pre-Commit-Prüfungen für alle Dateien ausführen. |
| `pre-commit run betterleaks --all-files` | Konfigurierten Scanner für Zugangsdaten und andere Geheimnisse ausführen. |
| `pre-commit run validate --hook-stage pre-push --all-files` | Konfigurierten Pre-Push-Validierungshook manuell ausführen. |
| `pre-commit run sync --hook-stage post-checkout` | Synchronisationshook für Checkout testen. |
| `pre-commit run sync --hook-stage post-merge` | Synchronisationshook für Merge testen. |
| `pre-commit run sync --hook-stage post-rewrite` | Synchronisationshook für Änderungen der Git-Historie testen. |
| `pre-commit autoupdate` | Versionen externer Hooks aktualisieren; Änderungen vor dem Commit prüfen. |

Verantwortlichkeiten der Hooks:

- **pre-commit:** grundlegende Dateiprüfungen und Secret-Scanning mit Betterleaks.
- **pre-merge-commit:** konfigurierte Skriptprüfungen und Secret-Scanning.
- **commit-msg:** Prüfung der Commit-Nachrichten nach Conventional Commits durch Commitizen.
- **pre-push:** zentrale Validierung mit Python 3.10.
- **post-checkout / post-merge / post-rewrite:** Synchronisation der Entwicklungsumgebungen.

---

<a id="paketerstellung"></a>

## Paketerstellung und Paketprüfung

| Befehl | Verantwortung |
| --- | --- |
| `python -m build` | Quelldistribution und Wheel unter `dist/` erstellen. |
| `python -m twine check dist/*` | Metadaten der Distributionen vor Veröffentlichung prüfen. |

Setuptools dient als Build-Backend. Die Veröffentlichung ist bewusst kein Bestandteil der lokalen Validierung.

---

<a id="validierung"></a>

## Validierung und regulärer Entwicklungsablauf

1. Gewünschte Entwicklungsumgebung aktivieren.
2. Änderungen implementieren und gezielte Tests ausführen.
3. Bei Bedarf Linting-Korrekturen und Formatierungen manuell anwenden.
4. `bash scripts/development/validate.sh` ausführen.
5. Änderungen stagen, nach Conventional Commits committen und pushen.

Die Validierung prüft die Konsistenz der Abhängigkeiten, die Synchronisation mit der Lockdatei, Ruff-Linting, Ruff-Formatierung, shfmt-Formatierung, reguläre Tests und Live-Tests. Fehlgeschlagene Prüfungen hinterlassen Berichte unter `validation/`.

Berichte zur Testabdeckung werden separat gespeichert.

---

<div align="center">

[![⬆ Nach Oben](https://img.shields.io/badge/⬆_Nach_Oben-24292f?style=for-the-badge)](#top)

</div>

---

<a id="english"></a>

<div align="center">

# Development infrastructure

---

This documentation describes the development commands for Linux Security Triage.

[![Development environment](https://img.shields.io/badge/Development_environment-24292f?style=for-the-badge)](#en-development-environment)
[![Dependencies](https://img.shields.io/badge/Dependencies-24292f?style=for-the-badge)](#en-dependencies)
[![Ruff](https://img.shields.io/badge/Ruff-24292f?style=for-the-badge)](#en-ruff)
[![shfmt](https://img.shields.io/badge/shfmt-24292f?style=for-the-badge)](#en-shfmt)
[![Tests](https://img.shields.io/badge/Tests-24292f?style=for-the-badge)](#en-tests)
[![Git hooks](https://img.shields.io/badge/Git_hooks-24292f?style=for-the-badge)](#en-git-hooks)
[![Packaging](https://img.shields.io/badge/Packaging-24292f?style=for-the-badge)](#en-packaging)
[![Validation](https://img.shields.io/badge/Validation-24292f?style=for-the-badge)](#en-validation)

</div>


---

<a id="en-development-environment"></a>

## Development environment

>[!IMPORTANT]
> The commands are executed from the project root directory.
>

| Command | Responsibility |
| --- | --- |
| `bash scripts/development/setup.sh` | Set up all three virtual environments and install Git hooks. |
| `bash scripts/development/setup.sh 310` | Set up a single environment (alternatively `311` or `312`). |
| `source scripts/development/activate.sh 310` | Activate the Python 3.10 environment (alternatively `311` or `312`). |
| `source scripts/development/activate.sh` | Activate the default environment with Python 3.12. |
| `source scripts/development/deactivate.sh` | Deactivate the environment and clean up project-specific shell variables and functions. |
| `bash scripts/development/sync.sh` | Synchronize all environments using the lockfile and create missing environments. |
| `bash scripts/development/validate.sh` | Perform central validation in the active environment. |
| `bash scripts/development/format.sh` | Central formatting using Ruff and shfmt. |
| `bash scripts/development/pip-versions.sh` | Check available package versions for the supported Python versions and installed versions in the active environment. |
`lib/common.sh` provides shared functions and is not executed independently.

---

<a id="en-dependencies"></a>

## Dependencies and reproducibility (uv)

>`pyproject.toml` defines runtime dependencies, development groups, tool configurations and version requirements. `uv.lock` contains the resolved dependencies. Both files are version-controlled when dependencies change.

| Command | Responsibility |
| --- | --- |
| `uv --version` | Display the installed uv version. |
| `uv lock` | Update the lockfile after dependency changes. |
| `uv lock --check` | Check whether the lockfile matches the project configuration. |
| `uv lock --upgrade` | Update dependencies within the specified version constraints. |
| `uv lock --upgrade-package PACKAGE` | Update an individual dependency within its version constraints. |
| `uv sync --locked` | Synchronize the configured project environment without changing the lockfile. Use the activation script beforehand. |
| `uv sync --check --locked` | Check the synchronization status without installing anything. |
| `uv pip check` | Check the consistency of installed dependencies. |
| `uv pip show PACKAGE` | Display information about an installed package. |

After changes to the version requirements:

```bash
uv lock
bash scripts/development/sync.sh
```

Exactly pinned package versions must be adjusted in `pyproject.toml` before an upgrade.

---

<a id="en-ruff"></a>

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

<a id="en-shfmt"></a>

## Bash formatting (shfmt)

>shfmt is provided through `shfmt-py` in `pyproject.toml` and managed with uv. ShellCheck is to be used as a local development aid but is not subject to mandatory validation.
> Formatting rules are managed centrally in lib/common.sh via SHFMT_ARGS.

| Command | Responsibility |
| --- | --- |
| `shfmt --version` | Display the installed formatter version. |
| `shfmt -d -i 2 -ln bash scripts/development/` | Recursively check Bash formatting without modifying files. |
| `shfmt -w -i 2 -ln bash scripts/development/` | Recursively format Bash scripts. |

`-i 2` Two spaces for indentation, `-ln bash` Bash as the language variant. The check is integrated into `validate.sh`.

---

<a id="en-tests"></a>

## Tests and test coverage (pytest)

| Command | Responsibility |
| --- | --- |
| `python -m pytest` | Run standard tests with the configured test coverage measurement. |
| `python -m pytest --live` | Run tests with live tests enabled. |
| `python -m pytest tests/test_cli.py` | Run an individual test file. |
| `python -m pytest -k EXPRESSION` | Select tests using a name expression. |
| `python -m pytest --no-cov` | Run tests without measuring test coverage. |
| `python -m pytest --cov-report=xml` | Generate an XML test coverage report. |

Test coverage is configured in `pyproject.toml`: branch coverage, minimum coverage 90%. HTML report at `coverage/html/`, XML report at `coverage/xml/coverage.xml` when requested.
`--no-cov` is used for targeted troubleshooting.

---

<a id="en-git-hooks"></a>

## Git hooks and commit quality (Pre-Commit)

>Pre-Commit manages Git hooks based on `.pre-commit-config.yaml`. The hooks are installed repository-wide.

| Command | Responsibility |
| --- | --- |
| `pre-commit install --install-hooks` | Install the configured hook types and prepare their environments. |
| `pre-commit run --all-files` | Run applicable Pre-Commit checks for all files. |
| `pre-commit run betterleaks --all-files` | Run the configured scanner for credentials and other secrets. |
| `pre-commit run validate --hook-stage pre-push --all-files` | Manually run the configured pre-push validation hook. |
| `pre-commit run sync --hook-stage post-checkout` | Test the synchronization hook for checkout. |
| `pre-commit run sync --hook-stage post-merge` | Test the synchronization hook for merge. |
| `pre-commit run sync --hook-stage post-rewrite` | Test the synchronization hook for changes to Git history. |
| `pre-commit autoupdate` | Update versions of external hooks; review changes before committing. |

Responsibilities of the hooks:

- **pre-commit:** basic file checks and secret scanning with Betterleaks.
- **pre-merge-commit:** configured script checks and secret scanning.
- **commit-msg:** check commit messages against Conventional Commits using Commitizen.
- **pre-push:** central validation with Python 3.10.
- **post-checkout / post-merge / post-rewrite:** synchronization of development environments.

---

<a id="en-packaging"></a>

## Package building and package checks

| Command | Responsibility |
| --- | --- |
| `python -m build` | Create a source distribution and wheel in `dist/`. |
| `python -m twine check dist/*` | Check distribution metadata before publication. |

Setuptools serves as the build backend. Publication is deliberately not part of local validation.

---

<a id="en-validation"></a>

## Validation and regular development workflow

1. Activate the desired development environment.
2. Implement changes and run targeted tests.
3. Manually apply linting fixes and formatting as needed.
4. Run `bash scripts/development/validate.sh`.
5. Stage changes, commit according to Conventional Commits and push.

Validation checks dependency consistency, synchronization with the lockfile, Ruff linting, Ruff formatting, shfmt formatting, regular tests and live tests. Failed checks leave reports in `validation/`.

Test coverage reports are stored separately.

---

<div align="center">

[![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>
