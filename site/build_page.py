"""Build bergstromgis.com/work/chicago-income-rent.html from draft/post.md.

Reuses the site's nav, hero, sidebar and footer from an existing post page, converts the draft's small Markdown
subset to HTML, drops in the static figures (make_figures.py) and the interactive linked scatter + map
(D3 + Leaflet). Also writes the community-area panel as a downloadable CSV (ACS data is public domain).
Writes into the gis-portfolio repo; commit and push are done separately.
Run:  ~/miniconda3/envs/geo/bin/python site/build_page.py
"""
import html
import json
import re
from pathlib import Path

import geopandas as gpd
import pandas as pd
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SITE = Path.home() / "gis-portfolio" / "docs"
TEMPLATE = SITE / "work" / "cuba-blackouts.html"
SLUG = "chicago-income-rent"
PAGE = SITE / "work" / f"{SLUG}.html"
ASSETS = SITE / SLUG
CARD = SITE / "images" / f"{SLUG}.jpg"
URL = f"https://bergstromgis.com/work/{SLUG}.html"
REPO = "https://github.com/dulcetberg/chicago-income-rent"
FIG = ROOT / "figures"
PROC = ROOT / "data" / "processed"
CSV_NAME = "chicago-community-areas-income-rent-2005-2024.csv"

DESCRIPTION = ("An interactive look at how median household income and rent changed in each of Chicago's 77 community "
               "areas from 2005-09 to 2020-24, after inflation: where both rose, where rent outran income, and where "
               "incomes fell.")
OG_ALT = ("Scatter plot of Chicago's 77 community areas, median household income against median rent in 2020-24, with "
          "a line from each area's 2005-09 position, beside a map of the city colored the same way. Rising areas, where "
          "income and rent both went up, cluster on the North and Northwest Sides; areas where income fell are on the "
          "South and Far South Sides.")

FIGURES = {
    "[CHART: CITYWIDE]": ("citywide_dark.png", "01-citywide.webp", "wide",
        "Line chart of the change since 2005-09, after inflation, in three City of Chicago medians. Renters' household "
        "income dips about 3% by 2009-13, then climbs to 26% above its starting point by 2020-24. All households' "
        "income falls about 7% by 2010-14 and recovers to 14% above. Median rent rises about 1% by 2010-14 and "
        "steadily to 14% above.",
        "The Census's own published medians for the City of Chicago, each 5-year release converted to 2024 dollars."),
}

COLORS = {"Rising": "#FF6A52", "Rent outran income": "#B993E8", "Gaining ground": "#5DA9E9",
          "Falling behind": "#E8C468", "Little change": "#7A6E64"}
PRESELECT = ["Near South Side", "Lower West Side"]
SMALL_N = 1000   # renter households paying cash rent; below this the rent median is flagged

STYLE = """<style>
  /* Page-local only. Every colour is a brand.css token, except the five group colours. */
  .project-body figure { margin: 2rem 0 0.6rem; }
  .project-body figure img { display: block; width: 100%; height: auto; }
  .project-body figure.wide { max-width: none; width: min(100%, 1000px); }
  .project-body figcaption { font-size: 0.8rem; color: var(--text-muted); margin-top: 0.9rem; line-height: 1.55; max-width: 640px; }
  .scroll { overflow-x: auto; border: 1px solid var(--rule); background: var(--bg-raised); margin: 1.5rem 0; }
  .project-body table { border-collapse: collapse; width: 100%; font-size: 0.88rem; }
  .project-body th { font-size: 0.66rem; letter-spacing: 0.08em; text-transform: uppercase; color: var(--text-muted);
    text-align: left; padding: 0.8rem 0.85rem; border-bottom: 1px solid var(--rule); font-weight: 700; }
  .project-body td { padding: 0.7rem 0.85rem; border-bottom: 1px solid var(--rule); vertical-align: top;
    font-variant-numeric: tabular-nums; }
  .project-body th.num, .project-body td.num { text-align: right; white-space: nowrap; }
  .project-body tbody tr:last-child td { border-bottom: none; }
  .figures { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1px; background: var(--rule);
    border: 1px solid var(--rule); margin: 0 0 2rem; }
  .figures div { background: var(--bg-raised); padding: 1rem; }
  .figures b { display: block; font-family: var(--font-heading); font-size: 1.5rem; font-weight: 600;
    color: var(--text); font-variant-numeric: tabular-nums; }
  .figures span { display: block; font-size: 0.66rem; letter-spacing: 0.07em; text-transform: uppercase;
    color: var(--text-muted); margin-top: 0.35rem; line-height: 1.4; }
  @media (max-width: 720px) { .figures { grid-template-columns: repeat(2, 1fr); } }

  .ir { position: relative; width: min(100%, 1000px); margin: 1.5rem 0 0.6rem; }
  .ir-top { display: flex; align-items: center; gap: 0.8rem; flex-wrap: wrap; margin-bottom: 0.7rem; }
  .ir-top button, .ir-legend button { background: transparent; color: var(--text); border: 1px solid var(--rule);
    font: inherit; font-size: 0.85rem; padding: 0.5rem 0.8rem; cursor: pointer; }
  .ir-top button:hover, .ir-legend button:hover { border-color: var(--text-muted); }
  .ir-top button:focus-visible, .ir-legend button:focus-visible, .ir-top input:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }
  #ir-play { min-width: 5.2rem; }
  #ir-year { flex: 1 1 220px; accent-color: var(--accent); }
  #ir-win { font-family: var(--font-heading); font-size: 1.5rem; font-weight: 600; font-variant-numeric: tabular-nums;
    min-width: 6.5ch; color: var(--text); }
  .ir-legend { display: flex; flex-wrap: wrap; gap: 0.45rem; margin-bottom: 0.8rem; }
  .ir-legend button { display: inline-flex; align-items: center; gap: 0.45rem; font-size: 0.8rem; padding: 0.4rem 0.65rem; }
  .ir-legend button i { width: 11px; height: 11px; border-radius: 50%; display: inline-block; }
  .ir-legend button span { color: var(--text-muted); }
  .ir-legend button[aria-pressed="true"] { border-color: var(--text); background: var(--bg-raised); }
  .ir-legend.filtering button[aria-pressed="false"] { opacity: 0.5; }
  .ir-grid { display: grid; grid-template-columns: 60fr 40fr; gap: 1rem; }
  @media (max-width: 760px) { .ir-grid { grid-template-columns: 1fr; } }
  #ir-plot { align-self: start; background: var(--bg-deep); border: 1px solid var(--rule); }
  #ir-plot svg { display: block; width: 100%; height: auto; }
  #ir-map { min-height: 480px; border: 1px solid var(--rule); background: var(--bg-deep); }
  @media (max-width: 760px) { #ir-map { min-height: 440px; } }
  .ir .ax text { fill: var(--text-muted); font-size: 11px; font-family: var(--font-body); }
  .ir .ax line { stroke: var(--rule); }
  .ir .axlab { fill: var(--text-muted); font-size: 11px; font-family: var(--font-body); }
  .ir .bigwin { fill: var(--text); opacity: 0.08; font-size: 46px; font-weight: 700; font-family: var(--font-heading); }
  .ir .dot { stroke: var(--bg-deep); stroke-width: 1.2; cursor: pointer; }
  .ir .dot.hl { stroke: var(--text); stroke-width: 2.2; }
  .ir .trail { fill: none; stroke-width: 2; stroke-linejoin: round; pointer-events: none; }
  .ir .trail-pt { pointer-events: none; }
  .ir .lab { fill: var(--text); font-size: 11.5px; font-family: var(--font-body); paint-order: stroke;
    stroke: var(--bg-deep); stroke-width: 3px; pointer-events: none; }
  .ir-note { font-size: 0.8rem; color: var(--text-muted); margin-top: 0.6rem; line-height: 1.5; }
  .ir-note button { background: none; border: none; color: var(--accent); font: inherit; cursor: pointer; padding: 0; text-decoration: underline; }
  #ir-tip { position: absolute; pointer-events: none; background: var(--bg-raised); border: 1px solid var(--rule);
    color: var(--text); font-size: 0.82rem; line-height: 1.5; padding: 0.6rem 0.75rem; max-width: 260px; z-index: 1000;
    display: none; box-shadow: 0 4px 16px rgba(0,0,0,0.5); }
  #ir-tip b { font-size: 0.92rem; }
  #ir-tip .mut { color: var(--text-muted); }
  .leaflet-tooltip { background: var(--bg-raised); color: var(--text); border: 1px solid var(--rule); font-family: var(--font-body); }
  .leaflet-tooltip:before { display: none; }
  details.ir-table { margin: 1.2rem 0 0; }
  details.ir-table summary { cursor: pointer; color: var(--text-muted); font-size: 0.88rem; }
  details.ir-table .scroll { max-height: 460px; overflow-y: auto; }
</style>"""

STATS = [("+14%", "Chicago's median household income, 2005-09 to 2020-24, after inflation"),
         ("+14%", "Chicago's median rent over the same years"),
         ("11", "Community areas where rent rose and income didn't"),
         ("+64%", "Median income in Pilsen (Lower West Side), the biggest gain")]

VIZ_HTML = f"""<div class="ir" id="ir">
  <div class="ir-top">
    <button type="button" id="ir-play" aria-label="Play the years">&#9654; Play</button>
    <label class="visually-hidden" for="ir-year">Census release</label>
    <input type="range" id="ir-year" min="0" max="15" step="1" value="15">
    <span id="ir-win" aria-live="polite">2020-24</span>
  </div>
  <div class="ir-legend" id="ir-legend" role="group" aria-label="Show one group"></div>
  <div class="ir-grid">
    <div id="ir-plot"></div>
    <div id="ir-map" role="region" aria-label="Map of Chicago community areas colored by group"></div>
  </div>
  <p class="ir-note">Lines show a neighborhood's path through all 16 releases, 2005-09 to 2020-24.
    <button type="button" id="ir-clear">Clear the lines</button></p>
  <div id="ir-tip" role="status"></div>
</div>"""


# ---------- tiny Markdown subset ----------
def inline(text):
    t = html.escape(text, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)
    t = re.sub(r"(https?://[^\s<)]+)", r'<a href="\1">\1</a>', t)
    return t


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def table_html(rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows if not re.match(r"^\|[-| ]+\|$", r.strip())]
    num = lambda c: bool(re.match(r"^[-+$\d.,%]+%?$", c))
    cols = len(cells[0])
    is_num = [all(num(r[k]) for r in cells[1:] if r[k]) for k in range(cols)]
    cl = lambda k: ' class="num"' if is_num[k] else ""
    head = "".join(f"<th{cl(k)}>{inline(c)}</th>" for k, c in enumerate(cells[0]))
    body = "".join("<tr>" + "".join(f"<td{cl(k)}>{inline(c)}</td>" for k, c in enumerate(r)) + "</tr>" for r in cells[1:])
    return f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def body_html(md, viz):
    lines, i, out = md.split("\n"), 0, []
    while i < len(lines):
        ln = lines[i].rstrip()
        if ln.startswith("Code:"):
            out.append(f'<p>Code: <a href="{REPO}">{REPO.replace("https://", "")}</a></p>')
            i += 1
        elif ln.startswith("|"):
            j = i
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            out.append(table_html(lines[i:j])); i = j
        elif not ln or ln.startswith("# ") or ln.startswith("*Subtitle:*") or ln.startswith("*Stats row:*"):
            i += 1
        elif ln in FIGURES:
            _, src, cls, alt, cap = FIGURES[ln]
            w, h = Image.open(ASSETS / src).size
            out.append(f'<figure class="{cls}"><a href="../{SLUG}/{src}" title="Open full size">'
                       f'<img src="../{SLUG}/{src}" width="{w}" height="{h}" loading="lazy" '
                       f'alt="{html.escape(alt)}"></a><figcaption>{inline(cap)} Click to open full size.'
                       f'</figcaption></figure>')
            i += 1
        elif ln == "[VIZ: INTERACTIVE]":
            out.append(viz); i += 1
        elif ln.startswith("### "):
            head = ln[4:].strip(); out.append(f'<h3 id="{slugify(head)}">{inline(head)}</h3>'); i += 1
        elif ln.startswith("## "):
            head = ln[3:].strip(); out.append(f'<h2 id="{slugify(head)}">{inline(head)}</h2>'); i += 1
        elif ln.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                items.append(lines[i][2:].strip()); i += 1
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>")
        else:
            j = i
            while j < len(lines) and lines[j].strip() and not lines[j].startswith(("#", "- ", "[", "|", "Code:")):
                j += 1
            out.append(f"<p>{inline(' '.join(x.strip() for x in lines[i:j]))}</p>"); i = j
    return "\n".join(out)


def field(md, label):
    return re.search(rf"^\*{label}:\*\s*(.+)$", md, re.M).group(1).strip()


# ---------- data ----------
def load():
    p = pd.read_csv(PROC / "ca_income_rent_by_year.csv").sort_values(["ca_num", "year"])
    ch = pd.read_csv(PROC / "ca_change_0509_to_2024.csv").set_index("ca_num")
    return p, ch


def viz_json(p, ch):
    windows = sorted(p.window.unique(), key=lambda w: int(w[:4]))
    assert len(windows) == 16
    small = set(p.loc[p.rent_n < SMALL_N, "ca_num"])
    rows = []
    for n, d in p.groupby("ca_num"):
        rows.append({"id": int(n), "n": ch.loc[n, "name"], "g": ch.loc[n, "group"], "s": n in small,
                     "v": [[int(round(r.income_2024)), int(round(r.rent_2024)), int(round(r["pop"]))] for _, r in d.iterrows()]})
    rows.sort(key=lambda r: -r["v"][-1][2])          # big dots first so small ones draw on top
    ids = {r["n"]: r["id"] for r in rows}
    ca = gpd.read_file(ROOT / "data/ref/community_areas.geojson")
    ca["id"] = ca.area_numbe.astype(int)
    ca = ca[["id", "geometry"]]
    ca["geometry"] = ca.geometry.simplify(0.0002, preserve_topology=True)
    geo = json.loads(ca.to_json(drop_id=True))
    for f in geo["features"]:
        f["geometry"]["coordinates"] = json.loads(json.dumps(f["geometry"]["coordinates"]),
                                                  parse_float=lambda s: round(float(s), 5))
    data = {"windows": windows, "ca": rows, "geo": geo, "pre": [ids[x] for x in PRESELECT],
            "xd": [15000, 180000], "yd": [440, 2900], "maxpop": int(p["pop"].max()),
            "xt": [20000, 30000, 50000, 80000, 130000], "yt": [500, 700, 1000, 1500, 2000, 2800],
            "counts": ch.group.value_counts().to_dict()}
    assert p.income_2024.between(*data["xd"]).all() and p.rent_2024.between(*data["yd"]).all(), "widen the axes"
    return json.dumps(data, separators=(",", ":"))


def write_csv(p):
    out = p[["ca_num", "name", "window", "year", "income_2024", "rent_2024", "income", "rent", "pop", "renter_share",
             "income_n", "rent_n"]].rename(columns={
        "ca_num": "community_area_number", "name": "community_area", "window": "acs_5yr_window", "year": "acs_release_year",
        "income_2024": "median_household_income_2024usd", "rent_2024": "median_gross_rent_2024usd",
        "income": "median_household_income_nominal", "rent": "median_gross_rent_nominal",
        "pop": "population", "renter_share": "renter_share_of_households",
        "income_n": "households_est", "rent_n": "cash_renter_households_est"})
    out.to_csv(ASSETS / CSV_NAME, index=False)


def table_view(ch):
    money = lambda v: f"${v:,.0f}"
    pct = lambda v: f"{v:+.0%}".replace("-", "&minus;")
    rows = "".join(
        f"<tr><td>{html.escape(r['name'])}</td><td>{r.group}</td><td class=num>{money(r.income_0509)}</td>"
        f"<td class=num>{money(r.income_2024)}</td><td class=num>{pct(r.income_chg)}</td>"
        f"<td class=num>{money(r.rent_0509)}</td><td class=num>{money(r.rent_2024)}</td><td class=num>{pct(r.rent_chg)}</td></tr>"
        for _, r in ch.sort_values("name").iterrows())
    return f"""<details class="ir-table"><summary>Table: all 77 community areas</summary>
<div class="scroll"><table><thead><tr><th>Community area</th><th>Group</th><th class=num>Income 2005-09</th>
<th class=num>Income 2020-24</th><th class=num>Change</th><th class=num>Rent 2005-09</th><th class=num>Rent 2020-24</th>
<th class=num>Change</th></tr></thead><tbody>{rows}</tbody></table></div></details>
<p class="ir-note">All dollars are 2024 dollars. <a href="../{SLUG}/{CSV_NAME}" download>Download every community area and release as a CSV</a>.</p>"""


VIZ_JS = r"""<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.9.0/d3.min.js"></script>
<script>
(function () {
  var D = __DATA__, COL = __COLORS__, W = D.windows, LAST = W.length - 1;
  var byId = {}; D.ca.forEach(function (c) { byId[c.id] = c; });
  var st = {i: LAST, sel: new Set(D.pre), filt: null};
  var money = d3.format("$,.0f"), pct = function (v) { return (v >= 0 ? "+" : "−") + Math.abs(Math.round(v * 100)) + "%"; };
  var wrap = document.getElementById("ir"), tip = document.getElementById("ir-tip");

  /* ---------- scatter ---------- */
  var SW = 410, SH = 480, m = {l: 50, r: 10, t: 26, b: 44};
  var x = d3.scaleLog().domain(D.xd).range([m.l, SW - m.r]);
  var y = d3.scaleLog().domain(D.yd).range([SH - m.b, m.t]);
  var r = d3.scaleSqrt().domain([0, D.maxpop]).range([0, 13]);
  var rad = function (p) { return Math.max(3, r(p)); };
  var svg = d3.select("#ir-plot").append("svg").attr("viewBox", "0 0 " + SW + " " + SH)
    .attr("role", "img").attr("aria-label", "Scatter plot of median household income against median rent for Chicago's 77 community areas. A table of the same data follows the chart.");
  svg.append("g").attr("class", "ax").attr("transform", "translate(0," + (SH - m.b) + ")")
    .call(d3.axisBottom(x).tickValues(D.xt).tickFormat(function (v) { return "$" + v / 1000 + "k"; }).tickSize(-(SH - m.t - m.b)).tickPadding(8));
  svg.append("g").attr("class", "ax").attr("transform", "translate(" + m.l + ",0)")
    .call(d3.axisLeft(y).tickValues(D.yt).tickFormat(d3.format("$,")).tickSize(-(SW - m.l - m.r)).tickPadding(6));
  svg.selectAll(".ax .domain").remove();
  svg.append("text").attr("class", "axlab").attr("x", SW - m.r).attr("y", SH - 6).attr("text-anchor", "end").text("Household income, 2024 dollars →");
  svg.append("text").attr("class", "axlab").attr("x", 6).attr("y", 13).text("↑ Median rent per month, 2024 dollars");
  var big = svg.append("text").attr("class", "bigwin").attr("x", SW - m.r - 8).attr("y", SH - m.b - 12).attr("text-anchor", "end");
  var gTrail = svg.append("g"), gDots = svg.append("g"), gLab = svg.append("g");
  var dots = gDots.selectAll("circle").data(D.ca, function (d) { return d.id; }).join("circle")
    .attr("class", "dot").attr("fill", function (d) { return COL[d.g]; })
    .attr("cx", function (d) { return x(d.v[LAST][0]); }).attr("cy", function (d) { return y(d.v[LAST][1]); })
    .attr("r", function (d) { return rad(d.v[LAST][2]); });

  /* ---------- map ---------- */
  var map = L.map("ir-map", {scrollWheelZoom: false, zoomSnap: 0.25, attributionControl: true});
  L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
    {maxZoom: 16, attribution: "Basemap &copy; Esri"}).addTo(map);
  var polys = {};
  var geo = L.geoJSON(D.geo, {
    style: function () { return {}; },
    onEachFeature: function (f, layer) {
      var c = byId[f.properties.id]; polys[c.id] = layer;
      layer.bindTooltip(function () { return "<b>" + c.n + "</b><br>" + c.g; }, {sticky: true});
      layer.on("mouseover", function () { hl(c.id, true); });
      layer.on("mouseout", function () { hl(c.id, false); });
      layer.on("click", function () { toggle(c.id); });
    }
  }).addTo(map);
  var fit = function () { map.invalidateSize(); map.fitBounds(geo.getBounds(), {padding: [6, 6]}); };
  fit(); window.addEventListener("resize", function () { clearTimeout(fit.t); fit.t = setTimeout(fit, 200); });

  /* ---------- legend ---------- */
  var leg = document.getElementById("ir-legend");
  Object.keys(COL).forEach(function (g) {
    var b = document.createElement("button"); b.type = "button"; b.setAttribute("aria-pressed", "false"); b.dataset.g = g;
    b.innerHTML = '<i style="background:' + COL[g] + '"></i>' + g + " <span>" + (D.counts[g] || 0) + "</span>";
    b.addEventListener("click", function () { st.filt = st.filt === g ? null : g; draw(0); });
    leg.appendChild(b);
  });

  /* ---------- behaviour ---------- */
  function shown(c) { return !st.filt || c.g === st.filt; }
  function hl(id, on) {
    dots.classed("hl", function (d) { return on && d.id === id; });
    if (on) dots.filter(function (d) { return d.id === id; }).raise();
    var p = polys[id]; if (p) { p.setStyle(on ? {weight: 3, color: "#F1E7D6"} : polyStyle(byId[id])); if (on) p.bringToFront(); }
    if (!on) { dots.order(); tip.style.display = "none"; }
  }
  function toggle(id) { if (st.sel.has(id)) st.sel.delete(id); else st.sel.add(id); draw(0); }
  function polyStyle(c) {
    var s = st.sel.has(c.id);
    return {fillColor: COL[c.g], fillOpacity: shown(c) ? 0.78 : 0.12, color: s ? "#F1E7D6" : "#090605", weight: s ? 2.5 : 0.8};
  }
  function tipHtml(c) {
    var a = c.v[0], b = c.v[st.i], w = W[st.i];
    var s = "<b>" + c.n + "</b><br><span class=mut>" + w + ", 2024 dollars</span><br>" +
      "Income: <b>" + money(b[0]) + "</b>" + (st.i ? " <span class=mut>(" + pct(b[0] / a[0] - 1) + " since 2005-09)</span>" : "") + "<br>" +
      "Rent: <b>" + money(b[1]) + "</b>/mo" + (st.i ? " <span class=mut>(" + pct(b[1] / a[1] - 1) + ")</span>" : "") + "<br>" +
      "Population: " + d3.format(",")(b[2]) + "<br><span class=mut>2005-09 to 2020-24:</span> " + c.g;
    if (c.s) s += "<br><span class=mut>Few renters surveyed in some years; rent is less reliable.</span>";
    return s + "<br><span class=mut>Click to " + (st.sel.has(c.id) ? "hide" : "draw") + " its path</span>";
  }
  function place(ev) {
    var R = wrap.getBoundingClientRect(), tx = ev.clientX - R.left + 14, ty = ev.clientY - R.top + 14;
    if (tx + 270 > R.width) tx = ev.clientX - R.left - 270;
    tip.style.left = tx + "px"; tip.style.top = ty + "px";
  }
  dots.on("mouseenter", function (ev, d) { hl(d.id, true); tip.innerHTML = tipHtml(d); tip.style.display = "block"; place(ev); })
      .on("mousemove", place)
      .on("mouseleave", function (ev, d) { hl(d.id, false); })
      .on("click", function (ev, d) { toggle(d.id); tip.innerHTML = tipHtml(d); });

  var line = d3.line().x(function (v) { return x(v[0]); }).y(function (v) { return y(v[1]); });
  function draw(ms) {
    var i = st.i;
    document.getElementById("ir-win").textContent = W[i];
    document.getElementById("ir-year").value = i;
    document.getElementById("ir-year").setAttribute("aria-valuetext", W[i]);
    big.text(W[i]);
    leg.classList.toggle("filtering", !!st.filt);
    leg.querySelectorAll("button").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.g === st.filt)); });
    var t = d3.transition().duration(ms).ease(d3.easeCubicInOut);
    dots.transition(t)
      .attr("cx", function (d) { return x(d.v[i][0]); }).attr("cy", function (d) { return y(d.v[i][1]); })
      .attr("r", function (d) { return rad(d.v[i][2]); })
      .attr("opacity", function (d) { return shown(d) ? 0.92 : 0.1; });
    dots.style("pointer-events", function (d) { return shown(d) ? null : "none"; });
    var sel = D.ca.filter(function (c) { return st.sel.has(c.id) && shown(c); });
    gTrail.selectAll("path").data(sel, function (c) { return c.id; }).join("path").attr("class", "trail")
      .attr("stroke", function (c) { return COL[c.g]; }).attr("d", function (c) { return line(c.v); });
    var pts = [];
    sel.forEach(function (c) { c.v.forEach(function (v, k) { pts.push({c: c, v: v, k: k}); }); });
    gTrail.selectAll("circle").data(pts).join("circle").attr("class", "trail-pt").attr("r", function (p) { return p.k === 0 ? 3.5 : 1.8; })
      .attr("fill", function (p) { return p.k === 0 ? "#120D0B" : COL[p.c.g]; }).attr("stroke", function (p) { return COL[p.c.g]; })
      .attr("cx", function (p) { return x(p.v[0]); }).attr("cy", function (p) { return y(p.v[1]); });
    gLab.selectAll("text").data(sel, function (c) { return c.id; }).join("text").attr("class", "lab")
      .text(function (c) { return c.n; })
      .attr("text-anchor", function (c) { return x(c.v[i][0]) > SW - 120 ? "end" : "start"; })
      .transition(t)
      .attr("x", function (c) { var px = x(c.v[i][0]), o = rad(c.v[i][2]) + 4; return px > SW - 120 ? px - o : px + o; })
      .attr("y", function (c) { return y(c.v[i][1]) - 6; });
    D.ca.forEach(function (c) { polys[c.id].setStyle(polyStyle(c)); });
  }

  var timer = null, playBtn = document.getElementById("ir-play");
  function stop() { clearInterval(timer); timer = null; playBtn.innerHTML = "&#9654; Play"; playBtn.setAttribute("aria-label", "Play the years"); }
  playBtn.addEventListener("click", function () {
    if (timer) return stop();
    if (st.i === LAST) { st.i = 0; draw(0); }
    playBtn.innerHTML = "&#10074;&#10074; Pause"; playBtn.setAttribute("aria-label", "Pause");
    timer = setInterval(function () { if (st.i >= LAST) return stop(); st.i += 1; draw(600); }, 750);
  });
  document.getElementById("ir-year").addEventListener("input", function (e) { stop(); st.i = +e.target.value; draw(250); });
  document.getElementById("ir-clear").addEventListener("click", function () { st.sel.clear(); draw(0); });
  draw(0);
})();
</script>
<!-- invisible visit count (no cookies), same GoatCounter account as the CTA elevator page -->
<script data-goatcounter="https://bergstromgis.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>"""


# ---------- assets + page ----------
def build_assets(p):
    ASSETS.mkdir(exist_ok=True)
    for png, webp, *_ in FIGURES.values():
        Image.open(FIG / png).convert("RGB").save(ASSETS / webp, quality=88)
    hero = Image.open(FIG / "hero_dark.png").convert("RGB").resize((1200, 630), Image.LANCZOS)
    hero.save(ASSETS / "00-hero.webp", quality=88)
    hero.save(CARD, quality=88)
    write_csv(p)


def build():
    md = (ROOT / "draft" / "post.md").read_text()
    title = re.search(r"^# (.+)$", md, re.M).group(1).strip()
    subtitle = field(md, "Subtitle")
    stats_row = [s.strip() for s in field(md, "Stats row").split("·")]
    p, ch = load()
    build_assets(p)
    t = TEMPLATE.read_text()

    t_title = html.escape(title, quote=False)
    meta = f"""<title>{t_title} &mdash; Brian Bergstrom</title>
<meta name="description" content="{html.escape(DESCRIPTION)}">
<link rel="canonical" href="{URL}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Brian Bergstrom">
<meta property="og:title" content="{t_title} &mdash; Brian Bergstrom">
<meta property="og:description" content="{html.escape(DESCRIPTION)}">
<meta property="og:image" content="https://bergstromgis.com/images/{SLUG}.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{html.escape(OG_ALT)}">
<meta property="og:url" content="{URL}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t_title} &mdash; Brian Bergstrom">
<meta name="twitter:description" content="{html.escape(DESCRIPTION)}">
<meta name="twitter:image" content="https://bergstromgis.com/images/{SLUG}.jpg">"""
    t = re.sub(r"<title>.*?<meta name=\"twitter:image\"[^>]*>", lambda _: meta, t, count=1, flags=re.S)
    t = re.sub(r"<style>.*?</style>", lambda _: STYLE, t, count=1, flags=re.S)
    # keep the template's #redmap SVG filter: the site header (brand.css) uses it to turn the map red

    stats = "".join(f'<span class="stat">{html.escape(s)}</span>' for s in stats_row)
    figures = "".join(f"<div><b>{b}</b><span>{s}</span></div>" for b, s in STATS)
    evidence = f"""    <div class="evidence-panel">
      <p>The notebook, the figure script and the page builder are in the repo. Every number comes from the
      Census API, so anyone with a free Census key can rebuild it.</p>
      <a class="btn btn-outline" href="{REPO}" target="_blank" rel="noopener">
        View the code <span class="visually-hidden">(opens in a new tab)</span>
      </a>
    </div>"""
    js = VIZ_JS.replace("__DATA__", viz_json(p, ch)).replace("__COLORS__", json.dumps(COLORS))
    middle = f"""<a class="breadcrumb" href="../work-civic.html">&larr; Back to civic work</a>

    <header class="project-header">
      <span class="tag tag-civic">Civic &mdash; Data story</span>
      <h1>{t_title}</h1>
      <p class="subtitle">{inline(subtitle)}</p>
      <div class="meta-row">
        {stats}
      </div>
    </header>
  </div>

  <div class="project-hero-media">
    <div class="media-inner">
      <img src="../{SLUG}/00-hero.webp" width="1200" height="630" alt="{html.escape(OG_ALT)}">
    </div>
  </div>

  <div class="project-body">
    <div class="figures">{figures}</div>
{body_html(md, VIZ_HTML + chr(10) + table_view(ch))}

{evidence}
  </div>
{js}
    </div>

    <aside class="blog-sidebar\""""
    a = t.index('<a class="breadcrumb"')
    b = t.index('<aside class="blog-sidebar"') + len('<aside class="blog-sidebar"')
    t = t[:a] + middle + t[b:]
    assert "cuba" not in t.lower().replace("cuba-blackouts.html", ""), "template text leaked"
    assert 'id="redmap"' in t, "lost the #redmap header filter"
    PAGE.write_text(t)
    print(f"wrote {PAGE} ({len(t):,} bytes) and {len(list(ASSETS.iterdir()))} assets")


if __name__ == "__main__":
    build()
