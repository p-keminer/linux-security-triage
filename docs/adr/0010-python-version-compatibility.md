<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

# ADR-0010 – Python-Versionskompatibilität

**Status:** Accepted

## Kontext

Unterschiedliche Linux-Systeme stellen unterschiedliche Interpreter-Versionen bereit.

## Entscheidung

Mehrere Python-Versionen werden unterstützt. Die minimale unterstützte Version bestimmt zulässige Sprachkonstrukte und Laufzeitfunktionen. Abhängigkeiten müssen mit allen offiziell unterstützten Versionen kompatibel sein. Versionsabhängige Unterschiede werden bei tatsächlichem Bedarf gezielt behandelt. Jede offiziell unterstützte Version wird separat getestet.

## Konsequenzen

Erfolgreiche Paketinstallation allein begründet keine Unterstützung. Konkrete Versionen werden in Projektkonfiguration, Kompatibilitätsmatrix und Entwicklungsdokumentation gepflegt.

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md)
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_oben-24292f?style=for-the-badge)](#top)

</div>

---

<a id="english"></a>

# ADR-0010 – Python version compatibility

**Status:** Accepted

## Context

Different Linux systems provide different interpreter versions.

## Decision

Multiple Python versions are supported. The minimum supported version determines permissible language constructs and runtime features. Dependencies must be compatible with all officially supported versions. Version-specific differences are handled selectively when needed. Each officially supported version is tested separately.

## Consequences

Successful package installation alone does not establish support. Specific versions are maintained in project configuration, the compatibility matrix and development documentation.

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md)
[![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>
