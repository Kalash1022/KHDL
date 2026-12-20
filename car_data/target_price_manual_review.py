"""Evidence-checked manual review of 34 RQ2 title-screened Chotot listings.

The decisions below refer only to the archived observations, not current pages.
No dataset, source CSV, split, or model is modified.
"""

import csv
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from car_data.data import sha256_file
from car_data.modeling import write_json

DATASET = "used-cars-v1-cefc90b244c173b6"

# listing ID: (stored price VND, category, exact excerpt, interpretation)
REVIEWS = {
    "129082640": (15000000, "gia_tra_truoc", "Giá ưu đãi 451tr | Chỉ cần trả trước từ 15tr", "Giá lưu 15 triệu trùng khoản trả trước; mô tả ghi giá ưu đãi 451 triệu."),
    "132919119": (17000000, "gia_tra_truoc", "Giá ưu đãi 636tr | Chỉ cần trả trước từ 17tr", "Giá lưu 17 triệu trùng khoản trả trước; mô tả ghi giá ưu đãi 636 triệu."),
    "134652656": (16000000, "tin_cho_thue", "Giá cho thuê 16tr/tháng", "Giá lưu bằng giá thuê theo tháng trong mô tả."),
    "135169615": (15000000, "tin_cho_thue", "giá 15 triệu / tháng", "Mô tả ghi cho thuê dài hạn, 15 triệu mỗi tháng."),
    "135396757": (15000000, "tin_cho_thue", "Mình muốn cho thuê xe oto mazda 6", "Mô tả nói muốn cho thuê; không khẳng định đơn vị thời gian của giá 15 triệu."),
    "135522621": (18000000, "tin_cho_thue", "cho thuê tháng chạy dịch vụ", "Mô tả là cho thuê theo tháng; không ghi lại cụ thể số tiền."),
    "133654043": (16000000, "tin_cho_thue", "CHO THUÊ MITSUBISHI OUTLANDER", "Tiêu đề và mô tả là dịch vụ cho thuê; đơn vị giá không được nêu rõ."),
    "134795430": (11000000, "tin_cho_thue", "Cần cho thuê xe  Innova", "Mô tả ghi cho thuê dài hạn; không ghi lại cụ thể số tiền."),
    "135096462": (13500000, "tin_cho_thue", "Mình cần cho thuê vf5", "Mô tả cho thuê và trả theo tháng; không ghi lại cụ thể số tiền."),
    "136119753": (18500000, "tin_cho_thue", "18.5 triệu/tháng", "Mô tả có mức giá thuê 18,5 triệu/tháng với điều kiện thanh toán."),
    "135054304": (169000000, "gia_tra_truoc", "xe còn NH tầm xem xem 200tr | Trả cho mình 169tr", "Giá lưu là khoản trả người bán; mô tả còn nợ ngân hàng khoảng 200 triệu và có phương án cho thuê. Không suy ra giá tổng chính xác."),
    "135152544": (378000000, "gia_mau_thuan", "Giá bán: 985 triệu | Trả trước từ 280 triệu", "Giá lưu 378 triệu khác giá bán 985 triệu trong mô tả; không đủ căn cứ xác định chính xác ý nghĩa 378 triệu."),
    "135365349": (339000000, "gia_mau_thuan", "giá 359tr", "Giá lưu 339 triệu khác giá 359 triệu trong mô tả; cần đối chiếu lại."),
    "135808114": (125000000, "ban_hoac_thue_chua_ro", "Cần bán hoặc đổi xe", "Tin đồng thời chào bán/đổi và cho thuê; không xác định chắc giá lưu áp dụng cho giao dịch nào."),
    "134968807": (330000000, "gia_khop_mo_ta", "Giá: 330 Triệu", "Giá 330 triệu trong mô tả khớp giá lưu; trả trước 85 triệu là thông tin riêng."),
    "134971644": (320000000, "gia_khop_mo_ta", "Giá: 320 Triệu", "Giá 320 triệu trong mô tả khớp giá lưu; trả trước 80 triệu là thông tin riêng."),
    "135032305": (495000000, "gia_khop_mo_ta", "495 triệu -> còn thương lượng", "Giá 495 triệu trong mô tả khớp giá lưu; trả trước 130 triệu là thông tin riêng."),
    "134629470": (599000000, "gia_ban_chua_xac_nhan", "Trả trước chỉ 89 Triệu", "Giá lưu 599 triệu khác khoản 89 triệu; mô tả lưu không nêu rõ giá tổng để đối chiếu."),
    "135242287": (475000000, "gia_ban_chua_xac_nhan", "Trả trước 160tr nhận xe", "Giá lưu 475 triệu khác khoản 160 triệu; mô tả không nêu rõ giá tổng."),
    "135365723": (625000000, "gia_ban_chua_xac_nhan", "Giá còn thương lượng", "Giá lưu 625 triệu khác khoản trả trước 250 triệu; mô tả không nêu rõ giá tổng."),
    "135412390": (600000000, "gia_ban_chua_xac_nhan", "Trả trước 200Tr | -Sản xuất: 2021", "Giá lưu 600 triệu khác khoản 200 triệu; mô tả không nêu rõ giá tổng. Tiêu đề ghi 2022, mô tả ghi 2021."),
    "135756998": (810000000, "gia_ban_chua_xac_nhan", "Trả Trước 200tr", "Giá lưu 810 triệu khác khoản 200 triệu; mô tả không nêu rõ giá tổng."),
    "134629805": (410000000, "gia_ban_chua_xac_nhan", "Trả trước 125tr", "Giá lưu 410 triệu khác khoản 125 triệu; mô tả không nêu rõ giá tổng."),
    "134637831": (830000000, "gia_ban_chua_xac_nhan", "Trả trước 380 nhận xe", "Tiêu đề không ghi đơn vị cho 380; giá tổng 830 triệu không được nêu lại trong mô tả."),
    "134645348": (410000000, "gia_ban_chua_xac_nhan", "Trả trước 135 triệu", "Giá lưu 410 triệu khác khoản 135 triệu; mô tả không nêu rõ giá tổng."),
    "134645430": (590000000, "gia_ban_chua_xac_nhan", "trả trước 180tr", "Giá lưu 590 triệu khác khoản 180 triệu; mô tả không nêu rõ giá tổng."),
    "134811809": (500000000, "gia_ban_chua_xac_nhan", "150 TRIỆU trả trước", "Giá lưu 500 triệu khác khoản 150 triệu; thông tin hỗ trợ vay không xác minh được giá tổng."),
    "134928964": (455000000, "gia_ban_chua_xac_nhan", "trả trước 180tr", "Giá lưu 455 triệu khác khoản 180 triệu; mô tả không nêu rõ giá tổng."),
    "135252285": (650000000, "gia_ban_chua_xac_nhan", "Trả trước 250tr nhận xe", "Giá lưu 650 triệu khác khoản 250 triệu; mô tả không nêu rõ giá tổng."),
    "135347057": (359000000, "gia_ban_chua_xac_nhan", "trả trước từ 49 triệu", "Giá lưu 359 triệu khác khoản 49 triệu; mô tả không nêu rõ giá tổng."),
    "135398580": (660000000, "gia_ban_chua_xac_nhan", "Trả Trước 250Tr", "Giá lưu 660 triệu khác khoản 250 triệu; mô tả không nêu rõ giá tổng."),
    "135435693": (280000000, "gia_ban_chua_xac_nhan", "Zá: 2xx | Góp Với Shop Trả Trước 150 | Trả Trước 140Tr", "Mô tả nêu giá dạng 2xx và trả trước 150, tiêu đề ghi 140 triệu; không xác minh chính xác giá lưu 280 triệu."),
    "135757094": (835000000, "gia_ban_chua_xac_nhan", "Trả Trước 220tr", "Giá lưu 835 triệu khác khoản 220 triệu; mô tả không nêu rõ giá tổng."),
    "136304200": (1025000000, "gia_ban_chua_xac_nhan", "Trả Trước 300tr", "Giá lưu 1,025 tỷ khác khoản 300 triệu; mô tả không nêu rõ giá tổng."),
}

CATEGORIES = {
    "tin_cho_thue": "Tin cho thuê",
    "gia_tra_truoc": "Giá lưu là khoản trả trước / nhận nợ",
    "gia_mau_thuan": "Giá lưu mâu thuẫn mô tả",
    "ban_hoac_thue_chua_ro": "Bán hoặc thuê, chưa rõ giá",
    "gia_khop_mo_ta": "Giá lưu khớp mô tả",
    "gia_ban_chua_xac_nhan": "Giá tổng chưa xác nhận",
}


def run_review(data_dir=Path("data")):
    dataset = Path(data_dir) / "datasets" / DATASET
    output = Path(data_dir) / "analysis" / DATASET / "rq2_extended"
    candidates = output / "suspect_target_titles.csv"
    result_file = output.parent / "modeling" / "results.json"
    split_file = output.parent / "modeling" / "split.json"
    observations = dataset / "observations.csv"
    manifest = json.loads((dataset / "manifest.json").read_text(encoding="utf-8"))
    original = json.loads(result_file.read_text(encoding="utf-8"))
    split = json.loads(split_file.read_text(encoding="utf-8"))
    raw_meta = next(item for item in manifest["inputs"] if item.get("archived_path") == "inputs/raw/all_sources.csv")
    raw = dataset / raw_meta["archived_path"]
    if (manifest["dataset_id"] != DATASET or sha256_file(observations) != manifest["artifacts"]["observations.csv"]
            or sha256_file(raw) != raw_meta["sha256"] or sha256_file(split_file) != original["metadata"]["split_sha256"]
            or original["metadata"]["dataset_observations_sha256"] != manifest["artifacts"]["observations.csv"]):
        raise ValueError("Dataset, archived raw or original split does not match its recorded hash")
    with candidates.open(encoding="utf-8-sig", newline="") as handle:
        candidates_rows = list(csv.DictReader(handle))
    ids = {row["observation_id"] for row in candidates_rows}
    if len(ids) != 34 or len(candidates_rows) != 34:
        raise ValueError("Expected exactly 34 unique reviewed observations")
    with observations.open(encoding="utf-8-sig", newline="") as handle:
        rows = {row["observation_id"]: row for row in csv.DictReader(handle) if row["observation_id"] in ids}
    if len(rows) != 34 or {r["listing_id"] for r in rows.values()} != set(REVIEWS):
        raise ValueError("Reviewed listing IDs do not match the source dataset")
    keys = {(r["source"], r["listing_id"], r["crawl_time"], r["snapshot_id"]): r["observation_id"] for r in rows.values()}
    if len(keys) != 34:
        raise ValueError("Duplicate archived observation keys")
    archive = {}
    with raw.open(encoding="utf-8-sig", newline="") as handle:
        for line, row in enumerate(csv.DictReader(handle), 2):
            key = tuple(row[col] for col in ("source", "listing_id", "crawl_time", "snapshot_id"))
            if key in keys:
                if keys[key] in archive:
                    raise ValueError("Multiple matching raw observations")
                archive[keys[key]] = (line, row)
    if len(archive) != 34:
        raise ValueError("Could not match every observation to the archived raw")
    reviewed = []
    for candidate in candidates_rows:
        obs = rows[candidate["observation_id"]]
        line, source = archive[candidate["observation_id"]]
        price, category, excerpt, note = REVIEWS[obs["listing_id"]]
        detail = json.loads(source["raw_json"])
        evidence_text = source["title"] + "\n" + (detail.get("description") or "")
        if (obs["source"] != "chotot" or int(obs["price"]) != price or int(source["price"]) != price
                or candidate["price"] != obs["price"] or candidate["title"] != obs["title"]
                or candidate["url"] != obs["url"] or int(obs["source_row"]) != line
                or candidate["observation_id"] not in set(split[candidate["split"]])
                or any(piece not in evidence_text for piece in excerpt.split(" | "))):
            raise ValueError("Stored price, split or evidence mismatch for " + obs["listing_id"])
        reviewed.append({"split": candidate["split"], "listing_id": obs["listing_id"],
                         "observation_id": candidate["observation_id"], "stored_price_vnd": price,
                         "raw_price": source["price_raw"], "category": category, "evidence": excerpt,
                         "interpretation": note, "title": obs["title"], "url": obs["url"],
                         "crawl_time_utc": obs["crawl_time"], "archived_source": raw_meta["archived_path"],
                         "source_row": line})
    csv_path = output / "target_price_34_manual_review.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(reviewed[0]))
        writer.writeheader()
        writer.writerows(reviewed)
    counts = Counter(row["category"] for row in reviewed)
    by_split = {split_name: dict(Counter(row["category"] for row in reviewed if row["split"] == split_name))
                for split_name in ("train", "test")}
    summary = {"dataset_id": DATASET, "count": len(reviewed), "counts": dict(counts), "counts_by_split": by_split,
               "observations_sha256": sha256_file(observations), "archived_raw_sha256": raw_meta["sha256"],
               "split_sha256": sha256_file(split_file), "candidates_sha256": sha256_file(candidates),
               "review_csv_sha256": sha256_file(csv_path), "reviewed_at_utc": datetime.now(timezone.utc).isoformat(),
               "scope": "Manual interpretation of archived title and description; no current website verification."}
    write_json(output / "target_price_34_manual_review_summary.json", summary)
    return reviewed, summary


if __name__ == "__main__":
    _, result = run_review()
    print(json.dumps(result, ensure_ascii=False, indent=2))
