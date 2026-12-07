# bahn-delays

**Will my train be late?** Predicts Deutsche Bahn delays from 2+ years of historical data.

Pick a route, a train and a date, and get the **chance of arriving on time**, the **expected delay**, a short **explanation**, and the train's **delay history**.

> Work in progress: data ingestion is done; statistics, model, API and web UI follow.

## Data

```
  Hugging Face (monthly Parquet, ~6 GB)
        │  stream + filter with DuckDB
        ▼
  data/stops/YYYY-MM.parquet   (~100 busiest stations, no S-Bahn / buses)
```

1. **Source:** [piebro/deutsche-bahn-data](https://huggingface.co/datasets/piebro/deutsche-bahn-data), licensed **CC BY 4.0**. Every arrival and departure at German stations, with planned times, delays and cancellations.
2. **Stations:** the ~100 busiest stations, the set with history from **July 2024**. Later months cover all of Germany but are trimmed to the same set, so every station has the same history.
3. **Trains:** S-Bahn and buses are dropped. They are city transit, not trips people plan ahead.

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python -m bahn_delays.ingest      # downloads every month; rerun to resume
pytest
```

## License

Code: MIT. Data: CC BY 4.0, by [piebro](https://gh.hhj520.top/piebro/deutsche-bahn-data).
