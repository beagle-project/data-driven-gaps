# env/

Environmental variables per analysis cell, written by `step1_environment.py`. **The contents are not in the repository.** They are rebuilt from public raster data. Only this README and the folder's `.gitignore` are tracked.

## What a run writes here

| Path | Contents |
|---|---|
| `env_land_{km}km.parquet` | One row per land cell (`cell_code`). Columns: WorldClim 2.1 bioclimate variables (`bio*`); elevation mean and range (`elev_mean`, `elev_range`); and % cover of each EarthEnv consensus land-cover class. |
| `env_marine_{km}km.parquet` | One row per marine cell. Columns: Bio-ORACLE v3 depth (mean and range), surface and bottom temperature, salinity, bottom oxygen, chlorophyll, sea ice and current speed; plus `land_share` for coastal cells. |
| `tmp/warp.tif`, `tmp/warp.xyz` | Scratch files from `gdalwarp` / `gdal_translate`, overwritten for every layer. Safe to delete. |

`{km}` is 10 or 50 (`CELL_SIZES_KM` in `code/config.py`). Missing values in coastal cells are filled from the nearest cell within two cell widths (`fill_nearest`).

These files are read by `step2_analyses.py` for the environmental neighbourhood (analysis C) and the environmental strata (analysis G).

## Inputs needed to rebuild it

- **Analysis cells** in `gis/cells_{realm}_{km}km.gpkg`, from step 0.
- **Raw rasters** in `ENV_RAW` (`code/config.py`, outside the repository). Step 1 downloads them on first use and reuses them afterwards:
  - WorldClim 2.1: bioclimate at 2.5 arc minutes and elevation at 30 arc seconds (`WORLDCLIM_URLS`)
  - EarthEnv consensus land cover at 1 km (`LANDCOVER_URL`)
  - Bio-ORACLE v3 layers via ERDDAP (`BIO_ORACLE_ERDDAP`)
- Step 0 also caches the Marine Regions EEZ and IHO layers in `ENV_RAW`.
- **GDAL command-line tools** (`gdalwarp`, `gdal_translate`) from the conda environment in `code/environment.yml`.

Check each data source's licence before publishing derived results.
