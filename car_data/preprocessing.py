"""Train-only numeric imputation/scaling and categorical one-hot encoding."""

from collections import Counter
import math

import numpy as np


NUMERIC = ("car_age", "mileage", "mileage_per_year", "engine_capacity_l", "seats")
CATEGORICAL = ("brand", "model", "trim", "fuel", "transmission", "body_type", "origin", "location",
               "seller_type", "engine_capacity_status")


def numeric(value):
    if value is None or value == "":
        return float("nan")
    if isinstance(value, bool):
        raise ValueError("Boolean is not a numeric feature")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("Numeric features must be finite or missing")
    return result


def category(value):
    return None if value is None else str(value).strip() or None


class Preprocessor:
    def __init__(self, min_category_count=5):
        if not isinstance(min_category_count, int) or min_category_count < 1:
            raise ValueError("min_category_count must be a positive integer")
        self.min_category_count = min_category_count
        self.state = None

    def fit(self, rows):
        if not rows:
            raise ValueError("Cannot fit preprocessing on an empty train set")
        medians, means, scales = {}, {}, {}
        for field in NUMERIC:
            values = np.array([numeric(row.get(field)) for row in rows], dtype=np.float64)
            present = values[~np.isnan(values)]
            median = float(np.median(present)) if len(present) else 0.0
            filled = np.where(np.isnan(values), median, values)
            medians[field], means[field] = median, float(filled.mean())
            scales[field] = float(filled.std()) or 1.0
        vocabularies = {}
        for field in CATEGORICAL:
            counts = Counter(category(row.get(field)) for row in rows)
            known = sorted(value for value, count in counts.items() if value is not None and count >= self.min_category_count)
            rare = sorted(value for value, count in counts.items() if value is not None and count < self.min_category_count)
            vocabularies[field] = {"known": known, "rare": rare}
        names = [name for field in NUMERIC for name in (field, field + "_missing")]
        for field in CATEGORICAL:
            names.extend(field + ":" + label for label in ("MISSING", "OTHER", "UNKNOWN"))
            names.extend(field + ":value:" + value for value in vocabularies[field]["known"])
        self.state = {"schema_version": 1, "min_category_count": self.min_category_count,
                      "numeric": list(NUMERIC), "categorical": list(CATEGORICAL), "medians": medians,
                      "means": means, "scales": scales, "vocabularies": vocabularies, "feature_names": names,
                      "fit_sample_count": len(rows)}
        return self

    def transform(self, rows):
        if self.state is None:
            raise ValueError("Preprocessor is not fitted")
        result = np.zeros((len(rows), len(self.state["feature_names"])), dtype=np.float64)
        offset = 0
        for field in self.state["numeric"]:
            values = np.array([numeric(row.get(field)) for row in rows], dtype=np.float64)
            missing = np.isnan(values)
            filled = np.where(missing, self.state["medians"][field], values)
            result[:, offset] = (filled - self.state["means"][field]) / self.state["scales"][field]
            result[:, offset + 1] = missing
            offset += 2
        for field in self.state["categorical"]:
            vocabulary = self.state["vocabularies"][field]
            known = {value: i + 3 for i, value in enumerate(vocabulary["known"])}
            rare = set(vocabulary["rare"])
            for i, row in enumerate(rows):
                value = category(row.get(field))
                index = 0 if value is None else known.get(value, 1 if value in rare else 2)
                result[i, offset + index] = 1
            offset += 3 + len(known)
        if not np.isfinite(result).all():
            raise ValueError("Preprocessing produced nonfinite values")
        return result

    def fit_transform(self, rows):
        return self.fit(rows).transform(rows)

    def to_dict(self):
        if self.state is None:
            raise ValueError("Preprocessor is not fitted")
        import copy
        return copy.deepcopy(self.state)

    @classmethod
    def from_dict(cls, state):
        if state.get("schema_version") != 1 or state.get("numeric") != list(NUMERIC) or state.get("categorical") != list(CATEGORICAL):
            raise ValueError("Unsupported preprocessing schema")
        import copy
        obj = cls(state["min_category_count"])
        obj.state = copy.deepcopy(state)
        return obj
