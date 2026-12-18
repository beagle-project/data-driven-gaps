# Sampling-effort gap analysis: Europe, 25 taxonomic groups

**Project:** beagle · **Run:** December 2026 · **Area:** the 47 countries downloaded from GBIF (clipped to 25°W–45°E, 34–72°N) · **Grid:** EEA reference grid, 10 and 50 km (EPSG:3035) · **Period:** 2000–2026 · **Data:** GBIF occurrences per country (downloaded September 2026)

This analysis maps *how well* different parts of Europe have been surveyed. It covers 20 groups on land and in freshwater and 5 groups at sea. It identifies where the GBIF data are good enough to be trusted and where the gaps are.

**What is in this repository:** the code, the tables, figures and maps of the full run, the environmental variables per cell (`env/`, without the downloaded raw data), and the run log. The working data in `data/` and `gis/` are not included. Each of these folders has a README that says what goes in it. The analysis (steps 2–4) is meant to be re-run from the output of a preparation step (step 0) that is not distributed yet (section 7).

---

## 1. Main results

**Share of well-surveyed cells** (B and C both high) across the whole area. Land is shown at 10 km and sea at 50 km. "Gaps" are all classes except "Well surveyed" and "Cannot be assessed", including cells without data.

| Group | Species | Records | Cells with data | Reference cells | Well surveyed | Gaps |
|---|---|---|---|---|---|---|
| Birds | 2,001 | 441 M | 78 % | 23,627 | 19.3 % | 81 % |
| Butterflies | 665 | 50 M | 59 % | 9,910 | 9.2 % | 91 % |
| Vascular plants | 40,413 | 204 M | 80 % | 8,021 | 5.0 % | 94 % |
| Dragonflies and damselflies | 193 | 10 M | 48 % | 3,910 | 3.8 % | 96 % |
| Mammals (excl. bats) | 588 | 15 M | 58 % | 3,095 | 2.8 % | 97 % |
| Amphibians | 158 | 3 M | 49 % | 1,774 | 2.7 % | 97 % |
| Grasshoppers and crickets | 1,081 | 5 M | 43 % | 1,798 | 1.8 % | 98 % |
| Bats | 68 | 5 M | 24 % | 1,180 | 1.4 % | 99 % |
| Moths | 8,627 | 53 M | 57 % | 2,188 | 1.2 % | 98 % |
| Reptiles | 390 | 2 M | 49 % | 698 | 1.2 % | 99 % |
| Freshwater fish | 1,066 | 13 M | 38 % | 1,007 | 1.2 % | 99 % |
| Bryophytes | 2,433 | 7 M | 44 % | 1,043 | 0.6 % | 99 % |
| Bees | 1,769 | 5 M | 42 % | 1,008 | 0.5 % | 99 % |
| Molluscs | 4,078 | 3 M | 43 % | 735 | 0.4 % | 99 % |
| Other invertebrates | 20,696 | 9 M | 56 % | 705 | 0.2 % | 99 % |
| Insects (excl. Lepidoptera) | 57,223 | 53 M | 67 % | 945 | 0.1 % | 94 % |
| Beetles | 17,495 | 14 M | 60 % | 615 | 0.1 % | 98 % |
| Lichens | 4,785 | 5 M | 43 % | 272 | 0.1 % | 99 % |
| Fungi (excl. lichens) | 32,268 | 11 M | 54 % | 38 | 0.0 % | 94 % |
| Spiders | 3,479 | 3 M | 45 % | 278 | 0.0 % | 100 % |
| *Sea, 50 km:* | | | | | | |
| Seabirds | 173 | 26 M | 33 % | 675 | 17.1 % | 82 % |
| Marine fish | 1,582 | 3 M | 31 % | 206 | 2.7 % | 92 % |
| Seaweeds and seagrasses | 1,862 | 1 M | 28 % | 181 | 2.5 % | 94 % |
| Marine invertebrates | 17,574 | 7 M | 32 % | 205 | 2.1 % | 92 % |
| Marine mammals | 59 | 0.7 M | 26 % | 79 | 1.3 % | 97 % |

Source: `tables/summary_by_country.csv` (country = "All"). Species counts come from `tables/species_list.csv`.

1. **There is a clear west–east gradient in every group.**
   - **Birds:** 88 % of cells are well surveyed in Denmark and 83 % in the Netherlands. The share falls to 11 % in Poland, 9 % in Italy and 2 % in Romania, Ukraine and Russia.
   - **Other groups:** Only a handful of western European countries have a substantial share of well-surveyed cells: NL, LU, CH, GB, BE and FR.
   - See the table below and `figures/fig1b_well_surveyed_by_country.png`.
2. **The validation checks support the benchmark metric (C) over completeness (B).**
   - **Atlas anchor (D):** The benchmark metric (C) is closely related to the butterfly atlases. Spearman rho is 0.91 overall and 0.87 in Poland. The relationship remains after controlling for the number of records (partial rho = 0.22). Completeness (B) is unrelated to the atlases (rho = 0.01).
   - **Simulation (E):** C drops sharply as data are removed, while B hardly changes. When only the 5 most frequent species are recorded, B is always 1.0, yet no cell is classed as well surveyed.
3. **The "high" threshold (0.8) is too strict for species-rich, hard-to-record groups.** In the simulation with all data kept, only 6–17 % of reference cells are themselves "well surveyed" for fungi, spiders, beetles and insects. Low shares for these groups therefore partly reflect the threshold, not only missing data (section 6).
4. **The sea is only assessed along the coasts.** Only 10 % of the marine 10 km cells and 31 % of the 50 km cells have data. The GBIF files were downloaded per country, so offshore cruise and survey records, which often have no country code, are almost entirely missing (section 6). Seabirds are the only marine group with reasonable coastal coverage.
5. **The gaps are robust.** Across 11 alternative parameter settings, the median share of cells keeping the same gap status as the main analysis is 98–99.7 %. The lowest value for any single group is 86 %, with a "high" threshold of 0.9. See `tables/robustness.csv` and `figures/fig4_sensitivity.png`.

**Share of well-surveyed 10 km cells per country** for selected groups (%), sorted by birds. Microstates (LI, AD, MC, SM, VA) are omitted.

| Country | Birds | Butterflies | Vascular plants | Dragonflies | Mammals | Amphibians |
|---|---|---|---|---|---|---|
| DK | 88 | 53 | 14 | 2 | 14 | 38 |
| LU | 84 | 96 | 64 | 8 | 68 | 44 |
| NL | 83 | 83 | 41 | 65 | 60 | 41 |
| EE | 66 | 5 | 5 | 3 | 2 | 0 |
| PT | 64 | 2 | 0 | 0 | 0 | 3 |
| FR | 62 | 40 | 36 | 22 | 14 | 13 |
| BE | 58 | 51 | 36 | 6 | 13 | 7 |
| CH | 54 | 77 | 55 | 38 | 70 | 57 |
| GB | 49 | 72 | 32 | 38 | 21 | 12 |
| DE | 47 | 20 | 4 | 5 | 3 | 5 |
| SE | 44 | 19 | 7 | 5 | 2 | 4 |
| ES | 44 | 5 | 1 | 1 | 2 | 2 |
| CZ | 36 | 1 | 1 | 0 | 0 | 0 |
| NO | 30 | 3 | 6 | 1 | 3 | 2 |
| IE | 26 | 29 | 0 | 4 | 1 | 0 |
| AT | 23 | 21 | 10 | 2 | 1 | 23 |
| FI | 15 | 9 | 0 | 1 | 0 | 0 |
| PL | 11 | 0 | 0 | 0 | 0 | 0 |
| IT | 9 | 1 | 0 | 0 | 0 | 0 |
| GR, HR, RS, RO, BG, UA, BY, RU etc. | 1–10 | 0 | 0 | 0 | 0 | 0 |
| TR | 0 | 0 | 0 | 0 | 0 | 0 |

---

## 2. Data and scope

**Countries.** All 47 GBIF country downloads (the cleaned per-country files in `OCC_DIR`, `config.py`).
- Everything is clipped to 25°W–45°E and 34–72°N, so Russia and Türkiye are only included west of 45°E. Overseas territories are excluded.
- A cell belongs to the country with the largest land area in it.
- Data from all 47 countries are used, so cells on the borders between them get all their data.

**Groups** are defined in `config.py` (`GROUP_DEFS`). Groups may overlap, and each group is analysed separately.

| Group (key) | Definition | Min. species per list |
|---|---|---|
| Birds (`birds`) | class Aves | 5 |
| Mammals (`mammals`) | Mammalia except bats and marine mammals | 2 |
| Bats (`bats`) | order Chiroptera | 2 |
| Insects (`insects`) | Insecta except Lepidoptera (includes beetles, dragonflies, grasshoppers and bees) | 5 |
| Butterflies (`butterflies`) | Papilionoidea (6 families) | 3 |
| Moths (`moths`) | other Lepidoptera | 5 |
| Other invertebrates (`other_invertebrates`) | Animalia except Chordata and Insecta (includes spiders and molluscs) | 3 |
| Amphibians, reptiles (`amphibians`, `reptiles`) | class Amphibia, Reptilia | 2 |
| Freshwater fish (`freshwater_fish`) | fish classes (Teleostei, Elasmobranchii etc.), excluding purely marine species | 3 |
| Vascular plants (`vascular_plants`) | phylum Tracheophyta | 10 |
| Bryophytes (`bryophytes`) | Bryophyta, Marchantiophyta, Anthocerotophyta | 5 |
| Fungi (`fungi`) | kingdom Fungi except the lichen classes | 5 |
| Lichens (`lichens`) | Lecanoromycetes, Lichinomycetes, Arthoniomycetes, Candelariomycetes | 5 |
| Dragonflies, grasshoppers, beetles, spiders (`dragonflies`, `grasshoppers`, `beetles`, `spiders`) | order Odonata, Orthoptera, Coleoptera, Araneae | 3 / 3 / 5 / 3 |
| Bees (`bees`) | 6 bee families (Apidae, Andrenidae, Halictidae, Megachilidae, Colletidae, Melittidae) | 3 |
| Molluscs (`molluscs`) | phylum Mollusca | 3 |
| Marine fish (`marine_fish`) | fish classes with the marine flag | 3 |
| Marine mammals (`marine_mammals`) | Cetacea, Sirenia, Phocidae, Otariidae, Odobenidae | 2 |
| Marine invertebrates (`marine_invertebrates`) | Animalia except vertebrate classes, with the marine flag | 5 |
| Seabirds (`seabirds`) | 10 seabird families (auks, petrels, gannets, cormorants, gulls, skuas, divers etc.) and the sea ducks | 3 |
| Seaweeds and seagrasses (`seaweeds_seagrasses`) | Florideophyceae, Bangiophyceae, Phaeophyceae, Ulvophyceae, Zosteraceae, Posidoniaceae, Cymodoceaceae | 3 |

**Habitat flags** come from a species traits table (`TRAITS` in `config.py`).
- The land groups exclude purely marine species.
- The marine groups require the marine flag, with three exceptions that are defined taxonomically instead:
  - Marine mammals.
  - Seabirds: the birds' marine flag is too broad, because it also includes waders and herons.
  - Seaweeds: algae usually lack the flag. Only species flagged as purely freshwater are removed.
- GBIF's `organism_group` is not used, because it places bony fish (Teleostei) under "Other animals".

**Filters** (`tables/step0_filters.csv`):

| Filter | Records |
|---|---|
| All records in the 25 groups | 1,320,729,936 |
| Identified to species (or lower) | 1,263,707,776 |
| Recorded as present (not "ABSENT") | 1,241,424,495 |
| Not fossil, living collection or literature citation | 1,232,660,426 |
| Coordinate uncertainty ≤ 5 km (or unknown) | 1,165,949,127 |

---

## 3. Method

### Units
- **Cells:** EEA grid at 10 and 50 km.
  - **Land cells** have at least 10 % land.
  - **Marine cells** have at least 10 % of their area in one of the countries' EEZs (Marine Regions).
  - **Sea basins:** each marine cell gets a basin based on the IHO sea areas. The basins are the North-East Atlantic (incl. the North Sea, Kattegat and Skagerrak, as in the MSFD), the Baltic Sea, the Mediterranean Sea (incl. the Sea of Marmara) and the Black Sea.
  - **Main resolution:** 10 km on land and 50 km at sea, because marine data are sparse.

#### Events and lists

Completeness (analysis B) and the reference cells (analysis C) need *sampling units*: repeated visits to a cell, each with the set of species recorded on that visit. Incidence-based estimators such as Chao2 (Chao 1987; Chao et al. 2014) count how many species were seen on only one or two of those units. Biological recording schemes have a natural unit for this: the *list* or *checklist*, meaning everything one recorder noted at one place on one day. The number of species on it (the *list length*) is widely used as a measure of how thoroughly a visit was recorded. Short lists are mostly casual records of single notable species; long lists come from systematic recording (Szabo et al. 2010; van Strien et al. 2013; Isaac & Pocock 2015).

GBIF stores single records, not visits, and has no observer field. The analysis therefore rebuilds visits in two steps:

- **Event:** all records from the same **dataset**, on the same **date**, in the same **1 km square** (`EVENT_GRAIN_M` in `config.py`). This stands in for "one recorder, one place, one day". Records without a full date, or dated 1 January or 31 December (common placeholders for an unknown date), belong to no event.
- **List:** an event in which at least the group's minimum number of species were recorded (*Min. species per list* in the table in section 2, `l_min` in `config.py`). Events are shared by all groups, but list length is counted per group. For example, an event with 30 bird species and 1 butterfly is a bird list (30 ≥ 5), but not a butterfly list (1 < 3).

All records count towards the data volume (analysis A). Only lists count as sampling units for completeness (B) and for choosing reference cells (C), so that incidental records do not make a cell look more thoroughly surveyed than it is. How list lengths are distributed per group and country is in `tables/step0_list_length.csv`.

### Analyses
- **A – Data volume:** records, species, lists, datasets and years per cell. These measure how much data a cell has, not how much recording effort went into it: C is the estimate of recording effort.
- **B – Completeness:** each list in a cell is treated as a sampling unit.
  - Chao2 estimates the total species richness from the number of species seen on exactly 1 or 2 lists.
  - Completeness = observed species / Chao2.
  - It is only calculated for cells with at least 10 lists. Sample coverage (Chao et al. 2014) is calculated as well.
  - **What B can and cannot show.** Chao2 only estimates the species that the recorders in a cell were *able or willing* to record, because it extrapolates from the lists themselves. Suppose every list in a cell has the same 15 common species, from a monitoring transect, a recorder who only notes common species, or a scheme that targets a few species. Then almost no species are seen on just one or two lists, Chao2 is close to 15, and B is close to 1. B is high even if the cell holds 40 species, because the other 25 never appear on any list. So a high B means the *kind* of recording done in the cell has levelled off (no new species with more lists). It does not mean the cell's fauna or flora has been recorded. Analysis C checks this by comparing the cell with well-surveyed neighbours.
- **C – Benchmark species found:**
  1. **Reference cells** are cells with at least 30 lists and completeness ≥ 0.8.
  2. For each cell, the method takes the 10 environmentally most similar reference cells within 300 km. Similarity is distance in a PCA of the environmental variables. At sea, the reference cells must be in the same basin. If fewer than 5 reference cells are available, the cell cannot be assessed.
  3. **Benchmark species** are species found in at least 50 % of these neighbours that are also known from the cell's country (on land) or basin (at sea).
  4. **C** is the share of benchmark species recorded in the cell.

  C picks up narrow or targeted recording, which B misses.
- **Classification** combines B and C, with a threshold of 0.8 for "high":

  | Class | Rule |
  |---|---|
  | No data | no records |
  | Incidental records only | fewer than 10 lists |
  | Cannot be assessed | no benchmark species (too few reference cells nearby) |
  | Well surveyed | B ≥ 0.8 and C ≥ 0.8 |
  | Saturated lists, species missing | B high, C low (narrow recording or too few lists) |
  | Partially surveyed | B low, C high |
  | Poorly surveyed | B and C both low |

- **Classification L** uses C alone. It needs no lists, so cells with only incidental records still get a class, and each cell falls into exactly one class (the rules are checked in this order; thresholds in `L_BREAKS` in `config.py`):

  | Class | Rule |
  |---|---|
  | No records | no records in the cell |
  | Not assessable | records, but no benchmark species (too few reference cells nearby) |
  | High | C ≥ 0.8 |
  | Medium | 0.4 ≤ C < 0.8 |
  | Low | C < 0.4 |

  Cells without records are "No records" even when they have benchmark species. On the C maps they score 0.

- **D – Atlas anchor:** the share of the common species in older atlas surveys that has been recorded again in recent data. This is an independent test of C. It is only available for butterflies (PL, NL and DK; the Danish atlas did not survive the filters).
- **E – Simulation:** in 60 reference cells per group, data are removed artificially (2–50 % of events kept), or only the 5 most frequent species are kept. This tests whether B and C detect the degradation.
- **F – Periods:** the classification for 2000–09, 2010–19 and 2020–26, using the benchmark species from the main period.
- **G – Environmental strata:** k-means on the environmental PCA, with 8 strata per realm. It shows whether certain environments are systematically under-surveyed.
- **Sensitivity:** 11 alternative settings of the minimum list length (× 0.6 and × 2), the reference cell requirements, k, the search radius (200 and 500 km), the benchmark share (0.7) and the "high" threshold (0.7 and 0.9).

### Environmental variables
- **Land:**
  - WorldClim 2.1: bio1, 4, 5, 6, 12 and 15, plus elevation (mean and range).
  - EarthEnv consensus land cover: 9 classes.
- **Sea:**
  - Bio-ORACLE v3: depth (mean and range), surface and bottom temperature, surface and bottom salinity, bottom oxygen, chlorophyll, sea ice and current speed.
  - The share of land in the cell.
- The variables capture the Baltic's low salinity (about 8 versus 34 in the North Sea) and the Black Sea's anoxic depths. See `tables/G_strata_environment.csv`.

---

## 4. Maps and figures

**Maps** are in `maps/` and named `{km}km_{group}_{code}.png`, e.g. `10km_birds_K_classes.png`. There are maps for all 25 groups.

| Code | Content |
|---|---|
| A1_records | Number of records (log scale) |
| A2_species | Number of species |
| A3_lists | Number of lists |
| B1_completeness | Completeness (B) |
| B2_coverage | Sample coverage |
| C1_benchmark_found | Share of benchmark species found (C) |
| C2_n_benchmark | Number of benchmark species |
| C3_neighbours_other_country | Share of the cell's reference cells located in another country |
| C4_reference_cells | Reference cells |
| D1_atlas_species_refound | Share of common atlas species re-found (butterflies only) |
| F1_classes_by_period | Classification per period |
| F2_n_periods_well_surveyed | Number of periods in which the cell is well surveyed |
| K_classes | Overall classification (B and C) |
| L_classes | Classification L (C only) |
| L_classes_by_country | Share of each country's cells per class L, countries ranked (main resolution only) |
| R1_robust_gaps | Share of the 12 parameter settings in which the cell is a gap |

- **Map resolution:**
  - The full set of maps is made at the main resolution: 10 km on land and 50 km at sea.
  - At the other resolution, only A1, B1, C1, K and L_classes are made.
- **Environmental strata** are the same for all groups, so there is one map per realm: `10km_land_G1_environmental_strata.png` and `50km_marine_G1_environmental_strata.png`.
- **Circular edges on the C maps.** Groups with few reference cells, such as amphibians and bats, show circular edges on C1/C2. These come from the 300 km search radius. Cells more than 300 km from at least 5 reference cells cannot be assessed. Inside the radius, cells with few candidates share the same neighbours, which gives arcs in the number of benchmark species.

**Figures** (`figures/`):

| Figure | Content |
|---|---|
| `fig0_list_lengths` | List lengths per group |
| `fig1_classes_by_group` | Class distribution per group |
| `fig1b_well_surveyed_by_country` | Share of well-surveyed cells per country and group (heatmap) |
| `fig2_simulation` | The simulation per group |
| `fig3_atlas_vs_benchmark_butterflies` | The atlas anchor |
| `fig4_sensitivity` | The sensitivity analysis (heatmap) |
| `fig5_environmental_strata_land`, `fig5_environmental_strata_marine` | Representativeness per environmental stratum |

**Milestone report** (`milestone-report/`): the report text (`README.md`) and its figures for the case studies in `REPORT_CASES` (`config.py`): per case `{group}_{km}km_1_data_volume`, `_2_L_classes` and `_3_L_classes_by_country`, and `case_studies.png` with all cases side by side.

---

## 5. Files

```
├── README.md                    this document
├── run_log.json                 times, parameters, package versions and input files
├── code/                        the code (section 7)
├── data/                        not in the repository (see data/README.md)
│   ├── occ/grp={group}/           filtered records per group and country (parquet, 15 GB)
│   └── bench_*.parquet            benchmark species per cell
├── env/                         see env/README.md
│   ├── env_{realm}_{km}km.parquet environmental variables per cell (in the repository)
│   └── raw/                       not in the repository: downloaded raw environmental data
├── gis/                         not in the repository (see gis/README.md)
│   ├── cells_{realm}_{km}km.gpkg  analysis cells
│   └── gap_{realm}_{km}km.gpkg    results, one layer per group
├── reference/                   Natural Earth countries (see reference/README.md)
├── runs/                        not in the repository: runs for the pilot and test regions
├── maps/                        maps
├── figures/                     figures
├── milestone-report/            milestone report and its figures (section 4)
└── tables/                      tables (CSV)
```

**GIS layers** (`gis/gap_*.gpkg`, one layer per group key) have these columns:

| Column | Meaning |
|---|---|
| `cell_code`, `country`, `basin` | cell, country and sea basin (marine only) |
| `n_records`, `n_species`, `n_datasets`, `n_years`, `n_events` | data volume (A), 2000–2026 |
| `n_list_events`, `s_lists`, `q1`, `q2`, `chao2`, `completeness`, `coverage` | lists and completeness (B) |
| `is_ref` | reference cell |
| `n_bench`, `n_bench_found`, `bench_found` | benchmark species and share found (C) |
| `n_ref_within_dmax`, `n_neighbours`, `neighbour_foreign_share`, `neighbour_env_dist`, `neighbour_geo_dist_km` | diagnostics for the neighbourhood |
| `class` | overall classification (K) |
| `class_l` | classification L (C only) |
| `*_2000_2009`, `*_2010_2019`, `*_2020_2026`, `n_periods_well` | periods (F) |
| `atlas_*` | atlas anchor (D, butterflies only) |
| `gap_robust_share` | share of parameter settings in which the cell is a gap |
| `stratum` | environmental stratum (G) |

The period, atlas, robustness and stratum columns only exist at the main resolution.

**Tables** (`tables/`):

| File | Content |
|---|---|
| `summary_by_country.csv` | key figures per group, cell size and country |
| `classes_by_country.csv` | number of cells per class, for the main run and each sensitivity variant (`run`) |
| `L_classes_by_country.csv` | number of cells per class L (main run) |
| `robustness.csv` | agreement between each sensitivity variant and the main analysis |
| `D_atlas_correlations.csv` | Spearman and partial correlations between the metrics and the atlas anchor |
| `E_simulation.csv`, `E_simulation_summary.csv` | simulation results |
| `G_strata_environment.csv`, `G_strata_representation.csv` | environment and share well surveyed per stratum |
| `env_pca_loadings_{realm}_{km}km.csv` | PCA loadings of the environmental variables |
| `step0_*.csv`, `species_list.csv` | filters, records per group and country file, list lengths, species lists |

**Raw environmental data** (WorldClim, EarthEnv, Bio-ORACLE and Marine Regions) go in `env/raw/` (or the folder in `GAP_ENV_RAW`) and are shared by all runs. They are only needed to re-run steps 0 or 1. Most are downloaded on first use, but the EarthEnv land cover has to be downloaded by hand (`env/README.md`).

---

## 6. Caveats and suggested next steps

**Caveats**
- **Gaps in GBIF are not necessarily gaps in knowledge.** Eastern and southern Europe share far fewer data with GBIF than north-western Europe. Much of the gradient reflects data that exist nationally but have not been shared.
- **Offshore marine data are missing.** The files were downloaded per country (GBIF `countryCode`).
  - Large marine datasets from cruises and surveys, such as ICES trawl surveys and ESAS seabird counts, often have no country code and are therefore missing.
  - For example, the empty North Sea cells had only about 60,000 fish records across all 47 files.
  - The marine results therefore mainly show coastal coverage. Records outside the countries' EEZs are not included either.
- **Türkiye has very few data:** 0.6 M records in total, concentrated in about 265 of the country's 7,968 cells. The download should be checked for completeness.
- **Marine cells overlap with land.** Coastal marine cells are on the same grid as the land cells. The habitat flags are therefore what keeps land and marine species apart, and for seaweeds the separation is only taxonomic.
- **"High" = 0.8 for every group.** For fungi, spiders, beetles, insects and moths, even the reference cells rarely reach this level. The share of well-surveyed cells is therefore not directly comparable between groups.
- **Broad groups are heterogeneous.** "Insects" and "Other invertebrates" cover taxa recorded with very different methods, and the results are driven by the most recorded orders. Use the narrower groups (dragonflies, bees, beetles etc.) where possible.
- **Observer identity is missing, and coordinates are often only precise to 1–5 km.** Events are therefore an approximation of real visits.
- **Licences.** Check the licence terms of WorldClim, EarthEnv, Bio-ORACLE, Marine Regions and the GBIF datasets before publication, and cite GBIF with a download DOI.

**Suggested next steps**
1. **Calibrate the "high" threshold per group,** e.g. as the 10th percentile of C in the reference cells.
2. **Make a supplementary marine download** from GBIF, filtered by polygon (EEZ or sea basin) instead of country code.
3. **Add seabed type** from EMODnet Seabed Habitats as an environmental variable, especially for benthic invertebrates and seaweeds.
4. **Add independent anchors for more groups,** e.g. national bird atlases (EBBA2), IUCN range maps and monitoring schemes with known effort.
5. **Check Türkiye** and any other countries with conspicuously few data.
6. **Consider a softer neighbourhood** (distance-weighted instead of a hard 300 km cut-off) to avoid the circular edges on the C maps.

---

## 7. Reproduction

The code is in `code/`. Set up the conda environment once:

```
conda env create -f code/environment.yml
conda activate beagle_gap
```

### How the code is meant to be used

The pipeline has two parts:

1. **Step 0 (preparation)** turns the GBIF downloads into the analysis data. It is the only step that reads the GBIF inputs, which are large and not in this repository, and it is **not expected to be re-run by users**.
2. **Steps 1–4 (analysis)** only read step 0's output and rebuild everything else: environmental variables, analyses, simulation, tables, maps and figures. This is the part to re-run when you change parameters in `code/config.py`.

| Step 0 reads (not in the repository) | Setting | Step 0 writes (needed by steps 1–4) |
|---|---|---|
| Cleaned GBIF occurrences, one parquet file per country | `OCC_DIR` / `GAP_OCC_DIR` | `data/occ/grp={group}/*.parquet` (about 15 GB) |
| Species habitat flags (`taxon_traits.parquet`) | `TRAITS` / `GAP_TRAITS` | `gis/cells_{realm}_{km}km.gpkg` (about 40 MB) |

Steps 0 and 4 also read the Natural Earth countries in `reference/`, which are in the repository.

**Step 1 is optional too.** It only builds the environmental variables per cell (`env/env_{realm}_{km}km.parquet`, about 15 MB in all) from several GB of public rasters. These files are in the repository, so steps 2–4 can be run without the raw data. Re-run step 1 only to rebuild the variables from the sources; see `env/README.md` for what it downloads. The EarthEnv land-cover server now blocks scripted downloads, so those nine files have to be downloaded by hand in a browser.

> **The step 0 output is not distributed yet.** Until it is, steps 2–4 can only be re-run by someone who already has `data/occ/` and `gis/cells_*.gpkg`. The tables, figures and maps of the full run are in this repository.

### Running steps 2–4

With the step 0 output in `data/occ/` and `gis/`, run from the repository folder:

```
python -u code/run_gap.py --steps 2 3 4
```

This rewrites `data/bench_*`, `gis/gap_*`, `tables/`, `maps/`, `figures/` and `run_log.json` in the repository folder. `git status` then shows which results changed. Add `1` to `--steps` to rebuild `env/` from the raw data as well.

Other options:

```
python -u code/run_gap.py --groups birds amphibians --steps 2 3 4     # selected groups
python -u code/run_gap.py                                             # all steps, incl. step 0 (needs the GBIF inputs)
python -u code/run_gap.py --region test                               # DK, EE, MT and CY into runs/gap_test (quick code check; needs the GBIF inputs)
```

### Folders and paths

- **Output folder:** the full region (the default) writes into the repository's own folders. The smaller regions (`pilot`, `test`) write to `runs/gap_{region}/`, which is not tracked, so they never overwrite the full results. To use another folder, pass `--out <folder>` or set `GAP_OUT`.
- **Paths outside the repository** can be set with environment variables, without editing the code:

  | Variable | Default | Used by |
  |---|---|---|
  | `GAP_OCC_DIR` | the original author's GBIF folder | step 0 |
  | `GAP_TRAITS` | the original author's traits file | step 0 |
  | `GAP_ENV_RAW` | `env/raw/` in the repository | steps 0 and 1 (raw rasters and Marine Regions layers, several GB; see `env/README.md`) |

- **Same groups:** steps 1–4 must be run with the same groups as step 0.
- **Cell files:** step 0 reuses the files in `gis/` if they exist. Delete them if the countries or cell parameters change. Building them from scratch takes about 45 minutes.

| Step | Script | Content | Time (this run) |
|---|---|---|---|
| 0 | `step0_prepare.py` | Cells, extraction, filters, events | 15 min |
| 1 | `step1_environment.py` | Environmental variables per cell | 1 min |
| 2 | `step2_analyses.py` | Analyses A, B, C, D, F, G, classification and sensitivity | 42 min |
| 3 | `step3_simulation.py` | Analysis E | 7 min |
| 4 | `step4_maps.py` | Maps and figures | 1 min |

- **Machine:** 36 cores and 512 GB RAM.
- **Parallel processes:** set in `config.py` with `STEP0_WORKERS` (4) and `GROUP_WORKERS` (8), or with the environment variables `GAP_STEP0_WORKERS` and `GAP_GROUP_WORKERS`.
- **Parameters and functions:** all analysis parameters are in `config.py`, and the analysis functions are in `gap_lib.py`.
- **Random draws:** the simulation (E) seeds each group's random generator with the group key, so renaming a group changes its sample of cells.

---

## 8. References

- Assis, J. et al. (2024). Bio-ORACLE v3.0. Pushing marine data layers to the CMIP6 Earth System Models of climate change research. *Global Ecology and Biogeography* 33: e13813.
- Chao, A. (1987). Estimating the population size for capture-recapture data with unequal catchability. *Biometrics* 43: 783–791.
- Chao, A. et al. (2014). Rarefaction and extrapolation with Hill numbers: a framework for sampling and estimation in species diversity studies. *Ecological Monographs* 84: 45–67.
- Fick, S.E. & Hijmans, R.J. (2017). WorldClim 2: new 1-km spatial resolution climate surfaces for global land areas. *International Journal of Climatology* 37: 4302–4315.
- Flanders Marine Institute (2023). Maritime Boundaries Geodatabase (EEZ) and IHO Sea Areas. marineregions.org.
- Isaac, N.J.B. & Pocock, M.J.O. (2015). Bias and information in biological records. *Biological Journal of the Linnean Society* 115: 522–531.
- Szabo, J.K., Vesk, P.A., Baxter, P.W.J. & Possingham, H.P. (2010). Regional avian species declines estimated from volunteer-collected long-term data using List Length Analysis. *Ecological Applications* 20: 2157–2169.
- Tuanmu, M.-N. & Jetz, W. (2014). A global 1-km consensus land-cover product for biodiversity and ecosystem modelling. *Global Ecology and Biogeography* 23: 1031–1045.
- van Strien, A.J., van Swaay, C.A.M. & Termaat, T. (2013). Opportunistic citizen science data of animal species produce reliable estimates of distribution trends if analysed with occupancy models. *Journal of Applied Ecology* 50: 1450–1458.

The references are given to the best of our knowledge. Check the details before citing.
