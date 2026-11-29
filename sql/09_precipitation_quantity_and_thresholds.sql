-- Projectmunka I / weather-forecast-analysis
-- 09_precipitation_quantity_and_thresholds.sql
-- Purpose: quantity-based verification and event-threshold sensitivity
-- Dataset: Sopron, 2025, Open-Meteo GFS vs HungaroMet observations
-- Note: *_previous_dayN is a fixed valid-time lead (N*24h), not a full model-run series.
-- Note: Both datasets' hourly accumulation/time semantics must be verified.
-- Units: millimetres for one-hour precipitation accumulations.

-- A. Precipitation amount verification. The MAE for all hours can be misleading
-- because most hours have no observed precipitation. Therefore include a
-- wet-hour-only MAE in addition to aggregate MAE / RMSE / bias.
WITH paired AS (
    SELECT
        f.LEAD_TIME_HOURS / 24 AS FORECAST_DAY,
        f.PREDICTED_VALUE AS FORECAST_MM,
        o.OBSERVED_VALUE AS OBSERVED_MM
    FROM FORECAST_VALUE f
    JOIN FORECAST_LOCATION l
        ON l.LOCATION_ID = f.LOCATION_ID
    JOIN OBSERVATION o
        ON o.STATION_ID = l.STATION_ID
       AND o.VARIABLE_ID = f.VARIABLE_ID
       AND o.OBSERVED_AT = f.VALID_AT
    JOIN WEATHER_VARIABLE v
        ON v.VARIABLE_ID = f.VARIABLE_ID
    WHERE v.CODE = 'PRECIPITATION_1H'
)
SELECT
    FORECAST_DAY,
    COUNT(*) AS SAMPLE_COUNT,
    ROUND(AVG(ABS(FORECAST_MM - OBSERVED_MM)), 3) AS MAE_ALL_MM,
    ROUND(AVG(FORECAST_MM - OBSERVED_MM), 3) AS BIAS_ALL_MM,
    ROUND(SQRT(AVG(POWER(FORECAST_MM - OBSERVED_MM, 2))), 3) AS RMSE_ALL_MM,
    COUNT(CASE WHEN OBSERVED_MM >= 0.1 THEN 1 END) AS OBSERVED_WET_HOURS,
    ROUND(AVG(CASE WHEN OBSERVED_MM >= 0.1
                   THEN ABS(FORECAST_MM - OBSERVED_MM)
              END), 3) AS MAE_OBSERVED_WET_MM,
    ROUND(SUM(FORECAST_MM), 2) AS FORECAST_SUM_MM,
    ROUND(SUM(OBSERVED_MM), 2) AS OBSERVED_SUM_MM
FROM paired
GROUP BY FORECAST_DAY
ORDER BY FORECAST_DAY;

-- B. Sensitivity of event-based skill to precipitation threshold.
-- A positive event is at least the same threshold in forecast and observation.
-- Report the threshold alongside all categorical metrics.
WITH thresholds AS (
    SELECT 0.1 AS THRESHOLD_MM FROM DUAL UNION ALL
    SELECT 0.5 FROM DUAL UNION ALL
    SELECT 1.0 FROM DUAL UNION ALL
    SELECT 2.0 FROM DUAL
),
paired AS (
    SELECT
        f.LEAD_TIME_HOURS / 24 AS FORECAST_DAY,
        f.PREDICTED_VALUE AS FORECAST_MM,
        o.OBSERVED_VALUE AS OBSERVED_MM
    FROM FORECAST_VALUE f
    JOIN FORECAST_LOCATION l
        ON l.LOCATION_ID = f.LOCATION_ID
    JOIN OBSERVATION o
        ON o.STATION_ID = l.STATION_ID
       AND o.VARIABLE_ID = f.VARIABLE_ID
       AND o.OBSERVED_AT = f.VALID_AT
    JOIN WEATHER_VARIABLE v
        ON v.VARIABLE_ID = f.VARIABLE_ID
    WHERE v.CODE = 'PRECIPITATION_1H'
),
counts AS (
    SELECT
        p.FORECAST_DAY,
        t.THRESHOLD_MM,
        COUNT(*) AS SAMPLE_COUNT,
        SUM(CASE WHEN p.FORECAST_MM >= t.THRESHOLD_MM
                  AND p.OBSERVED_MM >= t.THRESHOLD_MM THEN 1 ELSE 0 END) AS HITS,
        SUM(CASE WHEN p.FORECAST_MM < t.THRESHOLD_MM
                  AND p.OBSERVED_MM >= t.THRESHOLD_MM THEN 1 ELSE 0 END) AS MISSES,
        SUM(CASE WHEN p.FORECAST_MM >= t.THRESHOLD_MM
                  AND p.OBSERVED_MM < t.THRESHOLD_MM THEN 1 ELSE 0 END) AS FALSE_ALARMS,
        SUM(CASE WHEN p.FORECAST_MM < t.THRESHOLD_MM
                  AND p.OBSERVED_MM < t.THRESHOLD_MM THEN 1 ELSE 0 END) AS CORRECT_NEGATIVES
    FROM paired p
    CROSS JOIN thresholds t
    GROUP BY p.FORECAST_DAY, t.THRESHOLD_MM
)
SELECT
    FORECAST_DAY,
    THRESHOLD_MM,
    SAMPLE_COUNT,
    HITS,
    MISSES,
    FALSE_ALARMS,
    CORRECT_NEGATIVES,
    ROUND(100 * HITS / NULLIF(HITS + MISSES, 0), 2) AS POD_PERCENT,
    ROUND(100 * FALSE_ALARMS / NULLIF(HITS + FALSE_ALARMS, 0), 2) AS FAR_PERCENT,
    ROUND(100 * HITS / NULLIF(HITS + MISSES + FALSE_ALARMS, 0), 2) AS CSI_PERCENT
FROM counts
ORDER BY THRESHOLD_MM, FORECAST_DAY;
