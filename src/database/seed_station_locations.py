"""Idempotently register weather stations and *actual* GFS response grid points.

Requires 2025 Open-Meteo CSVs and sql/02_seed_data.sql to have been applied.
Does not modify OBSERVATION / FORECAST_VALUE facts or WEATHER_VARIABLE.

Run: python -m src.database.seed_station_locations
"""
from __future__ import annotations

import math

import pandas as pd

from src.config import END_DATE, OPEN_METEO_MODEL, RAW_DATA_DIR, START_DATE, STATIONS
from src.database.connections import get_oracle_connection

DATASET_PREFIXES = ("open_meteo", "open_meteo_extra")


def _metadata(csv_path, name: str, station: dict) -> tuple[float, float, float | None]:
    if not csv_path.is_file():
        raise FileNotFoundError(csv_path)
    # Older CSVs (including the original Sopron files) do not contain
    # model_code. The forecast importer treats this field as optional too.
    required_columns = [
        "station_id", "station_name",
        "grid_latitude", "grid_longitude", "grid_elevation",
    ]
    available_columns = set(pd.read_csv(csv_path, nrows=0).columns)
    missing_columns = set(required_columns) - available_columns
    if missing_columns:
        raise ValueError(f"Missing CSV columns {sorted(missing_columns)}: {csv_path.name}")

    selected_columns = required_columns + (["model_code"] if "model_code" in available_columns else [])
    df = pd.read_csv(csv_path, usecols=selected_columns)
    if df.empty or not (df["station_id"].astype(str) == str(station["station_id"])).all():
        raise ValueError(f"Wrong or missing station ID: {csv_path.name}")
    if not (df["station_name"] == name).all():
        raise ValueError(f"Wrong station name: {csv_path.name}")
    if "model_code" in df.columns and not (df["model_code"] == OPEN_METEO_MODEL).all():
        raise ValueError(f"Wrong forecast model: {csv_path.name}")
    values = []
    for column in ("grid_latitude", "grid_longitude", "grid_elevation"):
        series = pd.to_numeric(df[column], errors="raise")
        if series.isna().any():
            raise ValueError(f"Missing {column}: {csv_path.name}")
        numbers = series.to_numpy(dtype=float)
        if not all(math.isfinite(x) for x in numbers) or max(numbers) - min(numbers) > 1e-8:
            raise ValueError(f"Inconsistent {column}: {csv_path.name}")
        values.append(float(numbers[0]))
    return values[0], values[1], values[2]


def seed():
    # Validate *all* inputs before opening transaction; avoid partial seeding.
    prepared = {}
    for name, station in STATIONS.items():
        grids = []
        for prefix in DATASET_PREFIXES:
            path = RAW_DATA_DIR / f"{prefix}_{name}_{START_DATE}_{END_DATE}.csv"
            grids.append(_metadata(path, name, station))
        prepared[name] = (station, grids)

    with get_oracle_connection() as con:
        try:
            with con.cursor() as cursor:
                cursor.execute("SELECT DATA_SOURCE_ID FROM DATA_SOURCE WHERE CODE='HUNGAROMET'")
                row = cursor.fetchone()
                if row is None:
                    raise ValueError("HUNGAROMET source not found; first run 02_seed_data.sql")
                hungaromet_id = int(row[0])
                cursor.execute("""SELECT m.MODEL_ID FROM FORECAST_MODEL m
                                  JOIN DATA_SOURCE ds ON ds.DATA_SOURCE_ID=m.DATA_SOURCE_ID
                                  WHERE ds.CODE='OPEN_METEO' AND m.API_CODE=:code""",
                               code=OPEN_METEO_MODEL)
                row = cursor.fetchone()
                if row is None:
                    raise ValueError("GFS model not found; first run 02_seed_data.sql")
                model_id = int(row[0])

                for name, (station, grids) in prepared.items():
                    cursor.execute("""
                        MERGE INTO WEATHER_STATION st
                        USING (SELECT :dsid AS DATA_SOURCE_ID,
                                      :scode AS STATION_CODE FROM DUAL) s
                        ON (st.DATA_SOURCE_ID=s.DATA_SOURCE_ID AND st.STATION_CODE=s.STATION_CODE)
                        WHEN MATCHED THEN UPDATE SET
                            st.NAME=:sname, st.LATITUDE=:lat, st.LONGITUDE=:lon
                        WHEN NOT MATCHED THEN INSERT
                            (DATA_SOURCE_ID, STATION_CODE, NAME, LATITUDE, LONGITUDE)
                        VALUES (:dsid2, :scode2, :sname2, :lat2, :lon2)
                    """, dsid=hungaromet_id, scode=str(station["station_id"]),
                           sname=station["name"], lat=station["latitude"], lon=station["longitude"],
                           dsid2=hungaromet_id, scode2=str(station["station_id"]),
                           sname2=station["name"], lat2=station["latitude"], lon2=station["longitude"])
                    cursor.execute("""SELECT STATION_ID FROM WEATHER_STATION
                                      WHERE DATA_SOURCE_ID=:dsid AND STATION_CODE=:scode""",
                                   dsid=hungaromet_id, scode=str(station["station_id"]))
                    station_dbid = int(cursor.fetchone()[0])

                    # The two datasets should use the same grid unless Open-Meteo
                    # actually returned different grid cells for them.
                    unique_grids = {}
                    for glat, glon, elev in grids:
                        coordinate_key = (round(glat, 6), round(glon, 6))
                        if coordinate_key in unique_grids and abs(unique_grids[coordinate_key] - elev) > 1:
                            raise ValueError(f"Inconsistent GFS elevation for {name}: {grids}")
                        unique_grids[coordinate_key] = elev
                    for (grid_lat, grid_lon), grid_elev in unique_grids.items():
                        cursor.execute("""
                            MERGE INTO FORECAST_LOCATION loc
                            USING (SELECT :sid AS STATION_ID, :mid AS MODEL_ID,
                                          :cell AS CELL_SELECTION,
                                          :glat AS GRID_LATITUDE,
                                          :glon AS GRID_LONGITUDE FROM DUAL) s
                            ON (loc.STATION_ID=s.STATION_ID AND loc.MODEL_ID=s.MODEL_ID
                                AND loc.CELL_SELECTION=s.CELL_SELECTION
                                AND loc.GRID_LATITUDE=s.GRID_LATITUDE
                                AND loc.GRID_LONGITUDE=s.GRID_LONGITUDE)
                            WHEN MATCHED THEN UPDATE SET
                                loc.REQUEST_LATITUDE=:rlat, loc.REQUEST_LONGITUDE=:rlon,
                                loc.RESPONSE_ELEVATION_M=:elev
                            WHEN NOT MATCHED THEN INSERT
                                (STATION_ID, MODEL_ID, CELL_SELECTION,
                                 REQUEST_LATITUDE, REQUEST_LONGITUDE,
                                 GRID_LATITUDE, GRID_LONGITUDE, RESPONSE_ELEVATION_M)
                            VALUES (:sid2, :mid2, :cell2, :rlat2, :rlon2,
                                    :glat2, :glon2, :elev2)
                        """, sid=station_dbid, mid=model_id, cell="nearest",
                               glat=grid_lat, glon=grid_lon,
                               rlat=station["latitude"], rlon=station["longitude"], elev=grid_elev,
                               sid2=station_dbid, mid2=model_id, cell2="nearest",
                               rlat2=station["latitude"], rlon2=station["longitude"],
                               glat2=grid_lat, glon2=grid_lon, elev2=grid_elev)
                    print(f"{name}: station {station['station_id']}; {len(unique_grids)} GFS grid location(s)")
            con.commit()
        except Exception:
            con.rollback()
            raise


if __name__ == "__main__":
    seed()
