<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

# ADR-0011 – Reproduzierbare Entwicklungsumgebungen

**Status:** Accepted

## Kontext

Inkonsistente Abhängigkeiten und manuelle Einrichtung erschweren reproduzierbare Entwicklung.

## Entscheidung

Projektmetadaten, Abhängigkeiten und Werkzeugkonfigurationen werden möglichst zentral verwaltet. Laufzeit- und Entwicklungsabhängigkeiten bleiben getrennt; Entwicklungsabhängigkeiten werden nach Zweck gruppiert. Innerhalb einer Entwicklungs- oder Testumgebung wird je unterstützter Python-Version eine separate virtuelle Python-Umgebung bereitgestellt. Ein gemeinsames versioniertes Lockfile bestimmt die Abhängigkeitsauflösung. Änderungen erfolgen kontrolliert; Einrichtung, Synchronisierung und Validierung werden automatisiert. Die Übereinstimmung mit dem Lockfile wird regelmäßig geprüft.

## Konsequenzen

Mehrere Interpreter können auf demselben Betriebssystem unabhängig getestet werden; separate VMs pro Interpreter sind nicht erforderlich. Änderungen werden in allen betroffenen Umgebungen geprüft. Werkzeuge wie uv und konkrete Skripte bleiben in der Entwicklungsdokumentation beschrieben.

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md)
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_oben-24292f?style=for-the-badge)](#top)

</div>

---

<a id="english"></a>

# ADR-0011 – Reproducible development environments

**Status:** Accepted

## Context

Inconsistent dependencies and manual setup hinder reproducible development.

## Decision

Project metadata, dependencies and tool configuration are managed centrally where possible. Runtime and development dependencies remain separate; development dependencies are grouped by purpose. Within a development or test environment, each supported Python version receives a separate virtual Python environment. A shared version-controlled lockfile determines dependency resolution. Changes are controlled; setup, synchronization and validation are automated. Consistency with the lockfile is checked regularly.

## Consequences

Multiple interpreters can be tested independently on the same operating system; separate VMs per interpreter are not required. Changes are checked in all affected environments. Tools such as uv and specific scripts remain documented in the development documentation.

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md)
[![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>
