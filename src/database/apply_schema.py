"""
Apply sql/01_schema.sql once against the WEATHER_ANALYSIS Oracle user.
"""

from pathlib import Path
import re

from src.config import PROJECT_ROOT
from src.database.connections import get_oracle_connection

SCHEMA_FILE = PROJECT_ROOT / "sql" / "01_schema.sql"
DELIMITER = "-- @statement"


def load_statements(path: Path) -> list[str]:
    source = path.read_text(encoding="utf-8")
    statements = []
    for part in re.split(r"(?m)^-- @statement[ \t]*$", source)[1:]:
        statement = part.strip()
        if not statement:
            continue
        if statement.endswith("\n/"):
            statement = statement[:-2].rstrip()
        elif statement.endswith(";"):
            statement = statement[:-1].rstrip()
        statements.append(statement)
    return statements


def main() -> None:
    statements = load_statements(SCHEMA_FILE)
    if not statements:
        raise RuntimeError(f"No SQL statements found in {SCHEMA_FILE}")

    with get_oracle_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT USER FROM DUAL")
            current_user = cursor.fetchone()[0]
            if current_user.upper() != "WEATHER_ANALYSIS":
                raise RuntimeError(f"Refusing to create tables as {current_user}")

            cursor.execute("SELECT COUNT(*) FROM USER_TABLES")
            existing_tables = cursor.fetchone()[0]
            if existing_tables:
                raise RuntimeError(
                    f"Schema already contains {existing_tables} table(s). "
                    "Script is intended for a clean schema; no tables were modified."
                )

            for idx, statement in enumerate(statements, start=1):
                first_line = statement.splitlines()[0]
                print(f"[{idx}/{len(statements)}] {first_line[:100]}")
                try:
                    cursor.execute(statement)
                except Exception:
                    print(f"Failed at statement {idx}; earlier Oracle DDL may already be committed.")
                    raise

            print("\nCreated objects:")
            cursor.execute("SELECT TABLE_NAME FROM USER_TABLES ORDER BY TABLE_NAME")
            for (name,) in cursor.fetchall():
                print(f"  TABLE {name}")
            cursor.execute("SELECT SEQUENCE_NAME FROM USER_SEQUENCES ORDER BY SEQUENCE_NAME")
            for (name,) in cursor.fetchall():
                print(f"  SEQUENCE {name}")
            cursor.execute("SELECT TRIGGER_NAME, STATUS FROM USER_TRIGGERS ORDER BY TRIGGER_NAME")
            for name, status in cursor.fetchall():
                print(f"  TRIGGER {name} ({status})")

    print("\nSchema creation finished.")


if __name__ == "__main__":
    main()
