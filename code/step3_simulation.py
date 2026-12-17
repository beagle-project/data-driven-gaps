"""
Step 3 (analysis E): Simulation test of the metrics, per group.

In a sample of well-surveyed reference cells (at the realm's main cell
size), the data are artificially degraded, and we test whether completeness
(B) and the share of benchmark species found (C) pick this up:

  * thinning: only a fraction of sampling events (and
    incidental records) is kept
  * narrow recording: only the SIM_NARROW_N_SPECIES most
    frequent species are kept

The benchmark species are held fixed (from the main analysis), since they
come from the neighbouring cells and not from the cell itself.

Output:
  tables/E_simulation.csv           one row per group x cell x scenario x replicate
  tables/E_simulation_summary.csv   medians and class distribution
"""

import zlib
from concurrent.futures import ProcessPoolExecutor

import geopandas as gpd
import numpy as np
import pandas as pd

from config import *
from gap_lib import Data, classify, completeness_df, init_worker


def evaluate(ds, cell, bench, p):

    ds = ds.copy()
    ds["ll"] = ds.groupby("event_id")["specieskey"].transform("nunique")

    b = completeness_df(ds, p["l_min"], p["min_t"])

    row = pd.DataFrame({
        "n_records": [len(ds)],
        "n_list_events": [b["n_list_events"].get(cell, 0)],
        "completeness": [b["completeness"].get(cell, np.nan)],
        "bench_found": [len(bench & set(ds["specieskey"])) / len(bench)],
    }, index=[cell])

    row["class"] = classify(row, p["min_t"], p["high"])

    return row.iloc[0].to_dict()


def simulate_group(group, rng):

    realm = GROUP_DEFS[group]["realm"]
    km = MAIN_KM[realm]
    p = params_for(group)

    gpkg = GIS / f"gap_{realm}_{km}km.gpkg"
    res = gpd.read_file(gpkg, layer=group, ignore_geometry=True)

    bench = pd.read_parquet(DATA / f"bench_{group}_{km}km.parquet") \
        .groupby("cell")["specieskey"].agg(set)

    refs = np.sort(res.loc[res["is_ref"] & (res["n_bench"] > 0), "cell_code"].values)

    if len(refs) == 0:
        print(f"{group}: no reference cells with benchmark species, skipped")
        return []

    sample = rng.choice(refs, size=min(SIM_N_CELLS, len(refs)), replace=False)

    cells = gpd.read_file(GIS / f"cells_{realm}_{km}km.gpkg", ignore_geometry=True)
    data = Data(group, km, cells)

    # Sorted, so the random draws do not depend on the row order of the data
    occ = data.records(sample, PERIOD_MAIN)
    occ = occ.sort_values(["cell", "event_id", "specieskey", "datasetkey", "year"],
                          kind="stable", na_position="last")
    data.close()

    print(f"{group}: {len(sample)} cells")

    rows = []

    for cell, d in occ.groupby("cell"):

        b = bench[cell]
        events = np.sort(d["event_id"].dropna().unique())
        incidental = d[d["event_id"].isna()]

        for f in SIM_FRACTIONS:

            for rep in range(SIM_REPS if f < 1 else 1):

                n_keep = max(1, int(round(f * len(events))))
                keep = rng.choice(events, size=n_keep, replace=False)

                ds = pd.concat([
                    d[d["event_id"].isin(keep)],
                    incidental.sample(frac=f, random_state=int(rng.integers(1e9))),
                ])

                rows.append({
                    "group": group, "cell": cell, "scenario": "thinning",
                    "data_fraction": f, "replicate": rep,
                    **evaluate(ds, cell, b, p),
                })

        top = d["specieskey"].value_counts().sort_index() \
            .sort_values(ascending=False, kind="stable").index[:SIM_NARROW_N_SPECIES]

        rows.append({
            "group": group, "cell": cell,
            "scenario": f"narrow ({SIM_NARROW_N_SPECIES} most frequent species)",
            "data_fraction": 1.0, "replicate": 0,
            **evaluate(d[d["specieskey"].isin(top)], cell, b, p),
        })

    return rows


def group_job(group):

    # One generator per group, so adding or removing a group does not
    # change the results of the others
    rng = np.random.default_rng([SEED, zlib.crc32(group.encode())])

    return simulate_group(group, rng)


def main():

    # The groups run in parallel; results are combined in the fixed group order
    with ProcessPoolExecutor(max_workers=GROUP_WORKERS, max_tasks_per_child=1,
                             initializer=init_worker, initargs=(GROUP_WORKERS,)) as ex:
        results = list(ex.map(group_job, GROUPS))

    sim = pd.DataFrame([row for rows in results for row in rows])
    sim.to_csv(TABLES / "E_simulation.csv", index=False, encoding="utf-8-sig")

    summary = sim.groupby(["group", "scenario", "data_fraction"]).agg(
        n=("cell", "size"),
        median_completeness=("completeness", "median"),
        share_with_completeness=("completeness", lambda s: s.notna().mean()),
        median_bench_found=("bench_found", "median"),
        share_well_surveyed=("class", lambda s: (s == "Well surveyed").mean()),
        share_saturated_lists=("class", lambda s: (s == "Saturated lists, species missing").mean()),
        share_gaps=("class", lambda s: s.isin(GAP_CLASSES).mean()),
    ).round(3).reset_index()

    summary.to_csv(TABLES / "E_simulation_summary.csv", index=False, encoding="utf-8-sig")

    print(summary.to_string())


if __name__ == "__main__":
    main()
