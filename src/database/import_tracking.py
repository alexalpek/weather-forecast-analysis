"""Track local source files and their Oracle import runs.

SOURCE_ASSET records the source file and checksum.
IMPORT_BATCH records each attempt to load that file into Oracle.
"""

from hashlib import sha256
from pathlib import Path

import oracledb

from src.config import PROJECT_ROOT


def sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def register_asset(connection, *, source_code: str, path: Path, asset_type: str) -> int:
    """Return the SOURCE_ASSET ID, reusing an existing exact file version."""
    if asset_type not in {"ZIP", "CSV"}:
        raise ValueError(f"Unsupported local asset type: {asset_type}")

    root = PROJECT_ROOT.resolve()
    absolute_path = path.resolve(strict=True)
    try:
        source_ref = absolute_path.relative_to(root).as_posix()
    except ValueError as exc:
        raise ValueError("The asset must be located inside the project directory") from exc

    checksum = sha256_file(absolute_path)

    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT DATA_SOURCE_ID FROM DATA_SOURCE WHERE CODE = :code",
            code=source_code,
        )
        record = cursor.fetchone()
        if record is None:
            raise ValueError(f"Missing DATA_SOURCE seed: {source_code}")
        data_source_id = record[0]

        cursor.execute(
            """SELECT ASSET_ID FROM SOURCE_ASSET
               WHERE DATA_SOURCE_ID = :source_id
                 AND ASSET_TYPE = :asset_type
                 AND SOURCE_REF = :source_ref
                 AND CHECKSUM_SHA256 = :checksum
               ORDER BY ASSET_ID""",
            source_id=data_source_id,
            asset_type=asset_type,
            source_ref=source_ref,
            checksum=checksum,
        )
        record = cursor.fetchone()
        if record is not None:
            return int(record[0])

        new_id = cursor.var(oracledb.DB_TYPE_NUMBER)
        cursor.execute(
            """INSERT INTO SOURCE_ASSET
               (DATA_SOURCE_ID, ASSET_TYPE, SOURCE_REF, CHECKSUM_SHA256)
               VALUES (:source_id, :asset_type, :source_ref, :checksum)
               RETURNING ASSET_ID INTO :new_id""",
            source_id=data_source_id,
            asset_type=asset_type,
            source_ref=source_ref,
            checksum=checksum,
            new_id=new_id,
        )
        return int(new_id.getvalue()[0])


def start_batch(connection, *, asset_id: int, importer_version: str) -> int:
    """Persist a RUNNING batch before loading any fact rows."""
    with connection.cursor() as cursor:
        new_id = cursor.var(oracledb.DB_TYPE_NUMBER)
        cursor.execute(
            """INSERT INTO IMPORT_BATCH (ASSET_ID, IMPORTER_VERSION)
               VALUES (:asset_id, :importer_version)
               RETURNING IMPORT_BATCH_ID INTO :new_id""",
            asset_id=asset_id,
            importer_version=importer_version,
            new_id=new_id,
        )
        batch_id = int(new_id.getvalue()[0])
    connection.commit()
    return batch_id


def finish_batch(
    connection, *, batch_id: int, rows_read: int, rows_inserted: int, rows_skipped: int
) -> None:
    if min(rows_read, rows_inserted, rows_skipped) < 0:
        raise ValueError("Row counts cannot be negative")
    if rows_read != rows_inserted + rows_skipped:
        raise ValueError("rows_read must equal rows_inserted + rows_skipped")

    with connection.cursor() as cursor:
        cursor.execute(
            """UPDATE IMPORT_BATCH SET
                   STATUS = 'SUCCESS',
                   FINISHED_AT = SYSTIMESTAMP,
                   ROWS_READ = :rows_read,
                   ROWS_INSERTED = :rows_inserted,
                   ROWS_SKIPPED = :rows_skipped,
                   ERROR_MESSAGE = NULL
               WHERE IMPORT_BATCH_ID = :batch_id AND STATUS = 'RUNNING'""",
            rows_read=rows_read,
            rows_inserted=rows_inserted,
            rows_skipped=rows_skipped,
            batch_id=batch_id,
        )
        if cursor.rowcount != 1:
            raise RuntimeError(f"Batch {batch_id} is not RUNNING")
    # Commit inserted observations and SUCCESS together.
    connection.commit()


def fail_batch(connection, *, batch_id: int, error: Exception) -> None:
    # Undo only the incomplete fact import; the RUNNING row was committed earlier.
    connection.rollback()
    with connection.cursor() as cursor:
        cursor.execute(
            """UPDATE IMPORT_BATCH SET
                   STATUS = 'FAILED',
                   FINISHED_AT = SYSTIMESTAMP,
                   ERROR_MESSAGE = :error_message
               WHERE IMPORT_BATCH_ID = :batch_id AND STATUS = 'RUNNING'""",
            error_message=str(error)[:2000],
            batch_id=batch_id,
        )
    connection.commit()
