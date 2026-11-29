"""Load processed HungaroMet measurements into Oracle with import tracking.

Run from the project root:
    python -m src.database.import_observations
"""

import pandas as pd

from src.config import PROCESSED_DATA_DIR, RAW_DATA_DIR, STATIONS
from src.database.connections import get_oracle_connection
from src.database.import_tracking import (
    fail_batch,
    finish_batch,
    register_asset,
    start_batch,
)

VARIABLE_COLUMNS = {
    "temperature": "TEMPERATURE_2M",
    "precipitation": "PRECIPITATION_1H",
    "wind_speed": "WIND_SPEED_10M",
    "relative_humidity": "RELATIVE_HUMIDITY_2M",
}


def import_station(connection, station_name: str, station: dict) -> None:
    csv_path = PROCESSED_DATA_DIR / f"hungaromet_{station_name}_2025.csv"
    zip_candidates = list(RAW_DATA_DIR.glob(
        f"HABP_1H_{station['station_id']}_*_hist.zip"
    ))
    if len(zip_candidates) != 1:
        raise FileNotFoundError(
            f"Expected one historical ZIP for {station_name}, found {len(zip_candidates)}"
        )
    if not csv_path.is_file():
        raise FileNotFoundError(f"Missing processed CSV: {csv_path}")

    df = pd.read_csv(csv_path)
    required = {"date", "station_id", *VARIABLE_COLUMNS}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing CSV columns: {sorted(missing)}")
    if not (df["station_id"] == station["station_id"]).all():
        raise ValueError(f"Wrong station IDs in {csv_path}")

    # Remove timezone information only AFTER normalizing to UTC.
    timestamps = pd.to_datetime(df["date"], utc=True).dt.tz_localize(None)
    if timestamps.isna().any() or timestamps.duplicated().any():
        raise ValueError("Missing or duplicate timestamps in processed observations")

    with connection.cursor() as cursor:
        cursor.execute(
            """SELECT st.STATION_ID
               FROM WEATHER_STATION st
               JOIN DATA_SOURCE ds ON ds.DATA_SOURCE_ID = st.DATA_SOURCE_ID
               WHERE ds.CODE = 'HUNGAROMET' AND st.STATION_CODE = :code""",
            code=str(station["station_id"]),
        )
        record = cursor.fetchone()
        if record is None:
            raise ValueError(f"Station {station_name} not found; run 02_seed_data.sql")
        db_station_id = int(record[0])  # Oracle PK, not external HungaroMet station number

        cursor.execute("SELECT CODE, VARIABLE_ID FROM WEATHER_VARIABLE")
        variable_ids = {str(code): int(var_id) for code, var_id in cursor.fetchall()}
        for code in VARIABLE_COLUMNS.values():
            if code not in variable_ids:
                raise ValueError(f"Missing WEATHER_VARIABLE seed: {code}")

    asset_id = register_asset(
        connection, source_code="HUNGAROMET", path=zip_candidates[0], asset_type="ZIP"
    )
    batch_id = start_batch(
        connection, asset_id=asset_id, importer_version="hungaromet-observations-v1"
    )

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """SELECT VARIABLE_ID, OBSERVED_AT FROM OBSERVATION
                   WHERE STATION_ID = :station_id""",
                station_id=db_station_id,
            )
            existing = {(int(vid), ts) for vid, ts in cursor.fetchall()}

        # rows_read counts variable-level candidates (hours * 4), not CSV rows.
        rows_read = len(df) * len(VARIABLE_COLUMNS)
        to_insert = []
        for column, variable_code in VARIABLE_COLUMNS.items():
            variable_id = variable_ids[variable_code]
            values = pd.to_numeric(df[column], errors="raise")
            for timestamp, value in zip(timestamps, values):
                if pd.isna(value):
                    continue
                observed_at = timestamp.to_pydatetime()
                key = (variable_id, observed_at)
                if key in existing:
                    continue
                to_insert.append((
                    db_station_id, variable_id, observed_at,
                    float(value), None, batch_id
                ))
                existing.add(key)

        with connection.cursor() as cursor:
            insert_sql = """INSERT INTO OBSERVATION
                (STATION_ID, VARIABLE_ID, OBSERVED_AT, OBSERVED_VALUE,
                 QUALITY_CODE, IMPORT_BATCH_ID)
                VALUES (:1, :2, :3, :4, :5, :6)"""
            for start in range(0, len(to_insert), 1000):
                cursor.executemany(insert_sql, to_insert[start:start + 1000])

        rows_inserted = len(to_insert)
        rows_skipped = rows_read - rows_inserted
        finish_batch(
            connection, batch_id=batch_id, rows_read=rows_read,
            rows_inserted=rows_inserted, rows_skipped=rows_skipped,
        )
        print(
            f"{station_name}: batch={batch_id}, read={rows_read}, "
            f"inserted={rows_inserted}, skipped={rows_skipped}"
        )
    except Exception as exc:
        fail_batch(connection, batch_id=batch_id, error=exc)
        raise


def main() -> None:
    with get_oracle_connection() as connection:
        for name, station in STATIONS.items():
            import_station(connection, name, station)


if __name__ == "__main__":
    main()
