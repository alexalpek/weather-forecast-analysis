-- ===========================================================================
-- Projektmunka I / Korszeru adatbazisok
-- Sopron, 2025: szelsebesseg-elorejelzes eves pontossaga
-- ===========================================================================
-- FONTOS: a lekerdezes az egyallomasos, 2025-os adatbazison futott.
-- Tovabbi allomasok/modellek betoltese utan explicit helyszin-, modell-
-- es datumfeltetelt kell hozzaadni; az itt kozolt eredmenyek Sopronra ervenyesek.
-- A MAE/BIAS/RMSE mertekegysege km/h.
-- A +/-5 km/h-os tolerancia elemzesi kuszob, nem meteorologiai szabvány!
-- A modell 10 m-es szeladatainak idobeli definicioja es a HungaroMet
-- f = oras atlag meresi definicioja elter: az eredmeny ertelmezesenel
-- reprezentativitasi/idobeli megfeleltetesi korlatot kell jelezni.

SELECT
    f.LEAD_TIME_HOURS / 24 AS FORECAST_DAY,
    COUNT(*) AS SAMPLE_COUNT,
    ROUND(AVG(ABS(f.PREDICTED_VALUE - o.OBSERVED_VALUE)), 3) AS MAE_KMH,
    ROUND(AVG(f.PREDICTED_VALUE - o.OBSERVED_VALUE), 3) AS BIAS_KMH,
    ROUND(
        SQRT(AVG(POWER(f.PREDICTED_VALUE - o.OBSERVED_VALUE, 2))),
        3
    ) AS RMSE_KMH,
    ROUND(
        100 * AVG(
            CASE
                WHEN ABS(f.PREDICTED_VALUE - o.OBSERVED_VALUE) <= 5
                    THEN 1
                ELSE 0
            END
        ),
        2
    ) AS WITHIN_5KMH_PERCENT
FROM FORECAST_VALUE f
JOIN FORECAST_LOCATION l
    ON l.LOCATION_ID = f.LOCATION_ID
JOIN OBSERVATION o
    ON o.STATION_ID = l.STATION_ID
   AND o.VARIABLE_ID = f.VARIABLE_ID
   AND o.OBSERVED_AT = f.VALID_AT
JOIN WEATHER_VARIABLE v
    ON v.VARIABLE_ID = f.VARIABLE_ID
WHERE v.CODE = 'WIND_SPEED_10M'
GROUP BY f.LEAD_TIME_HOURS
ORDER BY f.LEAD_TIME_HOURS;

/*
TENYLEGESEN KAPOTT KIMENET (nap, par, MAE km/h, BIAS km/h, RMSE km/h, +/-5 km/h %):
1,8760,4.489,2.120,6.073,66.16
2,8760,4.767,2.151,6.530,64.08
3,8760,5.243,2.233,7.193,61.26
4,8760,5.811,2.205,7.762,54.61
5,8760,6.410,1.773,8.597,52.09
6,8760,6.923,1.531,9.246,48.44
7,8760,7.509,1.740,9.983,45.41

Megfigyelesek:
- A MAE 4.489 -> 7.509 km/h, kb. +67.3% az 1. es a 7. nap kozott.
- Pozitiv BIAS minden horizonton: a modell atlagosan nagyobb
  szelsebesseget jelzett a meresnel.
- A BIAS nem novekszik monoton; az abszolut hiba es az RMSE viszont igen.
- A +/-5 km/h-on beluli arany 66.16% -> 45.41%.
- Az eredmenyek egy allomasra, egy evre, egy modellre es ket nem
  teljesen azonos idobeli definicioju szelvaltozora vonatkoznak.
- A 8760 oras par nem 8760 fuggetlen meteorologiai esemeny.
*/
