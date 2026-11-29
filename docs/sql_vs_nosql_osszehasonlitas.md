# Az Oracle és a MongoDB összehasonlítása a meteorológiai adatkészlet alapján

## A két adatmodell kialakításának indoka

A két adatbázis-kezelőt **ugyanazon 2025-ös HungaroMet- és Open-Meteo-forrásállományokból felépített adatkészlet** felhasználásával vizsgáltam. A MongoDB-t nem közvetlen Oracle-exporttal töltöttem fel: mindkét betöltési folyamat a már előkészített és ellenőrzött CSV-kből indult ki. Ezt azért választottam, mert így a MongoDB modelljét szabadon alakíthattam dokumentumorientálttá, és az adatbetöltés egyértelműen reprodukálható maradt az Oracle-től függetlenül is.

Az Oracle-ben külön táblákban tároltam az adatforrásokat, mérőállomásokat, meteorológiai változókat, előrejelzési modelleket és az importok nyomon követéséhez szükséges metaadatokat. A tényleges mérési és előrejelzési értékek az `OBSERVATION` és `FORECAST_VALUE` ténytáblákba kerültek, **egy változó egy időponthoz tartozó értékeként**. Ezt a normalizált modellt azért választottam, mert az azonosítók, idegen kulcsok és egyedi megszorítások alkalmasak az adatok közötti konzisztens kapcsolatok kezelésére.

A MongoDB-ben három gyűjteményre egyszerűsítettem az adatszerkezetet: `stations`, `observations`, `forecasts`. Egy dokumentumba szerveztem a négy meteorológiai változó egy adott órához tartozó értékeit. Nem hoztam létre egy külön dokumentumot minden egyes változóhoz, mert a gyakori elemzéseim azonos helyszínre és időpontra vonatkozó több változót használnak. A hiányzó mérési változókat a `values` objektumból elhagytam; ez nem azonos a nullának vagy nullával mért értéknek tekintett adattal.

## Méret és kapcsolatkezelés

| Vizsgált szempont | Oracle Database Free | MongoDB 7 |
|---|---|---|
| Alapmodell | 10 kapcsolódó relációs tábla | 3 dokumentumgyűjtemény |
| Két fő adathalmaz | `OBSERVATION`: 174 967 sor; `FORECAST_VALUE`: 1 226 400 sor | `observations`: 43 800 dokumentum; `forecasts`: 306 600 dokumentum |
| Törzsadatok | Külön `DATA_SOURCE`, `WEATHER_STATION`, `WEATHER_VARIABLE` stb. | 5 állomásdokumentum, beágyazott koordinátákkal |
| Változók tárolása | Minden változó külön sor; kulcs: állomás/helyszín, változó, időpont | Egy dokumentumon belüli `values` részobjektum |
| Kapcsolatok | Adatbázisszintű idegen kulcsok | Azonosító szerinti hivatkozás; szükség esetén `$lookup` |
| Egyediség | PK és összetett UNIQUE megszorítások | `_id` és összetett egyedi indexek |
| Lekérdezési nyelv | SQL, JOIN, GROUP BY, allekérdezés | `find`, aggregation pipeline, `$group`, `$lookup` |

A dokumentumok darabszáma önmagában nem alkalmas a két rendszer memória- vagy tárhelyigényének összevetésére. Egy MongoDB-dokumentum több meteorológiai értéket tartalmaz, míg az Oracle-ben ezeket több sor reprezentálja. Nem készítettem azonos hardver- és hozzáférési feltételeket biztosító tárhely- vagy áteresztőképesség-benchmarkot, ezért ilyen teljesítménybeli fölényre nem következtetek.

## Lekérdezések és ellenőrizhetőség

Az Oracle-ben az összetettebb lekérdezéseket normalizált táblák JOIN-műveleteivel állítottam össze. Két kiválasztott SQL-nél részletesen megvizsgáltam a végrehajtási tervet, majd a táblastatisztikák összegyűjtése után megismételtem a méréseket. A szélsebességes SQL-nél a logikai blokkhozzáférések száma körülbelül 307 000-ről 6 131-re, a hőmérsékletes SQL-nél körülbelül 308 000-ről 6 946-ra csökkent. A második lekérdezésnél az Oracle `statistics feedback` visszajelzést is használt, ezért a javulást nem tulajdonítom kizárólag a statisztikagyűjtésnek.

A MongoDB tíz lekérdezésénél a tananyagban megismert egyszerű szűrésektől a csoportosításon át a `$lookup` használatáig haladtam. A tizedik lekérdezésben a soproni hőmérséklet-előrejelzések átlagos abszolút hibáját a mért adatokkal kapcsoltam össze. A kapott hét MAE-érték egyezett a korábbi Oracle-eredménnyel (1. nap: **1,475 °C**; 7. nap: **2,699 °C**). Ezt **adathelyességi keresztellenőrzésnek**, nem SQL–NoSQL sebességmérésnek tekintem.

A soproni csapadék-előrejelzési összeg a MongoDB-ben azért tér el kissé a korábbi, mérési adatokkal párosított Oracle-összesítéstől, mert az előbbi 8760 érvényességi órát, az utóbbi csak 8749 mért csapadékkal párosítható órát vesz figyelembe. Az eltérő adathalmazokat nem hasonlítom közvetlenül össze pontossági mutatóként.

## Előnyök és korlátok a saját feladatomban

**Oracle-előnyök.** A komplex adatintegritást és a történeti adatok nyomon követhetőségét az idegen kulcsok, a normalizált törzstáblák, az `IMPORT_BATCH` és a `SOURCE_ASSET` támogatják. Ugyanazt a `WEATHER_VARIABLE` definíciót minden mérési és előrejelzési rekord hivatkozhatja. A nagy táblákon a részletes, tényleges végrehajtási tervek (`DBMS_XPLAN`) jól elemezhetők.

**Oracle-korlátok.** Egy többváltozós órás megfigyelésből négy tényrekord lesz; az összetettebb kimutatások több JOIN-t igényelhetnek. A statisztikák hiánya az én méréseimnél kedvezőtlen végrehajtási tervvel járt, ezért az optimalizáló kiszolgálására külön figyelmet kell fordítani.

**MongoDB-előnyök.** Egy állomás egy adott órájának adatai egy dokumentumból elérhetők, a beágyazott `values` szerkezet könnyen bővíthető. A `$match`, `$group`, `$sort` és `$lookup` alapú aggregációk a jelenlegi beadandó egyszerűbb elemzéseire jól használhatók. A CSV-alapú, stabil `_id` értékekkel végrehajtott `upsert` betöltés ismételhető.

**MongoDB-korlátok.** Az állomáshivatkozásokhoz nem tartoznak automatikusan Oracle-szerű idegen kulcsmegszorítások. A hiányzó mezők kezeléséről és a változónevek következetességéről az alkalmazásnak és a lekérdezéseknek is gondoskodniuk kell. A MongoDB-ben kialakított háromgyűjteményes modell kevésbé tartja külön a részletes import- és forrásnyilvántartást, mint a teljes Oracle-séma.

## Döntésem

A jelenlegi munkában az **Oracle-t tekintem a részletes, ellenőrizhető adatmodell fő tárolójának**, míg a **MongoDB-t alternatív, elemzésre kényelmes dokumentumorientált reprezentációként** használom. Nem vonok le általános következtetést arról, hogy egyik adatbázis-kezelő mindig gyorsabb vagy jobb lenne. A döntésem a projekt adatkapcsolataihoz, az ellenőrizhetőségi igényhez és a ténylegesen elkészített lekérdezésekhez igazodik.

A tantárgy követelményeinek teljesítéséhez nem tartom indokoltnak külön, nagy SQL–NoSQL benchmark készítését: a két Oracle SQL optimalizálását már tényleges mérésekkel dokumentáltam, a tíz MongoDB-lekérdezés pedig lefutott. Ha később azonos műveletek teljesítményét szeretném összevetni, külön azonos lekérdezéslogikát, bemelegítést, ismétléseket és a motorokhoz illeszkedő erőforrás-mutatókat kell meghatároznom.
