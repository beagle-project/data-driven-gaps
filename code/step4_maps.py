"""
Step 4: Maps and figures.

Cells are drawn as a raster image (one pixel per cell), which is fast enough
for all of Europe.

Output:
  maps/{km}km_{group}_{code}.png          maps per group (see README.md)
  maps/{km}km_{realm}_G1_environmental_strata.png
  figures/*.png                           summary figures
  milestone-report/figures/*.png          case studies of the report (REPORT_CASES)
"""

from concurrent.futures import ProcessPoolExecutor

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap, LogNorm
from matplotlib.patches import Patch

from config import *
from gap_lib import classify_benchmark


CLASS_COLORS = {
    "No data": "#dcdcdc",
    "Incidental records only": "#f6d7a7",
    "Cannot be assessed": "#b9b4d6",
    "Poorly surveyed": "#c8352b",
    "Partially surveyed": "#f08a4b",
    "Saturated lists, species missing": "#e9c440",
    "Well surveyed": "#2a8a4a",
}

# Classification L (benchmark species only)
L_COLORS = {
    "No records": "#dcdcdc",
    "Not assessable": "#b9b4d6",
    "Low": "#c8352b",
    "Medium": "#f08a4b",
    "High": "#2a8a4a",
}

REALM_LABEL = {"land": "land and freshwater", "marine": "sea"}


def l_labels():

    """Legend text for the classes L, with the thresholds in L_BREAKS."""

    low, high = L_BREAKS

    return {
        "No records": "No records",
        "Not assessable": "Not assessable (no reference cells nearby)",
        "Low": f"Low: < {low:.0%} of benchmark species found",
        "Medium": f"Medium: {low:.0%} to < {high:.0%}",
        "High": f"High: \u2265 {high:.0%}",
    }

plt.rcParams.update({"font.size": 9, "axes.titlesize": 11, "figure.dpi": 150})


def glab(group):
    return GROUP_DEFS[group]["label"]


def cname(cc):
    return COUNTRY_NAMES.get(cc, cc)


def map_file(km, code, group=None, realm=None):

    name = f"{km}km_{group}_{code}" if group else f"{km}km_{realm}_{code}"

    return MAPS / f"{name}.png"


def fig_file(code, suffix=""):
    return FIGS / f"{code}{suffix}.png"


def save(fig, path):

    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ============================================================
# BASE MAP
# ============================================================

class Grid:

    """Turns per-cell values into an image, using the EEA grid indices in the cell codes."""

    def __init__(self, cells, km):

        size = km * 1000

        ij = cells["cell_code"].str.extract(r"kmE(-?\d+)N(-?\d+)").astype(int)

        self.codes = pd.Index(cells["cell_code"])
        self.ix = ij[0].values
        self.iy = ij[1].values
        self.x0, self.y0 = self.ix.min(), self.iy.min()
        self.shape = (self.iy.max() - self.y0 + 1, self.ix.max() - self.x0 + 1)
        self.extent = [self.x0 * size, (self.ix.max() + 1) * size,
                       self.y0 * size, (self.iy.max() + 1) * size]

    def image(self, g, values):

        """2D array (NaN outside the cells) for values aligned with g."""

        pos = self.codes.get_indexer(g["cell_code"])
        ok = pos >= 0

        a = np.full(self.shape, np.nan)
        a[self.iy[pos[ok]] - self.y0, self.ix[pos[ok]] - self.x0] = np.asarray(values, float)[ok]

        return a

    def mask(self):

        a = np.full(self.shape, np.nan)
        a[self.iy - self.y0, self.ix - self.x0] = 1

        return a


def load_countries(extent):

    c = gpd.read_file(NE_COUNTRIES)
    iso = "ISO_A2_EH" if "ISO_A2_EH" in c.columns else "ISO_A2"
    c = c.rename(columns={iso: "iso"}).to_crs(CRS)

    x0, x1, y0, y1 = extent
    pad = 100000

    return c.cx[x0 - pad:x1 + pad, y0 - pad:y1 + pad]


def base_map(ax, grid, countries):

    """Countries, and all analysis cells in grey, on an existing axes."""

    countries.plot(ax=ax, color="#f4f4f4", edgecolor="none", zorder=0)
    ax.imshow(grid.mask(), origin="lower", extent=grid.extent, cmap=ListedColormap(["#dcdcdc"]),
              interpolation="nearest", zorder=1)

    x0, x1, y0, y1 = grid.extent
    ax.set_xlim(x0 - 20000, x1 + 20000)
    ax.set_ylim(y0 - 20000, y1 + 20000)
    ax.set_axis_off()


def new_map(grid, countries, size=(7, 6.5)):

    fig, ax = plt.subplots(figsize=size)
    base_map(ax, grid, countries)

    return fig, ax


def finish(ax, countries, title, subtitle):

    countries.boundary.plot(ax=ax, color="#3a3a3a", linewidth=0.4, zorder=3)

    ax.set_title(f"{title}\n", loc="left", fontweight="bold")
    ax.text(0, 1.0, subtitle, transform=ax.transAxes, fontsize=8, color="#444444", va="bottom")


def map_continuous(g, grid, col, title, subtitle, path, countries, cmap="viridis",
                   log=False, vmin=None, vmax=None, label=None):

    fig, ax = new_map(grid, countries)

    v = g[col].astype(float)
    if log:
        v = v.where(v > 0)
        norm = LogNorm(vmin=max(1, v.min()), vmax=max(2, v.max()))
    else:
        norm = plt.Normalize(vmin=v.min() if vmin is None else vmin,
                             vmax=v.max() if vmax is None else vmax)

    ax.imshow(grid.image(g, v), origin="lower", extent=grid.extent, cmap=cmap, norm=norm,
              interpolation="nearest", zorder=2)

    finish(ax, countries, title, subtitle)

    cb = fig.colorbar(plt.cm.ScalarMappable(cmap=cmap, norm=norm), ax=ax, shrink=0.6, pad=0.01)
    cb.set_label(label or col)

    ax.legend(handles=[Patch(color="#dcdcdc", label="No value")],
              loc="upper left", bbox_to_anchor=(0, 0), fontsize=7, frameon=False)

    save(fig, path)


def draw_classes(ax, g, grid, col, colors=CLASS_COLORS):

    codes = pd.Categorical(g[col], categories=list(colors)).codes.astype(float)
    codes[codes < 0] = np.nan

    ax.imshow(grid.image(g, codes), origin="lower", extent=grid.extent,
              cmap=ListedColormap(list(colors.values())),
              norm=BoundaryNorm(np.arange(-0.5, len(colors)), len(colors)),
              interpolation="nearest", zorder=2)


def map_classes(g, grid, col, title, subtitle, path, countries, colors=CLASS_COLORS,
                labels=None):

    fig, ax = new_map(grid, countries)
    draw_classes(ax, g, grid, col, colors)
    finish(ax, countries, title, subtitle)

    counts = g[col].value_counts()
    labels = labels or {}
    ax.legend(handles=[Patch(color=c, label=f"{labels.get(k, k)} ({counts.get(k, 0)})")
                       for k, c in colors.items()],
              loc="lower left", bbox_to_anchor=(1.01, 0), fontsize=7, frameon=False)

    save(fig, path)


# ============================================================
# MAPS
# ============================================================

def maps_for_group(g, grid, group, km, countries):

    realm = GROUP_DEFS[group]["realm"]
    lab = glab(group)
    p = params_for(group)
    per = f"{PERIOD_MAIN[0]}-{PERIOD_MAIN[1]}"
    unit = "sea basin" if realm == "marine" else "country"

    def f(code):
        return map_file(km, code, group)

    map_continuous(g, grid, "n_records",
                   f"{lab}: number of records ({km} km)",
                   f"Data volume: all records after filtering, {per}",
                   f("A1_records"), countries, log=True, label="Records (log scale)")

    map_classes(g, grid, "class",
                f"{lab}: overall classification ({km} km)",
                f"Combination of completeness (B) and benchmark species found (C), {per}",
                f("K_classes"), countries)

    low, high = L_BREAKS
    map_classes(g, grid, "class_l",
                f"{lab}: classification on benchmark species (L, {km} km)",
                f"Share of benchmark species found (C) only; low < {low}, high >= {high}, {per}",
                f("L_classes"), countries, colors=L_COLORS, labels=l_labels())

    # Classification L by country (the third panel of the milestone report)
    if km == MAIN_KM[realm]:
        fig, ax = plt.subplots(figsize=(7, 8))
        report_panel_ranking(fig, ax, g, lab, km)
        save(fig, f("L_classes_by_country"))

    map_continuous(g, grid, "completeness",
                   f"{lab}: completeness (B, {km} km)",
                   f"Observed / Chao2-estimated species richness from lists "
                   f"(min. {p['min_t']} lists of at least {p['l_min']} species)",
                   f("B1_completeness"), countries,
                   cmap="RdYlGn", vmin=0, vmax=1, label="Completeness")

    map_continuous(g, grid, "bench_found",
                   f"{lab}: benchmark species found (C, {km} km)",
                   "Proportion of the locally expected common species that have been recorded",
                   f("C1_benchmark_found"), countries, cmap="RdYlGn", vmin=0, vmax=1,
                   label="Proportion found")

    if km != MAIN_KM[realm]:
        return

    map_continuous(g, grid, "n_species",
                   f"{lab}: number of species ({km} km)",
                   f"All records, {per}",
                   f("A2_species"), countries, log=True, label="Species (log scale)")

    map_continuous(g, grid, "n_list_events",
                   f"{lab}: number of lists ({km} km)",
                   f"Sampling events with at least {p['l_min']} species, {per}",
                   f("A3_lists"), countries, log=True, label="Lists (log scale)")

    map_continuous(g, grid, "coverage",
                   f"{lab}: sample coverage (B, {km} km)",
                   "Proportion of incidences belonging to the recorded species "
                   "(Chao et al. 2014)",
                   f("B2_coverage"), countries, cmap="RdYlGn", vmin=0.5, vmax=1,
                   label="Sample coverage")

    map_continuous(g, grid, "n_bench",
                   f"{lab}: number of benchmark species ({km} km)",
                   f"Species found in at least {p['p_bench']:.0%} of the {p['k']} "
                   f"environmentally most similar reference cells within {p['d_max_km']} km "
                   f"(and known from the cell's {unit})",
                   f("C2_n_benchmark"), countries, cmap="viridis", label="Benchmark species")

    map_continuous(g, grid, "neighbour_foreign_share",
                   f"{lab}: neighbours from other countries ({km} km)",
                   "Proportion of the cell's reference cells located in another country",
                   f("C3_neighbours_other_country"), countries, cmap="PuOr", vmin=0, vmax=1,
                   label="Proportion of neighbours abroad")

    # Reference cells
    ref = np.where(g["is_ref"].astype(bool), 2, np.where(g["n_records"] > 0, 1, 0))
    colors = ["#dcdcdc", "#a6bddb", "#08519c"]
    names = ["No data", "Data, not reference", "Reference cell"]
    fig, ax = new_map(grid, countries)
    ax.imshow(grid.image(g, ref), origin="lower", extent=grid.extent,
              cmap=ListedColormap(colors), norm=BoundaryNorm([-0.5, 0.5, 1.5, 2.5], 3),
              interpolation="nearest", zorder=2)
    finish(ax, countries, f"{lab}: reference cells ({km} km)",
           f"Min. {p['ref_min_t']} lists and completeness >= {p['ref_compl']}")
    counts = pd.Series(ref).value_counts()
    ax.legend(handles=[Patch(color=c, label=f"{n} ({counts.get(i, 0)})")
                       for i, (c, n) in enumerate(zip(colors, names))],
              loc="lower left", bbox_to_anchor=(1.01, 0), fontsize=7, frameon=False)
    save(fig, f("C4_reference_cells"))

    # F: periods
    fig, axes = plt.subplots(1, len(PERIODS), figsize=(16, 5.5))
    for ax, name in zip(axes, PERIODS):
        countries.plot(ax=ax, color="#f4f4f4", edgecolor="none", zorder=0)
        draw_classes(ax, g, grid, f"class_{name}")
        countries.boundary.plot(ax=ax, color="#3a3a3a", linewidth=0.3, zorder=3)
        x0, x1, y0, y1 = grid.extent
        ax.set_xlim(x0 - 20000, x1 + 20000)
        ax.set_ylim(y0 - 20000, y1 + 20000)
        ax.set_axis_off()
        ax.set_title(name.replace("_", "-"), loc="left", fontweight="bold")
    fig.legend(handles=[Patch(color=c, label=k) for k, c in CLASS_COLORS.items()],
               loc="lower center", ncol=4, fontsize=8, frameon=False)
    fig.suptitle(f"{lab}: classification by period ({km} km)",
                 x=0.01, ha="left", fontweight="bold")
    save(fig, f("F1_classes_by_period"))

    map_continuous(g, grid, "n_periods_well",
                   f"{lab}: periods as well surveyed ({km} km)",
                   f"Number of the {len(PERIODS)} periods in which the cell is well surveyed",
                   f("F2_n_periods_well_surveyed"), countries, cmap="Greens",
                   vmin=0, vmax=len(PERIODS), label="Number of periods")

    map_continuous(g, grid, "gap_robust_share",
                   f"{lab}: robustness of gaps ({km} km)",
                   f"Proportion of {len(ROBUSTNESS) + 1} parameter settings in which the "
                   f"cell is a gap",
                   f("R1_robust_gaps"), countries, cmap="Reds",
                   vmin=0, vmax=1, label="Proportion of runs as gap")

    if "atlas_common_found" in g.columns and g["atlas_common_found"].notna().any():
        ccs = ", ".join(sorted(g["atlas_country"].dropna().unique()))
        map_continuous(g, grid, "atlas_common_found",
                       f"{lab}: atlas species re-found (D, {km} km)",
                       f"Proportion of the cell's common atlas species recorded in {per} "
                       f"({ccs})",
                       f("D1_atlas_species_refound"), countries,
                       cmap="RdYlGn", vmin=0, vmax=1, label="Proportion re-found")


def strata_map(g, grid, realm, countries):

    km = MAIN_KM[realm]
    fig, ax = new_map(grid, countries)
    cmap = ListedColormap(plt.cm.tab10.colors[:N_STRATA])
    ax.imshow(grid.image(g, g["stratum"]), origin="lower", extent=grid.extent, cmap=cmap,
              norm=BoundaryNorm(np.arange(0.5, N_STRATA + 1), N_STRATA),
              interpolation="nearest", zorder=2)
    finish(ax, countries, f"Environmental strata, {REALM_LABEL[realm]} (G, {km} km)",
           "k-means on the environmental variables (see G_strata_environment.csv)")
    ax.legend(handles=[Patch(color=cmap(i), label=f"Stratum {i + 1}")
                       for i in range(N_STRATA)], loc="lower left", bbox_to_anchor=(1.01, 0),
              fontsize=7, frameon=False)
    save(fig, map_file(km, "G1_environmental_strata", realm=realm))


# ============================================================
# FIGURES
# ============================================================

def fig_list_length():

    ll = pd.read_csv(TABLES / "step0_list_length.csv")
    order = ["1", "2", "3-4", "5-9", "10-19", "20-49", "50+"]

    x = ll.pivot_table(index="grp", columns="list_length", values="n_events", aggfunc="sum")
    x = x.reindex(columns=order).fillna(0)
    x = x.div(x.sum(axis=1), axis=0).reindex([g for g in GROUPS if g in x.index])
    x.index = [glab(g) for g in x.index]

    fig, ax = plt.subplots(figsize=(10, 0.4 * len(x) + 1.5))
    x.plot.barh(ax=ax, stacked=True, width=0.8, colormap="viridis")
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xlabel("Proportion of sampling events")
    ax.set_ylabel("")
    ax.legend(title="Species in event", fontsize=7,
              bbox_to_anchor=(1.01, 1), loc="upper left", frameon=False)
    ax.set_title(f"List lengths {PERIOD_MAIN[0]}-{PERIOD_MAIN[1]}", loc="left", fontweight="bold")
    save(fig, fig_file("fig0_list_lengths"))


def fig_classes():

    t = pd.read_csv(TABLES / "classes_by_country.csv")
    t = t[(t["run"] == "main") & (t["country"] == "All")]
    t = t[t.apply(lambda r: r["km"] == MAIN_KM[r["realm"]], axis=1)]

    x = t.set_index("group")[CLASSES].reindex([g for g in GROUPS if g in set(t["group"])])
    x = x.div(x.sum(axis=1), axis=0)
    x.index = [f"{glab(g)} ({MAIN_KM[GROUP_DEFS[g]['realm']]} km)" for g in x.index]

    fig, ax = plt.subplots(figsize=(10, 0.4 * len(x) + 1.8))
    x.plot.barh(ax=ax, stacked=True, color=[CLASS_COLORS[c] for c in CLASSES], width=0.8,
                legend=False)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_ylabel("")
    ax.set_xlabel("Proportion of cells")
    ax.set_title("Overall classification by group", loc="left", fontweight="bold")
    fig.legend(handles=[Patch(color=CLASS_COLORS[c], label=c) for c in CLASSES],
               loc="lower center", ncol=4, fontsize=8, frameon=False,
               bbox_to_anchor=(0.5, -0.12))
    save(fig, fig_file("fig1_classes_by_group"))

    # Share of well-surveyed cells per country and group
    s = pd.read_csv(TABLES / "summary_by_country.csv")
    s = s[s.apply(lambda r: r["km"] == MAIN_KM[r["realm"]], axis=1)]
    h = s.pivot(index="country", columns="group", values="share_well_surveyed")
    h = h[[g for g in GROUPS if g in h.columns]]
    # Countries as step 0 assigned them to the cells (not COUNTRIES, which for
    # the full region lists OCC_DIR and so needs the GBIF files)
    order = sorted(c for c in h.index if c != "All") + (["All"] if "All" in h.index else [])
    h = h.reindex(order)

    fig, ax = plt.subplots(figsize=(0.6 * h.shape[1] + 3, 0.28 * h.shape[0] + 2))
    im = ax.imshow(h.values, cmap="Greens", vmin=0, vmax=1, aspect="auto")
    for i in range(h.shape[0]):
        for j in range(h.shape[1]):
            v = h.values[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=6,
                        color="white" if v > 0.6 else "black")
    ax.set_xticks(range(h.shape[1]), [glab(g) for g in h.columns], rotation=45, ha="right")
    ax.set_yticks(range(h.shape[0]), ["All" if c == "All" else cname(c) for c in h.index])
    fig.colorbar(im, ax=ax, shrink=0.6, label="Proportion of well-surveyed cells")
    ax.set_title("Proportion of well-surveyed cells by country and group",
                 loc="left", fontweight="bold")
    save(fig, fig_file("fig1b_well_surveyed_by_country"))


def fig_simulation():

    f = TABLES / "E_simulation.csv"
    if not f.exists():
        return

    s = pd.read_csv(f)
    groups = [g for g in GROUPS if g in set(s["group"])]

    ncol = min(4, len(groups))
    nrow = int(np.ceil(len(groups) / ncol))

    fig, axes = plt.subplots(nrow, ncol, figsize=(4 * ncol, 3.3 * nrow), sharey=True,
                             squeeze=False)

    for ax, group in zip(axes.flat, groups):
        x = s[(s["group"] == group) & (s["scenario"] == "thinning")]
        m = x.groupby("data_fraction")[["completeness", "bench_found"]]
        med, q1, q3 = m.median(), m.quantile(0.25), m.quantile(0.75)
        for col, color, label in [
            ("completeness", "#3b6ea8", "Completeness (B)"),
            ("bench_found", "#c8352b", "Benchmark found (C)"),
        ]:
            ax.plot(med.index, med[col], "-o", color=color, label=label, ms=3)
            ax.fill_between(med.index, q1[col], q3[col], color=color, alpha=0.15)
        n = x.groupby("data_fraction")["completeness"].apply(lambda v: v.notna().mean())
        ax.plot(n.index, n.values, ":", color="#555555", label="Proportion with completeness")
        nar = s[(s["group"] == group) & s["scenario"].str.startswith("narrow")]
        ax.scatter([1.15], [nar["completeness"].median()], marker="s", color="#3b6ea8", zorder=5)
        ax.scatter([1.15], [nar["bench_found"].median()], marker="s", color="#c8352b", zorder=5)
        ax.set_xscale("log")
        ax.set_xticks(SIM_FRACTIONS + [1.15])
        ax.set_xticklabels([f"{f:.0%}" for f in SIM_FRACTIONS] + ["narr."], fontsize=7)
        ax.set_ylim(0, 1.05)
        ax.set_title(f"{glab(group)} (n = {x['cell'].nunique()})", loc="left",
                     fontweight="bold", fontsize=9)
        ax.grid(alpha=0.3)

    for ax in axes.flat[len(groups):]:
        ax.set_axis_off()

    axes[0, 0].set_ylabel("Median (band: quartiles)")
    axes[0, 0].legend(fontsize=6, loc="lower right")
    fig.supxlabel(f"Proportion of sampling events retained ('narr.' = only the "
                  f"{SIM_NARROW_N_SPECIES} most frequent species)", fontsize=9)
    fig.suptitle("Simulation (E): how do the metrics respond to less or narrower data?",
                 x=0.01, ha="left")
    fig.tight_layout()
    save(fig, fig_file("fig2_simulation"))


def fig_atlas():

    f = TABLES / "D_atlas_correlations.csv"
    if not f.exists():
        return

    cor = pd.read_csv(f)

    for group in [g for g in ATLAS_DATASETS if g in GROUPS]:

        realm = GROUP_DEFS[group]["realm"]
        g = gpd.read_file(GIS / f"gap_{realm}_{MAIN_KM[realm]}km.gpkg", layer=group,
                          ignore_geometry=True)
        if "atlas_common_found" not in g.columns:
            continue
        g = g.dropna(subset=["atlas_common_found", "bench_found"])

        c = cor[(cor["group"] == group) & (cor["metric"] == "bench_found")] \
            .set_index("country")["spearman_rho"]

        # Only countries where the atlas survived the filters
        ccs = sorted(set(g["atlas_country"].dropna()))
        if not ccs:
            continue

        fig, axes = plt.subplots(1, len(ccs), figsize=(4 * len(ccs), 4), sharey=True,
                                 squeeze=False)
        axes = axes[0]
        for ax, cc in zip(axes, ccs):
            x = g[g["atlas_country"] == cc]
            ax.scatter(x["atlas_common_found"], x["bench_found"], s=6, alpha=0.4,
                       color="#3b6ea8")
            ax.plot([0, 1], [0, 1], color="#999999", lw=0.8, ls="--")
            ax.set_title(f"{cname(cc)} (n = {len(x)}, rho = {c.get(cc, np.nan):.2f})",
                         loc="left", fontweight="bold")
            ax.set_xlabel("Common atlas species re-found (D)")
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
        axes[0].set_ylabel("Benchmark species found (C)")
        fig.suptitle(f"{glab(group)} - independent anchor (D): does C agree with atlas data?",
                     x=0.01, ha="left")
        save(fig, fig_file("fig3_atlas_vs_benchmark", f"_{group}"))


def fig_robustness():

    r = pd.read_csv(TABLES / "robustness.csv")
    if r.empty:
        return

    x = r.pivot(index="variant", columns="group", values="same_gap_status")
    x = x[[g for g in GROUPS if g in x.columns]]
    x = x.reindex(list(ROBUSTNESS))

    fig, ax = plt.subplots(figsize=(0.6 * x.shape[1] + 3, 0.35 * x.shape[0] + 2))
    im = ax.imshow(x.values, cmap="RdYlGn", vmin=0.7, vmax=1, aspect="auto")
    for i in range(x.shape[0]):
        for j in range(x.shape[1]):
            v = x.values[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=6)
    ax.set_xticks(range(x.shape[1]), [glab(g) for g in x.columns], rotation=45, ha="right")
    ax.set_yticks(range(x.shape[0]), list(x.index))
    fig.colorbar(im, ax=ax, shrink=0.6,
                 label="Proportion of cells with the same gap status as the main analysis")
    ax.set_title("Sensitivity analysis", loc="left", fontweight="bold")
    save(fig, fig_file("fig4_sensitivity"))


def fig_strata():

    t = pd.read_csv(TABLES / "G_strata_representation.csv")
    if t.empty:
        return

    for realm in REALMS:

        x = t[t["realm"] == realm].copy()
        if x.empty:
            continue

        x["n_well"] = x["share_well_surveyed"] * x["n_cells"]
        a = x.groupby(["stratum", "group"])[["n_well", "n_cells"]].sum()
        h = (a["n_well"] / a["n_cells"]).unstack()
        h = h[[g for g in realm_groups(realm) if g in h.columns]]
        n = x[x["group"] == h.columns[0]].groupby("stratum")["n_cells"].sum()

        fig, ax = plt.subplots(figsize=(0.7 * h.shape[1] + 3, 0.4 * h.shape[0] + 2))
        im = ax.imshow(h.values, cmap="Greens", vmin=0, vmax=1, aspect="auto")
        for i in range(h.shape[0]):
            for j in range(h.shape[1]):
                v = h.values[i, j]
                ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=6.5,
                        color="white" if v > 0.6 else "black")
        ax.set_xticks(range(h.shape[1]), [glab(g) for g in h.columns], rotation=45, ha="right")
        ax.set_yticks(range(h.shape[0]), [f"Stratum {s} (n={int(n.get(s, 0))})" for s in h.index])
        fig.colorbar(im, ax=ax, shrink=0.7, label="Proportion of well-surveyed cells")
        ax.set_title(f"Representativeness (G), {REALM_LABEL[realm]}: proportion of "
                     f"well-surveyed cells by environmental stratum",
                     loc="left", fontweight="bold", fontsize=10)
        save(fig, fig_file("fig5_environmental_strata", f"_{realm}"))


# ============================================================
# MILESTONE REPORT
# ============================================================

def report_panel_volume(fig, ax, g, grid, countries, lab, km):

    v = g["n_records"].astype(float).where(g["n_records"] > 0)
    norm = LogNorm(vmin=1, vmax=max(2, v.max()))

    base_map(ax, grid, countries)
    ax.imshow(grid.image(g, v), origin="lower", extent=grid.extent, cmap="viridis",
              norm=norm, interpolation="nearest", zorder=2)
    finish(ax, countries, f"{lab}: data volume ({km} km)",
           f"Number of records per cell, {PERIOD_MAIN[0]}-{PERIOD_MAIN[1]} (grey: no records)")

    cb = fig.colorbar(plt.cm.ScalarMappable(cmap="viridis", norm=norm), ax=ax,
                      shrink=0.7, pad=0.01)
    cb.set_label("Records (log scale)")


def report_panel_classes(fig, ax, g, grid, countries, lab, km):

    """Map of classification L (estimated recording effort, from C)."""

    base_map(ax, grid, countries)
    draw_classes(ax, g, grid, "class_l", L_COLORS)
    finish(ax, countries, f"{lab}: estimated recording effort, classes L ({km} km)",
           "From the share of benchmark species found (C)")

    labels = l_labels()
    counts = g["class_l"].value_counts()
    ax.legend(handles=[Patch(color=c, label=f"{labels[k]} ({counts.get(k, 0):,} cells)")
                       for k, c in reversed(L_COLORS.items())],
              loc="upper left", bbox_to_anchor=(0, 0), ncol=2, fontsize=7, frameon=False)


def report_panel_ranking(fig, ax, g, lab, km):

    """Share of cells per class L in each country, ranked by High, then Medium, then Low."""

    t = pd.crosstab(g["country"], g["class_l"]).reindex(columns=L_CLASSES, fill_value=0)
    n = t.sum(axis=1)
    t = t[n >= REPORT_MIN_CELLS]
    n = n[t.index]

    share = t.div(n, axis=0)
    share = share.sort_values(["High", "Medium", "Low", "Not assessable"], ascending=False)

    labels = l_labels()
    y = np.arange(len(share))
    left = np.zeros(len(share))

    for k in ["High", "Medium", "Low", "Not assessable", "No records"]:
        ax.barh(y, share[k], left=left, height=0.8, color=L_COLORS[k], label=labels[k])
        left += share[k].values

    ax.set_yticks(y)
    ax.set_yticklabels([f"{cname(cc)} ({n[cc]})" for cc in share.index],
                       fontsize=7 if len(share) <= 30 else 6)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_ylim(len(share) - 0.5, -0.5)
    ax.set_xlabel("Share of the country's cells")
    ax.spines[["top", "right"]].set_visible(False)

    ax.set_title(f"{lab}: classification L by country ({km} km)\n", loc="left",
                 fontweight="bold")
    ax.text(0, 1.0, f"Countries with at least {REPORT_MIN_CELLS} cells (number of cells); "
            "ranked by share High, then Medium", transform=ax.transAxes, fontsize=8,
            color="#444444", va="bottom")
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.06), ncol=2, fontsize=7,
              frameon=False)


def report_figures():

    """
    The case studies of the milestone report (REPORT_CASES): data volume,
    share of benchmark species found and classification L by country. Saved
    as single panels and as one page with a column per case.
    """

    cases = []

    for group, km, wp in REPORT_CASES:
        realm = GROUP_DEFS[group]["realm"]
        gpkg = GIS / f"gap_{realm}_{km}km.gpkg"
        if group not in GROUPS or not gpkg.exists():
            print(f"  report: {group} ({km} km) not in this run, skipped")
            continue
        g = gpd.read_file(gpkg, layer=group, ignore_geometry=True)
        if "class_l" not in g.columns:
            g["class_l"] = classify_benchmark(g)
        cells = gpd.read_file(GIS / f"cells_{realm}_{km}km.gpkg", ignore_geometry=True)
        grid = Grid(cells, km)
        cases.append((group, km, wp, g, grid, load_countries(grid.extent)))

    if not cases:
        return

    out = REPORT / "figures"
    out.mkdir(parents=True, exist_ok=True)

    def panels(group, km, wp, g, grid, countries):
        lab = glab(group)
        return [
            ("1_data_volume", lambda fig, ax: report_panel_volume(fig, ax, g, grid, countries,
                                                                  lab, km)),
            ("2_L_classes", lambda fig, ax: report_panel_classes(fig, ax, g, grid,
                                                                 countries, lab, km)),
            ("3_L_classes_by_country", lambda fig, ax: report_panel_ranking(fig, ax, g,
                                                                             lab, km)),
        ]

    # Single panels
    for case in cases:
        group, km = case[0], case[1]
        for name, draw in panels(*case):
            fig, ax = plt.subplots(figsize=(7, 6.5) if name != "3_L_classes_by_country"
                                   else (7, 8))
            draw(fig, ax)
            save(fig, out / f"{group}_{km}km_{name}.png")

    # One page: a column per case
    fig = plt.figure(figsize=(7 * len(cases), 20))
    gs = fig.add_gridspec(3, len(cases), height_ratios=[1, 1, 1.3], hspace=0.2, wspace=0.45,
                          top=0.95, bottom=0.05, left=0.12, right=0.97)
    for j, case in enumerate(cases):
        for i, (name, draw) in enumerate(panels(*case)):
            ax = fig.add_subplot(gs[i, j])
            draw(fig, ax)
            if i == 0:
                fig.text(ax.get_position().x0, 0.985, f"{glab(case[0])}: {case[2]}",
                         fontsize=14, fontweight="bold", va="top")
    save(fig, out / "case_studies.png")

    print(f"Report figures: {out}")


# ============================================================
# MAIN
# ============================================================

_LAYERS = {}   # grid and country outlines per (realm, km), cached per process


def map_job(realm, km, group):

    """All maps of one group at one cell size (worker process)."""

    if (realm, km) not in _LAYERS:
        cells = gpd.read_file(GIS / f"cells_{realm}_{km}km.gpkg", ignore_geometry=True)
        grid = Grid(cells, km)
        _LAYERS[realm, km] = (grid, load_countries(grid.extent))

    grid, countries = _LAYERS[realm, km]

    g = gpd.read_file(GIS / f"gap_{realm}_{km}km.gpkg", layer=group, ignore_geometry=True)
    if "class_l" not in g.columns:
        g["class_l"] = classify_benchmark(g)
    maps_for_group(g, grid, group, km, countries)

    # The strata are the same for all groups; drawn once, with the last group
    if km == MAIN_KM[realm] and group == realm_groups(realm)[-1] and "stratum" in g.columns:
        strata_map(g, grid, realm, countries)

    return f"Maps: {realm} {km} km {group}"


def main():

    MAPS.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)

    # Maps: one job per group and cell size, in parallel
    jobs = [
        (realm, km, group)
        for realm in REALMS
        for km in CELL_SIZES_KM
        if (GIS / f"gap_{realm}_{km}km.gpkg").exists()
        for group in realm_groups(realm)
    ]

    with ProcessPoolExecutor(max_workers=GROUP_WORKERS) as ex:
        for msg in ex.map(map_job, *zip(*jobs)):
            print(msg, flush=True)

    # Summary figures (fast)
    fig_list_length()
    fig_classes()
    fig_simulation()
    fig_atlas()
    fig_robustness()
    fig_strata()

    # Milestone report
    report_figures()

    print(f"Figures done: {MAPS}, {FIGS}")


if __name__ == "__main__":
    main()
