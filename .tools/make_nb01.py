"""Builds notebooks/01-income-and-rent.ipynb. Run: python .tools/make_nb01.py"""
import nbformat as nbf
from pathlib import Path

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# 01 · Chicago neighborhoods: did income keep up with rent?

For each of Chicago's 77 community areas, this notebook builds **median household income** and
**median gross rent** for every ACS 5-year release from 2005-09 to 2020-24, in 2024 dollars.

Steps:
1. Community areas and census tracts (three tract vintages: 2000, 2010, 2020)
2. A tract-to-community-area crosswalk weighted by where people live (census blocks)
3. ACS bracket counts for every tract and year
4. Rebuild community-area medians from the brackets (never average tract medians)
5. Adjust to 2024 dollars
6. Check against the Census's own Chicago-wide medians
7. Which way each neighborhood moved, 2005-09 to 2020-24

The first run downloads about 70 MB and makes about 80 Census API calls (a few minutes).
After that everything comes from the cache in `data/`.
""")

code(r'''
import re, json, time, warnings
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd, requests
import matplotlib.pyplot as plt, folium
warnings.filterwarnings("ignore", category=RuntimeWarning)

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
RAW, REF, OUT = ROOT/"data/raw", ROOT/"data/ref", ROOT/"data/processed"
for p in (RAW, REF, OUT): p.mkdir(parents=True, exist_ok=True)
KEY = (Path.home()/".census_api_key").read_text().strip()   # never printed
UTM = 26916

def fetch(url, dest):
    dest = Path(dest)
    if not dest.exists():
        r = requests.get(url, timeout=300); r.raise_for_status(); dest.write_bytes(r.content)
    return dest

def census(path, params):
    """Census API call -> DataFrame (all strings)."""
    r = requests.get(f"https://api.census.gov/data/{path}", params={**params, "key": KEY}, timeout=120)
    r.raise_for_status(); j = r.json()
    return pd.DataFrame(j[1:], columns=j[0])

YEARS = list(range(2009, 2025))          # ACS 5-year release = last year of the window
def window(y): return f"{y-4}-{str(y)[2:]}"
def tract_vintage(y): return 2000 if y <= 2009 else (2010 if y <= 2019 else 2020)
print("Releases:", window(YEARS[0]), "to", window(YEARS[-1]), f"({len(YEARS)} frames)")
''')

md("## 1. Community areas and tracts")
code(r'''
ca = gpd.read_file(fetch("https://data.cityofchicago.org/api/geospatial/igwz-8jzy?method=export&format=GeoJSON",
                         REF/"community_areas.geojson"))
ca["ca_num"] = ca["area_numbe"].astype(int)
ca["name"] = ca["community"].str.title().str.replace("Ohare", "O'Hare").str.replace("Mckinley", "McKinley")
ca = ca[["ca_num", "name", "geometry"]].sort_values("ca_num").reset_index(drop=True)
ca_utm = ca.to_crs(UTM)
print(len(ca), "community areas")

m = folium.Map(location=[41.84, -87.68], zoom_start=10, tiles="OpenStreetMap")
folium.GeoJson(ca, style_function=lambda f: {"color": "#333", "weight": 1, "fillOpacity": 0.05},
               tooltip=folium.GeoJsonTooltip(["ca_num", "name"])).add_to(m)
m
''')

md("""
## 2. Crosswalk: which community area each tract's people live in

Most tracts sit entirely inside one community area, but some straddle a border or the city line.
Each census block is assigned to the community area containing its interior point, and a tract's
weight in an area is the share of the tract's population living in those blocks (2000, 2010 or 2020 census).
Tracts outside the city get no weight.
""")
code(r'''
BLOCKS = {
    2000: ("https://www2.census.gov/geo/tiger/TIGER2010/TABBLOCK/2000/tl_2010_17031_tabblock00.zip", "tabblock00.zip"),
    2010: ("https://www2.census.gov/geo/tiger/TIGER2010/TABBLOCK/2010/tl_2010_17031_tabblock10.zip", "tabblock10.zip"),
    2020: ("https://www2.census.gov/geo/tiger/TIGER2020PL/LAYER/TABBLOCK/2020/tl_2020_17031_tabblock20.zip", "tabblock20.zip"),
}

def block_pop(v):
    f = OUT/f"blockpop_{v}.csv"
    if f.exists(): return pd.read_csv(f, dtype=str).assign(pop=lambda d: d["pop"].astype(int))
    var, path = ("P1_001N", "2020/dec/pl") if v == 2020 else ("P001001", f"{v}/dec/sf1")
    d = census(path, {"get": var, "for": "block:*", "in": "state:17 county:031"})
    d["tract"] = d["tract"].str.ljust(6, "0")      # 2000 API drops the "00" suffix
    d["block_id"] = d["state"] + d["county"] + d["tract"] + d["block"]
    d = d.rename(columns={var: "pop"})[["block_id", "pop"]]
    d.to_csv(f, index=False); return d.assign(pop=lambda x: x["pop"].astype(int))

def crosswalk(v):
    f = OUT/f"crosswalk_tract{v}_to_ca.csv"
    if f.exists(): return pd.read_csv(f, dtype={"tract": str})
    url, name = BLOCKS[v]
    b = gpd.read_file(f"zip://{fetch(url, REF/name)}")
    sfx = {2000: "00", 2010: "10", 2020: "20"}[v]
    idcol = {2000: "BLKIDFP00", 2010: "GEOID10", 2020: "GEOID20"}[v]
    b["block_id"] = b[idcol]
    b = b.merge(block_pop(v), on="block_id", how="left")
    assert b["pop"].notna().mean() > 0.99, "block population join failed"
    b["pop"] = b["pop"].fillna(0)
    pts = gpd.GeoDataFrame(b[["block_id", "pop"]],
            geometry=gpd.points_from_xy(b[f"INTPTLON{sfx}"].astype(float), b[f"INTPTLAT{sfx}"].astype(float)),
            crs=4326)
    pts["tract"] = pts["block_id"].str[:11]
    j = gpd.sjoin(pts, ca[["ca_num", "geometry"]], how="left", predicate="within")
    tp = j.groupby("tract")["pop"].sum().rename("tract_pop")
    x = j.dropna(subset=["ca_num"]).groupby(["tract", "ca_num"])["pop"].sum().rename("pop_in").reset_index()
    x = x.merge(tp, on="tract")
    x["w"] = np.where(x.tract_pop > 0, x.pop_in / x.tract_pop.where(x.tract_pop > 0, 1), 0)
    x = x[x.w > 0][["tract", "ca_num", "w", "pop_in", "tract_pop"]]
    x["ca_num"] = x.ca_num.astype(int)
    x.to_csv(f, index=False)
    return x

XW = {v: crosswalk(v) for v in (2000, 2010, 2020)}
for v, x in XW.items():
    per = x.groupby("tract").w.agg(["sum", "max", "count"])
    print(f"{v} tracts: {len(per):4d} with people in Chicago | split across areas: {(per['count']>1).sum():3d}"
          f" | partly outside city: {(per['sum']<0.99).sum():3d} | city pop {x.pop_in.sum():,.0f}")
''')

md("""
## 3. ACS bracket counts, every tract, every release

- **B19001** household income, 16 brackets (top: $200,000 or more)
- **B25063** gross rent for renters paying cash rent (top: $2,000+ through 2014, $3,500+ from 2015)
- **B01003** population, **B25003** owner vs renter households
""")
code(r'''
TABLES = ["B19001", "B25063", "B01003", "B25003"]
_labels = {}

def labels(y, g):
    if (y, g) not in _labels:
        meta = requests.get(f"https://api.census.gov/data/{y}/acs/acs5/groups/{g}.json", timeout=60).json()["variables"]
        _labels[(y, g)] = {k: v["label"].replace(":", "").split("!!")[-1]
                           for k, v in meta.items() if k.startswith(g) and k.endswith("E")}
    return _labels[(y, g)]

def acs(y, g):
    f = RAW/f"{g}_{y}.csv"
    if f.exists(): return pd.read_csv(f, dtype={"tract": str}).set_index("tract")
    cols = sorted(labels(y, g))
    d = census(f"{y}/acs/acs5", {"get": ",".join(cols), "for": "tract:*", "in": "state:17 county:031"})
    d["tract"] = d.state + d.county + d.tract
    d = d.set_index("tract")[cols].apply(pd.to_numeric, errors="coerce").clip(lower=0)
    d.to_csv(f); time.sleep(0.2)
    return d

for y in YEARS:
    for g in TABLES: acs(y, g)
    xw = XW[tract_vintage(y)]
    have = acs(y, "B19001").index
    print(y, window(y), f"tract vintage {tract_vintage(y)}:",
          f"{xw.tract.isin(have).mean():.1%} of crosswalk tracts found in the ACS file")
''')

md("""
## 4. Community-area medians from brackets

Bracket counts are summed across each area's tracts (times the crosswalk weight), then the median
is found inside the bracket holding the middle household, by straight-line interpolation.
The cell stops if any median lands in an open top bracket (where there is no upper bound).
""")
code(r'''
def bracket_bounds(labs):
    lo, hi = [], []
    for l in labs:
        n = [float(s.replace(",", "")) for s in re.findall(r"\$([\d,]+)", l)]
        if l.startswith("Less than"): lo.append(0); hi.append(n[0])
        elif "or more" in l:          lo.append(n[0]); hi.append(np.inf)
        else:                         lo.append(n[0]); hi.append(n[1] + 1)
    return np.array(lo), np.array(hi)

def bracket_median(counts, lo, hi):
    cs = np.cumsum(counts); half = cs[-1] / 2
    i = int(np.searchsorted(cs, half)); before = cs[i-1] if i else 0
    if np.isinf(hi[i]): return np.nan
    return lo[i] + (half - before) / counts[i] * (hi[i] - lo[i])

def bracket_cols(y, g):
    lab = labels(y, g)
    return [k for k in sorted(lab) if lab[k].startswith(("Less than", "$"))]

def to_ca(y, g, cols):
    xw = XW[tract_vintage(y)]
    d = acs(y, g)[cols]
    m = xw.merge(d, left_on="tract", right_index=True)
    return m[cols].mul(m.w, axis=0).groupby(m.ca_num).sum()

rows, open_top = [], 0
for y in YEARS:
    out = pd.DataFrame(index=ca.ca_num)
    for g, name in [("B19001", "income"), ("B25063", "rent")]:
        cols = bracket_cols(y, g)
        lo, hi = bracket_bounds([labels(y, g)[c] for c in cols])
        agg = to_ca(y, g, cols)
        out[name] = agg.apply(lambda r: bracket_median(r.values, lo, hi), axis=1)
        out[name + "_n"] = agg.sum(axis=1)
        open_top += out[name].isna().sum()
    out["pop"] = to_ca(y, "B01003", ["B01003_001E"]).iloc[:, 0]
    ten = to_ca(y, "B25003", ["B25003_001E", "B25003_003E"])
    out["renter_share"] = ten["B25003_003E"] / ten["B25003_001E"]
    out["year"] = y; out["window"] = window(y)
    rows.append(out.reset_index())
panel = pd.concat(rows, ignore_index=True)
assert open_top == 0, f"{open_top} medians fell in an open top bracket"
assert len(panel) == 77 * len(YEARS)
print("Medians in open top bracket:", open_top)
print("Smallest renter sample (households paying cash rent):",
      f"{panel.rent_n.min():,.0f}", panel.loc[panel.rent_n.idxmin()].pipe(lambda r: f"(area {r.ca_num}, {r.window})"))
''')

md("""
## 5. Adjust to 2024 dollars

Each 5-year release is in dollars of its final year. This uses the CPI-U annual average from FRED
(series CPIAUCSL). The Census recommends CPI-U-RS for ACS comparisons; after 2000 the two
move almost identically, and BLS blocks scripted downloads of the RS file.
""")
code(r'''
cpi = pd.read_csv(fetch("https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL&fq=Annual&fam=avg",
                        RAW/"cpi_u_annual.csv"))
cpi.columns = ["date", "cpi"]; cpi["year"] = pd.to_datetime(cpi.date).dt.year
cpi = cpi.set_index("year").cpi
factor = cpi[2024] / cpi
panel["income_2024"] = panel.income * panel.year.map(factor)
panel["rent_2024"]   = panel.rent   * panel.year.map(factor)
print(f"$1 in 2009 = ${factor[2009]:.2f} in 2024 dollars")
''')

md("""
## 6. Check: does the method match the Census's own numbers?

Summing every Chicago tract's brackets and taking the bracket median should land close to the
Census's published median for the City of Chicago (place 14000). Small gaps are expected: the
Census computes from finer internal data.
""")
code(r'''
chk = []
for y in [2009, 2014, 2019, 2024]:
    pub = census(f"{y}/acs/acs5", {"get": "B19013_001E,B25064_001E", "for": "place:14000", "in": "state:17"}).iloc[0]
    rowsum = {}
    for g in ["B19001", "B25063"]:
        cols = bracket_cols(y, g); lo, hi = bracket_bounds([labels(y, g)[c] for c in cols])
        rowsum[g] = bracket_median(to_ca(y, g, cols).sum().values, lo, hi)
    chk.append({"window": window(y),
                "income_ours": round(rowsum["B19001"]), "income_census": int(pub.B19013_001E),
                "rent_ours": round(rowsum["B25063"]), "rent_census": int(pub.B25064_001E)})
chk = pd.DataFrame(chk)
chk["income_gap_%"] = (chk.income_ours / chk.income_census - 1).mul(100).round(1)
chk["rent_gap_%"]   = (chk.rent_ours / chk.rent_census - 1).mul(100).round(1)
chk
''')

md("""
## 7. Which way did each neighborhood move?

Compares the first and last releases, 2005-09 and 2020-24, which share no years.
A change of less than 5% counts as flat. Four directions plus "little change":

| Group | Income | Rent |
|---|---|---|
| Rising | up | up |
| Rent outran income | flat or down | up |
| Gaining ground | up | flat or down |
| Falling behind | down | flat or down |
| Little change | flat | flat |
""")
code(r'''
first, last = panel[panel.year == 2009].set_index("ca_num"), panel[panel.year == 2024].set_index("ca_num")
ch = pd.DataFrame({"name": ca.set_index("ca_num").name,
                   "income_0509": first.income_2024.round(-2), "income_2024": last.income_2024.round(-2),
                   "rent_0509": first.rent_2024.round(), "rent_2024": last.rent_2024.round(),
                   "pop_2024": last["pop"].round(-1), "renters_2024": last.renter_share.round(2)})
ch["income_chg"] = last.income_2024 / first.income_2024 - 1
ch["rent_chg"]   = last.rent_2024 / first.rent_2024 - 1

def group(r, t=0.05):
    inc = 1 if r.income_chg >= t else (-1 if r.income_chg <= -t else 0)
    rent = 1 if r.rent_chg >= t else (-1 if r.rent_chg <= -t else 0)
    if inc == 0 and rent == 0: return "Little change"
    if rent == 1: return "Rising" if inc == 1 else "Rent outran income"
    return "Gaining ground" if inc == 1 else ("Falling behind" if inc == -1 else "Little change")
ch["group"] = ch.apply(group, axis=1)
print(ch.group.value_counts().to_string())
print("\nRent ran furthest ahead of income:")
show = ["name", "income_chg", "rent_chg", "group"]
ch.assign(gap=ch.rent_chg - ch.income_chg).sort_values("gap", ascending=False)[show].head(10) \
  .style.format({"income_chg": "{:+.0%}", "rent_chg": "{:+.0%}"})
''')

code(r'''
print("Biggest income gains:")
ch.sort_values("income_chg", ascending=False)[show].head(10).style.format({"income_chg": "{:+.0%}", "rent_chg": "{:+.0%}"})
''')

code(r'''
print("Biggest income losses:")
ch.sort_values("income_chg")[show].head(10).style.format({"income_chg": "{:+.0%}", "rent_chg": "{:+.0%}"})
''')

md("""
### The scatter, with a few neighborhoods' paths

Log scales on both axes, so equal distances mean equal percentage changes.
Grey dots are 2005-09; colored dots are 2020-24. Lines trace each release in between.
""")
code(r'''
COLORS = {"Rising": "#D9480F", "Rent outran income": "#9C36B5", "Gaining ground": "#1C7ED6",
          "Falling behind": "#E8B400", "Little change": "#8A8F98"}
fig, ax = plt.subplots(figsize=(10, 7.5))
size = lambda p: np.sqrt(p) / 4
ax.scatter(ch.income_0509, ch.rent_0509, s=size(ch.pop_2024), color="#CCCCCC", zorder=1)
for g, d in ch.groupby("group"):
    ax.scatter(d.income_2024, d.rent_2024, s=size(d.pop_2024), color=COLORS[g], label=f"{g} ({len(d)})",
               edgecolor="white", linewidth=0.8, zorder=3)
TRACE = ["Near South Side", "Lower West Side", "West Town", "Englewood", "Hyde Park", "South Deering"]
for nm in TRACE:
    n = ch.index[ch.name == nm][0]
    p = panel[panel.ca_num == n].sort_values("year")
    ax.plot(p.income_2024, p.rent_2024, color=COLORS[ch.loc[n, "group"]], lw=1.2, alpha=0.8, zorder=2)
    ax.annotate(nm, (p.income_2024.iloc[-1], p.rent_2024.iloc[-1]), xytext=(6, 4),
                textcoords="offset points", fontsize=9)
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xticks([15000, 25000, 40000, 60000, 100000, 150000]); ax.set_xticklabels(["$15k", "$25k", "$40k", "$60k", "$100k", "$150k"])
ax.set_yticks([600, 800, 1000, 1500, 2000, 2500]); ax.set_yticklabels(["$600", "$800", "$1,000", "$1,500", "$2,000", "$2,500"])
ax.minorticks_off(); ax.grid(alpha=0.25)
ax.set_xlabel("Median household income (2024 dollars)"); ax.set_ylabel("Median gross rent per month (2024 dollars)")
ax.set_title("Chicago community areas, 2005-09 (grey) to 2020-24 (color)")
ax.legend(frameon=False, loc="upper left")
plt.show()
''')

md("### The same groups on a map")
code(r'''
g = ca.merge(ch.reset_index()[["ca_num", "group", "income_chg", "rent_chg"]], on="ca_num")
g["income_txt"] = g.income_chg.map("{:+.0%}".format); g["rent_txt"] = g.rent_chg.map("{:+.0%}".format)
m = folium.Map(location=[41.84, -87.68], zoom_start=10, tiles="OpenStreetMap")
folium.GeoJson(g.drop(columns=["income_chg", "rent_chg"]),
               style_function=lambda f: {"fillColor": COLORS[f["properties"]["group"]], "color": "white",
                                         "weight": 1, "fillOpacity": 0.75},
               tooltip=folium.GeoJsonTooltip(["name", "group", "income_txt", "rent_txt"],
                                             aliases=["", "Group", "Income", "Rent"])).add_to(m)
m
''')

md("""
### Renter income check

The main chart compares income for **all** households with rent paid by **renters**.
B25119 gives median income for renter households directly (city-wide only is shown here),
to see whether renters' incomes tell a different story than everyone's.
""")
code(r'''
rc = []
for y in [2009, 2024]:
    d = census(f"{y}/acs/acs5", {"get": "B25119_001E,B25119_003E,B25064_001E", "for": "place:14000", "in": "state:17"}).iloc[0]
    rc.append({"window": window(y), "all_households": float(d.B25119_001E) * factor[y],
               "renter_households": float(d.B25119_003E) * factor[y], "median_rent": float(d.B25064_001E) * factor[y]})
rc = pd.DataFrame(rc).set_index("window").round(0)
rc.loc["change"] = (rc.iloc[1] / rc.iloc[0] - 1).round(3)
rc
''')

md("## 8. Save")
code(r'''
panel_out = panel[["ca_num", "year", "window", "income_2024", "rent_2024", "income", "rent",
                   "pop", "renter_share", "income_n", "rent_n"]].merge(ca[["ca_num", "name"]], on="ca_num")
panel_out.round({"income_2024": 0, "rent_2024": 0, "income": 0, "rent": 0, "pop": 0,
                 "renter_share": 3, "income_n": 0, "rent_n": 0}).to_csv(OUT/"ca_income_rent_by_year.csv", index=False)
ch.reset_index().round({"income_chg": 3, "rent_chg": 3}).to_csv(OUT/"ca_change_0509_to_2024.csv", index=False)
print("Saved:", OUT/"ca_income_rent_by_year.csv", "and", OUT/"ca_change_0509_to_2024.csv")
''')

nb = nbf.v4.new_notebook(); nb.cells = cells
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = Path(__file__).resolve().parent.parent / "notebooks/01-income-and-rent.ipynb"
nbf.write(nb, out); print("wrote", out)
