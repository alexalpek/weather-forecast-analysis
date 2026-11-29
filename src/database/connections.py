
import os

import oracledb
from dotenv import load_dotenv
from pymongo import MongoClient

from src.config import PROJECT_ROOT


load_dotenv(PROJECT_ROOT / ".env")


def get_oracle_admin_connection():
    return oracledb.connect(
        user="SYSTEM",
        password=os.environ["ORACLE_PASSWORD"],
        dsn="localhost:1521/FREEPDB1",
    )


def get_oracle_connection():
    return oracledb.connect(
        user="WEATHER_ANALYSIS",
        password=os.environ["WEATHER_DB_PASSWORD"],
        dsn="localhost:1521/FREEPDB1",
    )


def get_mongo_client():
    return MongoClient(
        host="localhost",
        port=27017,
        username=os.environ["MONGO_USERNAME"],
        password=os.environ["MONGO_PASSWORD"],
        authSource="admin",
        serverSelectionTimeoutMS=5000,
    )


def main():
    print("Testing Oracle application connection...")

    with get_oracle_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT USER FROM DUAL")
            print(f"Connected as: {cursor.fetchone()[0]}")

    print("\nTesting MongoDB connection...")

    with get_mongo_client() as client:
        client.admin.command("ping")
        print("MongoDB connection successful!")


if __name__ == "__main__":
    main()
