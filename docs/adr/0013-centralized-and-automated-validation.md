<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

# ADR-0013 – Zentrale und automatisierte Projektvalidierung

**Status:** Accepted

## Kontext

Mehrfach implementierte Prüfungslogik kann zu widersprüchlichen Ergebnissen führen.

## Entscheidung

Die Projektvalidierung ist zentral und unabhängig von Git-Hooks ausführbar. Prüfungsregeln werden möglichst zentral definiert; Validierung und automatische Codeänderungen bleiben getrennt. Unabhängige Prüfungen werden möglichst vollständig ausgeführt, auch bei einzelnen Fehlern. Fehlgeschlagene Prüfungen werden automatisch unter `validation/` dokumentiert. Berichte beziehen sich ausschließlich auf den jeweiligen Prüflauf; veraltete Berichte werden nicht mit aktuellen vermischt. Bei vollständig erfolgreicher Validierung bleiben keine Fehlerberichte zurück. Git-Hooks übernehmen zusätzlich ereignisspezifische Aufgaben. Lokale Validierung und CI verwenden möglichst dieselben Regeln; begründete CI-spezifische Prüfungen sind zulässig.

## Konsequenzen

Neue Prüfungen werden nach Zweck zugeordnet. Konkrete Werkzeuge und Ausführungszeitpunkte bleiben in der Entwicklungsdokumentation.

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md)
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_oben-24292f?style=for-the-badge)](#top)

</div>

---

<a id="english"></a>

# ADR-0013 – Centralized and automated validation

**Status:** Accepted

## Context

Duplicated validation logic can lead to inconsistent results.

## Decision

Project validation is centralized and executable independently of Git hooks. Rules are defined centrally where possible; validation and automated code changes remain separate. Independent checks run as completely as possible even when individual checks fail. Failed checks are automatically documented under `validation/`. Reports relate exclusively to the current validation run; stale reports are not mixed with current ones. No failure reports remain after fully successful validation. Git hooks additionally perform event-specific tasks. Local validation and CI share rules where possible; justified CI-specific checks are permitted.

## Consequences

New checks are assigned according to purpose. Specific tools and execution times remain in the development documentation.

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md)
[![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>
