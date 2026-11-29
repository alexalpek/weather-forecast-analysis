# Ötállomásos páratartalom- és szélsebesség-elemzés – 2025

## Adatok és módszer

- Forrás: Open-Meteo GFS Previous Runs előrejelzés és HungaroMet 2025 UTC órás állomásmérések; az Oracle-lekérdezés eredményei.
- Lekérdezés: `sql/14_multistation_humidity_wind.sql` (lefuttatva, az itt közölt 70 eredménysorral).
- 5 állomás × 7 előrejelzési időtáv × 2 változó = 70 aggregált sor.
- MAE = átlagos abszolút hiba; BIAS = átlagos előrejelzés mínusz mérés; RMSE = négyzetes középhiba; toleranciaarány = megadott küszöbön belül maradó párok százaléka.
- Páratartalom: százalékpont, ±10 százalékpont; szélsebesség: km/h, ±5 km/h. Saját, nem hivatalos toleranciaküszöbök.
- Az eredményeket a felhasználó által bemásolt, Oracle-ben kapott sorok alapján dokumentáltuk; nem nyersadatokból újraszámított mutatók.

## Relatív páratartalom – éves eredmények

Az MAE, a BIAS és az RMSE mértékegysége: százalékpont; találati feltétel: ±10 százalékpont.

| Állomás | N/nap | MAE 1. nap | MAE 7. nap | Változás | BIAS 1. nap | BIAS 7. nap | Találat 1. nap | Találat 7. nap |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Budapest belterület | 8760 | 9.157 | 14.099 | +54.0% | -4.951 | -5.331 | 65.05% | 46.79% |
| Debrecen repülőtér | 8752 | 12.266 | 15.601 | +27.2% | -8.314 | -8.208 | 51.58% | 39.88% |
| Miskolc Diósgyőr | 8760 | 10.631 | 15.220 | +43.2% | -4.063 | -3.671 | 58.57% | 42.65% |
| Sopron Kuruc-domb | 8760 | 9.504 | 13.757 | +44.7% | -3.392 | -3.673 | 63.92% | 47.50% |
| Szeged belterület | 8760 | 9.829 | 13.434 | +36.7% | -4.066 | -4.292 | 63.18% | 48.39% |

- Minden állomáson és minden időtávon negatív a BIAS, ami átlagos páratartalom-alulbecslést jelez.
- Debrecenben a legnagyobb az MAE mind a hét időtávon, és a BIAS is itt a legerősebb (1. nap: −8,314 százalékpont).
- Budapest a legalacsonyabb MAE-t adja az 1. napon (9,157 százalékpont), Szeged a 7. napon (13,434 százalékpont).
- Az MAE az öt állomás mindegyikén nő az előrejelzési időtávval.

## Szélsebesség – éves eredmények

Az MAE, a BIAS és az RMSE mértékegysége: km/h; találati feltétel: ±5 km/h.

| Állomás | N/nap | MAE 1. nap | MAE 7. nap | Változás | BIAS 1. nap | BIAS 7. nap | Találat 1. nap | Találat 7. nap |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Budapest belterület | 8760 | 3.783 | 5.205 | +37.6% | +1.312 | +1.058 | 73.24% | 59.50% |
| Debrecen repülőtér | 8751 | 3.639 | 6.210 | +70.7% | +1.393 | +1.149 | 74.24% | 49.88% |
| Miskolc Diósgyőr | 8563 | 5.624 | 5.877 | +4.5% | +5.310 | +4.797 | 53.88% | 52.84% |
| Sopron Kuruc-domb | 8760 | 4.489 | 7.509 | +67.3% | +2.120 | +1.740 | 66.16% | 45.41% |
| Szeged belterület | 8760 | 3.929 | 5.603 | +42.6% | +2.879 | +2.644 | 70.91% | 54.97% |

- Minden állomáson és minden időtávon pozitív a szélsebesség BIAS, tehát az előrejelzések átlagosan magasabbak a mért órás átlagnál.
- Miskolcon rendkívül magas és viszonylag állandó a BIAS (1. nap: +5,310 km/h; 7. nap: +4,797 km/h). MAE-ja csak 5,624-ről 5,877 km/h-ra nő, ellentétben a többi állomás markáns növekedésével.
- Az 1. napon Debrecenben a legalacsonyabb az MAE (3,639 km/h); a 7. napon Budapesten (5,205 km/h). Sopron 7. napi MAE-je a legnagyobb (7,509 km/h).
- Miskolc esetében nem monoton az MAE növekedése; ez önmagában nem ad okot vagy modellhibát azonosító diagnózist.
- Miskolc 197 hiányzó szélmérése miatt naponta 8563 mérési pár áll rendelkezésre; az időbeli hiányeloszlás külön ellenőrizhető.

## Módszertani fenntartások

- A szélsebesség-változó Open-Meteo pillanatnyi előrejelzése és a HungaroMet `f` órás átlagos mérése eltérő időbeli statisztikai definíció; ez torzításba és szóródásba kerülhet.
- Az előrejelzési rácspontok és az állomások nem azonos földrajzi pontok; a városi, repülőtéri, domborzati környezet különbözik.
- A szokatlan miskolci szélbias oka az éves összesítésekből nem állapítható meg. Érdemes legalább az átlagos megfigyelt és előrejelzett szélsebességet állomásonként összehasonlítani.
- Az öt célzottan kiválasztott helyszín nem országosan reprezentatív statisztikai minta.
- Az órás hibák időben összefügghetnek; a párok száma nem független kísérletek száma.
- A hőmérsékleti, páratartalom- és szélsebesség-MAE különböző mértékegységei közvetlenül nem rangsorolhatók.

## Teljes eredménytábla

| Állomás | Változó | Nap | N | MAE | BIAS | RMSE | Tolerancia | Találat (%) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Budapest belterület | RELATIVE_HUMIDITY_2M | 1 | 8760 | 9.157 | -4.951 | 11.795 | 10 | 65.05 |
| Budapest belterület | RELATIVE_HUMIDITY_2M | 2 | 8760 | 9.770 | -4.767 | 12.604 | 10 | 62.95 |
| Budapest belterület | RELATIVE_HUMIDITY_2M | 3 | 8760 | 10.422 | -4.701 | 13.514 | 10 | 60.35 |
| Budapest belterület | RELATIVE_HUMIDITY_2M | 4 | 8760 | 11.331 | -5.436 | 14.703 | 10 | 56.60 |
| Budapest belterület | RELATIVE_HUMIDITY_2M | 5 | 8760 | 12.433 | -5.996 | 16.063 | 10 | 52.34 |
| Budapest belterület | RELATIVE_HUMIDITY_2M | 6 | 8760 | 13.587 | -5.744 | 17.532 | 10 | 48.12 |
| Budapest belterület | RELATIVE_HUMIDITY_2M | 7 | 8760 | 14.099 | -5.331 | 18.017 | 10 | 46.79 |
| Debrecen repülőtér | RELATIVE_HUMIDITY_2M | 1 | 8752 | 12.266 | -8.314 | 15.434 | 10 | 51.58 |
| Debrecen repülőtér | RELATIVE_HUMIDITY_2M | 2 | 8752 | 12.611 | -8.581 | 15.874 | 10 | 50.21 |
| Debrecen repülőtér | RELATIVE_HUMIDITY_2M | 3 | 8752 | 13.150 | -8.290 | 16.605 | 10 | 48.40 |
| Debrecen repülőtér | RELATIVE_HUMIDITY_2M | 4 | 8752 | 13.908 | -8.728 | 17.425 | 10 | 45.43 |
| Debrecen repülőtér | RELATIVE_HUMIDITY_2M | 5 | 8752 | 14.731 | -8.867 | 18.456 | 10 | 42.88 |
| Debrecen repülőtér | RELATIVE_HUMIDITY_2M | 6 | 8752 | 15.475 | -8.903 | 19.275 | 10 | 40.76 |
| Debrecen repülőtér | RELATIVE_HUMIDITY_2M | 7 | 8752 | 15.601 | -8.208 | 19.495 | 10 | 39.88 |
| Miskolc Diósgyőr | RELATIVE_HUMIDITY_2M | 1 | 8760 | 10.631 | -4.063 | 13.660 | 10 | 58.57 |
| Miskolc Diósgyőr | RELATIVE_HUMIDITY_2M | 2 | 8760 | 11.028 | -4.332 | 14.213 | 10 | 56.12 |
| Miskolc Diósgyőr | RELATIVE_HUMIDITY_2M | 3 | 8760 | 11.854 | -3.728 | 15.267 | 10 | 53.89 |
| Miskolc Diósgyőr | RELATIVE_HUMIDITY_2M | 4 | 8760 | 12.850 | -4.156 | 16.554 | 10 | 50.70 |
| Miskolc Diósgyőr | RELATIVE_HUMIDITY_2M | 5 | 8760 | 13.565 | -4.865 | 17.355 | 10 | 47.63 |
| Miskolc Diósgyőr | RELATIVE_HUMIDITY_2M | 6 | 8760 | 14.585 | -4.643 | 18.537 | 10 | 44.43 |
| Miskolc Diósgyőr | RELATIVE_HUMIDITY_2M | 7 | 8760 | 15.220 | -3.671 | 19.308 | 10 | 42.65 |
| Sopron Kuruc-domb | RELATIVE_HUMIDITY_2M | 1 | 8760 | 9.504 | -3.392 | 12.410 | 10 | 63.92 |
| Sopron Kuruc-domb | RELATIVE_HUMIDITY_2M | 2 | 8760 | 10.252 | -3.696 | 13.274 | 10 | 59.77 |
| Sopron Kuruc-domb | RELATIVE_HUMIDITY_2M | 3 | 8760 | 10.842 | -3.671 | 14.104 | 10 | 57.85 |
| Sopron Kuruc-domb | RELATIVE_HUMIDITY_2M | 4 | 8760 | 11.850 | -4.045 | 15.246 | 10 | 54.02 |
| Sopron Kuruc-domb | RELATIVE_HUMIDITY_2M | 5 | 8760 | 12.343 | -4.293 | 15.817 | 10 | 51.87 |
| Sopron Kuruc-domb | RELATIVE_HUMIDITY_2M | 6 | 8760 | 13.295 | -4.027 | 17.053 | 10 | 49.19 |
| Sopron Kuruc-domb | RELATIVE_HUMIDITY_2M | 7 | 8760 | 13.757 | -3.673 | 17.622 | 10 | 47.50 |
| Szeged belterület | RELATIVE_HUMIDITY_2M | 1 | 8760 | 9.829 | -4.066 | 12.683 | 10 | 63.18 |
| Szeged belterület | RELATIVE_HUMIDITY_2M | 2 | 8760 | 10.206 | -4.412 | 13.218 | 10 | 60.32 |
| Szeged belterület | RELATIVE_HUMIDITY_2M | 3 | 8760 | 10.872 | -4.197 | 14.072 | 10 | 58.32 |
| Szeged belterület | RELATIVE_HUMIDITY_2M | 4 | 8760 | 11.514 | -4.901 | 14.831 | 10 | 55.50 |
| Szeged belterület | RELATIVE_HUMIDITY_2M | 5 | 8760 | 12.030 | -4.985 | 15.490 | 10 | 53.31 |
| Szeged belterület | RELATIVE_HUMIDITY_2M | 6 | 8760 | 13.283 | -4.757 | 17.056 | 10 | 49.10 |
| Szeged belterület | RELATIVE_HUMIDITY_2M | 7 | 8760 | 13.434 | -4.292 | 17.328 | 10 | 48.39 |
| Budapest belterület | WIND_SPEED_10M | 1 | 8760 | 3.783 | +1.312 | 4.978 | 5 | 73.24 |
| Budapest belterület | WIND_SPEED_10M | 2 | 8760 | 3.878 | +1.283 | 5.109 | 5 | 72.16 |
| Budapest belterület | WIND_SPEED_10M | 3 | 8760 | 4.155 | +1.244 | 5.463 | 5 | 68.85 |
| Budapest belterület | WIND_SPEED_10M | 4 | 8760 | 4.424 | +1.202 | 5.823 | 5 | 66.46 |
| Budapest belterület | WIND_SPEED_10M | 5 | 8760 | 4.635 | +1.122 | 6.144 | 5 | 64.18 |
| Budapest belterület | WIND_SPEED_10M | 6 | 8760 | 5.022 | +1.121 | 6.666 | 5 | 61.53 |
| Budapest belterület | WIND_SPEED_10M | 7 | 8760 | 5.205 | +1.058 | 6.934 | 5 | 59.50 |
| Debrecen repülőtér | WIND_SPEED_10M | 1 | 8751 | 3.639 | +1.393 | 4.737 | 5 | 74.24 |
| Debrecen repülőtér | WIND_SPEED_10M | 2 | 8751 | 3.901 | +1.362 | 5.143 | 5 | 71.63 |
| Debrecen repülőtér | WIND_SPEED_10M | 3 | 8751 | 4.467 | +1.454 | 5.821 | 5 | 64.51 |
| Debrecen repülőtér | WIND_SPEED_10M | 4 | 8751 | 4.804 | +1.512 | 6.250 | 5 | 61.24 |
| Debrecen repülőtér | WIND_SPEED_10M | 5 | 8751 | 5.305 | +1.306 | 6.954 | 5 | 57.84 |
| Debrecen repülőtér | WIND_SPEED_10M | 6 | 8751 | 5.936 | +1.328 | 7.805 | 5 | 53.31 |
| Debrecen repülőtér | WIND_SPEED_10M | 7 | 8751 | 6.210 | +1.149 | 7.963 | 5 | 49.88 |
| Miskolc Diósgyőr | WIND_SPEED_10M | 1 | 8563 | 5.624 | +5.310 | 7.193 | 5 | 53.88 |
| Miskolc Diósgyőr | WIND_SPEED_10M | 2 | 8563 | 5.739 | +5.388 | 7.358 | 5 | 52.86 |
| Miskolc Diósgyőr | WIND_SPEED_10M | 3 | 8563 | 5.719 | +5.300 | 7.368 | 5 | 52.91 |
| Miskolc Diósgyőr | WIND_SPEED_10M | 4 | 8563 | 5.831 | +5.236 | 7.503 | 5 | 51.62 |
| Miskolc Diósgyőr | WIND_SPEED_10M | 5 | 8563 | 5.787 | +5.022 | 7.531 | 5 | 53.14 |
| Miskolc Diósgyőr | WIND_SPEED_10M | 6 | 8563 | 5.832 | +5.006 | 7.732 | 5 | 53.85 |
| Miskolc Diósgyőr | WIND_SPEED_10M | 7 | 8563 | 5.877 | +4.797 | 7.787 | 5 | 52.84 |
| Sopron Kuruc-domb | WIND_SPEED_10M | 1 | 8760 | 4.489 | +2.120 | 6.073 | 5 | 66.16 |
| Sopron Kuruc-domb | WIND_SPEED_10M | 2 | 8760 | 4.767 | +2.151 | 6.530 | 5 | 64.08 |
| Sopron Kuruc-domb | WIND_SPEED_10M | 3 | 8760 | 5.243 | +2.233 | 7.193 | 5 | 61.26 |
| Sopron Kuruc-domb | WIND_SPEED_10M | 4 | 8760 | 5.811 | +2.205 | 7.762 | 5 | 54.61 |
| Sopron Kuruc-domb | WIND_SPEED_10M | 5 | 8760 | 6.410 | +1.773 | 8.597 | 5 | 52.09 |
| Sopron Kuruc-domb | WIND_SPEED_10M | 6 | 8760 | 6.923 | +1.531 | 9.246 | 5 | 48.44 |
| Sopron Kuruc-domb | WIND_SPEED_10M | 7 | 8760 | 7.509 | +1.740 | 9.983 | 5 | 45.41 |
| Szeged belterület | WIND_SPEED_10M | 1 | 8760 | 3.929 | +2.879 | 5.145 | 5 | 70.91 |
| Szeged belterület | WIND_SPEED_10M | 2 | 8760 | 4.156 | +2.962 | 5.495 | 5 | 69.04 |
| Szeged belterület | WIND_SPEED_10M | 3 | 8760 | 4.376 | +3.020 | 5.836 | 5 | 66.19 |
| Szeged belterület | WIND_SPEED_10M | 4 | 8760 | 4.664 | +2.854 | 6.103 | 5 | 63.21 |
| Szeged belterület | WIND_SPEED_10M | 5 | 8760 | 4.983 | +2.863 | 6.520 | 5 | 60.46 |
| Szeged belterület | WIND_SPEED_10M | 6 | 8760 | 5.272 | +2.826 | 6.873 | 5 | 58.13 |
| Szeged belterület | WIND_SPEED_10M | 7 | 8760 | 5.603 | +2.644 | 7.309 | 5 | 54.97 |

## Reprodukálhatóság és továbblépés

- Eredmények mentése: `docs/multistation_humidity_wind_2025.md` és `data/analysis/humidity_wind_input.csv` (az itt átadott fájl útvonala tetszőlegesen a repóhoz igazítható).
- Az éves eredménytábla a már futtatott `sql/14_multistation_humidity_wind.sql` lekérdezés dokumentációja.
- Következő elemzés: 2025-ös csapadék, elsődlegesen 1–4 napra korlátozva; a 4. nap is előzetes adatminőségi ellenőrzést igényel.
- A csapadék 5–7. napi adatai az Oracle-ben megmaradnak, de az ismert Open-Meteo feldolgozási hibagyanú miatt nem használjuk azokat a GFS meteorológiai teljesítményére vonatkozó végleges értékeléshez.
