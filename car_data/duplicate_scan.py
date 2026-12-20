"""Conservative, read-only candidate scan; matching descriptions do not prove identity.

The scanner operates within make/model blocks, so it cannot find every duplicate.
It never saves descriptions or contact data in its output.
"""
import argparse
import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pandas as pd

from car_data.modeling import candidate_groups

DATASET = "used-cars-v1-cefc90b244c173b6"


def norm(value):
    return " ".join(unicodedata.normalize("NFKC", str(value or "")).casefold().split())


def description_words(value):
    text = norm(value)
    text = re.sub(r"https?://\S+|\S+@\S+", " ", text)
    # Avoid phone numbers influencing matches. Other numbers can describe a car.
    text = re.sub(r"(?<!\d)(?:\+?84|0)[\d.\s-]{8,14}(?!\d)", " ", text)
    return re.findall(r"[^\W_]+", text, flags=re.UNICODE)


def canonical_url(value):
    try:
        p = urlsplit(str(value or "").strip())
        if p.scheme not in ("http", "https") or not p.hostname:
            return ""
        return urlunsplit((p.scheme.lower(), p.hostname.lower().removeprefix("www."), p.path.rstrip("/"), "", ""))
    except ValueError:
        return ""


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def scan(root, dataset, include_excluded=False):
    dataset_dir = root / "data" / "datasets" / dataset
    manifest = json.loads((dataset_dir / "manifest.json").read_text(encoding="utf-8"))
    observations = dataset_dir / "observations.csv"
    expected = manifest["artifacts"]["observations.csv"]
    if sha(observations) != expected:
        raise ValueError("observations.csv does not match its dataset manifest")
    raw_entry = next(x for x in manifest["inputs"] if x["path"] == "raw/all_sources.csv")
    raw_path = dataset_dir / raw_entry["archived_path"]
    if sha(raw_path) != raw_entry["sha256"]:
        raise ValueError("archived raw input does not match its dataset manifest")
    accepted = pd.read_csv(observations, dtype=str, keep_default_na=False)
    groups, candidate_index = candidate_groups(accepted.assign(
        year=pd.to_numeric(accepted.year, errors="coerce"),
        mileage_for_analysis=pd.to_numeric(accepted.mileage_for_analysis, errors="coerce")))
    accepted["scan_status"] = "accepted"
    excluded_hash = None
    if include_excluded:
        excluded_path = dataset_dir / "excluded.csv"
        excluded_hash = manifest["artifacts"]["excluded.csv"]
        if sha(excluded_path) != excluded_hash:
            raise ValueError("excluded.csv does not match its dataset manifest")
        excluded = pd.read_csv(excluded_path, dtype=str, keep_default_na=False)
        excluded["scan_status"] = "excluded"
        df = pd.concat([accepted, excluded], ignore_index=True)
    else:
        df = accepted
    existing = set(candidate_index)
    needed = {int(r.source_row): i for i, r in df.iterrows() if r.source_file == "raw/all_sources.csv" and r.source_row.isdigit()}
    if len(needed) != sum(df.source_file.eq("raw/all_sources.csv")):
        raise ValueError("ambiguous or missing archived source rows")
    docs = {}
    csv.field_size_limit(2**31 - 1)
    with raw_path.open(encoding="utf-8-sig", newline="") as f:
        for line, row in enumerate(csv.DictReader(f), start=2):
            if line not in needed:
                continue
            i = needed[line]
            if row["source"] != df.at[i, "source"] or row["listing_id"] != df.at[i, "listing_id"]:
                raise ValueError(f"source identity mismatch at row {line}")
            try:
                obj = json.loads(row["raw_json"])
            except (ValueError, TypeError):
                continue
            desc = obj.get("description") if isinstance(obj, dict) else ""
            words = description_words(desc) if isinstance(desc, str) else []
            if len(words) >= 20 and len(set(words)) >= 12 and len(" ".join(words)) >= 100:
                docs[i] = words[:600]

    by_url = defaultdict(list)
    for i, url in enumerate(df.url):
        u = canonical_url(url)
        if u:
            by_url[u].append(i)
    matches = {}
    for indices in by_url.values():
        if 2 <= len(indices) <= 20:
            for a, b in combinations(indices, 2):
                if not include_excluded or "excluded" in (df.at[a, "scan_status"], df.at[b, "scan_status"]):
                    matches[a, b] = ("same_url", "", "")

    blocks = defaultdict(list)
    for i in docs:
        brand, model = norm(df.at[i, "brand"]), norm(df.at[i, "model"])
        if brand and model:
            blocks[brand, model].append(i)

    compared = 0
    for indices in blocks.values():
        inverted = defaultdict(list)
        for i in indices:
            words = docs[i]
            for shingle in {" ".join(words[n:n + 6]) for n in range(len(words) - 5)}:
                inverted[shingle].append(i)
        common = Counter()
        for indices2 in inverted.values():
            # Frequent boilerplate is not used to propose matches.
            if 2 <= len(indices2) <= 10:
                for a, b in combinations(sorted(indices2), 2):
                    if not include_excluded or "excluded" in (df.at[a, "scan_status"], df.at[b, "scan_status"]):
                        common[a, b] += 1
        for (a, b), shared in common.items():
            if shared < 4:
                continue
            ya, yb = df.at[a, "year"], df.at[b, "year"]
            if ya.isdigit() and yb.isdigit() and abs(int(ya) - int(yb)) > 2:
                continue
            compared += 1
            x, y = docs[a], docs[b]
            matcher = SequenceMatcher(None, x, y, autojunk=False)
            ratio = matcher.ratio()
            longest = matcher.find_longest_match().size
            if ratio >= 0.8 and longest >= 18:
                matches.setdefault((a, b), ("similar_description", round(ratio, 4), longest))

    output = root / "data" / "analysis" / dataset / "modeling"
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for (a, b), (reason, ratio, longest) in sorted(matches.items()):
        in_existing = a in existing and b in existing and groups.iloc[a] == groups.iloc[b]
        ma = pd.to_numeric(df.at[a, "mileage_for_analysis"], errors="coerce")
        mb = pd.to_numeric(df.at[b, "mileage_for_analysis"], errors="coerce")
        same_mileage = pd.notna(ma) and pd.notna(mb) and ma > 0 and ma == mb
        same_year = bool(df.at[a, "year"] and df.at[a, "year"] == df.at[b, "year"])
        # A matching, non-rounded odometer is only a triage clue, never proof.
        priority = "review_first" if reason == "same_url" or (
            same_year and same_mileage and ma % 1000 != 0) else "review"
        rows.append({"observation_id_a": df.at[a, "observation_id"], "observation_id_b": df.at[b, "observation_id"],
                     "status_a": df.at[a, "scan_status"], "status_b": df.at[b, "scan_status"],
                     "source_a": df.at[a, "source"], "source_b": df.at[b, "source"],
                     "listing_id_a": df.at[a, "listing_id"], "listing_id_b": df.at[b, "listing_id"],
                     "url_a": canonical_url(df.at[a, "url"]), "url_b": canonical_url(df.at[b, "url"]),
                     "brand_a": df.at[a, "brand"], "model_a": df.at[a, "model"], "year_a": df.at[a, "year"],
                     "brand_b": df.at[b, "brand"], "model_b": df.at[b, "model"], "year_b": df.at[b, "year"],
                     "reason": reason, "description_similarity": ratio, "longest_common_words": longest,
                     "same_year": same_year, "same_observed_mileage": bool(same_mileage),
                     "cross_source": df.at[a, "source"] != df.at[b, "source"], "priority": priority,
                     "in_original_candidate_group": in_existing, "review_status": "unverified"})
    prefix = "duplicate_scan_excluded" if include_excluded else "duplicate_scan_additional"
    path = output / f"{prefix}_pairs.csv"
    fields = ["observation_id_a", "observation_id_b", "source_a", "source_b", "listing_id_a", "listing_id_b",
              "status_a", "status_b",
              "url_a", "url_b", "brand_a", "model_a", "year_a", "brand_b", "model_b", "year_b", "reason",
              "description_similarity", "longest_common_words", "same_year", "same_observed_mileage", "cross_source",
              "priority", "in_original_candidate_group", "review_status"]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    metadata = {"dataset_id": dataset, "observations_sha256": expected, "excluded_sha256": excluded_hash,
                "raw_input_sha256": raw_entry["sha256"], "includes_excluded": include_excluded,
                "rows_scanned": len(df), "rows_with_source_row": len(needed), "rows_with_usable_description": len(docs),
                "accepted_rows": int(df.scan_status.eq("accepted").sum()),
                "excluded_rows": int(df.scan_status.eq("excluded").sum()),
                "accepted_rows_with_usable_description": sum(df.at[i, "scan_status"] == "accepted" for i in docs),
                "excluded_rows_with_usable_description": sum(df.at[i, "scan_status"] == "excluded" for i in docs),
                "description_comparisons": compared, "candidate_pairs": len(rows),
                "outside_original_groups": sum(not x["in_original_candidate_group"] for x in rows),
                "same_url_pairs": sum(x["reason"] == "same_url" for x in rows),
                "description_pairs": sum(x["reason"] == "similar_description" for x in rows),
                "review_first_pairs": sum(x["priority"] == "review_first" for x in rows),
                "outside_original_groups_review_first": sum(x["priority"] == "review_first" and not x["in_original_candidate_group"] for x in rows),
                "notes": ["Candidates are not confirmed duplicates; seller template copying is possible.",
                          "Description matches require identical make and model and years within 2 if known.",
                          "Short, unavailable, frequently reused or substantially edited descriptions can be missed.",
                          "Only raw_json descriptions are read; archived-response-only descriptions are not included."]}
    (output / f"{prefix}_metrics.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(metadata, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset-id", default=DATASET)
    parser.add_argument("--include-excluded", action="store_true", help="scan pairs with at least one excluded record")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.dataset_id):
        parser.error("invalid dataset id")
    scan(Path.cwd(), args.dataset_id, args.include_excluded)
