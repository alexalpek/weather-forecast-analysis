-- 15_multistation_precipitation_1to4.sql
-- Scope: all five stations, forecast lead days 1 through 4 ONLY.
-- IMPORTANT: The fourth day remains provisional; validate archived GFS
-- precipitation integrity separately before using it in final conclusions.
-- Days 5-7 are intentionally retained in FORECAST_VALUE but excluded from
-- the primary meteorological forecast accuracy analysis due to the known
-- possible precipitation archive processing defect.
-- All times are UTC. Precipitation unit: mm/hour accumulated over one hour.
-- Forecast and observation must match variable, station and valid UTC hour.
-- Event threshold for the first query: >= 0.1 mm/hour (researcher-defined).
-- FAR = false alarms / (hits + false alarms), NOT false positive rate.
-- Compare values only where the observation exists; no imputation.

-- A) Annual rain occurrence and amounts: five stations * four lead days = 20 rows.
WITH paired AS (
    SELECT
        s.STATION_ID,
        s.NAME AS STATION_NAME,
        f.LEAD_TIME_HOURS / 24 AS FORECAST_DAY,
        f.PREDICTED_VALUE AS PRED_MM,
        o.OBSERVED_VALUE AS OBS_MM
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
    WHERE v.CODE = 'PRECIPITATION_1H'
      AND f.LEAD_TIME_HOURS IN (24, 48, 72, 96)
),
annual AS (
    SELECT
        STATION_ID,
        STATION_NAME,
        FORECAST_DAY,
        COUNT(*) AS SAMPLE_COUNT,
        ROUND(SUM(PRED_MM), 2) AS FORECAST_SUM_MM,
        ROUND(SUM(OBS_MM), 2) AS OBSERVED_SUM_MM,
        ROUND(AVG(ABS(PRED_MM - OBS_MM)), 3) AS MAE_ALL_MM,
        ROUND(AVG(PRED_MM - OBS_MM), 3) AS BIAS_MM,
        SUM(CASE WHEN PRED_MM >= 0.1 AND OBS_MM >= 0.1 THEN 1 ELSE 0 END) AS HITS,
        SUM(CASE WHEN PRED_MM <  0.1 AND OBS_MM >= 0.1 THEN 1 ELSE 0 END) AS MISSES,
        SUM(CASE WHEN PRED_MM >= 0.1 AND OBS_MM <  0.1 THEN 1 ELSE 0 END) AS FALSE_ALARMS,
        SUM(CASE WHEN PRED_MM <  0.1 AND OBS_MM <  0.1 THEN 1 ELSE 0 END) AS CORRECT_NEGATIVES
    FROM paired
    GROUP BY STATION_ID, STATION_NAME, FORECAST_DAY
)
SELECT
    STATION_NAME,
    FORECAST_DAY,
    SAMPLE_COUNT,
    FORECAST_SUM_MM,
    OBSERVED_SUM_MM,
    MAE_ALL_MM,
    BIAS_MM,
    HITS,
    MISSES,
    FALSE_ALARMS,
    CORRECT_NEGATIVES,
    ROUND(100 * HITS / NULLIF(HITS + MISSES, 0), 2) AS POD_PERCENT,
    ROUND(100 * FALSE_ALARMS / NULLIF(HITS + FALSE_ALARMS, 0), 2) AS FAR_PERCENT,
    ROUND(100 * HITS / NULLIF(HITS + MISSES + FALSE_ALARMS, 0), 2) AS CSI_PERCENT
FROM annual
ORDER BY STATION_NAME, FORECAST_DAY;


-- B) Fourth-day quality check (the 3rd-to-4th-day change) by station/month.
-- This helps identify widespread abrupt reductions but DOES NOT prove that
-- day-4 forecasts are valid or invalid. 5 stations * 12 months * 2 days.
WITH paired AS (
    SELECT
        s.STATION_ID,
        s.NAME AS STATION_NAME,
        EXTRACT(MONTH FROM f.VALID_AT) AS MONTH_NO,
        f.LEAD_TIME_HOURS / 24 AS FORECAST_DAY,
        f.PREDICTED_VALUE AS PRED_MM,
        o.OBSERVED_VALUE AS OBS_MM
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
    WHERE v.CODE = 'PRECIPITATION_1H'
      AND f.LEAD_TIME_HOURS IN (72, 96)
)
SELECT
    STATION_NAME,
    MONTH_NO,
    FORECAST_DAY,
    COUNT(*) AS SAMPLE_COUNT,
    ROUND(SUM(PRED_MM), 2) AS FORECAST_SUM_MM,
    ROUND(SUM(OBS_MM), 2) AS OBSERVED_SUM_MM,
    SUM(CASE WHEN PRED_MM >= 0.1 THEN 1 ELSE 0 END) AS FORECAST_WET_HOURS,
    SUM(CASE WHEN PRED_MM >= 1.0 THEN 1 ELSE 0 END) AS FORECAST_GE_1MM_HOURS,
    ROUND(MAX(PRED_MM), 2) AS MAX_FORECAST_MM
FROM paired
GROUP BY STATION_NAME, MONTH_NO, FORECAST_DAY
ORDER BY STATION_NAME, MONTH_NO, FORECAST_DAY;
