"""Refit alternative CV candidates on the original train split for local inference."""

import json
import os
import platform
import tempfile
from importlib.metadata import version
from pathlib import Path

import joblib
import numpy as np

from car_data.data import sha256_file
from car_data.modeling import FEATURES, load_data, make_model, write_json

KINDS = ("ridge", "xgboost")


def fit_alternatives(data_dir, dataset_id, device="cpu"):
    if device not in ("cpu", "cuda"):
        raise ValueError("device must be cpu or cuda")
    data, manifest = load_data(data_dir, dataset_id)
    original = Path(data_dir).resolve() / "analysis" / dataset_id / "modeling"
    result_path, split_path = original / "results.json", original / "split.json"
    report = json.loads(result_path.read_text(encoding="utf-8"))
    split = json.loads(split_path.read_text(encoding="utf-8"))
    meta = report["metadata"]
    if (meta["dataset_id"] != dataset_id or meta["dataset_observations_sha256"] != manifest["artifacts"]["observations.csv"]
            or sha256_file(split_path) != meta["split_sha256"]
            or sha256_file(Path(__file__).with_name("modeling.py")) != meta["code_sha256"]
            or sha256_file(original / "model.joblib") != meta["model_sha256"]):
        raise ValueError("Original dataset, training code, split or selected model no longer matches")
    for package, key in (("pandas", "pandas"), ("numpy", "numpy"), ("scikit-learn", "scikit_learn"), ("xgboost", "xgboost")):
        if version(package) != meta[key]:
            raise ValueError(f"{package} version differs from original training")
    train_ids, test_ids = set(split["train"]), set(split["test"])
    if (len(train_ids) != len(split["train"]) or len(test_ids) != len(split["test"])
            or train_ids & test_ids or train_ids | test_ids != set(data.observation_id)):
        raise ValueError("Original split does not partition the dataset")
    train = data.loc[data.observation_id.isin(train_ids)]
    out = original.parent / "alternative_models"
    out.mkdir(parents=True, exist_ok=True)
    results = {}
    for kind in KINDS:
        print(f"Training {kind} on {len(train)} original train rows", flush=True)
        model = make_model(kind, device)
        model.fit(train[FEATURES], np.log(train.price))
        fit_device = "cpu"
        if kind == "xgboost":
            config = json.loads(model.named_steps["model"].get_booster().save_config())
            fit_device = config["learner"]["generic_param"]["device"]
            if device == "cuda" and not fit_device.startswith("cuda"):
                raise ValueError("XGBoost did not train on the requested CUDA device")
            # Prediction should also work on machines that do not have a GPU.
            model.named_steps["model"].set_params(device="cpu")
        model_path = out / f"{kind}.joblib"
        with tempfile.NamedTemporaryFile(dir=out, suffix=".joblib", delete=False) as handle:
            temporary = Path(handle.name)
        try:
            joblib.dump(model, temporary, compress=3)
            os.replace(temporary, model_path)
        finally:
            temporary.unlink(missing_ok=True)
        info = {"dataset_id": dataset_id, "model_kind": kind, "train_rows": len(train),
                "dataset_sha256": meta["dataset_observations_sha256"], "split_sha256": meta["split_sha256"],
                "original_results_sha256": sha256_file(result_path), "original_code_sha256": meta["code_sha256"],
                "model_sha256": sha256_file(model_path), "training_device": fit_device,
                "prediction_device": "cpu", "python": platform.python_version(),
                "versions": {p: version(p) for p in ("pandas", "numpy", "scikit-learn", "xgboost")},
                "evaluation": "Not evaluated on test. Original cross-validation results apply to the same configuration."}
        write_json(out / f"{kind}.json", info)
        results[kind] = info
    return results
