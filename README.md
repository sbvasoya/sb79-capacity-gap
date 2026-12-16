# How Much Will Actually Get Built? SB 79's Housing Capacity Gap Near Transit

**CYPLAN 101, Group 27, MTC Project 3**<br>
Rohan Kosalge, Abhishek Dandekar, Bhairavi Senthilkumar, Suhani Vasoya

**Website:** https://sbvasoya.github.io/sb79-capacity-gap/ (GitHub Pages, served from `index.html` at the repo root)

## Research question
Within SB 79 Transit-Oriented Development (TOD) zones in Alameda County, how much legal housing capacity does SB 79 create? How is that capacity distributed across transit tiers and MTC Equity Priority Communities (EPCs)? And what share of it sits on parcels with characteristics associated with near-term redevelopment (soft-site capacity), indicating where realistic yield is likely to concentrate?

We distinguish **capacity** (units SB 79 legally allows) from **yield** (units likely to be built). Soft-site capacity is a first yield indicator, not a forecast. We also distinguish **gross** capacity (everything SB 79 allows) from **net** capacity (only what SB 79 adds beyond current zoning).

*Scope change for the final:* we narrowed the study area from Alameda and Santa Clara to **Alameda County only**. The current-zoning data we received from MTC covers Alameda only, and Santa Clara parcels would need a different assessor source.

## Status (midterm, Nov 2026)
- [x] Project proposal
- [x] County-wide pipeline for Alameda County in EPSG:3310 (`notebooks/01_data_cleaning.ipynb`)
- [x] Gross SB 79 capacity by tier and distance band
- [x] Equity Priority Community overlay
- [x] Soft-site and recent-activity indicators
- [x] Exploratory charts (`notebooks/02_eda.ipynb`)
- [x] Net capacity beyond current zoning, using MTC's pre-release Alameda zoning (`notebooks/03_zoning_uplift.ipynb`)
- [ ] ~~Santa Clara County parcels~~ (dropped: scope narrowed to Alameda)
- [ ] Net of existing units (no unit counts in our data; stated as a limitation)
- [ ] Soft-site threshold sensitivity (0.3 / 0.5 / 1.0)
- [ ] Station-area summary and four typologies (Tier 1/2 × EPC/non-EPC)
- [ ] *Stretch:* HCD APR Table A2 permits (2018–2025) as a historical baseline

Set aside for now: the 511 GTFS service-frequency index (the SB 79 tier stands in for transit quality).

## Method
1. **Load.** Read MTC SB 79 TOD zones and EPC tracts. Read Alameda County parcels using the union of TOD zones as a spatial mask (the parcel file is >1 GB), keeping `APN`, `UseCode`, `Land`, `Imps`, `LatestDocu`, `SitusCity`. Reproject everything to **EPSG:3310** (California Albers).
2. **Filter parcels.**
   - Drop duplicate geometries and parcels with zero land *and* improvement value (exempt / public land): 71,742 → 50,157
   - Drop ineligible use codes (industrial, institutional, condos/co-ops, deed-restricted affordable and a few specific codes): 50,157 → 47,512
   - Keep only Alameda (FIPS 001) and Santa Clara (FIPS 085) EPC tracts: 353 → 170
3. **Join to TOD zones.** Each parcel's representative point is joined to the TOD zones (`within`). Where zones overlap, the most permissive density is kept.
4. **Gross capacity** = floor(acres × SB 79 density standard). Parcels with fewer than 5 allowed units are dropped (SB 79 minimum project size).

   | Tier | 200 ft | ¼ mile | ½ mile |
   |---|---|---|---|
   | Tier 1 | 160 du/ac | 120 du/ac | 100 du/ac |
   | Tier 2 | 140 du/ac | 100 du/ac | 80 du/ac |

5. **EPC overlay.** Each TOD parcel's representative point is joined to EPC tracts, giving `epc_class` (Not EPC / High / Higher / Highest) and `is_epc`.
6. **Yield indicators.**
   - `soft_site`: improvement value < 50% of land value
   - `recent_activity`: latest recorded document in 2016 or later
7. **Join to current zoning.** Each TOD parcel's representative point is joined to MTC's pre-release zoning polygons (`within`): 43,126 of 43,130 parcels match. The file uses placeholders instead of NaN (`-5555` = refer to code, `-9999` = not regulated); we keep these as a `zoning_status` instead of guessing a value.
8. **Drop industrial-zoned parcels.** SB 79 only applies to sites zoned for residential, mixed-use or commercial development: 43,130 → 42,999.

Output: `data/processed/parcels_tod_clean.parquet`.

**Net capacity** (`notebooks/03_zoning_uplift.ipynb`): `net_units` = floor(acres × max(0, SB 79 density − current max density)), only where a max density is recorded (22,577 parcels). `net_units_lo` / `net_units_hi` are bounds that treat unknown zoning as adding nothing / adding the full gross capacity.

## Early results (Alameda County)
- **42,999** eligible parcels in TOD zones, with **673,290** allowed units in total (Tier 1: 460,968; Tier 2: 212,322). About half the parcels (50.4%) fall in an EPC.
- Most capacity sits in the ½-mile bands rather than next to stations.
- EPC capacity leans much more on Tier 2 than non-EPC capacity does. Tier 2's share of allowed units is 11% outside EPCs, 47% in High, 76% in Higher and 64% in Highest EPCs.
- Only **12.0%** of allowed units sit on soft sites. The share is lower in EPCs: 13.7% outside EPCs, 13.5% in High, 7.0% in Higher and 8.4% in Highest.
- **Net capacity:** where current zoning records a max density (22,577 parcels), SB 79 adds 126,886 of its 265,127 allowed units (48%); the rest is already allowed. Countywide, net capacity is between 126,886 and 535,049 units, because current density is missing for about half the parcels.

## Data sources

| Dataset | Source | File |
|---|---|---|
| SB 79 TOD zones | [MTC Open Data – Senate Bill 79 TOD Zones](https://opendata.mtc.ca.gov/datasets/ff3aca5ea60145c0ad677edbbf3f896f_1/explore) | `data/raw/tod_zones.geojson` |
| Alameda County parcels | [Alameda County Open Data – Parcels](https://data.acgov.org/datasets/2b026350b5dd40b18ed7a321fdcdba81_0/explore) | `data/raw/parcels.geojson` |
| Equity Priority Communities | [MTC Open Data – EPCs, Plan Bay Area 2050 Plus (ACS 2018–2022)](https://opendata.mtc.ca.gov/datasets/1ae2ccc15b4a4fe9a6d0cd84ae47f2a5_0/explore) | `data/raw/epc_data.geojson` |
| Current zoning (pre-release) | MTC | `data/raw/alameda_zoning_prerelease.geojson` |
| HCD APR Table A2 | *stretch goal, not used* | – |

Raw files are stored with **Git LFS**. Run `git lfs install` before cloning, or `git lfs pull` afterwards, to get the real files instead of pointer stubs.

## Repo structure
```
data/raw/              # raw data (Git LFS)
data/processed/        # parcels_tod.parquet (masked parcels), parcels_tod_clean.parquet (final)
main.ipynb             # single entry point: runs the whole pipeline, raw data → charts and maps
analysis/              # data_processing.py (raw → processed), visualize.py (charts, map), story_map.py / soft_sites.py / berkeley_map.py (interactive maps)
notebooks/             # 01_data_cleaning.ipynb → 02_eda.ipynb → 03_zoning_uplift.ipynb
visualizations/charts/ # EDA charts
visualizations/maps/   # county-wide map
Group_27_midterm.pdf   # midterm report
index.html             # project website (GitHub Pages)
site/                  # website styles and script
```

## How to run
1. Clone with Git LFS (see above) and install dependencies (tested on Python 3.9): `pip install -r requirements.txt`
2. Open `main.ipynb` in the project root and choose Kernel → Restart & Run All. It runs cleaning, the spatial joins, every chart, the net-capacity analysis and the three interactive maps, writing to `data/processed/`, `visualizations/` and `site/map.js` (about a minute; the Berkeley map needs internet for basemap tiles).
3. Optional: `notebooks/01_data_cleaning.ipynb`, `02_eda.ipynb` and `03_zoning_uplift.ipynb` (run from inside `notebooks/`) walk through the same steps in more detail. `python analysis/data_processing.py` rebuilds just the processed data.

Loading the full parcel file takes about a minute. To skip it, start from `data/processed/parcels_tod.parquet`.
