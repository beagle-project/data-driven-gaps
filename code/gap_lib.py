"""
Analysis functions for the gap analysis. Used by step2_analyses.py and
step3_simulation.py.

The records of one group are held in DuckDB (class Data), and only
aggregates (per cell, or cell x species pairs) are pulled into Python. This
keeps memory manageable for large groups such as birds across Europe.

Analyses:
  A  Data.volume()          data volume (records, events, datasets, years)
  B  Data.completeness()    Chao2 completeness and sample coverage on lists
  C  find_neighbours() + benchmark()
                            expected common species from environmentally
                            similar, well-surveyed reference cells
  D  atlas_anchor()         share of atlas species found in recent data
  F  periods()              B and C per time period
  G  strata()               environmental strata for representativeness
     classify()             overall classification K (B and C)
     classify_benchmark()   classification L (C only)
"""

import duckdb
import numpy as np
import pandas as pd
from scipy import sparse
from scipy.spatial import cKDTree
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from config import *


# ============================================================
# DATA
# ============================================================

# DuckDB resources of this process; lowered by init_worker() in parallel workers
_DUCKDB = {"threads": DUCKDB_THREADS, "memory": DUCKDB_MEMORY}


def init_worker(workers):

    """Process pool initializer: share DuckDB threads and memory between workers."""

    _DUCKDB["threads"], _DUCKDB["memory"] = worker_duckdb(workers)


def connect():

    DUCKDB_TEMP.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect()
    con.execute("SET enable_progress_bar = false")
    con.execute(f"SET threads = {_DUCKDB['threads']}")
    con.execute(f"SET memory_limit = '{_DUCKDB['memory']}'")
    con.execute(f"SET temp_directory = '{DUCKDB_TEMP.as_posix()}'")

    return con


def chao_stats(out, min_t):

    """
    Completeness from list statistics per cell (columns n_list_events,
    s_lists, u, q1, q2):

      chao2        = S + (T-1)/T * Q1(Q1-1) / (2(Q2+1))   (bias-corrected)
      completeness = S / chao2
      coverage     = 1 - Q1/U * (T-1)Q1 / ((T-1)Q1 + 2Q2) (Chao et al. 2014)

    S: species on the lists, T: number of lists, Q1/Q2: species on exactly
    1/2 lists, U: total number of species occurrences on the lists.
    """

    t = out["n_list_events"].astype(float)
    q1 = out["q1"].astype(float)
    q2 = out["q2"].astype(float)
    u = out["u"].astype(float)

    out["chao2"] = out["s_lists"] + (t - 1) / t * q1 * (q1 - 1) / (2 * (q2 + 1))
    out["completeness"] = out["s_lists"] / out["chao2"]

    a = (t - 1) * q1
    denom = a + 2 * q2
    term = np.where(denom > 0, a / denom.where(denom > 0, 1), 0)
    out["coverage"] = 1 - q1 / u * term

    out.loc[out["n_list_events"] < min_t, ["chao2", "completeness", "coverage"]] = np.nan

    return out[["n_list_events", "s_lists", "q1", "q2", "chao2", "completeness", "coverage"]]


class Data:

    """
    Records of one group in the analysis cells of one realm and cell size.
    Cells and species get integer ids (cid, sid) in a fixed order, so data
    can be put into sparse matrices.
    """

    def __init__(self, group, km, cells):

        self.group = group
        self.km = km
        self.cells = pd.Index(cells["cell_code"])

        self.con = connect()
        self._cache = {}

        self.con.register("cells_df", pd.DataFrame({
            "cell_code": cells["cell_code"].values,
            "cid": np.arange(len(cells), dtype=np.int32),
        }))

        files = DATA / "occ" / f"grp={group}"

        if any(files.glob("*.parquet")):
            src = f"read_parquet('{(files / '*.parquet').as_posix()}', hive_partitioning = false)"
        else:
            src = ("(select null::varchar as specieskey, null::varchar as datasetkey, "
                   "null::int as year, null::ubigint as event_id, null::bigint as ll, "
                   f"null::varchar as cell_{km}km where false)")

        self.con.execute(f"""
            create table occ0 as
            select c.cid, o.specieskey, o.datasetkey, o.year, o.event_id, o.ll
            from {src} o
            join cells_df c on o.cell_{km}km = c.cell_code
        """)

        sp = self.con.execute(
            "select distinct specieskey from occ0 order by specieskey").df()["specieskey"]
        self.species = pd.Index(sp)

        self.con.register("species_df", pd.DataFrame({
            "specieskey": sp.values, "sid": np.arange(len(sp), dtype=np.int32),
        }))

        self.con.execute("""
            create table occ as
            select o.cid, s.sid, o.datasetkey, o.year, o.event_id, o.ll
            from occ0 o join species_df s using (specieskey)
        """)
        self.con.execute("drop table occ0")

        self.n_records = self.con.execute("select count(*) from occ").fetchall()[0][0]

    def close(self):
        self.con.close()

    def _frame(self, sql):

        """Query with one row per cid -> DataFrame indexed by cell_code."""

        d = self.con.execute(sql).df()
        d.index = self.cells[d.pop("cid").values]
        d.index.name = "cell_code"

        return d

    def _pairs(self, sql):

        """Query returning (cid, sid) pairs -> cell x species 0/1 matrix."""

        p = self.con.execute(sql).df()

        return sparse.csr_matrix(
            (np.ones(len(p), dtype=np.float32), (p["cid"].values, p["sid"].values)),
            shape=(len(self.cells), len(self.species)),
        )

    # --- A: data volume --------------------------------------------------

    def volume(self, period):

        key = ("volume", period)

        if key not in self._cache:
            self._cache[key] = self._frame(f"""
                select cid, count(*) as n_records,
                       count(distinct sid) as n_species,
                       count(distinct datasetkey) as n_datasets,
                       count(distinct year) as n_years,
                       count(distinct event_id) as n_events
                from occ where year between {period[0]} and {period[1]}
                group by cid
            """)

        return self._cache[key]

    # --- B: completeness on lists ---------------------------------------

    def completeness(self, period, l_min, min_t):

        """
        Incidence-based completeness per cell, using only events with at least
        l_min species ("lists"). Each event is a sampling unit (see chao_stats).
        """

        key = ("lists", period, l_min)

        if key not in self._cache:
            self._cache[key] = self._frame(f"""
                with l as (
                    select distinct cid, event_id, sid from occ
                    where event_id is not null and ll >= {l_min}
                      and year between {period[0]} and {period[1]}
                ),
                f as (select cid, sid, count(*) as f from l group by cid, sid),
                t as (select cid, count(distinct event_id) as n_list_events from l group by cid)
                select f.cid, any_value(t.n_list_events) as n_list_events,
                       count(*) as s_lists, sum(f.f) as u,
                       count(*) filter (where f.f = 1) as q1,
                       count(*) filter (where f.f = 2) as q2
                from f join t using (cid)
                group by f.cid
            """)

        return chao_stats(self._cache[key].copy(), min_t)

    # --- presence and checklists ----------------------------------------

    def presence(self, period=None):

        """Cell x species matrix (1 = the species is recorded in the cell)."""

        key = ("presence", period)

        if key not in self._cache:
            where = f"where year between {period[0]} and {period[1]}" if period else ""
            self._cache[key] = self._pairs(f"select distinct cid, sid from occ {where}")

        return self._cache[key]

    def checklist(self, unit):

        """
        Cell x species matrix of the species known from the cell's unit
        (country on land, sea basin at sea), from all records of all years.
        Used as a ceiling on the expected species.
        """

        units = pd.Index(sorted(unit.dropna().unique()))
        u = units.get_indexer(unit.values)
        ok = u >= 0

        cell_unit = sparse.csr_matrix(
            (np.ones(ok.sum(), dtype=np.float32), (np.where(ok)[0], u[ok])),
            shape=(len(self.cells), len(units)),
        )

        unit_species = (cell_unit.T @ self.presence()).tocsr()
        unit_species.data[:] = 1

        return (cell_unit @ unit_species).tocsr()

    # --- records for the simulation -------------------------------------

    def records(self, cell_codes, period):

        cids = ",".join(str(i) for i in self.cells.get_indexer(cell_codes))

        d = self.con.execute(f"""
            select cid, sid, event_id, datasetkey, year from occ
            where cid in ({cids}) and year between {period[0]} and {period[1]}
        """).df()

        d["cell"] = self.cells[d.pop("cid").values]
        d["specieskey"] = self.species[d.pop("sid").values]

        return d


def completeness_df(d, l_min, min_t):

    """Completeness from a records DataFrame (cell, event_id, specieskey, ll)."""

    lists = d.loc[
        d["event_id"].notna() & (d["ll"] >= l_min), ["cell", "event_id", "specieskey"]
    ].drop_duplicates()

    if lists.empty:
        return pd.DataFrame(columns=["n_list_events", "completeness"])

    freq = lists.groupby(["cell", "specieskey"]).size()
    g = freq.groupby(level="cell")

    out = pd.DataFrame({
        "n_list_events": lists.groupby("cell")["event_id"].nunique(),
        "s_lists": g.size(),
        "u": g.sum(),
        "q1": (freq == 1).groupby(level="cell").sum(),
        "q2": (freq == 2).groupby(level="cell").sum(),
    })

    return chao_stats(out, min_t)


# ============================================================
# C: EXPECTED SPECIES FROM REFERENCE CELLS IN ENVIRONMENTAL SPACE
# ============================================================

def env_pca(env):

    """Standardised environmental variables -> PCA scores (ENV_PCA_VARIANCE)."""

    X = env.set_index("cell_code").dropna()

    # Variables without variation (e.g. no sea ice anywhere) are dropped
    X = X.loc[:, X.std() > 0]

    scaler = StandardScaler().fit(X)
    pca = PCA(n_components=ENV_PCA_VARIANCE, svd_solver="full").fit(scaler.transform(X))

    scores = pd.DataFrame(pca.transform(scaler.transform(X)), index=X.index)

    loadings = pd.DataFrame(
        pca.components_.T, index=X.columns,
        columns=[f"PC{i + 1}" for i in range(pca.n_components_)],
    )
    loadings.loc["explained_variance"] = pca.explained_variance_ratio_

    return scores, loadings


def find_neighbours(cells, scores, is_ref, k, k_min, d_max_km):

    """
    For each cell: the k reference cells most similar to it in environment
    (PCA distance), among reference cells within d_max_km. At sea (cells
    with a "basin" column, SAME_BASIN = True) only reference cells in the
    same sea basin count. The cell itself does not count. Fewer than k_min
    candidates -> no neighbours.

    Returns a cell x cell matrix (1 = neighbour) and diagnostics.
    """

    n = len(cells)

    S = scores.reindex(cells["cell_code"]).values
    has_env = ~np.isnan(S).any(axis=1)

    ref_idx = np.where(is_ref & has_env)[0]

    xy = cells[["cx", "cy"]].values
    country = cells["country"].values
    basin = cells["basin"].values if (SAME_BASIN and "basin" in cells) else None

    values = np.full((n, 5), np.nan)

    def as_frame(v):
        return pd.DataFrame(
            v, index=cells["cell_code"],
            columns=["n_ref_within_dmax", "n_neighbours", "neighbour_foreign_share",
                     "neighbour_env_dist", "neighbour_geo_dist_km"],
        )

    if len(ref_idx) == 0:
        return sparse.csr_matrix((n, n), dtype=np.float32), as_frame(values)

    tree = cKDTree(xy[ref_idx])
    candidates = tree.query_ball_point(xy, d_max_km * 1000)

    rows, cols = [], []

    for i in range(n):

        cand = ref_idx[candidates[i]]
        cand = cand[cand != i]

        if basin is not None:
            cand = cand[basin[cand] == basin[i]]

        values[i, 0] = len(cand)

        if not has_env[i] or len(cand) < k_min:
            continue

        dist = np.linalg.norm(S[cand] - S[i], axis=1)
        order = np.argsort(dist, kind="stable")[:k]
        nb = cand[order]

        rows.extend([i] * len(nb))
        cols.extend(nb)

        values[i, 1:] = [
            len(nb),
            np.mean(country[nb] != country[i]),
            dist[order].mean(),
            np.linalg.norm(xy[nb] - xy[i], axis=1).mean() / 1000,
        ]

    N = sparse.csr_matrix(
        (np.ones(len(rows), dtype=np.float32), (rows, cols)), shape=(n, n)
    )

    return N, as_frame(values)


def benchmark(N, P, checklist, p_bench):

    """
    Benchmark species per cell: species recorded in at least p_bench of the
    neighbouring reference cells, and known from the cell's country/basin.
    """

    n_nb = np.asarray(N.sum(axis=1)).ravel()

    counts = (N @ P).tocsr()
    freq = sparse.diags(np.where(n_nb > 0, 1 / np.maximum(n_nb, 1), 0)) @ counts

    bench = (freq >= p_bench - 1e-9).astype(np.float32)

    return bench.multiply(checklist).tocsr()


# ============================================================
# OVERALL CLASSIFICATION
# ============================================================

def classify(res, min_t, high):

    c = res["completeness"]
    b = res["bench_found"]

    conditions = [
        res["n_records"].fillna(0) == 0,
        res["n_list_events"].fillna(0) < min_t,
        b.isna(),
        (c >= high) & (b >= high),
        (c >= high) & (b < high),
        (c < high) & (b >= high),
    ]

    labels = [
        "No data", "Incidental records only", "Cannot be assessed",
        "Well surveyed", "Saturated lists, species missing", "Partially surveyed",
    ]

    return pd.Categorical(
        np.select(conditions, labels, default="Poorly surveyed"), categories=CLASSES
    )


def classify_benchmark(res):

    """
    Classification L: the share of benchmark species found (C) alone. It needs
    no lists, so every cell with records and benchmark species gets a class.
    The conditions are checked in order, so the classes do not overlap.
    """

    b = res["bench_found"]
    low, high = L_BREAKS

    conditions = [
        res["n_records"].fillna(0) == 0,
        b.isna(),
        b >= high,
        b >= low,
    ]

    labels = ["No records", "Not assessable", "High", "Medium"]

    return pd.Categorical(
        np.select(conditions, labels, default="Low"), categories=L_CLASSES
    )


# ============================================================
# MAIN ANALYSIS (A + B + C + CLASS) FOR ONE GROUP
# ============================================================

def run(data, cells, scores, checklist, group, override=None, period=PERIOD_MAIN):

    p = params_for(group, override)

    cols = ["country", "cx", "cy"] + (["basin"] if "basin" in cells else [])

    res = cells.set_index("cell_code")[cols].copy()
    res = res.join(data.volume(period)) \
        .join(data.completeness(period, p["l_min"], p["min_t"]))

    count_cols = ["n_records", "n_species", "n_datasets", "n_years", "n_events",
                  "n_list_events", "s_lists"]
    res[count_cols] = res[count_cols].fillna(0).astype("int64")

    res["is_ref"] = (res["n_list_events"] >= p["ref_min_t"]) \
        & (res["completeness"] >= p["ref_compl"])

    N, diag = find_neighbours(
        cells, scores, res["is_ref"].values, p["k"], p["k_min"], p["d_max_km"]
    )

    P = data.presence(period)

    bench = benchmark(N, P, checklist, p["p_bench"])

    n_bench = np.asarray(bench.sum(axis=1)).ravel()
    n_found = np.asarray(bench.multiply(P).sum(axis=1)).ravel()

    res["n_bench"] = n_bench.astype("int64")
    res["n_bench_found"] = n_found.astype("int64")
    res["bench_found"] = np.where(n_bench > 0, n_found / np.maximum(n_bench, 1), np.nan)

    res = res.join(diag)

    res["class"] = classify(res, p["min_t"], p["high"])
    res["class_l"] = classify_benchmark(res)

    return res, bench


# ============================================================
# F: TIME PERIODS
# ============================================================

def periods(data, res, bench, group, override=None):

    """B and C (with benchmark species from the main period) for each period."""

    p = params_for(group, override)

    out = pd.DataFrame(index=res.index)

    for name, period in PERIODS.items():

        tmp = pd.DataFrame(index=res.index)
        tmp = tmp.join(data.volume(period)[["n_records"]]) \
            .join(data.completeness(period, p["l_min"], p["min_t"])[
                ["n_list_events", "completeness"]])

        n_found = np.asarray(bench.multiply(data.presence(period)).sum(axis=1)).ravel()

        tmp["bench_found"] = np.where(
            res["n_bench"] > 0, n_found / np.maximum(res["n_bench"], 1), np.nan
        )

        out[f"n_records_{name}"] = tmp["n_records"].fillna(0).astype("int64")
        out[f"completeness_{name}"] = tmp["completeness"]
        out[f"bench_found_{name}"] = tmp["bench_found"]
        out[f"class_{name}"] = classify(tmp, p["min_t"], p["high"])

    out["n_periods_well"] = sum(
        (out[f"class_{name}"] == "Well surveyed").astype(int) for name in PERIODS
    )

    return out


# ============================================================
# D: INDEPENDENT ANCHOR (ATLAS SURVEYS)
# ============================================================

def atlas_anchor(data, cells, group, period=PERIOD_MAIN):

    """
    For cells in countries with an atlas for the group: what share of the
    cell's atlas species has been recorded in recent data (excluding the atlas)?

      atlas_found         all atlas species in the cell
      atlas_common_found  only atlas species recorded in >= ATLAS_COMMON_FREQ
                          of the country's atlas cells (common species)
    """

    atlas_sets = ATLAS_DATASETS.get(group, {})
    keys = sql_list(list(atlas_sets))

    a = data.con.execute(
        f"select distinct cid, sid, datasetkey from occ where datasetkey in {keys}").df()
    other = data.con.execute(f"""
        select distinct cid, sid from occ
        where datasetkey not in {keys} and year between {period[0]} and {period[1]}
    """).df().assign(found=True)

    if a.empty:
        return pd.DataFrame(
            columns=["atlas_country", "n_atlas_species", "atlas_found", "n_atlas_common",
                     "atlas_common_found"],
            index=pd.Index([], name="cell_code"),
        )

    a["atlas_cc"] = a.pop("datasetkey").map(atlas_sets)

    cell_country = cells["country"].values
    a = a[cell_country[a["cid"].values] == a["atlas_cc"].values]
    a = a[["cid", "sid", "atlas_cc"]].drop_duplicates()

    n_cells = a.groupby("atlas_cc")["cid"].nunique()
    freq = a.groupby(["atlas_cc", "sid"])["cid"].nunique().div(n_cells, level="atlas_cc")
    common = freq[freq >= ATLAS_COMMON_FREQ].reset_index()[["atlas_cc", "sid"]]

    a = a.merge(other, on=["cid", "sid"], how="left") \
        .merge(common.assign(common=True), on=["atlas_cc", "sid"], how="left")
    a["found"] = a["found"].fillna(False).astype(bool)
    a["common"] = a["common"].fillna(False).astype(bool)
    a["cell_code"] = data.cells[a["cid"].values]

    g = a.groupby("cell_code")

    return pd.DataFrame({
        "atlas_country": g["atlas_cc"].first(),
        "n_atlas_species": g.size(),
        "atlas_found": g["found"].mean(),
        "n_atlas_common": g["common"].sum(),
        "atlas_common_found": a[a["common"]].groupby("cell_code")["found"].mean(),
    })


# ============================================================
# G: ENVIRONMENTAL STRATA
# ============================================================

def strata(scores, n):

    km = KMeans(n_clusters=n, random_state=SEED, n_init=10).fit(scores.values)

    return pd.Series(km.labels_ + 1, index=scores.index, name="stratum")
