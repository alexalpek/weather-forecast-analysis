"""HungaroMet hourly historical station search for the year 2025.

Run with: python -m src.download.discover_hungaromet_stations
"""
from __future__ import annotations

import csv
import io
import math
import re
import unicodedata
from html.parser import HTMLParser

import requests

META_URL = "https://odp.met.hu/climate/observations_hungary/meta/station_meta_auto.csv"
ARCHIVE_URL = "https://odp.met.hu/climate/observations_hungary/hourly/historical/"

TARGETS = {
    "budapest": (47.498, 19.040),
    "debrecen": (47.531, 21.627),
    "szeged": (46.253, 20.141),
    "miskolc": (48.103, 20.779),
}


def normalized(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if not unicodedata.combining(c)).lower())


def get_text(url: str) -> str:
    resp = requests.get(url, timeout=45, headers={"User-Agent": "weather-forecast-analysis/1.0"})
    resp.raise_for_status()
    return resp.content.decode("utf-8-sig", errors="replace")


def parse_metadata(raw: str) -> list[dict]:
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    header_index = next((i for i, line in enumerate(lines)
                         if "stationnumber" in normalized(line) and "latitude" in normalized(line)), None)
    if header_index is None:
        raise ValueError("Incorrect csv headers\n"
                         + "First lines: " + repr(lines[:6]))

    header = lines[header_index].lstrip("#").lstrip("\ufeff")
    delimiter = ";" if header.count(";") >= header.count(",") else ","
    reader = csv.DictReader(io.StringIO("\n".join([header] + lines[header_index + 1:])), delimiter=delimiter)
    items = []
    for row in reader:
        row = {normalized(str(k).lstrip("#")): (v or "").strip() for k, v in row.items() if k is not None}
        try:
            sid = row["stationnumber"].lstrip("#")
            lat = float(row["latitude"].replace(",", "."))
            lon = float(row["longitude"].replace(",", "."))
            name = row.get("stationname", "")
            if not sid.isdigit() or not (45 <= lat <= 49 and 16 <= lon <= 23):
                continue
            items.append({"id": sid, "name": name, "lat": lat, "lon": lon,
                          "elevation": row.get("elevation", "")})
        except (ValueError, KeyError):
            continue
    if not items:
        raise ValueError("No station found!")
    return items


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs: list[str] = []

    def handle_starttag(self, tag: str, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.hrefs.append(href)


def full_year_archives(html: str) -> dict[str, str]:
    parser = Links()
    parser.feed(html)
    found = {}
    for href in parser.hrefs:
        filename = href.rsplit("/", 1)[-1]
        match = re.fullmatch(r"HABP_1H_(\d+)_(\d{8})_(\d{8})_hist\.zip", filename)
        if not match:
            continue
        sid, start, end = match.groups()
        if start <= "20250101" and end >= "20251231":
            found[sid] = filename
    return found


def distance_km(a: float, b: float, c: float, d: float) -> float:
    r = 6371.0088
    la1, la2 = math.radians(a), math.radians(c)
    delta_lat = math.radians(c - a)
    delta_lon = math.radians(d - b)
    h = math.sin(delta_lat / 2)**2 + math.cos(la1) * math.cos(la2) * math.sin(delta_lon / 2)**2
    return 2 * r * math.asin(math.sqrt(h))


def main():
    metadata = parse_metadata(get_text(META_URL))
    archives = full_year_archives(get_text(ARCHIVE_URL))
    print(f"Metadata stations: {len(metadata)} | Zip for 2025: {len(archives)}")

    for city, (clat, clon) in TARGETS.items():
        available = [item for item in metadata if item["id"] in archives]
        available.sort(key=lambda item: distance_km(clat, clon, item["lat"], item["lon"]))
        print(f"== Near {city.upper()} ==")
        for item in available[:6]:
            km = distance_km(clat, clon, item["lat"], item["lon"])
            print(f"  {km:5.1f} km | {item['id']:>6} | {item['name'][:36]:36} "
                  f"| {item['lat']:.4f}, {item['lon']:.4f} "
                  f"| {archives[item['id']]}")
        print()


if __name__ == "__main__":
    main()
