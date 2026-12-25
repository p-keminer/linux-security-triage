<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

# ADR-0012 – Gezielter Einsatz statischer Analysewerkzeuge

**Status:** Accepted

## Kontext

Statische Analyse bietet Nutzen, besitzt aber methodische Grenzen.

## Entscheidung

Werkzeuge und Regeln werden anhand ihres tatsächlichen Nutzens ausgewählt. Statische Analyse ersetzt weder funktionale Tests noch menschliche Codeprüfung. Verpflichtende statische Typprüfung ist nicht vorgesehen; Typannotationen beschreiben dennoch Schnittstellen und verbessern Verständlichkeit. Korrekter nachvollziehbarer Code wird nicht allein zur Zufriedenstellung eines Werkzeugs umgestaltet. Automatische Korrekturen werden kontrolliert zugelassen. Redundante Werkzeuge werden vermieden; lokale Werkzeuge müssen nicht verpflichtend validiert werden.

## Konsequenzen

Warnungen werden fachlich bewertet. Beispiele sind Ruff als Pflichtprüfung, ShellCheck als lokale Unterstützung und der Verzicht auf mypy. Konkrete Regeln bleiben in der Projektkonfiguration.

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md)
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_oben-24292f?style=for-the-badge)](#top)

</div>

---

<a id="english"></a>

# ADR-0012 – Selective static analysis

**Status:** Accepted

## Context

Static analysis is useful but has methodological limitations.

## Decision

Tools and rules are selected according to their actual benefit. Static analysis replaces neither functional tests nor human code review. Mandatory static type checking is not planned; type annotations still describe interfaces and improve clarity. Correct, understandable code is not redesigned solely to satisfy a tool. Automated fixes are allowed in a controlled manner. Redundant tools are avoided; local tools need not be mandatory validation checks.

## Consequences

Warnings are assessed on their merits. Examples include Ruff as a mandatory check, ShellCheck as local assistance and the omission of mypy. Specific rules remain in project configuration.

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md)
[![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>
