<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

# ADR-0009 – Linux-Plattformunterstützung und Kompatibilität

**Status:** Accepted

## Kontext

Distributionen unterscheiden sich hinsichtlich Systemwerkzeugen, Diensten, Berechtigungen und Ausgabeformaten.

## Entscheidung

Die Anwendung richtet sich an Linux, zunächst insbesondere Debian und Ubuntu. Distributionsabhängige Unterschiede werden bei Erfassung und Parsing berücksichtigt. Fehlende Werkzeuge werden kontrolliert behandelt und führen nicht zwangsläufig zum Abbruch. Weitere Plattformen werden erst nach Implementierung und tatsächlicher Kompatibilitätsprüfung als unterstützt ausgewiesen. WSL2 kann zur Entwicklung und Prüfung dienen, ersetzt jedoch keine vollständigen Linux-Systemtests.

## Konsequenzen

Simulierte Tests allein begründen keine Plattformkompatibilität. Konkrete Distributionen und Versionen werden in einer separat gepflegten Kompatibilitätsmatrix dokumentiert.

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md)
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_oben-24292f?style=for-the-badge)](#top)

</div>

---

<a id="english"></a>

# ADR-0009 – Linux platform support and compatibility

**Status:** Accepted

## Context

Distributions differ in system tools, services, permissions and output formats.

## Decision

The application targets Linux, initially focusing on Debian and Ubuntu. Distribution-specific differences are considered during collection and parsing. Missing tools are handled in a controlled manner and do not necessarily terminate processing. Additional platforms are declared supported only after implementation and actual compatibility testing. WSL2 may be used for development and testing but does not replace full Linux system tests.

## Consequences

Simulated tests alone do not establish platform compatibility. Specific distributions and versions are documented in a separately maintained compatibility matrix.

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md)
[![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>
