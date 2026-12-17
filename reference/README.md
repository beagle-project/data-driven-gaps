# reference/

Small external reference data that ship with the repository, so the code can run without downloading them.

| File | Contents | Used by |
|---|---|---|
| `ne_50m_admin_0_countries.zip` | Natural Earth 1:50m Admin 0 – Countries, version 5.1.1 (shapefile, read directly from the zip) | Step 0: building the land cells and the land share of marine cells. Step 4: country outlines on the maps. |

The path is set as `NE_COUNTRIES` in `code/config.py`.

**Source:** [naturalearthdata.com](https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries-2/), downloaded in 2026.

**Licence:** Natural Earth data are in the public domain. Citation is optional: "Made with Natural Earth."
