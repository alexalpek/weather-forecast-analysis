# Sopron, 2025 – az első, négyváltozós elemzési szakasz eredményei

**Projekt:** Meteorológiai előrejelzések megbízhatóságának elemzése historikus adatok alapján  
**Forrás:** Open-Meteo Previous Runs (NCEP GFS Global), HungaroMet Sopron Kuruc-domb  
**Feldolgozás:** 2025. január 1. – december 31., UTC, 1–7 napos előrejelzések  
**Státusz:** az alábbi számok a hallgató által Oracle-ben már lefuttatott elemzésekből származnak; leíró eredmények, nem publikált kutatási következtetések.

## Hőmérséklet (`TEMPERATURE_2M`)

| Nap | Párosított órák | MAE (°C) | BIAS (°C) | RMSE (°C) | ±2 °C-on belül |
|---:|---:|---:|---:|---:|---:|
| 1 | 8760 | 1,475 | +0,350 | 1,995 | 74,54% |
| 2 | 8760 | 1,624 | +0,406 | 2,183 | 70,19% |
| 3 | 8760 | 1,775 | +0,370 | 2,389 | 66,59% |
| 4 | 8760 | 1,940 | +0,414 | 2,545 | 61,26% |
| 5 | 8760 | 2,143 | +0,509 | 2,790 | 56,13% |
| 6 | 8760 | 2,420 | +0,541 | 3,143 | 51,04% |
| 7 | 8760 | 2,699 | +0,552 | 3,459 | 46,37% |

## Relatív páratartalom (`RELATIVE_HUMIDITY_2M`)

Minden hibamutató **százalékpontban**, nem relatív százalékban értendő.

| Nap | Párosított órák | MAE (sz.p.) | BIAS (sz.p.) | RMSE (sz.p.) | ±10 sz.p.-on belül |
|---:|---:|---:|---:|---:|---:|
| 1 | 8760 | 9,504 | −3,392 | 12,410 | 63,92% |
| 2 | 8760 | 10,252 | −3,696 | 13,274 | 59,77% |
| 3 | 8760 | 10,842 | −3,671 | 14,104 | 57,85% |
| 4 | 8760 | 11,850 | −4,045 | 15,246 | 54,02% |
| 5 | 8760 | 12,343 | −4,293 | 15,817 | 51,87% |
| 6 | 8760 | 13,295 | −4,027 | 17,053 | 49,19% |
| 7 | 8760 | 13,757 | −3,673 | 17,622 | 47,50% |

## Szélsebesség (`WIND_SPEED_10M`)

Az `f` HungaroMet órás átlagból származó mérési adatok javítása megtörtént. **Módszertani korlát:** az Open-Meteo előrejelzés és a mérés időbeli definíciója nem teljesen azonos.

| Nap | Párosított órák | MAE (km/h) | BIAS (km/h) | RMSE (km/h) | ±5 km/h-n belül |
|---:|---:|---:|---:|---:|---:|
| 1 | 8760 | 4,489 | +2,120 | 6,073 | 66,16% |
| 2 | 8760 | 4,767 | +2,151 | 6,530 | 64,08% |
| 3 | 8760 | 5,243 | +2,233 | 7,193 | 61,26% |
| 4 | 8760 | 5,811 | +2,205 | 7,762 | 54,61% |
| 5 | 8760 | 6,410 | +1,773 | 8,597 | 52,09% |
| 6 | 8760 | 6,923 | +1,531 | 9,246 | 48,44% |
| 7 | 8760 | 7,509 | +1,740 | 9,983 | 45,41% |

## Csapadék (`PRECIPITATION_1H`)

Az összehasonlítható órák száma minden időtávon **8749** (az eredeti 8760-ból 11 hiányzó mérési időpont). 0,1 mm órás eseményküszöbnél 581 esős óra.

| Nap | MAE teljes adaton (mm) | Előrejelzett összeg (mm) | Mért összeg (mm) | POD | FAR | CSI |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0,084 | 490,6 | 591,0 | 53,87% | 58,60% | 30,57% |
| 2 | 0,085 | 467,9 | 591,0 | 51,98% | 58,63% | 29,93% |
| 3 | 0,094 | 457,5 | 591,0 | 45,44% | 65,76% | 24,26% |
| 4 | 0,096 | 344,8 | 591,0 | 26,16% | 75,60% | 14,45% |
| 5 | 0,080 | 167,1 | 591,0 | 20,14% | 78,33% | 11,65% |
| 6 | 0,079 | 122,5 | 591,0 | 11,02% | 88,08% | 6,07% |
| 7 | 0,080 | 147,4 | 591,0 | 14,63% | 86,04% | 7,69% |

### Módszertani döntés: a csapadékelemzés időtávjának korlátozása (2026. november 26.)

> A GFS csapadék-előrejelzéseinek vizsgálata során az ötödik–hetedik napos előrejelzésekben jelentős, szisztematikusnak tűnő csapadékmennyiség-csökkenést azonosítottunk. A jelenség összhangban áll az Open-Meteo nyilvánosan dokumentált, korábbi csapadékadat-feldolgozási hibájával. Az adatok megbízhatóságával kapcsolatos bizonytalanság miatt a csapadék-előrejelzések elsődleges pontossági elemzését az első négy napra korlátozzuk. A hosszabb időtávok adatait megőrizzük, de azokból egyelőre nem vonunk le a GFS modell meteorológiai teljesítményére vonatkozó végleges következtetéseket.

**A döntés alkalmazása:**

- **Csapadék:** az 1–4. napi előrejelzések szerepelnek az elsődleges elemzésben; a **4. nap adatai feltételesen** szerepelnek, mert ott is látható mennyiségi visszaesés, ezért külön validációt igényelnek. Ha ez nem sikerül, az elsődleges tartományt 1–3 napra szűkítjük.
- **5–7. napi csapadék:** csak adatminőségi diagnosztikában szerepel, modellpontossági következtetésben nem. Az Oracle-ben és a nyers CSV-ben megmarad.
- **Hőmérséklet, páratartalom, szél:** változatlanul 1–7 napos elemzés. A szél esetén az eltérő időbeli definíció továbbra is korlát.
- **SQL-szűrés:** a csapadék elsődleges lekérdezéseiben `f.LEAD_TIME_HOURS IN (24, 48, 72, 96)` alkalmazandó (a 4. nap fenntartásával); az adatokat nem töröljük.

**Bizonyíték és bizonytalanság:** az Open-Meteo nyilvános [#1994 hibajelentése](https://github.com/open-meteo/open-meteo/issues/1994) az eredeti GFS kimenet 120 órán túli, háromórás felbontású csapadékának hibás órás átalakításáról szól. A soproni 2025-ös adatsor erre utaló jeleket mutat, de az ok-okozati kapcsolatot **nem bizonyítottuk** eredeti GFS GRIB-adatokkal. Az 1–4. nap teljes hibamentességét sem állítjuk.

**Lehetséges későbbi bővítés:** a 2026-os, javítás előtti és utáni Open-Meteo-adatok összehasonlítása szakdolgozati irány lehet, kontrollált módszertannal. Az esetleges eltérések nem tulajdoníthatók automatikusan az adatfeldolgozási javításnak, mert az időjárás, a modellverziók és a mintavétel is változhatnak. A javítás az adatszolgáltatási feldolgozást, nem magát a GFS meteorológiai modellt érintette.

**Dokumentált ellenőrzések:** `09_precipitation_quantity_and_thresholds.sql` és `10_precipitation_data_quality_diagnostics.sql`; a részletes megfigyeléseket a `precipitation_2025_sopron_diagnostics_notes.md` tartalmazza.

## Következő lépések

1. A csapadék 4. napi adatainak célzott, korlátozott ellenőrzése; ezt követően további négy magyarországi állomás kiválasztása és a 2025-ös historikus adatok ellenőrzése; az állomás- és rácspont-metadata rögzítése.
2. A letöltők, feldolgozók és Oracle-importerek többállomásos futtatásának ellenőrzése. Külön vizsgálandó a már létező Sopron-rekordok újrafuttatása és az egyedi kulcsok kezelése.
3. Állomásonként és évszakonként bontott eredmények, valamint referencia-előrejelzéshez viszonyított skill.
4. A feladatkiírás szerinti Oracle teljesítményvizsgálat: két dokumentált SQL, végrehajtási tervek, mérési körülmények és módosítások előtti/utáni összevetés.

**Fontos:** az eltérő egységű MAE-k és az eltérő toleranciákhoz rendelt találati arányok nem rangsorolhatók közvetlenül a meteorológiai változók között.
