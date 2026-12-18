# env/

Environmental variables per analysis cell, and the raw data they come from. **The `env_*.parquet` files are in the repository** (about 15 MB in all). The downloaded raw data (`raw/`) and the scratch folder (`tmp/`) are not: the folder's `.gitignore` leaves them out.

## Contents

| Path | In the repository | Comes from | Contents |
|---|---|---|---|
| `env_land_{km}km.parquet` | Yes | Step 1 (`step1_environment.py`). Read by step 2 | One row per land cell (`cell_code`). Columns: WorldClim 2.1 bioclimate variables (`bio*`); elevation mean and range (`elev_mean`, `elev_range`); and % cover of each EarthEnv consensus land-cover class. |
| `env_marine_{km}km.parquet` | Yes | Step 1. Read by step 2 | One row per marine cell. Columns: Bio-ORACLE v3 depth (mean and range), surface and bottom temperature, salinity, bottom oxygen, chlorophyll, sea ice and current speed; plus `land_share` for coastal cells. |
| `raw/` | No | Steps 0 and 1 (see below) | Raw rasters and layers (several GB). Only needed to re-run step 0 or 1. Set `GAP_ENV_RAW` to keep them somewhere else, for example to share them between copies of the repository. |
| `tmp/warp.tif`, `tmp/warp.xyz` | No | Step 1 | Scratch files from `gdalwarp` / `gdal_translate`, overwritten for every layer. Safe to delete. |

`{km}` is 10 or 50 (`CELL_SIZES_KM` in `code/config.py`). Missing values in coastal cells are filled from the nearest cell within two cell widths (`fill_nearest`).

The `env_*` files are read by `step2_analyses.py` for the environmental neighbourhood (analysis C) and the environmental strata (analysis G).

## Step 1 is optional

Because the `env_*.parquet` files are in the repository, steps 2–4 (`--steps 2 3 4`) can be run without step 1. Run step 1 only to rebuild the variables from the raw data. It overwrites the `env_*.parquet` files, and `git status` then shows whether they changed.

## What step 1 needs

- The analysis cells in `gis/cells_{realm}_{km}km.gpkg` (step 0 output).
- The raw data in `raw/`. Files already there are reused; missing ones are downloaded, except the land cover:

  | File in `raw/` | Source | Size |
  |---|---|---|
  | `wc2.1_2.5m_bio.zip` | WorldClim 2.1, downloaded by step 1 | 658 MB |
  | `wc2.1_30s_elev.zip` | WorldClim 2.1, downloaded by step 1 | 338 MB |
  | `consensus_full_class_{1,3,4,5,6,7,8,9,12}.tif` | EarthEnv consensus land cover (without DISCover). **Download by hand** (see below) | |
  | `biooracle/*.asc` | Bio-ORACLE v3 ERDDAP server, downloaded by step 1 | |
  | `marineregions_*_europe.gpkg` | Marine Regions, cached by step 0 (not used by step 1) | |

- The GDAL command-line tools (`gdalwarp`, `gdal_translate`) from the conda environment in `code/environment.yml`.

**EarthEnv land cover:** the EarthEnv server now asks for a browser check, so scripted downloads fail and step 1 stops with `HTTP Error 403: Forbidden`. Open each file's URL (`LANDCOVER_URL` in `code/config.py`, with the class number filled in) in a browser and save it in `raw/` under the same name. Step 1 then reuses the files.

URLs for all sources are in `code/config.py` (`WORLDCLIM_URLS`, `LANDCOVER_URL`, `BIO_ORACLE_ERDDAP`). Check each data source's licence before publishing derived results.
