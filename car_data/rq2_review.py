"""Descriptive RQ2 error diagnostics on the already-used original test set."""

from pathlib import Path
import json
import os

import joblib
import numpy as np
import pandas as pd

from car_data.data import sha256_file
from car_data.modeling import FEATURES, MedianBaseline, load_data, metrics, write_json

TARGET_WARNING = r"(?i)cho\s+thuê|cho\s+thue|thuê\s+xe|thue\s+xe|trả\s*trước|tra\s*truoc"


def group_metrics(frame, column, minimum=100):
    """Return group sizes and both predictors' errors, omitting small groups."""
    output = []
    for label, group in frame.groupby(column, observed=True, dropna=False, sort=False):
        if len(group) < minimum:
            continue
        actual = group.price.to_numpy(dtype=float)
        model_error = np.abs(group.predicted_vnd.to_numpy(dtype=float) - actual)
        baseline_error = np.abs(group.baseline_vnd.to_numpy(dtype=float) - actual)
        model_pct = model_error / actual * 100
        baseline_pct = baseline_error / actual * 100
        output.append({"group": str(label), "n": len(group),
                       "mae_million_vnd": float(model_error.mean() / 1e6),
                       "mape_pct": float(model_pct.mean()), "mdape_pct": float(np.median(model_pct)),
                       "baseline_mae_million_vnd": float(baseline_error.mean() / 1e6),
                       "baseline_mape_pct": float(baseline_pct.mean()),
                       "baseline_mdape_pct": float(np.median(baseline_pct)),
                       "median_actual_million_vnd": float(group.price.median() / 1e6)})
    return sorted(output, key=lambda row: (-row["n"], row["group"]))


def build_diagnostics(frame, minimum=100):
    frame = frame.copy()
    frame["age_band"] = pd.cut(frame.car_age, [-1, 5, 10, 15, np.inf],
                               labels=["0–5", "6–10", "11–15", "16+"], include_lowest=True)
    frame["mileage_availability"] = np.where(frame.mileage_for_analysis.notna(), "Có km hợp lệ", "Thiếu km hợp lệ")
    frame["price_band"] = pd.cut(frame.price, [0, 500e6, 1e9, 2e9, np.inf],
                                 labels=["Dưới 500 triệu", "500 triệu–dưới 1 tỷ",
                                         "1 tỷ–dưới 2 tỷ", "Từ 2 tỷ"], right=False)
    frame["absolute_error"] = (frame.predicted_vnd - frame.price).abs()
    frame["absolute_percentage_error"] = frame.absolute_error / frame.price * 100
    frame["signed_error"] = frame.predicted_vnd - frame.price
    frame["suspect_target_title"] = frame.title.fillna("").str.contains(TARGET_WARNING, regex=True)
    quantiles = frame.absolute_percentage_error.quantile([.5, .75, .9, .95])
    return {
        "n": len(frame),
        "groups": {name: group_metrics(frame, name, minimum) for name in
                   ("price_band", "age_band", "mileage_availability", "source", "brand")},
        "group_minimum_n": minimum,
        "absolute_percentage_error_quantiles_pct": {str(int(k * 100)): float(v) for k, v in quantiles.items()},
        "within_10_pct": float((frame.absolute_percentage_error <= 10).mean() * 100),
        "within_20_pct": float((frame.absolute_percentage_error <= 20).mean() * 100),
        "overestimate_fraction_pct": float((frame.signed_error > 0).mean() * 100),
        "mae_contribution_top_1pct": float(frame.absolute_error.nlargest(max(1, int(np.ceil(len(frame)*.01)))).sum()
                                           / frame.absolute_error.sum() * 100) if frame.absolute_error.sum() else 0.0,
        "target_title_screen": {"test_flagged": int(frame.suspect_target_title.sum()),
                                "test_not_flagged": int((~frame.suspect_target_title).sum()),
                                "rule": "Simple title keyword screen; requires manual verification.",
                                "flagged": metrics(frame.loc[frame.suspect_target_title, "price"],
                                                   frame.loc[frame.suspect_target_title, "predicted_vnd"])
                                if frame.suspect_target_title.sum() >= 2 else None,
                                "unflagged": metrics(frame.loc[~frame.suspect_target_title, "price"],
                                                     frame.loc[~frame.suspect_target_title, "predicted_vnd"])
                                if (~frame.suspect_target_title).sum() >= 2 else None,
                                "unflagged_baseline": metrics(frame.loc[~frame.suspect_target_title, "price"],
                                                              frame.loc[~frame.suspect_target_title, "baseline_vnd"])
                                if (~frame.suspect_target_title).sum() >= 2 else None},
    }, frame


def create_figure(summary, out):
    os.environ.setdefault("MPLCONFIGDIR", str(out / ".mpl-cache"))
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    bands = summary["groups"]["price_band"]
    positions = np.arange(len(bands))
    axes[0].bar(positions - .2, [g["mae_million_vnd"] for g in bands], .4, label="Mô hình", color="#147d8b")
    axes[0].bar(positions + .2, [g["baseline_mae_million_vnd"] for g in bands], .4, label="Trung vị", color="#748fa8")
    axes[0].set_xticks(positions, [g["group"] for g in bands], rotation=18, ha="right", fontsize=8)
    axes[0].set(title="MAE theo khoảng giá rao", ylabel="Triệu đồng")
    axes[0].legend()
    qs = summary["absolute_percentage_error_quantiles_pct"]
    axes[1].bar(["50%", "75%", "90%", "95%"], [qs[k] for k in ("50", "75", "90", "95")], color="#147d8b")
    axes[1].set(title="Phân vị sai số tương đối tuyệt đối", xlabel="Phân vị", ylabel="Sai số (%)")
    fig.suptitle("RQ2 · Phân tích thăm dò trên tập test gốc")
    fig.tight_layout()
    fig.savefig(out / "rq2_error_overview.png", dpi=150)
    plt.close(fig)


def run_rq2_review(data_dir, dataset_id):
    data, manifest = load_data(data_dir, dataset_id)
    root = Path(data_dir).resolve() / "analysis" / dataset_id
    model_dir = root / "modeling"
    result_path, split_path = model_dir / "results.json", model_dir / "split.json"
    predictions_path, model_path = model_dir / "test_predictions.csv", model_dir / "model.joblib"
    results = json.loads(result_path.read_text(encoding="utf-8"))
    split = json.loads(split_path.read_text(encoding="utf-8"))
    meta = results["metadata"]
    if (meta["dataset_id"] != dataset_id or
            meta["dataset_observations_sha256"] != manifest["artifacts"]["observations.csv"] or
            meta["split_sha256"] != sha256_file(split_path) or
            meta["model_sha256"] != sha256_file(model_path)):
        raise ValueError("Model, dataset or split does not match the original report")
    train_ids, test_ids = set(split["train"]), set(split["test"])
    if (len(train_ids) != len(split["train"]) or len(test_ids) != len(split["test"]) or
            train_ids & test_ids or train_ids | test_ids != set(data.observation_id)):
        raise ValueError("Original split does not partition the dataset")
    pred = pd.read_csv(predictions_path, dtype={"observation_id": str})
    if (pred.observation_id.duplicated().any() or set(pred.observation_id) != test_ids or
            len(pred) != len(test_ids)):
        raise ValueError("Predictions do not match original test observations")
    test = data.loc[data.observation_id.isin(test_ids)].merge(pred, on="observation_id", validate="one_to_one")
    train = data.loc[data.observation_id.isin(train_ids)]
    for column in ("actual_vnd", "predicted_vnd", "baseline_vnd"):
        if not np.isfinite(test[column]).all() or (test[column] <= 0).any():
            raise ValueError("Predictions contain invalid prices")
    if not np.allclose(test.price, test.actual_vnd, rtol=0, atol=.01):
        raise ValueError("Prediction targets do not match dataset prices")
    model = joblib.load(model_path)
    calculated = np.exp(np.clip(model.predict(test[FEATURES]), 0, 30))
    baseline = MedianBaseline().fit(train).predict(test)
    if not (np.allclose(calculated, test.predicted_vnd, rtol=1e-8, atol=.05) and
            np.allclose(baseline, test.baseline_vnd, rtol=1e-8, atol=.05)):
        raise ValueError("Saved predictions do not match the original model and baseline")
    for key, values in (("test_selected", test.predicted_vnd), ("test_baseline", test.baseline_vnd)):
        observed = metrics(test.price, values)
        if any(not np.isclose(observed[k], results["rq2"][key][k], rtol=1e-8, atol=1e-8) for k in observed):
            raise ValueError("Recomputed metrics do not match the original report")
    summary, enriched = build_diagnostics(test)
    summary["target_title_screen"]["train_flagged"] = int(train.title.fillna("").str.contains(TARGET_WARNING, regex=True).sum())
    summary.update({"dataset_id": dataset_id, "dataset_sha256": meta["dataset_observations_sha256"],
                    "split_sha256": meta["split_sha256"], "model_sha256": meta["model_sha256"],
                    "results_sha256": sha256_file(result_path), "predictions_sha256": sha256_file(predictions_path),
                    "selected_model": results["rq2"]["selected_model"],
                    "notes": ["Descriptive post-hoc analysis on an already examined test set.",
                              "Groups are observational and may have different price and vehicle composition.",
                              "High prediction error does not by itself establish incorrect source data.",
                              "Possible cross-source duplicates remain; asking prices are not transactions."]})
    out = root / "rq2_extended"
    out.mkdir(parents=True, exist_ok=True)
    columns = ["observation_id", "source", "title", "brand", "model", "year", "car_age", "mileage_for_analysis",
               "price", "predicted_vnd", "baseline_vnd", "absolute_error", "absolute_percentage_error",
               "suspect_target_title", "url"]
    extremes = pd.concat([enriched.nlargest(30, "absolute_error"), enriched.nlargest(30, "absolute_percentage_error")])
    extremes = extremes.drop_duplicates("observation_id")[columns]
    extremes.to_csv(out / "large_errors_review.csv", index=False, encoding="utf-8-sig")
    flagged_test = enriched.loc[enriched.suspect_target_title, ["observation_id", "source", "title", "price", "url"]].copy()
    flagged_test["split"] = "test"
    flagged_train = train.loc[train.title.fillna("").str.contains(TARGET_WARNING, regex=True),
                              ["observation_id", "source", "title", "price", "url"]].copy()
    flagged_train["split"] = "train"
    pd.concat([flagged_test, flagged_train], ignore_index=True).to_csv(
        out / "suspect_target_titles.csv", index=False, encoding="utf-8-sig")
    create_figure(summary, out)
    # Write the JSON last: it is the completion marker for the analysis.
    write_json(out / "rq2_extended.json", summary)
    return out, summary
