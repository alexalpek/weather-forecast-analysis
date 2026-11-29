# Oracle SQL-elemzések dokumentációs naplója

**Projekt:** Meteorológiai előrejelzések megbízhatóságának elemzése historikus adatok alapján  
**Tárgyak:** Projektmunka I / Korszerű adatbázisok  
**Rögzítve:** 2026. november 26.  
**Adatbázis:** Oracle, `WEATHER_ANALYSIS` séma  
**Vizsgált adatok:** Sopron Kuruc-domb; HungaroMet órás mérések + Open-Meteo NCEP GFS Global 2025-ös historikus előrejelzések.

Az elemzési lekérdezések **teljes szövege** a társított `05_forecast_accuracy_queries.sql` fájlban található. A három mentett lekérdezést valóban futtattuk, és az alábbi eredményeket a PyCharm/Oracle kimenetből rögzítettük.

## 1. MAE az előrejelzési időtáv szerint

**SQL:** `05_forecast_accuracy_queries.sql` / `01`. A `FORECAST_VALUE` és `OBSERVATION` párosítása `FORECAST_LOCATION` és `WEATHER_VARIABLE` segítségével, majd `AVG(ABS(f.PREDICTED_VALUE-o.OBSERVED_VALUE))` számítás és `LEAD_TIME_HOURS` szerinti csoportosítás.

**Első próba (2025. július; 1., 3., 5., 7. nap):**

| Nap | Párok száma | MAE (°C) |
|---:|---:|---:|
| 1 | 744 | 1,481 |
| 3 | 744 | 1,850 |
| 5 | 744 | 2,211 |
| 7 | 744 | 3,041 |

**Teljes 2025 (1–7. nap):**

| Nap | Párok száma | MAE (°C) |
|---:|---:|---:|
| 1 | 8760 | 1,475 |
| 2 | 8760 | 1,624 |
| 3 | 8760 | 1,775 |
| 4 | 8760 | 1,940 |
| 5 | 8760 | 2,143 |
| 6 | 8760 | 2,420 |
| 7 | 8760 | 2,699 |

## 2. Éves MAE / BIAS / RMSE / ±2 °C-os találati arány

**SQL:** `05_forecast_accuracy_queries.sql` / `02`. Ugyanazokon az összepárosított rekordokon négy hibamutatót számolunk.

| Nap | Párok száma | MAE (°C) | BIAS (°C) | RMSE (°C) | ±2 °C-on belül (%) |
|---:|---:|---:|---:|---:|---:|
| 1 | 8760 | 1,475 | 0,350 | 1,995 | 74,54 |
| 2 | 8760 | 1,624 | 0,406 | 2,183 | 70,19 |
| 3 | 8760 | 1,775 | 0,370 | 2,389 | 66,59 |
| 4 | 8760 | 1,940 | 0,414 | 2,545 | 61,26 |
| 5 | 8760 | 2,143 | 0,509 | 2,790 | 56,13 |
| 6 | 8760 | 2,420 | 0,541 | 3,143 | 51,04 |
| 7 | 8760 | 2,699 | 0,552 | 3,459 | 46,37 |

**Értelmezés:** minden időtávon pozitív az előjeles átlaghiba; 1 napról 7 napra nő a MAE, és csökken a ±2 °C-os teljesülési arány. Az eredmény csak a választott időszakra, modellre és mérőállomásra vonatkozik; nem országos előrejelzési minősítés.

## 3. Havi MAE / BIAS / ±2 °C-os arány, előrejelzési időtávonként

**SQL:** `05_forecast_accuracy_queries.sql` / `03`. `EXTRACT(MONTH FROM o.OBSERVED_AT)` és `LEAD_TIME_HOURS` alapján csoportosít; **84 eredménysort** adott (12 hónap × 7 horizont).

Néhány, a rögzített kimenetből kiemelhető adat:

| Hónap | Időtáv | MAE (°C) | BIAS (°C) | ±2 °C-on belül (%) |
|---|---:|---:|---:|---:|
| Január | 1 nap | 2,055 | +1,151 | 63,84 |
| Február | 1 nap | 1,025 | +0,368 | 85,86 |
| Június | 7 nap | 3,124 | −0,346 | 40,83 |
| Július | 7 nap | 3,041 | +1,136 | 45,43 |
| Augusztus | 5 nap | 2,426 | +1,711 | 48,92 |
| November | 1 nap | 1,776 | +1,349 | 67,78 |
| December | 5 nap | 2,637 | +2,216 | 40,19 |

**Értelmezés:** a havi MAE és az előjeles torzítás jelentősen változik. Például áprilisban az egynapos BIAS −0,745 °C, decemberben +1,677 °C volt. Ezek leíró eredmények, nem önmagukban igazolt ok-okozati összefüggések. A teljes havi, 84 soros eredmény a PyCharm SQL-kimenetben szerepelt; itt az egyértelműen kiemelhető mutatók kerültek megőrzésre.

## Az SQL dokumentálásához fontos megkötések

- **A mentett SQL-ek az eddig ténylegesen futtatott lekérdezéseknek felelnek meg.** Az akkori adatbázisban csak a soproni hőmérsékleti előrejelzés volt betöltve. Ha több állomást, modellt vagy évet töltünk be, a lekérdezéseket explicit állomás-, modell- és dátumszűréssel kell kiegészíteni, különben az adatok összeadódnak.
- A párosítás kulcsa: állomás (`FORECAST_LOCATION.STATION_ID`), meteorológiai változó és érvényességi UTC-időpont.
- Az órás adatok időben korreláltak, ezért 8760 sor nem jelent 8760 független meteorológiai eseményt.
- A HungaroMet `Q_*` mezők jelentése külön ellenőrzést igényel; a hiányzó adatok kezelése nem egyenlő teljes meteorológiai minőségellenőrzéssel.
- Ezek **elemzési** SQL-ek. A **Korszerű adatbázisok** tantárgy külön előírt, két optimalizálandó lekérdezése, azok végrehajtási tervei és az indexelés előtti/utáni mérések **még nem készültek el**; azokat később külön dokumentáljuk.

## Következő dokumentálási lépések

A további helyszínek, meteorológiai változók és referencia-előrejelzések feldolgozásakor minden új, ténylegesen végrehajtott fontos SQL-t ebbe a gyűjteménybe veszünk fel. A későbbi teljesítményértékeléshez érdemes rögzíteni az SQL-t, az `EXPLAIN PLAN` / `DBMS_XPLAN.DISPLAY_CURSOR` kimenetét, a táblák rekordszámát és a mért futási körülményeket.
