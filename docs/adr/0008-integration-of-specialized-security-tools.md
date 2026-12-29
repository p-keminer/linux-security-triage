<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

# ADR-0008 – Integration spezialisierter Sicherheitswerkzeuge

**Status:** Accepted

## Kontext

Spezialisierte Werkzeuge können bestehende Erkennungsfähigkeiten ergänzen; unzuverlässige Integration kann jedoch Fehlalarme erzeugen.

## Entscheidung

Externe Werkzeuge, beispielsweise Betterleaks, werden optional und erst nach eigener vollständiger technischer Kontrolle der Integration, Kompatibilitätsprüfung und zuverlässiger Datenverarbeitung eingebunden. Verhalten, Ausführung, Berechtigungen, externe Kommunikation, Fehlerbehandlung und Ergebnisnormalisierung müssen nachvollziehbar und getestet sein. Externe Befunde werden nicht ungeprüft als bestätigt übernommen. Falschpositive und falschnegative Ergebnisse werden bewertet. Externe Datenübertragung oder Credential-Validierung erfordern ausdrückliche Zustimmung.

## Konsequenzen

Werkzeuge mit nicht zuverlässig interpretierbaren Ergebnissen werden nicht integriert. Aktualisierungen erfordern erneute Kompatibilitätsprüfung. Der eigene Mehrwert liegt in Normalisierung, Korrelation, kontextbezogener Risikobewertung, Baselines, Änderungserkennung und Reporting. Die Kernanwendung bleibt ohne externe Scanner nutzbar.

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md)
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_oben-24292f?style=for-the-badge)](#top)

</div>

---

<a id="english"></a>

# ADR-0008 – Integration of specialized security tools

**Status:** Accepted

## Context

Specialized tools can complement existing detection capabilities; unreliable integration can introduce false positives.

## Decision

External tools, such as Betterleaks, are integrated optionally and only after full independent technical control of the integration, compatibility checks and reliable data processing. Behavior, execution, permissions, external communication, error handling and result normalization must be understandable and tested. External findings are not accepted as confirmed without assessment. False positives and false negatives are evaluated. External data transfer or credential validation requires explicit approval.

## Consequences

Tools with results that cannot be reliably interpreted are not integrated. Updates require renewed compatibility checks. The application adds value through normalization, correlation, contextual risk assessment, baselines, change detection and reporting. Core functionality remains usable without external scanners.

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md)
[![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>
