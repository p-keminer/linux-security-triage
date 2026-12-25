<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

# ADR-0015 – Testabdeckung als Qualitätsanforderung

**Status:** Accepted

## Kontext

Testabdeckung misst ausgeführte Codepfade, nicht deren fachliche Korrektheit.

## Entscheidung

Zeilen- und insbesondere Zweigabdeckung werden berücksichtigt. Eine zentral definierte Mindestabdeckung wird automatisiert geprüft; Unterschreitung lässt die Validierung fehlschlagen. Tests prüfen nachvollziehbare Anforderungen, relevante Pfade und realistische Fehlerzustände statt künstlicher Abdeckungssteigerung. Ausschlüsse müssen technisch begründet sein. Sicherheitskritische Pfade erhalten unabhängig von der Gesamtabdeckung besondere Aufmerksamkeit.

## Konsequenzen

Neue Funktionen und behobene Fehler werden geeignet abgesichert. Der Grenzwert darf nicht allein zur Umgehung fehlgeschlagener Prüfungen gesenkt werden. Hohe Abdeckung ersetzt weder Codeprüfung noch Live-Tests. Konkrete Grenzwerte und Messwerkzeuge bleiben in der Projektkonfiguration.

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md)
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_oben-24292f?style=for-the-badge)](#top)

</div>

---

<a id="english"></a>

# ADR-0015 – Test coverage and quality requirements

**Status:** Accepted

## Context

Coverage measures executed code paths, not their functional correctness.

## Decision

Line coverage and especially branch coverage are considered. A centrally defined minimum is checked automatically; falling below it fails validation. Tests verify understandable requirements, relevant paths and realistic error conditions rather than artificially increasing coverage. Exclusions require technical justification. Security-critical paths receive particular attention regardless of overall coverage.

## Consequences

New features and fixed defects are covered by appropriate tests. The threshold must not be lowered solely to bypass failed checks. High coverage replaces neither code review nor live tests. Specific thresholds and measurement tools remain in project configuration.

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md)
[![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>
