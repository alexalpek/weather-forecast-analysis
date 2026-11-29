-- @statement
MERGE INTO DATA_SOURCE d
USING (SELECT 'HUNGAROMET'                                    CODE,
              'HungaroMet'                                    NAME,
              'https://odp.met.hu/climate/'                   BASE_URL,
              'Hungarian meteorological station observations' DESCRIPTION
       FROM DUAL
       UNION ALL
       SELECT 'OPEN_METEO',
              'Open-Meteo',
              'https://open-meteo.com/en/docs/previous-runs-api',
              'Access to archived forecasts from multiple forecast models'
       FROM DUAL) s
ON (d.CODE = s.CODE)
WHEN MATCHED THEN
    UPDATE
    SET d.NAME        = s.NAME,
        d.BASE_URL    = s.BASE_URL,
        d.DESCRIPTION = s.DESCRIPTION
WHEN NOT MATCHED THEN
    INSERT
        (CODE, NAME, BASE_URL, DESCRIPTION)
    VALUES (s.CODE, s.NAME, s.BASE_URL, s.DESCRIPTION);

-- @statement
MERGE INTO WEATHER_VARIABLE v
USING (SELECT 'TEMPERATURE_2M'                                                                        CODE,
              'Air temperature at 2 m'                                                                NAME,
              'degC'                                                                                  UNIT,
              'INSTANTANEOUS'                                                                         VALUE_SEMANTICS,
              'Compared using HungaroMet t and Open-Meteo temperature_2m. Verify observation timing.' DESCRIPTION
       FROM DUAL
       UNION ALL
       SELECT 'PRECIPITATION_1H',
              'Hourly precipitation total',
              'mm',
              'HOURLY_ACCUMULATION',
              'One-hour accumulation; verify accumulation interval alignment between providers.'
       FROM DUAL
       UNION ALL
       SELECT 'WIND_SPEED_10M',
              'Wind speed at 10 m',
              'km/h',
              'HOURLY_MEAN',
              'HungaroMet f (hourly mean wind speed), converted from m/s to km/h.'
       FROM DUAL
       UNION ALL
       SELECT 'RELATIVE_HUMIDITY_2M',
              'Relative humidity at 2 m',
              '%',
              'INSTANTANEOUS',
              'Relative humidity; check observation time conventions before comparison.'
       FROM DUAL) s
ON (v.CODE = s.CODE)
WHEN MATCHED THEN
    UPDATE
    SET v.NAME            = s.NAME,
        v.UNIT            = s.UNIT,
        v.VALUE_SEMANTICS = s.VALUE_SEMANTICS,
        v.DESCRIPTION     = s.DESCRIPTION
WHEN NOT MATCHED THEN
    INSERT
        (CODE, NAME, UNIT, VALUE_SEMANTICS, DESCRIPTION)
    VALUES (s.CODE, s.NAME, s.UNIT, s.VALUE_SEMANTICS, s.DESCRIPTION);

-- @statement
MERGE INTO WEATHER_STATION st
USING (SELECT ds.DATA_SOURCE_ID,
              '13704'             STATION_CODE,
              'Sopron Kuruc-domb' NAME,
              47.6783             LATITUDE,
              16.6022             LONGITUDE,
              232.8               ELEVATION_M
       FROM DATA_SOURCE ds
       WHERE ds.CODE = 'HUNGAROMET') s
ON (st.DATA_SOURCE_ID = s.DATA_SOURCE_ID
    AND st.STATION_CODE = s.STATION_CODE)
WHEN MATCHED THEN
    UPDATE
    SET st.NAME        = s.NAME,
        st.LATITUDE    = s.LATITUDE,
        st.LONGITUDE   = s.LONGITUDE,
        st.ELEVATION_M = s.ELEVATION_M
WHEN NOT MATCHED THEN
    INSERT
        (DATA_SOURCE_ID, STATION_CODE, NAME, LATITUDE, LONGITUDE, ELEVATION_M)
    VALUES (s.DATA_SOURCE_ID, s.STATION_CODE, s.NAME,
            s.LATITUDE, s.LONGITUDE, s.ELEVATION_M);

-- @statement
MERGE INTO FORECAST_MODEL m
USING (SELECT ds.DATA_SOURCE_ID,
              'ncep_gfs_global'                                      API_CODE,
              'NCEP GFS Global'                                      NAME,
              'NOAA / NCEP'                                          PRODUCER,
              'GFS forecasts served by Open-Meteo Previous Runs API' DESCRIPTION
       FROM DATA_SOURCE ds
       WHERE ds.CODE = 'OPEN_METEO') s
ON (m.DATA_SOURCE_ID = s.DATA_SOURCE_ID
    AND m.API_CODE = s.API_CODE)
WHEN MATCHED THEN
    UPDATE
    SET m.NAME        = s.NAME,
        m.PRODUCER    = s.PRODUCER,
        m.DESCRIPTION = s.DESCRIPTION
WHEN NOT MATCHED THEN
    INSERT
        (DATA_SOURCE_ID, API_CODE, NAME, PRODUCER, DESCRIPTION)
    VALUES (s.DATA_SOURCE_ID, s.API_CODE, s.NAME, s.PRODUCER, s.DESCRIPTION);

-- @statement
MERGE INTO FORECAST_LOCATION loc
USING (SELECT st.STATION_ID,
              m.MODEL_ID,
              'nearest' CELL_SELECTION,
              47.6783   REQUEST_LATITUDE,
              16.6022   REQUEST_LONGITUDE,
              47.621216 GRID_LATITUDE,
              16.640625 GRID_LONGITUDE,
              231.0     RESPONSE_ELEVATION_M
       FROM WEATHER_STATION st
                JOIN DATA_SOURCE ds ON ds.DATA_SOURCE_ID = st.DATA_SOURCE_ID
                CROSS JOIN FORECAST_MODEL m
       WHERE ds.CODE = 'HUNGAROMET'
         AND st.STATION_CODE = '13704'
         AND m.API_CODE = 'ncep_gfs_global'
         AND m.DATA_SOURCE_ID = (SELECT ods.DATA_SOURCE_ID
                                 FROM DATA_SOURCE ods
                                 WHERE ods.CODE = 'OPEN_METEO')) s
ON (loc.STATION_ID = s.STATION_ID
    AND loc.MODEL_ID = s.MODEL_ID
    AND loc.CELL_SELECTION = s.CELL_SELECTION
    AND loc.GRID_LATITUDE = s.GRID_LATITUDE
    AND loc.GRID_LONGITUDE = s.GRID_LONGITUDE)
WHEN MATCHED THEN
    UPDATE
    SET loc.REQUEST_LATITUDE     = s.REQUEST_LATITUDE,
        loc.REQUEST_LONGITUDE    = s.REQUEST_LONGITUDE,
        loc.RESPONSE_ELEVATION_M = s.RESPONSE_ELEVATION_M
WHEN NOT MATCHED THEN
    INSERT
    (STATION_ID, MODEL_ID, CELL_SELECTION,
     REQUEST_LATITUDE, REQUEST_LONGITUDE,
     GRID_LATITUDE, GRID_LONGITUDE, RESPONSE_ELEVATION_M)
    VALUES (s.STATION_ID, s.MODEL_ID, s.CELL_SELECTION,
            s.REQUEST_LATITUDE, s.REQUEST_LONGITUDE,
            s.GRID_LATITUDE, s.GRID_LONGITUDE, s.RESPONSE_ELEVATION_M);

-- @statement
MERGE INTO ACCURACY_CRITERION c
USING (SELECT v.VARIABLE_ID,
              'TEMP_1C_80'                                                                           CODE,
              'Within 1 degC in at least 80% of cases'                                               NAME,
              1                                                                                      MAX_ABS_ERROR,
              0.80                                                                                   MIN_SUCCESS_RATE,
              100                                                                                    MIN_SAMPLE_COUNT,
              'Illustrative threshold to compare forecast horizons (not a meteorological standard).' DESCRIPTION
       FROM WEATHER_VARIABLE v
       WHERE v.CODE = 'TEMPERATURE_2M'
       UNION ALL
       SELECT v.VARIABLE_ID,
              'TEMP_2C_80',
              'Within 2 degC in at least 80% of cases',
              2,
              0.80,
              100,
              'Illustrative project criterion; adjust after selecting evaluation methodology.'
       FROM WEATHER_VARIABLE v
       WHERE v.CODE = 'TEMPERATURE_2M'
       UNION ALL
       SELECT v.VARIABLE_ID,
              'TEMP_3C_80',
              'Within 3 degC in at least 80% of cases',
              3,
              0.80,
              100,
              'Illustrative project criterion; adjust after selecting evaluation methodology.'
       FROM WEATHER_VARIABLE v
       WHERE v.CODE = 'TEMPERATURE_2M') s
ON (c.VARIABLE_ID = s.VARIABLE_ID
    AND c.CODE = s.CODE)
WHEN MATCHED THEN
    UPDATE
    SET c.NAME             = s.NAME,
        c.MAX_ABS_ERROR    = s.MAX_ABS_ERROR,
        c.MIN_SUCCESS_RATE = s.MIN_SUCCESS_RATE,
        c.MIN_SAMPLE_COUNT = s.MIN_SAMPLE_COUNT,
        c.DESCRIPTION      = s.DESCRIPTION
WHEN NOT MATCHED THEN
    INSERT
    (VARIABLE_ID, CODE, NAME, MAX_ABS_ERROR,
     MIN_SUCCESS_RATE, MIN_SAMPLE_COUNT, DESCRIPTION)
    VALUES (s.VARIABLE_ID, s.CODE, s.NAME, s.MAX_ABS_ERROR,
            s.MIN_SUCCESS_RATE, s.MIN_SAMPLE_COUNT, s.DESCRIPTION);

-- @statement
COMMIT;

-- Verification queries (run separately from the DML script):
-- SELECT 'DATA_SOURCE' TABLE_NAME, COUNT(*) CNT FROM DATA_SOURCE
-- UNION ALL SELECT 'WEATHER_VARIABLE', COUNT(*) FROM WEATHER_VARIABLE
-- UNION ALL SELECT 'WEATHER_STATION', COUNT(*) FROM WEATHER_STATION
-- UNION ALL SELECT 'FORECAST_MODEL', COUNT(*) FROM FORECAST_MODEL
-- UNION ALL SELECT 'FORECAST_LOCATION', COUNT(*) FROM FORECAST_LOCATION
-- UNION ALL SELECT 'ACCURACY_CRITERION', COUNT(*) FROM ACCURACY_CRITERION;
