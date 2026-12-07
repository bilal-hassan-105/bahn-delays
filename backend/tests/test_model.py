from datetime import datetime

import duckdb
import numpy as np
import pandas as pd
import pytest

from bahn_delays.model import Predictor, _log_loss, baseline_proba, evaluate, train_final

BER = "Berlin Hbf"


@pytest.fixture
def arrivals(tmp_path):
    """A year of daily arrivals: ICE 1 is always on time, ICE 2 is always ~20 minutes late."""
    path = tmp_path / "arrivals.parquet"
    duckdb.sql(
        f"""
        SELECT '{BER}' AS station, train,
               TIMESTAMP '2026-01-01 09:30' + to_days(day::INT) AS planned_arrival,
               CASE WHEN train = 'ICE 1' THEN 'on_time' ELSE 'late_16_30' END AS outcome,
               CASE WHEN train = 'ICE 1' THEN 1 ELSE 20 END AS delay_min
        FROM range(365) days(day), (VALUES ('ICE 1'), ('ICE 2')) trains(train)
        """
    ).write_parquet(str(path))
    return str(path)


def test_evaluate_reports_model_and_baseline(arrivals):
    metrics = evaluate(arrivals, sample=1000)

    assert metrics["test_rows"] > 0
    assert set(metrics["log_loss"]) == {"model", "baseline"}
    assert metrics["brier_on_time"]["model"] < 0.05


def test_predicts_per_train_behaviour(arrivals, tmp_path):
    train_final(arrivals, tmp_path / "model.joblib", sample=1000)
    predictor = Predictor(tmp_path / "model.joblib")
    friday_morning = datetime(2026, 7, 3, 9, 30)

    punctual = predictor.predict(BER, "ICE 1", friday_morning)
    late = predictor.predict(BER, "ICE 2", friday_morning)

    assert sum(punctual.values()) == pytest.approx(1, abs=0.01)
    assert punctual["on_time"] > 0.9
    assert late["late_16_30"] > 0.9


def test_predicts_for_unknown_trains(arrivals, tmp_path):
    train_final(arrivals, tmp_path / "model.joblib", sample=1000)

    proba = Predictor(tmp_path / "model.joblib").predict(BER, "RE 99", datetime(2026, 7, 3, 9))

    assert sum(proba.values()) == pytest.approx(1, abs=0.01)


def test_log_loss_reads_columns_in_outcome_order():
    # columns: on_time, late_6_15, late_16_30, late_30_plus, canceled
    proba = np.array([[0.2, 0.8, 0.0, 0.0, 0.0]])

    assert _log_loss(pd.Series(["late_6_15"]), proba) == pytest.approx(-np.log(0.8))


def test_samples_within_the_test_period(arrivals):
    metrics = evaluate(arrivals, sample=100)

    assert metrics["test_rows"] == 20


def test_baseline_never_gives_zero_probability():
    rows = pd.DataFrame(
        [
            {
                "train_runs": 90,
                "rate_on_time": 1.0,
                "rate_late_6_15": 0.0,
                "rate_late_16_30": 0.0,
                "rate_late_30_plus": 0.0,
                "rate_canceled": 0.0,
            }
        ]
    )
    overall = np.array([0.6, 0.2, 0.1, 0.05, 0.05])

    proba = baseline_proba(rows, overall)[0]

    assert proba[0] == pytest.approx((90 + 10 * 0.6) / 100)
    assert proba[4] > 0
    assert proba.sum() == pytest.approx(1)
