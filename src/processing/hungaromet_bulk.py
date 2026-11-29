"""Reproducible 2025 HungaroMet ZIP -> processed observation CSV conversion.

Run from repository root:
    python -m src.processing.hungaromet_bulk
    python -m src.processing.hungaromet_bulk --station sopron
    python -m src.processing.hungaromet_bulk --overwrite

Existing processed CSVs are never silently changed. All timestamps are UTC.
"""
from __future__ import annotations

import argparse
import csv
import io
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import PROCESSED_DATA_DIR, RAW_DATA_DIR, STATIONS
from src.download.validate_hungaromet_2025 import download_if_missing, parse_timestamp, valid_number
from src.station_catalog import HISTORICAL_ZIPS, REFERENCE_COUNTS_2025

YEAR_START = datetime(2025, 1, 1, tzinfo=timezone.utc)
YEAR_END = datetime(2026, 1, 1, tzinfo=timezone.utc)
EXPECTED_HOURS = 8760
FIELDS = {
    "t": "temperature",          # degrees Celsius
    "r": "precipitation",        # hourly mm
    "u": "relative_humidity",    # percent
    "f": "wind_speed",           # hourly mean, m/s -> km/h
}
COLUMNS = ["date", "station_id", "temperature", "precipitation", "wind_speed", "relative_humidity"]


def _number(raw: str) -> float | None:
    if not valid_number(raw):
        return None
    return float(raw.strip().replace(",", "."))


def read_2025_zip(zip_path: Path, station_id: int) -> pd.DataFrame:
    """Stream historical ZIP and retain exactly the 2025 UTC hourly observations."""
    values_by_time: dict[datetime, dict] = {}
    with zipfile.ZipFile(zip_path) as archive:
        members = [name for name in archive.namelist() if name.lower().endswith(".csv")]
        if not members:
            raise ValueError(f"No CSV member in {zip_path}")
        for member in members:
            with archive.open(member) as data:
                reader = csv.reader(
                    io.TextIOWrapper(data, encoding="utf-8-sig", errors="replace", newline=""),
                    delimiter=";",
                )
                header = None
                for cells in reader:
                    cells = [item.strip() for item in cells]
                    if not cells:
                        continue
                    normalized = [c.lstrip("#").strip() for c in cells]
                    if "Time" in normalized and all(field in normalized for field in FIELDS):
                        header = {column: index for index, column in enumerate(normalized)}
                        continue
                    if header is None or cells[0].startswith("#") or len(cells) < len(header):
                        continue
                    timestamp = parse_timestamp(cells[header["Time"]])
                    if timestamp is None or not YEAR_START <= timestamp < YEAR_END:
                        continue
                    if "StationNumber" in header:
                        station_number = cells[header["StationNumber"]]
                        if int(station_number) != station_id:
                            raise ValueError(f"Station mismatch: {station_number} in {member}")
                    if timestamp in values_by_time:
                        raise ValueError(f"Duplicate 2025 timestamp: {timestamp}")
                    record = {name: _number(cells[header[source]]) for source, name in FIELDS.items()}
                    if record["wind_speed"] is not None:
                        if record["wind_speed"] < 0:
                            raise ValueError(f"Negative wind speed at {timestamp}")
                        record["wind_speed"] = round(record["wind_speed"] * 3.6, 5)
                    if record["precipitation"] is not None and record["precipitation"] < 0:
                        raise ValueError(f"Negative precipitation at {timestamp}")
                    if record["relative_humidity"] is not None and not 0 <= record["relative_humidity"] <= 100:
                        raise ValueError(f"Out of range humidity at {timestamp}")
                    record["station_id"] = station_id
                    record["date"] = timestamp.isoformat(timespec="seconds")
                    values_by_time[timestamp] = record
                if header is None:
                    raise ValueError(f"No valid header in {member}")

    expected = {YEAR_START + timedelta(hours=hour) for hour in range(EXPECTED_HOURS)}
    missing = expected - values_by_time.keys()
    if missing or len(values_by_time) != EXPECTED_HOURS:
        raise ValueError(f"Incomplete 2025: {len(missing)} missing hours in {zip_path.name}")
    frame = pd.DataFrame((values_by_time[key] for key in sorted(values_by_time)), columns=COLUMNS)
    return frame


def _assert_existing_matches(existing_path: Path, generated: pd.DataFrame) -> None:
    """Guard against overwriting or silently accepting divergent old CSVs."""
    old = pd.read_csv(existing_path)
    if not set(COLUMNS).issubset(old.columns) or len(old) != len(generated):
        raise ValueError(f"Existing CSV has different schema/size: {existing_path}")
    old_dates = pd.to_datetime(old["date"], utc=True, errors="raise")
    new_dates = pd.to_datetime(generated["date"], utc=True, errors="raise")
    if not old_dates.equals(new_dates):
        raise ValueError(f"Existing CSV has different timestamps: {existing_path}")
    if not np.array_equal(old["station_id"].to_numpy(), generated["station_id"].to_numpy()):
        raise ValueError(f"Existing CSV has different station IDs: {existing_path}")
    for column in ("temperature", "precipitation", "wind_speed", "relative_humidity"):
        left = pd.to_numeric(old[column], errors="raise").to_numpy(dtype=float)
        right = pd.to_numeric(generated[column], errors="raise").to_numpy(dtype=float)
        if not np.allclose(left, right, equal_nan=True, rtol=0, atol=0.001):
            raise ValueError(f"Existing CSV differs in '{column}': {existing_path}. Inspect before --overwrite.")


def process_station(name: str, *, overwrite: bool = False) -> Path:
    station = STATIONS[name]
    zip_path = download_if_missing(HISTORICAL_ZIPS[name])
    frame = read_2025_zip(zip_path, int(station["station_id"]))
    counts = {column: int(frame[column].notna().sum()) for column in REFERENCE_COUNTS_2025[name]}
    if counts != REFERENCE_COUNTS_2025[name]:
        print(f"WARNING {name}: source counts changed: {counts}; reference={REFERENCE_COUNTS_2025[name]}")
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    target = PROCESSED_DATA_DIR / f"hungaromet_{name}_2025.csv"
    if target.exists() and not overwrite:
        _assert_existing_matches(target, frame)
        print(f"{name}: existing CSV verified, unchanged: {target.name}; counts={counts}")
    else:
        temporary = target.with_suffix(".csv.tmp")
        try:
            frame.to_csv(temporary, index=False, float_format="%.5f")
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
        print(f"{name}: saved {target.name}; counts={counts}")
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--station", choices=["all", *STATIONS], default="all")
    parser.add_argument("--overwrite", action="store_true", help="Replace an existing CSV after review")
    args = parser.parse_args()
    selected = STATIONS if args.station == "all" else {args.station: STATIONS[args.station]}
    for name in selected:
        process_station(name, overwrite=args.overwrite)


if __name__ == "__main__":
    main()
