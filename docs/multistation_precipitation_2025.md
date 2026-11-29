# Többállomásos csapadék-előrejelzés: eredmények és indokolt következtetések – 2025

## Forrásadat és módszer

- GFS Previous Runs, `precipitation_previous_day1`–`day4` historikus előrejelzések, HungaroMet órás állomási csapadékmérések; 2025, UTC.
- Öt állomás: Budapest belterület, Debrecen repülőtér, Miskolc Diósgyőr, Sopron Kuruc-domb, Szeged belterület.
- Csapadékos óra definíciója: legalább **0,1 mm** órás csapadék, azonos küszöb a jóslatra és a mérésre. A küszöb a projekt kutatói döntése, nem meteorológiai univerzális standard.
- Csak az azonos UTC érvényességi időponthoz tartozó, tényleges méréssel rendelkezésre álló előrejelzés–mérés párok kerültek számításba. Sopron 8749, a többi állomás 8760 óra/előrejelzési időtáv, összesen 43789 párosítás/nap.
- **H**: találat; **M**: elmulasztott eső; **F**: téves esőjelzés; **Z**: helyes csapadékmentesség.
- `POD = H/(H+M)`; `FAR = F/(H+F)`; `CSI = H/(H+M+F)`; a FAR itt **false alarm ratio**, és nem azonos a `F/(F+Z)` false alarm rate mutatóval.
- Éves csapadékösszeg-különbségek aggregált mennyiségek, az óránkénti eső időzítését és erősségét önmagukban nem minősítik.

## A: Eredmények és mire alapozhatók

### 1. A felismerési arány minden állomáson romlik 3→4 napra

| Állomás | POD 3. nap | POD 4. nap | Változás (százalékpont) | CSI 3→4 nap |
|---|---:|---:|---:|---:|
| Budapest | 47.44% | 24.88% | -22.56 | 20.99% → 11.49% |
| Debrecen | 40.26% | 31.51% | -8.75 | 17.97% → 14.5% |
| Miskolc | 43.93% | 30.09% | -13.84 | 22% → 14.94% |
| Sopron | 45.44% | 26.16% | -19.28 | 24.26% → 14.45% |
| Szeged | 37.28% | 28.02% | -9.26 | 17.56% → 13.61% |

**Bizonyított leíró állítás:** a kiválasztott 0,1 mm/óra küszöbnél a 4. napi előrejelzések minden vizsgált állomáson kisebb arányban találták el a tényleges esős órákat, mint a 3. napiak. A CSI ugyancsak mindenütt csökkent, a FAR mindenütt nőtt.

**Nem bizonyított:** a csökkenés oka. Következhet normál időtávfüggő előrejelzési hibából, a rácspont–állomás eltéréséből, az órás időbeli egyezés szigorúságából vagy adatfeldolgozási problémából. Egyik ok sincs izolálva.

### 2. Az összesített előrejelzett csapadék minden állomáson kevesebb a 4. napon

| Állomás | 3. napi éves összeg (mm) | 4. napi éves összeg (mm) | Változás | 4. napi eltérés a mérttől |
|---|---:|---:|---:|---:|
| Budapest | 402.3 | 326.3 | -18.89% | -3.83% |
| Debrecen | 380.2 | 323.4 | -14.94% | -13.37% |
| Miskolc | 512.5 | 424.1 | -17.25% | -21.93% |
| Sopron | 457.5 | 344.8 | -24.63% | -41.66% |
| Szeged | 401.1 | 310.7 | -22.54% | 0.71% |

**Bizonyított:** a 3. és 4. napi összesített előrejelzett mennyiség 14,94–24,63%-kal csökken mind az öt állomáson. Ez egy vizsgálandó, következetes irányú jelenség.

**Fontos ellenőrző megállapítás:** a csapadékösszeg és a pontosság nem ugyanaz. Például Budapest 4. napi összege 326,3 mm, a mért 339,3 mm, tehát a teljes éves összeg mindössze −3,83%-kal tér el, miközben a CSI csak 11,49%. Az összeg közelisége nem jelenti, hogy a modell helyesen találta el *mikor* esett.

### 3. Miért nem bizonyítja ez a 4. nap archiválási hibáját?

A B (havi) lekérdezésből konkrét ellenpéldák:

| Állomás és hónap | 3. napi havi összeg | 4. napi havi összeg | Megjegyzés |
|---|---:|---:|---|
| Budapest, szeptember | 20,9 mm | 55,7 mm | 4. nap magasabb; 4. napi órás maximum 28,6 mm |
| Debrecen, május | 40,7 mm | 65,2 mm | 4. nap magasabb |
| Miskolc, május | 41,6 mm | 84,4 mm | 4. nap több mint kétszeres |
| Sopron, április | 28,5 mm | 45,3 mm | 4. nap magasabb |
| Szeged, május | 51,6 mm | 65,1 mm | 4. nap magasabb |

**Következtetés, korláttal:** a 4. napi csapadékértékek nem egy egyszerű, minden hónapra egységes csökkentési szorzót követnek. Ez nem bizonyítja az adatok sértetlenségét, de a közölt havi eredmények alapján nem látható olyan egyértelmű skálázási minta, amellyel a 4. napot hibásként azonosíthatnánk. A hónaponkénti összegek és maximumok önmagukban nem alkalmasak egy feldolgozási hiba kizárására.

### 4. Összesített mintaszám szerinti mutatók

Öt állomás összesen, egy előrejelzési időtávon 43 789 állomásóra; az alábbi mutatók a **H, M, F számlálók összegzéséből újraszámolt**, nem az állomásonkénti százalékok átlagából származó értékek:

| Nap | H | M | F | POD | FAR | CSI | Előrejelzett csapadék összesen |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1458 | 1059 | 2416 | 57.93% | 62.36% | 29.56% | 2167.5 mm |
| 2 | 1274 | 1243 | 2473 | 50.62% | 66.00% | 25.53% | 2144.6 mm |
| 3 | 1082 | 1435 | 2720 | 42.99% | 71.54% | 20.66% | 2153.6 mm |
| 4 | 709 | 1808 | 2592 | 28.17% | 78.52% | 13.88% | 1729.3 mm |

Az öt állomás összeadott mért csapadékösszege **2155,3 mm** (az öt különböző pont állomásévének összege, nem magyarországi országos csapadékösszeg). Az 1–3. napi előrejelzett összegek ehhez közeliek, a 4. napi 1729,3 mm már 19,8%-kal alacsonyabb. Az első három nap mennyiségi összegének közelsége ellenére az eseményfelismerés romlik: a POD 57,93%-ról 42,99%-ra csökken.

Az 5 állomáson összesen 2517 esős (≥0,1 mm) állomásóra volt 43 789-ből (5,75%). Az egyszerű teljes találati arány ezért megtévesztő lenne: egy mindig csapadékmentességet jósló szabály 94,25%-os osztályozási pontosságot mutatna, miközben egy esős órát sem jelez előre.

### Példa az értelmezés kiszámítására

Budapest, 1. nap: H=272; M=158; F=509; Z=7821. POD = 272/(272+158) = 63,26%; FAR = 509/(272+509) = 65,17%; CSI = 272/(272+158+509) = 28,97%. Budapest, 4. nap: H=107; M=323; F=501; Z=7829, így POD=24,88%, FAR=82,40%, CSI=11,49%.

## B: Az adatminőségi döntés

**Munkadöntés:** a csapadék elsődleges meteorológiai pontossági elemzését a projektmunka jelenlegi szakaszában az 1–4. napra korlátozzuk. A 4. nap *fenntartással bevont*; a közölt adatok nem bizonyítják, hogy hibátlan, de nem is mutatják ki ugyanazt az archivált csapadékfeldolgozási hibát, mint amit hosszabb időtávokra dokumentáltak. Az 5–7. napi adatok az Oracle-ben megmaradnak, azokra modellpontossági végkövetkeztetést nem alapozunk.

Külső dokumentáció: Open-Meteo GFS PRATE/3 órás feldolgozási probléma, issue **#1994** (2026.07.14; javítás 2026.07.16): https://github.com/open-meteo/open-meteo/issues/1994 . A hibajelentés szerint a 120. előrejelzési óra után jelentkezett jelentős alulbecslés a korábbi feldolgozásban, a `previous_dayN` változókat N≥5 esetén érintheti. A fejlesztő jelezte, hogy a korábban archivált Previous Runs adatok nem javulnak visszamenőleg automatikusan. Ez **külső, dokumentált mechanizmus**, de a konkrét 2025-ös soproni és többi állomási adat egyedi, nyers GFS-futtatásokkal történő egyeztetése nem történt meg.

POD/FAR definíciók és a kontingenciatábla kontextusa: ECMWF Forecast User Guide (Section 12.A), https://confluence.ecmwf.int/spaces/FUG/pages/673551834/Section+12.A+Statistical+Concepts+-+Deterministic+Data .

## Korlátok és lehetséges későbbi vizsgálatok

- Helyi állomási mérés és GFS-rácspont nem feltétlenül azonos térbeli reprezentativitású.
- A csapadék időben eltolódó előrejelzése az órás eseménymutatókban egyszerre okozhat elmulasztott eseményt és téves riasztást, annak ellenére, hogy összegében közel lehet a valósághoz.
- A küszöb 0,1 mm/óra és az órás egyezés szigorúsága külön vizsgálandó; napi esemény/mennyiség és több küszöb kiegészítheti a kutatást.
- Az éves összegek változásának oka nem azonosítható a rendelkezésre álló aggregátumokból; nincsen kontrollált nyers GFS-összevetés.
- A 2025–2026-os előtte/utána összehasonlítás a **szolgáltatói adatfeldolgozás** változását és esetleges modell-/évhatásokat külön kell, hogy kezelje; nem lehet automatikusan a GFS meteorológiai modell változásának nevezni.
- Az öt állomás és a 2025-ös egyetlen év eredményei leíró jellegűek, nem automatikusan országosan reprezentatívak; az órás adatok időben korrelálnak.

## Reprodukálhatóság

- SQL: `sql/15_multistation_precipitation_1to4.sql` (A és B lekérdezés).
- Az A lekérdezés 20 soros, ellenőrzött és újraszámolt eredménye: `docs/precipitation_annual_1to4_2025.csv` (a projektben a kívánt helyre másolható).
- Ez az elemzés: `docs/multistation_precipitation_2025.md`.
- A B lekérdezés 120 soros eredményének teljes exportálását külön célszerű megőrizni Oracle/CSV kimenetként, hogy az összes havi következtetés közvetlenül reprodukálható legyen.
