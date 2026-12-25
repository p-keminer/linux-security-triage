<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

# ADR-0005 – Kontrollierte KI-gestützte Entwicklung

**Status:** Accepted

## Kontext

KI-Unterstützung soll die Entwicklung beschleunigen, ohne Verständnis oder Kontrolle abzugeben.

## Entscheidung

Architektur, Quellcode, Entscheidungen und Qualitätssicherung verbleiben unter menschlicher Kontrolle. Produktivcode wird grundsätzlich eigenständig entwickelt; KI wird gezielt etwa für Tests, einzelne Parsing-Methoden, Debugging, Entscheidungsdiskussionen, repetitive Aufgaben und Dokumentation eingesetzt. KI-generierte Änderungen werden menschlich geprüft und technisch validiert. Automatisierte Prüfungen ersetzen diese Kontrolle nicht.

## Konsequenzen

Ungeprüfte KI-Änderungen werden nicht übernommen. Verständnis, Wartbarkeit und Entscheidungsverantwortung bleiben erhalten.

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md)
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_oben-24292f?style=for-the-badge)](#top)

</div>

---

<a id="english"></a>

# ADR-0005 – Controlled AI-assisted development

**Status:** Accepted

## Context

AI assistance should accelerate development without relinquishing understanding or control.

## Decision

Architecture, source code, decisions and quality assurance remain under human control. Production code is generally developed independently; AI is used selectively for tasks such as tests, individual parsing methods, debugging, decision discussions, repetitive tasks and documentation. AI-generated changes undergo human review and technical validation. Automated checks do not replace this control.

## Consequences

Unreviewed AI changes are not accepted. Understanding, maintainability and responsibility for decisions are preserved.

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md)
[![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>
