-- Run as WEATHER_ANALYSIS after:
--   python -m src.database.import_observations

-- Source file and import-run history (one source file can have several attempts).
SELECT ds.CODE AS SOURCE_CODE,
       sa.ASSET_ID,
       sa.ASSET_TYPE,
       sa.SOURCE_REF,
       ib.IMPORT_BATCH_ID,
       ib.STATUS,
       ib.ROWS_READ,
       ib.ROWS_INSERTED,
       ib.ROWS_SKIPPED,
       ib.STARTED_AT,
       ib.FINISHED_AT
FROM SOURCE_ASSET sa
JOIN DATA_SOURCE ds ON ds.DATA_SOURCE_ID = sa.DATA_SOURCE_ID
LEFT JOIN IMPORT_BATCH ib ON ib.ASSET_ID = sa.ASSET_ID
ORDER BY ib.IMPORT_BATCH_ID DESC NULLS LAST;

-- Number of actually stored observations, broken down by station and variable.
SELECT s.NAME AS STATION_NAME,
       v.CODE AS VARIABLE_CODE,
       COUNT(*) AS RECORD_COUNT,
       MIN(o.OBSERVED_AT) AS FIRST_OBSERVED_AT_UTC,
       MAX(o.OBSERVED_AT) AS LAST_OBSERVED_AT_UTC
FROM OBSERVATION o
JOIN WEATHER_STATION s ON s.STATION_ID = o.STATION_ID
JOIN WEATHER_VARIABLE v ON v.VARIABLE_ID = o.VARIABLE_ID
GROUP BY s.NAME, v.CODE
ORDER BY s.NAME, v.CODE;
