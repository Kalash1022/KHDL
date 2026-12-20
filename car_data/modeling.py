"""Reproducible research on asking prices; never changes source datasets."""

from __future__ import annotations

import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import tempfile
import time
import math

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, median_absolute_error, r2_score
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from car_data.data import SAFE_ID, sha256_file

NUMERIC = ["car_age", "mileage_for_analysis"]
CATEGORICAL = ["brand", "model", "fuel", "transmission", "body_type", "origin"]
FEATURES = NUMERIC + CATEGORICAL
SEED = 42


def write_json(path, value):
    path = Path(path)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
            temp = Path(handle.name)
            json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
        os.replace(temp, path)
    except BaseException:
        if temp is not None:
            temp.unlink(missing_ok=True)
        raise


def load_data(data_dir, dataset_id):
    if not SAFE_ID.fullmatch(dataset_id):
        raise ValueError("Invalid dataset ID")
    folder = Path(data_dir).resolve() / "datasets" / dataset_id
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("dataset_id") != dataset_id:
        raise ValueError("Dataset ID mismatch")
    source = folder / "observations.csv"
    if sha256_file(source) != manifest.get("artifacts", {}).get("observations.csv"):
        raise ValueError("Dataset observations hash mismatch")
    data = pd.read_csv(source, low_memory=False, dtype={"observation_id": str, "group_id": str})
    required = set(FEATURES + ["price", "year", "source", "group_id", "observation_id", "location", "url"])
    missing = required - set(data.columns)
    if missing:
        raise ValueError("Dataset lacks required columns: " + ", ".join(sorted(missing)))
    for col in NUMERIC + ["price", "year"]:
        data[col] = pd.to_numeric(data[col], errors="coerce")
    data = data.loc[data.price.notna() & (data.price > 0) & data.car_age.notna()].copy()
    if data.group_id.isna().any() or data.observation_id.isna().any() or data.observation_id.duplicated().any():
        raise ValueError("Missing or duplicate observation identifiers")
    for col in CATEGORICAL:
        data[col] = data[col].fillna("__MISSING__").astype(str)
    return data.reset_index(drop=True), manifest


def candidate_groups(data):
    """Conservatively group possible cross-source duplicates without using price.

    A matching key is not proof of identity. Only exact non-rounded observed
    mileages with complete fields qualify; other listings retain their group ID.
    """
    keycols = ["brand", "model", "year", "fuel", "location", "mileage_for_analysis"]
    valid = data[keycols].notna().all(axis=1) & (data.mileage_for_analysis > 0)
    valid &= data.mileage_for_analysis.mod(1000).ne(0)
    for col in ["brand", "model", "fuel", "location"]:
        valid &= data[col].astype(str).str.strip().ne("") & data[col].astype(str).ne("__MISSING__")
    work = data.loc[valid, keycols + ["source"]].copy()
    for col in ["brand", "model", "fuel", "location"]:
        work[col] = work[col].astype(str).str.strip().str.casefold()
    source_count = work.groupby(keycols, dropna=False)["source"].transform("nunique")
    matches = work.loc[source_count > 1]
    groups = data.group_id.astype(str).copy()
    if not matches.empty:
        hashed = pd.util.hash_pandas_object(matches[keycols], index=False).astype(str)
        groups.loc[matches.index] = "candidate_" + hashed
    return groups, matches.index


def make_split(data, groups):
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=SEED)
    train, test = next(splitter.split(data, groups=groups))
    folds = list(GroupKFold(n_splits=5).split(data.iloc[train], groups=groups.iloc[train]))
    if set(groups.iloc[train]) & set(groups.iloc[test]):
        raise ValueError("Split groups overlap")
    return train, test, folds


def make_model(kind, device="cpu"):
    numeric = Pipeline([("impute", SimpleImputer(strategy="median", add_indicator=True)),
                        ("scale", StandardScaler())])
    categorical = OneHotEncoder(handle_unknown="ignore", min_frequency=20, max_categories=80,
                                sparse_output=False, dtype=np.float32)
    prep = ColumnTransformer([("numbers", numeric, NUMERIC), ("categories", categorical, CATEGORICAL)],
                             sparse_threshold=0)
    if kind == "ridge":
        reg = Ridge(alpha=10.0)
    elif kind == "hist_gradient_boosting":
        reg = HistGradientBoostingRegressor(max_iter=120, max_leaf_nodes=25, l2_regularization=1.0,
                                            random_state=SEED, early_stopping=False)
    elif kind == "xgboost":
        from xgboost import XGBRegressor
        reg = XGBRegressor(n_estimators=160, max_depth=6, learning_rate=.08, tree_method="hist",
                           device=device, random_state=SEED, n_jobs=4)
    else:
        raise ValueError("Unknown model")
    return Pipeline([("prepare", prep), ("model", reg)])


class MedianBaseline:
    def fit(self, data):
        self.tables = []
        for keys in (["brand", "model", "year"], ["brand", "model"], ["brand"]):
            values = data.groupby(keys, dropna=False).price.agg(["median", "size"])
            self.tables.append((keys, values.loc[values['size'] >= 10, 'median']))
        self.global_median = float(data.price.median())
        return self

    def predict(self, data):
        result = np.full(len(data), np.nan)
        for keys, table in self.tables:
            if len(keys) == 1:
                lookup = pd.Index(data[keys[0]])
            else:
                lookup = pd.MultiIndex.from_frame(data[keys])
            values = table.reindex(lookup).to_numpy(dtype=float)
            result = np.where(np.isnan(result), values, result)
        return np.where(np.isnan(result), self.global_median, result)


def metrics(actual, prediction):
    actual = np.asarray(actual, dtype=float)
    prediction = np.maximum(np.asarray(prediction, dtype=float), 1.0)
    ape = np.abs(actual - prediction) / actual * 100
    return {"n": int(len(actual)), "mae_million_vnd": float(mean_absolute_error(actual, prediction) / 1e6),
            "mape_pct": float(ape.mean()), "mdape_pct": float(np.median(ape)),
            "r2_log": float(r2_score(np.log(actual), np.log(prediction)))}


def run_rq2(data, train, test, folds, out, device="cpu"):
    train_df, test_df = data.iloc[train], data.iloc[test]
    scores = {"baseline": [], "ridge": [], "hist_gradient_boosting": [], "xgboost": []}
    for fold_no, (fit_idx, val_idx) in enumerate(folds, 1):
        fit, val = train_df.iloc[fit_idx], train_df.iloc[val_idx]
        print(f"Cross-validation {fold_no}/{len(folds)}", flush=True)
        baseline = MedianBaseline().fit(fit)
        scores["baseline"].append(metrics(val.price, baseline.predict(val)))
        for kind in ("ridge", "hist_gradient_boosting", "xgboost"):
            print(f"  Fitting {kind} ({device if kind == 'xgboost' else 'cpu'})", flush=True)
            model = make_model(kind, device)
            model.fit(fit[FEATURES], np.log(fit.price))
            prediction = np.exp(np.clip(model.predict(val[FEATURES]), 0, 30))
            scores[kind].append(metrics(val.price, prediction))
    # Choose only from CV; the untouched test set is evaluated once afterwards.
    best = min(("ridge", "hist_gradient_boosting", "xgboost"), key=lambda k: np.mean([s["mae_million_vnd"] for s in scores[k]]))
    model = make_model(best, device).fit(train_df[FEATURES], np.log(train_df.price))
    prediction = np.exp(np.clip(model.predict(test_df[FEATURES]), 0, 30))
    baseline_prediction = MedianBaseline().fit(train_df).predict(test_df)
    bands = {}
    for low, high, label in [(0, 5e8, "under_500m"), (5e8, 1e9, "500m_1b"), (1e9, 2e9, "1b_2b"), (2e9, np.inf, "over_2b")]:
        mask = (test_df.price.to_numpy() >= low) & (test_df.price.to_numpy() < high)
        if mask.sum() >= 2:
            bands[label] = metrics(test_df.price.to_numpy()[mask], prediction[mask])
    summary = {"selection_metric": "mean validation MAE in million VND", "cross_validation": scores,
               "selected_model": best, "test_baseline": metrics(test_df.price, baseline_prediction),
               "test_selected": metrics(test_df.price, prediction), "test_price_bands": bands}
    summary["mape_improvement_pp"] = summary["test_baseline"]["mape_pct"] - summary["test_selected"]["mape_pct"]
    summary["h2_mape_improvement_at_least_5pp"] = summary["mape_improvement_pp"] >= 5
    write_json(out / "rq2_metrics.json", summary)
    joblib.dump(model, out / "model.joblib", compress=3)
    pd.DataFrame({"observation_id": test_df.observation_id, "actual_vnd": test_df.price,
                  "predicted_vnd": prediction, "baseline_vnd": baseline_prediction}).to_csv(out / "test_predictions.csv", index=False)
    return model, summary


def run_rq1(data, train, out):
    import statsmodels.formula.api as smf

    frame = data.iloc[train].copy()
    counts = frame.brand.value_counts()
    frame = frame.loc[frame.brand.isin(counts[counts >= 300].index) & frame.mileage_for_analysis.notna()].copy()
    if len(frame) < 50:
        raise ValueError("Not enough complete training observations for RQ1")
    frame["log_price"] = np.log(frame.price)
    frame["log_mileage"] = np.log1p(frame.mileage_for_analysis)
    formula = "log_price ~ car_age + log_mileage + C(brand) + C(fuel) + C(transmission) + C(body_type) + C(origin)"
    fitted = smf.ols(formula, data=frame).fit(cov_type="HC3")
    beta = float(fitted.params["car_age"])
    low, high = (float(x) for x in fitted.conf_int().loc["car_age"])
    selected_brands = list(frame.brand.value_counts().head(5).index)
    frame["brand_top"] = frame.brand.where(frame.brand.isin(selected_brands), "Other")
    interaction = smf.ols("log_price ~ car_age * C(brand_top) + log_mileage + C(fuel) + C(transmission) + C(body_type) + C(origin)", data=frame).fit(cov_type="HC3")
    slopes = []
    for brand in selected_brands:
        sample = frame.loc[frame.brand_top == brand].iloc[[0]].copy()
        later = sample.copy()
        later["car_age"] += 1
        slope = float(interaction.predict(later).iloc[0] - interaction.predict(sample).iloc[0])
        slopes.append({"brand": brand, "n": int((frame.brand_top == brand).sum()), "slope": slope,
                       "association_pct": float((math.exp(slope) - 1) * 100)})
    groups = {"age": "car_age", "mileage": "log_mileage", "brand": "C(brand)",
              "fuel": "C(fuel)", "transmission": "C(transmission)", "body_type": "C(body_type)", "origin": "C(origin)"}
    terms = ["car_age", "log_mileage", "C(brand)", "C(fuel)", "C(transmission)", "C(body_type)", "C(origin)"]
    drop = []
    for label, term in groups.items():
        reduced = smf.ols("log_price ~ " + " + ".join(x for x in terms if x != term), data=frame).fit()
        drop.append({"feature": label, "delta_r2": float(fitted.rsquared - reduced.rsquared)})
    report = {"n": len(frame), "beta_age": beta, "confidence_interval_beta": [low, high],
              "association_pct_per_year": (math.exp(beta) - 1) * 100,
              "confidence_interval_pct": [(math.exp(low) - 1) * 100, (math.exp(high) - 1) * 100],
              "r2": float(fitted.rsquared), "standard_errors": "HC3", "brand_slopes": slopes,
              "drop_group_r2": drop,
              "interpretation": "Conditional association in asking prices, not causal depreciation; complete-mileage training observations only."}
    write_json(out / "rq1_metrics.json", report)
    return report


def interpret_model(model, data, test, out):
    # Freeze test evaluation: importance describes this selected model only.
    sample = data.iloc[test].sample(n=min(2000, len(test)), random_state=SEED).copy()
    x = sample[FEATURES].copy()
    actual = sample.price.to_numpy()
    original = np.exp(np.clip(model.predict(x), 0, 30))
    base = mean_absolute_error(actual, original) / 1e6
    rng = np.random.default_rng(SEED)
    groups = {"age_mileage": ["car_age", "mileage_for_analysis"], "brand_model": ["brand", "model"],
              "fuel": ["fuel"], "transmission": ["transmission"], "body_type": ["body_type"], "origin": ["origin"]}
    importance = []
    for label, columns in groups.items():
        changes = []
        for _ in range(3):
            permuted = x.copy()
            indices = rng.permutation(len(x))
            for col in columns:
                permuted[col] = x[col].to_numpy()[indices]
            predicted = np.exp(np.clip(model.predict(permuted), 0, 30))
            changes.append(float(mean_absolute_error(actual, predicted) / 1e6 - base))
        importance.append({"feature": label, "mae_increase_million_vnd": float(np.mean(changes))})
    curves = {}
    for col in NUMERIC:
        values = x[col].dropna()
        grid = np.unique(np.quantile(values, np.linspace(.05, .95, 12)))
        small = x.sample(n=min(500, len(x)), random_state=SEED)
        curve = []
        for value in grid:
            changed = small.copy()
            changed[col] = value
            curve.append({"value": float(value), "mean_prediction_vnd": float(np.exp(np.clip(model.predict(changed), 0, 30)).mean())})
        curves[col] = curve
    report = {"sample_size": len(sample), "permutation_importance": importance, "partial_dependence": curves,
              "note": "Model-dependent associations, not causal effects. Correlated features may distort importance and PDP."}
    write_json(out / "model_interpretation.json", report)
    return report


def create_plots(rq1, rq2, interpretation, out):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    bands = rq1["brand_slopes"]
    axes[0].bar([x["brand"] for x in bands], [x["association_pct"] for x in bands], color="#147d8b")
    axes[0].set_title("Age association by brand")
    axes[0].set_ylabel("% difference per year")
    axes[0].tick_params(axis="x", rotation=30)
    imp = sorted(interpretation["permutation_importance"], key=lambda x: x["mae_increase_million_vnd"])
    axes[1].barh([x["feature"] for x in imp], [x["mae_increase_million_vnd"] for x in imp], color="#245a96")
    axes[1].set_title("Grouped permutation importance")
    axes[1].set_xlabel("MAE increase, million VND")
    fig.tight_layout()
    fig.savefig(out / "rq1_overview.png", dpi=140)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, name in zip(axes, NUMERIC):
        curve = interpretation["partial_dependence"][name]
        ax.plot([x["value"] for x in curve], [x["mean_prediction_vnd"] / 1e6 for x in curve])
        ax.set(xlabel=name, ylabel="Mean predicted price, million VND")
    fig.tight_layout()
    fig.savefig(out / "partial_dependence.png", dpi=140)
    plt.close(fig)


def run_analysis(data_dir, dataset_id, output_root=None, device="cpu"):
    started = time.time()
    data, manifest = load_data(data_dir, dataset_id)
    out = Path(output_root or Path(data_dir) / "analysis" / dataset_id / "modeling").resolve()
    out.mkdir(parents=True, exist_ok=True)
    groups, candidates = candidate_groups(data)
    train, test, folds = make_split(data, groups)
    split = {"dataset_id": dataset_id, "seed": SEED, "train": data.iloc[train].observation_id.tolist(),
             "test": data.iloc[test].observation_id.tolist(), "fold_validation": [data.iloc[train].iloc[val].observation_id.tolist() for _, val in folds],
             "method": "group by exact non-rounded cross-source candidate, otherwise source listing group; candidates not confirmed"}
    write_json(out / "split.json", split)
    review = data.loc[candidates, ["observation_id", "source", "brand", "model", "year", "mileage_for_analysis", "location", "url"]].copy()
    review["candidate_group"] = groups.loc[candidates]
    review = review.drop_duplicates().groupby("candidate_group", group_keys=False).head(4)
    review.head(300).to_csv(out / "candidate_review.csv", index=False)
    print(f"Prepared {len(data)} rows; {len(candidates)} possible cross-source matches", flush=True)
    if device not in ("cpu", "cuda"):
        raise ValueError("device must be cpu or cuda")
    rq2_model, rq2 = run_rq2(data, train, test, folds, out, device)
    print("Fitting RQ1", flush=True)
    rq1 = run_rq1(data, train, out)
    print("Computing interpretation", flush=True)
    interpretation = interpret_model(rq2_model, data, test, out)
    create_plots(rq1, rq2, interpretation, out)
    metadata = {"dataset_id": dataset_id, "dataset_observations_sha256": manifest["artifacts"]["observations.csv"],
                "code_sha256": sha256_file(Path(__file__)), "split_sha256": sha256_file(out / "split.json"),
                "model_sha256": sha256_file(out / "model.joblib"),
                "seed": SEED, "rows": len(data), "train": len(train), "test": len(test),
                "candidate_rows": len(candidates), "duration_seconds": round(time.time() - started, 1),
                "python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__,
                "scikit_learn": version("scikit-learn"), "statsmodels": version("statsmodels"),
                "xgboost": version("xgboost"), "xgboost_device_requested": device,
                "limitations": ["Cross-source candidate matches are not verified vehicle identities.",
                    "Asking prices are not transaction prices.", "Data covers a short observation period.",
                    "Association is not causal and does not measure actual depreciation.",
                    "Unmatched cross-source duplicate listings may cross the split."]}
    result = {"metadata": metadata, "rq1": rq1, "rq2": rq2, "interpretation": interpretation}
    write_json(out / "results.json", result)
    return result


def predict_vehicle(model_path, payload):
    """Predict only from the project-created local model, not user-supplied files."""
    if not isinstance(payload, dict):
        raise ValueError("Expected vehicle fields")
    row = {}
    for col in NUMERIC:
        value = payload.get(col)
        if value in (None, ""):
            row[col] = np.nan
        else:
            value = float(value)
            if not math.isfinite(value) or value < 0 or value > (80 if col == "car_age" else 2_000_000):
                raise ValueError(f"Invalid {col}")
            if col == "mileage_for_analysis" and value == 0:
                raise ValueError("Số km phải lớn hơn 0; để trống nếu chưa biết.")
            row[col] = value
    if not math.isfinite(row["car_age"]):
        raise ValueError("car_age is required")
    for col in CATEGORICAL:
        value = str(payload.get(col) or "__MISSING__").strip()
        if len(value) > 100:
            raise ValueError(f"Invalid {col}")
        row[col] = value
    model = joblib.load(model_path)
    value = float(np.exp(np.clip(model.predict(pd.DataFrame([row])[FEATURES])[0], 0, 30)))
    return {"price_vnd": value, "warning": "Giá rao ước lượng để tham khảo, không phải định giá hay giá giao dịch."}
