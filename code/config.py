"""
Shared settings for the sampling-effort gap analysis (GBIF, Europe).

Covers any set of taxonomic groups (GROUP_DEFS), on land/freshwater or in the
sea, for all downloaded countries or a smaller region (REGIONS).

Which region and groups are run is set by run_gap.py through environment
variables, so every step sees the same choice:

  GAP_REGION   "full" (default), "pilot" or "test"
  GAP_GROUPS   comma-separated group keys (default: DEFAULT_GROUPS)
  GAP_OUT      output folder (default: the repository folder for "full",
               runs/gap_{region} in the repository for the other regions)

Paths outside the repository can be set with environment variables:

  GAP_OCC_DIR  cleaned GBIF occurrences (step 0 only)
  GAP_TRAITS   species habitat flags (step 0 only)
  GAP_ENV_RAW  raw environmental data (default: env/raw in the repository)

All steps read from here, so a run is fully described by this file + the
code. run_gap.py saves a copy of both together with the results.
"""

import os
from pathlib import Path


# ============================================================
# PATHS
# ============================================================

# The repository folder (this file is in code/)
REPO = Path(__file__).resolve().parent.parent

# GBIF inputs, only read by step 0 (not in the repository)
OCC_DIR = Path(os.environ.get("GAP_OCC_DIR")
               or r"D:\beagle\gbif\europe_occurrences\processed\occurrences_clean")

TRAITS = Path(os.environ.get("GAP_TRAITS")
              or r"D:\beagle\gbif\taxon_traits\taxon_traits.parquet")

# Natural Earth countries, shipped with the repository (reference/README.md)
NE_COUNTRIES = REPO / "reference" / "ne_50m_admin_0_countries.zip"

# Raw environmental data, shared between runs (downloaded once by steps 0 and 1)
ENV_RAW = Path(os.environ.get("GAP_ENV_RAW") or REPO / "env" / "raw")


# ============================================================
# REGION
# ============================================================

REGIONS = {
    # Lepidoptera pilot countries: west (DK, NL, DE) and east (PL, CZ)
    "pilot": ["DK", "DE", "NL", "PL", "CZ"],
    # Small, quick test of the code (countries of different size)
    "test": ["DK", "EE", "MT", "CY"],
    # All countries downloaded from GBIF
    "full": sorted(p.stem for p in OCC_DIR.glob("*.parquet")),
}

REGION = os.environ.get("GAP_REGION", "full")

COUNTRIES = REGIONS[REGION]

# The full run writes into the repository's own folders (data/, env/, gis/,
# tables/, maps/, figures/). Smaller regions go to runs/, so they never
# overwrite the full results.
OUT = Path(os.environ.get("GAP_OUT")
           or (REPO if REGION == "full" else REPO / "runs" / f"gap_{REGION}"))

DATA = OUT / "data"
ENV = OUT / "env"
GIS = OUT / "gis"
TABLES = OUT / "tables"
MAPS = OUT / "maps"
FIGS = OUT / "figures"
REPORT = OUT / "milestone-report"


# ============================================================
# GRID
# ============================================================

CRS = "EPSG:3035"

# Everything is clipped to Europe (lon_min, lat_min, lon_max, lat_max).
# This drops e.g. the Canary Islands, Svalbard and Asian Russia.
EUROPE_LONLAT = (-25, 34, 45, 72)

CELL_SIZES_KM = [10, 50]

# Main cell size per realm. Periods, atlas, robustness and strata are only
# run at the main size. Marine data are sparse, so 50 km is the main size.
MAIN_KM = {"land": 10, "marine": 50}

# Land cells: at least 10 % land, and at least half of the land area in the
# region's countries (data from other countries have not been extracted)
MIN_LAND_SHARE = 0.10
MIN_REGION_SHARE = 0.50

# Marine cells: at least 10 % of the cell lies in the EEZ of one of the
# region's countries. Coastal cells can be both land and marine cells.
MIN_EEZ_SHARE = 0.10


# ============================================================
# MARINE REGIONS
# ============================================================

# ISO2 -> ISO3 for the EEZ lookup (Marine Regions uses ISO3, territory level).
# Landlocked countries are left out.
ISO3 = {
    "AL": "ALB", "BA": "BIH", "BE": "BEL", "BG": "BGR", "CY": "CYP", "DE": "DEU",
    "DK": "DNK", "EE": "EST", "ES": "ESP", "FI": "FIN", "FR": "FRA", "GB": "GBR",
    "GR": "GRC", "HR": "HRV", "IE": "IRL", "IS": "ISL", "IT": "ITA", "LT": "LTU",
    "LV": "LVA", "MC": "MCO", "ME": "MNE", "MT": "MLT", "NL": "NLD", "NO": "NOR",
    "PL": "POL", "PT": "PRT", "RO": "ROU", "RU": "RUS", "SE": "SWE", "SI": "SVN",
    "TR": "TUR", "UA": "UKR",
}

MARINE_REGIONS_WFS = "https://geo.vliz.be/geoserver/MarineRegions/wfs"

# Sea basins, used to keep marine neighbourhoods and checklists within
# connected seas (the Baltic is not compared with the North Sea just because
# they are close as the crow flies). IHO sea areas are mapped to basins by
# name; everything else is "North-East Atlantic" (incl. North Sea, Kattegat,
# Skagerrak, Norwegian and Barents Sea), following the MSFD regions.
BASIN_KEYWORDS = {
    "Baltic Sea": ["Baltic", "Bothnia", "Gulf of Finland", "Gulf of Riga"],
    "Mediterranean Sea": ["Mediterranean", "Adriatic", "Aegean", "Ionian", "Tyrrhenian",
                          "Ligurian", "Balearic", "Alboran", "Levantine", "Marmara"],
    "Black Sea": ["Black Sea", "Azov"],
}
BASIN_DEFAULT = "North-East Atlantic"

# Marine neighbours must lie in the same basin
SAME_BASIN = True


# ============================================================
# TAXONOMIC GROUPS
# ============================================================

def sql_list(values):
    return "(" + ", ".join("'" + v.replace("'", "''") + "'" for v in values) + ")"


BUTTERFLY_FAMILIES = [
    "Papilionidae", "Pieridae", "Lycaenidae", "Riodinidae", "Nymphalidae", "Hesperiidae",
]

# GBIF's new (Catalogue of Life based) backbone splits bony fish into
# Teleostei, Chondrostei, Holostei ...; older names are kept for safety
FISH_CLASSES = [
    "Actinopterygii", "Actinopteri", "Teleostei", "Chondrostei", "Holostei", "Cladistii",
    "Elasmobranchii", "Holocephali", "Petromyzonti", "Cephalaspidomorphi", "Myxini",
    "Dipneusti", "Coelacanthi",
]

VERTEBRATE_CLASSES = FISH_CLASSES + ["Aves", "Mammalia", "Amphibia", "Reptilia"]

MARINE_MAMMALS = (
    "(\"order\" in ('Cetacea', 'Sirenia') "
    "or family in ('Phocidae', 'Otariidae', 'Odobenidae'))"
)

SEABIRD_FAMILIES = [
    "Alcidae", "Procellariidae", "Hydrobatidae", "Oceanitidae", "Diomedeidae",
    "Sulidae", "Phalacrocoracidae", "Laridae", "Stercorariidae", "Gaviidae",
]
SEADUCK_GENERA = ["Melanitta", "Somateria", "Polysticta", "Clangula", "Histrionicus"]

# Each group:
#   realm    "land" (land and freshwater cells) or "marine" (EEZ cells)
#   where    S\"L condition on the GBIF columns (kingdom, phylum, class,
#            "order", family, genus)
#   habitat  optional S\"L condition on the trait flags is_marine,
#            is_freshwater, marine_only (applied after the trait join)
#   l_min    min. number of species in an event before it counts as a list
#   label    name used in maps, figures and tables
#   params   optional overrides of DEFAULTS (e.g. a group-specific "high")
#
# Land groups automatically exclude purely marine species (marine_only), and
# marine groups automatically require is_marine (unless marine_flag=False),
# so e.g. "freshwater_fish" = freshwater and diadromous fish, "marine_fish" =
# marine fish. The groups may overlap (e.g. "birds" and "seabirds"); each is
# analysed alone.
GROUP_DEFS = {

    # --- Land and freshwater -------------------------------------------
    "birds": dict(
        realm="land", label="Birds", l_min=5,
        where="class = 'Aves'"),
    "mammals": dict(
        realm="land", label="Mammals (excl. bats)", l_min=2,
        where=f"class = 'Mammalia' and \"order\" <> 'Chiroptera' and not {MARINE_MAMMALS}"),
    "bats": dict(
        realm="land", label="Bats", l_min=2,
        where="\"order\" = 'Chiroptera'"),
    "insects": dict(
        realm="land", label="Insects (excl. Lepidoptera)", l_min=5,
        where="class = 'Insecta' and \"order\" <> 'Lepidoptera'"),
    "butterflies": dict(
        realm="land", label="Butterflies", l_min=3,
        where=f"\"order\" = 'Lepidoptera' and family in {sql_list(BUTTERFLY_FAMILIES)}"),
    "moths": dict(
        realm="land", label="Moths", l_min=5,
        where=f"\"order\" = 'Lepidoptera' and family not in {sql_list(BUTTERFLY_FAMILIES)}"),
    "other_invertebrates": dict(
        realm="land", label="Other invertebrates", l_min=3,
        where="kingdom = 'Animalia' and coalesce(phylum, '') <> 'Chordata' "
              "and coalesce(class, '') <> 'Insecta'"),
    "amphibians": dict(
        realm="land", label="Amphibians", l_min=2,
        where="class = 'Amphibia'"),
    "reptiles": dict(
        realm="land", label="Reptiles", l_min=2,
        where="class = 'Reptilia'"),
    "freshwater_fish": dict(
        realm="land", label="Freshwater fish", l_min=3,
        where=f"class in {sql_list(FISH_CLASSES)}"),
    "vascular_plants": dict(
        realm="land", label="Vascular plants", l_min=10,
        where="phylum = 'Tracheophyta'"),
    "bryophytes": dict(
        realm="land", label="Bryophytes", l_min=5,
        where="phylum in ('Bryophyta', 'Marchantiophyta', 'Anthocerotophyta')"),
    "fungi": dict(
        realm="land", label="Fungi (excl. lichens)", l_min=5,
        where="kingdom = 'Fungi' and coalesce(class, '') not in "
              "('Lecanoromycetes', 'Lichinomycetes', 'Arthoniomycetes', 'Candelariomycetes')"),
    "lichens": dict(
        realm="land", label="Lichens", l_min=5,
        where="class in ('Lecanoromycetes', 'Lichinomycetes', 'Arthoniomycetes', "
              "'Candelariomycetes')"),
    "dragonflies": dict(
        realm="land", label="Dragonflies and damselflies", l_min=3,
        where="\"order\" = 'Odonata'"),
    "grasshoppers": dict(
        realm="land", label="Grasshoppers and crickets", l_min=3,
        where="\"order\" = 'Orthoptera'"),
    "bees": dict(
        realm="land", label="Bees", l_min=3,
        where="family in ('Apidae', 'Andrenidae', 'Halictidae', 'Megachilidae', "
              "'Colletidae', 'Melittidae')"),
    "beetles": dict(
        realm="land", label="Beetles", l_min=5,
        where="\"order\" = 'Coleoptera'"),
    "spiders": dict(
        realm="land", label="Spiders", l_min=3,
        where="\"order\" = 'Araneae'"),
    "molluscs": dict(
        realm="land", label="Molluscs", l_min=3,
        where="phylum = 'Mollusca'"),

    # --- Marine ----------------------------------------------------------
    "marine_fish": dict(
        realm="marine", label="Marine fish", l_min=3,
        where=f"class in {sql_list(FISH_CLASSES)}"),
    "marine_mammals": dict(
        realm="marine", label="Marine mammals", l_min=2, marine_flag=False,
        where=MARINE_MAMMALS),
    "marine_invertebrates": dict(
        realm="marine", label="Marine invertebrates", l_min=5,
        where=f"kingdom = 'Animalia' and coalesce(class, '') not in "
              f"{sql_list(VERTEBRATE_CLASSES)}"),
    "seabirds": dict(
        realm="marine", label="Seabirds", l_min=3, marine_flag=False,
        where=f"class = 'Aves' and (family in {sql_list(SEABIRD_FAMILIES)} "
              f"or genus in {sql_list(SEADUCK_GENERA)})"),
    # Macroalgae and seagrasses (not phytoplankton). The marine flag is missing
    # for most algae in the trait table, so only species flagged as purely
    # freshwater are removed.
    "seaweeds_seagrasses": dict(
        realm="marine", label="Seaweeds and seagrasses", l_min=3, marine_flag=False,
        where="(class in ('Florideophyceae', 'Bangiophyceae', 'Phaeophyceae', 'Ulvophyceae') "
              "or family in ('Zosteraceae', 'Posidoniaceae', 'Cymodoceaceae'))",
        habitat="not (is_freshwater and not is_marine)"),
}

DEFAULT_GROUPS = list(GROUP_DEFS)

GROUPS = [g for g in os.environ.get("GAP_GROUPS", ",".join(DEFAULT_GROUPS)).split(",") if g]

unknown = [g for g in GROUPS if g not in GROUP_DEFS]
if unknown:
    raise ValueError(f"Unknown groups: {unknown}. Choose from {list(GROUP_DEFS)}")


def realm_groups(realm):
    return [g for g in GROUPS if GROUP_DEFS[g]["realm"] == realm]


REALMS = [r for r in ["land", "marine"] if realm_groups(r)]


# ============================================================
# FILTERS (STEP 0)
# ============================================================

SPECIES_RANKS = ["SPECIES", "SUBSPECIES", "VARIETY", "FORM"]

# Fossils, living collections (zoos, butterfly houses) and literature citations
EXCLUDE_BASIS = ["FOSSIL_SPECIMEN", "LIVING_SPECIMEN", "MATERIAL_CITATION"]

# Max. coordinate uncertainty (m). Missing uncertainty is accepted.
MAX_UNCERTAINTY_M = 5000

# Event = dataset x date x 1 km square (there is no observer column)
EVENT_GRAIN_M = 1000

# Dates often used as placeholders for "sometime during the year"
PLACEHOLDER_DATES = [(1, 1), (12, 31)]


# ============================================================
# PERIODS
# ============================================================

PERIOD_MAIN = (2000, 2026)

PERIODS = {
    "2000_2009": (2000, 2009),
    "2010_2019": (2010, 2019),
    "2020_2026": (2020, 2026),
}


# ============================================================
# INDEPENDENT ANCHOR (ANALYSIS D): ATLAS SURVEYS
# ============================================================

# Per group: systematic atlas datasets (before 2000 or without year) -> country.
# Only butterflies have one so far; add more groups here.
ATLAS_DATASETS = {
    "butterflies": {
        "6ef3e630-925e-11da-8900-b8a03c50a862": "PL",  # Distribution Atlas of Butterflies in Poland
        "cb429b64-d789-47bb-a7d8-379657c5e407": "NL",  # Dutch Butterfly Atlas 1995-1999
        "7f513bfc-f762-11e1-a439-00145eb45e9a": "DK",  # Atlas Survey of the Butterflies of Denmark
    },
}

# "Common" atlas species: found in at least this share of the country's atlas cells
ATLAS_COMMON_FREQ = 0.5


# ============================================================
# ENVIRONMENTAL DATA (ANALYSES C AND G)
# ============================================================

# --- Land ---
WORLDCLIM_BIO_ZIP = ENV_RAW / "wc2.1_2.5m_bio.zip"
WORLDCLIM_ELEV_ZIP = ENV_RAW / "wc2.1_30s_elev.zip"

WORLDCLIM_URLS = {
    WORLDCLIM_BIO_ZIP: "https://geodata.ucdavis.edu/climate/worldclim/2_1/base/wc2.1_2.5m_bio.zip",
    WORLDCLIM_ELEV_ZIP: "https://geodata.ucdavis.edu/climate/worldclim/2_1/base/wc2.1_30s_elev.zip",
}

# bio1 annual mean temp., bio4 temperature seasonality, bio5 max. temp. of warmest
# month, bio6 min. temp. of coldest month, bio12 annual precipitation,
# bio15 precipitation seasonality
WORLDCLIM_BIO = [1, 4, 5, 6, 12, 15]

# EarthEnv consensus land cover (Tuanmu & Jetz 2014), % cover per 1 km
LANDCOVER = {
    1: "lc_needleleaf",
    3: "lc_broadleaf",
    4: "lc_mixed_trees",
    5: "lc_shrubs",
    6: "lc_herbaceous",
    7: "lc_cultivated",
    8: "lc_flooded",
    9: "lc_urban",
    12: "lc_water",
}

LANDCOVER_URL = "https://data.earthenv.org/consensus_landcover/without_DISCover/consensus_full_class_{}.tif"

# --- Marine: Bio-ORACLE v3 (Assis et al. 2024), 0.05 degrees, 2000-2019/20 ---
# name -> (ERDDAP dataset, variable, time). "depthsurf" = sea surface,
# "depthmax" = sea bottom.
BIO_ORACLE_ERDDAP = "https://erddap.bio-oracle.org/erddap/griddap"

BIO_ORACLE = {
    "depth_mean": ("terrain_characteristics", "bathymetry_mean", "1970-01-01T00:00:00Z"),
    "depth_min": ("terrain_characteristics", "bathymetry_min", "1970-01-01T00:00:00Z"),
    "depth_max": ("terrain_characteristics", "bathymetry_max", "1970-01-01T00:00:00Z"),
    "sst_mean": ("thetao_baseline_2000_2019_depthsurf", "thetao_mean", "2010-01-01"),
    "sst_range": ("thetao_baseline_2000_2019_depthsurf", "thetao_range", "2010-01-01"),
    "sbt_mean": ("thetao_baseline_2000_2019_depthmax", "thetao_mean", "2010-01-01"),
    "sss_mean": ("so_baseline_2000_2019_depthsurf", "so_mean", "2010-01-01"),
    "sbs_mean": ("so_baseline_2000_2019_depthmax", "so_mean", "2010-01-01"),
    "o2_bottom": ("o2_baseline_2000_2018_depthmax", "o2_mean", "2010-01-01"),
    "chl_mean": ("chl_baseline_2000_2018_depthsurf", "chl_mean", "2010-01-01"),
    "ice_mean": ("siconc_baseline_2000_2020_depthsurf", "siconc_mean", "2010-01-01"),
    "current_mean": ("sws_baseline_2000_2019_depthsurf", "sws_mean", "2010-01-01"),
}

# Share of explained variance retained in the PCA of the environmental variables
ENV_PCA_VARIANCE = 0.90

# Number of environmental strata in analysis G (per realm)
N_STRATA = 8


# ============================================================
# ANALYSIS PARAMETERS
# ============================================================

DEFAULTS = {
    # Min. number of list events before completeness is calculated
    "min_t": 10,
    # Reference cells: at least this many list events and this high completeness
    "ref_min_t": 30,
    "ref_compl": 0.80,
    # Neighbourhood: k nearest reference cells in environmental space within d_max_km
    "k": 10,
    "k_min": 5,
    "d_max_km": 300,
    # Benchmark species: found in at least this share of the neighbourhood's reference cells
    "p_bench": 0.5,
    # Threshold for "high" completeness and "high" share of benchmark species found
    "high": 0.80,
    # Multiplier on the group's l_min (used by the sensitivity analysis)
    "l_min_factor": 1.0,
}


def params_for(group, override=None):

    """DEFAULTS + the group's own overrides + a run-specific override."""

    p = {**DEFAULTS, **GROUP_DEFS[group].get("params", {}), **(override or {})}
    p["l_min"] = max(2, int(round(GROUP_DEFS[group]["l_min"] * p["l_min_factor"])))

    return p


# Sensitivity analysis: each variant changes one or two parameters
ROBUSTNESS = {
    "l_min_low": {"l_min_factor": 0.6},
    "l_min_high": {"l_min_factor": 2.0},
    "min_t_20": {"min_t": 20},
    "ref_compl_070": {"ref_compl": 0.70},
    "ref_compl_090": {"ref_compl": 0.90},
    "k_20": {"k": 20, "k_min": 10},
    "d_max_200": {"d_max_km": 200},
    "d_max_500": {"d_max_km": 500},
    "p_bench_070": {"p_bench": 0.70},
    "high_070": {"high": 0.70},
    "high_090": {"high": 0.90},
}

# Classes in the overall classification. GAP_CLASSES ("gaps") are used in
# the robustness map. "Saturated lists, species missing": the lists look
# complete (high completeness), but many expected species are missing ->
# narrow/targeted recording OR too few lists for Chao2 to be reliable.
CLASSES = [
    "No data",
    "Incidental records only",
    "Cannot be assessed",
    "Poorly surveyed",
    "Partially surveyed",
    "Saturated lists, species missing",
    "Well surveyed",
]

GAP_CLASSES = [
    "No data", "Incidental records only", "Poorly surveyed",
    "Partially surveyed", "Saturated lists, species missing",
]

# Classification L uses only the share of benchmark species found (C), so it
# needs no lists and has no "incidental records" class. Checked in this order:
#   No records      no records in the cell
#   Not assessable  records, but no benchmark species (too few reference cells nearby)
#   High            C >= L_BREAKS[1]
#   Medium          L_BREAKS[0] <= C < L_BREAKS[1]
#   Low             C < L_BREAKS[0]
L_CLASSES = ["No records", "Not assessable", "Low", "Medium", "High"]
L_BREAKS = (0.4, 0.8)


# ============================================================
# MILESTONE REPORT (step 4)
# ============================================================

# Case studies, drawn side by side in milestone-report/figures/:
# (group, cell size in km, work package it informs)
REPORT_CASES = [
    ("moths", 10, "WP1 (sensors)"),
    ("marine_mammals", 50, "WP3 (citizen science)"),
]

# Countries with fewer cells are left out of the country ranking
REPORT_MIN_CELLS = 5


# ============================================================
# SIMULATION (ANALYSIS E)
# ============================================================

SIM_N_CELLS = 60
SIM_REPS = 5
SIM_FRACTIONS = [0.02, 0.05, 0.10, 0.25, 0.50, 1.0]
SIM_NARROW_N_SPECIES = 5
SEED = 42


# ============================================================
# COMPUTING
# ============================================================

DUCKDB_THREADS = 32
DUCKDB_MEMORY = "300GB"

# Step 0 extracts the countries in parallel, each in its own fresh process
# (one long-lived DuckDB process got much slower over time). Threads and
# memory above are shared between the workers.
STEP0_WORKERS = int(os.environ.get("GAP_STEP0_WORKERS", "4"))

# Steps 2 and 3 analyse the groups in parallel (one process per group and
# cell size); most of the work there is single-threaded Python.
GROUP_WORKERS = int(os.environ.get("GAP_GROUP_WORKERS", "8"))


def worker_duckdb(workers):
    """DuckDB threads and memory for each of `workers` parallel processes."""
    memory_gb = int(DUCKDB_MEMORY.upper().rstrip("GB")) // max(1, workers)
    return max(1, DUCKDB_THREADS // max(1, workers)), f"{memory_gb}GB"


DUCKDB_TEMP = OUT / "duckdb_tmp"


# ============================================================
# COUNTRY NAMES (for figures)
# (Türkiye is the country's official English short name)
# ============================================================

COUNTRY_NAMES = {
    "AD": "Andorra", "AL": "Albania", "AT": "Austria", "BA": "Bosnia and Herzegovina",
    "BE": "Belgium", "BG": "Bulgaria", "BY": "Belarus", "CH": "Switzerland",
    "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany", "DK": "Denmark",
    "EE": "Estonia", "ES": "Spain", "FI": "Finland", "FR": "France",
    "GB": "United Kingdom", "GR": "Greece", "HR": "Croatia", "HU": "Hungary",
    "IE": "Ireland", "IS": "Iceland", "IT": "Italy", "LI": "Liechtenstein",
    "LT": "Lithuania", "LU": "Luxembourg", "LV": "Latvia", "MC": "Monaco",
    "MD": "Moldova", "ME": "Montenegro", "MK": "North Macedonia", "MT": "Malta",
    "NL": "Netherlands", "NO": "Norway", "PL": "Poland", "PT": "Portugal",
    "RO": "Romania", "RS": "Serbia", "RU": "Russia", "SE": "Sweden",
    "SI": "Slovenia", "SK": "Slovakia", "SM": "San Marino", "TR": "Türkiye",
    "UA": "Ukraine", "VA": "Vatican City", "XK": "Kosovo",
}
