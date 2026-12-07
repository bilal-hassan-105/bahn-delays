from datetime import date

from bahn_delays.explain import explain

FRIDAY = date(2026, 12, 11)


def day(weekday, rate, runs=20):
    return {"weekday": weekday, "on_time_rate": rate, "runs": runs}


def history(**overrides):
    return {
        "runs": 100,
        "outcome_rates": {"on_time": 0.7},
        "by_weekday": [],
        "by_month": [],
    } | overrides


def test_no_history():
    assert "No history" in explain(history(runs=0), FRIDAY)[0]


def test_overall_rate_comes_first():
    assert explain(history(), FRIDAY) == [
        "On time in 70% of 100 arrivals here since records began."
    ]


def test_mentions_the_travel_day_and_best_and_worst_days():
    reasons = explain(history(by_weekday=[day(1, 0.8), day(5, 0.5)]), FRIDAY)

    assert "On Fridays it is on time 50% of the time." in reasons
    assert "Best on Mondays (80%), worst on Fridays (50%)." in reasons


def test_ignores_days_with_few_runs():
    reasons = explain(history(by_weekday=[day(1, 0.9, runs=3), day(5, 0.5)]), FRIDAY)

    assert not any("Best on" in r for r in reasons)


def test_flags_a_recent_trend():
    months = [{"month": "2026-11", "on_time_rate": 0.5, "runs": 30}]

    assert "Recently worse: 50% on time in 2026-11." in explain(history(by_month=months), FRIDAY)


def test_warns_when_history_is_thin():
    assert "rough guide" in explain(history(runs=12), FRIDAY)[-1]
