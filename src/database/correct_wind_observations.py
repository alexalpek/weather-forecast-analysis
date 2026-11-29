"""Correct Sopron's 2025 Oracle wind observations from HungaroMet 'fs' to 'f'.

The original importer used 'fs' (synoptic wind speed), but for the project's
hourly mean wind-speed series we want 'f' (hourly mean wind speed).

The source ZIP remains unchanged. Other variables and forecast values are never
updated. Existing IMPORT_BATCH_ID values are retained, because the source asset
is the same original ZIP; keep this correction script in Git for auditability.

Run from project root:
    python -m src.database.correct_wind_observations          # dry-run
    python -m src.database.correct_wind_observations --apply  # commit corrections
"""

import argparse

import pandas as pd

from src.config import RAW_DATA_DIR, STATIONS
from src.database.connections import get_oracle_connection

YEAR = 2025
WIND_VARIABLE_CODE = "WIND_SPEED_10M"
TOLERANCE = 0.00011  # allow rounding to Oracle NUMBER(14,5)


def read_source(station_name: str, station: dict) -> dict:
    candidates = list(
        RAW_DATA_DIR.glob(f"HABP_1H_{station['station_id']}_*_hist.zip")
    )
    if len(candidates) != 1:
        raise FileNotFoundError(
            f"{station_name}: expected exactly one HungaroMet ZIP, got {len(candidates)}"
        )

    df = pd.read_csv(
        candidates[0], sep=";", skiprows=4, skipinitialspace=True,
        compression="zip", low_memory=False,
    )
    df.columns = df.columns.str.strip()

    if not {"StationNumber", "Time", "f", "fs"}.issubset(df.columns):
        raise ValueError(f"Missing station, time, f or fs column in {candidates[0]}")
    dates = pd.to_datetime(
        df["Time"].astype(str).str.strip(),
        format="%Y%m%d%H%M", utc=True, errors="raise",
    )
    df = df.loc[(dates.dt.year == YEAR)].copy()
    dates = dates.loc[df.index]

    if len(df) != 8760 or dates.duplicated().any():
        raise ValueError(f"Expected 8760 distinct hours in {YEAR}, got {len(df)}")
    if not (pd.to_numeric(df["StationNumber"], errors="raise") == station["station_id"]).all():
        raise ValueError(f"Wrong station code in {candidates[0]}")

    original = pd.to_numeric(df["fs"], errors="raise").replace(-999, float("nan"))
    corrected = pd.to_numeric(df["f"], errors="raise").replace(-999, float("nan"))
    if original.isna().any() or corrected.isna().any():
        raise ValueError("Some source wind measurements are missing; review manually")

    timestamps = dates.dt.tz_localize(None)
    return {
        timestamp.to_pydatetime(): (float(old) * 3.6, float(new) * 3.6)
        for timestamp, old, new in zip(timestamps, original, corrected)
    }


def correct_station(connection, station_name: str, station: dict, apply: bool) -> None:
    source = read_source(station_name, station)

    with connection.cursor() as cursor:
        cursor.execute(
            """SELECT o.OBSERVATION_ID, o.OBSERVED_AT, o.OBSERVED_VALUE
               FROM OBSERVATION o
               JOIN WEATHER_STATION st ON st.STATION_ID = o.STATION_ID
               JOIN DATA_SOURCE ds ON ds.DATA_SOURCE_ID = st.DATA_SOURCE_ID
               JOIN WEATHER_VARIABLE v ON v.VARIABLE_ID = o.VARIABLE_ID
               WHERE ds.CODE = 'HUNGAROMET'
                 AND st.STATION_CODE = :code
                 AND v.CODE = :variable_code
                 AND o.OBSERVED_AT >= TIMESTAMP '2025-01-01 00:00:00'
                 AND o.OBSERVED_AT < TIMESTAMP '2026-01-01 00:00:00'""",
            code=str(station["station_id"]),
            variable_code=WIND_VARIABLE_CODE,
        )
        db_records = cursor.fetchall()

    if len(db_records) != len(source):
        raise ValueError(
            f"{station_name}: expected {len(source)} wind records in Oracle, "
            f"found {len(db_records)}. Do not update an incomplete dataset."
        )

    corrections = []
    already_correct = 0
    for observation_id, observed_at, observed_value in db_records:
        expected = source.get(observed_at)
        if expected is None:
            raise ValueError(f"Unexpected Oracle timestamp: {observed_at}")
        old_value, new_value = expected
        db_value = float(observed_value)

        if abs(db_value - new_value) <= TOLERANCE:
            already_correct += 1
        elif abs(db_value - old_value) <= TOLERANCE:
            corrections.append((new_value, int(observation_id), db_value))
        else:
            raise ValueError(
                f"Oracle wind value at {observed_at} matches neither 'f' nor 'fs': "
                f"db={db_value}, fs={old_value}, f={new_value}"
            )

    print(f"{station_name}: total={len(db_records)}, "
          f"already_correct={already_correct}, to_update={len(corrections)}")

    if not apply:
        print("DRY RUN. No database values were changed. Pass --apply to commit.")
        return

    if not corrections:
        print("Nothing to update.")
        return

    try:
        with connection.cursor() as cursor:
            cursor.executemany(
                """UPDATE OBSERVATION
                   SET OBSERVED_VALUE = :1
                   WHERE OBSERVATION_ID = :2
                     AND ABS(OBSERVED_VALUE - :3) <= 0.00011""",
                corrections,
            )
            if cursor.rowcount != len(corrections):
                raise RuntimeError(
                    f"Concurrent changes detected: updated {cursor.rowcount} "
                    f"of {len(corrections)} rows"
                )
        connection.commit()
        print(f"Updated {len(corrections)} wind observations. COMMIT complete.")
    except Exception:
        connection.rollback()
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Perform and commit updates")
    args = parser.parse_args()

    with get_oracle_connection() as connection:
        station = STATIONS.get("sopron")
        if station is None:
            raise ValueError("The 'sopron' station is missing from src.config.STATIONS")
        correct_station(connection, "sopron", station, args.apply)


if __name__ == "__main__":
    main()
