<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

# ADR-0016 – Mehrstufige Validierungs- und CI-Strategie

**Status:** Accepted

## Kontext

Schnelle lokale Rückmeldungen und umfassende Kompatibilitätsprüfungen benötigen unterschiedliche Prüfebenen.

## Entscheidung

Lokale Prüfungen liefern schnelle Rückmeldungen; Commit-Hooks führen gezielte kurze Prüfungen aus. Vor einem Push erfolgt eine umfassende lokale Validierung mit der ältesten unterstützten Python-Version. Reguläre Tests und Live-Tests sind zwingender Bestandteil dieser Pre-Push-Validierung. Fehlgeschlagene Tests verhindern den Push im regulären Entwicklungsablauf. Längere Laufzeiten, auch durch sequenzielle Ausführung, rechtfertigen weder das Auslassen noch die ausschließliche Verlagerung von Tests in die CI. Laufzeitoptimierungen dürfen den Pflichtumfang nicht reduzieren. Die CI prüft alle offiziell unterstützten Python-Versionen und ergänzt systemabhängige Kompatibilitätsprüfungen auf vorgesehenen Linux-Systemen. Unabhängige Kombinationen können parallel ausgeführt werden. Zusätzliche CI-Prüfungen, etwa auf bekannte Abhängigkeitsschwachstellen, sind zulässig. Fehlgeschlagene Kombinationen werden nicht durch erfolgreiche kompensiert; Fehlerberichte bleiben nachvollziehbar verfügbar.

## Konsequenzen

Lokale Validierung bleibt eine eigenständige Qualitätsschranke; CI ergänzt sie, ersetzt sie aber nicht. Konkrete Plattformen, Runner und Prüfungszuordnungen bleiben in der Entwicklungsdokumentation. Die CI-Infrastruktur ist noch nicht vollständig implementiert.

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md)
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_oben-24292f?style=for-the-badge)](#top)

</div>

---

<a id="english"></a>

# ADR-0016 – Multi-stage validation and CI strategy

**Status:** Accepted

## Context

Fast local feedback and comprehensive compatibility checks require different validation levels.

## Decision

Local checks provide fast feedback; commit hooks perform targeted short checks. Before a push, comprehensive local validation uses the oldest supported Python version. Regular tests and live tests are mandatory parts of this pre-push validation. Failed tests prevent the push in the normal development workflow. Longer execution times, including sequential execution, justify neither skipping tests nor moving them exclusively into CI. Runtime optimizations must not reduce mandatory coverage of checks. CI checks all officially supported Python versions and adds system-dependent compatibility checks on designated Linux systems. Independent combinations may run in parallel. Additional CI checks, such as known dependency vulnerabilities, are permitted. Failed combinations are not offset by successful ones; failure reports remain available for analysis.

## Consequences

Local validation remains an independent quality gate; CI complements it rather than replacing it. Specific platforms, runners and check assignments remain in development documentation. CI infrastructure is not yet fully implemented.

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md)
[![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>
