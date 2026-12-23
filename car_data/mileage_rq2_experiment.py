"""Compare mileage-missing strategies on a saved, reviewed-group split.

The data and previously fitted models are read-only. CV chooses the strategy;
the previously inspected test is reported only as an exploratory comparison.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
import platform
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits

from car_data.data import sha256_file
from car_data.modeling import (CATEGORICAL, FEATURES, NUMERIC, SEED, MedianBaseline,
                               load_data, make_model, metrics, write_json)


class MileageNumeric(BaseEstimator, TransformerMixin):
    """Train-only age-rate/median imputation; return age, log(km), missing flag."""

    def __init__(self, strategy="median"):
        self.strategy = strategy

    def fit(self, X, y=None):
        a = np.asarray(X, dtype=float)
        if a.ndim != 2 or a.shape[1] != 2:
            raise ValueError("Expected car_age and mileage_for_analysis")
        age, km = a[:, 0], a[:, 1]
        if np.any(age[np.isfinite(age)] < 0) or np.any(km[np.isfinite(km)] < 0):
            raise ValueError("Age and mileage must not be negative")
        self.age_median_ = float(np.median(age[np.isfinite(age)])) if np.isfinite(age).any() else 0.5
        self.km_median_ = float(np.median(km[np.isfinite(km)])) if np.isfinite(km).any() else 0.0
        ok = np.isfinite(km) & np.isfinite(age) & (age > 0)
        self.rate_ = float(np.median(km[ok] / age[ok])) if ok.any() else None
        if self.strategy not in ("median", "age"):
            raise ValueError("Unknown mileage imputation strategy")
        return self

    def transform(self, X):
        a = np.asarray(X, dtype=float)
        age, km = a[:, 0].copy(), a[:, 1].copy()
        if np.any(age[np.isfinite(age)] < 0) or np.any(km[np.isfinite(km)] < 0):
            raise ValueError("Age and mileage must not be negative")
        missing = ~np.isfinite(km)
        age = np.where(np.isfinite(age), age, self.age_median_)
        if self.strategy == "age" and self.rate_ is not None:
            fill = self.rate_ * np.maximum(age, 0.5)
        else:
            fill = self.km_median_
        km = np.where(missing, fill, km)
        return np.column_stack((age, np.log1p(km), missing.astype(float)))


class NativeNumeric(BaseEstimator, TransformerMixin):
    def __init__(self, indicator=False):
        self.indicator = indicator

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        values = np.asarray(X, dtype=float)
        if self.indicator:
            return np.column_stack((values, np.isnan(values[:, 1]).astype(float)))
        return values


def experiment_model(kind, strategy, device):
    model = make_model(kind, device)
    categorical = OneHotEncoder(handle_unknown="ignore", min_frequency=20,
                                max_categories=80, sparse_output=False, dtype=np.float32)
    if strategy == "median_original":
        return model
    if strategy == "without_mileage":
        numeric = Pipeline([("impute", SimpleImputer(strategy="median", add_indicator=True)),
                            ("scale", StandardScaler())])
        columns = ["car_age"]
    elif strategy in ("median_log", "age_log"):
        numeric = Pipeline([("impute", MileageNumeric("age" if strategy == "age_log" else "median")),
                            ("scale", StandardScaler())])
        columns = NUMERIC
    elif strategy in ("native", "native_indicator"):
        numeric = NativeNumeric(indicator=strategy == "native_indicator")
        columns = NUMERIC
    else:
        raise ValueError("Unknown experiment strategy")
    model.set_params(prepare=ColumnTransformer([("numbers", numeric, columns),
        ("categories", categorical, CATEGORICAL)], sparse_threshold=0))
    return model


def validate_split(data, manifest, root):
    results = json.loads((root / "results.json").read_text(encoding="utf8"))
    split = json.loads((root / "split.json").read_text(encoding="utf8"))
    meta = results["metadata"]
    if meta["dataset_observations_sha256"] != manifest["artifacts"]["observations.csv"]:
        raise ValueError("Dataset does not match reviewed split")
    if sha256_file(root / "split.json") != meta["new_split_sha256"]:
        raise ValueError("Reviewed split hash mismatch")
    if sha256_file(root / "group_membership.csv") != meta["membership_sha256"]:
        raise ValueError("Reviewed membership hash mismatch")
    membership = pd.read_csv(root / "group_membership.csv", dtype=str)
    if membership.observation_id.duplicated().any() or membership.reviewed_group.isna().any():
        raise ValueError("Invalid group membership")
    group_map = membership.set_index("observation_id").reviewed_group
    ids = set(data.observation_id)
    train, test = split["train"], split["test"]
    if (len(set(train)) != len(train) or len(set(test)) != len(test) or set(train) & set(test)
            or set(train) | set(test) != ids or set(group_map.index) != ids):
        raise ValueError("Split or group membership does not partition this dataset")
    if set(group_map.loc[train]) & set(group_map.loc[test]):
        raise ValueError("Groups cross train/test")
    folds, seen = [], set()
    for values in split["fold_validation"]:
        val = set(values)
        if len(val) != len(values) or not val <= set(train) or val & seen:
            raise ValueError("Invalid validation fold")
        fit = set(train) - val
        if set(group_map.loc[list(val)]) & set(group_map.loc[list(fit)]):
            raise ValueError("Groups cross training/validation fold")
        folds.append((fit, val))
        seen |= val
    if seen != set(train) or len(folds) != 5:
        raise ValueError("Validation folds do not cover training set exactly once")
    return set(train), set(test), folds, meta


def score_subgroups(frame, prediction):
    def score(actual, estimates):
        actual, estimates = np.asarray(actual, dtype=float), np.asarray(estimates, dtype=float)
        result = metrics(actual, estimates)
        result["rmse_million_vnd"] = float(np.sqrt(np.mean(np.square(actual - estimates))) / 1e6)
        return result
    missing = frame.mileage_for_analysis.isna().to_numpy()
    result = {"all": score(frame.price, prediction)}
    for label, mask in (("mileage_available", ~missing), ("mileage_unavailable", missing)):
        if mask.sum() >= 2:
            result[label] = score(frame.price.to_numpy()[mask], np.asarray(prediction)[mask])
    return result


def prediction(model, frame):
    return np.exp(np.clip(model.predict(frame[FEATURES]), 0, 30))


def run(data_dir, dataset_id, split_dir, device="cpu", price_exclusions=None):
    started = time.time()
    code_hash = sha256_file(Path(__file__))
    data, manifest = load_data(data_dir, dataset_id)
    split_root = Path(split_dir).resolve()
    train_ids, test_ids, folds, split_meta = validate_split(data, manifest, split_root)
    out_root = Path(data_dir).resolve() / "analysis" / dataset_id / "mileage_rq2_experiments"
    out_root.mkdir(parents=True, exist_ok=True)
    out = out_root / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    out.mkdir(exist_ok=False)
    configs = [("ridge", s) for s in ("median_original", "median_log", "age_log", "without_mileage")]
    configs += [(kind, s) for kind in ("hist_gradient_boosting", "xgboost")
                for s in ("median_original", "native", "native_indicator", "without_mileage")]
    cv = []
    masked_km = []
    with threadpool_limits(limits=4):
        for number, (fit_ids, val_ids) in enumerate(folds, 1):
            fit = data.loc[data.observation_id.isin(fit_ids)]
            val = data.loc[data.observation_id.isin(val_ids)]
            print(f"Fold {number}: train={len(fit)}, validation={len(val)}", flush=True)
            known = val.loc[val.mileage_for_analysis.notna(), NUMERIC].copy()
            observed_km = known.mileage_for_analysis.to_numpy().copy()
            known.loc[:, "mileage_for_analysis"] = np.nan
            for strategy in ("median", "age"):
                imputer = MileageNumeric(strategy).fit(fit[NUMERIC])
                estimated = np.expm1(imputer.transform(known)[:, 1])
                absolute = np.abs(observed_km - estimated)
                masked_km.append({"fold": number, "strategy": strategy, "n": len(known),
                                  "mae_km": float(np.mean(absolute)), "median_absolute_error_km": float(np.median(absolute))})
            base = MedianBaseline().fit(fit)
            cv.append({"fold": number, "model": "baseline", "strategy": "group_median",
                       "scores": score_subgroups(val, base.predict(val))})
            for kind, strategy in configs:
                print(f"  {kind}/{strategy}", flush=True)
                model = experiment_model(kind, strategy, device)
                model.fit(fit[FEATURES], np.log(fit.price))
                cv.append({"fold": number, "model": kind, "strategy": strategy,
                           "scores": score_subgroups(val, prediction(model, val))})
                write_json(out / "cv_progress.json", cv)
        summary = []
        for kind, strategy in [("baseline", "group_median")] + configs:
            scores = [x for x in cv if x["model"] == kind and x["strategy"] == strategy]
            item = {"model": kind, "strategy": strategy, "folds": len(scores)}
            for subgroup in ("all", "mileage_available", "mileage_unavailable"):
                item[subgroup] = {metric: float(np.mean([s["scores"][subgroup][metric] for s in scores]))
                                  for metric in ("mae_million_vnd", "rmse_million_vnd", "mape_pct", "mdape_pct")}
                item[subgroup]["fold_sd"] = {metric: float(np.std([s["scores"][subgroup][metric] for s in scores], ddof=1))
                    for metric in ("mae_million_vnd", "rmse_million_vnd", "mape_pct", "mdape_pct")}
                item[subgroup]["total_n"] = int(sum(s["scores"][subgroup]["n"] for s in scores))
            summary.append(item)
        winner = min((x for x in summary if x["model"] != "baseline"),
                     key=lambda x: x["all"]["mae_million_vnd"])
        winner_with_km = min((x for x in summary if x["model"] != "baseline" and x["strategy"] != "without_mileage"),
                             key=lambda x: x["all"]["mae_million_vnd"])
        train = data.loc[data.observation_id.isin(train_ids)]
        test = data.loc[data.observation_id.isin(test_ids)]
        selected = experiment_model(winner["model"], winner["strategy"], device)
        print(f"Refit selected configuration: {winner['model']}/{winner['strategy']}", flush=True)
        selected.fit(train[FEATURES], np.log(train.price))
        selected_with_km = experiment_model(winner_with_km["model"], winner_with_km["strategy"], device)
        print(f"Refit best configuration with mileage: {winner_with_km['model']}/{winner_with_km['strategy']}", flush=True)
        selected_with_km.fit(train[FEATURES], np.log(train.price))
        pred = prediction(selected, test)
        pred_with_km = prediction(selected_with_km, test)
        baseline = MedianBaseline().fit(train).predict(test)
        test_scores = score_subgroups(test, pred)
        baseline_scores = score_subgroups(test, baseline)
        sample = test.sample(n=min(2000, len(test)), random_state=SEED)
        sample_x = sample[FEATURES].copy()
        actual = sample.price.to_numpy()
        def permute_report(model, columns):
            base_mae = metrics(actual, prediction(model, sample))["mae_million_vnd"]
            rng = np.random.default_rng(SEED)
            changes = []
            for _ in range(3):
                permuted = sample_x.copy()
                order = rng.permutation(len(sample_x))
                for col in columns:
                    permuted[col] = sample_x[col].to_numpy()[order]
                predicted = np.exp(np.clip(model.predict(permuted), 0, 30))
                changes.append(metrics(actual, predicted)["mae_million_vnd"] - base_mae)
            return {"test_sample_n": len(sample), "repeats": 3, "baseline_mae_million_vnd": base_mae,
                    "mae_increase_each_million_vnd": changes, "mean_mae_increase_million_vnd": float(np.mean(changes))}
        permutation = {"winner_age_plus_mileage": permute_report(selected, ("car_age", "mileage_for_analysis")),
                       "best_with_mileage_age_plus_mileage": permute_report(selected_with_km, ("car_age", "mileage_for_analysis")),
                       "best_with_mileage_mileage_only": permute_report(selected_with_km, ("mileage_for_analysis",)),
                       "note": "Permuting raw mileage also moves its missingness; grouped age and mileage share a row permutation. Predictive importance, not causal effect."}
        price_sensitivity = None
        if price_exclusions:
            exclusions = pd.read_csv(price_exclusions, dtype={"observation_id": str})
            excluded_ids = set(exclusions.observation_id)
            if len(excluded_ids) != len(exclusions) or not excluded_ids <= set(data.observation_id):
                raise ValueError("Price exclusion observations are duplicated or not in the dataset")
            clean_train = train.loc[~train.observation_id.isin(excluded_ids)]
            clean_test = test.loc[~test.observation_id.isin(excluded_ids)]
            refit = experiment_model(winner["model"], winner["strategy"], device)
            print("Price sensitivity: comparing same chosen configuration on common filtered test", flush=True)
            refit.fit(clean_train[FEATURES], np.log(clean_train.price))
            old_pred, new_pred = prediction(selected, clean_test), prediction(refit, clean_test)
            price_sensitivity = {"exclusions_sha256": sha256_file(price_exclusions), "excluded_total": len(excluded_ids),
                  "excluded_train": len(train)-len(clean_train), "excluded_test": len(test)-len(clean_test),
                  "same_filtered_test_n": len(clean_test), "original_train_fit": score_subgroups(clean_test, old_pred),
                  "filtered_train_refit": score_subgroups(clean_test, new_pred),
                  "note": "Same CV-selected configuration and filtered test, no model selection on test; exploratory since test previously inspected."}
            pd.DataFrame({"observation_id": clean_test.observation_id, "actual_vnd": clean_test.price,
                          "original_fit_vnd": old_pred, "filtered_train_fit_vnd": new_pred}).to_csv(out / "price_sensitivity_predictions.csv", index=False)
            joblib.dump(refit, out / "price_sensitivity_refit.joblib", compress=3)
    if sha256_file(Path(__file__)) != code_hash:
        raise RuntimeError("Experiment script changed during run; results cannot be attributed to a single version")
    joblib.dump(selected, out / "selected_model.joblib", compress=3)
    joblib.dump(selected_with_km, out / "best_with_mileage_model.joblib", compress=3)
    pd.DataFrame({"observation_id": test.observation_id, "mileage_missing": test.mileage_for_analysis.isna(),
                  "actual_vnd": test.price, "predicted_vnd": pred, "best_with_mileage_vnd": pred_with_km, "baseline_vnd": baseline}).to_csv(out / "test_predictions.csv", index=False)
    result = {"metadata": {"dataset_id": dataset_id, "dataset_sha256": manifest["artifacts"]["observations.csv"],
              "split_directory": str(split_root), "split_sha256": split_meta["new_split_sha256"],
              "membership_sha256": split_meta["membership_sha256"], "script_sha256": code_hash,
              "modeling_code_sha256": sha256_file(Path(__file__).with_name("modeling.py")),
              "versions": {name: version(name) for name in ("numpy", "pandas", "scikit-learn", "xgboost")},
              "train_rows": len(train), "test_rows": len(test), "seed": SEED,
              "device_requested": device, "model_sha256": sha256_file(out / "selected_model.joblib"),
              "python": platform.python_version(), "duration_seconds": round(time.time()-started, 1)},
              "cv_fold_scores": cv, "cv_summary": summary, "cv_selection_metric": "unweighted mean fold MAE in million VND",
              "masked_known_km_proxy": {"folds": masked_km, "note": "Validation rows with known mileage are masked; fit imputation on each training fold. These rows may differ from listings with genuinely unavailable mileage."},
              "selected_by_cv": winner, "best_with_mileage_by_cv": winner_with_km, "exploratory_test_selected": test_scores,
              "exploratory_test_best_with_mileage": score_subgroups(test, pred_with_km),
              "exploratory_test_baseline": baseline_scores,
              "permutation_importance": permutation, "price_policy_sensitivity": price_sensitivity,
              "limitations": ["Previously inspected holdout and groups reviewed using an older split; results are exploratory, not independent validation.",
                 "Missing mileage includes unavailable and values withheld by quality checks, not only absent source values.",
                 "A price prediction association or permutation importance does not establish causation.",
                 "Different models need not rank identically on all and missing-mileage groups."]}
    write_json(out / "results.json", result)
    print(f"RESULT_DIR={out}", flush=True)
    return out, result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--dataset-id", required=True)
    parser.add_argument("--split-dir", required=True)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--price-exclusions", help="Reviewed exclusion CSV for a separate common-test sensitivity comparison")
    args = parser.parse_args()
    run(args.data_dir, args.dataset_id, args.split_dir, args.device, args.price_exclusions)


if __name__ == "__main__":
    # Use the importable module identity so joblib can restore custom transformers
    # in another Python process after `python -m ...`.
    from car_data.mileage_rq2_experiment import main as canonical_main
    canonical_main()
