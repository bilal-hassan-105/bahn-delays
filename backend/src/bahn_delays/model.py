"""Trains, evaluates and serves the arrival-outcome model.

Run: python -m bahn_delays.model
"""

import json
from datetime import datetime
from pathlib import Path

import duckdb
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

from bahn_delays.history import DATA_DIR, OUTCOMES

RATE_COLUMNS = [f"rate_{o}" for o in OUTCOMES]
CATEGORICAL = ["station", "train_type"]
FEATURES = [
    *CATEGORICAL,
    "hour",
    "weekday",
    "month",
    "train_runs",
    "train_avg_delay",
    *RATE_COLUMNS,
]
EVAL_MONTHS = 3
LEARN_MONTHS = 6
# ponytail: a random sample keeps training to minutes on a laptop; try all rows if it plateaus.
SAMPLE_ROWS = 3_000_000
SMOOTHING_RUNS = 10
SEED = 42


def train_stats(arrivals: str, until: datetime) -> pd.DataFrame:
    """Each train's past outcomes at each station, used as features and as the baseline."""
    rates = ", ".join(f"avg((outcome = '{o}')::int) AS rate_{o}" for o in OUTCOMES)
    return duckdb.sql(
        f"""SELECT station, train, count(*) AS train_runs,
                   avg(delay_min) AS train_avg_delay, {rates}
            FROM read_parquet($arrivals) WHERE planned_arrival < $until
            GROUP BY station, train""",  # noqa: S608 (constants only)
        params={"arrivals": arrivals, "until": until},
    ).df()


def feature_rows(
    arrivals: str, stats: pd.DataFrame, start: datetime, end: datetime, sample: int
) -> pd.DataFrame:
    # The sample must wrap the filter: USING SAMPLE on a FROM clause runs before WHERE.
    rows = duckdb.sql(
        f"""SELECT * FROM (
                SELECT station, train, planned_arrival, outcome FROM read_parquet($arrivals)
                WHERE planned_arrival >= $start AND planned_arrival < $end
            ) USING SAMPLE reservoir({int(sample)} ROWS) REPEATABLE ({SEED})""",  # noqa: S608
        params={"arrivals": arrivals, "start": start, "end": end},
    ).df()
    return rows.merge(stats, on=["station", "train"], how="left").pipe(_add_time_features)


def _add_time_features(rows: pd.DataFrame) -> pd.DataFrame:
    planned = pd.to_datetime(rows["planned_arrival"])
    return rows.assign(
        train_type=rows["train"].str.split(" ").str[0],
        hour=planned.dt.hour,
        weekday=planned.dt.day_of_week + 1,
        month=planned.dt.month,
    )


def fit(rows: pd.DataFrame) -> tuple[HistGradientBoostingClassifier, dict[str, list[str]]]:
    categories = {c: sorted(rows[c].dropna().unique()) for c in CATEGORICAL}
    model = HistGradientBoostingClassifier(categorical_features="from_dtype", random_state=SEED)
    model.fit(_features(rows, categories), rows["outcome"])
    return model, categories


def _features(rows: pd.DataFrame, categories: dict[str, list[str]]) -> pd.DataFrame:
    x = rows[FEATURES].copy()
    for column, values in categories.items():
        known = x[column].where(x[column].isin(values))  # unseen values become missing
        x[column] = pd.Categorical(known, categories=values)
    return x


def baseline_proba(rows: pd.DataFrame, overall: np.ndarray) -> np.ndarray:
    """The train's own past outcome rates, pulled towards the overall rates when runs are few.

    Smoothing keeps the baseline fair: a train never canceled so far still gets a small
    chance of cancellation instead of an infinitely wrong 0%.
    """
    runs = rows["train_runs"].fillna(0).to_numpy()[:, None]
    rates = rows[RATE_COLUMNS].fillna(0).to_numpy()
    return (rates * runs + SMOOTHING_RUNS * overall) / (runs + SMOOTHING_RUNS)


def _data_range(arrivals: str) -> tuple[datetime, datetime]:
    first, last = duckdb.sql(
        "SELECT min(planned_arrival), max(planned_arrival) FROM read_parquet($a)",
        params={"a": arrivals},
    ).fetchall()[0]
    return first, last + pd.Timedelta(minutes=1)


def _months_before(moment: datetime, months: int) -> datetime:
    return (pd.Timestamp(moment) - pd.DateOffset(months=months)).to_pydatetime()


def fit_until(arrivals: str, until: datetime, sample: int):
    """Learns from the months before `until`, with train history from before those months.

    Each row's history features must come from its past, exactly like at prediction
    time; computing them over the training rows themselves leaks the answer.
    """
    learn_from = _months_before(until, LEARN_MONTHS)
    rows = feature_rows(arrivals, train_stats(arrivals, learn_from), learn_from, until, sample)
    model, categories = fit(rows)
    overall = rows["outcome"].value_counts(normalize=True).reindex(OUTCOMES, fill_value=0)
    return model, categories, overall.to_numpy()


def evaluate(arrivals: str, sample: int = SAMPLE_ROWS) -> dict:
    """Trains on data before the last months and scores model and baseline on those months."""
    _, end = _data_range(arrivals)
    cutoff = _months_before(end, EVAL_MONTHS)
    model, categories, overall = fit_until(arrivals, cutoff, sample)
    test = feature_rows(arrivals, train_stats(arrivals, cutoff), cutoff, end, sample // 5)

    labels = list(OUTCOMES)
    model_proba = _ordered_proba(model, _features(test, categories), labels)
    base_proba = baseline_proba(test, overall)
    on_time = (test["outcome"] == "on_time").to_numpy()

    return {
        "trained_until": cutoff.date().isoformat(),
        "test_rows": len(test),
        "log_loss": {
            "model": round(_log_loss(test["outcome"], model_proba), 4),
            "baseline": round(_log_loss(test["outcome"], base_proba), 4),
        },
        "brier_on_time": {
            "model": round(float(np.mean((model_proba[:, 0] - on_time) ** 2)), 4),
            "baseline": round(float(np.mean((base_proba[:, 0] - on_time) ** 2)), 4),
        },
    }


def _log_loss(outcomes: pd.Series, proba: np.ndarray) -> float:
    """Mean negative log probability of the true outcome; columns follow OUTCOMES."""
    column = outcomes.map({o: i for i, o in enumerate(OUTCOMES)}).to_numpy()
    true_proba = np.clip(proba[np.arange(len(column)), column], 1e-15, 1)
    return float(-np.mean(np.log(true_proba)))


def _ordered_proba(model, x: pd.DataFrame, labels: list[str]) -> np.ndarray:
    proba = pd.DataFrame(model.predict_proba(x), columns=model.classes_)
    return proba.reindex(columns=labels, fill_value=0).to_numpy()


def train_final(arrivals: str, out: Path, sample: int = SAMPLE_ROWS) -> None:
    """Fits on the latest months and saves everything prediction needs."""
    _, end = _data_range(arrivals)
    model, categories, _ = fit_until(arrivals, end, sample)
    stats = train_stats(arrivals, end)  # predictions use all history up to now
    joblib.dump({"model": model, "categories": categories, "stats": stats}, out)


class Predictor:
    def __init__(self, path: Path = DATA_DIR / "model.joblib"):
        bundle = joblib.load(path)
        self._model = bundle["model"]
        self._categories = bundle["categories"]
        self._stats = bundle["stats"].set_index(["station", "train"])

    def predict(self, station: str, train: str, planned_arrival: datetime) -> dict[str, float]:
        """Probability of each arrival outcome for one train at one station."""
        row = pd.DataFrame(
            [{"station": station, "train": train, "planned_arrival": planned_arrival}]
        )
        if (station, train) in self._stats.index:
            for column, value in self._stats.loc[(station, train)].items():
                row[column] = value
        else:
            row[["train_runs", "train_avg_delay", *RATE_COLUMNS]] = np.nan
        x = _features(_add_time_features(row), self._categories)
        proba = _ordered_proba(self._model, x, list(OUTCOMES))[0]
        return {o: round(float(p), 3) for o, p in zip(OUTCOMES, proba, strict=True)}


def main() -> None:
    arrivals = str(DATA_DIR / "arrivals.parquet")
    metrics = evaluate(arrivals)
    print(json.dumps(metrics, indent=2))
    (DATA_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2))
    train_final(arrivals, DATA_DIR / "model.joblib")


if __name__ == "__main__":
    main()
