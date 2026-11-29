-- Oracle performance exercise – Query 1 (BASELINE, no optimization)
-- Assignment requirement:
--   Join at least 3 tables, including a large table, with a WHERE filter
--   on a non-key column of the large table.
-- This query joins 4 tables and filters FORECAST_VALUE.PREDICTED_VALUE.
-- Goal: count high-wind forecasts by station and forecast lead day in 2025.
-- Units: km/h. Threshold: 15 km/h (demonstration parameter, not a warning level).
-- Run as the WEATHER_ANALYSIS schema owner.

SELECT
    s.NAME AS STATION_NAME,
    f.LEAD_TIME_HOURS / 24 AS FORECAST_DAY,
    COUNT(*) AS FORECAST_COUNT,
    ROUND(AVG(f.PREDICTED_VALUE), 2) AS AVG_WIND_KMH,
    ROUND(MAX(f.PREDICTED_VALUE), 2) AS MAX_WIND_KMH
FROM FORECAST_VALUE f
JOIN FORECAST_LOCATION l
    ON l.LOCATION_ID = f.LOCATION_ID
JOIN WEATHER_STATION s
    ON s.STATION_ID = l.STATION_ID
JOIN WEATHER_VARIABLE v
    ON v.VARIABLE_ID = f.VARIABLE_ID
WHERE v.CODE = 'WIND_SPEED_10M'
  AND f.PREDICTED_VALUE >= 15
  AND f.VALID_AT >= DATE '2025-01-01'
  AND f.VALID_AT < DATE '2026-01-01'
GROUP BY
    s.NAME,
    f.LEAD_TIME_HOURS
ORDER BY
    s.NAME,
    f.LEAD_TIME_HOURS;
