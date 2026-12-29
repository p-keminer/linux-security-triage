<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

# ADR-0014 – Simulierte und systemnahe Tests

**Status:** Accepted

## Kontext

Reproduzierbare Tests und reale Systemprüfungen decken unterschiedliche Fehlerklassen ab.

## Entscheidung

Simulierte Tests prüfen interne Logik unabhängig vom Systemzustand; realistische Fixtures ermöglichen reproduzierbare Prüfungen. Live-Tests prüfen tatsächliche Betriebssystem- und Werkzeugintegration. Beide bleiben getrennt ausführbar. Fehlerzustände, fehlende Berechtigungen und Werkzeuge werden gezielt berücksichtigt. Tests dürfen keine unbeabsichtigten Systemänderungen verursachen. Durch Live-Tests erkannte und behobene Fehler werden durch Fixtures und Regressionstests abgesichert. Relevante reale Systemausgaben und erwartete Ergebnisse werden in einem Golden Corpus aufgenommen; Herkunft, Relevanz und Erwartungen werden dokumentiert. Sensible Informationen werden ohne Verlust fehlerrelevanter Eigenschaften bereinigt. Gewöhnliche funktionale und künstliche Fixtures bleiben außerhalb des Corpus. Erwartete Ergebnisse dürfen nicht ungeprüft überschrieben werden.

## Konsequenzen

Simulierte Tests ersetzen keine realen Kompatibilitätsprüfungen. Der Golden Corpus wächst anhand tatsächlicher Fehlerfälle; Verzeichnisstruktur, Datenformat und technische Einbindung bleiben offen. Praxisferne künstliche Sonderfälle werden nicht zum Selbstzweck getestet.

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md)
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_oben-24292f?style=for-the-badge)](#top)

</div>

---

<a id="english"></a>

# ADR-0014 – Simulated and live testing

**Status:** Accepted

## Context

Reproducible tests and real system checks cover different classes of errors.

## Decision

Simulated tests check internal logic independently of system state; realistic fixtures enable reproducible checks. Live tests verify actual operating system and tool integration. Both remain separately executable. Error conditions, missing permissions and missing tools are addressed selectively. Tests must not cause unintended system changes. Defects discovered and fixed through live tests are captured in fixtures and regression tests. Relevant real system outputs and expected results are added to a golden corpus; provenance, relevance and expectations are documented. Sensitive information is sanitized without losing defect-relevant properties. Ordinary functional and synthetic fixtures remain outside the corpus. Expected results must not be overwritten without review.

## Consequences

Simulated tests do not replace real compatibility checks. The golden corpus grows through actual defects; directory structure, data format and technical integration remain open. Unrealistic synthetic edge cases are not tested for their own sake.

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md)
[![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>
