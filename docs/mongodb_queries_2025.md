# MongoDB-lekérdezések és eredményeik – Korszerű adatbázisok (2025)

**Tantárgy:** Korszerű adatbázisok  
**Adatkészlet:** HungaroMet órás mérések és Open-Meteo/GFS korábbi előrejelzések, 2025, öt magyarországi mérőállomás  
**Állapot:** a 10 lekérdezés lefutott; az alábbi értékek a 2026. november 28-án bemásolt tényleges `mongosh` kimenetből származnak. A MongoDB-t ebben a dokumentációkészítési környezetben nem futtattam újra.

## 1. Cél és kiinduló helyzet

A Korszerű adatbázisok beadandó NoSQL-részében tíz, egymástól eltérő MongoDB-lekérdezést készítettem. A tananyagban tárgyalt `find`, projekció, rendezés, aggregációs pipeline, `$group`, `$lookup` és `$unwind` lehetőségeket szerettem volna bemutatni. Nem célom a lekérdezések mesterséges túlbonyolítása; a különböző műveleteket életszerű meteorológiai feladatokon alkalmaztam.

Az Oracle-adatbázis relációs modelljét a MongoDB-ben nem másoltam át tábláról táblára. Ehelyett egy állomás és időpont négy mért meteorológiai változóját egyetlen beágyazott `values` dokumentumban tároltam. Az előrejelzéseknél az állomás, az érvényességi óra és az előrejelzési időtáv együttesen azonosítja a dokumentumot.

| Gyűjtemény | Dokumentumszám | Tartalom |
|---|---:|---|
| `stations` | 5 | Állomásnév, mérőállomás-azonosító, koordináták, előrejelzési rácspont |
| `observations` | 43 800 | Egy állomás egy órájához tartozó mért értékek |
| `forecasts` | 306 600 | Egy állomás, érvényességi óra és 1–7 napos előrejelzési időtáv értékei |
| **Összesen** | **350 405** | |

A betöltésnél a hiányzó mért értékeket nem helyettesítettem nullával vagy más kitalált értékkel: az adott kulcsot elhagytam a `values` objektumból. Ezért a lekérdezéseknél a hiányzó mezőket külön kell kezelni. A dátumok UTC időpontok.

A szükséges indexeket már a két migrációs fájl egyikében létrehoztam. A `forecasts` gyűjteményben például `(station, valid_at, lead_days)`, az `observations` gyűjteményben pedig `(station, time)` egyedi összetett index segíti az egyértelmű párosítást.

## 2. A tíz lekérdezés megvalósítása és indoklása

A következő lekérdezések a ténylegesen futtatott `src/mongodb/mongodb_queries.js` fájlból származnak. Az egyes kódrészletek a fájlban használt `weatherDb` változóra hivatkoznak, amelyet így hoztam létre:

```javascript
const weatherDb = db.getSiblingDB("weather_analysis");
```

Az egyes kódrészletek a script `title(...)` kiíró segédfüggvényét nem tartalmazzák, mert az csak a konzolkimenet olvashatóságát szolgálta.

### 1. A tíz legmagasabb mért hőmérséklet

**Feladat és döntési indoklás.** Az adatbázisból a legalább 30 °C-os megfigyeléseket választottam ki, majd csökkenő hőmérséklet és növekvő időpont szerint rendeztem őket, és csak az első tíz találatot kértem le. Azért ezt a feladatot választottam, mert egyszerre szemlélteti a szűrést, a projekciót, a rendezést és az eredményszám korlátozását. A küszöb csupán praktikus szelekciós feltétel, nem hivatalos hőségdefiníció.

**Végrehajtott MongoDB-lekérdezés:**

```javascript
printjson(weatherDb.observations.find(
    { "values.temperature_2m": { $gte: 30 } },
    { _id: 0, station: 1, time: 1, "values.temperature_2m": 1 }
).sort({ "values.temperature_2m": -1, time: 1 }).limit(10).toArray());
```

**Tényleges eredmény és értelmezés.** A legmagasabb visszaadott érték 37,7 °C volt Szegeden, 2025. június 26-án 14:00 UTC-kor. Az első tíz találatban Szeged és Budapest szerepelt. Ez a lekérdezés órás mért hőmérsékleteket rangsorol, nem napi maximumokat.

### 2. Hiányzó szélsebesség-mérések Miskolcon

**Feladat és döntési indoklás.** A mérési adatok importálásakor a hiányzó értékeket nem 0-ként mentettem el, hanem elhagytam az adott `values` mezőt. Emiatt a `$exists: false` feltétel a megfelelő ellenőrzés: nem a nulla szélsebességet, hanem a hiányzó mérést azonosítja. A teljes darabszámot külön számolom, de a dokumentálhatóság érdekében csak az első 15 időpontot jelenítem meg.

**Végrehajtott MongoDB-lekérdezés:**

```javascript
print("Hianyzo orak osszesen: " + weatherDb.observations.countDocuments(
    { station: "miskolc", "values.wind_speed_10m": { $exists: false } }
));
printjson(weatherDb.observations.find(
    { station: "miskolc", "values.wind_speed_10m": { $exists: false } },
    { _id: 0, station: 1, time: 1 }
).sort({ time: 1 }).limit(15).toArray());
```

**Tényleges eredmény és értelmezés.** Pontosan 197 hiányzó szélsebesség-mérést kaptam. Az első hiányzó időpontok 2025. április 16-án 08:00 UTC-kor kezdődnek. Ez egyezik a korábbi HungaroMet CSV-ellenőrzéssel; 8563 órában állt rendelkezésre mért szélsebesség.

### 3. Éves átlagos mért hőmérséklet állomásonként

**Feladat és döntési indoklás.** Először kiszűrtem a hőmérséklettel rendelkező mérési dokumentumokat, majd állomásonként csoportosítottam őket. A `$avg` a mért értékek átlagát, a `$sum: 1` a felhasznált minták számát számítja ki. Azért szerepeltetem a mintaszámot is, mert azonos időszak ellenére eltérhet a ténylegesen rendelkezésre álló adatok mennyisége.

**Végrehajtott MongoDB-lekérdezés:**

```javascript
printjson(weatherDb.observations.aggregate([
    { $match: { "values.temperature_2m": { $exists: true } } },
    { $group: {
        _id: "$station",
        sample_count: { $sum: 1 },
        avg_temperature_c: { $avg: "$values.temperature_2m" }
    } },
    { $project: {
        _id: 0,
        station: "$_id",
        sample_count: 1,
        avg_temperature_c: { $round: ["$avg_temperature_c", 2] }
    } },
    { $sort: { station: 1 } }
]).toArray());
```

**Tényleges eredmény és értelmezés.** Budapest: 13,14 °C (8760 óra), Debrecen: 12,13 °C (8752 óra), Miskolc: 11,62 °C (8760 óra), Sopron: 11,59 °C (8760 óra), Szeged: 13,81 °C (8760 óra). Az adatok a kiválasztott mérőállomásokra vonatkoznak, nem az adott városok teljes területének reprezentatív éves átlagára.

### 4. Sopron havi átlaghőmérséklete

**Feladat és döntési indoklás.** Egyetlen állomásra szűrtem, majd az UTC időbélyegből `$month` segítségével előállítottam a hónapot. A havi `$group` csoportokban átlagot és mintaszámot számítok. Az időzónát kifejezetten UTC-ben rögzítettem, hogy a feldolgozás egyezzen a projekt többi részével, és a helyi időzóna ne módosítsa észrevétlenül a hónaphatárt.

**Végrehajtott MongoDB-lekérdezés:**

```javascript
printjson(weatherDb.observations.aggregate([
    { $match: { station: "sopron", "values.temperature_2m": { $exists: true } } },
    { $group: {
        _id: { $month: { date: "$time", timezone: "UTC" } },
        sample_count: { $sum: 1 },
        avg_temperature_c: { $avg: "$values.temperature_2m" }
    } },
    { $project: {
        _id: 0,
        month: "$_id",
        sample_count: 1,
        avg_temperature_c: { $round: ["$avg_temperature_c", 2] }
    } },
    { $sort: { month: 1 } }
]).toArray());
```

**Tényleges eredmény és értelmezés.** Sopronban február 1,71 °C, június 21,85 °C, július 21,27 °C, augusztus 21,26 °C volt; mind a 12 hónapra eredmény született. Ezek havi átlagok, nem havi maximumok.

### 5. Legmagasabb mért órás átlagos szélsebesség

**Feladat és döntési indoklás.** Azokat a dokumentumokat vettem figyelembe, amelyekben található szélsebesség. Állomásonként a `$max` operátorral kiválasztottam a legnagyobb értéket, és a feldolgozott órák számát is megadtam. A változó a HungaroMet `f` mezőjéből származó órás átlagos szélsebesség km/h-ban: ezért a kapott szélsőértéket nem nevezem széllökésnek.

**Végrehajtott MongoDB-lekérdezés:**

```javascript
printjson(weatherDb.observations.aggregate([
    { $match: { "values.wind_speed_10m": { $exists: true } } },
    { $group: {
        _id: "$station",
        sample_count: { $sum: 1 },
        max_wind_kmh: { $max: "$values.wind_speed_10m" }
    } },
    { $sort: { max_wind_kmh: -1 } }
]).toArray());
```

**Tényleges eredmény és értelmezés.** Sopron: 45,00 km/h; Budapest: 43,56 km/h; Debrecen: 43,20 km/h; Szeged: 34,92 km/h; Miskolc: 25,92 km/h. Miskolcon a mintaszám 8563, mert 197 órához nincs széladat.

### 6. Csapadékos órák száma állomásonként

**Feladat és döntési indoklás.** A csapadékos órát a projektben használt legalább 0,1 mm-es órás mérési küszöbbel definiáltam. A `$match` kizárja a nullás, illetve hiányzó csapadékmennyiségeket, a `$group` és `$sum: 1` pedig állomásonként számolja a találatokat. A 0,1 mm itt előre rögzített elemzési küszöb, nem valamennyi meteorológiai alkalmazásra érvényes szabvány.

**Végrehajtott MongoDB-lekérdezés:**

```javascript
printjson(weatherDb.observations.aggregate([
    { $match: { "values.precipitation_1h": { $gte: 0.1 } } },
    { $group: { _id: "$station", wet_hours: { $sum: 1 } } },
    { $sort: { wet_hours: -1 } }
]).toArray());
```

**Tényleges eredmény és értelmezés.** Miskolc 585, Sopron 581, Szeged 464, Debrecen 457, Budapest 430 csapadékos órával szerepelt. A számok kizárólag az adott küszöb szerinti órák gyakoriságát jelzik, és nem az éves csapadékmennyiséget.

### 7. Átlagos előrejelzett hőmérséklet állomásonként és időtávonként

**Feladat és döntési indoklás.** Az előrejelzés-dokumentumokban a változókat egy dokumentum tartalmazza, az időtáv pedig `lead_days` mezőként szerepel. Állomás és előrejelzési időtáv szerint összetett csoportkulcsot használtam, így nem keverednek össze az 1–7 nappal korábban készült előrejelzések. Azért nem számolok itt hibát, mert a lekérdezés célja kizárólag az aggregálás bemutatása, nem a pontosság mérése.

**Végrehajtott MongoDB-lekérdezés:**

```javascript
printjson(weatherDb.forecasts.aggregate([
    { $match: { "values.temperature_2m": { $exists: true } } },
    { $group: {
        _id: { station: "$station", lead_days: "$lead_days" },
        sample_count: { $sum: 1 },
        avg_temperature_c: { $avg: "$values.temperature_2m" }
    } },
    { $project: {
        _id: 0,
        station: "$_id.station",
        lead_days: "$_id.lead_days",
        sample_count: 1,
        avg_temperature_c: { $round: ["$avg_temperature_c", 2] }
    } },
    { $sort: { station: 1, lead_days: 1 } }
]).toArray());
```

**Tényleges eredmény és értelmezés.** Mind az öt állomás hét időtávjára 35 sor keletkezett, csoportonként 8760 előrejelzett órával. Például Sopronban az előrejelzett hőmérsékletek éves átlaga 11,94 °C (1. nap) és 12,14 °C (7. nap) volt. Az átlagértékek különbsége önmagában nem a pontosság különbsége.

### 8. Csapadék-előrejelzési összegek az első négy napra

**Feladat és döntési indoklás.** A korábbi 2025-ös adatminőségi vizsgálatban az 5–7. napi csapadék-előrejelzések archív feldolgozásával kapcsolatban bizonytalanságot azonosítottam. Ezért csak a `precipitation_primary_analysis: true` jelölésű, 1–4. napi dokumentumokat vontam be. Az egyes előrejelzési időtávokat külön csoportosítom, mert ugyanarra a 2025-ös órára különböző korábbi előrejelzések tartoznak; nem lenne értelme ezeket egyetlen éves csapadékösszeggé összeadni.

**Végrehajtott MongoDB-lekérdezés:**

```javascript
printjson(weatherDb.forecasts.aggregate([
    { $match: {
        precipitation_primary_analysis: true,
        "values.precipitation_1h": { $exists: true }
    } },
    { $group: {
        _id: { station: "$station", lead_days: "$lead_days" },
        sample_count: { $sum: 1 },
        forecast_total_mm: { $sum: "$values.precipitation_1h" }
    } },
    { $project: {
        _id: 0,
        station: "$_id.station",
        lead_days: "$_id.lead_days",
        sample_count: 1,
        forecast_total_mm: { $round: ["$forecast_total_mm", 2] }
    } },
    { $sort: { station: 1, lead_days: 1 } }
]).toArray());
```

**Tényleges eredmény és értelmezés.** Öt állomás × négy időtáv = 20 eredménysor keletkezett. Budapest például 448,0 / 472,2 / 402,3 / 326,3 mm éves előrejelzési összeget kapott az 1–4. napra. Sopron 501,9 / 480,3 / 469,7 / 354,0 mm értékei eltérnek a korábbi Oracle-párosított elemzésétől, mert itt 8760 előrejelzési órát összegzek, az Oracle-elemzés viszont a hiányzó 11 mért csapadékóra miatt csak 8749 párosított órát számolt. A két számhalmaz nem azonos elemsokaságra vonatkozik; ezt dokumentációs különbségként kezelem, nem bizonyított adatbetöltési hibaként.

### 9. Előrejelzések száma állomásnévvel

**Feladat és döntési indoklás.** A `forecasts` dokumentumokban az állomás azonosítója szerepel, a felhasználó számára olvasható elnevezés pedig külön, a `stations` kollekcióban. Először aggregálással 35 csoportra csökkentem a 306600 előrejelzést, és csak ezután végzem el a `$lookup` kapcsolást. Ezt szándékosan ebben a sorrendben teszem, mert az aggregálás előtti JOIN sokkal több dokumentumon dolgozna. Az `$unwind` az így létrejövő egyelemű állomásadat-tömböt bontja ki.

**Végrehajtott MongoDB-lekérdezés:**

```javascript
printjson(weatherDb.forecasts.aggregate([
    { $group: {
        _id: { station: "$station", lead_days: "$lead_days" },
        forecast_count: { $sum: 1 }
    } },
    { $lookup: {
        from: "stations",
        localField: "_id.station",
        foreignField: "_id",
        as: "station_info"
    } },
    { $unwind: "$station_info" },
    { $project: {
        _id: 0,
        station_name: "$station_info.name",
        lead_days: "$_id.lead_days",
        forecast_count: 1
    } },
    { $sort: { station_name: 1, lead_days: 1 } }
]).toArray());
```

**Tényleges eredmény és értelmezés.** 35 sor született: öt állomás × hét időtáv. Mindegyikben 8760 előrejelzés szerepel. A lekérdezés a dokumentumszámot ellenőrzi, nem az egyes dokumentumokban található meteorológiai változók számát.

### 10. Sopron hőmérséklet-előrejelzéseinek MAE-értéke

**Feladat és döntési indoklás.** Az előrejelzett és mért hőmérséklet két külön kollekcióban található. A `$lookup` segítségével azonos állomás és azonos UTC érvényességi időpont alapján párosítom őket. A `$subtract` kiszámítja az előrejelzési eltérést, az `$abs` a különbség abszolút értékét, végül a `$group` és `$avg` előrejelzési időtávonként átlagolja ezeket. Azért ezt választottam a legösszetettebb lekérdezésnek, mert közvetlenül ellenőrizhető a már elkészült Oracle-elemzéssel.

**Végrehajtott MongoDB-lekérdezés:**

```javascript
printjson(weatherDb.forecasts.aggregate([
    { $match: {
        station: "sopron",
        "values.temperature_2m": { $exists: true }
    } },
    { $lookup: {
        from: "observations",
        let: { f_station: "$station", f_time: "$valid_at" },
        pipeline: [
            { $match: { $expr: { $and: [
                { $eq: ["$station", "$$f_station"] },
                { $eq: ["$time", "$$f_time"] }
            ] } } },
            { $project: { _id: 0, "values.temperature_2m": 1 } }
        ],
        as: "observation"
    } },
    { $unwind: "$observation" },
    { $match: { "observation.values.temperature_2m": { $exists: true } } },
    { $group: {
        _id: "$lead_days",
        sample_count: { $sum: 1 },
        mae_c: { $avg: { $abs: { $subtract: [
            "$values.temperature_2m",
            "$observation.values.temperature_2m"
        ] } } }
    } },
    { $project: {
        _id: 0,
        lead_days: "$_id",
        sample_count: 1,
        mae_c: { $round: ["$mae_c", 3] }
    } },
    { $sort: { lead_days: 1 } }
], { allowDiskUse: true }).toArray());
```

**Tényleges eredmény és értelmezés.** Az 1–7. napra kapott MAE: 1,475; 1,624; 1,775; 1,940; 2,143; 2,420; 2,699 °C (mindegyiknél 8760 párosított óra). Ezek pontosan megegyeznek a korábban rögzített Oracle-számokkal, így ez funkcionális keresztellenőrzést ad a két adatbázis számításaira.

## 3. Oracle–MongoDB keresztellenőrzés

### 3.1. Hőmérséklet-MAE – egyező eredmények

A 10. lekérdezést különösen fontosnak tartom, mert az Oracle-ben már előállított pontossági eredményeket reprodukálja, de más adatszerkezettel és más lekérdezési nyelven.

| Előrejelzési időtáv | Oracle MAE (°C) | MongoDB MAE (°C) | Párosított órák |
|---|---:|---:|---:|
| 1 nap | 1,475 | 1,475 | 8760 |
| 2 nap | 1,624 | 1,624 | 8760 |
| 3 nap | 1,775 | 1,775 | 8760 |
| 4 nap | 1,940 | 1,940 | 8760 |
| 5 nap | 2,143 | 2,143 | 8760 |
| 6 nap | 2,420 | 2,420 | 8760 |
| 7 nap | 2,699 | 2,699 | 8760 |

Az egyezés alapján a két lekérdezés ugyanazt a számítási eredményt adja a soproni hőmérsékleti adatokra. Ez nem bizonyítja az alapadatforrások meteorológiai tökéletességét, de a migráció és a MongoDB-lekérdezés helyessége mellett szól.

### 3.2. Sopron csapadékösszege – eltérő elemsokaság

A 8. lekérdezésben minden soproni előrejelzési óra rendelkezésre áll, ezért 8760 rekordot összegeztem naponta. A korábbi Oracle csapadékpontossági SQL viszont `JOIN`-nal csak a tényleges csapadékméréssel párosítható 8749 órát tartalmazta; 11 mérés hiányzott.

| Nap | MongoDB teljes 8760 órás összeg (mm) | Korábbi Oracle 8749 párosított órás összeg (mm) | Eltérés (mm) |
|---|---:|---:|---:|
| 1. | 501,9 | 490,6 | +11,3 |
| 2. | 480,3 | 467,9 | +12,4 |
| 3. | 469,7 | 457,5 | +12,2 |
| 4. | 354,0 | 344,8 | +9,2 |

Ebből nem arra következtetek, hogy az egyik adatbázis hibásan működik, hanem arra, hogy **nem ugyanazokat a rekordokat összesítettem**. Ha teljesen azonos eredményeket szeretnék összehasonlítani, a MongoDB-ben is a létező mérési adatokhoz kellene párosítanom az előrejelzéseket, vagy az Oracle-ben is az összes előrejelzési rekordot kellene összegeznem. Ezt külön ellenőrző SQL-lel később igazolhatom; a jelenlegi adatok alapján az eltérés magyarázata összhangban áll a hiányzó 11 órával.

## 4. Mit mutattam be a MongoDB-ből, és miért ezt a szintet választottam?

A feladatokban tudatosan lépcsőzetesen haladtam: az egyszerű szűrés és projekció után csoportosításokat, dátumalapú csoportkulcsot és végül gyűjtemények közötti kapcsolatot alkalmaztam. A két legösszetettebb példa a 9. és 10. lekérdezés: előbb a törzsadatok hozzákapcsolását, majd a mérések és előrejelzések időpont szerinti összekapcsolását mutattam be.

Nem használtam ablakfüggvényeket, rekurzív kapcsolásokat vagy mesterségesen kialakított tömböket, mert ezeket sem a tárolási modell, sem a tantárgy gyakorlati példáinak szintje nem indokolta. A megoldásom célja az volt, hogy a tíz lekérdezés különböző MongoDB-műveleteket alkalmazzon, és mindegyik eredménye ellenőrizhető legyen.

## 5. Korlátok

- A számításaim egyetlen évre és öt kiválasztott mérőállomásra vonatkoznak; nem tekintem őket Magyarország teljes területére reprezentatívnak.
- A mérési állomás és az előrejelzési rácspont térbeli elhelyezkedése eltérhet; ez az előrejelzési hibákban is megjelenhet.
- A szélsebesség mérési értéke a HungaroMet órás átlagos `f` változójából származik. Nem tekintem egyenértékűnek a pillanatnyi szélsebesség-előrejelzéssel vagy a széllökéssel.
- A csapadék-előrejelzéseknél az 5–7. napi historikus adatok adatminősége bizonytalan; ezeket a csapadékösszeg elsődleges elemzéséből kizártam, de az adatbázisban megtartottam.
- A futtatás sikerét és a kapott értékeket ellenőriztem; **MongoDB teljesítménymérést és Oracle–MongoDB sebesség-összehasonlítást nem végeztem**, ezért gyorsasági fölényt egyik rendszer javára sem állítok.

## 6. Reprodukálhatóság és csatolmányok

- MongoDB-adatmodell és indexek: `src/mongodb/create_collections.py`.
- CSV-betöltés: `src/mongodb/import_csv.py`.
- Tíz lekérdezés teljes futtatható forrása: `src/mongodb/mongodb_queries.js`.
- A ténylegesen kapott, teljes konzolkimenet: `docs/mongodb_queries_2025_output.txt`.
- Ez a magyarázó dokumentum: `docs/mongodb_queries_2025.md`.

A futtatáshoz a `weather_analysis` MongoDB-adatbázis és a betöltött három gyűjtemény szükséges. A tíz lekérdezés csak olvasási műveleteket végez, nem módosítja az adatokat.
