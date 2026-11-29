"""Create MongoDB collections and indexes for the weather-analysis project.

Run from project root:
    python -m src.mongodb.create_collections

Connection settings (optional .env):
    MONGO_URI=mongodb://localhost:27017/
    MONGO_DB=weather_analysis

Existing documents are never deleted. Re-running this module is safe.
"""
from __future__ import annotations

import os

from dotenv import load_dotenv
from pymongo import ASCENDING, GEOSPHERE, MongoClient

load_dotenv()


def connect():
    uri = os.getenv("MONGO_URI") or os.getenv("MONGODB_URI") or "mongodb://localhost:27017/"
    name = os.getenv("MONGO_DB", "weather_analysis")
    client = MongoClient(uri, serverSelectionTimeoutMS=10000, tz_aware=True)
    client.admin.command("ping")
    return client, client[name]


COLLECTIONS = {
    "stations": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["_id", "station_code", "name", "location", "forecast_grid", "model_code"],
            "properties": {
                "_id": {"bsonType": "string"},
                "station_code": {"bsonType": "int"},
                "name": {"bsonType": "string"},
                "location": {"bsonType": "object"},
                "forecast_grid": {"bsonType": "object"},
                "model_code": {"bsonType": "string"},
            },
        }
    },
    "observations": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["_id", "station", "time", "values"],
            "properties": {
                "_id": {"bsonType": "string"},
                "station": {"bsonType": "string"},
                "time": {"bsonType": "date"},
                "values": {"bsonType": "object"},
            },
        }
    },
    "forecasts": {
        "$jsonSchema": {
            "bsonType": "object",
            "required": ["_id", "station", "valid_at", "lead_days", "model_code", "values"],
            "properties": {
                "_id": {"bsonType": "string"},
                "station": {"bsonType": "string"},
                "valid_at": {"bsonType": "date"},
                "lead_days": {"bsonType": "int"},
                "model_code": {"bsonType": "string"},
                "values": {"bsonType": "object"},
            },
        }
    },
}


def ensure_collections(db):
    existing = set(db.list_collection_names())
    for name, validator in COLLECTIONS.items():
        if name not in existing:
            db.create_collection(name, validator=validator)
            print(f"Created: {name}")
        else:
            print(f"Exists:  {name} (existing validator unchanged)")

    db.stations.create_index([("station_code", ASCENDING)], unique=True, name="uq_station_code")
    db.stations.create_index([("location", GEOSPHERE)], name="geo_station_location")
    db.observations.create_index(
        [("station", ASCENDING), ("time", ASCENDING)], unique=True, name="uq_observation_hour"
    )
    db.observations.create_index([("time", ASCENDING)], name="idx_observed_time")
    db.forecasts.create_index(
        [("station", ASCENDING), ("valid_at", ASCENDING), ("lead_days", ASCENDING)],
        unique=True, name="uq_forecast_hour_lead",
    )
    db.forecasts.create_index(
        [("lead_days", ASCENDING), ("valid_at", ASCENDING)], name="idx_forecast_lead_time"
    )
    print("Collection indexes are ready.")


def main():
    client, db = connect()
    try:
        ensure_collections(db)
        print(f"MongoDB database: {db.name}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
