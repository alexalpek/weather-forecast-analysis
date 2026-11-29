-- ============================================================================
-- Projektmunka I / Korszeru adatbazisok
-- Sopron, 2025: csapadek-elofordulas verifikacioja (1-7 nap)
-- ============================================================================
-- ILLUSTRATIV KUSZOB: 0.1 mm / ora: kulon kell ellenorizni, hogy
-- a HungaroMet es az Open-Meteo meresi felbontasa indokolja-e.
-- Az elofordulas kulon ertekelendo a csapadekmennyiseg-hibatol.
-- H = talalat; M = elmulasztott esemeny; F = teves riasztas;
-- C = helyes nem-esemeny.
-- POD = H/(H+M), FAR = F/(H+F), CSI = H/(H+M+F).
-- A FAR nem azonos a false positive rate-tel (F/(F+C)).
-- Tobb allomas vagy ev eseten az adatokat explicit szurni kell.

WITH classified AS (
    SELECT
        f.LEAD_TIME_HOURS,
        CASE WHEN f.PREDICTED_VALUE >= 0.1 THEN 1 ELSE 0 END AS PREDICTED_RAIN,
        CASE WHEN o.OBSERVED_VALUE >= 0.1 THEN 1 ELSE 0 END AS OBSERVED_RAIN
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
      AND f.PREDICTED_VALUE IS NOT NULL
      AND o.OBSERVED_VALUE IS NOT NULL
), counts AS (
    SELECT
        LEAD_TIME_HOURS,
        COUNT(*) AS SAMPLE_COUNT,
        SUM(CASE WHEN PREDICTED_RAIN = 1 AND OBSERVED_RAIN = 1 THEN 1 ELSE 0 END) AS H,
        SUM(CASE WHEN PREDICTED_RAIN = 0 AND OBSERVED_RAIN = 1 THEN 1 ELSE 0 END) AS M,
        SUM(CASE WHEN PREDICTED_RAIN = 1 AND OBSERVED_RAIN = 0 THEN 1 ELSE 0 END) AS F,
        SUM(CASE WHEN PREDICTED_RAIN = 0 AND OBSERVED_RAIN = 0 THEN 1 ELSE 0 END) AS C
    FROM classified
    GROUP BY LEAD_TIME_HOURS
)
SELECT
    LEAD_TIME_HOURS / 24 AS FORECAST_DAY,
    SAMPLE_COUNT,
    H AS HITS,
    M AS MISSES,
    F AS FALSE_ALARMS,
    C AS CORRECT_NEGATIVES,
    ROUND(100 * H / NULLIF(H + M, 0), 2) AS POD_PERCENT,
    ROUND(100 * F / NULLIF(H + F, 0), 2) AS FAR_PERCENT,
    ROUND(100 * H / NULLIF(H + M + F, 0), 2) AS CSI_PERCENT
FROM counts
ORDER BY FORECAST_DAY;
