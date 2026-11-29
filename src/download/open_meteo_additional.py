"""Download three additional Open-Meteo Previous Runs variables (all 1–7 day horizons).

This runs AFTER the open_meteo.py!
"""

from pathlib import Path

import openmeteo_requests
import pandas as pd
import requests_cache
from retry_requests import retry

from src.config import (
    CACHE_PATH,
    END_DATE,
    FORECAST_DAYS,
    OPEN_METEO_MODEL,
    RAW_DATA_DIR,
    START_DATE,
    STATIONS,
)

API_URL = "https://previous-runs-api.open-meteo.com/v1/forecast"

# Prefix of the CSV column -> Open-Meteo hourly API variable.
# The output column names are, for example, precipitation_day3.
EXTRA_VARIABLES = {
    "precipitation": "precipitation",
    "wind_speed": "wind_speed_10m",
    "relative_humidity": "relative_humidity_2m",
}


def create_client():
    cache_session = requests_cache.CachedSession(
        str(CACHE_PATH), expire_after=3600
    )
    retry_session = retry(cache_session, retries=5, backoff_factor=0.2)
    return openmeteo_requests.Client(session=retry_session)


def download_station(client, station_name: str, station: dict) -> Path:
    # Preserve this exact order when reading hourly.Variables(index).
    requested = [
        (column_prefix, day, f"{api_variable}_previous_day{day}")
        for column_prefix, api_variable in EXTRA_VARIABLES.items()
        for day in FORECAST_DAYS
    ]

    params = {
        "latitude": station["latitude"],
        "longitude": station["longitude"],
        "hourly": [api_field for _, _, api_field in requested],
        "models": OPEN_METEO_MODEL,
        "timezone": "GMT",  # UTC: no daylight-saving shift
        "start_date": START_DATE,
        "end_date": END_DATE,
        "cell_selection": "nearest",
        "wind_speed_unit": "kmh",
        "precipitation_unit": "mm",
    }

    print(f"\nDownloading additional forecasts for {station_name}...")
    responses = client.weather_api(API_URL, params=params)
    if len(responses) != 1:
        raise ValueError(f"Expected 1 Open-Meteo response, got {len(responses)}")

    response = responses[0]
    if response.UtcOffsetSeconds() != 0:
        raise ValueError("Expected UTC/GMT timestamps (UTC offset 0)")

    hourly = response.Hourly()
    if hourly is None or hourly.Interval() != 3600:
        raise ValueError("Open-Meteo did not return hourly (3600 s) data")

    timestamps = pd.date_range(
        start=pd.to_datetime(hourly.Time(), unit="s", utc=True),
        end=pd.to_datetime(hourly.TimeEnd(), unit="s", utc=True),
        freq=pd.Timedelta(seconds=hourly.Interval()),
        inclusive="left",
    )

    expected = pd.date_range(
        start=pd.Timestamp(START_DATE, tz="UTC"),
        end=pd.Timestamp(END_DATE, tz="UTC") + pd.Timedelta(days=1),
        freq="h",
        inclusive="left",
    )
    if not timestamps.equals(expected):
        raise ValueError(
            "Unexpected or incomplete hourly timestamp range: "
            f"returned={len(timestamps)}, expected={len(expected)}"
        )

    data = {"date": timestamps}
    for index, (prefix, day, api_field) in enumerate(requested):
        values = hourly.Variables(index).ValuesAsNumpy()
        if len(values) != len(timestamps):
            raise ValueError(
                f"{api_field}: {len(values)} values for {len(timestamps)} timestamps"
            )
        data[f"{prefix}_day{day}"] = values

    df = pd.DataFrame(data)
    df["station_id"] = station["station_id"]
    df["station_name"] = station_name
    df["model_code"] = OPEN_METEO_MODEL
    df["grid_latitude"] = response.Latitude()
    df["grid_longitude"] = response.Longitude()
    df["grid_elevation"] = response.Elevation()

    print(f"Hourly timestamps: {len(df)}")
    print(
        "Model coordinates: "
        f"{response.Latitude():.6f}, {response.Longitude():.6f}; "
        f"response elevation: {response.Elevation()} m"
    )

    print("\nAvailable data by variable and forecast day:")
    for prefix in EXTRA_VARIABLES:
        counts = []
        for day in FORECAST_DAYS:
            column = f"{prefix}_day{day}"
            count = int(df[column].notna().sum())
            counts.append(count)
            print(f"  {column:27s} {count:5d}/{len(df)} non-null")
        if not any(counts):
            raise ValueError(f"No usable {prefix} forecasts at any horizon")
        if any(count == 0 for count in counts):
            print(f"WARNING: {prefix} is completely missing at one or more horizons")

    # The downloader is intentionally separate from Oracle import.
    # Keep the existing temperature file untouched.
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    output = (
        RAW_DATA_DIR
        / f"open_meteo_extra_{station_name}_{START_DATE}_{END_DATE}.csv"
    )
    df.to_csv(output, index=False)
    print(f"\nSaved: {output}")
    return output


def main() -> None:
    client = create_client()
    for station_name, station in STATIONS.items():
        download_station(client, station_name, station)


if __name__ == "__main__":
    main()
