# data/

Working data for the analysis. **The contents are not in the repository**; only this README and the folder's `.gitignore` are tracked.

## Contents

| Path | Comes from | Contents |
|---|---|---|
| `occ/grp={group}/{country}.parquet` | **Step 0 output, needed by steps 1–4.** Not distributed yet (see the main README, section 7). | Filtered GBIF records for one taxonomic group from one country file. Columns: `specieskey`, `datasetkey`, `countrycode`, `year`, `cell_10km`, `cell_50km`, `event_id` (dataset × date × 1 km square; empty if the record has no usable date) and `ll` (list length: number of species of the group in the event). |
| `bench_{group}_{km}km.parquet` | Rebuilt by step 2 (`step2_analyses.py`) | Benchmark species per cell: one row per (`cell`, `specieskey`) pair, from analysis C. Read by step 3. |

Notes:

- There is one `grp=` folder per group in `GROUP_DEFS` (`code/config.py`). A group can have fewer files than there are countries if a country file has no records for it.
- In the full run (47 countries, 25 groups), `occ/` is about 14.6 GB. Birds (6.1 GB) and vascular plants (3.7 GB) make up most of it.
- **Step 0 deletes and rebuilds `occ/`** every time it runs. Do not run step 0 unless you have the GBIF inputs.

## How `occ/` is made

Step 0 (`step0_prepare.py`) reads two inputs that are not in this repository:

| Input | Setting |
|---|---|
| Cleaned GBIF occurrences, one parquet per country (GBIF downloads per country, September 2026, converted to parquet with projected coordinates `x_3035`, `y_3035` by a separate cleaning script) | `OCC_DIR` in `code/config.py`, or `GAP_OCC_DIR` |
| Species habitat flags (`is_marine`, `is_freshwater`, `is_terrestrial`), `taxon_traits.parquet`, built separately. **Step 0 fails without it.** | `TRAITS` in `code/config.py`, or `GAP_TRAITS` |
