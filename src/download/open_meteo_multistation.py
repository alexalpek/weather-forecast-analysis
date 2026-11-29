"""Download missing 2025 GFS Previous Runs CSVs for all five stations.

Run:
    python -m src.download.open_meteo_multistation
    python -m src.download.open_meteo_multistation --station budapest

Creates two CSV files per station, preserving the exact column contracts of
src.database.import_forecasts: open_meteo_*.csv and open_meteo_extra_*.csv.
Existing CSV files are left untouched unless --overwrite is supplied.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import openmeteo_requests
import pandas as pd
import requests_cache
from retry_requests import retry

from src.config import CACHE_PATH, END_DATE, FORECAST_DAYS, OPEN_METEO_MODEL, RAW_DATA_DIR, START_DATE, STATIONS

API_URL = "https://previous-runs-api.open-meteo.com/v1/forecast"
VARIABLES = {
    "temperature": "temperature_2m",
    "precipitation": "precipitation",
    "wind_speed": "wind_speed_10m",
    "relative_humidity": "relative_humidity_2m",
}
DATASETS = {
    "temperature": ("open_meteo", ("temperature",)),
    "additional": ("open_meteo_extra", ("precipitation", "wind_speed", "relative_humidity")),
}


def create_client():
    cached = requests_cache.CachedSession(str(CACHE_PATH), expire_after=3600)
    return openmeteo_requests.Client(session=retry(cached, retries=5, backoff_factor=0.2))


def _target(name: str, dataset: str) -> Path:
    prefix = DATASETS[dataset][0]
    return RAW_DATA_DIR / f"{prefix}_{name}_{START_DATE}_{END_DATE}.csv"


def download_station(client, name: str, station: dict, *, overwrite: bool = False) -> None:
    needed = {dataset for dataset in DATASETS if overwrite or not _target(name, dataset).exists()}
    if not needed:
        print(f"{name}: both CSV files already exist; unchanged")
        return

    # Download only the variables needed by the missing dataset(s).
    prefixes = [prefix for dataset in DATASETS if dataset in needed for prefix in DATASETS[dataset][1]]
    requested = [(prefix, day, f"{VARIABLES[prefix]}_previous_day{day}")
                 for prefix in prefixes for day in FORECAST_DAYS]
    params = {
        "latitude": station["latitude"],
        "longitude": station["longitude"],
        "hourly": [api_field for _, _, api_field in requested],
        "models": OPEN_METEO_MODEL,
        "timezone": "GMT",
        "start_date": START_DATE,
        "end_date": END_DATE,
        "cell_selection": "nearest",
        "wind_speed_unit": "kmh",
        "precipitation_unit": "mm",
    }
    print(f"{name}: requesting {len(requested)} hourly series")
    responses = client.weather_api(API_URL, params=params)
    if len(responses) != 1:
        raise ValueError(f"Expected one GFS response, got {len(responses)}")
    response = responses[0]
    if response.UtcOffsetSeconds() != 0:
        raise ValueError(f"{name}: expected UTC response")
    hourly = response.Hourly()
    if hourly is None or hourly.Interval() != 3600:
        raise ValueError(f"{name}: expected hourly response")

    timestamps = pd.date_range(
        start=pd.to_datetime(hourly.Time(), unit="s", utc=True),
        end=pd.to_datetime(hourly.TimeEnd(), unit="s", utc=True),
        freq="h", inclusive="left",
    )
    expected = pd.date_range(
        start=pd.Timestamp(START_DATE, tz="UTC"),
        end=pd.Timestamp(END_DATE, tz="UTC") + pd.Timedelta(days=1),
        freq="h", inclusive="left",
    )
    if not timestamps.equals(expected):
        raise ValueError(f"{name}: expected {len(expected)} ordered UTC hours, got {len(timestamps)}")

    values = {}
    for index, (prefix, day, api_field) in enumerate(requested):
        series = hourly.Variables(index).ValuesAsNumpy()
        if len(series) != len(timestamps):
            raise ValueError(f"{api_field}: {len(series)} values instead of {len(timestamps)}")
        values[f"{prefix}_day{day}"] = series

    metadata = {
        "station_id": station["station_id"],
        "station_name": name,
        "model_code": OPEN_METEO_MODEL,
        "grid_latitude": response.Latitude(),
        "grid_longitude": response.Longitude(),
        "grid_elevation": response.Elevation(),
    }
    if not (-90 <= metadata["grid_latitude"] <= 90 and
            -180 <= metadata["grid_longitude"] <= 180):
        raise ValueError(f"{name}: invalid forecast grid coordinates")

    outputs = {}
    for dataset in needed:
        df = pd.DataFrame({"date": timestamps})
        for prefix in DATASETS[dataset][1]:
            for day in FORECAST_DAYS:
                df[f"{prefix}_day{day}"] = values[f"{prefix}_day{day}"]
        for column, value in metadata.items():
            df[column] = value
        outputs[dataset] = df

    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    for dataset, df in outputs.items():
        target = _target(name, dataset)
        temporary = target.with_suffix(".csv.tmp")
        try:
            df.to_csv(temporary, index=False)
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
        per_col = {col: int(df[col].notna().sum()) for col in df.columns if "_day" in col}
        print(f"{name}/{dataset}: saved {target.name}; min nonnull={min(per_col.values())}; "
              f"grid=({metadata['grid_latitude']:.6f}, {metadata['grid_longitude']:.6f})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--station", choices=["all", *STATIONS], default="all")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    selected = STATIONS if args.station == "all" else {args.station: STATIONS[args.station]}
    if not any(args.overwrite or not _target(name, ds).exists() for name in selected for ds in DATASETS):
        print("All forecast CSV files are already present; nothing to download")
        return
    client = create_client()
    for name, station in selected.items():
        download_station(client, name, station, overwrite=args.overwrite)


if __name__ == "__main__":
    main()
