<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

# ADR-0007 – Zentrale Status- und Exitcode-Auswertung

**Status:** Accepted

## Kontext

Interne Verarbeitungsergebnisse benötigen eine konsistente Schnittstelle für Betriebssystem und Automatisierung.

## Entscheidung

Verarbeitungskomponenten verwenden eigene, ihrem Verantwortungsbereich entsprechende Statusmodelle, beispielsweise CommandStatus oder ParsingStatus. Die Anwendung wertet diese zentral aus und überführt sie in eine bewusst kompakte, konsistente Exitcode-Schnittstelle, beispielsweise für Erfolg, Teilerfolg oder Fehler.

## Konsequenzen

Neue interne Statuswerte erfordern nicht zwangsläufig neue Exitcodes. Die vollständigen Modelle und numerischen Zuordnungen werden in [der Architekturdokumentation](../architecture/status-exit-codes.md) gepflegt.

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md)
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_oben-24292f?style=for-the-badge)](#top)

</div>

---

<a id="english"></a>

# ADR-0007 – Centralized status and exit code evaluation

**Status:** Accepted

## Context

Internal processing results require a consistent interface for the operating system and automation.

## Decision

Processing components use status models appropriate to their responsibilities, such as CommandStatus or ParsingStatus. The application evaluates these centrally and maps them to a deliberately compact, consistent exit code interface, for example for success, partial success or failure.

## Consequences

New internal statuses do not necessarily require new exit codes. Complete models and numeric mappings are maintained in the [architecture documentation](../architecture/status-exit-codes.md).

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md)
[![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>
