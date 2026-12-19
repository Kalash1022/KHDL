"""Descriptive statistics and plots; no imputation or supervised learning."""

from collections import Counter
from pathlib import Path
import os

from car_crawler.pipelines.csv_writer import atomic_csv
from car_data.data import verify_dataset, write_json
from car_data.quality import read_rows


def explore(dataset_dir, output_root):
    import numpy as np

    dataset_dir = Path(dataset_dir)
    manifest = verify_dataset(dataset_dir)
    rows = read_rows(dataset_dir / "observations.csv")
    if not rows:
        raise ValueError("Dataset is empty")
    destination = Path(output_root).resolve() / manifest["dataset_id"]
    destination.mkdir(parents=True, exist_ok=True)
    fields = ("price", "year", "car_age", "mileage", "engine_capacity_l", "seats")
    numeric = {field: np.array([float(row[field]) if row.get(field) not in (None, "")
                               else np.nan for row in rows]) for field in fields}
    if "mileage_for_analysis" in rows[0]:
        numeric["mileage"] = np.array([float(row["mileage_for_analysis"]) if row.get("mileage_for_analysis") not in (None, "") else np.nan for row in rows])
    statistics = []
    for field, values in numeric.items():
        present = values[np.isfinite(values)]
        statistics.append({"field": field, "present": len(present),
                           "missing": len(rows) - len(present),
                           **{name: float(function(present)) if len(present) else None
                              for name, function in (("min", np.min), ("median", np.median),
                                                     ("mean", np.mean), ("max", np.max))}})
    atomic_csv(destination / "numeric_summary.csv", list(statistics[0]), statistics)
    missingness = [{"field": field, "missing": sum(row.get(field) in (None, "") for row in rows),
                    "total": len(rows)} for field in rows[0]]
    atomic_csv(destination / "missingness.csv", list(missingness[0]), missingness)
    for field in ("brand", "model", "year", "location", "fuel", "body_type"):
        groups = Counter(row.get(field) or "unknown" for row in rows)
        atomic_csv(destination / (field + "_counts.csv"), (field, "count"),
                   ({field: value, "count": count} for value, count in groups.most_common()))
    os.environ.setdefault("MPLCONFIGDIR", str(destination / ".matplotlib"))
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    figure, axes = plt.subplots(1, 2, figsize=(12, 4.3))
    axes[0].hist(numeric["price"] / 1_000_000, bins=30, color="#137c8b")
    axes[0].set(title="Asking price distribution", xlabel="Million VND", ylabel="Listings")
    axes[1].scatter(numeric["car_age"], numeric["price"] / 1_000_000, s=12, alpha=.5)
    axes[1].set(title="Age and asking price", xlabel="Car age (years)", ylabel="Million VND")
    figure.tight_layout()
    figure.savefig(destination / "price_and_age.png", dpi=160)
    plt.close(figure)
    report = {"dataset_id": manifest["dataset_id"], "rows": len(rows),
              "output_dir": str(destination), "numeric_summary": statistics,
              "note": "Descriptive analysis only. Mileage uses observed values passing review; missing and estimated values are not substituted."}
    write_json(destination / "eda.json", report)
    return report
