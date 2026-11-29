# Oracle-lekérdezések elemzése és optimalizálása

**Tantárgy:** Korszerű adatbázisok – féléves feladat  
**Adatkészlet:** Meteorológiai előrejelzések és állomási megfigyelések, 2025  
**Adatbázis-kezelő:** Oracle Database Free, saját Docker-környezet  
**Séma:** `WEATHER_ANALYSIS`  
**Dokumentált mérések dátuma:** 2026. november 27.  
**Állapot:** A két kötelező Oracle-lekérdezés kiinduló és statisztikagyűjtés utáni mérése elkészült. A megfigyelések mellett minden fontos döntésem szakmai indokát, a mérlegelt alternatívákat és a módszertani korlátokat is bemutatom.

> **A dokumentum szerepe.** Ezt a fejezetet a **Korszerű adatbázisok** beadandómhoz készítettem, nem a Projektmunka I meteorológiai szakirodalmi/eredményelemző fejezetéhez. A lekérdezéseket elsősorban az Oracle-optimalizálás bemutatására választottam, nem meteorológiai kutatási kérdések megválaszolására.

## 1. Célkitűzés és adatkörnyezet

Két eltérő felépítésű SQL-lekérdezésen vizsgáltam meg, hogy az Oracle milyen hozzáférési módokat, JOIN-algoritmusokat és aggregálási műveleteket választ. Először a kiinduló adatbázis-állapotban mértem meg a végrehajtást, majd statisztikákat gyűjtöttem, és ismét ellenőriztem a végrehajtási terveket és a tényleges erőforrás-felhasználást.

Az elemzéshez a következő nagyságrendű, ténylegesen betöltött adatokat használtam:

| Tábla | Rekordok száma | Szerep |
|---|---:|---|
| `FORECAST_VALUE` | 1 226 400 | Előrejelzett meteorológiai értékek, négy változó, öt helyszín, hét időtáv |
| `OBSERVATION` | 174 967 | HungaroMet állomási mérések |
| `FORECAST_LOCATION` | 5 | Modellrácspontok és állomások megfeleltetése |
| `WEATHER_STATION` | 5 | Állomástörzs |
| `WEATHER_VARIABLE` | 4 | Meteorológiai változók törzsadata |

Az Oracle-feladat két lekérdezésre vonatkozó követelményeit így teljesítettem:

- **1. lekérdezés:** legalább három táblát kapcsoltam össze, és a nagy `FORECAST_VALUE` tábla **nem kulcsattribútumára**, a `PREDICTED_VALUE` oszlopra szűrtem.
- **2. lekérdezés:** egy nagy táblát és egy kapcsolódó táblát JOIN-oltam, emellett skaláris és korrelált allekérdezést, valamint `GROUP BY` csoportosítást alkalmaztam.

### 1.1. A kiinduló optimalizálói állapot

Mielőtt bármit megváltoztattam volna, lekérdeztem a `USER_TAB_STATISTICS`, `USER_INDEXES` és `USER_IND_COLUMNS` adatszótárnézeteket.

Az öt érintett tábla esetében kezdetben a `NUM_ROWS`, `LAST_ANALYZED` és `STALE_STATS` mezők értéke **`NULL`** volt. Ebből azt állapítottam meg, hogy nem álltak rendelkezésre a `DBMS_STATS` által eltárolt, használható táblaszintű statisztikák. Ez nem akadályozza meg az Oracle optimalizálóját a működésben, de pontatlan becslésekhez vezethet.

A két nagy táblán a következő indexeket találtam:

| Tábla | Index | Oszlopok |
|---|---|---|
| `FORECAST_VALUE` | `SYS_C008800` (egyedi) | `FORECAST_VALUE_ID` |
| `FORECAST_VALUE` | `UQ_FORECAST_VALUE` (egyedi) | `LOCATION_ID, VARIABLE_ID, VALID_AT, LEAD_TIME_HOURS` |
| `OBSERVATION` | `SYS_C008787` (egyedi) | `OBSERVATION_ID` |
| `OBSERVATION` | `UQ_OBSERVATION` (egyedi) | `STATION_ID, VARIABLE_ID, OBSERVED_AT` |

Nem hoztam létre mesterségesen új indexet az első mérés előtt. A meglévő kulcs- és egyediségi indexeket megőriztem.

![Hiányzó táblastatisztikák a beavatkozás előtt](images/baseline_missing_statistics.png)

*1. ábra – A beavatkozás előtt lekérdezett táblastatisztikák.*

![Meglévő indexek](images/baseline_indexes.png)

*2. ábra – A két nagy tábla meglévő indexei.*

### 1.2. Miért a statisztikák és az indexek ellenőrzésével kezdtem?

A teljesítményproblémát nem akartam rögtön egy új index létrehozásával „megoldani”. Az Oracle költségalapú optimalizálója (CBO) már a végrehajtás előtt több lehetséges hozzáférési módot mérlegel, ezért ugyanaz az index különböző szűrési feltételek mellett lehet hasznos vagy akár kedvezőtlen is. Ahhoz, hogy megalapozott változtatást végezzek, először azt kellett megtudnom, **milyen információk alapján hozza meg a rendszer a döntéseit**.

Ezért két kérdésre kerestem választ. Az első: rendelkezésre állnak-e friss statisztikák a táblák méretéről és az oszlopok értékeloszlásáról? A második: mely oszlopokra hoztak már létre indexet a primer- és egyedi kulcsmegszorítások? Azért ellenőriztem a meglévő indexeket is, mert egy új index indokolatlanul duplikálhatta volna a már létező adatstruktúrákat, miközben az importálás költségét növelte volna.

A `NULL` statisztikai mezők és a kizárólag kulcsokhoz kötődő indexek láttán két lehetséges optimalizálási irány rajzolódott ki: a becslések javítása statisztikagyűjtéssel, illetve a konkrét lekérdezéshez illeszkedő indexelés. **Elsőként a statisztikagyűjtést választottam**, mert ez az adatmodell és a lekérdezések megváltoztatása nélkül is befolyásolhatja a CBO tervválasztását. Előtte azonban meg kellett őriznem a kiinduló végrehajtási adatokat, hiszen különben nem lett volna összehasonlítási alapom.

A kezdeti `NULL` statisztikai értékekből **nem következtettem arra, hogy az Oracle egyáltalán nem képes becsülni**: a későbbi eredeti tervekben valóban látható volt a `dynamic sampling (level=2)`. Ez inkább azt jelezte, hogy a rendszer dinamikus mintavétellel próbálja pótolni a hiányzó eltárolt információt.

## 2. Első lekérdezés: magas szélsebességet jelző előrejelzések

### 2.1. A feladat és az SQL

Azokat a 2025-re vonatkozó előrejelzéseket kerestem meg, amelyek legalább **15 km/h** szélsebességet jeleztek. Az eredményeket állomásonként és előrejelzési naponként összesítettem. A szűrőfeltételt szándékosan a nagy tábla `PREDICTED_VALUE` oszlopára helyeztem, hogy egy nem kulcsattribútum szerinti szűrés optimalizálását vizsgálhassam.

```sql
SELECT /*+ gather_plan_statistics */
    s.NAME AS STATION_NAME,
    f.LEAD_TIME_HOURS / 24 AS FORECAST_DAY,
    COUNT(*) AS FORECAST_COUNT,
    ROUND(AVG(f.PREDICTED_VALUE), 2) AS AVG_WIND_KMH,
    ROUND(MAX(f.PREDICTED_VALUE), 2) AS MAX_WIND_KMH
FROM FORECAST_VALUE f
JOIN FORECAST_LOCATION l
    ON l.LOCATION_ID = f.LOCATION_ID
JOIN WEATHER_STATION s
    ON s.STATION_ID = l.STATION_ID
JOIN WEATHER_VARIABLE v
    ON v.VARIABLE_ID = f.VARIABLE_ID
WHERE v.CODE = 'WIND_SPEED_10M'
  AND f.PREDICTED_VALUE >= 15
  AND f.VALID_AT >= DATE '2025-01-01'
  AND f.VALID_AT < DATE '2026-01-01'
GROUP BY s.NAME, f.LEAD_TIME_HOURS
ORDER BY s.NAME, f.LEAD_TIME_HOURS;
```

A `gather_plan_statistics` hintet a **végrehajtási statisztikák gyűjtésére** használtam. Nem JOIN-stratégiát vagy hozzáférési módot kényszerítettem ki vele.

### 2.1.1. Miért ezt a lekérdezést választottam?

A tantárgyi feladat legalább három összekapcsolt táblát és a nagy tábla **nem kulcsattribútumára épülő `WHERE` feltételt** írt elő. A `FORECAST_VALUE` megfelelt a nagy táblára vonatkozó követelménynek, a `FORECAST_LOCATION`, `WEATHER_STATION` és `WEATHER_VARIABLE` törzstáblák összekapcsolása pedig valós adatmodell-kapcsolatokon alapul. Nem készítettem mesterséges JOIN-t kizárólag azért, hogy növeljem a táblák számát.

A `PREDICTED_VALUE >= 15` szélsebesség-küszöböt **technikai tesztfeltételként** választottam: elég sok rekordnak kell megfelelnie ahhoz, hogy egy nagy táblán való hozzáférés és a későbbi összesítés is mérhető legyen, ugyanakkor a feltétel szűrje az adatokat. A 15 km/h itt **nem meteorológiai riasztási küszöb**, és nem állítom, hogy egy ilyen szélsebesség veszélyes volna. Az éves dátumtartománnyal a teljes 2025-ös, már ellenőrzött és reprodukálható adatkészletre szorítottam a mérést. A `GROUP BY` segítségével csak 35 végső eredménysort állítottam elő, így jól megfigyelhetővé vált a sok feldolgozott sor és a kis eredményhalmaz közötti különbség.

A lekérdezést szándékosan először a meglévő indexekkel futtattam. Ha előtte létrehoztam volna egy `PREDICTED_VALUE`-indexet, nem derült volna ki, hogyan kezeli az Oracle a problémát az eredeti adatbázis-állapotban.

### 2.2. Kiinduló végrehajtási terv

A kiinduló végrehajtás adatai:

| Jellemző | Mért érték |
|---|---:|
| SQL_ID | `fkchzvfzn5d02` |
| Child cursor | `0` |
| Plan hash | `1793280505` |
| `A-Time` | `00:00:00.21` |
| `Buffers` | kb. **307 000** |
| Eredménysor | **35** |

A terv lényeges részlete:

```text
INDEX RANGE SCAN           UQ_FORECAST_VALUE    A-Rows ≈ 306K
TABLE ACCESS BY INDEX ROWID FORECAST_VALUE     Starts ≈ 306K
FILTER                     PREDICTED_VALUE >= 15
SORT GROUP BY              A-Rows = 35
```

A végrehajtási tervben azt figyeltem meg, hogy az Oracle az `UQ_FORECAST_VALUE` index alapján először megkereste a megfelelő helyszínhez, változóhoz és időszakhoz tartozó sorokat. Ezután a `PREDICTED_VALUE` oszlop kiolvasásához sokszor külön hozzáfért a tábla soraihoz (`TABLE ACCESS BY INDEX ROWID`). Az indexből körülbelül 306 ezer jelölt sort olvasott, amelyből **76 844** felelt meg a szélsebességi feltételnek.

Mivel a `PREDICTED_VALUE` nem volt része az alkalmazott indexnek, az Oracle sok rekordot csak a táblából történő kiolvasás után tudott kizárni. A közel **307 ezer logikai blokkhozzáférés** erre a végrehajtási módra utalt.

![Első lekérdezés – eredeti grafikus végrehajtási terv](images/query1_original_explain_plan.png)

*3. ábra – Az első lekérdezés eredeti, Pycharm megjelenített becsült végrehajtási terve. A részletes, tényleges statisztikákat a `DBMS_XPLAN.DISPLAY_CURSOR` segítségével rögzítettem.*

A kiinduló tervben a **`SORT GROUP BY` becsült sorainak száma mintegy 109 ezer volt**, miközben a tényleges eredmény 35 sor lett. A terv végén az Oracle dinamikus mintavételezés (`dynamic sampling, level=2`) használatát jelezte. A pontatlan becslés alapján indokoltnak tartottam a táblastatisztikák összegyűjtését.

### 2.2.1. Hogyan jutottam el az optimalizálási ötletig?

A végrehajtási tervet alulról felfelé értelmeztem. Először az Oracle azonosította a szélsebesség-változó és a kiválasztott állomások rekordjait; a költségesebb rész akkor következett, amikor az `UQ_FORECAST_VALUE` indexből kinyert előrejelzésazonosítók alapján a `FORECAST_VALUE` táblából kellett beolvasnia a tényleges értékeket.

A `TABLE ACCESS BY INDEX ROWID` műveletnél közel **306 ezer `Starts`** szerepelt, és a teljes lekérdezés körülbelül **307 ezer `Buffers`** értéket mutatott. Ezek alapján azt a hipotézist fogalmaztam meg, hogy a sok indexalapú táblabeli hozzáférés drágább lehet, mint a `FORECAST_VALUE` teljes szekvenciális beolvasása. Ezt támogatta az is, hogy a 15 km/h-s feltételt csak a tényleges értékek beolvasása után lehetett alkalmazni.

Nem a `SORT GROUP BY` műveletet választottam az első optimalizálási célpontnak. Bár a becsült és a tényleges csoportszám között nagy különbséget láttam, a csoportosítás mindössze 35 eredménysort adott. A sok logikai blokkhozzáférést elsősorban a nagy tábla elérése okozta. Új index helyett ezért először azt akartam kipróbálni, hogy **friss statisztikákkal az Oracle maga választ-e más hozzáférési módot**.

### 2.3. Statisztikagyűjtés utáni eredmény

Az optimalizálói statisztikák összegyűjtése után **az eredeti lekérdezés logikáját változatlanul hagytam**, és ismét lefuttattam.

| Jellemző | Kiinduló | Statisztikagyűjtés után |
|---|---:|---:|
| Plan hash | `1793280505` | `964276172` |
| `A-Time` | 0,21 s | 0,05 s |
| `Buffers` | ~307 000 | 6 131 |
| Feltételt teljesítő előrejelzések | 76 844 | 76 844 |
| Visszaadott sorok | 35 | 35 |

Az új tervben a legfontosabb változást a `FORECAST_VALUE` hozzáférési módjánál láttam:

```text
TABLE ACCESS FULL  FORECAST_VALUE   Starts=1   A-Rows=76844   Buffers=6117
HASH JOIN                             A-Rows=76844
SORT GROUP BY                         A-Rows=35
```

A korábbi nagyszámú index–ROWID hozzáférés helyett az Oracle **teljes táblaolvasást (`TABLE ACCESS FULL`)** választott. Egy alkalommal beolvasta a tábla blokkjait, alkalmazta a szűrőfeltételeket, majd a kapott sorokat kapcsolta a kisebb táblák adataihoz. A nagy tábla olvasása így **6117 logikai blokkhozzáférést** igényelt.

Az összesített `Buffers` érték nagyjából **98,0%-kal** csökkent. Ez körülbelül ötvenszer kevesebb logikai blokkhozzáférést jelent. Az `A-Time` egy mért futás alapján 0,21 másodpercről 0,05 másodpercre változott.

**Következtetésem:** a vizsgált lekérdezésnél a teljes táblaolvasás kedvezőbbnek bizonyult, mint a nagy mennyiségű, indexen keresztül indított táblabeli kiolvasás. Az index megléte önmagában nem jelent gyorsabb végrehajtást.

### 2.4. Miért nem készítettem azonnal új indexet?

Egy lehetséges további kísérlet lett volna például a `VARIABLE_ID` és `PREDICTED_VALUE` oszlopokra épülő index vizsgálata. Ezt azonban nem tekintettem automatikus javításnak. Az eredeti tervben a szélsebességre szűkített jelöltek körülbelül negyede teljesítette a küszöböt, így nem egy extrém ritka értékhalmazról volt szó. Ráadásul a lekérdezésnek az átlag és maximum kiszámításához magukat az előrejelzési értékeket is fel kellett dolgoznia. Egy új B-fa index költsége és haszna ezért a hozzáférési tervtől és az adateloszlástól függött volna.

Miután a statisztikagyűjtést követően a `Buffers` érték körülbelül 307 ezerről 6131-re esett, nem tartottam indokoltnak további indexeket létrehozni csak azért, hogy legyen egy újabb optimalizálási lépés a dokumentációban. Ez nem bizonyítja, hogy indexszel lehetetlen lenne további javulást elérni; **csak azt, hogy a választott beavatkozás már önmagában jelentős eredményt mutatott**, és a következő kísérlet várható hasznát külön kellene igazolnom.

## 3. Második lekérdezés: éves átlag feletti hőmérséklet-előrejelzések

### 3.1. A feladat és az SQL

Megszámoltam állomásonként és előrejelzési naponként azokat a hőmérséklet-előrejelzéseket, amelyek meghaladták az adott állomás **2025-ben mért éves átlaghőmérsékletét**. Az előrejelzések és állomások két tábláját JOIN-oltam; az előrejelzési változót skaláris allekérdezéssel, az állomási éves átlagot korrelált allekérdezéssel határoztam meg, majd csoportosítottam az eredményeket.

```sql
SELECT /*+ gather_plan_statistics */
    l.STATION_ID,
    f.LEAD_TIME_HOURS / 24 AS FORECAST_DAY,
    COUNT(*) AS FORECASTS_ABOVE_ANNUAL_MEAN,
    ROUND(AVG(f.PREDICTED_VALUE), 2) AS AVG_SELECTED_FORECAST_C
FROM FORECAST_VALUE f
JOIN FORECAST_LOCATION l
    ON l.LOCATION_ID = f.LOCATION_ID
WHERE f.VARIABLE_ID = (
    SELECT v.VARIABLE_ID
    FROM WEATHER_VARIABLE v
    WHERE v.CODE = 'TEMPERATURE_2M'
)
  AND f.VALID_AT >= DATE '2025-01-01'
  AND f.VALID_AT < DATE '2026-01-01'
  AND f.PREDICTED_VALUE > (
    SELECT AVG(o.OBSERVED_VALUE)
    FROM OBSERVATION o
    WHERE o.STATION_ID = l.STATION_ID
      AND o.VARIABLE_ID = f.VARIABLE_ID
      AND o.OBSERVED_AT >= DATE '2025-01-01'
      AND o.OBSERVED_AT < DATE '2026-01-01'
)
GROUP BY l.STATION_ID, f.LEAD_TIME_HOURS
ORDER BY l.STATION_ID, f.LEAD_TIME_HOURS;
```

### 3.1.1. Miért korrelált allekérdezést használtam?

A második tantárgyi követelmény egy nagy tábla és egy további tábla összekapcsolása mellett **allekérdezést és csoportosítást** is előírt. Ezt úgy teljesítettem, hogy az előrejelzett hőmérsékletet minden helyszínnél az adott állomás saját 2025-ös mérési átlagához hasonlítottam. Azért nem egyetlen, összes állomásra közös átlagot használtam, mert az öt állomás eltérő éghajlati és helyi viszonyok között működik. Ugyanakkor ennek a lekérdezésnek a fő célja továbbra is **az Oracle végrehajtásának vizsgálata**, nem önálló meteorológiai következtetés levonása.

A korrelált allekérdezés felírása érdekes optimalizálási kérdést vetett fel: első olvasatra úgy tűnhet, hogy az Oracle a mért éves átlagot minden előrejelzési sorhoz újra kiszámítja. Ez a több mint egymilliós ténytábla mellett rendkívül költséges lenne. Ezért tudatosan nem készítettem azonnal külön előaggregáló `WITH`-blokkot: először azt akartam látni, **az Oracle saját optimalizálója mennyire képes automatikusan átalakítani ezt a lekérdezést**.

### 3.2. Kiinduló végrehajtási terv

| Jellemző | Mért érték |
|---|---:|
| SQL_ID | `an662fvak063j` |
| Child cursor | `0` |
| Plan hash | `2131922041` |
| `A-Time` | `00:00:00.36` |
| `Buffers` | kb. **308 000** |
| Eredménysor | **35** |

A terv alapján az Oracle **már az eredeti lekérdezést is átalakította**: a korrelált allekérdezést nem soronként hajtotta végre, hanem az `OBSERVATION` tábla adataiból egy aggregált köztes eredményt (`VW_SQ_1`) készített, és ezt `HASH JOIN` művelettel kapcsolta az előrejelzésekhez.

A kiinduló terv legfontosabb műveletei:

| Művelet | E-Rows | A-Rows |
|---|---:|---:|
| `OBSERVATION` – `TABLE ACCESS FULL` | ~190 000 | ~174 000 |
| `OBSERVATION` – `HASH GROUP BY` | ~190 000 | **20** |
| Nagy `HASH JOIN` | ~519 millió | ~145 000 |
| Végső `SORT GROUP BY` | 5 | 35 |

A mintegy **519 milliós becsült és 145 ezres tényleges köztes sorszám** közötti eltérés különösen feltűnő volt. A két érték nagyságrendje több mint háromezerszeresen különbözött. A `FORECAST_VALUE` tábla eléréséhez az Oracle itt is összetett indexet és `TABLE ACCESS BY INDEX ROWID` műveletet használt; ez nagyjából 306 ezer táblabeli hozzáféréssel és 308 ezer logikai blokkhozzáféréssel járt.

![Második lekérdezés – eredeti grafikus végrehajtási terv](images/query2_original_explain_plan.png)

*4. ábra – A második lekérdezés eredeti, Pycharmban megjelenített becsült végrehajtási terve.*

### 3.2.1. Miért a becsült kardinalitást vizsgáltam külön?

Az eredeti terv azt mutatta, hogy az Oracle a korrelált allekérdezést már önálló, aggregált `VW_SQ_1` nézetté alakította, majd `HASH JOIN` művelettel használta fel. Ezért azt a lehetséges magyarázatot, hogy a magas költséget egyszerűen az „minden sorra újra kiszámolt átlag” okozza, **elvetettem**: a terv ezt nem támasztotta alá.

Ehelyett a `HASH GROUP BY` műveletnél feltűnő **190 ezres becsült, de 20-as tényleges csoportszámot** vizsgáltam. Az értékek azért fontosak, mert a belőle épített JOIN várható eredményméretét a rendszer csak akkor tudja jól megbecsülni, ha a bemenő halmazok méretét és kapcsolatait is megfelelően becsüli. A legnagyobb `HASH JOIN` esetén az Oracle körülbelül 519 millió sort becsült, de ténylegesen csak mintegy 145 ezer keletkezett. Ez már nem pusztán egy „nagy Cost” volt: **az `E-Rows` és `A-Rows` közötti konkrét eltérés megmutatta, hogy a sorbecslés hibás**.

Az `OBSERVATION` tábla teljes olvasását önmagában nem tartottam hibának. Az éves átlag számításához sok mérési sorra volt szükség, és az ehhez tartozó logikai blokkhozzáférés az eredeti tervben is viszonylag kicsi volt (822 körüli). A figyelmem ezért az aggregált adatok számának becslésére, valamint a `FORECAST_VALUE` több százezer index–ROWID hozzáférésére összpontosult.

A statisztikagyűjtést azért választottam első beavatkozásnak, mert **egyszerre két feltételezett problémát is célzott**: javíthatta a `GROUP BY` utáni csoportszám becslését, és ettől az Oracle kedvezőbb hozzáférési és JOIN-tervet választhatott. Ez nem jelenti, hogy előre garantálni tudtam volna a gyorsulást.

### 3.3. Statisztikagyűjtés utáni eredmény

A statisztikagyűjtést követően ugyanazt a lekérdezést futtattam, és a következő tervet kaptam:

| Jellemző | Kiinduló | Statisztikagyűjtés után |
|---|---:|---:|
| Child cursor | `0` | `1` |
| Plan hash | `2131922041` | `2085233228` |
| `A-Time` | 0,36 s | 0,07 s |
| `Buffers` | ~308 000 | 6 946 |
| A nagy `HASH JOIN` E-Rows | ~519 millió | **45 990** |
| A nagy `HASH JOIN` A-Rows | ~145 000 | ~145 000 |
| Eredménysor | 35 | 35 |

Az új tervben a `FORECAST_VALUE` tábla szintén **teljes táblaolvasással** szerepelt:

```text
TABLE ACCESS FULL  OBSERVATION    A-Rows≈174K   Buffers=821
HASH GROUP BY                    E-Rows=15     A-Rows=20
TABLE ACCESS FULL  FORECAST_VALUE A-Rows≈306K   Buffers=6119
HASH JOIN                        E-Rows=45990  A-Rows≈145K
SORT GROUP BY                    E-Rows=25     A-Rows=35
```

A teljes végrehajtás `Buffers` értéke **6946** lett, ami a kiinduló méréshez képest nagyjából **97,7%-os csökkenés**. Az egyetlen rögzített `A-Time` összehasonlítás szerint 0,36 másodpercről 0,07 másodpercre csökkent a szerveroldali végrehajtási idő.

A kardinalitásbecslés az `OBSERVATION` aggregálásánál is jelentősen javult: a korábbi mintegy 190 ezer becsült sor helyett **15-öt** becsült az Oracle, miközben ténylegesen 20 sor keletkezett. A nagy JOIN 45 990 soros becslése még mindig eltért a körülbelül 145 ezres valóságtól, de sokkal közelebb került ahhoz, mint a korábbi 519 milliós becslés.

### 3.4. A `statistics feedback` szerepe

Az újabb terv végén az Oracle a következő megjegyzést jelenítette meg:

```text
statistics feedback used for this statement
```

Ez fontos értelmezési korlát. **Nem állíthatom bizonyítottan, hogy a teljes változást kizárólag a `DBMS_STATS` okozta.** A vizsgált két fázis között táblastatisztikákat gyűjtöttem, de az Oracle a lekérdezés korábbi végrehajtásaiból származó *statistics feedback* információt is felhasználta. Mivel a két hatást külön kísérlettel nem választottam szét, az eredményüket együttesen, a megfigyelt végrehajtási terv változásaként dokumentálom.

Ez ugyanakkor nem változtat a mért tényeken: azonos lekérdezés és azonos adathalmaz mellett a későbbi terv sokkal kevesebb logikai blokkhozzáférést igényelt, és a végső eredménysorok száma változatlan maradt.

### 3.5. Milyen más megoldást mérlegeltem, és miért nem azt választottam?

Az órán tanultak alapján lehetőségem lett volna a korrelált allekérdezést kézzel átírni, például egy állomásonként előaggregált `WITH`-kifejezéssel. Azonban az eredeti terv `VW_SQ_1` része bizonyította, hogy az Oracle **már elvégezte az alapvető átalakítást**. Egy újrafogalmazott SQL tehát nem feltétlenül hozott volna új végrehajtási módszert; előbb érdemes volt a hibás becslések problémáját kezelni.

Hintekkel (`USE_HASH`, `USE_NL`, `FULL`, `INDEX`) is kipróbálhattam volna más terveket. Ezt első beavatkozásként azért nem választottam, mert egy hint könnyen kikényszeríthet egy éppen ezen az adathalmazon működő, de általánosan rosszabb hozzáférést. A célom nem egy tetszőleges terv kikényszerítése, hanem az volt, hogy **az optimalizáló jobb adatokból hozhasson önállóan jobb döntést**. A statisztikagyűjtés után kapott terv már jelentősen kevesebb logikai I/O-t használt, ezért az alternatívákat ebben a mérési körben nem hajtottam végre; ezeket nem tüntetem fel elvégzett kísérletként.

## 4. Végrehajtott optimalizálási beavatkozás

Miután mindkét kiinduló végrehajtást rögzítettem, a `WEATHER_ANALYSIS` felhasználóval statisztikákat gyűjtöttem az érintett táblákon:

```sql
BEGIN
    FOR t IN (
        SELECT TABLE_NAME
        FROM USER_TABLES
        WHERE TABLE_NAME IN (
            'FORECAST_VALUE',
            'OBSERVATION',
            'FORECAST_LOCATION',
            'WEATHER_STATION',
            'WEATHER_VARIABLE'
        )
    ) LOOP
        DBMS_STATS.GATHER_TABLE_STATS(
            ownname          => USER,
            tabname           => t.TABLE_NAME,
            estimate_percent  => DBMS_STATS.AUTO_SAMPLE_SIZE,
            method_opt        => 'FOR ALL COLUMNS SIZE AUTO',
            cascade           => TRUE
        );
    END LOOP;
END;
/
```

A `DBMS_STATS` az optimalizáló számára táblákra, oszlopokra és indexekre vonatkozó statisztikákat gyűjtött. A meteorológiai mérési és előrejelzési rekordokat nem módosítottam, és ebben az optimalizálási körben **nem hoztam létre új indexet, nem töröltem meglevő indexet, és nem írtam át a két lekérdezés üzleti logikáját**.

A futtatásokhoz használtam a `DBMS_XPLAN.DISPLAY_CURSOR` eszközt is:

```sql
SELECT *
FROM TABLE(
    DBMS_XPLAN.DISPLAY_CURSOR(
        'IDE_A_LEKERDEZES_SQL_ID_JE',
        0,
        'ALLSTATS LAST +PREDICATE'
    )
);
```

A Pycharm SQL-konzolja az elemzés során saját háttérlekérdezéseket is futtatott, ezért a `DISPLAY_CURSOR(NULL, NULL, ...)` hívás nem mindig a vizsgált SQL tervét adta vissza. A saját SQL-em `SQL_ID` és `CHILD_NUMBER` értékét a `V$SQL` nézetből kerestem ki, és **ezekkel az explicit azonosítókkal** kértem le a terveket. Az egyes mérésekhez tartozó child cursor azonosítókat a fenti táblázatokban feltüntettem.

### 4.1. Miért ebben a sorrendben dolgoztam, és hogyan mértem?

Először a két SQL-t **ugyanazzal az adathalmazzal és változatlan feltételekkel** futtattam; aztán feljegyeztem a `SQL_ID`, `CHILD_NUMBER`, `PLAN_HASH_VALUE`, `E-Rows`, `A-Rows`, `A-Time` és `Buffers` értékeket. Csak ezután indítottam a `DBMS_STATS.GATHER_TABLE_STATS` műveletet. Azért tartottam fontosnak ezt a sorrendet, mert a statisztikagyűjtés maga is befolyásolhatja a később választott terveket; ha előbb végeztem volna el, a korábbi állapotot nem tudtam volna ugyanúgy dokumentálni.

Az `ALLSTATS LAST +PREDICATE` formátumot azért használtam, mert az egyszerű `EXPLAIN PLAN` csak becslést mutat, én viszont az **adott SQL ténylegesen előállított sorait és logikai I/O-ját** is látni akartam. A `gather_plan_statistics` hint a statisztikagyűjtést a SELECT végrehajtásához kapcsolja; nem egy hozzáférési módot erőltet rá az optimalizálóra.

A mérés során két technikai akadályba is ütköztem. Először a `DBMS_XPLAN.DISPLAY_CURSOR()` a hiányzó rendszernézet-jogosultságok miatt nem tudta megjeleníteni a részletes tervet. Azért a szükséges `V_$SESSION`, `V_$SQL`, `V_$SQL_PLAN` és `V_$SQL_PLAN_STATISTICS_ALL` nézetekre adtam célzott olvasási jogot a sématulajdonosnak, mert a feladatnak nem volt szüksége általános adminisztrátori jogosultságra. Másodszor a Pycharm SQL-konzolja olyan belső lekérdezéseket futtatott, mint a `sys_context('userenv', 'current_schema')`; emiatt a `DISPLAY_CURSOR(NULL, NULL, ...)` hívás tévesen ezeknek a tervét hozta vissza. A hibát úgy szüntettem meg, hogy a saját SQL azonosítóját a `V$SQL`-ből kerestem ki, és **kifejezetten az adott child cursor tervét kértem le**. A `FAST DUAL`-ról kapott korábbi eredményt nem használtam fel a meteorológiai lekérdezések elemzésére.

A `DBMS_XPLAN` adataiban a `Buffers` a logikai blokkhozzáférést jellemzi, nem közvetlenül a fizikai lemezolvasást. A `Plan Hash` a terv szerkezetének azonosítását segíti, de nem bizonyítja, hogy minden ismételt futás ugyanannyi erőforrást igényelt. Az `A-Time` értékek itt egy-egy mért futásból származnak, ezért a rövid futási idők százalékos változásait óvatosan kezelem.

### 4.2. Miért választottam a `DBMS_STATS` beállításait?

- Az `AUTO_SAMPLE_SIZE` beállítással a mintavétel mértékének megválasztását az Oracle-re bíztam, mert nem akartam indokolatlanul teljes táblaszkennelést vagy önkényes mintanagyságot előírni a statisztikagyűjtéshez.
- A `FOR ALL COLUMNS SIZE AUTO` beállítással az oszlopstatisztikák és szükség esetén a hisztogramok megválasztását az optimalizálóra bíztam, mert az eltérő változók értékeloszlása különbözhet.
- A `CASCADE => TRUE` beállítással az érintett indexek statisztikáit is frissíttettem, hogy ne csak a táblák, hanem a hozzáférési útvonalak becslése is aktuálisabb információn alapulhasson.
- Csak az öt lekérdezéshez kapcsolódó táblát választottam ki. A projektben található többi tábla statisztikájának frissítése nem volt szükséges ehhez a konkrét mérési feladathoz.

**Fontos korlát:** a statisztikagyűjtést követő eredményeket össze tudtam hasonlítani a kiinduló állapottal, de a második SQL-nél megjelenő `statistics feedback` miatt a táblastatisztikák és az adaptív visszajelzés hatását **nem különítettem el kontrollált kísérlettel**. A dokumentációban ezért az utána kapott végrehajtást a megváltozott optimalizálói információkkal együtt értelmezem.

## 5. Eredmények összefoglalása

| Mutató | 1. SQL előtte | 1. SQL utána | 2. SQL előtte | 2. SQL utána |
|---|---:|---:|---:|---:|
| `A-Time` | 0,21 s | 0,05 s | 0,36 s | 0,07 s |
| `Buffers` | ~307 000 | 6 131 | ~308 000 | 6 946 |
| `Plan hash` | `1793280505` | `964276172` | `2131922041` | `2085233228` |
| Eredménysorok | 35 | 35 | 35 | 35 |
| Nagy tábla elérése | Index + ROWID | Full table scan | Index + ROWID | Full table scan |

A `Buffers` érték alapján az első lekérdezésnél nagyjából **98,0%-os**, a másodiknál **97,7%-os** csökkenést mértem. A kevesebb bufferhozzáférés csökkent logikai I/O-t jelent; ezt nem azonosítom a fizikai diszk I/O mennyiségével.

Az `A-Time` adatokat egy-egy konkrét végrehajtásból rögzítettem. Ezek az eredmények összhangban vannak a logikai I/O csökkenésével, de nem tekintem őket több futtatásból származó, statisztikailag megbízható teljesítménybecslésnek. Az Oracle SQL cache-ében később az új terveket többszöri végrehajtás után is azonos plan hash-sel láttam (`Query 1`: négy, `Query 2`: öt végrehajtás), ami a terv ismételt használatát támasztja alá, **nem bizonyítja az azonos futási időt minden egyes alkalommal**.

**Összegzésem:** a két feladatra elkészített Oracle-lekérdezés a kiinduló állapotban sok, indexen keresztül indított sorhozzáférést végzett. A statisztikagyűjtést követően az Oracle más végrehajtási terveket választott; a nagy tábla egyszeri, teljes beolvasása és a HASH JOIN műveletek ebben az adatkörnyezetben lényegesen alacsonyabb logikai I/O-t eredményeztek. A második lekérdezésben a *statistics feedback* hatását a statisztikagyűjtéstől nem tudom teljesen elkülöníteni, ezért a javulás okát óvatosan értékelem.

### 5.1. Mit tekintettem meggyőző bizonyítéknak, és mit nem?

A két lekérdezésnél **nem pusztán a becsült `Cost` csökkenéséből** vontam le a teljesítményjavulásra vonatkozó következtetést. A legfőbb bizonyítékom a tényleges `Buffers` értékek nagyságrendi csökkenése volt, amelyhez a `FORECAST_VALUE` hozzáférési módjának változása is társult. A tervsorok alapján közvetlenül követhető, hogy a több százezer, indexen keresztüli sorhozzáférés helyét egyszeri teljes táblaolvasás vette át.

A futási idők a javulással összhangban csökkentek, de ezek az értékek századmásodperces nagyságrendűek, ezért nem állítom, hogy megbízhatóan általánosítható sebességnövekedést mértem volna. A végső eredmények mindkét esetben 35 sorból álltak, a szélsebességes lekérdezés szűrt elemszáma pedig mindkét tervnél 76 844 volt. Ez megerősíti, hogy a beavatkozással nem egyszerűen kevesebb feladatot végeztettem az adatbázissal.

A `statistics feedback` megjelenése miatt azt sem állítom, hogy **egyedül** a táblastatisztikák összegyűjtése volt a javulás oka. A szigorú ok-okozati bizonyításhoz külön kontrollált futtatásokra lenne szükség, amelyekben az adaptív visszajelzés hatását is elkülöníteném. A féléves feladat keretében a megfigyelt, dokumentált előtte–utána végrehajtási különbséget tekintem eredménynek.

### 5.2. Döntéseim rövid összefoglalása

| Megfigyelés                                         | Megfontolt lehetőség | Döntésem és indokom | Ellenőrzés |
|-----------------------------------------------------|---|---|---|
| Hiányzó eltárolt táblastatisztikák                  | Új index vagy `DBMS_STATS` | Előbb mértem, majd statisztikát gyűjtöttem, hogy a CBO megbízhatóbb információból válasszon | `USER_TAB_STATISTICS`, előtte–utána `DBMS_XPLAN` |
| Sok index–ROWID hozzáférés a nagy táblához          | Új összetett index, full scan, hint | Először a terv automatikus megváltozását vártam; a full scan már jelentős I/O-csökkenést adott | `Buffers`, `Starts`, elérési mód |
| A második SQL 519M becsült JOIN-sora                | Korrelált SQL kézi átírása | A terv szerint az Oracle már aggregált és unnestelt; előbb a becslések javítását vizsgáltam | `VW_SQ_1`, `E-Rows` / `A-Rows` |
| Pycharm háttérlekérdezése került a tervbe           | IDE-csere vagy explicit SQL_ID | Explicit azonosítót választottam; így nem kellett eszközt cserélnem | A tervben a saját SQL szövege jelent meg |
| A 2. SQL új tervében `statistics feedback` látszott | Csak `DBMS_STATS`-nak tulajdonítani a javulást | Kifejezetten jeleztem a két hatás elkülönítésének hiányát | A `DISPLAY_CURSOR` `Note` szakasza |

## 6. A beadandóba illeszthető bizonyítékok és kiegészítések

Az eddigi munkámhoz a következő bizonyítékokat gyűjtöttem össze:

1. A táblastatisztikák kezdeti hiányát bemutató képernyőkép.
2. A nagy táblák meglévő indexeit bemutató képernyőkép.
3. A két lekérdezés eredeti, grafikus `EXPLAIN PLAN` képe.
4. A két lekérdezés eredeti és módosult `DBMS_XPLAN.DISPLAY_CURSOR` kimenetének számszerű adatai és plan hash azonosítói.
5. A statisztikagyűjtéshez használt PL/SQL blokk.

A végső Word-beadandóhoz **érdemes még külön képernyőképen is megőriznem a két új `DBMS_XPLAN` kimenetet**, hogy az eredeti és a későbbi terv műveletei soronként, a teljes `E-Rows` / `A-Rows` / `Buffers` értékekkel egymás mellé kerülhessenek. Ezekből jelenleg a számszerű kimenetek állnak rendelkezésre; a hiányzó képeket nem helyettesítettem kitalált ábrákkal.

A végső beadandó többi fejezetét (adatmodell, betöltési folyamat, MongoDB-migráció és a tíz NoSQL-lekérdezés) ettől külön dokumentálom.
