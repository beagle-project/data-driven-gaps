# gis/

GeoPackages with the analysis grid and the gap-analysis results per cell. All are in the EEA reference grid (EPSG:3035). **The contents are not in the repository.** They are large (about 780 MB for the full run; `gap_land_10km.gpkg` alone is over 600 MB, more than GitHub's 100 MB file limit) and are rebuilt by the pipeline. Only this README and the folder's `.gitignore` are tracked.

## What a run writes here

| Path | Written by | Contents |
|---|---|---|
| `cells_land_{km}km.gpkg` | `step0_prepare.py` | Land and freshwater analysis cells in the region's countries (at least `MIN_LAND_SHARE` land, and at least `MIN_REGION_SHARE` of that land in the region). Fields: `cell_code`, `cx`, `cy`, `land_share`, `region_share`, `country`. |
| `cells_marine_{km}km.gpkg` | `step0_prepare.py` | Marine cells in the region's EEZs (at least `MIN_EEZ_SHARE`). Fields: `cell_code`, `cx`, `cy`, `eez_share`, `country`, `land_share`, `basin` (IHO sea basin). |
| `gap_{realm}_{km}km.gpkg` | `step2_analyses.py` | **One layer per taxonomic group**, with all metrics per cell: A raw effort, B completeness on lists, C share of benchmark species found, and the resulting class. At the realm's main cell size (`MAIN_KM`: 10 km on land, 50 km at sea), the layers also hold D atlas comparison, F time periods and G environmental strata. |

`{km}` is 10 or 50, and `{realm}` is `land` or `marine`.

Notes:

- Step 0 **reuses** existing `cells_*.gpkg` files. Delete them to rebuild the grid after changing the countries or the cell parameters in `code/config.py`.
- Step 2 replaces each `gap_*.gpkg` when it runs.
- Steps 3 (simulation) and 4 (maps) read from these files.

## Inputs needed to rebuild it

- Natural Earth 1:50m admin-0 countries (`NE_COUNTRIES` in `code/config.py`)
- Marine Regions EEZ and IHO sea areas (downloaded by step 0 and cached in `ENV_RAW`)
- For the `gap_*` files: the outputs of steps 0 and 1 (`data/occ/`, `env/`)
