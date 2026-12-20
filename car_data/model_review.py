"""Additional sensitivity checks; candidate matches are not confirmed vehicles."""

from pathlib import Path
import json
import numpy as np
import pandas as pd

from car_data.modeling import (FEATURES, SEED, MedianBaseline, candidate_groups, load_data,
                               make_model, metrics, write_json)


def run_review(data_dir, dataset_id):
    data, _ = load_data(data_dir, dataset_id)
    out = Path(data_dir).resolve() / "analysis" / dataset_id / "modeling"
    results = json.loads((out / "results.json").read_text(encoding="utf-8"))
    split = json.loads((out / "split.json").read_text(encoding="utf-8"))
    groups, candidate_index = candidate_groups(data)
    if len(candidate_index):
        candidates = data.loc[candidate_index, ["observation_id", "source", "title", "brand", "model", "year",
                                               "mileage_for_analysis", "location", "url"]].copy()
        candidates["candidate_group"] = groups.loc[candidate_index]
        unique_groups = pd.Series(candidates.candidate_group.unique()).sample(
            n=min(50, candidates.candidate_group.nunique()), random_state=SEED)
        sample = candidates[candidates.candidate_group.isin(unique_groups)].sort_values("candidate_group")
        sample["review_label"] = ""
        sample["review_note"] = ""
        sample.to_csv(out / "candidate_review_random.csv", index=False)
    train = data.loc[data.observation_id.isin(split["train"])].copy()
    test = data.loc[data.observation_id.isin(split["test"])].copy()
    age = train.groupby("car_age").price.agg(["size", "median"])
    age = age.loc[(age["size"] >= 30) & (age.index <= 30)].reset_index()
    age["median_log_price"] = np.log(age["median"])
    age.to_csv(out / "age_median.csv", index=False)
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(age.car_age, age.median_log_price, marker="o", color="#147d8b")
    ax.set(xlabel="Car age (years)", ylabel="Median log asking price", title="Median asking price by age (training data)")
    fig.tight_layout()
    fig.savefig(out / "age_median_log_price.png", dpi=140)
    plt.close(fig)
    lower, upper = train.price.quantile([.01, .99])
    trimmed = train.loc[train.price.between(lower, upper)]
    model = make_model(results["rq2"]["selected_model"], "cpu")
    model.fit(trimmed[FEATURES], np.log(trimmed.price))
    predicted = np.exp(np.clip(model.predict(test[FEATURES]), 0, 30))
    sensitivity = {"training_price_bounds_vnd": [float(lower), float(upper)], "training_rows": len(trimmed),
                   "test_all_rows": metrics(test.price, predicted),
                   "comparison_untrimmed": results["rq2"]["test_selected"],
                   "note": "Exploratory sensitivity analysis only; model selection remains fixed. Test set is unchanged."}
    dates = pd.to_datetime(data.first_seen_at, errors="coerce", utc=True)
    complete = dates.notna()
    if complete.sum() < 20:
        temporal = {"available": False, "reason": "Insufficient first_seen_at dates"}
    else:
        cutoff = dates.loc[complete].quantile(.8)
        train_mask = complete & (dates <= cutoff)
        test_mask = complete & (dates > cutoff)
        seen_groups = set(groups.loc[train_mask])
        overlap = test_mask & groups.isin(seen_groups)
        test_mask &= ~overlap
        earlier, later = data.loc[train_mask], data.loc[test_mask]
        if len(earlier) < 20 or len(later) < 2:
            temporal = {"available": False, "reason": "Insufficient data after group overlap removal"}
        else:
            model = make_model(results["rq2"]["selected_model"], "cpu")
            model.fit(earlier[FEATURES], np.log(earlier.price))
            pred = np.exp(np.clip(model.predict(later[FEATURES]), 0, 30))
            temporal = {"available": True, "cutoff_utc": cutoff.isoformat(), "train": len(earlier), "test": len(later),
                        "test_removed_candidate_overlap": int(overlap.sum()), "model": metrics(later.price, pred),
                        "baseline": metrics(later.price, MedianBaseline().fit(earlier).predict(later)),
                        "note": "Short observed period; group matching is incomplete. Exploratory, not future performance guarantee."}
    output = {"candidate_groups": int(groups.loc[candidate_index].nunique()), "candidate_rows": len(candidate_index),
              "candidate_review_status": "sample generated; manual confirmation still required",
              "age_median": [{"age": float(r.car_age), "n": int(r['size']), "median_vnd": float(r['median'])} for _, r in age.iterrows()],
              "price_sensitivity": sensitivity, "temporal_split": temporal}
    write_json(out / "review_metrics.json", output)
    return output
