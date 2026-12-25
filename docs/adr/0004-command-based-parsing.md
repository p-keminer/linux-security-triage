<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

# ADR-0004 – Befehlsbasierte Datenaufbereitung

**Status:** Accepted

## Kontext

Die Interpretation von Befehlsausgaben soll nicht von Erfassungsprofilen abhängig sein.

## Entscheidung

Die Auswahl der Parsing-Methode richtet sich nach dem Befehl und den für das Ausgabeformat relevanten Argumenten. Erfassungsmodi bestimmen den Erfassungsumfang, nicht die Parsing-Implementierung. Argumente, die das Ausgabeformat verändern, müssen bei der Zuordnung berücksichtigt werden.

## Konsequenzen

Parsing-Logik bleibt wiederverwendbar, unabhängig von CLI-Modi und separat testbar.

## Betrachtete Alternativen

Separate Parsing-Implementierungen je Kategorie oder Erfassungsmodus.

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md)
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_oben-24292f?style=for-the-badge)](#top)

</div>

---

<a id="english"></a>

# ADR-0004 – Command-based parsing

**Status:** Accepted

## Context

Interpretation of command output should not depend on collection profiles.

## Decision

Parsing methods are selected according to the command and arguments relevant to its output format. Collection modes determine collection scope, not parsing implementation. Arguments that change the output format must be considered in the mapping.

## Consequences

Parsing logic remains reusable, independent of CLI modes and separately testable.

## Considered alternatives

Separate parsing implementations per category or collection mode.

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md)
[![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>
