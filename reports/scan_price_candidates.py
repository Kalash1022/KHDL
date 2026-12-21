"""Exploratory, read-only scan of retained listings; not a cleaning rule.

Writes only review artifacts under data/analysis/<dataset>/price_review_scan/.
Keyword and earlier automatic conflict matches are unverified candidates.
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

from car_data.data import observed_time, sha256_file
from car_crawler.core.response import Response
from car_crawler.parsers.description import response_description
from car_crawler.utils.text import fold
from car_crawler.utils.url import normalize_url

DATASET = "used-cars-v1-cefc90b244c173b6"
ROOT = Path("data/datasets") / DATASET
OUT = Path("data/analysis") / DATASET / "price_review_scan"

# Broad search expressions for review, not eligibility or deletion decisions.
PATTERNS = {
    "rental": re.compile(r"\b(?:cho\s*thue|thue\s+xe|thue\s+oto|xe\s+cho\s+thue|gia\s+thue)\b"),
    "down_payment": re.compile(r"\b(?:tra\s*truoc|dua\s*truoc|thanh\s*toan\s*truoc|tra\s*gop|gop\s*tiep|sang\s*no|nhan\s*no)\b"),
    "periodic_payment": re.compile(r"\b(?:gia|tra|gop|dong|thue|thanh\s*toan)\b.{0,50}?(?:/\s*(?:thang|tuan|ngay)|moi\s+(?:thang|tuan|ngay)|mot\s+(?:thang|tuan|ngay))\b"),
}


def main():
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    observations = ROOT / "observations.csv"
    inputs = {item["path"]: item for item in manifest["inputs"]}
    raw_meta = inputs["raw/all_sources.csv"]
    raw_file = ROOT / raw_meta["archived_path"]
    if (manifest["dataset_id"] != DATASET or
            sha256_file(observations) != manifest["artifacts"]["observations.csv"] or
            sha256_file(raw_file) != raw_meta["sha256"]):
        raise ValueError("Dataset or archived raw hash mismatch")

    previous = Path("data/analysis") / DATASET / "rq2_extended" / "target_price_34_manual_review.csv"
    previous_meta = previous.with_name("target_price_34_manual_review_summary.json")
    prev = json.loads(previous_meta.read_text(encoding="utf-8"))
    if sha256_file(previous) != prev["review_csv_sha256"] or prev["observations_sha256"] != manifest["artifacts"]["observations.csv"]:
        raise ValueError("Previous manual review does not match dataset")
    with previous.open(encoding="utf-8-sig", newline="") as handle:
        reviewed = {row["observation_id"]: row["category"] for row in csv.DictReader(handle)}

    by_line = {}
    with observations.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            line = int(row["source_row"])
            if row["source_file"] != "raw/all_sources.csv" or line in by_line:
                raise ValueError("Unexpected or duplicate source row")
            by_line[line] = row

    stats = Counter()
    source_stats = {key: Counter() for key in ("bonbanh", "chotot", "oto")}
    candidates = []
    count_rows = 0
    with raw_file.open(encoding="utf-8-sig", newline="") as handle:
        for line, raw in enumerate(csv.DictReader(handle), 2):
            obs = by_line.get(line)
            if obs is None:
                continue
            count_rows += 1
            if any(raw[key] != obs[key] for key in ("source", "listing_id", "crawl_time", "snapshot_id")):
                raise ValueError("Source identity mismatch at raw row " + str(line))
            payload = json.loads(raw["raw_json"])
            description = payload.get("description") or ""
            desc_source = "raw_json" if description.strip() else "missing"
            response_file = obs.get("response_file") or ""
            if not description.strip() and response_file and "archived_response_mismatch" not in obs["quality_flags"]:
                body_meta = inputs.get(response_file)
                metadata_file = str(Path(response_file).with_suffix(".meta.json")).replace("\\", "/")
                meta_input = inputs.get(metadata_file)
                if body_meta and meta_input:
                    body = ROOT / body_meta["archived_path"]
                    response_meta = ROOT / meta_input["archived_path"]
                    if sha256_file(body) != body_meta["sha256"] or sha256_file(response_meta) != meta_input["sha256"]:
                        raise ValueError("Archived response hash mismatch")
                    meta = json.loads(response_meta.read_text(encoding="utf-8"))
                    if (meta.get("status") == 200 and normalize_url(meta.get("url")) == normalize_url(raw["url"])
                            and observed_time(meta.get("fetched_at")) == observed_time(raw["crawl_time"])):
                        response = Response(meta["url"], 200, {"Content-Type": meta.get("content_type", "")},
                                            body.read_bytes(), meta.get("encoding") or "utf-8", fetched_at=meta["fetched_at"])
                        description = response_description(response, raw["source"], raw["listing_id"]) or ""
                        if description.strip():
                            desc_source = "response"
            title = fold(obs["title"])
            desc = fold(description)
            flags = {}
            evidence = []
            for kind, pattern in PATTERNS.items():
                title_hit, desc_hit = pattern.search(title), pattern.search(desc)
                flags[kind + "_title"] = bool(title_hit)
                flags[kind + "_description"] = bool(desc_hit)
                flags[kind] = bool(title_hit or desc_hit)
                for location, content, match in (("title", title, title_hit), ("description", desc, desc_hit)):
                    if match:
                        evidence.append(f"{kind}:{location}:" + content[max(0, match.start()-35):match.end()+55])
            quality = json.loads(obs.get("quality_flags") or "[]")
            conflict = "price_conflict_description" in quality
            ambiguous = "price_ambiguous_description" in quality
            low_price = "price_low_review" in quality or "price_out_of_range_low" in quality
            corrected = "price_corrected_from_description" in quality
            manual = reviewed.get(obs["observation_id"], "")
            flags.update({"old_conflict_flag": conflict, "old_ambiguous_flag": ambiguous,
                          "old_low_price_flag": low_price, "old_corrected_flag": corrected,
                          "any_candidate": bool(any(flags.values()) or conflict or ambiguous or low_price)})
            source = obs["source"]
            stats["scanned"] += 1
            source_stats[source]["scanned"] += 1
            try:
                price = int(obs["price"])
                if price <= 0:
                    stats["nonpositive_price"] += 1
            except (ValueError, TypeError):
                stats["missing_or_invalid_price"] += 1
            stats["description_" + desc_source] += 1
            source_stats[source]["description_" + desc_source] += 1
            for key, hit in flags.items():
                if hit:
                    stats[key] += 1
                    source_stats[source][key] += 1
            if manual:
                stats["manual_" + manual] += 1
            if flags["any_candidate"] or manual:
                candidates.append({"observation_id": obs["observation_id"], "source": source,
                                   "listing_id": obs["listing_id"], "title": obs["title"],
                                   "price_vnd": obs["price"], "url": obs["url"],
                                   "crawl_time": obs["crawl_time"], "raw_source_row": line,
                                   "description_source": desc_source, **flags, "manual_review": manual,
                                   "evidence_keyword": " | ".join(evidence)})
    if count_rows != len(by_line) or count_rows != manifest["accepted"] or len(reviewed) != 34:
        raise ValueError("Observation coverage differs from dataset manifest")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "candidates.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(candidates[0]))
        writer.writeheader()
        writer.writerows(candidates)
    summary = {"dataset_id": DATASET, "input_rows": manifest["input_observations"],
               "already_excluded": manifest["excluded"], "retained_rows": manifest["accepted"],
               "counts": dict(stats), "by_source": {k: dict(v) for k, v in source_stats.items()},
               "manual_review_n": len(reviewed), "manual_review_candidates": sum(bool(row["manual_review"]) for row in candidates),
               "observations_sha256": manifest["artifacts"]["observations.csv"],
               "raw_sha256": raw_meta["sha256"], "previous_review_sha256": prev["review_csv_sha256"],
               "candidates_sha256": sha256_file(path),
               "limitations": ["Keyword matches and pre-existing price flags are unconfirmed candidates, not exclusions.",
                               "Missing descriptions and indirect or unusual wording can hide issues.",
                               "Overlapping signals are counted independently; any_candidate counts unique observations.",
                               "No cleaning rules, source data, datasets, split, or models were changed."]}
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
