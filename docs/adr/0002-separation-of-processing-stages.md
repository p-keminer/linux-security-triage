<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

# ADR-0002 – Trennung der Verarbeitungsstufen

**Status:** Accepted

## Kontext

Erfassung, Aufbereitung, Bewertung und Ausgabe haben unterschiedliche Verantwortlichkeiten.

## Entscheidung

Der Controller orchestriert die Verarbeitung. Der Collector erfasst Daten ohne Bewertung. Der Parser strukturiert und normalisiert Daten ohne Sicherheitsbewertung. Der geplante Analyzer übernimmt Analyse, Korrelation und Risikobewertung auf Grundlage aufbereiteter Daten. Formatter übernehmen Darstellung und Export ohne eigene Analyse. Die Stufen kommunizieren über klar definierte Schnittstellen und gemeinsame Datenmodelle.

## Konsequenzen

Die Stufen bleiben unabhängig testbar, erweiterbar und wiederverwendbar. Die interne Architektur des Analyzers bleibt offen.

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md)
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_oben-24292f?style=for-the-badge)](#top)

</div>

---

<a id="english"></a>

# ADR-0002 – Separation of processing stages

**Status:** Accepted

## Context

Collection, preparation, assessment and output have distinct responsibilities.

## Decision

The controller orchestrates processing. The collector gathers data without assessment. The parser structures and normalizes data without security assessment. The planned analyzer performs analysis, correlation and risk assessment on prepared data. Formatters handle presentation and export without performing analysis. Stages communicate through clearly defined interfaces and shared data models.

## Consequences

Stages remain independently testable, extensible and reusable. The internal architecture of the analyzer remains open.

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md)
[![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>
