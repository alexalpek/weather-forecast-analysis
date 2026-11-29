-- Helps to locate the missing 233 observations. These are important because a few hours here and there has less impact than continuous hours.
WITH station_variables AS (
    SELECT
        s.STATION_ID,
        v.VARIABLE_ID
    FROM WEATHER_STATION s
    CROSS JOIN WEATHER_VARIABLE v
),
timestamps AS (
    SELECT
        o.STATION_ID,
        o.VARIABLE_ID,
        o.OBSERVED_AT
    FROM OBSERVATION o
    WHERE o.OBSERVED_AT >= TIMESTAMP '2025-01-01 00:00:00'
      AND o.OBSERVED_AT < TIMESTAMP '2026-01-01 00:00:00'

    UNION ALL

    SELECT
        STATION_ID,
        VARIABLE_ID,
        TIMESTAMP '2024-12-31 23:00:00'
    FROM station_variables

    UNION ALL

    SELECT
        STATION_ID,
        VARIABLE_ID,
        TIMESTAMP '2026-01-01 00:00:00'
    FROM station_variables
),
ordered_times AS (
    SELECT
        STATION_ID,
        VARIABLE_ID,
        OBSERVED_AT,
        LEAD(OBSERVED_AT) OVER (
            PARTITION BY STATION_ID, VARIABLE_ID
            ORDER BY OBSERVED_AT
        ) AS NEXT_AT
    FROM timestamps
),
missing_periods AS (
    SELECT
        STATION_ID,
        VARIABLE_ID,
        OBSERVED_AT + INTERVAL '1' HOUR AS MISSING_FROM,
        NEXT_AT - INTERVAL '1' HOUR AS MISSING_TO,
        ROUND(
            (CAST(NEXT_AT AS DATE) -
             CAST(OBSERVED_AT AS DATE)) * 24 - 1
        ) AS MISSING_HOURS
    FROM ordered_times
    WHERE NEXT_AT > OBSERVED_AT + INTERVAL '1' HOUR
)
SELECT
    s.NAME AS STATION,
    v.CODE AS VARIABLE,
    TO_CHAR(m.MISSING_FROM, 'YYYY-MM-DD HH24:MI') AS MISSING_FROM,
    TO_CHAR(m.MISSING_TO, 'YYYY-MM-DD HH24:MI') AS MISSING_TO,
    m.MISSING_HOURS,
    SUM(m.MISSING_HOURS) OVER () AS TOTAL_MISSING,
    COUNT(*) OVER () AS TOTAL_GAPS,
    SUM(CASE WHEN m.MISSING_HOURS = 1 THEN 1 ELSE 0 END)
        OVER () AS SINGLE_HOUR_GAPS
FROM missing_periods m
JOIN WEATHER_STATION s ON s.STATION_ID = m.STATION_ID
JOIN WEATHER_VARIABLE v ON v.VARIABLE_ID = m.VARIABLE_ID
ORDER BY m.MISSING_HOURS DESC, s.NAME, v.CODE
FETCH FIRST 30 ROWS ONLY;