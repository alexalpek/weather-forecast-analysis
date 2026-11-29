import os
import re

from dotenv import load_dotenv

from src.config import PROJECT_ROOT
from src.database.connections import get_oracle_connection

USERNAME = "WEATHER_ANALYSIS"


def main():
    load_dotenv(PROJECT_ROOT / ".env")

    password = os.environ["WEATHER_DB_PASSWORD"]

    if not re.fullmatch(r"[A-Za-z0-9_#$!@%-]{12,128}", password):
        raise ValueError("Invalid password format")

    with get_oracle_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                f'CREATE USER {USERNAME} '
                f'IDENTIFIED BY "{password}"'
            )

            cursor.execute(
                f"GRANT CREATE SESSION, "
                f"CREATE TABLE, "
                f"CREATE SEQUENCE, "
                f"CREATE TRIGGER "
                f"TO {USERNAME}"
            )

            cursor.execute(
                f"ALTER USER {USERNAME} "
                f"QUOTA 1G ON USERS"
            )

    print(f"Oracle user {USERNAME} created successfully!")


if __name__ == "__main__":
    main()
