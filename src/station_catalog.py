"""Validated HungaroMet stations for the 2025 multi-station study.

Keep station identifiers, coordinates and source filenames in one place.
In src/config.py, replace ONLY the existing STATIONS dictionary with:
    from src.station_catalog import STATIONS
"""

STATIONS = {
    "sopron": {
        "station_id": 13704,
        "name": "Sopron Kuruc-domb",
        "latitude": 47.6783,
        "longitude": 16.6022,
    },
    "budapest": {
        "station_id": 44121,
        "name": "Budapest belterület",
        "latitude": 47.5111,
        "longitude": 19.0281,
    },
    "debrecen": {
        "station_id": 64711,
        "name": "Debrecen repülőtér",
        "latitude": 47.4844,
        "longitude": 21.6056,
    },
    "szeged": {
        "station_id": 58102,
        "name": "Szeged belterület",
        "latitude": 46.2472,
        "longitude": 20.1406,
    },
    "miskolc": {
        "station_id": 52744,
        "name": "Miskolc Diósgyőr",
        "latitude": 48.0947,
        "longitude": 20.7267,
    },
}

HISTORICAL_ZIPS = {
    "sopron": "HABP_1H_13704_20050727_20251231_hist.zip",
    "budapest": "HABP_1H_44121_20020101_20251231_hist.zip",
    "debrecen": "HABP_1H_64711_20161015_20251231_hist.zip",
    "szeged": "HABP_1H_58102_20020101_20251231_hist.zip",
    "miskolc": "HABP_1H_52744_20130627_20251231_hist.zip",
}

# Number of nonmissing readings observed during the preliminary validation.
# Used as an audit reference; a later archive revision can legitimately change it.
REFERENCE_COUNTS_2025 = {
    "sopron": {"temperature": 8760, "precipitation": 8749, "relative_humidity": 8760, "wind_speed": 8760},
    "budapest": {"temperature": 8760, "precipitation": 8760, "relative_humidity": 8760, "wind_speed": 8760},
    "debrecen": {"temperature": 8752, "precipitation": 8760, "relative_humidity": 8752, "wind_speed": 8751},
    "szeged": {"temperature": 8760, "precipitation": 8760, "relative_humidity": 8760, "wind_speed": 8760},
    "miskolc": {"temperature": 8760, "precipitation": 8760, "relative_humidity": 8760, "wind_speed": 8563},
}
