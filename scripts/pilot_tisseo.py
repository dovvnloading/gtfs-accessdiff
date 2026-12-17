"""Bounded Tisséo archived-feed study for issue #12; no archive redistribution."""
from __future__ import annotations

import hashlib
import json
import tempfile
import subprocess
import urllib.request
from collections import Counter
from pathlib import Path

from gtfs_accessdiff.audit import FeedError, compare_feeds, load_stops, resolved_statuses
from verify_pilot_pair import (
    VALIDATOR_NAME, VALIDATOR_SHA256, VALIDATOR_URL, VALIDATOR_VERSION,
    _stops, fetch_pinned, independent_raw_diff, summarize_validator_report,
)

SOURCE = "https://transport.data.gouv.fr/datasets/tisseo-reseau-transport-urbain-toulousain"
LICENSE = "https://opendatacommons.org/licenses/odbl/1-0/"
TERMS = "https://doc.transport.data.gouv.fr/le-point-d-acces-national/cadre-juridique/conditions-dutilisation-des-donnees/licence-odbl"
ATTRIBUTION = "Tisséo Voyageurs / Tisséo Collectivités, published by Toulouse Métropole via transport.data.gouv.fr"
ARCHIVE = "https://transport-data-gouv-fr-resource-history-prod.cellar-c2.services.clever-cloud.com/81678/"
RELEASES = (
    ("2026-05-13", "81678.20260513.061907.952499.zip", "2026-05-12", "2026-06-15"),
    ("2026-05-14", "81678.20260514.061712.702963.zip", "2026-05-13", "2026-06-16"),
)
# Original ZIP digests and byte lengths observed in acquisition run 50169778312.
# Replay rejects any changed archive. No moving/latest links are used.
PINNED = {
    "81678.20260513.061907.952499.zip": (
        "75fb894a78f262eac0d9ad7db037ffb3819e909ec4b96da326c897e157ff7577", 10732908
    ),
    "81678.20260514.061712.702963.zip": (
        "e87180d28fc16849a909845c88cd1213f208c54e2fd8ad53c63e2d29df751147", 10751007
    ),
}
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
    if PINNED.get(name) != (checksum, length):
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
            # A bounded review sample is useful even when no losses are found.
            # Do not publish names, coordinates, or original stop rows.
            before, after = (_stops(path) for path in paths)
            common = sorted(before.keys() & after.keys())
            sample = []
            for value in ("1", "2"):
                ids = [key for key in common if before[key].get("wheelchair_boarding", "").strip() == value]
                for key in ids[:3]:
                    sample.append({
                        "stop_id_sha256_prefix": hashlib.sha256(key.encode("utf-8")).hexdigest()[:16],
                        "baseline_raw": before[key].get("wheelchair_boarding", ""),
                        "candidate_raw": after[key].get("wheelchair_boarding", ""),
                        "name_exact_match": before[key].get("stop_name") == after[key].get("stop_name"),
                        "coordinates_exact_match": all(before[key].get(k) == after[key].get(k) for k in ("stop_lat", "stop_lon")),
                        "parent_exact_match": before[key].get("parent_station") == after[key].get("parent_station"),
                    })
            raw["baseline_known_review_sample"] = sample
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
        # Reuse the project's already pinned canonical validator.
        jar = root / VALIDATOR_NAME
        fetch_pinned(VALIDATOR_URL, VALIDATOR_SHA256, jar, max_bytes=50 * 1024 * 1024)
        report["canonical_validator"] = {
            "version": VALIDATOR_VERSION, "sha256": VALIDATOR_SHA256, "releases": {}
        }
        for (day, _, _, _), path in zip(RELEASES, paths):
            output = root / (day + "-validator")
            command = ["java", "-Xmx2g", "-jar", str(jar), "-i", str(path),
                       "-o", str(output), "-d", day, "-svu"]
            proc = subprocess.run(command, capture_output=True, text=True, timeout=240, check=False)
            if not (output / "report.json").exists():
                raise RuntimeError(f"Canonical validator failed: {day}, exit={proc.returncode}")
            summary = summarize_validator_report(output / "report.json", output / "system_errors.json")
            summary.update(process_exit_code=proc.returncode, evaluation_date=day)
            report["canonical_validator"]["releases"][day] = summary
        report["validator_scope"] = "AccessDiff parser, independent raw CSV and canonical static GTFS validator"
    print("TISSEO_REPORT_BEGIN")
    print(json.dumps(report, ensure_ascii=True, indent=2, sort_keys=True))
    print("TISSEO_REPORT_END")
    if not report.get("comparison", {}).get("qualifies"):
        raise SystemExit("No qualifying comparable known baseline; review report")


if __name__ == "__main__":
    run()
