"""Import temperature or additional Open-Meteo Previous Runs forecasts into Oracle.

Use this file as src/database/import_forecasts.py.
Run from the repository root:
    python -m src.database.import_forecasts --dataset additional

Optional:
    python -m src.database.import_forecasts --dataset temperature
    python -m src.database.import_forecasts --dataset all

The existing temperature CSV and FORECAST_VALUE records are not changed.
Existing natural keys are skipped, and all new rows for one file are committed
atomically with the SUCCESS import-batch status.
"""

import argparse
import math

import pandas as pd

from src.config import (
    END_DATE,
    FORECAST_DAYS,
    OPEN_METEO_MODEL,
    RAW_DATA_DIR,
    START_DATE,
    STATIONS,
)
from src.database.connections import get_oracle_connection
from src.database.import_tracking import (
    fail_batch,
    finish_batch,
    register_asset,
    start_batch,
)

# The names on the left match the CSV column prefixes, not Open-Meteo API names.
# Every variable code must already exist in WEATHER_VARIABLE (02_seed_data.sql).
DATASETS = {
    "temperature": {
        "file_prefix": "open_meteo",
        "variables": {"temperature": "TEMPERATURE_2M"},
    },
    "additional": {
        "file_prefix": "open_meteo_extra",
        "variables": {
            "precipitation": "PRECIPITATION_1H",
            "wind_speed": "WIND_SPEED_10M",
            "relative_humidity": "RELATIVE_HUMIDITY_2M",
        },
    },
}

CELL_SELECTION = "nearest"
GRID_COORDINATE_TOLERANCE = 0.00001  # Oracle stores 6 decimal places.
CHUNK_SIZE = 2000


def _unique_float(df: pd.DataFrame, column: str) -> float:
    if column not in df.columns or df[column].isna().any():
        raise ValueError(f"Missing grid metadata: {column}")
    values = pd.to_numeric(df[column], errors="raise")
    if not all(math.isfinite(float(v)) for v in values):
        raise ValueError(f"Invalid numeric grid metadata: {column}")
    if float(values.max() - values.min()) > 1e-8:
        raise ValueError(f"Inconsistent grid metadata: {column}")
    return float(values.iloc[0])


def _load_and_validate(csv_path, station_name: str, station: dict, variables: dict):
    if not csv_path.is_file():
        raise FileNotFoundError(f"Forecast CSV not found: {csv_path}")

    df = pd.read_csv(csv_path)
    if df.empty:
        raise ValueError(f"Empty forecast CSV: {csv_path}")

    required = {
        "date", "station_id", "station_name", "grid_latitude",
        "grid_longitude", "grid_elevation",
        *(f"{prefix}_day{day}" for prefix in variables for day in FORECAST_DAYS),
    }
    missing_columns = required - set(df.columns)
    if missing_columns:
        raise ValueError(f"Missing CSV columns: {sorted(missing_columns)}")

    if not (df["station_id"].astype(str) == str(station["station_id"])).all():
        raise ValueError(f"Station ID mismatch in {csv_path}")
    if not (df["station_name"] == station_name).all():
        raise ValueError(f"Station name mismatch in {csv_path}")
    if "model_code" in df.columns and not (
        df["model_code"] == OPEN_METEO_MODEL
    ).all():
        raise ValueError(f"Forecast model mismatch in {csv_path}")

    # CSV timestamps are UTC. Oracle stores UTC as TIMESTAMP without a timezone.
    timestamps = pd.to_datetime(df["date"], utc=True, errors="raise")
    if timestamps.isna().any() or timestamps.duplicated().any():
        raise ValueError(f"Missing or duplicate UTC dates in {csv_path}")
    expected = pd.date_range(
        start=pd.Timestamp(START_DATE, tz="UTC"),
        end=pd.Timestamp(END_DATE, tz="UTC") + pd.Timedelta(days=1),
        freq="h",
        inclusive="left",
    )
    if not pd.DatetimeIndex(timestamps).equals(expected):
        raise ValueError(
            f"Unexpected UTC hourly range in {csv_path}: "
            f"got {len(df)} rows, expected {len(expected)}"
        )

    valid_at_values = [
        timestamp.to_pydatetime().replace(tzinfo=None)
        for timestamp in timestamps
    ]

    grid = (
        _unique_float(df, "grid_latitude"),
        _unique_float(df, "grid_longitude"),
        _unique_float(df, "grid_elevation"),
    )

    # Validate before creating an IMPORT_BATCH or writing any fact rows.
    numeric_values = {}
    for prefix in variables:
        for day in FORECAST_DAYS:
            column = f"{prefix}_day{day}"
            values = pd.to_numeric(df[column], errors="raise")
            if any(not math.isfinite(float(v)) for v in values.dropna()):
                raise ValueError(f"Infinite or invalid forecast values in {column}")
            populated = values.dropna()
            if prefix in {"precipitation", "wind_speed"} and (populated < 0).any():
                raise ValueError(f"Negative precipitation or wind speed in {column}")
            if prefix == "relative_humidity" and (
                ((populated < 0) | (populated > 100)).any()
            ):
                raise ValueError(f"Relative humidity outside 0–100% in {column}")
            numeric_values[column] = values.tolist()

    return valid_at_values, grid, numeric_values


def _lookup_oracle_metadata(connection, station: dict, grid: tuple, variables: dict):
    grid_lat, grid_lon, grid_elevation = grid
    with connection.cursor() as cursor:
        cursor.execute(
            """SELECT l.LOCATION_ID, l.GRID_LATITUDE, l.GRID_LONGITUDE,
                      l.RESPONSE_ELEVATION_M
               FROM FORECAST_LOCATION l
               JOIN WEATHER_STATION st ON st.STATION_ID = l.STATION_ID
               JOIN DATA_SOURCE station_ds
                    ON station_ds.DATA_SOURCE_ID = st.DATA_SOURCE_ID
               JOIN FORECAST_MODEL m ON m.MODEL_ID = l.MODEL_ID
               JOIN DATA_SOURCE model_ds
                    ON model_ds.DATA_SOURCE_ID = m.DATA_SOURCE_ID
               WHERE station_ds.CODE = 'HUNGAROMET'
                 AND st.STATION_CODE = :station_code
                 AND model_ds.CODE = 'OPEN_METEO'
                 AND m.API_CODE = :model_code
                 AND l.CELL_SELECTION = :cell_selection""",
            station_code=str(station["station_id"]),
            model_code=OPEN_METEO_MODEL,
            cell_selection=CELL_SELECTION,
        )
        locations = cursor.fetchall()

        cursor.execute("SELECT CODE, VARIABLE_ID FROM WEATHER_VARIABLE")
        variable_ids = {str(code): int(vid) for code, vid in cursor.fetchall()}

    matches = [
        row for row in locations
        if abs(float(row[1]) - grid_lat) <= GRID_COORDINATE_TOLERANCE
        and abs(float(row[2]) - grid_lon) <= GRID_COORDINATE_TOLERANCE
    ]
    if len(matches) != 1:
        raise ValueError(
            f"Expected one matching FORECAST_LOCATION, got {len(matches)}. "
            f"CSV grid=({grid_lat}, {grid_lon}), "
            "check the location seed before importing."
        )
    location_id = int(matches[0][0])
    db_elevation = matches[0][3]
    if db_elevation is not None and abs(float(db_elevation) - grid_elevation) > 1:
        raise ValueError(
            f"Grid response elevation differs: CSV={grid_elevation}, "
            f"Oracle={db_elevation}"
        )

    for variable_code in variables.values():
        if variable_code not in variable_ids:
            raise ValueError(f"Missing WEATHER_VARIABLE seed: {variable_code}")

    return location_id, variable_ids


def import_station(connection, station_name: str, station: dict, dataset_name: str) -> None:
    dataset = DATASETS[dataset_name]
    variables = dataset["variables"]
    csv_path = RAW_DATA_DIR / (
        f"{dataset['file_prefix']}_{station_name}_{START_DATE}_{END_DATE}.csv"
    )
    valid_at_values, grid, numeric_values = _load_and_validate(
        csv_path, station_name, station, variables
    )
    location_id, variable_ids = _lookup_oracle_metadata(
        connection, station, grid, variables
    )

    asset_id = register_asset(
        connection, source_code="OPEN_METEO", path=csv_path, asset_type="CSV"
    )
    batch_id = start_batch(
        connection,
        asset_id=asset_id,
        importer_version=f"open-meteo-{dataset_name}-v2",
    )

    try:
        first_timestamp = min(valid_at_values)
        last_timestamp = max(valid_at_values)

        existing = set()
        with connection.cursor() as cursor:
            for variable_code in variables.values():
                variable_id = variable_ids[variable_code]
                cursor.execute(
                    """SELECT VALID_AT, LEAD_TIME_HOURS
                       FROM FORECAST_VALUE
                       WHERE LOCATION_ID = :location_id
                         AND VARIABLE_ID = :variable_id
                         AND VALID_AT >= :first_time
                         AND VALID_AT <= :last_time""",
                    location_id=location_id,
                    variable_id=variable_id,
                    first_time=first_timestamp,
                    last_time=last_timestamp,
                )
                existing.update(
                    (variable_id, valid_at, int(hours))
                    for valid_at, hours in cursor.fetchall()
                )

        rows_read = len(valid_at_values) * len(FORECAST_DAYS) * len(variables)
        missing_count = 0
        already_present = 0
        to_insert = []
        for prefix, variable_code in variables.items():
            variable_id = variable_ids[variable_code]
            for day in FORECAST_DAYS:
                lead_hours = day * 24
                for valid_at, value in zip(
                    valid_at_values, numeric_values[f"{prefix}_day{day}"]
                ):
                    if pd.isna(value):
                        missing_count += 1
                        continue
                    key = (variable_id, valid_at, lead_hours)
                    if key in existing:
                        already_present += 1
                        continue
                    to_insert.append((
                        location_id,
                        variable_id,
                        valid_at,
                        lead_hours,
                        float(value),
                        batch_id,
                    ))
                    existing.add(key)

        insert_sql = """INSERT INTO FORECAST_VALUE
            (LOCATION_ID, VARIABLE_ID, VALID_AT, LEAD_TIME_HOURS,
             PREDICTED_VALUE, IMPORT_BATCH_ID)
            VALUES (:1, :2, :3, :4, :5, :6)"""
        with connection.cursor() as cursor:
            for start in range(0, len(to_insert), CHUNK_SIZE):
                cursor.executemany(
                    insert_sql, to_insert[start:start + CHUNK_SIZE]
                )

        rows_inserted = len(to_insert)
        rows_skipped = missing_count + already_present
        finish_batch(
            connection,
            batch_id=batch_id,
            rows_read=rows_read,
            rows_inserted=rows_inserted,
            rows_skipped=rows_skipped,
        )
        print(
            f"{station_name} / {dataset_name}: batch={batch_id}, "
            f"read={rows_read}, inserted={rows_inserted}, "
            f"already_present={already_present}, missing={missing_count}"
        )
    except Exception as exc:
        fail_batch(connection, batch_id=batch_id, error=exc)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset",
        choices=("additional", "temperature", "all"),
        default="additional",
        help="Which Open-Meteo CSV data to import (default: additional)",
    )
    args = parser.parse_args()
    datasets = ("temperature", "additional") if args.dataset == "all" else (args.dataset,)

    with get_oracle_connection() as connection:
        for station_name, station in STATIONS.items():
            for dataset_name in datasets:
                import_station(connection, station_name, station, dataset_name)


if __name__ == "__main__":
    main()
