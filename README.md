# bahn-delays

**Will my train be late?** Predicts Deutsche Bahn arrival delays from 2+ years of historical data.

Pick a route, a date and a time window. It **suggests the train most often on time** in that window (or pick your own), and gives the **chance of arriving on time**, the odds of each delay band, **plain-language reasons**, and the train's **history** at your destination.

![Suggested regional train RE 16315 from Magdeburg to Halle](docs/screenshot.jpg)

## How it works

```
  Hugging Face (29 monthly Parquet files, ~6 GB)
        │  ingest.py   download, keep ~100 busiest stations, drop S-Bahn / buses
        ▼
  data/stops/*.parquet  (824 MB)
        │  history.py  DuckDB
        ├──────────────► arrivals.parquet   one row per arrival: delay + outcome
        └──────────────► routes.parquet     which trains run A → B, on which weekdays
                               │
        model.py  scikit-learn gradient boosting  ──►  model.joblib
                               │
  api.py  FastAPI  ──►  /api/stations  /api/trains  /api/prediction
                               │
  frontend/  React + TypeScript + Recharts
```

1. **Outcome classes:** on time (under 6 min late, DB's own definition), 6–15, 16–30, 30+ min late, or canceled.
2. **Features:** station, train type, hour, weekday, month, and the **train's own history** at that station: outcome rates, average delay, number of runs.
3. **Explanations** come from the history: weekday patterns, best and worst days, recent trends.

## Results

Trained on data before 1 Sep 2026, tested on the 3 months after (600k arrivals):

```
                     Model    Baseline: the train's own past outcome rates
  Log loss           0.962    0.971
  Brier (on time)    0.191    0.194
```

1. **The model beats the baseline, but only slightly.** A train's own history explains most of what can be predicted days ahead.
2. The rest is **genuinely random**: weather, incidents, knock-on delays.
3. The biggest gain would come from **live data**: how late a train already is at earlier stops (see Next steps).

## Pitfalls found in the data (and fixed)

1. **`delay_in_min` is the departure delay** whenever a stop has a departure. Travellers care about arrival, so arrival delay is computed from planned vs actual arrival times. They differ at **52%** of stops.
2. **A ride ID covers a whole train line for a month**, not one run. Pairing stops needs the same train number and an arrival within 12 hours of departure.
3. **DuckDB applies `USING SAMPLE` before `WHERE`.** Sampling inside a filtered query silently shrank the test set from 600k to 62k rows.
4. **Target leakage:** history features computed over the training rows themselves made the model look worse than the baseline. History now always comes from before the rows it describes, as at prediction time.
5. **An unsmoothed baseline is unfair:** a train never canceled gets a 0% cancellation chance, and one cancellation costs an infinite log loss. Rates are smoothed towards the overall average.
6. **Lines change names and end points.** The RE1 Magdeburg → Berlin shows up as `OE` (its operator) from Dec 2025, and since July 2026 ends at Berlin-Wannsee instead of Berlin Hbf. Between two cities, the train list also includes trains to other stations in the same city, labelled with where they really arrive.

## Run it locally

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python -m bahn_delays.ingest     # ~6 GB download; rerun to resume
python -m bahn_delays.history    # builds arrivals and routes tables
python -m bahn_delays.model      # evaluates, then trains the final model
```

```bash
cd frontend && npm install && npm run build
cd ../backend && uvicorn bahn_delays.api:create_app --factory
```

Open http://localhost:8000. For frontend development, run `npm run dev` in `frontend/`; it proxies `/api` to port 8000.

## Quality checks

1. **Backend:** pytest (31 tests), ruff with bandit security rules, pip-audit.
2. **Frontend:** Vitest + Testing Library, oxlint, TypeScript, `npm audit`.
3. **Repo:** pre-commit hooks (ruff, gitleaks) and GitHub Actions on every push.

## Limitations

1. **Train list uses the last 60 days.** DB changes its timetable every December, so dates after the change may list trains that no longer run.
2. **Only the ~100 busiest stations**, and no S-Bahn or buses.
3. **Predictions are days ahead, not live.** They don't know about today's disruptions.

## Next steps

1. **Live delays** from the DB Timetables API, collected on AWS Lambda + EventBridge into partitioned Postgres.
2. **Deploy** with Terraform.
3. **MCP server** so an assistant can answer "Will my 8:12 be late on Friday?" by calling the model.

## License

Code: MIT. Data: [piebro/deutsche-bahn-data](https://huggingface.co/datasets/piebro/deutsche-bahn-data), CC BY 4.0. Not affiliated with Deutsche Bahn.
