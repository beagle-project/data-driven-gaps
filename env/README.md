# env/

Environmental variables per analysis cell, and the raw data they come from. **The contents are not in the repository**; only this README and the folder's `.gitignore` are tracked. Everything here is rebuilt by step 1 from public data.

## Contents

| Path | Comes from | Contents |
|---|---|---|
| `env_land_{km}km.parquet` | Rebuilt by step 1 (`step1_environment.py`) | One row per land cell (`cell_code`). Columns: WorldClim 2.1 bioclimate variables (`bio*`); elevation mean and range (`elev_mean`, `elev_range`); and % cover of each EarthEnv consensus land-cover class. |
| `env_marine_{km}km.parquet` | Rebuilt by step 1 | One row per marine cell. Columns: Bio-ORACLE v3 depth (mean and range), surface and bottom temperature, salinity, bottom oxygen, chlorophyll, sea ice and current speed; plus `land_share` for coastal cells. |
| `raw/` | Downloaded by steps 0 and 1 on first use, then reused | Raw rasters and layers (several GB): WorldClim 2.1 bioclimate (2.5 arc minutes) and elevation (30 arc seconds), EarthEnv consensus land cover (1 km), Bio-ORACLE v3 layers, and the Marine Regions EEZ and IHO layers (cached by step 0). Set `GAP_ENV_RAW` to keep them somewhere else, for example to share them between copies of the repository. |
| `tmp/warp.tif`, `tmp/warp.xyz` | Step 1 | Scratch files from `gdalwarp` / `gdal_translate`, overwritten for every layer. Safe to delete. |

`{km}` is 10 or 50 (`CELL_SIZES_KM` in `code/config.py`). Missing values in coastal cells are filled from the nearest cell within two cell widths (`fill_nearest`).

The `env_*` files are read by `step2_analyses.py` for the environmental neighbourhood (analysis C) and the environmental strata (analysis G).

## What step 1 needs

- The analysis cells in `gis/cells_{realm}_{km}km.gpkg` (step 0 output).
- Internet access on first use, for the downloads (URLs in `code/config.py`: `WORLDCLIM_URLS`, `LANDCOVER_URL`, `BIO_ORACLE_ERDDAP`).
- The GDAL command-line tools (`gdalwarp`, `gdal_translate`) from the conda environment in `code/environment.yml`.

Check each data source's licence before publishing derived results.
