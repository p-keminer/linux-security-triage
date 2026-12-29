<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

# ADR-0006 – Trennung von Daten, Problemen und Status

**Status:** Accepted

## Kontext

Teilweise fehlgeschlagene Erfassungen dürfen erfolgreiche Ergebnisse nicht entwerten oder Fehler verschleiern.

## Entscheidung

Daten, Probleme und Verarbeitungsstatus werden getrennt dargestellt. Erfolgreich erfasste Daten bleiben bei Teilerfolgen erhalten. Fehler und unvollständige Ergebnisse werden nachvollziehbar dokumentiert. Fehlende Daten, Fehler und erfolgreiche Verarbeitung werden unterschieden; Werte werden weder erfunden noch stillschweigend verworfen.

## Konsequenzen

Erfassungsfehler dürfen nicht als unauffällige Sicherheitsbefunde interpretiert werden. Die Datenbasis bleibt für spätere Analysen nachvollziehbar.

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md)
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_oben-24292f?style=for-the-badge)](#top)

</div>

---

<a id="english"></a>

# ADR-0006 – Separation of data, issues and status

**Status:** Accepted

## Context

Partially failed collections must not invalidate successful results or conceal errors.

## Decision

Data, issues and processing status are represented separately. Successfully collected data is retained in partial successes. Errors and incomplete results are documented transparently. Missing data, errors and successful processing are distinguished; values are neither fabricated nor silently discarded.

## Consequences

Collection failures must not be interpreted as benign security findings. The data remains traceable for subsequent analysis.

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md)
[![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>
