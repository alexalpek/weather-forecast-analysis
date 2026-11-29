# Weather Forecast Analysis

Egyetemi projekt a meteorológiai előrejelzések pontosságának vizsgálatára historikus adatok alapján.

A projekt a **2025-ös év** órás GFS-előrejelzéseit (Open-Meteo Previous Runs API) hasonlítja össze öt magyarországi **HungaroMet mérőállomás** mért adataival. A vizsgált változók: hőmérséklet, relatív páratartalom, szélsebesség és csapadék. Az elemzés az **1–7 napos előrejelzési időtávokra** terjed ki; csapadéknál az elsődleges értékelés az **1–4. napra** korlátozódik az archivált adatokkal kapcsolatos bizonytalanság miatt.

## Technológiák

- Python – adatletöltés, feldolgozás, importálás és elemzés
- Oracle Database – relációs adattárolás és SQL-alapú elemzés
- MongoDB – dokumentumorientált adattárolás és aggregációk
- Docker Compose – helyi adatbázis-környezet

## Projektstruktúra

```text
data/
  raw/                 # Letöltött forrásadatok
  processed/           # Feldolgozott adatok
docs/                  # Eredmények, megjegyzések, összesítések
sql/                   # Oracle séma, ellenőrzések és elemző lekérdezések
src/
  download/            # Adatok letöltése és validálása
  processing/          # Adattisztítás, átalakítás
  database/            # Oracle séma és adatimport
  mongodb/             # MongoDB gyűjtemények, import és lekérdezések
  analysis/            # Előrejelzési hibák elemzése
  config.py            # Közös konfiguráció
  station_catalog.py   # Mérőállomások adatai
notebooks/             # Kísérleti elemzések
```

## Helyi futtatás

**Előfeltételek:** Python, Docker és Docker Compose.

1. Hozz létre egy virtuális Python-környezetet, és telepítsd a függőségeket:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Másold az `.env.example` fájlt `.env` néven, majd állítsd be a helyi adatbázisokhoz szükséges hitelesítési adatokat. Az `.env` jelszavakat tartalmazhat, **ne töltsd fel GitHubra**.

3. Indítsd el az adatbázisokat:

   ```powershell
   docker compose up -d
   ```

4. A feldolgozás menete: **adatletöltés → tisztítás → Oracle séma és betöltés → SQL-elemzések**. A kapcsolódó Python-fájlok a `src/download`, `src/processing` és `src/database` mappákban, az SQL-ek számozott sorrendben az `sql/` mappában találhatók. A beolvasáshoz szükséges CSV-/ZIP-adatok a `data/` könyvtárba kerülnek.

5. A feldolgozott CSV-k MongoDB-be történő betöltése:

   ```powershell
   python -m src.mongodb.create_collections
   python -m src.mongodb.import_csv
   ```

   A MongoDB-lekérdezések a `src/mongodb/mongodb_queries.js` fájlban találhatók.

## Elemzés

A mérési és előrejelzési értékek azonos állomásra, meteorológiai változóra és UTC-időpontra vannak párosítva. A kiértékelés többek között **MAE**, **RMSE**, **bias** és hibahatáron belüli arány mutatókat használ; csapadékelőfordulás esetén **POD**, **FAR** és **CSI** értékeket is.

Az elkészült statisztikák és az adatminőségi megjegyzések a `docs/` könyvtárban találhatók. A vizsgálat egy konkrét modellre, időszakra és öt mérőállomásra vonatkozik; az eredmények nem általánosíthatók minden időjárás-előrejelző szolgáltatóra.

## Utóirat

A projekt elkészítése több hetet vett igénybe, ezért néha felváltva angolt és magyart is használtam a dokumentálásra. Ezt utólag nem terveztem kijavítani, ez egy iskolai projekt.
