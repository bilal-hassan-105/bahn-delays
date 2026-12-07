from datetime import date

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MIN_RUNS = 10  # below this, a weekday or month says more about luck than the train
NOTABLE_GAP = 0.10


def explain(history: dict, travel_date: date) -> list[str]:
    """Plain-language reasons behind a train's punctuality, from its arrival history."""
    runs = history["runs"]
    if runs == 0:
        return ["No history for this train here yet, so the prediction relies on similar trains."]

    on_time = history["outcome_rates"]["on_time"]
    reasons = [f"On time in {_pct(on_time)} of {runs} arrivals here since records began."]

    days = [d for d in history["by_weekday"] if d["runs"] >= MIN_RUNS]
    travel_day = next((d for d in days if d["weekday"] == travel_date.isoweekday()), None)
    if travel_day:
        name = WEEKDAYS[travel_day["weekday"] - 1]
        reasons.append(f"On {name}s it is on time {_pct(travel_day['on_time_rate'])} of the time.")
    if days:
        best = max(days, key=lambda d: d["on_time_rate"])
        worst = min(days, key=lambda d: d["on_time_rate"])
        if best["on_time_rate"] - worst["on_time_rate"] >= NOTABLE_GAP:
            reasons.append(
                f"Best on {WEEKDAYS[best['weekday'] - 1]}s ({_pct(best['on_time_rate'])}), "
                f"worst on {WEEKDAYS[worst['weekday'] - 1]}s ({_pct(worst['on_time_rate'])})."
            )

    months = [m for m in history["by_month"] if m["runs"] >= MIN_RUNS]
    if months:
        latest = months[-1]
        change = latest["on_time_rate"] - on_time
        if abs(change) >= NOTABLE_GAP:
            trend = "better" if change > 0 else "worse"
            reasons.append(
                f"Recently {trend}: {_pct(latest['on_time_rate'])} on time in {latest['month']}."
            )

    if runs < 3 * MIN_RUNS:
        reasons.append("Few arrivals on record, so treat this as a rough guide.")
    return reasons


def _pct(rate: float) -> str:
    return f"{round(rate * 100)}%"
