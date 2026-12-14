from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
VIS_PATH = PROJECT_ROOT / "visualizations"

# "Tier 1" is rapid transit (BART)
# "Tier 2" is bus transit (example: AC Transit)

ZONE_ORDER = ["Tier 1 - 200ft", "Tier 1 - Quarter Mile", "Tier 1 - Half Mile",
              "Tier 2 - 200ft", "Tier 2 - Quarter Mile", "Tier 2 - Half Mile"]


def save_fig(ax, name, subdir="charts"):
    # Save the chart drawn on ax as a .PNG in visualizations/charts/.
    folder = VIS_PATH / subdir
    folder.mkdir(parents=True, exist_ok=True)
    file_path = folder / (name + ".png")
    ax.figure.savefig(file_path, dpi=200, bbox_inches="tight")
    print("saved to " + str(file_path.relative_to(PROJECT_ROOT)))


def units_by_zone_and_epc(parcels_tod):
    return (parcels_tod.groupby(["epc_class", "zone_label"], observed=True)["max_units"].sum()
            .unstack().reindex(columns=ZONE_ORDER).fillna(0))


def row_share(table):
    return table.div(table.sum(axis=1), axis=0) * 100   # each row sums to 100%


def tier_share_by_epc(parcels_tod):
    tier = parcels_tod["zone_label"].str[:6].rename("tier")
    tier_share = (parcels_tod.groupby(["epc_class", tier], observed=True)["max_units"].sum()
                  .unstack())
    return row_share(tier_share)


def plot_units_by_zone(parcels_tod, name="chart1_units_by_zone"):
    ax = (
        parcels_tod
        .groupby("zone_label")["max_units"]
        .sum()
        .reindex(ZONE_ORDER[::-1]).plot.barh()   # horizontal, so labels don't need rotating
    )
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: "{:,.0f}".format(x)))
    ax.set(title="Allowed housing units by SB 79 zone", xlabel="allowed units", ylabel="TOD zone")
    add_source(ax, "MTC SB 79 TOD zones; MTC EPCs (ACS 2018-2022); Alameda County parcels; MTC pre-release zoning (2026).")
    save_fig(ax, name)
    return ax


def plot_heatmap(grid, title, cbar_label, name, fmt="{:,.0f}"):
    fig, ax = plt.subplots(figsize=(9, 4))
    im = ax.imshow(grid, cmap="Blues")
    ax.set_xticks(range(len(grid.columns)), [c.replace(" - ", "\n") for c in grid.columns])  # "Tier 1\nHalf Mile"
    ax.set_yticks(range(len(grid.index)), grid.index)
    for (i, j), v in np.ndenumerate(grid.values):
        ax.text(j, i, fmt.format(v), ha="center", va="center", fontsize=8)
    fig.colorbar(im, label=cbar_label)
    ax.set(title=title, xlabel="TOD zone", ylabel="EPC level")
    add_source(ax, "MTC SB 79 TOD zones; MTC EPCs (ACS 2018-2022); Alameda County parcels; MTC pre-release zoning (2026).",
               y=-0.08)  # below the two-line tick labels
    save_fig(ax, name)
    return ax


def plot_allowed_vs_soft(parcels_tod, name="chart4_allowed_vs_soft"):
    g = parcels_tod.groupby("epc_class", observed=True)[["max_units", "soft_units"]].sum()
    y = g.index.astype(str)

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.hlines(y, g["soft_units"], g["max_units"], color="lightgray", lw=3)
    ax.scatter(g["max_units"], y, label="allowed", zorder=3)
    ax.scatter(g["soft_units"], y, label="on soft sites", zorder=3)
    ax.legend()
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: "{:,.0f}".format(x)))
    ax.set(title="Gap between allowed and likely-to-redevelop capacity",
           xlabel="housing units", ylabel="EPC level")
    add_source(ax, "MTC SB 79 TOD zones; MTC EPCs (ACS 2018-2022); Alameda County parcels; MTC pre-release zoning (2026).")
    save_fig(ax, name)
    return ax


def plot_density_map(parcels_tod, epc_data, tod_data, name="berkeley_sb79_map_updated", basemap=True):
    parcels_map = parcels_tod.to_crs(3857)
    epc_map = epc_data.to_crs(3857)

    fig, ax = plt.subplots(figsize=(10, 10))
    parcels_map.plot(ax=ax, column="du_per_acre", categorical=True, cmap="YlOrRd",
                     linewidth=0, legend=True,
                     legend_kwds={"title": "SB 79 min. density (du/acre)", "loc": "upper right"})
    epc_map.boundary.plot(ax=ax, color="black", linewidth=0.5)

    xmin, ymin, xmax, ymax = parcels_map.total_bounds
    ax.set_xlim(xmin - 2000, xmax + 2000)
    ax.set_ylim(ymin - 2000, ymax + 2000)

    epc_map.plot(ax=ax, color="none", edgecolor="black", linewidth=0.5, hatch="///", alpha=0.4)  # hatched = epc
    tod_data.to_crs(3857).boundary.plot(ax=ax, color="gray", linewidth=0.3)                        # zone rings
    if basemap:
        import contextily as cx
        cx.add_basemap(ax, source=cx.providers.Esri.WorldGrayCanvas)
    ax.set_axis_off()
    ax.set_title("SB 79 allowed density, Alameda County TOD parcels\n(hatched areas = Equity Priority Communities)")
    # legend classes are the six SB 79 density standards (set by law), not a statistical classification
    ax.text(0, -0.01, "Source: MTC SB 79 TOD zones; MTC EPCs (ACS 2018-2022); Alameda County parcels. Basemap: Esri World Gray Canvas.",
            transform=ax.transAxes, fontsize=8, color="#666666", va="top")
    save_fig(ax, name, subdir="maps")
    return ax


# ---------------------------------------------------------------------------
# Charts for the current-zoning comparison (notebooks/03_zoning_uplift.ipynb)
# ---------------------------------------------------------------------------

STATUS_LABELS = {"valid": "max density recorded", "refer_to_code": "\"refer to code\" (-5555)",
                 "not_regulated": "\"not regulated\" (-9999)", "no_zone": "no zoning polygon"}
STATUS_COLORS = {"valid": "#257de0", "refer_to_code": "#f47230",
                 "not_regulated": "#00b894", "no_zone": "#9c9c9c"}
FUNNEL_COLORS = ["#84b9f3", "#257de0", "#0f4a96"]  # light -> dark blue, one per stage


def add_source(ax, text, y=-0.02):
    ax.figure.text(0.01, y, "Source: " + text, fontsize=7, color="#666666", ha="left", va="top")


def plot_zoning_coverage(parcels_zoning, by="parcels", name="chart5_zoning_coverage"):
    # 100% stacked bar: how often the zoning file has a usable max density, by EPC level
    if by == "parcels":
        counts = parcels_zoning.groupby(["epc_class", "zoning_status"], observed=False).size()
    else:
        counts = parcels_zoning.groupby(["epc_class", "zoning_status"], observed=False)[by].sum()
    share = row_share(counts.unstack())
    share = share[share.index.isin(parcels_zoning["epc_class"].unique())]

    fig, ax = plt.subplots(figsize=(9, 3.8))
    left = np.zeros(len(share))
    for status in share.columns:
        vals = share[status].values
        ax.barh(share.index.astype(str), vals, left=left, color=STATUS_COLORS[status],
                edgecolor="white", linewidth=2, label=STATUS_LABELS[status])
        for i, v in enumerate(vals):
            if v >= 6:
                ax.text(left[i] + v / 2, i, "{:.0f}%".format(v), ha="center", va="center",
                        fontsize=8, color="white")
        left += vals
    ax.invert_yaxis()  # Not EPC on top
    ax.set_xlim(0, 100)
    unit = "TOD parcels" if by == "parcels" else "SB 79 allowed units"
    ax.set(title="Is current max density recorded? Share of " + unit + " by EPC level",
           xlabel="% of " + unit, ylabel="EPC level")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=4, fontsize=8, frameon=False)
    add_source(ax, "MTC pre-release Alameda zoning (2026); MTC SB 79 TOD zones; MTC EPCs (ACS 2018-2022); Alameda County parcels.",
               y=-0.15)  # below the legend
    save_fig(ax, name)
    return ax


def plot_capacity_funnel(parcels_zoning, name="chart6_capacity_funnel"):
    # gross SB 79 capacity -> capacity SB 79 adds over current zoning -> that added capacity on soft sites
    known = parcels_zoning[parcels_zoning["zoning_status"] == "valid"]
    g = known.groupby("epc_class", observed=True)[["max_units", "net_units", "soft_net_units"]].sum()
    stages = {"max_units": "SB 79 allowed (gross)",
              "net_units": "added beyond current zoning (net)",
              "soft_net_units": "net, on soft sites"}

    fig, ax = plt.subplots(figsize=(9, 4.5))
    y = np.arange(len(g))
    h = 0.26
    for k, (col, label) in enumerate(stages.items()):
        ax.barh(y + (k - 1) * h, g[col], height=h, color=FUNNEL_COLORS[k], edgecolor="white",
                linewidth=1, label=label)
        for yi, v in zip(y + (k - 1) * h, g[col]):
            ax.text(v + g["max_units"].max() * 0.01, yi, "{:,.0f}".format(v), va="center", fontsize=7)
    ax.set_yticks(y, g.index.astype(str))
    ax.invert_yaxis()
    ax.set_xlim(0, g["max_units"].max() * 1.15)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: "{:,.0f}".format(x)))
    ax.set(title="From allowed to added to likely: SB 79 capacity by EPC level\n"
                 "(parcels with a recorded max density only, n = {:,})".format(len(known)),
           xlabel="housing units", ylabel="EPC level")
    ax.legend(loc="lower right", fontsize=8)
    add_source(ax, "MTC pre-release Alameda zoning (2026); MTC SB 79 TOD zones; MTC EPCs; Alameda County assessor parcels.")
    save_fig(ax, name)
    return ax
