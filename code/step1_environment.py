"""
Step 1: Environmental variables per analysis cell.

Rasters are reprojected and aggregated directly to the EEA grid cells with
gdalwarp (mean; for elevation/depth also min and max).

Land cells:
  * WorldClim 2.1 bioclimate (2.5 arc minutes)
  * WorldClim 2.1 elevation (30 arc seconds) -> mean and range (max - min)
  * EarthEnv consensus land cover (1 km) -> % cover per class

Marine cells (Bio-ORACLE v3, 0.05 degrees, downloaded on first use):
  * depth (mean and range), sea surface and bottom temperature, surface and
    bottom salinity, bottom oxygen, chlorophyll, sea ice, current speed
  * share of land in the cell (coastal cells)

Output:
  env/env_{realm}_{km}km.parquet   one row per cell
"""

import os
import subprocess
import sys
import urllib.request
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from config import *


# The GDAL tools are in the conda environment
LIB = Path(sys.prefix) / "Library"
GDAL_BIN = LIB / "bin"

GDAL_ENV = {
    **os.environ,
    "GDAL_DATA": str(LIB / "share" / "gdal"),
    "PROJ_LIB": str(LIB / "share" / "proj"),
}


# ============================================================
# FUNCTION: DOWNLOADS
# ============================================================

def download(url, dest):

    if dest.exists():
        return dest

    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"  downloading {url} ...")

    tmp = dest.with_suffix(dest.suffix + ".part")
    urllib.request.urlretrieve(url, tmp)
    tmp.replace(dest)

    return dest


def land_sources():

    for path, url in WORLDCLIM_URLS.items():
        download(url, path)

    for cls in LANDCOVER:
        download(LANDCOVER_URL.format(cls), ENV_RAW / f"consensus_full_class_{cls}.tif")


def bio_oracle(name):

    """Bio-ORACLE layer for Europe as an ESRI ASCII grid (float values)."""

    dataset, var, time = BIO_ORACLE[name]
    lon0, lat0, lon1, lat1 = EUROPE_LONLAT

    q = f"{var}[({time})][({lat1}):1:({lat0})][({lon0}):1:({lon1})]"
    url = f"{BIO_ORACLE_ERDDAP}/{dataset}.esriAscii?" + urllib.request.quote(q, safe="():,")

    return download(url, ENV_RAW / "biooracle" / f"{dataset}__{var}.asc")


# ============================================================
# FUNCTION: RASTER -> CELLS
# ============================================================

def warp_to_cells(src, km, cells, resampling="average", s_srs=None):

    """Mean (or other statistic) of the raster in each cell, as an array aligned with cells."""

    size = km * 1000

    x0 = cells["cx"].min() - size / 2
    y0 = cells["cy"].min() - size / 2
    x1 = cells["cx"].max() + size / 2
    y1 = cells["cy"].max() + size / 2

    tmp = ENV / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)

    tif = tmp / "warp.tif"
    xyz = tmp / "warp.xyz"

    subprocess.run([
        str(GDAL_BIN / "gdalwarp.exe"), "-overwrite", "-q",
        *(["-s_srs", s_srs] if s_srs else []),
        "-t_srs", CRS,
        "-te", str(x0), str(y0), str(x1), str(y1),
        "-tr", str(size), str(size),
        "-r", resampling,
        "-ot", "Float32", "-dstnodata", "-9999",
        "-wo", "NUM_THREADS=ALL_CPUS", "-multi",
        str(src), str(tif),
    ], check=True, env=GDAL_ENV)

    subprocess.run([
        str(GDAL_BIN / "gdal_translate.exe"), "-q", "-of", "XYZ", str(tif), str(xyz),
    ], check=True, env=GDAL_ENV)

    v = pd.read_csv(xyz, sep=r"\s+", header=None, names=["x", "y", "value"])
    v["value"] = v["value"].where(v["value"] > -9999)

    v.index = [
        f"{km}kmE{int((x - size / 2) // size)}N{int((y - size / 2) // size)}"
        for x, y in zip(v["x"], v["y"])
    ]

    return v["value"].reindex(cells["cell_code"]).values


# ============================================================
# FUNCTION: ENVIRONMENT PER REALM
# ============================================================

def land_env(km, cells):

    env = pd.DataFrame({"cell_code": cells["cell_code"]})

    for b in WORLDCLIM_BIO:
        src = f"/vsizip/{WORLDCLIM_BIO_ZIP.as_posix()}/wc2.1_2.5m_bio_{b}.tif"
        env[f"bio{b}"] = warp_to_cells(src, km, cells)
    print(f"  land {km} km: climate")

    src = f"/vsizip/{WORLDCLIM_ELEV_ZIP.as_posix()}/wc2.1_30s_elev.tif"
    env["elev_mean"] = warp_to_cells(src, km, cells)
    env["elev_range"] = warp_to_cells(src, km, cells, "max") \
        - warp_to_cells(src, km, cells, "min")
    print(f"  land {km} km: elevation")

    for cls, name in LANDCOVER.items():
        env[name] = warp_to_cells(ENV_RAW / f"consensus_full_class_{cls}.tif", km, cells)
    print(f"  land {km} km: land cover")

    return env


def marine_env(km, cells):

    env = pd.DataFrame({"cell_code": cells["cell_code"]})

    def layer(name, resampling="average"):
        return warp_to_cells(bio_oracle(name), km, cells, resampling, s_srs="EPSG:4326")

    env["depth_mean"] = layer("depth_mean")
    env["depth_range"] = layer("depth_max", "max") - layer("depth_min", "min")

    for name in BIO_ORACLE:
        if not name.startswith("depth"):
            env[name] = layer(name)

    # Sea ice is missing (not zero) where there is never ice
    env["ice_mean"] = env["ice_mean"].fillna(0)

    env["land_share"] = cells["land_share"].values

    print(f"  marine {km} km: Bio-ORACLE")

    return env


def fill_nearest(env, cells, km, max_cells=2):

    """
    Coastal cells can lack raster values (e.g. a fjord cell with no
    Bio-ORACLE sea pixels, or a small island without WorldClim land pixels).
    Missing values are filled from the nearest cell with a value, if it lies
    within max_cells cell widths; otherwise they stay missing.
    """

    from scipy.spatial import cKDTree

    xy = cells[["cx", "cy"]].values

    for col in env.columns.drop("cell_code"):

        miss = env[col].isna().values
        if not miss.any() or miss.all():
            continue

        tree = cKDTree(xy[~miss])
        dist, i = tree.query(xy[miss], distance_upper_bound=max_cells * km * 1000 + 1)

        ok = np.isfinite(dist)
        vals = env.loc[~miss, col].values
        fill = np.full(miss.sum(), np.nan)
        fill[ok] = vals[i[ok]]

        env.loc[miss, col] = fill

    return env


# ============================================================
# MAIN
# ============================================================

def main():

    ENV.mkdir(parents=True, exist_ok=True)

    if "land" in REALMS:
        land_sources()

    for realm in REALMS:

        for km in CELL_SIZES_KM:

            f = GIS / f"cells_{realm}_{km}km.gpkg"
            if not f.exists():
                continue

            cells = gpd.read_file(f)

            env = land_env(km, cells) if realm == "land" else marine_env(km, cells)
            env = fill_nearest(env, cells, km)

            env.to_parquet(ENV / f"env_{realm}_{km}km.parquet", index=False)

            print(f"{realm} {km} km: {len(env)} cells, "
                  f"{env.drop(columns='cell_code').isna().any(axis=1).sum()} with missing values")


if __name__ == "__main__":
    main()
