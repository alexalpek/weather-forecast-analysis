"""Download candidate HungaroMet hourly archives and check 2025 coverage.

Run from the project root:
    python -m src.download.validate_hungaromet_2025

Reads ZIP archives; makes no changes to the database.
"""
from __future__ import annotations

import csv
import io
import re
import zipfile
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from src.config import PROJECT_ROOT

ARCHIVE_BASE = "https://odp.met.hu/climate/observations_hungary/hourly/historical/"
RAW_DIR = PROJECT_ROOT / "data" / "raw"

# Single source of truth, shared with the download and import pipelines.
from src.station_catalog import HISTORICAL_ZIPS, STATIONS

VALIDATION_STATIONS = {
    name: (station["station_id"], HISTORICAL_ZIPS[name])
    for name, station in STATIONS.items()
}
FIELDS = ("t", "r", "u", "f")
YEAR_START = datetime(2025, 1, 1, tzinfo=timezone.utc)
YEAR_END = datetime(2026, 1, 1, tzinfo=timezone.utc)
EXPECTED_HOURS = int((YEAR_END - YEAR_START).total_seconds() // 3600)


def download_if_missing(filename: str) -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    destination = RAW_DIR / filename
    if destination.is_file():
        print(f"  Already downloaded: {destination.name}")
        return destination
    url = ARCHIVE_BASE + filename
    temporary = destination.with_suffix(destination.suffix + ".part")
    print(f"  Downloading {url}")
    try:
        with requests.get(url, stream=True, timeout=(15, 120)) as response:
            response.raise_for_status()
            with temporary.open("wb") as target:
                for block in response.iter_content(chunk_size=1024 * 1024):
                    if block:
                        target.write(block)
        if not zipfile.is_zipfile(temporary):
            raise ValueError(f"Downloaded file is not a ZIP archive: {url}")
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination


def parse_timestamp(value: str) -> datetime | None:
    digits = re.sub(r"\D", "", value.strip())
    if len(digits) == 12:
        fmt = "%Y%m%d%H%M"
    elif len(digits) == 10:
        fmt = "%Y%m%d%H"
    else:
        return None
    try:
        return datetime.strptime(digits, fmt).replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def valid_number(value: str) -> bool:
    value = value.strip().replace(",", ".")
    if not value:
        return False
    try:
        number = float(value)
        return number != -999 and number == number and abs(number) != float("inf")
    except ValueError:
        return False


def inspect_zip(filepath: Path) -> dict:
    timestamps: set[datetime] = set()
    duplicates = 0
    nonmissing = Counter()
    data_rows = 0
    with zipfile.ZipFile(filepath) as archive:
        filenames = [name for name in archive.namelist() if name.lower().endswith(".csv")]
        if not filenames:
            raise ValueError(f"No CSV in {filepath.name}")
        for name in filenames:
            with archive.open(name) as binary:
                text = io.TextIOWrapper(binary, encoding="utf-8-sig", errors="replace", newline="")
                reader = csv.reader(text, delimiter=";")
                header: list[str] | None = None
                for cells in reader:
                    cells = [cell.strip() for cell in cells]
                    if not cells:
                        continue
                    normalized = [cell.lstrip("#").strip() for cell in cells]
                    if "Time" in normalized and "t" in normalized:
                        header = normalized
                        missing_cols = set(FIELDS) - set(header)
                        if missing_cols:
                            raise ValueError(f"Missing columns {sorted(missing_cols)} in {name}")
                        time_idx = header.index("Time")
                        column_idx = {field: header.index(field) for field in FIELDS}
                        continue
                    if header is None or cells[0].startswith("#"):
                        continue
                    if len(cells) < len(header):
                        continue
                    timestamp = parse_timestamp(cells[time_idx])
                    if timestamp is None or not (YEAR_START <= timestamp < YEAR_END):
                        continue
                    data_rows += 1
                    if timestamp in timestamps:
                        duplicates += 1
                        continue
                    timestamps.add(timestamp)
                    for field, index in column_idx.items():
                        if valid_number(cells[index]):
                            nonmissing[field] += 1
                if header is None:
                    raise ValueError(f"No recognizable CSV header in {name}")
    return {
        "hours": len(timestamps),
        "duplicates": duplicates,
        "data_rows": data_rows,
        "missing_hours": EXPECTED_HOURS - len(timestamps),
        "counts": nonmissing,
    }


def main() -> None:
    print(f"2025 expected UTC hours: {EXPECTED_HOURS}")
    print("No database modifications will be made.\n")
    for city, (station_id, filename) in VALIDATION_STATIONS.items():
        print(f"== {city.upper()} ({station_id}) ==")
        try:
            path = download_if_missing(filename)
            result = inspect_zip(path)
            print(
                f"  unique hours: {result['hours']}/{EXPECTED_HOURS} | "
                f"missing time slots: {result['missing_hours']} | "
                f"duplicate rows: {result['duplicates']}"
            )
            for field in FIELDS:
                count = result["counts"][field]
                print(f"  {field:>2}: {count}/{EXPECTED_HOURS} valid readings")
        except Exception as exc:
            print(f"  ERROR: {exc}")
        print()


if __name__ == "__main__":
    main()
