# Tisséo independent publisher pilot (May 2026)

Research contribution for [issue #12](https://github.com/dovvnloading/gtfs-accessdiff/issues/12), supporting [milestone #1](https://github.com/dovvnloading/gtfs-accessdiff/issues/1).

## Source and scope

Data: Tisséo Voyageurs (producer), Tisséo Collectivités (responsible authority), published by Toulouse Métropole via France's national access point. [Dataset](https://transport.data.gouv.fr/datasets/tisseo-reseau-transport-urbain-toulousain/) · [GTFS resource 81678](https://transport.data.gouv.fr/resources/81678) · [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) · [Specific usage conditions](https://doc.transport.data.gouv.fr/le-point-d-acces-national/cadre-juridique/conditions-dutilisation-des-donnees/licence-odbl).

Two consecutive archived static GTFS releases were acquired using dated archive URLs, not a moving latest endpoint. This study covers scheduled regular services in the published feed, not real-time data or all transport services. The feed is licensed under ODbL with the national access point's specific conditions. This note and the aggregate report are attributed analytical outputs; no original ZIP, extracted table, or derived database is redistributed.

| Archive date | Schedule validity | Original bytes | SHA-256 |
| --- | --- | ---: | --- |
| [2026-05-13](https://transport-data-gouv-fr-resource-history-prod.cellar-c2.services.clever-cloud.com/81678/81678.20260513.061907.952499.zip) | 2026-05-12 to 2026-06-15 | 10732908 | `75fb894a78f262eac0d9ad7db037ffb3819e909ec4b96da326c897e157ff7577` |
| [2026-05-14](https://transport-data-gouv-fr-resource-history-prod.cellar-c2.services.clever-cloud.com/81678/81678.20260514.061712.702963.zip) | 2026-05-13 to 2026-06-16 | 10751007 | `e87180d28fc16849a909845c88cd1213f208c54e2fd8ad53c63e2d29df751147` |

## Results

| Measure | Observed |
| --- | ---: |
| Baseline / candidate stop records | 5,696 / 5,696 |
| Shared / safely comparable stop IDs | 5,696 / 5,696 |
| Comparable overlap | 100% |
| Explicit known baseline values | 5,696 |
| Inherited known baseline values | 0 |
| Comparable known baseline values | 5,696 |
| Quarantined IDs | 0 |
| Information losses / gains | 0 / 0 |
| Known-status changes | 0 |
| Removed / added IDs | 0 / 0 |
| Raw value 1 → 1 | 4,669 |
| Raw value 2 → 2 | 1,027 |

The baseline satisfies the nonzero-known acceptance criterion. AccessDiff's effective-value comparison and an independent literal CSV comparison agree. A bounded sample of three records per baseline value confirms matching raw values, names, coordinates and parents; the JSON evidence includes only truncated ID digests and equality flags, not original rows. The sample is deterministic, not random or representative.

## Canonical validator

MobilityData GTFS Validator v8.0.1, using the project's previously pinned JAR SHA-256, was run locally in the CI runner against the original archived ZIPs with evaluation dates matching the archive dates. Both runs returned exit code 0, no ERROR notices, 22 WARNING notices and 603 INFO notices; the recognized system-error count was zero. Warnings were mixed_case_recommended_field (21) and missing_recommended_file (1); INFO notices were trip_headsign_matches_intermediate_stop (603). These findings do not establish real-world correctness.

## Reproduce

With Python 3.11+ and Java 21:

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python scripts/pilot_tisseo.py
```

The research command uses temporary directories and verifies the original archive lengths and SHA-256 hashes before analysis. It also downloads and verifies the pinned validator JAR. A deliberately invoked research workflow is provided; ordinary PR testing does not require live feed downloads.

- [Initial acquisition](https://github.com/kristianalbertyn-svg/gtfs-accessdiff/actions/runs/50169778312)
- [Pinned replay with bounded raw sample](https://github.com/kristianalbertyn-svg/gtfs-accessdiff/actions/runs/50170302151)
- [Pinned replay and canonical validator](https://github.com/kristianalbertyn-svg/gtfs-accessdiff/actions/runs/50171244913), 85 existing regression tests passed.

Machine-readable aggregate evidence: [tisseo-pilot-2026.json](research/tisseo-pilot-2026.json).

## Limitations

This is one adjacent release pair, not a prevalence estimate or a replication of a loss event. Zero losses are meaningful here because the comparable baseline is known, unlike the previously inconclusive GZM pair. The observations measure published stop records, including station-level records, not unique physical boarding locations, actual wheelchair access, trip accessibility or operational safety. The parser's identity checks cannot prove continuity of physical locations. No publisher contact or human field inspection was performed. The parent milestone's broader review and publisher-feedback requirements remain open.

AI-assisted research; all numerical findings above are from actual acquisition and replay logs.
