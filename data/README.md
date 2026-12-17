# data/

Working data written by the pipeline. **The contents are not in the repository.** They are large (about 15 GB for the full run) and are rebuilt from the inputs listed below. Only this README and the folder's `.gitignore` are tracked.

## What a run writes here

| Path | Written by | Contents |
|---|---|---|
| `occ/grp={group}/{country}.parquet` | `step0_prepare.py` | Filtered GBIF records for one taxonomic group from one country file. Columns: `specieskey`, `datasetkey`, `countrycode`, `year`, `cell_10km`, `cell_50km`, `event_id` (dataset × date × 1 km square; empty if the record has no usable date) and `ll` (list length: number of species of the group in the event). |
| `bench_{group}_{km}km.parquet` | `step2_analyses.py` | Benchmark species per cell: one row per (`cell`, `specieskey`) pair, from analysis C. Read by `step3_simulation.py`. |

Notes:

- `step0_prepare.py` **deletes and rebuilds `occ/`** every time it runs.
- There is one `grp=` folder per group in `GROUP_DEFS` (`code/config.py`). A group can have fewer files than there are countries if a country file has no records for it.
- In the full run (47 countries, 25 groups), `occ/` is about 14.6 GB. Birds (6.1 GB) and vascular plants (3.7 GB) make up most of it.

## Inputs needed to rebuild it

`step0_prepare.py` reads these from outside the repository (paths are set in `code/config.py`):

| Input | Setting in `config.py` | Source |
|---|---|---|
| Cleaned GBIF occurrences, one parquet per country | `OCC_DIR` | GBIF downloads per country (September 2026), converted to parquet with projected coordinates (`x_3035`, `y_3035`) by a separate cleaning script that is not in this repository |
| Species habitat flags (`is_marine`, `is_freshwater`, `is_terrestrial`) | `TRAITS` | `taxon_traits.parquet`, built separately and not in this repository. **Step 0 fails without it.** |

To rebuild: point those paths at your copies, then run step 0 (and then step 2 for the `bench_*` files) via `code/run_gap.py`.
