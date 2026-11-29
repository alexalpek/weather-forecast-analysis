-- Oracle performance exercise – Query 2 (BASELINE, no optimization)
-- Assignment requirement:
--   Join at least 2 tables including a large table, use a subquery, and
--   use grouping somewhere.
-- Main query joins FORECAST_VALUE and FORECAST_LOCATION;
-- it also uses a correlated scalar subquery on OBSERVATION and GROUP BY.
-- Goal: number of 2025 temperature forecasts above the station's measured
--       mean temperature during the same year, by station and lead day.
-- IMPORTANT: This is a technical SQL-tuning example, not a forecast skill metric.
-- Run as the WEATHER_ANALYSIS schema owner.

SELECT
    l.STATION_ID,
    f.LEAD_TIME_HOURS / 24 AS FORECAST_DAY,
    COUNT(*) AS FORECASTS_ABOVE_ANNUAL_MEAN,
    ROUND(AVG(f.PREDICTED_VALUE), 2) AS AVG_SELECTED_FORECAST_C
FROM FORECAST_VALUE f
JOIN FORECAST_LOCATION l
    ON l.LOCATION_ID = f.LOCATION_ID
WHERE f.VARIABLE_ID = (
        SELECT v.VARIABLE_ID
        FROM WEATHER_VARIABLE v
        WHERE v.CODE = 'TEMPERATURE_2M'
    )
  AND f.VALID_AT >= DATE '2025-01-01'
  AND f.VALID_AT < DATE '2026-01-01'
  AND f.PREDICTED_VALUE > (
        SELECT AVG(o.OBSERVED_VALUE)
        FROM OBSERVATION o
        WHERE o.STATION_ID = l.STATION_ID
          AND o.VARIABLE_ID = f.VARIABLE_ID
          AND o.OBSERVED_AT >= DATE '2025-01-01'
          AND o.OBSERVED_AT < DATE '2026-01-01'
    )
GROUP BY
    l.STATION_ID,
    f.LEAD_TIME_HOURS
ORDER BY
    l.STATION_ID,
    f.LEAD_TIME_HOURS;
