"""Bounded Tisséo archived-feed study for issue #12; no archive redistribution."""
from __future__ import annotations

import hashlib
import json
import tempfile
import urllib.request
from collections import Counter
from pathlib import Path

from gtfs_accessdiff.audit import FeedError, compare_feeds, load_stops, resolved_statuses
from verify_pilot_pair import independent_raw_diff

SOURCE = "https://transport.data.gouv.fr/datasets/tisseo-reseau-transport-urbain-toulousain"
LICENSE = "https://opendatacommons.org/licenses/odbl/1-0/"
TERMS = "https://doc.transport.data.gouv.fr/le-point-d-acces-national/cadre-juridique/conditions-dutilisation-des-donnees/licence-odbl"
ATTRIBUTION = "Tisséo Voyageurs / Tisséo Collectivités, published by Toulouse Métropole via transport.data.gouv.fr"
ARCHIVE = "https://transport-data-gouv-fr-resource-history-prod.cellar-c2.services.clever-cloud.com/81678/"
RELEASES = (
    ("2026-05-13", "81678.20260513.061907.952499.zip", "2026-05-12", "2026-06-15"),
    ("2026-05-14", "81678.20260514.061712.702963.zip", "2026-05-13", "2026-06-16"),
)
# First acquisition only; populate with observed digests and byte lengths
# before any upstream submission. No moving/latest links are used.
PINNED = {}
MAX_BYTES = 64 * 1024 * 1024


def acquire(name, path):
    url = ARCHIVE + name
    digest = hashlib.sha256()
    length = 0
    request = urllib.request.Request(url, headers={"User-Agent": "GTFS-AccessDiff-research/0.4"})
    with urllib.request.urlopen(request, timeout=60) as response, path.open("xb") as output:
        while chunk := response.read(256 * 1024):
            length += len(chunk)
            if length > MAX_BYTES:
                raise ValueError("Archive exceeds download limit")
            digest.update(chunk)
            output.write(chunk)
    checksum = digest.hexdigest()
    if PINNED and PINNED.get(name) != (checksum, length):
        raise ValueError("Archive differs from pinned acquisition")
    return {"url": url, "sha256": checksum, "bytes": length}


def run():
    report = {"source": SOURCE, "attribution": ATTRIBUTION, "license": LICENSE,
              "specific_terms": TERMS, "pins_enforced": bool(PINNED),
              "releases": [], "note": "Published metadata only; no physical-accessibility inference."}
    with tempfile.TemporaryDirectory(prefix="tisseo-pilot-") as folder:
        root = Path(folder)
        paths = []
        for day, name, valid_from, valid_to in RELEASES:
            path = root / name
            meta = acquire(name, path)
            record = {"publication_date": day, "valid_from": valid_from, "valid_to": valid_to, **meta}
            try:
                stops = load_stops(path)
                status = resolved_statuses(stops)
                record["records"] = len(stops)
                record["resolution_kinds"] = dict(Counter(s.source_kind for s in status.values()))
                record["effective_values"] = dict(Counter(s.value for s in status.values()))
            except FeedError as exc:
                record["parse_error"] = str(exc)
            report["releases"].append(record)
            paths.append(path)
        try:
            raw = independent_raw_diff(*paths, sample_size=5)
            report["independent_raw_check"] = raw
            audit = compare_feeds(*paths)
            report["comparison"] = {
                key: getattr(audit, key) for key in (
                    "status", "old_records", "new_records", "matched_records",
                    "comparable_records", "comparable_overlap", "old_known_records",
                    "new_known_records", "baseline_comparable_known_records",
                    "information_losses", "information_gains", "status_changes",
                    "removed_record_ids", "added_record_ids"
                )
            }
            report["comparison"]["quarantined_ids"] = len(audit.identity_concerns)
            report["comparison"]["qualifies"] = (
                audit.baseline_comparable_known_records > 0 and
                audit.comparable_overlap >= audit.min_overlap
            )
            report["comparison"]["status_transitions"] = [
                {"baseline": t.baseline_value, "candidate": t.candidate_value, "records": t.records}
                for t in audit.status_transitions
            ]
        except (FeedError, ValueError, OSError) as exc:
            report["comparison_error"] = str(exc)
        report["validator_scope"] = "AccessDiff parser and independent raw CSV; canonical GTFS validator not yet run"
    print("TISSEO_REPORT_BEGIN")
    print(json.dumps(report, ensure_ascii=True, indent=2, sort_keys=True))
    print("TISSEO_REPORT_END")


if __name__ == "__main__":
    run()
