# Sopron 2025 – csapadékadatok előzetes értékelése és adatminőségi megjegyzések

**Státusz:** a `09_precipitation_quantity_and_thresholds.sql` két lekérdezése már lefutott; a `10_precipitation_data_quality_diagnostics.sql` még csak javasolt ellenőrzés.

## Vizsgálati keret

- Open-Meteo Previous Runs, `ncep_gfs_global`, `precipitation_previous_day1`–`day7`.
- Referencia: HungaroMet Sopron Kuruc-domb, 2025, órás `r` csapadékösszeg.
- Időtávonként 8 749 párosított óra; 11 hiányzó mérési óra mindegyik időtávon kizárva.
- A 0,1 mm-es küszöb mellett 581 esős és 8 168 nem esős óra van.

## Már lefuttatott csapadékmennyiségi lekérdezés eredménye

| Nap | MAE összes óra (mm) | BIAS (mm) | RMSE (mm) | MAE megfigyelt esős órákon (mm) | Előrejelzett összeg (mm) | Mért összeg (mm) |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0,084 | -0,011 | 0,485 | 0,891 | 490,6 | 591,0 |
| 2 | 0,085 | -0,014 | 0,490 | 0,926 | 467,9 | 591,0 |
| 3 | 0,094 | -0,015 | 0,531 | 0,961 | 457,5 | 591,0 |
| 4 | 0,096 | -0,028 | 0,532 | 1,007 | 344,8 | 591,0 |
| 5 | 0,080 | -0,048 | 0,482 | 0,981 | 167,1 | 591,0 |
| 6 | 0,079 | -0,054 | 0,480 | 1,004 | 122,5 | 591,0 |
| 7 | 0,080 | -0,051 | 0,483 | 0,994 | 147,4 | 591,0 |

**Értelmezés:** Az összes órára számolt MAE alacsony maradhat a száraz órák túlsúlya miatt, akkor is, ha a modell kevés esős órát ismer fel. A 4–7. napnál feltűnően visszaesik az előrejelzett csapadék összmennyisége.

## Már lefuttatott küszöbérzékenységi lekérdezés – kivonat

| Küszöb (mm/h) | Nap | Találat | Elmulasztott | Téves riasztás | POD | FAR | CSI |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0,1 | 1 | 313 | 268 | 443 | 53,87% | 58,60% | 30,57% |
| 0,1 | 7 | 85 | 496 | 524 | 14,63% | 86,04% | 7,69% |
| 0,5 | 1 | 111 | 171 | 184 | 39,36% | 62,37% | 23,82% |
| 0,5 | 7 | 4 | 278 | 77 | 1,42% | 95,06% | 1,11% |
| 1,0 | 1 | 46 | 125 | 88 | 26,90% | 65,67% | 17,76% |
| 1,0 | 7 | 2 | 169 | 24 | 1,17% | 92,31% | 1,03% |
| 2,0 | 1 | 16 | 70 | 32 | 18,60% | 66,67% | 13,56% |
| 2,0 | 6 | 0 | 86 | 0 | 0,00% | NULL | 0,00% |
| 2,0 | 7 | 0 | 86 | 1 | 0,00% | 100,00% | 0,00% |

`FAR = NULL` a 6. napon, 2 mm küszöbnél helyes: a nevező, vagyis az összes előrejelzett esemény száma nulla. Ez nem 0%-os tévesriasztási arány.

## Fontos külső adatminőségi kockázat

2026. július 14-én az Open-Meteo GitHubján bejelentettek egy GFS-csapadékfeldolgozási hibát: a hosszú időtávokra vonatkozó, natívan 3 órás adatokat hibásan alakították át órás csapadékmennyiséggé. A bejelentés a Previous Runs `precipitation_previous_dayN` értékeit is érintettként írja le. A fejlesztő 2026. július 15-én közölte, hogy a jövőbeli modellekre javítást alkalmaztak, de a korábbi archív adatok nem kerültek automatikusan helyreállításra.

Források:
- https://github.com/open-meteo/open-meteo/issues/1994
- https://github.com/open-meteo/open-meteo/pull/1996

**Nem igazolt tény**, hogy a soproni 2025-ös adatsor problémáját biztosan ez a hiba okozza; az időtáv szerinti meredek csökkenés viszont összhangban van a dokumentált esettel. A hosszú időtávú csapadékadatokat az ok tisztázásáig **nem szabad kizárólag meteorológiai modellhibaként értelmezni**.

## Következő ellenőrzés

1. `10_precipitation_data_quality_diagnostics.sql` futtatása: forecast-eloszlás lead time szerint, pozitív értékek száma, max és havi bontás.
2. Lehetőleg független forrású, megfelelő 2025-ös GFS-adatokkal vagy egy második modellel végzett konzisztenciaellenőrzés.
3. Ha az eredeti adatok hibája igazolódik, előre dokumentált kizárási/scope-döntés; semmiképp sem utólagos tetszőleges ×3 szorzás.
4. A gyanús eredményeket és az importált nyers fájlok ellenőrzőösszegét őrizzük meg reprodukálhatósági okból.
