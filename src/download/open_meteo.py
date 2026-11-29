import openmeteo_requests
import pandas as pd
import requests_cache
from retry_requests import retry

from src.config import (
    RAW_DATA_DIR,
    CACHE_PATH,
    STATIONS,
    FORECAST_DAYS,
    START_DATE,
    END_DATE,
    OPEN_METEO_MODEL,
)


def download_forecasts(client, station_name, station):
    print(f"\nDownloading forecasts for {station_name}...")

    params = {
        "latitude": station["latitude"],
        "longitude": station["longitude"],
        "hourly": [
            f"temperature_2m_previous_day{day}"
            for day in FORECAST_DAYS
        ],
        "models": OPEN_METEO_MODEL,
        "timezone": "GMT",
        "start_date": START_DATE,
        "end_date": END_DATE,
        "cell_selection": "nearest",
    }

    responses = client.weather_api(
        "https://previous-runs-api.open-meteo.com/v1/forecast",
        params=params,
    )

    response = responses[0]
    hourly = response.Hourly()

    hourly_data = {
        "date": pd.date_range(
            start=pd.to_datetime(hourly.Time(), unit="s", utc=True),
            end=pd.to_datetime(hourly.TimeEnd(), unit="s", utc=True),
            freq=pd.Timedelta(seconds=hourly.Interval()),
            inclusive="left",
        )
    }

    for index, day in enumerate(FORECAST_DAYS):
        hourly_data[f"temperature_day{day}"] = (
            hourly.Variables(index).ValuesAsNumpy()
        )

    df = pd.DataFrame(hourly_data)

    print("\nMissing forecast values:")
    print(df.isna().sum())

    if len(df) != 8760:
        raise ValueError(
            f"Expected 8760 hourly records, got {len(df)}"
        )

    # Save forecast metadata alongside the values
    df["station_id"] = station["station_id"]
    df["station_name"] = station_name
    df["grid_latitude"] = response.Latitude()
    df["grid_longitude"] = response.Longitude()
    df["grid_elevation"] = response.Elevation()

    output_file = (
            RAW_DATA_DIR
            / f"open_meteo_{station_name}_{START_DATE}_{END_DATE}.csv"
    )

    df.to_csv(output_file, index=False)

    print(f"Records downloaded: {len(df)}")
    print(
        f"Model grid point: "
        f"{response.Latitude()}, {response.Longitude()}"
    )
    print(f"Saved to: {output_file}")


def main():
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)

    cache_session = requests_cache.CachedSession(
        str(CACHE_PATH),
        expire_after=3600,
    )

    retry_session = retry(
        cache_session,
        retries=5,
        backoff_factor=0.2,
    )

    client = openmeteo_requests.Client(session=retry_session)

    for station_name, station in STATIONS.items():
        download_forecasts(client, station_name, station)


if __name__ == "__main__":
    main()
