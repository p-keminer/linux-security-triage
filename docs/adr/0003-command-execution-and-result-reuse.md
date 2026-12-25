<a id="top"></a>

<div align="center">

[![🇩🇪 Deutsch](https://img.shields.io/badge/🇩🇪_Deutsch-24292f?style=for-the-badge)](#deutsch)
[![🇬🇧 English](https://img.shields.io/badge/🇬🇧_English-24292f?style=for-the-badge)](#english)

</div>

---

<a id="deutsch"></a>

# ADR-0003 – Befehlsausführung und Ergebniswiederverwendung

**Status:** Accepted

## Kontext

Unterschiedliche Erfassungsprofile können dieselben Systembefehle benötigen.

## Entscheidung

RAW liefert unverarbeitete Ergebnisse, STRUCTURED maschinell verarbeitbare Daten. Identische Befehle mit identischen Argumenten werden innerhalb eines Laufs nur einmal ausgeführt; das erfasste Ergebnis wird wiederverwendet. Der Cache ist auf den jeweiligen Lauf begrenzt.

## Konsequenzen

Redundante Ausführungen, Systemlast und privilegierte Aufrufe werden reduziert. Wiederverwendung verbessert die Konsistenz, garantiert jedoch keinen atomaren Systemzustand.

## Betrachtete Alternativen

Unabhängige Befehlsausführung je Profil oder Beschränkung auf ein einziges Profil.

---

<div align="center">

[![Zurück](https://img.shields.io/badge/Zurück-24292f?style=for-the-badge)](README.md)
[![⬆ Nach oben](https://img.shields.io/badge/⬆_Nach_oben-24292f?style=for-the-badge)](#top)

</div>

---

<a id="english"></a>

# ADR-0003 – Command execution and result reuse

**Status:** Accepted

## Context

Different collection profiles may require the same system commands.

## Decision

RAW provides unprocessed results, while STRUCTURED provides machine-processable data. Identical commands with identical arguments are executed only once per run; the collected result is reused. The cache is limited to the current run.

## Consequences

Redundant executions, system load and privileged calls are reduced. Reuse improves consistency but does not guarantee an atomic system snapshot.

## Considered alternatives

Independent command execution per profile or restricting collection to a single profile.

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md)
[![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>
