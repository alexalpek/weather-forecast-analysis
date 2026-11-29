import pandas as pd

from src.config import (
    STATIONS,
    RAW_DATA_DIR,
    PROCESSED_DATA_DIR,
)


WEATHER_COLUMNS = {
    "t": "temperature",
    "r": "precipitation",
    "u": "relative_humidity",
    "f": "wind_speed",
}


def process_station(station_name, station):
    station_id = station["station_id"]

    print(f"\nProcessing HungaroMet data for {station_name}...")

    files = list(
        RAW_DATA_DIR.glob(
            f"HABP_1H_{station_id}_*_hist.zip"
        )
    )

    if len(files) != 1:
        raise FileNotFoundError(
            f"Expected one historical ZIP for station "
            f"{station_id}, found {len(files)}"
        )

    zip_file = files[0]

    df = pd.read_csv(
        zip_file,
        sep=";",
        skiprows=4,
        skipinitialspace=True,
        compression="zip",
        low_memory=False,
    )

    df.columns = df.columns.str.strip()

    # Convert time to UTC datetime
    df["date"] = pd.to_datetime(
        df["Time"].astype(str).str.strip(),
        format="%Y%m%d%H%M",
        utc=True,
    )

    # Keep 2025 only
    df = df[
        (df["date"] >= "2025-01-01")
        & (df["date"] < "2026-01-01")
    ].copy()

    if not (df["StationNumber"] == station_id).all():
        raise ValueError(
            f"Unexpected station ID in {zip_file.name}"
        )

    columns = ["date", *WEATHER_COLUMNS.keys()]
    df = df[columns].copy()

    df = df.rename(columns=WEATHER_COLUMNS)

    for column in WEATHER_COLUMNS.values():
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce",
        ).replace(-999, float("nan"))

    df["wind_speed"] = df["wind_speed"] * 3.6

    df["station_id"] = station_id
    df["station_name"] = station_name

    df = df.sort_values("date")

    if df["date"].duplicated().any():
        raise ValueError(
            f"Duplicate timestamps for {station_name}"
        )

    PROCESSED_DATA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_file = (
        PROCESSED_DATA_DIR
        / f"hungaromet_{station_name}_2025.csv"
    )

    df.to_csv(output_file, index=False)

    print(f"Records: {len(df)}")
    print("\nMissing values:")
    print(df.isna().sum())
    print("\nSample data:")
    print(df.head())
    print(f"\nSaved to: {output_file}")


def main():
    for station_name, station in STATIONS.items():
        process_station(station_name, station)


if __name__ == "__main__":
    main()
