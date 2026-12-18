"""
Step 2: Gap analyses per cell and group.

For each realm (land/marine), cell size (10 and 50 km) and group:
  A  data volume
  B  completeness on lists
  C  share of benchmark species found (environmental neighbourhood among
     reference cells; at sea within the same sea basin)
  classification K (B and C) and L (C only)

Only at the realm's main cell size (MAIN_KM):
  D  comparison with atlas surveys (groups in ATLAS_DATASETS)
  F  time periods
  G  environmental strata and representativeness
  sensitivity analysis (ROBUSTNESS in config.py)

The groups (per cell size) are analysed in parallel processes
(GROUP_WORKERS in config.py).

Output:
  gis/gap_{realm}_{km}km.gpkg        one layer per group with all metrics
  data/bench_{group}_{km}km.parquet  benchmark species per cell (for step 3)
  tables/*.csv                       summaries
"""

import time
from concurrent.futures import ProcessPoolExecutor, as_completed

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from config import *
from gap_lib import *


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def class_table(res, group, km, name="main", col="class", classes=CLASSES):

    t = pd.crosstab(res["country"], res[col], dropna=False)
    t = t.reindex(columns=classes, fill_value=0)
    t.loc["All"] = t.sum()

    t = t.reset_index()
    t.insert(0, "group", group)
    t.insert(1, "realm", GROUP_DEFS[group]["realm"])
    t.insert(2, "km", km)
    t.insert(3, "run", name)

    return t


def save_bench(bench, data, group, km):

    b = bench.tocoo()

    pd.DataFrame({
        "cell": data.cells[b.row],
        "specieskey": data.species[b.col],
    }).to_parquet(DATA / f"bench_{group}_{km}km.parquet", index=False)


def partial_spearman(x, y, z):

    """Spearman between x and y, after the rank of z has been regressed out of both."""

    rx, ry, rz = (pd.Series(v).rank().values for v in (x, y, z))

    def resid(a):
        b = np.polyfit(rz, a, 1)
        return a - np.polyval(b, rz)

    return np.corrcoef(resid(rx), resid(ry))[0, 1]


def atlas_correlations(res, group):

    """
    Spearman correlation between C/B and the atlas anchor per country. The
    partial correlation (controlled for number of records) shows whether the
    metric says anything beyond the raw amount of data.
    """

    rows = []

    d = res.dropna(subset=["atlas_common_found"])

    for cc, x in [("All", d)] + list(d.groupby("atlas_country")):

        for metric in ["bench_found", "completeness", "n_records"]:

            y = x.dropna(subset=[metric])

            if len(y) < 10:
                continue

            r, pval = spearmanr(y[metric], y["atlas_common_found"])

            partial = np.nan
            if metric != "n_records":
                partial = partial_spearman(y[metric], y["atlas_common_found"], y["n_records"])

            rows.append({
                "group": group, "country": cc, "metric": metric, "n_cells": len(y),
                "spearman_rho": round(r, 3), "p": pval,
                "partial_rho_given_records": round(partial, 3),
            })

    return pd.DataFrame(rows)


def summary(res, group, km):

    rows = []

    for cc, x in [("All", res)] + list(res.groupby("country")):
        rows.append({
            "group": group, "realm": GROUP_DEFS[group]["realm"], "km": km, "country": cc,
            "n_cells": len(x),
            "n_records": int(x["n_records"].sum()),
            "median_records_per_cell": float(x["n_records"].median()),
            "share_cells_with_data": round((x["n_records"] > 0).mean(), 3),
            "share_with_completeness": round(x["completeness"].notna().mean(), 3),
            "median_completeness": round(x["completeness"].median(), 3),
            "n_reference_cells": int(x["is_ref"].sum()),
            "median_bench_found": round(x["bench_found"].median(), 3),
            "median_neighbours_from_other_country": round(x["neighbour_foreign_share"].median(), 3),
            "share_well_surveyed": round((x["class"] == "Well surveyed").mean(), 3),
            "share_gaps": round(x["class"].isin(GAP_CLASSES).mean(), 3),
        })

    return rows


# ============================================================
# ONE GROUP
# ============================================================

def analyse_group(group, km, cells, scores, tables):

    realm = GROUP_DEFS[group]["realm"]
    main = km == MAIN_KM[realm]

    t0 = time.time()

    data = Data(group, km, cells)

    unit = cells["basin"] if realm == "marine" else cells["country"]
    checklist = data.checklist(unit)

    res, bench = run(data, cells, scores, checklist, group)

    save_bench(bench, data, group, km)

    tables["classes"].append(class_table(res, group, km))
    tables["classes_l"].append(class_table(res, group, km, col="class_l", classes=L_CLASSES))

    if main:

        # F: periods
        res = res.join(periods(data, res, bench, group))

        # D: atlas
        if group in ATLAS_DATASETS:
            res = res.join(atlas_anchor(data, cells, group))
            if res["atlas_common_found"].notna().any():
                tables["atlas"].append(atlas_correlations(res, group))

        # Sensitivity
        gap = res["class"].isin(GAP_CLASSES).astype(int)
        n_variants = 1

        for name, override in ROBUSTNESS.items():

            r, _ = run(data, cells, scores, checklist, group, override)

            gap += r["class"].isin(GAP_CLASSES).astype(int)
            n_variants += 1

            tables["classes"].append(class_table(r, group, km, name))

            tables["robust"].append({
                "group": group,
                "realm": realm,
                "variant": name,
                "change": str(override),
                "same_class_as_main": round((r["class"] == res["class"]).mean(), 3),
                "same_gap_status": round(
                    (r["class"].isin(GAP_CLASSES) == res["class"].isin(GAP_CLASSES)).mean(), 3),
                "share_gaps": round(r["class"].isin(GAP_CLASSES).mean(), 3),
                "share_well_surveyed": round((r["class"] == "Well surveyed").mean(), 3),
                "n_reference_cells": int(r["is_ref"].sum()),
            })

        res["gap_robust_share"] = gap / n_variants
        res["stratum"] = cells.set_index("cell_code")["stratum"]

    tables["summary"].extend(summary(res, group, km))

    print(f"  {group} ({km} km): {data.n_records:,} records, {len(data.species):,} species, "
          f"{int(res['is_ref'].sum())} reference cells, "
          f"{(res['class'] == 'Well surveyed').mean():.1%} well surveyed "
          f"[{time.time() - t0:.0f} s]")

    data.close()

    return res


def group_job(group, km, cells, scores):

    """One group at one cell size, run in a worker process."""

    tables = {"classes": [], "classes_l": [], "robust": [], "summary": [], "atlas": []}
    res = analyse_group(group, km, cells, scores, tables)

    return res, tables


# ============================================================
# MAIN
# ============================================================

def main():

    TABLES.mkdir(parents=True, exist_ok=True)

    tables = {"classes": [], "classes_l": [], "robust": [], "summary": [], "atlas": [],
              "strata_env": []}

    # Cells, environment and jobs per realm and cell size
    setups, jobs = {}, []

    for realm in REALMS:

        for km in CELL_SIZES_KM:

            f = GIS / f"cells_{realm}_{km}km.gpkg"
            if not f.exists():
                continue

            print(f"{realm}, {km} km: preparing cells and environment")

            cells = gpd.read_file(f)
            env = pd.read_parquet(ENV / f"env_{realm}_{km}km.parquet")

            scores, loadings = env_pca(env)
            loadings.to_csv(TABLES / f"env_pca_loadings_{realm}_{km}km.csv",
                            encoding="utf-8-sig")

            if km == MAIN_KM[realm]:
                stratum = strata(scores, N_STRATA)
                cells = cells.merge(stratum, left_on="cell_code", right_index=True, how="left")

                # Mean environment per stratum, to describe the strata
                tables["strata_env"].append(
                    env.merge(stratum, left_on="cell_code", right_index=True)
                    .drop(columns="cell_code").groupby("stratum").mean().round(2)
                    .assign(n_cells=stratum.value_counts().sort_index())
                    .reset_index().assign(realm=realm)
                )

            setups[(realm, km)] = (cells, scores)
            jobs += [(realm, km, group) for group in realm_groups(realm)]

    # Groups with most records (slowest jobs) first, main cell size first
    size = pd.read_csv(TABLES / "step0_records_by_group.csv") \
        .groupby("grp")["n_records"].sum()
    order = sorted(jobs, key=lambda j: (-size.get(j[2], 0), j[1] != MAIN_KM[j[0]]))

    print(f"\n{len(jobs)} jobs (group x cell size) on {GROUP_WORKERS} workers")

    results = {}

    with ProcessPoolExecutor(max_workers=GROUP_WORKERS, max_tasks_per_child=1,
                             initializer=init_worker, initargs=(GROUP_WORKERS,)) as ex:
        futures = {
            ex.submit(group_job, g, km, setups[(r, km)][0].drop(columns="geometry"),
                      setups[(r, km)][1]): (r, km, g)
            for r, km, g in order
        }
        for fut in as_completed(futures):
            results[futures[fut]] = fut.result()
            print(f"    [{len(results)}/{len(jobs)} done]", flush=True)

    # Written and combined in the fixed order (realm, cell size, group), so
    # the output does not depend on which worker finished first
    for realm, km, group in jobs:

        res, t = results[(realm, km, group)]
        for k, v in t.items():
            tables[k].extend(v)

        gpkg = GIS / f"gap_{realm}_{km}km.gpkg"
        if group == realm_groups(realm)[0] and gpkg.exists():
            gpkg.unlink()

        cells = setups[(realm, km)][0]
        out = cells[["cell_code", "geometry"]].merge(
            res.drop(columns=["cx", "cy"]).reset_index(), on="cell_code"
        )

        for c in out.columns:
            if isinstance(out[c].dtype, pd.CategoricalDtype):
                out[c] = out[c].astype(str)

        out.to_file(gpkg, layer=group, driver="GPKG")

    pd.concat(tables["classes"]).to_csv(TABLES / "classes_by_country.csv", index=False,
                                        encoding="utf-8-sig")
    pd.concat(tables["classes_l"]).to_csv(TABLES / "L_classes_by_country.csv", index=False,
                                          encoding="utf-8-sig")
    pd.DataFrame(tables["robust"]).to_csv(TABLES / "robustness.csv", index=False,
                                          encoding="utf-8-sig")
    pd.DataFrame(tables["summary"]).to_csv(TABLES / "summary_by_country.csv", index=False,
                                           encoding="utf-8-sig")
    if tables["atlas"]:
        pd.concat(tables["atlas"]).to_csv(TABLES / "D_atlas_correlations.csv", index=False,
                                          encoding="utf-8-sig")
    if tables["strata_env"]:
        pd.concat(tables["strata_env"]).to_csv(TABLES / "G_strata_environment.csv",
                                               index=False, encoding="utf-8-sig")

    # G: representativeness per stratum, group and country
    rows = []
    for realm in REALMS:
        gpkg = GIS / f"gap_{realm}_{MAIN_KM[realm]}km.gpkg"
        if not gpkg.exists():
            continue
        for group in realm_groups(realm):
            g = gpd.read_file(gpkg, layer=group, ignore_geometry=True)
            for (s, cc), x in g.groupby(["stratum", "country"]):
                rows.append({
                    "group": group, "realm": realm, "stratum": s, "country": cc,
                    "n_cells": len(x),
                    "share_well_surveyed": round((x["class"] == "Well surveyed").mean(), 3),
                    "share_gaps": round(x["class"].isin(GAP_CLASSES).mean(), 3),
                })
    pd.DataFrame(rows).to_csv(TABLES / "G_strata_representation.csv", index=False,
                              encoding="utf-8-sig")

    print("\nDone")


if __name__ == "__main__":
    main()
