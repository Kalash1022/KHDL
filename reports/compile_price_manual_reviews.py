"""Combine verified review subsets without altering data or applying exclusions."""

import csv
import json
from collections import Counter
from pathlib import Path
from car_data.data import sha256_file

BASE = Path("data/analysis/used-cars-v1-cefc90b244c173b6")
OUT = BASE / "price_review_scan"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def main():
    previous_path = BASE / "rq2_extended" / "target_price_34_manual_review.csv"
    rental_path = OUT / "rental_manual_review_90.csv"
    sample_path = OUT / "conflict_sample_40_manual.csv"
    earlier, rental, sample = map(read, (previous_path, rental_path, sample_path))
    result = {}
    for row in earlier:
        if row["category"] in {"tin_cho_thue", "gia_tra_truoc", "gia_mau_thuan", "ban_hoac_thue_chua_ro"}:
            result[row["observation_id"]] = {"observation_id": row["observation_id"], "source": "chotot",
                "listing_id": row["listing_id"], "price_vnd": row["stored_price_vnd"], "category": row["category"],
                "evidence": row["evidence"], "url": row["url"], "origin": "manual_review_34"}
    for row in rental:
        rental_categories = {
            "cho_thue": "tin_cho_thue",
            "ban_va_thue_gia_chua_ro": "ban_hoac_thue_chua_ro",
            "ban_va_thue_mau_thuan_gia": "gia_mau_thuan",
            "thue_gop_gia_chua_ro": "gia_thue_gop_chua_ro",
            "dich_vu_khac_khong_phai_tin_ban_xe": "khong_phai_tin_ban_xe",
        }
        if row["category"] in rental_categories:
            result.setdefault(row["observation_id"], {"observation_id": row["observation_id"], "source": row["source"],
                "listing_id": row["listing_id"], "price_vnd": row["price_vnd"], "category": rental_categories[row["category"]],
                "evidence": row["evidence_excerpt"], "url": row["url"], "origin": "rental_manual_review_90"})
    for row in sample:
        if row["review_category"] in {"gia_ban_khac", "gia_tra_truoc"}:
            if row["observation_id"] in result:
                raise ValueError("Unexpected duplicate in manually reviewed conflict sample")
            result[row["observation_id"]] = {"observation_id": row["observation_id"], "source": row["source"],
                "listing_id": row["listing_id"], "price_vnd": row["price"],
                "category": "gia_mau_thuan" if row["review_category"] == "gia_ban_khac" else "gia_tra_truoc",
                "evidence": row["review_evidence"], "url": row["url"], "origin": "conflict_sample_40"}
    if len(result) != 57 or len(earlier) != 34 or len(rental) != 90 or len(sample) != 40:
        raise ValueError("Review subset counts differ; recheck the underlying evidence")
    path = OUT / "reviewed_proposed_exclusion_subset.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(next(iter(result.values()))))
        writer.writeheader()
        writer.writerows(result.values())
    summary = {"reviewed_unique_subset": len(result), "categories": dict(Counter(x["category"] for x in result.values())),
               "previous_review_sha256": sha256_file(previous_path), "rental_review_sha256": sha256_file(rental_path),
               "conflict_sample_sha256": sha256_file(sample_path), "subset_sha256": sha256_file(path),
               "note": "Review subset only, not total exclusions. Tentative decisions based on archived evidence."}
    (OUT / "manual_review_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
