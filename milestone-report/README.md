# Where is European biodiversity under-recorded? A data-driven gap analysis of GBIF records

*Milestone report, draft, December 2026. Presents the full set of analyses, but focusses on case studies: moths (WP1, sensors) and marine mammals (WP3, citizen science).*

## Task 8.3. Data driven gap-analysis

This report is a contribution to the first milestone of **BEAGLE WP8**. It maps where biodiversity recording in Europe falls short, so that other work packages can direct new monitoring where it adds most. For example, the gap analysis can help direct sensors in WP1, or voluntary recorders under WP3, to the sites that are likely to contribute most to our knowledge of biodiversity in Europe.

It is the **first round of an annual process**. The analysis is fully scripted in the [GitHub repository](https://github.com/beagle-project/data-driven-gaps) (`code/`, see the main [README](https://github.com/beagle-project/data-driven-gaps/README.md)): a new GBIF download is prepared once (step 0), after which the analysis, maps and figures can be rebuilt with one command. Next year's round will be based on a new download and potentially larger suite of datasets, so the results can be compared year on year.

Please provide input for future data-driven gap analyses as [GitHub issues](https://github.com/beagle-project/data-driven-gaps/issues), including for example recommended datasets or requests for specific analyses.

## What is a data gap?

Gaps can be spatial (places), taxonomic (groups), temporal (periods) or environmental (habitats or conditions). Our full analysis covers 25 taxonomic groups across 47 European countries, on land at 10 km and at sea at 50 km resolution, for 2000–2026. This report focusses on **spatial gaps for two groups chosen with the work packages**: moths, which could related to the nocturnal insect recording devices to be deployed under WP1, and marine mammals, which could guide data collection under WP3 on citizen science.

Importantly, we focus on **gaps** in terms of recording gaps, or gaps in recording effort - **not** the absence of species. We work with 10km and 50km grid cells, which are considered gaps if "benchmark species" (species routinely recorded in environmentally similar, well-recorded cells) appear to be missing. Of course, some cells have no records at all, or have no well-recorded cells nearby. These are reported separately, but are very likely to represent serious data gaps.

The analyses presented here are examples of a much larger set of analyses presented on the [GitHub repository](https://github.com/beagle-project/data-driven-gaps). In-depth analysis include an exploration of the "completeness" of sampling of 10 and 50km grid cells, based on **lists** of a minimum number of species of a given taxon on a given day. Here we focus on failure to record "benchmark species" as we suspect it is more robust to recorder bias (Isaac et al., 2014).

## Data

**Source:** GBIF occurrence downloads, one per country (GBIF `countryCode`), for 47 European countries. **[TODO: download DOIs and download dates.]** BioTIME and other sources are not used in this round.

**Inclusion criteria.** A record is used when it meets all of the following:

| Criterion | Rule |
|---|---|
| Taxon: moths | Order Lepidoptera, excluding the six butterfly families (Papilionidae, Pieridae, Lycaenidae, Riodinidae, Nymphalidae, Hesperiidae); micro- and macro-moths together; purely marine species excluded (trait table) |
| Taxon: marine mammals | Orders Cetacea and Sirenia; families Phocidae, Otariidae and Odobenidae |
| Identification | Identified to species or lower (species, subspecies, variety, form), with a GBIF species key; records are counted at species level |
| Occurrence status | Present (records flagged "ABSENT" are removed) |
| Basis of record | All except fossil specimens, living specimens (zoos, gardens, butterfly houses) and material citations (literature) |
| Coordinates | Present, with a stated uncertainty of at most 5 km, or no uncertainty given |
| Period | Year 2000–2026 |
| Location | Inside an analysis cell: within 25°W–45°E and 34–72°N; land cells have at least 10 % land, mostly in the 47 countries; marine cells have at least 10 % of their area in these countries' Exclusive Economic Zones (EEZ) |

No further coordinate cleaning (for example, removing country centroids or institution coordinates) is applied. Across all 25 groups, these filters keep 1.17 billion of 1.32 billion records (the counts per filter are in `tables/step0_filters.csv`). After all criteria, **53.4 million moth records** (8,627 species) and **0.68 million marine mammal records** (59 species) remain.

**Events:** When choosing well-recorded *reference cells* for effort comparison (next section), records are grouped into **events**: records from the same dataset, date and 1 km square, assumed to represent one visit. Records without a full date, or dated 1 January or 31 December (common placeholders), belong to no event. 

## Methods

The cells are on the EEA reference grid (EPSG:3035). Three measures are used for each group:

1. **Data volume:** The number of records per cell. This shows where data exist, not how thoroughly a cell has been recorded. A cell with many records of a few species still has a large data volume.
2. **Estimated recording effort:** Derived from the share of **benchmark species** found in the cell (C). To define benchmark species for each cell, the analysis takes the 10 environmentally most similar *reference cells* within 300 km. These are cells with at least 30 lists and an estimated species completeness (Chao2) of at least 0.8; at sea, they must also be in the same sea basin. Benchmark species are then taken as the species recorded in at least half of these reference cells, and known from the cell's country (at sea: basin). C is defined as the proportion of benchmark species that are recorded in a given cell. If fewer than 5 reference cells are within reach, the cell is **not assessable**. A version of C was evaluated with some success against independent butterfly atlas surveys (Spearman rho = 0.91; see main README, section 1).
3. **Cell classification:** We assign each cell one class for recording effort, in this order: *No records*; *Not assessable* (records, but no reference cells nearby); *High* (C ≥ 0.8); *Medium* (0.4 ≤ C < 0.8); *Low* (C < 0.4). To explore relative recording effort across countries, countries with at least 5 cells in the analysis are ranked by their share of High cells, then Medium cells.

Maps of C itself (`maps/{km}km_{group}_C1_benchmark_found.png`) are not shown here, but can be found in the [GitHub repository](https://github.com/beagle-project/data-driven-gaps). The maps for every group are in `maps/`, and the number of cells per recording effort class per country are in `tables/L_classes_by_country.csv`. The method, its validation and its sensitivity analysis are described in the main [README](https://github.com/beagle-project/data-driven-gaps/README.md).

## Results

**Figure 1.** Moths at 10 km (left) and marine mammals at 50 km (right), 2000–2026. Top: data volume. Middle: estimated recording effort as a classification, derived from the share of benchmark species found (C). Bottom: classification of recording effort of cells by country.

| Moths (WP1, sensors) | Marine mammals (WP3, citizen science) |
|---|---|
| ![Moths: data volume](figures/moths_10km_1_data_volume.png) | ![Marine mammals: data volume](figures/marine_mammals_50km_1_data_volume.png) |
| ![Moths: classification L](figures/moths_10km_2_L_classes.png) | ![Marine mammals: classification L](figures/marine_mammals_50km_2_L_classes.png) |
| ![Moths: classification L by country](figures/moths_10km_3_L_classes_by_country.png) | ![Marine mammals: classification L by country](figures/marine_mammals_50km_3_L_classes_by_country.png) |

**Moths (10 km).** 57 % of the 88,328 land cells have moth records, but the data are very concentrated: the 10 % of cells with most records hold 92 % of all records. Measured against benchmark species, only **1.6 % of cells are High and 4.7 % Medium**; 34 % are Low, 17 % not assessable and 43 % have no records. Recording is high mainly in the United Kingdom and the Netherlands (31 % of cells High in each), Luxembourg (24 %) and Switzerland (16 %). Elsewhere in western and northern Europe most cells have records but few of the expected species (Low). Large parts of south-eastern Europe cannot be assessed, because there are no well-recorded reference cells within 300 km. Most of Russia, Ukraine and Türkiye has no records.

**Marine mammals (50 km).** Only 26 % of the 3,054 marine cells have records, mostly along the coasts. **2.6 % of cells are High, 3.1 % Medium and 0.6 % Low**; 20 % are not assessable and 74 % have no records. Recording can only be assessed in the North Sea and adjacent waters (Channel, Kattegat, western Baltic, Irish and Celtic Seas), led by Denmark (26 % of cells High), the Netherlands (19 %), Germany (14 %), Sweden and Poland (13 % each). No cell in the Mediterranean, the Black Sea, the Atlantic coasts of Iberia, Iceland or most of Norway can be assessed: there are records, but no well-recorded reference area in the same basin to compare them with.

## Implications for other work packages

- **WP1 (sensors), moths:** Two kinds of candidate area stand out. (1) *Low* cells in countries with good recording nearby (for example Germany, France, Denmark): Within each country, there are usually pockets of land that are not as well-recorded. (2) *Not assessable* regions in south-eastern Europe: sensors there would create the first reference data rather than fill a known shortfall. The cell layer can be ranked within either kind, and combined with the policy relevance of sites (for example Habitats Directive reporting or restoration targets).
- **WP3 (citizen science), marine mammals:** The coasts of the Mediterranean, Black Sea and Atlantic Iberia have records but no assessable reference, which suggests the data exist but are scattered across many small datasets. Coordinated citizen-science recording (sightings, strandings) in a few pilot regions would both fill gaps and create reference areas. In the North Sea region, *Low* and *Medium* cells close to *High* ones show where extra recording effort would have measurable effect.

## Limitations

- **Recorded is not the same as published.** Gaps in GBIF may be gaps in data sharing, not in recording; national schemes that do not publish to GBIF look like gaps.
- **Recording bias.** Reference cells are themselves biased towards accessible, well-studied areas and towards the species recorders favour, and C measures recording relative to them.
- **Taxonomic breadth.** "Moths" combines macro-moths with micro-moths, which are recorded far less often. The median benchmark list for moths has 471 species, against 11 for marine mammals.
- **Grid and thresholds.** Results depend on the cell size, the 300 km search radius for reference cells, the reference cell rules, and the thresholds for classifying cell recording effort (0.4 and 0.8). The sensitivity analysis in the main README tests most of these for the main classification.
- **Offshore records are largely missing.** The data were downloaded per country, so offshore records without a country code are not included; this affects marine mammals in particular. These could be downloaded by area instead of by country.
- **Reference cells are environmentally similar - but only as far as we can tell.** Environmental data at European scales are often satellite derived and not a perfect measure of habitat type and quality.
