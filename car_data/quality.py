"""Deterministic data-quality audit; no fitting or model selection."""

from collections import Counter
import csv
import json
from pathlib import Path
import statistics

from car_crawler.pipelines.normalizer import SCHEMA
from car_crawler.pipelines.description import description_summary
from car_crawler.pipelines.price import price_summary
from car_data.data import observed_time, verify_dataset, write_json


def read_rows(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def counts(rows, field):
    return dict(sorted(Counter(row.get(field) or "unknown" for row in rows).items()))


def missingness(rows):
    return {field: {"count": sum(row.get(field) in (None, "") for row in rows),
                    "fraction": sum(row.get(field) in (None, "") for row in rows) / len(rows) if rows else None}
            for field in SCHEMA}


def quality_report(folder):
    folder = Path(folder)
    manifest = verify_dataset(folder)
    accepted, excluded = read_rows(folder / "observations.csv"), read_rows(folder / "excluded.csv")
    if (len(accepted) != manifest["accepted"] or len(excluded) != manifest["excluded"] or
            len(accepted) + len(excluded) != manifest["input_observations"]):
        raise ValueError("Dataset row counts do not match manifest")
    reasons = Counter(reason for row in excluded for reason in json.loads(row["reasons"]))
    flags = Counter(flag for row in accepted for flag in json.loads(row["quality_flags"]) if not flag.startswith(("description_filled_", "price_corrected_")))
    summaries = {}
    for field in ("price", "mileage", "year", "car_age", "engine_capacity_l", "seats"):
        effective = "mileage_for_analysis" if field == "mileage" and accepted and "mileage_for_analysis" in accepted[0] else field
        values = [float(row[effective]) for row in accepted if row.get(effective)]
        summaries[field] = {"count": len(values), "min": min(values), "max": max(values),
                            "mean": statistics.mean(values), "median": statistics.median(values)} if values else {"count": 0}
    observed = [observed_time(row["crawl_time"]) for row in accepted]
    return {"dataset_id": manifest["dataset_id"], "input_observations": len(accepted) + len(excluded),
            "inputs_archived": all(source.get("archived_path") for source in manifest["inputs"]),
            "accepted": len(accepted), "excluded": len(excluded), "policy": manifest["policy"],
            "distinct_listings": len({(row["source"], row["listing_id"]) for row in accepted}),
            "distinct_groups": len({row["group_id"] for row in accepted}),
            "excluded_by_reason": dict(sorted(reasons.items())), "review_flags": dict(sorted(flags.items())),
            "description_recovery": description_summary({**row, "quality_flags": json.loads(row["quality_flags"])} for row in accepted),
            "mileage_review": {"status": counts(accepted, "mileage_status"),
                               "estimated": sum(bool(row.get("mileage_estimated")) for row in accepted)},
            "price_checks": price_summary({**row, "quality_flags": json.loads(row["quality_flags"])} for row in accepted + excluded),
            "missingness": missingness(accepted), "input_missingness": missingness(accepted + excluded),
            "coverage": {field: counts(accepted, field) for field in
                         ("source", "brand", "model", "year", "location", "body_type", "seats", "fuel", "seller_type")},
            "numeric_summary": summaries,
            "observation_time": {"min": min(observed).isoformat() if observed else None,
                                 "max": max(observed).isoformat() if observed else None},
            "limitations": ["Dataset preparation only: no model has been trained or evaluated.",
                            "Groups identify source/listing IDs; cross-listing vehicle matching is not implemented.",
                            "Data-quality summaries are not evidence of model accuracy or market coverage.",
                            "Electric engine capacity is not applicable, although its CSV cell is empty."]}


def markdown_report(report):
    lines = ["# Báo cáo chất lượng dữ liệu xe cũ", "", f"Dataset: `{report['dataset_id']}`", "",
             f"- Quan sát đầu vào: {report['input_observations']}", f"- Mẫu xe cũ 4–9 chỗ được giữ: {report['accepted']}",
             f"- Quan sát bị loại: {report['excluded']}", f"- Nhóm tin riêng biệt: {report['distinct_groups']}", "",
             "## Lý do loại", "", "Một quan sát có thể có nhiều lý do; tổng số lý do có thể lớn hơn số quan sát bị loại.", "",
             "| Lý do | Số quan sát |", "| --- | ---: |"]
    lines.extend(f"| {reason} | {count} |" for reason, count in report["excluded_by_reason"].items())
    lines.extend(["", "## Cờ cần rà soát trên mẫu được giữ", "", "| Cờ | Số mẫu |", "| --- | ---: |"])
    lines.extend(f"| {flag} | {count} |" for flag, count in report["review_flags"].items())
    lines.extend(["", "## Kilomet cho EDA", "", "Giữ kilomet nguồn; số 0 chưa xác minh, số mâu thuẫn và các trường hợp cần rà soát không được đưa vào thống kê kilomet. Ước lượng trung vị được lưu riêng, không thay kilomet nguồn.", "", "| Trạng thái | Số tin |", "| --- | ---: |"])
    lines.extend(f"| {status} | {count} |" for status, count in report.get("mileage_review", {}).get("status", {}).items())
    lines.append(f"\nSố tin có kilomet ước lượng riêng: {report.get('mileage_review', {}).get('estimated', 0)}.")
    lines.extend(["", "`older_vehicle_low_mileage`: tuổi xe >= 2 và kilomet < 1.000. Giữ nguyên giá trị nguồn, không tự nhân kilomet.",
                  "", "## Bổ sung từ mô tả", "", "Chỉ bổ sung trường thiếu từ thông tin rõ nghĩa. Kilomet 0 của xe cũ có thể được bổ sung từ mô tả có đơn vị rõ ràng. Giá trị dương có sẵn được giữ khi mâu thuẫn.",
                  "Chi tiết từng phép bổ sung và mâu thuẫn: `description_audit.csv` (nếu phiên bản có).",
                  "", "| Trường | Số tin được bổ sung |", "| --- | ---: |",
                  *(f"| {field} | {count} |" for field, count in report.get("description_recovery", {}).get("filled_by_field", {}).items()),
                  "", "## Dữ liệu thiếu trong tập được giữ", "", "| Trường | Số thiếu | Tỷ lệ |", "| --- | ---: | ---: |"])
    for field, value in report["missingness"].items():
        fraction = f"{value['fraction']:.1%}" if value["fraction"] is not None else "N/A"
        lines.append(f"| {field} | {value['count']} | {fraction} |")
    for field, values in report["coverage"].items():
        lines.extend(["", f"## Độ phủ: {field}", "", "| Giá trị | Số mẫu |", "| --- | ---: |"])
        lines.extend(f"| {str(value).replace('|', '/')} | {count} |" for value, count in values.items())
    lines.extend(["", "## Rà soát giá", "",
                  "Ngưỡng rà soát: dưới 10 triệu hoặc trên 100 tỷ VND; đây là chính sách kiểm tra, không phải giới hạn giá thị trường.",
                  "Giá ngoài ngưỡng chỉ được sửa khi mô tả ghi rõ một giá bán tổng phù hợp. Giá chưa xác minh được loại khỏi tập phân tích và giữ trong excluded.csv.",
                  "Xe hỏng/bán xác giá thấp được giữ và gắn cờ; giá xe sang cao trong ngưỡng không tự bị hạ xuống.",
                  "Chi tiết giá trước/sau, bằng chứng và lý do: price_audit.csv.", "",
                  "| Cờ giá | Số quan sát |", "| --- | ---: |"])
    lines.extend(f"| {flag} | {count} |" for flag, count in report.get("price_checks", {}).get("flags", {}).items())
    lines.extend(["", "## Giới hạn", ""])
    lines.extend("- " + text for text in report["limitations"])
    return "\n".join(lines) + "\n"


def write_quality(folder):
    folder = Path(folder)
    report = quality_report(folder)
    write_json(folder / "quality.json", report)
    (folder / "quality.md").write_text(markdown_report(report), encoding="utf-8")
    return report
