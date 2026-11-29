from pathlib import Path
from src.station_catalog import STATIONS

PROJECT_ROOT = Path(__file__).resolve().parents[1]

RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"
CACHE_PATH = PROJECT_ROOT / ".cache"

FORECAST_DAYS = list(range(1, 8))

START_DATE = "2025-01-01"
END_DATE = "2025-12-31"

OPEN_METEO_MODEL = "ncep_gfs_global"
