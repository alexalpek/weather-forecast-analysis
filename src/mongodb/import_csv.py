"""Load 2025 HungaroMet + GFS CSV files into MongoDB (no Oracle access).

Run from the repository root:
    python -m src.mongodb.import_csv --check-only
    python -m src.mongodb.create_collections
    python -m src.mongodb.import_csv
    python -m src.mongodb.import_csv --station sopron

This imports five stations, 43,800 hourly observation documents and 306,600
forecast documents (five stations * 8,760 hours * seven lead days).
Each forecast document contains up to four meteorological values. Historical
precipitation days 5-7 are retained, but marked as not suitable for primary
accuracy analysis because of a suspected archived Open-Meteo issue.

Documents are replaced/upserted using stable IDs, so re-runs do not duplicate
records. Existing unrelated collections are untouched.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import pandas as pd
from pymongo import ReplaceOne

from src.config import (
    END_DATE, FORECAST_DAYS, OPEN_METEO_MODEL, PROCESSED_DATA_DIR,
    RAW_DATA_DIR, START_DATE, STATIONS,
)
from src.mongodb.create_collections import connect, ensure_collections

VALUES = {
    "temperature": "temperature_2m",          # degrees Celsius
    "precipitation": "precipitation_1h",       # mm per hour
    "wind_speed": "wind_speed_10m",           # km/h, station: hourly mean
    "relative_humidity": "relative_humidity_2m",  # percentage points
}
DATASETS = {
    "temperature": ("open_meteo", ["temperature"]),
    "additional": ("open_meteo_extra", ["precipitation", "wind_speed", "relative_humidity"]),
}


def hourly_index():
    return pd.date_range(
        start=pd.Timestamp(START_DATE, tz="UTC"),
        end=pd.Timestamp(END_DATE, tz="UTC") + pd.Timedelta(days=1),
        freq="h", inclusive="left",
    )


def read_hourly(path: Path, station_name: str, station_code: int, columns: list[str], *, forecast=False):
    if not path.is_file():
        raise FileNotFoundError(f"CSV not found: {path}")
    df = pd.read_csv(path)
    required = {"date", "station_id", *columns}
    if forecast:
        required |= {"station_name", "grid_latitude", "grid_longitude", "grid_elevation"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns in {path.name}: {sorted(missing)}")
    if not (df["station_id"].astype(str) == str(station_code)).all():
        raise ValueError(f"Wrong station code in {path}")
    if forecast:
        if not (df["station_name"] == station_name).all():
            raise ValueError(f"Wrong station name in {path}")
        if "model_code" in df and not (df["model_code"] == OPEN_METEO_MODEL).all():
            raise ValueError(f"Wrong model code in {path}")
    times = pd.DatetimeIndex(pd.to_datetime(df["date"], utc=True, errors="raise"))
    if not times.equals(hourly_index()):
        raise ValueError(f"Not exactly the expected ordered 2025 UTC hours: {path}")
    for col in columns:
        df[col] = pd.to_numeric(df[col], errors="raise")
        if not df[col].dropna().map(math.isfinite).all():
            raise ValueError(f"Non-finite numeric values in {path.name}, {col}")
        prefix = next((k for k in VALUES if col == k or col.startswith(f"{k}_day")), None)
        if prefix in {"precipitation", "wind_speed"} and (df[col].dropna() < 0).any():
            raise ValueError(f"Negative values in {path.name}, {col}")
        if prefix == "relative_humidity" and not df[col].dropna().between(0, 100).all():
            raise ValueError(f"Relative humidity out of range in {path.name}, {col}")
    return df, times


def grid_metadata(df, path: Path):
    coords = []
    for col in ("grid_latitude", "grid_longitude", "grid_elevation"):
        numeric = pd.to_numeric(df[col], errors="raise")
        if numeric.isna().any() or abs(float(numeric.max()) - float(numeric.min())) > 1e-6:
            raise ValueError(f"Inconsistent grid metadata in {path}, {col}")
        coords.append(float(numeric.iloc[0]))
    if not (-90 <= coords[0] <= 90 and -180 <= coords[1] <= 180):
        raise ValueError(f"Invalid forecast grid coordinates in {path}")
    return tuple(coords)


def load_station(name, station):
    """Validate every source before any writes for this station."""
    obs_path = PROCESSED_DATA_DIR / f"hungaromet_{name}_2025.csv"
    obs, timestamps = read_hourly(
        obs_path, name, station["station_id"], list(VALUES)
    )
    forecasts = {}
    grids = []
    for dataset, (file_prefix, prefixes) in DATASETS.items():
        path = RAW_DATA_DIR / f"{file_prefix}_{name}_{START_DATE}_{END_DATE}.csv"
        columns = [f"{prefix}_day{day}" for prefix in prefixes for day in FORECAST_DAYS]
        frame, f_times = read_hourly(path, name, station["station_id"], columns, forecast=True)
        if not timestamps.equals(f_times):
            raise ValueError(f"Forecast timestamps differ from observations: {name}/{dataset}")
        grids.append(grid_metadata(frame, path))
        forecasts[dataset] = frame
    if any(abs(left - right) > 1e-5 for left, right in zip(grids[0], grids[1])):
        raise ValueError(f"Temperature and additional forecast grid metadata differ: {name}")
    return obs, forecasts, timestamps, grids[0]


def observation_documents(name, obs, times):
    fields = list(VALUES)
    for time, values in zip(times, obs[fields].itertuples(index=False, name=None)):
        utc_time = time.to_pydatetime()
        mapped = {
            VALUES[field]: float(value)
            for field, value in zip(fields, values)
            if pd.notna(value)
        }
        yield {
            "_id": f"{name}:{utc_time:%Y-%m-%dT%H:%M:%SZ}",
            "station": name,
            "time": utc_time,
            "values": mapped,
        }


def forecast_documents(name, forecasts, times):
    data = {prefix: forecasts[dataset][[f"{prefix}_day{day}" for day in FORECAST_DAYS]].to_numpy()
            for dataset, (_, prefixes) in DATASETS.items() for prefix in prefixes}
    for idx, time in enumerate(times):
        utc_time = time.to_pydatetime()
        for day_pos, day in enumerate(FORECAST_DAYS):
            mapped = {
                VALUES[prefix]: float(data[prefix][idx, day_pos])
                for prefix in VALUES
                if pd.notna(data[prefix][idx, day_pos])
            }
            yield {
                "_id": f"{name}:{utc_time:%Y-%m-%dT%H:%M:%SZ}:d{day}",
                "station": name,
                "valid_at": utc_time,
                "lead_days": int(day),
                "model_code": OPEN_METEO_MODEL,
                "precipitation_primary_analysis": bool(day <= 4),
                "values": mapped,
            }


def bulk_replace(collection, documents, batch_size):
    batch = []
    total = 0
    for document in documents:
        batch.append(ReplaceOne({"_id": document["_id"]}, document, upsert=True))
        if len(batch) >= batch_size:
            collection.bulk_write(batch, ordered=False)
            total += len(batch)
            batch.clear()
    if batch:
        collection.bulk_write(batch, ordered=False)
        total += len(batch)
    return total


def station_document(name, station, grid):
    grid_lat, grid_lon, grid_elevation = grid
    return {
        "_id": name,
        "station_code": int(station["station_id"]),
        "name": station["name"],
        "location": {"type": "Point", "coordinates": [float(station["longitude"]), float(station["latitude"])]},
        "forecast_grid": {"type": "Point", "coordinates": [grid_lon, grid_lat], "elevation_m": grid_elevation},
        "model_code": OPEN_METEO_MODEL,
        "observation_source": "HUNGAROMET",
        "forecast_source": "OPEN_METEO",
        "time_zone": "UTC",
        "year": int(START_DATE[:4]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--station", choices=["all", *STATIONS], default="all")
    parser.add_argument("--check-only", action="store_true", help="Validate input CSVs without connecting to MongoDB")
    parser.add_argument("--batch-size", type=int, default=1000)
    args = parser.parse_args()
    if args.batch_size < 1:
        parser.error("--batch-size must be positive")
    selected = STATIONS if args.station == "all" else {args.station: STATIONS[args.station]}
    client = db = None
    if not args.check_only:
        client, db = connect()
        ensure_collections(db)
    try:
        for name, station in selected.items():
            observations, forecasts, times, grid = load_station(name, station)
            expected_observations = len(times)
            expected_forecasts = len(times) * len(FORECAST_DAYS)
            if args.check_only:
                print(f"{name}: valid CSVs; observations={expected_observations}, forecasts={expected_forecasts}, grid={grid}")
                continue
            db.stations.replace_one({"_id": name}, station_document(name, station, grid), upsert=True)
            count_o = bulk_replace(db.observations, observation_documents(name, observations, times), args.batch_size)
            count_f = bulk_replace(db.forecasts, forecast_documents(name, forecasts, times), args.batch_size)
            if (count_o, count_f) != (expected_observations, expected_forecasts):
                raise AssertionError(f"Unexpected writes for {name}: {count_o}, {count_f}")
            print(f"{name}: observations={count_o}, forecasts={count_f} (upserts, safe to rerun)", flush=True)
        if db is not None:
            print("Finished. Counts:")
            for coll in ("stations", "observations", "forecasts"):
                print(f"  {coll}: {db[coll].count_documents({})}")
    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    main()
