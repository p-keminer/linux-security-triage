<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

# ADR-0001 – Lokale und unabhängige Architektur

**Status:** Accepted

## Kontext

Sicherheitsdaten erfordern kontrollierte Verarbeitung, Datenschutz und reproduzierbare Ergebnisse.

## Entscheidung

Die Anwendung arbeitet eigenständig und standardmäßig lokal. Ihre Kernfunktionen und Analysen benötigen weder KI noch LLMs, MCP oder externe Dienste. Externe Kommunikation und aktive Eingriffe erfordern ausdrückliche Zustimmung. Spezialisierte Werkzeuge können optional integriert werden; externe KI-Agenten dürfen die Anwendung nutzen, sind aber kein Bestandteil ihrer Laufzeitarchitektur.

## Konsequenzen

Die Kernverarbeitung bleibt deterministisch, kontrollierbar und unabhängig von externen API-Kosten oder Dienstverfügbarkeit.

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md)
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_oben-24292f?style=for-the-badge)](#top)

</div>

---

<a id="english"></a>

# ADR-0001 – Local-first and independent architecture

**Status:** Accepted

## Context

Security data requires controlled processing, privacy and reproducible results.

## Decision

The application operates independently and locally by default. Its core functions and analyses require neither AI nor LLMs, MCP or external services. External communication and active interventions require explicit approval. Specialized tools may be integrated optionally; external AI agents may use the application but are not part of its runtime architecture.

## Consequences

Core processing remains deterministic, controllable and independent of external API costs or service availability.

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md)
[![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>
