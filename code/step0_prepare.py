"""
Step 0: Analysis cells and records.

  * Land cells (10 and 50 km, EEA grid, EPSG:3035) for the region's countries
  * Marine cells in the region's EEZs (Marine Regions), with sea basin (IHO)
  * Extracts the selected taxonomic groups from the GBIF country files,
    filters them, defines sampling events (dataset x date x 1 km) and list
    length (number of species of the group in the event). Countries are
    processed in parallel, each in its own process (STEP0_WORKERS).

Output:
  gis/cells_{realm}_{km}km.gpkg        analysis cells per realm (land/marine)
  data/occ/grp={group}/*.parquet       filtered records per group
  tables/step0_filters.csv             number of records after each filter
  tables/step0_records_by_group.csv    records per group and country
  tables/step0_list_length.csv         distribution of list lengths
  tables/species_list.csv              species per group with number of records
"""

import shutil
import time
import urllib.parse
from concurrent.futures import ProcessPoolExecutor, as_completed
import urllib.request

import duckdb
import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import box

from config import *


# ============================================================
# FUNCTION: BASE LAYERS
# ============================================================

def read_countries():

    c = gpd.read_file(NE_COUNTRIES)

    iso = "ISO_A2_EH" if "ISO_A2_EH" in c.columns else "ISO_A2"

    # Only the European part (e.g. not the Dutch Caribbean islands)
    c = c.to_crs("EPSG:4326").clip(box(*EUROPE_LONLAT))

    return c.rename(columns={iso: "iso"})[["iso", "geometry"]].to_crs(CRS)


def wfs_layer(layer, props):

    """European part of a Marine Regions layer (cached in ENV_RAW)."""

    out = ENV_RAW / f"marineregions_{layer}_europe.gpkg"

    if not out.exists():

        query = urllib.parse.urlencode({
            "service": "WFS", "version": "1.0.0", "request": "GetFeature",
            "typeName": f"MarineRegions:{layer}", "outputFormat": "application/json",
            "bbox": ",".join(map(str, EUROPE_LONLAT)),
            "propertyName": ",".join(props + ["the_geom"]),
        })

        tmp = ENV_RAW / f"marineregions_{layer}.json"
        print(f"  downloading Marine Regions {layer} ...")
        urllib.request.urlretrieve(f"{MARINE_REGIONS_WFS}?{query}", tmp)

        g = gpd.read_file(tmp)
        g = g.set_crs("EPSG:4326", allow_override=True).clip(box(*EUROPE_LONLAT))
        g.to_file(out, driver="GPKG")
        tmp.unlink()

    return gpd.read_file(out).to_crs(CRS)


def basin_of(name):

    for basin, words in BASIN_KEYWORDS.items():
        if any(w.lower() in str(name).lower() for w in words):
            return basin

    return BASIN_DEFAULT


# ============================================================
# FUNCTION: ANALYSIS CELLS
# ============================================================

def grid(km, bounds):

    size = km * 1000

    x0, y0, x1, y1 = bounds

    xs = np.arange(np.floor(x0 / size) * size, x1, size)
    ys = np.arange(np.floor(y0 / size) * size, y1, size)

    xx, yy = (a.ravel() for a in np.meshgrid(xs, ys))

    return gpd.GeoDataFrame(
        {
            "cell_code": [f"{km}kmE{int(x // size)}N{int(y // size)}" for x, y in zip(xx, yy)],
            "cx": xx + size / 2,
            "cy": yy + size / 2,
        },
        geometry=[box(x, y, x + size, y + size) for x, y in zip(xx, yy)],
        crs=CRS,
    )


def area_by(cells, polys, key):

    """Area of each polygon class (key) within each cell: cell x key table."""

    # Only cells that touch the polygons, to keep the overlay fast
    hit = cells.iloc[np.unique(polys.sindex.query(cells.geometry, predicate="intersects")[0])]

    inter = gpd.overlay(hit[["cell_code", "geometry"]], polys[[key, "geometry"]],
                        how="intersection", keep_geom_type=True)
    inter["area"] = inter.area

    return inter.groupby(["cell_code", key])["area"].sum().unstack(fill_value=0)


def land_cells(km, countries):

    size = km * 1000

    region = countries[countries["iso"].isin(COUNTRIES)]

    cells = grid(km, region.total_bounds)

    x0, y0, x1, y1 = region.total_bounds
    land = countries.clip(box(x0 - size, y0 - size, x1 + size, y1 + size))

    area = area_by(cells, land, "iso")

    region_cols = [c for c in COUNTRIES if c in area.columns]
    land_area = area.sum(axis=1)

    cells = cells.set_index("cell_code")
    cells["land_share"] = (land_area / size**2).reindex(cells.index).fillna(0)
    cells["region_share"] = (area[region_cols].sum(axis=1) / land_area) \
        .reindex(cells.index).fillna(0)
    cells["country"] = area[region_cols].idxmax(axis=1).reindex(cells.index)

    keep = (cells["land_share"] >= MIN_LAND_SHARE) & (cells["region_share"] >= MIN_REGION_SHARE)

    return cells[keep].reset_index()


def marine_cells(km, countries, eez, iho):

    size = km * 1000

    iso2 = {v: k for k, v in ISO3.items()}

    eez = eez.assign(country=eez["iso_ter1"].map(iso2))
    eez = eez[eez["country"].isin(COUNTRIES)]

    if eez.empty:
        return None

    eez["geometry"] = eez.make_valid()
    eez = eez.dissolve("country").reset_index()
    eez["geometry"] = eez.simplify(200).make_valid()

    cells = grid(km, eez.total_bounds)

    area = area_by(cells, eez, "country")

    cells = cells.set_index("cell_code")
    cells["eez_share"] = (area.sum(axis=1) / size**2).reindex(cells.index).fillna(0)
    cells["country"] = area.idxmax(axis=1).reindex(cells.index)

    cells = cells[cells["eez_share"] >= MIN_EEZ_SHARE]

    # Land share (used as an environmental variable for coastal cells)
    x0, y0, x1, y1 = eez.total_bounds
    land = countries.clip(box(x0 - size, y0 - size, x1 + size, y1 + size))
    cells["land_share"] = (area_by(cells.reset_index(), land, "iso").sum(axis=1) / size**2) \
        .reindex(cells.index).fillna(0)

    # Sea basin: the IHO sea area covering most of the cell; cells outside all
    # IHO areas get the basin of the nearest IHO area
    iho = iho.assign(basin=iho["name"].map(basin_of))
    iho["geometry"] = iho.simplify(500).make_valid()
    iho = iho[iho.geom_type.isin(["Polygon", "MultiPolygon"])]
    b = area_by(cells.reset_index(), iho[["basin", "geometry"]], "basin")
    cells["basin"] = b.idxmax(axis=1).reindex(cells.index)

    missing = cells["basin"].isna()
    if missing.any():
        pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy(
            cells.loc[missing, "cx"], cells.loc[missing, "cy"]), crs=CRS,
            index=cells.index[missing])
        near = gpd.sjoin_nearest(pts, iho[["basin", "geometry"]], how="left")
        cells.loc[missing, "basin"] = near.groupby(level=0)["basin"].first()

    return cells.reset_index()


# ============================================================
# FUNCTION: EXTRACTION AND FILTERING
# ============================================================

def connect(threads=DUCKDB_THREADS, memory=DUCKDB_MEMORY):

    DUCKDB_TEMP.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect()
    con.execute("SET enable_progress_bar = false")
    con.execute(f"SET threads = {threads}")
    con.execute(f"SET memory_limit = '{memory}'")
    con.execute(f"SET temp_directory = '{DUCKDB_TEMP.as_posix()}'")
    con.execute("SET preserve_insertion_order = false")

    return con


def group_sql(group):

    """SQL condition for a group, incl. the automatic habitat rule."""

    d = GROUP_DEFS[group]
    cond = f"({d['where']})"

    if d.get("habitat"):
        cond += f" and ({d['habitat']})"

    if d["realm"] == "land":
        cond += " and not marine_only"
    elif d.get("marine_flag", True):
        cond += " and is_marine"

    return cond


FILTERS = [
    ("Identified to species (or lower)",
     f"specieskey is not null and taxonrank in {sql_list(SPECIES_RANKS)}"),
    ("Recorded as present (not 'ABSENT')",
     "coalesce(occurrencestatus, 'PRESENT') = 'PRESENT'"),
    ("Not fossil, living collection or literature citation",
     f"coalesce(basisofrecord, '') not in {sql_list(EXCLUDE_BASIS)}"),
    (f"Coordinates with uncertainty <= {MAX_UNCERTAINTY_M} m (or unknown)",
     f"x_3035 is not null and y_3035 is not null and "
     f"(coordinateuncertaintyinmeters is null or coordinateuncertaintyinmeters <= {MAX_UNCERTAINTY_M})"),
]


def extract_country(con, cc, taxa):

    """Filters one country file and appends its records to data/occ."""

    f = (OCC_DIR / f"{cc}.parquet").as_posix()

    # Number of records after each filter (only the selected groups)
    sel = [taxa]
    counts = [f"count(*) filter (where {taxa})"]
    for _, cond in FILTERS:
        sel.append(f"({cond})")
        counts.append(f"count(*) filter (where {' and '.join(sel)})")

    n = con.execute(f"select {', '.join(counts)} from read_parquet('{f}')").fetchall()[0]

    # Groups per record (a record can belong to several, e.g. "birds" and "seabirds")
    grp_list = ", ".join(f"case when {group_sql(g)} then '{g}' end" for g in GROUPS)
    placeholders = " or ".join(f"(month = {m} and day = {d})" for m, d in PLACEHOLDER_DATES)

    con.execute(f"""
        create or replace table slim as
        with f as (
            select o.specieskey, o.species, o.family, o.datasetkey, o.countrycode,
                   o.year, o.month, o.day, o.x_3035 as x, o.y_3035 as y,
                   o.kingdom, o.phylum, o.class, o."order", o.genus,
                   coalesce(t.is_marine, false) as is_marine,
                   coalesce(t.is_freshwater, false) as is_freshwater,
                   coalesce(t.is_marine, false) and not coalesce(t.is_terrestrial, false)
                       and not coalesce(t.is_freshwater, false) as marine_only
            from read_parquet('{f}') o
            left join traits t using (specieskey)
            where {' and '.join(sel)}
        ),
        g as (
            select *, unnest(list_filter([{grp_list}], lambda v: v is not null)) as grp,
                   try_strptime(year || '-' || month || '-' || day, '%Y-%m-%d')::date as date
            from f
        )
        select grp, specieskey, species, family, datasetkey, countrycode, year,
            '10kmE' || floor(x / 10000)::bigint || 'N' || floor(y / 10000)::bigint as cell_10km,
            '50kmE' || floor(x / 50000)::bigint || 'N' || floor(y / 50000)::bigint as cell_50km,
            -- Events need a full, valid date that is not a placeholder
            case when date is not null and not ({placeholders}) then
                hash(datasetkey, date,
                     floor(x / {EVENT_GRAIN_M})::bigint, floor(y / {EVENT_GRAIN_M})::bigint)
            end as event_id
        from g
    """)

    # List length = number of species of the group in the event. Distinct
    # (event, species) pairs first: much faster than count(distinct) per event.
    con.execute("""
        create or replace table ev as
        with p as (
            select grp, event_id, specieskey, min(year) as year, count(*) as n
            from slim where event_id is not null
            group by grp, event_id, specieskey
        )
        select grp, event_id, count(*) as ll, sum(n) as n, min(year) as year
        from p group by grp, event_id
    """)

    con.execute("""
        create or replace table out as
        select s.grp, s.specieskey, s.datasetkey, s.countrycode, s.year,
               s.cell_10km, s.cell_50km, s.event_id, e.ll
        from slim s
        left join ev e using (grp, event_id)
    """)

    # One file per group and country (faster than COPY ... PARTITION_BY)
    for (g,) in con.execute("select distinct grp from out").fetchall():
        d = DATA / "occ" / f"grp={g}"
        d.mkdir(parents=True, exist_ok=True)
        con.execute(f"""
            copy (select * exclude (grp) from out where grp = '{g}')
            to '{(d / f"{cc}.parquet").as_posix()}' (format parquet)
        """)

    con.execute("drop table out")

    by_group = con.execute("""
        select grp, countrycode as file_country, count(*) as n_records,
               count(distinct specieskey) as n_species,
               avg((event_id is null)::int) as share_without_event
        from slim group by all
    """).df().assign(file_country=cc)

    species = con.execute("""
        select grp, specieskey, any_value(species) as species, min(family) as family,
               count(*) as n_records
        from slim group by grp, specieskey
    """).df()

    ll = con.execute("""
        with e as (select * from ev where year >= 2000)
        select grp,
            case when ll = 1 then '1' when ll = 2 then '2'
                 when ll <= 4 then '3-4' when ll <= 9 then '5-9'
                 when ll <= 19 then '10-19' when ll <= 49 then '20-49'
                 else '50+' end as list_length,
            count(*) as n_events, sum(n) as n_records
        from e group by all
    """).df().assign(country=cc)

    return n, by_group, species, ll


def extract_worker(cc, taxa):

    """Runs extract_country for one country in a fresh process and DuckDB."""

    t0 = time.time()
    threads, memory = worker_duckdb(STEP0_WORKERS)
    con = connect(threads=threads, memory=memory)
    con.execute(f"""
        create table traits as
        select specieskey, is_marine, is_freshwater, is_terrestrial
        from read_parquet('{TRAITS.as_posix()}')
    """)

    result = extract_country(con, cc, taxa)
    con.close()

    return cc, result, time.time() - t0


# ============================================================
# MAIN
# ============================================================

def main():

    for d in [DATA, GIS, TABLES, ENV_RAW]:
        d.mkdir(parents=True, exist_ok=True)

    print(f"Region '{REGION}': {len(COUNTRIES)} countries; groups: {', '.join(GROUPS)}")

    print("Building analysis cells ...")
    countries = read_countries()

    if "marine" in REALMS:
        eez = wfs_layer("eez", ["mrgid", "geoname", "iso_ter1", "iso_sov1"])
        iho = wfs_layer("iho", ["mrgid", "name"])

    for km in CELL_SIZES_KM:

        # Cell files are reused if they exist (delete gis/cells_*.gpkg to rebuild,
        # e.g. after changing the countries or the cell parameters in config.py)
        if all((GIS / f"cells_{r}_{km}km.gpkg").exists() for r in REALMS):
            print(f"  {km} km: existing cell files reused")
            continue

        if "land" in REALMS:
            c = land_cells(km, countries)
            c.to_file(GIS / f"cells_land_{km}km.gpkg", layer=f"cells_land_{km}km", driver="GPKG")
            print(f"  land {km} km: {len(c)} cells")

        if "marine" in REALMS:
            c = marine_cells(km, countries, eez, iho)
            if c is not None:
                c.to_file(GIS / f"cells_marine_{km}km.gpkg", layer=f"cells_marine_{km}km",
                          driver="GPKG")
                print(f"  marine {km} km: {len(c)} cells "
                      f"({c['basin'].value_counts().to_dict()})")

    print("Extracting and filtering records ...")

    occ_dir = DATA / "occ"
    if occ_dir.exists():
        shutil.rmtree(occ_dir)
    occ_dir.mkdir()

    # Any of the selected groups (without the habitat rule, which needs the traits)
    taxa = "(" + " or ".join(f"({GROUP_DEFS[g]['where']})" for g in GROUPS) + ")"

    # Largest files first, so the small ones fill in at the end
    order = sorted(COUNTRIES, key=lambda c: -(OCC_DIR / f"{c}.parquet").stat().st_size)
    results = {}

    # max_tasks_per_child=1: a new process (and DuckDB) for every country
    with ProcessPoolExecutor(max_workers=STEP0_WORKERS, max_tasks_per_child=1) as ex:
        futures = [ex.submit(extract_worker, cc, taxa) for cc in order]
        for fut in as_completed(futures):
            cc, res, sec = fut.result()
            results[cc] = res
            print(f"  {cc}: {res[0][-1]:>12,} records ({sec / 60:.1f} min, "
                  f"{len(results)}/{len(order)} countries)")

    # Combined in the fixed country order, so the tables do not depend on
    # which worker finished first
    totals = np.zeros(len(FILTERS) + 1, dtype=np.int64)
    by_group, species, ll = [], [], []

    for cc in COUNTRIES:
        n, bg, sp, l = results[cc]
        totals += np.array(n, dtype=np.int64)
        by_group.append(bg)
        species.append(sp)
        ll.append(l)

    labels = ["All records in the selected groups"] + [label for label, _ in FILTERS]
    pd.DataFrame({"filter": labels, "n_records": totals}) \
        .to_csv(TABLES / "step0_filters.csv", index=False, encoding="utf-8-sig")

    by_group = pd.concat(by_group)
    by_group.to_csv(TABLES / "step0_records_by_group.csv", index=False, encoding="utf-8-sig")

    pd.concat(ll).to_csv(TABLES / "step0_list_length.csv", index=False, encoding="utf-8-sig")

    species = pd.concat(species).groupby(["grp", "specieskey"]).agg(
        species=("species", "first"), family=("family", "min"),
        n_records=("n_records", "sum"),
    ).reset_index().sort_values(["grp", "species", "specieskey"])
    species.to_csv(TABLES / "species_list.csv", index=False, encoding="utf-8-sig")

    print("Records per group:")
    print(by_group.groupby("grp")["n_records"].sum().to_string())
    print(f"Done: {totals[-1]:,} records -> {DATA}")


if __name__ == "__main__":
    main()
