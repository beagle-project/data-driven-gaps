# gis/

GeoPackages with the analysis grid and the gap-analysis results per cell, all in the EEA reference grid (EPSG:3035). **The contents are not in the repository**; only this README and the folder's `.gitignore` are tracked. They are large (about 780 MB for the full run; `gap_land_10km.gpkg` alone is over 600 MB, more than GitHub's 100 MB file limit).

## Contents

| Path | Comes from | Contents |
|---|---|---|
| `cells_land_{km}km.gpkg` | **Step 0 output, needed by steps 1–4.** Not distributed yet (see the main README, section 7). | Land and freshwater analysis cells in the region's countries (at least `MIN_LAND_SHARE` land, and at least `MIN_REGION_SHARE` of that land in the region). Fields: `cell_code`, `cx`, `cy`, `land_share`, `region_share`, `country`. |
| `cells_marine_{km}km.gpkg` | **Step 0 output, needed by steps 1–4.** | Marine cells in the region's EEZs (at least `MIN_EEZ_SHARE`). Fields: `cell_code`, `cx`, `cy`, `eez_share`, `country`, `land_share`, `basin` (IHO sea basin). |
| `gap_{realm}_{km}km.gpkg` | Rebuilt by step 2 (`step2_analyses.py`) | **One layer per taxonomic group**, with all metrics per cell: A data volume, B completeness on lists, C share of benchmark species found, and the resulting classes K (`class`) and L (`class_l`). At the realm's main cell size (`MAIN_KM`: 10 km on land, 50 km at sea), the layers also hold D atlas comparison, F time periods and G environmental strata. |

`{km}` is 10 or 50, and `{realm}` is `land` or `marine`.

Notes:

- The `country` field of the cells is where all per-country results come from: step 0 assigns each cell to the country with the largest area in it.
- Step 0 **reuses** existing `cells_*.gpkg` files. Delete them to rebuild the grid after changing the countries or the cell parameters in `code/config.py`.
- Step 2 replaces each `gap_*.gpkg` when it runs. Steps 3 (simulation) and 4 (maps) read from them.

## How the cells are made

Step 0 builds them from the Natural Earth countries (`reference/`) and the Marine Regions EEZ and IHO sea areas (downloaded by step 0 to `env/raw/`).
