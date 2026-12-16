"""Animated, step-by-step story map of SB 79 capacity in Alameda County.

Reads the pipeline output (data/processed/parcels_tod_clean.parquet), adds the
net-capacity columns with data_processing.add_uplift, computes every number
quoted in the captions, and writes one standalone HTML page drawn with deck.gl
over a MapLibre basemap.

Run from the project root:
    python analysis/story_map.py
Output:
    visualizations/maps/sb79_story_map.html

Steps follow the research question:
    capacity (Tier 1, Tier 2, distance bands) -> who it reaches (EPCs)
    -> what's likely to be built (soft sites) -> what SB 79 adds (net capacity)
Parcels are revealed tier by tier, from the 200 ft band outward to the
half-mile band, so the rings grow out from each stop.
"""
from __future__ import annotations

import json
import sys
import zlib
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from analysis import data_processing as dp  # noqa: E402

TEMPLATE = Path(__file__).parent / "templates" / "story_map.html"
OUT = dp.PROJECT_ROOT / "visualizations" / "maps" / "sb79_story_map.html"

BANDS = ["200ft", "Quarter Mile", "Half Mile"]
EPC_ORDER = ["Not EPC", "High", "Higher", "Highest"]

COLORS = {
    "tier": {"Tier 1": "#3B2DB0", "Tier 2": "#8EC9F5"},
    "band": {"200ft": "#F2773A", "Quarter Mile": "#D0357A", "Half Mile": "#3F7FE6"},
    "soft": "#E0399B", "muted": "#C9C4CF",
    # net capacity: how much of the parcel's SB 79 capacity is new
    "net": {"none": "#BDB5A6", "part": "#8EC9F5", "most": "#3B2DB0", "unknown": "#E4E0D8"},
    "epc": {"High": "#86B1D5", "Higher": "#C7B796", "Highest": "#F8B195"},
}
UNIT_BINS = [(10, "<10", "#8EC9F5"), (15, "10–14", "#3F7FE6"), (25, "15–24", "#3B2DB0"),
             (50, "25–49", "#D0357A"), (np.inf, "50+", "#F2773A")]
SOURCE = ("Sources: MTC SB 79 TOD zones; MTC Equity Priority Communities (ACS 2018–2022); "
          "Alameda County parcels; MTC pre-release zoning (2026).")


# ---------------------------------------------------------------- data
def load(raw_path=dp.RAW_DATA_PATH):
    parcels = dp.add_uplift(dp.load_processed())
    epc = gpd.read_file(Path(raw_path) / "epc_data.geojson")
    epc = epc[epc["county_fip"] == 1]                      # Alameda only (study area)
    tod = gpd.read_file(Path(raw_path) / "tod_zones.geojson")
    return parcels, epc, tod


def prepare_parcels(parcels: gpd.GeoDataFrame) -> pd.DataFrame:
    pts = parcels.representative_point().to_crs(4326)
    df = pd.DataFrame(parcels.drop(columns="geometry"))
    df["lon"], df["lat"] = pts.x.round(5).values, pts.y.round(5).values
    df["tier_n"] = np.where(df["tier"] == "Tier 1", 1, 2)
    df["band"] = df["zone_label"].str.split(" - ").str[1]
    df["band_n"] = df["band"].map({b: i for i, b in enumerate(BANDS)})
    df["epc"] = df["epc_class"].astype(str)
    df["ubin"] = np.searchsorted([b[0] for b in UNIT_BINS], df["max_units"], side="right")
    df["r"] = np.clip(1.6 + 0.08 * np.sqrt(df["max_units"]), 1.8, 3).round(2)  # ~2 px; big parcels up to 3

    # net capacity class
    share = df["net_units"] / df["max_units"]
    df["net_cls"] = np.select(
        [df["zoning_status"] != "valid", df["existing_du_per_acre"] >= df["du_per_acre"], share < 0.5],
        ["unknown", "none", "part"], default="most")

    # reveal order: tier, then band (inner -> outer), then a stable shuffle
    jitter = df["APN"].astype(str).map(lambda s: zlib.crc32(s.encode()) / 2**32)
    df["appear"] = (df["tier_n"] - 1 + (df["band_n"] + 0.98 * jitter) / 3).round(5)
    df = df.sort_values("appear").reset_index(drop=True)
    df["cum_units"] = df["max_units"].cumsum()
    return df


# ---------------------------------------------------------------- numbers for captions
def summarize(df: pd.DataFrame) -> dict:
    total = df["max_units"].sum()
    by_epc = df.groupby("epc")[["max_units", "soft_units"]].sum().reindex(EPC_ORDER)
    t2 = df[df.tier_n == 2].groupby("epc")["max_units"].sum().reindex(EPC_ORDER)
    known = df[df["zoning_status"] == "valid"]
    k_epc = known.groupby("epc")[["max_units", "net_units"]].sum().reindex(EPC_ORDER)
    band_share = df.groupby("band")["max_units"].sum() / total
    return {
        "parcels": len(df), "units": int(total),
        "t1_units": int(df.loc[df.tier_n == 1, "max_units"].sum()),
        "t1_parcels": int((df.tier_n == 1).sum()),
        "t2_units": int(df.loc[df.tier_n == 2, "max_units"].sum()),
        "t2_parcels": int((df.tier_n == 2).sum()),
        "band_share": {b: float(band_share[b]) for b in BANDS},
        "epc_parcel_share": float(df["is_epc"].mean()),
        "t2_share_by_epc": {e: float(t2[e] / by_epc.loc[e, "max_units"]) for e in EPC_ORDER},
        "soft_units": int(df["soft_units"].sum()), "soft_parcels": int(df["soft_site"].sum()),
        "soft_share": float(df["soft_units"].sum() / total),
        "soft_share_by_epc": {e: float(by_epc.loc[e, "soft_units"] / by_epc.loc[e, "max_units"]) for e in EPC_ORDER},
        "known_parcels": len(known),
        "known_gross": int(known["max_units"].sum()), "known_net": int(known["net_units"].sum()),
        "net_share_by_epc": {e: float(k_epc.loc[e, "net_units"] / k_epc.loc[e, "max_units"]) for e in EPC_ORDER},
        "net_lo": int(df["net_units_lo"].sum()), "net_hi": int(df["net_units_hi"].sum()),
        "adds_nothing": int((known["existing_du_per_acre"] >= known["du_per_acre"]).sum()),
    }


def chapters(s: dict) -> list[dict]:
    f = lambda n: f"{n:,}"
    p = lambda x: f"{round(100 * x)}%"
    epc_bars = lambda d, title: {"title": title, "rows": [
        {"label": e, "value": d[e], "color": COLORS["epc"].get(e, "#9AA0AC")} for e in EPC_ORDER]}
    return [
        {"kicker": "The question",
         "title": "How much housing could SB 79 actually produce near transit?",
         "body": "SB 79 allows denser housing within half a mile of qualifying transit stops. The outlined "
                 "rings are the SB 79 zones in Alameda County, and the shaded tracts are MTC Equity Priority "
                 "Communities (EPCs). We separate <b>capacity</b>, what the law allows, from <b>yield</b>, "
                 "what is likely to be built. Press <b>Next</b>.",
         "reveal": [-0.5, -0.5], "mode": "tier", "view": "county"},
        {"kicker": "Capacity · Tier 1",
         "title": "Tier 1: near BART",
         "body": "Each dot is an eligible parcel, sized by how many units SB 79 allows on it (acres × the "
                 "SB 79 density). Parcels fill in from the 200 ft band outward to the half-mile band, "
                 "so the rings grow out from each station.",
         "stat": {"value": s["t1_units"], "label": f"allowed units on {f(s['t1_parcels'])} Tier 1 parcels"},
         "reveal": [0, 1], "mode": "tier", "view": "county"},
        {"kicker": "Capacity · Tier 2",
         "title": "Tier 2: near bus rapid transit",
         "body": "Tier 2 stops have lower SB 79 densities (80–140 units per acre, compared with 100–160 for "
                 "Tier 1). In Oakland, they line up along the AC Transit corridor.",
         "stat": {"value": s["t2_units"], "label": f"allowed units on {f(s['t2_parcels'])} Tier 2 parcels"},
         "reveal": [1, 2], "mode": "tier", "view": "county"},
        {"kicker": "Capacity · Distance",
         "title": "Most capacity is in the outer ring",
         "body": f"Densities are highest next to the stop, but there's far more land further out. The "
                 f"half-mile band holds {p(s['band_share']['Half Mile'])} of allowed units. Only "
                 f"{p(s['band_share']['200ft'])} is within 200 ft.",
         "stat": {"value": s["units"], "label": f"total allowed units (gross) on {f(s['parcels'])} parcels"},
         "bars": {"title": "Share of allowed units by distance band", "rows": [
             {"label": b.replace("Quarter Mile", "¼ mile").replace("Half Mile", "½ mile").replace("200ft", "200 ft"),
              "value": s["band_share"][b], "color": COLORS["band"][b]} for b in BANDS]},
         "reveal": [2, 2], "mode": "band", "view": "core"},
        {"kicker": "Who it reaches",
         "title": "EPC capacity depends on bus transit",
         "body": f"About {p(s['epc_parcel_share'])} of eligible parcels are in an EPC. But capacity in EPCs leans "
                 f"far more on Tier 2 (bus) stops than capacity elsewhere does. Parcels outside EPCs are faded.",
         "bars": epc_bars(s["t2_share_by_epc"], "Tier 2 share of allowed units"),
         "reveal": [2, 2], "mode": "tierEpc", "view": "county"},
        {"kicker": "Yield",
         "title": "Only a small share is on soft sites",
         "body": f"A soft site is a parcel whose buildings are worth less than half its land, a sign it could "
                 f"be redeveloped soon. Only {p(s['soft_share'])} of allowed units are on soft sites, and the "
                 f"share is lowest in the Higher and Highest EPCs. This is an indicator, not a forecast.",
         "stat": {"value": s["soft_units"], "label": f"allowed units on {f(s['soft_parcels'])} soft sites"},
         "bars": epc_bars(s["soft_share_by_epc"], "Share of allowed units on soft sites"),
         "reveal": [2, 2], "mode": "soft", "view": "county"},
        {"kicker": "The capacity gap",
         "title": "Much of it is already allowed today",
         "body": f"Current zoning already allows some of this density. Where MTC's zoning records a maximum "
                 f"density ({f(s['known_parcels'])} parcels), SB 79 adds {f(s['known_net'])} of "
                 f"{f(s['known_gross'])} units ({p(s['known_net'] / s['known_gross'])}). On "
                 f"{f(s['adds_nothing'])} parcels it adds nothing. Light grey dots have no recorded density.",
         "stat": {"value": s["known_net"], "label": "new units on parcels with known zoning",
                  "range": f"Countywide: {f(s['net_lo'])} to {f(s['net_hi'])} new units, depending on the unknown zoning"},
         "bars": epc_bars(s["net_share_by_epc"], "Share of capacity that's new (known zoning)"),
         "reveal": [2, 2], "mode": "net", "view": "county"},
        {"kicker": "Explore",
         "title": "Explore the map",
         "body": "Zoom in and hover over any parcel or tract for details. Use the buttons in the legend to "
                 "switch how parcels are colored.",
         "reveal": [2, 2], "mode": "units", "view": "county", "explore": True},
    ]


def views(df: pd.DataFrame) -> dict:
    def bounds(d):
        return [[float(d.lon.quantile(.005)), float(d.lat.quantile(.005))],
                [float(d.lon.quantile(.995)), float(d.lat.quantile(.995))]]
    core = df[df["SitusCity"].isin(["OAKLAND", "BERKELEY", "EMERYVILLE"])]
    return {"county": bounds(df), "core": bounds(core)}


# ---------------------------------------------------------------- output
def pack_parcels(df: pd.DataFrame) -> dict:
    net = df["net_units"].fillna(-1).astype(int)
    return {
        "lon": df["lon"].tolist(), "lat": df["lat"].tolist(), "appear": df["appear"].tolist(),
        "r": df["r"].tolist(), "units": df["max_units"].astype(int).tolist(),
        "cum": df["cum_units"].astype(int).tolist(), "net": net.tolist(),
        "tier": df["tier_n"].astype(int).tolist(), "band": df["band_n"].astype(int).tolist(),
        "ubin": df["ubin"].astype(int).tolist(), "soft": df["soft_site"].astype(int).tolist(),
        "inEpc": df["is_epc"].astype(int).tolist(), "epc": df["epc"].tolist(),
        "netCls": df["net_cls"].tolist(), "apn": df["APN"].astype(str).tolist(),
        "city": df["SitusCity"].fillna("").str.title().tolist(),
    }


def pack_tracts(epc: gpd.GeoDataFrame) -> dict:
    t = epc[["tract_geoid", "epc_class", "pct_below2", "pct_poc", "geometry"]].to_crs(4326)
    t["geometry"] = t.geometry.simplify(0.0001)
    return json.loads(t.to_json(drop_id=True))


def pack_zones(tod: gpd.GeoDataFrame, df: pd.DataFrame) -> dict:
    """Half-mile zone outlines that contain study parcels."""
    z = tod[tod["zone_label"].str.endswith("Half Mile")].to_crs(4326)
    pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy(df.lon, df.lat), crs=4326)
    z = z[z.index.isin(gpd.sjoin(z, pts, predicate="contains").index)]
    z = z[["zone_label", "geometry"]].copy()
    z["geometry"] = z.geometry.simplify(0.0002)
    return json.loads(z.to_json(drop_id=True))


def build(out: Path = OUT) -> dict:
    parcels, epc, tod = load()
    df = prepare_parcels(parcels)
    s = summarize(df)
    meta = {
        "chapters": chapters(s), "views": views(df), "colors": COLORS, "source": SOURCE,
        "unit_bins": [{"label": l, "color": c} for _, l, c in UNIT_BINS],
    }
    html = TEMPLATE.read_text()
    for key, obj in [("__PARCELS__", pack_parcels(df)), ("__TRACTS__", pack_tracts(epc)),
                     ("__ZONES__", pack_zones(tod, df)), ("__META__", meta)]:
        html = html.replace(key, json.dumps(obj, separators=(",", ":"), ensure_ascii=False))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html)
    print(f"saved to {out.relative_to(dp.PROJECT_ROOT)} ({out.stat().st_size / 1e6:.1f} MB)")
    return s


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
