"""ECO346 Assignment 4 (Section B) - FA24-BED-022 - Python
Reads every file directly from the course repository (no local copies)."""
import io, json, urllib.request
import numpy as np, pandas as pd, geopandas as gpd, mapclassify as mc
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.colors import ListedColormap, BoundaryNorm

BASE = "https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/"
def get(p): return urllib.request.urlopen(BASE + p).read()
R = {}
N = 22; k = ((N - 1) % 126) + 1; R["k"] = k
codes = pd.read_csv(io.BytesIO(get("geo/pslm2019_district_codes.csv")))
focus = codes.iloc[k - 1]; FC = int(focus.dist_code); R["focus"] = f"{focus.pslm_name} ({FC})"
hh = pd.read_csv(io.BytesIO(get("pslm_hh_subset.csv")))
world = gpd.read_file(BASE + "geo/pak_districts_pslm2019.gpkg")
CRS = "EPSG:32642"   # UTM 42N (metric, fine for a country-level view); stated on every map

# ============ Q1 ============
d = hh[hh.hh_inc_remit_for.notna()].copy()           # missing values left out of every share
d["recv"] = (d.hh_inc_remit_for > 0).astype(float)
R["hh_in_file"] = len(hh); R["hh_missing_remit"] = int(hh.hh_inc_remit_for.isna().sum())
def wshare(g): return 100 * np.average(g.recv, weights=g.hhweight)
dist = d.groupby("dist_code").apply(wshare, include_groups=False).rename("share").reset_index()
dist["n_hh"] = d.groupby("dist_code").size().values                   # households used (non-missing)
dist["n_hh_file"] = hh.groupby("dist_code").size().reindex(dist.dist_code).values  # all rows in the file
dist["neff"] = d.groupby("dist_code").apply(lambda g: g.hhweight.sum()**2 / (g.hhweight**2).sum(), include_groups=False).values
R["n_districts"] = len(dist)
m = world.merge(dist, on="dist_code", how="left")
R["map_units"] = len(world); R["map_units_with_value"] = int(m.share.notna().sum())
R["lt50_used"] = int((dist.n_hh < 50).sum()); R["lt50_file"] = int((dist.n_hh_file < 50).sum())
R["zero_share"] = int((dist.share == 0).sum())
R["lt50_list"] = ", ".join(m[m.n_hh < 50].district + " (" + m[m.n_hh < 50].n_hh.astype(int).astype(str) + ")")
R["zero_list"] = ", ".join(m[m.share == 0].district + " (n=" + m[m.share == 0].n_hh.astype(int).astype(str) + ")")
R["max_share"] = f"{m.loc[m.share.idxmax(),'district']} {m.share.max():.1f}"
R["median_share"] = round(dist.share.median(), 2)

# ============ Q2 ============
x = dist.share.values
try:
    q = mc.Quantiles(x, k=5); R["quantile_bins"] = [round(b, 3) for b in q.bins]
except Exception as e: R["quantile_bins"] = f"error: {e}"
R["quantile_raw_percentiles"] = [round(v, 3) for v in np.percentile(x, [20, 40, 60, 80, 100])]
R["quantile_counts"] = [int(c) for c in q.counts] if not isinstance(R["quantile_bins"], str) else None
# own design: zero is its own class, then four quantile classes among the positive shares
pos = x[x > 0]; qb = list(np.percentile(pos, [25, 50, 75])) + [pos.max()]
own_bins = [0.0] + [round(b, 1) for b in qb]; own_bins[-1] = float(np.ceil(x.max()))
R["own_bins_upper"] = own_bins
def own_class(v): return np.nan if pd.isna(v) else (0 if v == 0 else 1 + int(np.searchsorted(own_bins[1:], v, side="left")))
m["own_cls"] = m.share.map(own_class)
fj = mc.FisherJenks(x, k=5); R["fj_bins_upper"] = [round(b, 3) for b in fj.bins]; R["fj_counts"] = [int(c) for c in fj.counts]
m["fj_cls"] = np.where(m.share.notna(), np.nan, np.nan)
m.loc[m.share.notna(), "fj_cls"] = fj.yb
R["own_counts"] = m.own_cls.value_counts().sort_index().astype(int).to_dict()

# ---------- map helper ----------
PAL = ["#f1eef6", "#bdc9e1", "#74a9cf", "#2b8cbe", "#045a8d"]   # one sequential hue (blue), light -> dark
GRAY = "#c8c8c8"
def classmap(ax, col, labels, title):
    d_ = m.to_crs(CRS)
    d_[d_[col].isna()].plot(ax=ax, color=GRAY, edgecolor="white", linewidth=.3)
    for c in range(5):
        s = d_[d_[col] == c]
        if len(s): s.plot(ax=ax, color=PAL[c], edgecolor="white", linewidth=.3)
    small = d_[d_.n_hh < 50]
    small.plot(ax=ax, facecolor="none", edgecolor="#d62728", hatch="////", linewidth=.6)
    ax.set_axis_off(); ax.set_title(title, loc="left", fontsize=11, fontweight="bold")
    h = [Patch(facecolor=PAL[i], label=labels[i]) for i in range(5)]
    h += [Patch(facecolor=GRAY, label="Not surveyed"), Patch(facecolor="white", edgecolor="#d62728", hatch="////", label="Fewer than 50 households")]
    ax.legend(handles=h, loc="upper center", bbox_to_anchor=(.5, 0.02), ncol=4, fontsize=7.5, frameon=False, title="Share of households receiving foreign remittances (%)", title_fontsize=8)
def lab(bins, zero=False):
    lo = [0] + list(bins[:-1]); out = []
    for i, (a, b) in enumerate(zip(lo, bins)):
        out.append("0 (none in sample)" if (zero and i == 0) else f"{a:.1f} to {b:.1f}" if not zero else f"{a:.1f} to {b:.1f}")
    return out
own_labels = ["0 (none in sample)"] + [f"{own_bins[i]:.1f} to {own_bins[i+1]:.1f}" for i in range(4)]
fj_lo = [0.0] + list(fj.bins[:-1]); fj_labels = [f"{a:.1f} to {b:.1f}" for a, b in zip(fj_lo, fj.bins)]
fig, axs = plt.subplots(1, 2, figsize=(15, 7.5))
classmap(axs[0], "own_cls", own_labels, "A. Own classes: zero as its own class + quartiles of the positive shares")
classmap(axs[1], "fj_cls", fj_labels, "B. Fisher-Jenks, 5 classes")
fig.suptitle("Households receiving foreign remittances (weighted %), by district, PSLM 2019-20", x=.02, ha="left", fontsize=14, fontweight="bold")
fig.text(.02, .02, "Source: PSLM 2019-20 household file (weights: hhweight), course repository district map. Projection: UTM zone 42N (EPSG:32642). Gray = not surveyed (Gilgit-Baltistan, Azad Jammu and Kashmir, 5 Balochistan districts).", fontsize=8, color="#444")
fig.savefig("figures/q2_own_vs_fisher_jenks.svg", bbox_inches="tight"); plt.close()

# ============ Q3 ============
pdv = d.groupby("prov_code").apply(wshare, include_groups=False)
R["province_shares"] = {int(k_): round(v, 1) for k_, v in pdv.items()}
names = {1: "Khyber Pakhtunkhwa", 2: "Punjab (with Islamabad)", 3: "Sindh", 4: "Balochistan"}
R["province_shares_named"] = {names[k_]: round(v, 1) for k_, v in pdv.items()}
# check prov_code agrees with map pslm_prov
chk = hh.drop_duplicates("dist_code")[["dist_code", "prov_code"]].merge(world[["dist_code", "pslm_prov"]], on="dist_code")
R["prov_code_matches_map"] = bool((chk.prov_code == chk.pslm_prov).all())
vmax = float(np.ceil(m.share.max())); R["common_scale_max"] = vmax
prov_geo = world.dropna(subset=["pslm_prov"]).dissolve(by="pslm_prov").reset_index()
prov_geo["share"] = prov_geo.pslm_prov.map(pdv)
fig, axs = plt.subplots(1, 2, figsize=(15, 7))
for ax, df, ttl in [(axs[0], m, "A. Provinces (4)"), (axs[1], m, "B. Districts (126)")]:
    pass
cmap = "Blues"
nd = world[world.in_pslm == 0].to_crs(CRS)
for ax, df, ttl in [(axs[0], prov_geo, "A. Province shares (4 provinces)"), (axs[1], m, "B. District shares (126 districts)")]:
    dd = df.to_crs(CRS)
    nd.plot(ax=ax, color=GRAY, edgecolor="white", linewidth=.3)
    dd.dropna(subset=["share"]).plot(ax=ax, column="share", cmap=cmap, vmin=0, vmax=vmax, edgecolor="white", linewidth=.3)
    ax.set_axis_off(); ax.set_title(ttl, loc="left", fontsize=11, fontweight="bold")
sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(0, vmax))
cb = fig.colorbar(sm, ax=axs, orientation="horizontal", fraction=.035, pad=.03, shrink=.5)
cb.set_label("Households receiving foreign remittances, weighted % (same scale on both maps)")
axs[0].legend(handles=[Patch(facecolor=GRAY, label="Not surveyed")], loc="upper left", bbox_to_anchor=(0, .05), frameon=False, fontsize=8)
fig.suptitle("Foreign remittances: province against district, PSLM 2019-20", x=.02, ha="left", fontsize=14, fontweight="bold")
fig.text(.02, -.02, "Source: PSLM 2019-20 (weights: hhweight). Projection: UTM zone 42N (EPSG:32642). Islamabad grouped with Punjab. Gray = not surveyed.", fontsize=8, color="#444")
fig.savefig("figures/q3_province_vs_district.svg", bbox_inches="tight"); plt.close()
# districts whose story differs most from their province
m["prov_share"] = m.pslm_prov.map(pdv); m["gap"] = m.share - m.prov_share
R["biggest_gap_above"] = m.dropna(subset=["gap"]).nlargest(5, "gap")[["district", "share", "prov_share", "n_hh"]].round(1).to_dict("records")
R["zero_vs_prov"] = m[m.share == 0][["district", "prov_share"]].round(1).to_dict("records")

# ============ Q4 ============
fr = m[m.dist_code == FC].iloc[0]
R["focus_share"] = round(float(fr.share), 3); R["focus_n_used"] = int(fr.n_hh); R["focus_n_file"] = int(fr.n_hh_file)
R["focus_fj_class"] = int(fr.fj_cls) + 1; R["focus_own_class"] = int(fr.own_cls)
R["focus_prov_share"] = round(float(fr.prov_share), 1)
R["focus_neff"] = round(float(fr.neff), 1)
fr_d = d[d.dist_code == FC]; R["focus_unweighted_recv"] = int(fr_d.recv.sum())

# ============ Q5: redesign = district dot plot with 95% intervals (Wilson, Kish effective n) ============
z = 1.96; p = dist.share / 100; ne = dist.neff
den = 1 + z**2 / ne
dist["lo"] = 100 * (p + z**2 / (2 * ne) - z * np.sqrt(p * (1 - p) / ne + z**2 / (4 * ne**2))) / den
dist["hi"] = 100 * (p + z**2 / (2 * ne) + z * np.sqrt(p * (1 - p) / ne + z**2 / (4 * ne**2))) / den
dist = dist.merge(world[["dist_code", "district", "pslm_prov"]], on="dist_code")
dist["prov"] = dist.pslm_prov.map(names)
dist["width"] = dist.hi - dist.lo
R["ci_median_width"] = round(dist.width.median(), 1); R["ci_width_lt50_median"] = round(dist[dist.n_hh < 50].width.median(), 1)
R["ci_width_ge200_median"] = round(dist[dist.n_hh >= 200].width.median(), 1)
# how many FJ classes does each district's interval span?
cls_of = lambda v: int(np.searchsorted(fj.bins, v, side="left").clip(0, 4))
dist["c_lo"] = dist.lo.map(cls_of); dist["c_hi"] = dist.hi.map(cls_of)
R["interval_spans_2plus_classes"] = int(((dist.c_hi - dist.c_lo) >= 1).sum())
R["interval_spans_3plus_classes"] = int(((dist.c_hi - dist.c_lo) >= 2).sum())
fig, axs = plt.subplots(1, 4, figsize=(17, 13), gridspec_kw={"width_ratios": [1, 1, 1, 1]})
colors = {"Khyber Pakhtunkhwa": "#2a9d8f", "Punjab (with Islamabad)": "#264653", "Sindh": "#e9a23b", "Balochistan": "#b5446e"}
for ax, (pn, col) in zip(axs, colors.items()):
    s = dist[dist.prov == pn].sort_values("share")
    y = np.arange(len(s))
    ax.hlines(y, s.lo, s.hi, color=col, alpha=.55, linewidth=1.6)
    ax.scatter(s.share, y, s=np.where(s.n_hh < 50, 26, 22), color=col, zorder=3,
               marker="D", edgecolor=np.where(s.n_hh < 50, "#d62728", "none"), linewidth=1.2)
    ax.set_yticks(y); ax.set_yticklabels([f"{a.title()} (n={b})" for a, b in zip(s.district, s.n_hh)], fontsize=7)
    ax.axvline(pdv[[k_ for k_, v in names.items() if v == pn][0]], color="#555", linestyle="--", linewidth=1)
    ax.set_xlim(0, 60); ax.set_title(f"{pn}: {len(s)} districts", loc="left", fontsize=10, fontweight="bold")
    ax.grid(axis="x", color="#e5e5e5"); ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_xlabel("% of households receiving foreign remittances")
fig.suptitle("Foreign remittances by district with 95% intervals, PSLM 2019-20: many district differences are within sampling noise", x=.02, y=.96, ha="left", fontsize=13, fontweight="bold")
fig.text(.02, .93, "Dot = weighted share; line = 95% Wilson interval using Kish effective sample size; dashed line = provincial share; red-rimmed dots = fewer than 50 households. Not surveyed: Gilgit-Baltistan, AJK, 5 Balochistan districts (no data, no dots). Source: PSLM 2019-20.", fontsize=8, color="#444")
fig.subplots_adjust(top=.88, wspace=.9)
fig.savefig("figures/q5_redesign_intervals.svg", bbox_inches="tight"); plt.close()

dist.to_csv("figures/district_shares.csv", index=False)
json.dump(R, open("figures/results.json", "w"), indent=1, default=str)
print(json.dumps(R, indent=1, default=str))
