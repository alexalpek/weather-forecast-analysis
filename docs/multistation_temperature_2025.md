# Hőmérséklet-előrejelzések összehasonlítása – öt állomás (2025)

## Adatforrás és módszer

- GFS Previous Runs, 1–7 napos időtáv; HungaroMet 2025-ös órás mérések.
- 5 állomás × 7 előrejelzési nap = 35 eredménysor; állomásonként 8760 érvényes mérési időpont, Debrecenben 8752.
- MAE, BIAS, RMSE: °C; találati arány: |előrejelzés − mérés| ≤ 2 °C.
- Az adatok a projekt Oracle SQL-lekérdezésének felhasználó által közölt eredményei; nem újraszámolt nyers előrejelzések.

## Főbb eredmények

| Állomás | 1 nap MAE | 7 nap MAE | MAE növekedése | BIAS 1 nap | BIAS 7 nap | ±2 °C 1 nap | ±2 °C 7 nap |
|---|---:|---:|---:|---:|---:|---:|---:|
| Budapest belterület | 1.427 | 2.710 | 89.9% | +0.564 | +0.831 | 74.53% | 46.18% |
| Sopron Kuruc-domb | 1.475 | 2.699 | 83.0% | +0.350 | +0.552 | 74.54% | 46.37% |
| Szeged belterület | 1.636 | 2.811 | 71.8% | -0.071 | +0.226 | 68.13% | 45.16% |
| Debrecen repülőtér | 1.681 | 2.862 | 70.3% | +0.598 | +0.889 | 67.84% | 45.29% |
| Miskolc Diósgyőr | 1.737 | 2.906 | 67.3% | +0.448 | +0.650 | 65.92% | 43.66% |

- A legkisebb 1 napos MAE Budapesten (1,427 °C), a legnagyobb Miskolcon (1,737 °C).
- A legkisebb 7 napos MAE Sopronban (2,699 °C), a legnagyobb Miskolcon (2,906 °C). Budapest 7 napos MAE-je 2,710 °C, tehát a különbség Sopronhoz képest csak 0,011 °C.
- Mindegyik helyszínen monoton nő az MAE a vizsgált 1–7 nap között.
- A modell Budapesten, Debrecenben, Miskolcon és Sopronban minden időtávon pozitív éves BIAS-t mutat. Szegeden az 1. nap kis negatív BIAS-t ad (−0,071 °C), később kis pozitívat.
- A ±2 °C hibaküszöb 70%-os találati arányát az 1. napon Budapest és Sopron teljesíti. Budapest a 2. napon is 71,10%-ot ér el, Sopron a 2. napon 70,19%-ot.

## Az összes állomásra vonatkozó leíró összesítés

- Az állomások mintaszámával súlyozott 1. napi MAE: 1,591 °C, a 7. napi: 2,798 °C.
- Az állomások mintaszámával súlyozott ±2 °C találati arány az 1. napon 70,19%, a 7. napon 45,33%.
- A súlyozott számok a három tizedesre kerekített, már aggregált MAE-k alapján becsültek; pontos értékekhez közvetlen Oracle-aggregálás szükséges.

## Korlátok

- Az öt állomás célzott földrajzi minta, nem országosan reprezentatív.
- A GFS rácspontjai és a HungaroMet állomásai térben eltérnek, a környezetük is különbözik.
- A 2025-ös órás hibák időben korrelálhatnak; mintaszámuk nem egyenlő a független megfigyelések számával.
- Az állomások eredménykülönbségeinek okára (domborzat, városi hőhatás stb.) nem következtethetünk további kontrollvizsgálat nélkül.

## Teljes éves eredménytábla

| Állomás | Nap | N | MAE (°C) | BIAS (°C) | RMSE (°C) | ±2 °C (%) |
|---|---:|---:|---:|---:|---:|---:|
| Budapest belterület | 1 | 8760 | 1.427 | +0.564 | 1.885 | 74.53 |
| Budapest belterület | 2 | 8760 | 1.564 | +0.605 | 2.055 | 71.10 |
| Budapest belterület | 3 | 8760 | 1.692 | +0.584 | 2.235 | 68.38 |
| Budapest belterület | 4 | 8760 | 1.866 | +0.657 | 2.450 | 63.37 |
| Budapest belterület | 5 | 8760 | 2.092 | +0.751 | 2.706 | 57.89 |
| Budapest belterület | 6 | 8760 | 2.377 | +0.802 | 3.081 | 51.83 |
| Budapest belterület | 7 | 8760 | 2.710 | +0.831 | 3.484 | 46.18 |
| Debrecen repülőtér | 1 | 8752 | 1.681 | +0.598 | 2.182 | 67.84 |
| Debrecen repülőtér | 2 | 8752 | 1.782 | +0.707 | 2.316 | 64.89 |
| Debrecen repülőtér | 3 | 8752 | 1.938 | +0.666 | 2.539 | 61.33 |
| Debrecen repülőtér | 4 | 8752 | 2.059 | +0.738 | 2.684 | 58.78 |
| Debrecen repülőtér | 5 | 8752 | 2.345 | +0.782 | 3.044 | 52.73 |
| Debrecen repülőtér | 6 | 8752 | 2.614 | +0.890 | 3.392 | 48.09 |
| Debrecen repülőtér | 7 | 8752 | 2.862 | +0.889 | 3.699 | 45.29 |
| Miskolc Diósgyőr | 1 | 8760 | 1.737 | +0.448 | 2.236 | 65.92 |
| Miskolc Diósgyőr | 2 | 8760 | 1.839 | +0.521 | 2.373 | 63.53 |
| Miskolc Diósgyőr | 3 | 8760 | 2.010 | +0.445 | 2.604 | 59.45 |
| Miskolc Diósgyőr | 4 | 8760 | 2.131 | +0.505 | 2.750 | 56.55 |
| Miskolc Diósgyőr | 5 | 8760 | 2.341 | +0.622 | 3.008 | 52.25 |
| Miskolc Diósgyőr | 6 | 8760 | 2.586 | +0.673 | 3.344 | 48.11 |
| Miskolc Diósgyőr | 7 | 8760 | 2.906 | +0.650 | 3.727 | 43.66 |
| Sopron Kuruc-domb | 1 | 8760 | 1.475 | +0.350 | 1.995 | 74.54 |
| Sopron Kuruc-domb | 2 | 8760 | 1.624 | +0.406 | 2.183 | 70.19 |
| Sopron Kuruc-domb | 3 | 8760 | 1.775 | +0.370 | 2.389 | 66.59 |
| Sopron Kuruc-domb | 4 | 8760 | 1.940 | +0.414 | 2.545 | 61.26 |
| Sopron Kuruc-domb | 5 | 8760 | 2.143 | +0.509 | 2.790 | 56.13 |
| Sopron Kuruc-domb | 6 | 8760 | 2.420 | +0.541 | 3.143 | 51.04 |
| Sopron Kuruc-domb | 7 | 8760 | 2.699 | +0.552 | 3.459 | 46.37 |
| Szeged belterület | 1 | 8760 | 1.636 | -0.071 | 2.126 | 68.13 |
| Szeged belterület | 2 | 8760 | 1.752 | +0.049 | 2.284 | 65.82 |
| Szeged belterület | 3 | 8760 | 1.925 | +0.026 | 2.536 | 61.82 |
| Szeged belterület | 4 | 8760 | 2.053 | +0.049 | 2.663 | 59.06 |
| Szeged belterület | 5 | 8760 | 2.221 | +0.116 | 2.880 | 55.35 |
| Szeged belterület | 6 | 8760 | 2.499 | +0.153 | 3.249 | 49.37 |
| Szeged belterület | 7 | 8760 | 2.811 | +0.226 | 3.646 | 45.16 |

## Reprodukálhatóság

A csatolt `temperature_input.csv` a felhasználó által bemásolt Oracle-eredményeket tartalmazza. Az SQL forrása a projekt korábban létrehozott ötállomásos hőmérsékleti lekérdezése. Az alábbi `14_multistation_humidity_wind.sql` új, következő lépésként végrehajtandó lekérdezés.
