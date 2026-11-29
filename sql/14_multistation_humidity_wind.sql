-- 14_multistation_humidity_wind.sql
-- 2025 full-year Open-Meteo GFS Previous Runs vs HungaroMet hourly observations.
-- Relative humidity tolerance: +/-10 percentage points.
-- Wind-speed tolerance: +/-5 km/h.
-- Note: GFS wind-speed value and HungaroMet hourly mean wind-speed
-- do not have identical temporal semantics; report this limitation.
-- Only matched observations are evaluated. No imputation is performed.

WITH paired AS (
    SELECT
        s.NAME AS STATION_NAME,
        v.CODE AS VARIABLE_CODE,
        f.LEAD_TIME_HOURS / 24 AS FORECAST_DAY,
        (f.PREDICTED_VALUE - o.OBSERVED_VALUE) AS ERROR_VALUE,
        CASE v.CODE
            WHEN 'RELATIVE_HUMIDITY_2M' THEN 10
            WHEN 'WIND_SPEED_10M' THEN 5
        END AS TOLERANCE
    FROM FORECAST_VALUE f
    JOIN FORECAST_LOCATION l
        ON l.LOCATION_ID = f.LOCATION_ID
    JOIN WEATHER_STATION s
        ON s.STATION_ID = l.STATION_ID
    JOIN OBSERVATION o
        ON o.STATION_ID = l.STATION_ID
        AND o.VARIABLE_ID = f.VARIABLE_ID
        AND o.OBSERVED_AT = f.VALID_AT
    JOIN WEATHER_VARIABLE v
        ON v.VARIABLE_ID = f.VARIABLE_ID
    WHERE v.CODE IN ('RELATIVE_HUMIDITY_2M', 'WIND_SPEED_10M')
)
SELECT
    STATION_NAME,
    VARIABLE_CODE,
    FORECAST_DAY,
    COUNT(*) AS SAMPLE_COUNT,
    ROUND(AVG(ABS(ERROR_VALUE)), 3) AS MAE,
    ROUND(AVG(ERROR_VALUE), 3) AS BIAS,
    ROUND(SQRT(AVG(ERROR_VALUE * ERROR_VALUE)), 3) AS RMSE,
    MAX(TOLERANCE) AS TOLERANCE,
    ROUND(100 * AVG(
        CASE WHEN ABS(ERROR_VALUE) <= TOLERANCE THEN 1 ELSE 0 END
    ), 2) AS WITHIN_TOLERANCE_PERCENT
FROM paired
GROUP BY STATION_NAME, VARIABLE_CODE, FORECAST_DAY
ORDER BY VARIABLE_CODE, STATION_NAME, FORECAST_DAY;
