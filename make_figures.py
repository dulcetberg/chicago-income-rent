"""Static figures for the page: share card (hero_dark.png) and the citywide index chart (citywide_dark.png).
Also writes data/processed/citywide.csv (the Census's own published City of Chicago medians, 2024 dollars).
Run: ~/miniconda3/envs/geo/bin/python make_figures.py   (after notebook 01)
"""
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd, requests
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
PROC, RAW, FIG = ROOT/"data/processed", ROOT/"data/raw", ROOT/"figures"
FIG.mkdir(exist_ok=True)
KEY = (Path.home()/".census_api_key").read_text().strip()

BG, RAISED, RULE, TEXT, MUTED = "#120D0B", "#1D1512", "#35271F", "#F1E7D6", "#B4A28C"
COLORS = {"Rising": "#FF6A52", "Rent outran income": "#B993E8", "Gaining ground": "#5DA9E9",
          "Falling behind": "#E8C468", "Little change": "#7A6E64"}
ORDER = list(COLORS)
FOOT = "Source: U.S. Census Bureau, ACS 5-year estimates, 2005-09 to 2020-24; 2024 dollars (CPI-U)  ·  Brian Bergstrom · December 2026 · bergstromgis.com"
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": TEXT, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": RULE})

panel = pd.read_csv(PROC/"ca_income_rent_by_year.csv")
ch = pd.read_csv(PROC/"ca_change_0509_to_2024.csv")
cpi = pd.read_csv(RAW/"cpi_u_annual.csv"); cpi.columns = ["date", "cpi"]
cpi["year"] = pd.to_datetime(cpi.date).dt.year; cpi = cpi.set_index("year").cpi
factor = cpi[2024] / cpi


def citywide():
    f = PROC/"citywide.csv"
    if f.exists(): return pd.read_csv(f)
    rows = []
    for y in range(2009, 2025):
        r = requests.get(f"https://api.census.gov/data/{y}/acs/acs5", timeout=60, params={
            "get": "B19013_001E,B25119_003E,B25064_001E", "for": "place:14000", "in": "state:17", "key": KEY}).json()[1]
        rows.append({"year": y, "window": f"{y-4}-{str(y)[2:]}",
                     "income_all": round(float(r[0]) * factor[y]), "income_renters": round(float(r[1]) * factor[y]),
                     "rent": round(float(r[2]) * factor[y])})
    d = pd.DataFrame(rows); d.to_csv(f, index=False); return d


def fig_citywide(d):
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=150); fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
    lines = [("income_renters", "Renters' income", "#5DA9E9"),
             ("income_all", "All households' income", "#E8C468"),
             ("rent", "Median rent", "#FF6A52")]
    x = np.arange(len(d))
    ax.axhline(0, color=RULE, lw=1)
    ends = {}
    for col, lab, c in lines:
        v = (d[col] / d[col].iloc[0] - 1) * 100
        ax.plot(x, v, color=c, lw=2.2)
        ax.scatter([x[-1]], [v.iloc[-1]], color=c, s=28, zorder=3)
        ends[col] = (v.iloc[-1], lab, c)
    # spread end labels so close values don't overlap (min 2.4 points apart)
    order = sorted(ends, key=lambda k: -ends[k][0]); ys = []
    for k in order:
        y = ends[k][0]
        if ys and ys[-1] - y < 2.4: y = ys[-1] - 2.4
        ys.append(y)
        ax.annotate(f"{ends[k][1]}  {ends[k][0]:+.0f}%", (x[-1], ends[k][0]), xytext=(x[-1] + 0.35, y),
                    va="center", fontsize=10, color=TEXT)
    ax.set_xticks(x[::3]); ax.set_xticklabels(d.window.iloc[::3], fontsize=9)
    ax.set_xlim(-0.3, len(d) + 4.4)
    ax.set_ylabel("Change since 2005-09, after inflation (%)", fontsize=10)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:+.0f}%" if v else "0"))
    ax.grid(axis="y", color=RULE, lw=0.6, alpha=0.7); ax.set_axisbelow(True)
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.set_title("City of Chicago: household income and rent, 2005-09 to 2020-24", loc="left", fontsize=13, color=TEXT, pad=12)
    fig.text(0.01, 0.015, "Source: U.S. Census Bureau, ACS 5-year, City of Chicago medians (B19013, B25119, B25064), 2024 dollars (CPI-U)"
             "  ·  Brian Bergstrom · December 2026 · bergstromgis.com", fontsize=7.2, color=MUTED)
    fig.subplots_adjust(left=0.09, right=0.98, top=0.9, bottom=0.12)
    fig.savefig(FIG/"citywide_dark.png", facecolor=BG); plt.close(fig)


def fig_hero():
    W, H = 12, 6.3
    fig = plt.figure(figsize=(W, H), dpi=100); fig.patch.set_facecolor(BG)
    ax = fig.add_axes([0.065, 0.14, 0.5, 0.62]); ax.set_facecolor(BG)
    last = panel[panel.year == 2024].merge(ch[["ca_num", "group"]], on="ca_num")
    first = panel[panel.year == 2009].set_index("ca_num")
    for _, r in last.iterrows():
        a = first.loc[r.ca_num]
        ax.annotate("", (r.income_2024, r.rent_2024), (a.income_2024, a.rent_2024),
                    arrowprops=dict(arrowstyle="-", color=COLORS[r.group], lw=0.8, alpha=0.45))
    for g in ORDER[::-1]:
        d = last[last.group == g]
        ax.scatter(d.income_2024, d.rent_2024, s=np.sqrt(d["pop"]) / 3.2, color=COLORS[g], edgecolor=BG, lw=0.8, zorder=3)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.minorticks_off()
    ax.set_xticks([20000, 40000, 80000, 140000]); ax.set_xticklabels(["$20k", "$40k", "$80k", "$140k"], fontsize=9)
    ax.set_yticks([600, 1000, 1500, 2400]); ax.set_yticklabels(["$600", "$1,000", "$1,500", "$2,400"], fontsize=9)
    ax.set_xlabel("Median household income", fontsize=9); ax.set_ylabel("Median rent per month", fontsize=9)
    ax.grid(color=RULE, lw=0.5, alpha=0.6); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)

    mx = fig.add_axes([0.6, 0.12, 0.2, 0.66]); mx.set_axis_off()
    ca = gpd.read_file(ROOT/"data/ref/community_areas.geojson")
    ca["ca_num"] = ca.area_numbe.astype(int)
    ca = ca.merge(ch[["ca_num", "group"]], on="ca_num").to_crs(26916)
    ca.plot(ax=mx, color=ca.group.map(COLORS), edgecolor=BG, linewidth=0.5)

    lx = 0.82
    for i, g in enumerate(ORDER):
        y = 0.68 - i * 0.075
        fig.patches.append(plt.Circle((lx + 0.008, y + 0.008), 0.007, color=COLORS[g], transform=fig.transFigure, figure=fig))
        n = (ch.group == g).sum()
        fig.text(lx + 0.022, y, f"{g}", fontsize=10.5, color=TEXT)
        fig.text(lx + 0.022, y - 0.03, f"{n} neighborhoods", fontsize=8.5, color=MUTED)
    fig.text(0.065, 0.9, "Did income keep up with rent?", fontsize=24, fontweight="bold", color=TEXT)
    fig.text(0.065, 0.835, "Chicago's 77 community areas, 2005-09 to 2020-24, in 2024 dollars", fontsize=12.5, color=MUTED)
    fig.text(0.065, 0.035, FOOT, fontsize=7.5, color=MUTED)
    fig.savefig(FIG/"hero_dark.png", facecolor=BG); plt.close(fig)


if __name__ == "__main__":
    d = citywide(); print(d.iloc[[0, 5, 10, 15]].to_string(index=False))
    fig_citywide(d); fig_hero(); print("figures written to", FIG)
