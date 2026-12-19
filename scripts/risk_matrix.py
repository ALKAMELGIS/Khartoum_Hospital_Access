import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm, patheffects as pe
from matplotlib.patches import Rectangle
for f in fm.findSystemFonts():
    if any(k in f for k in ["CrimsonText", "FiraSans", "firasans", "crimsontext"]): fm.fontManager.addfont(f)
import symbols_E as SY
PAPER, INK = "#f3f5f3", "#2f3337"
plt.rcParams.update({"font.family": "Fira Sans", "text.color": INK})
OUT = "out"
r = pd.read_csv(f"{OUT}/knockout_impact.csv")
def lik(z):
    if z.status == "closed S1": return 5
    if z.status == "disrupted S1b": return 4
    return 3 if z.dist_closed_km <= 2 else (2 if z.dist_closed_km <= 5 else 1)
def imp(p): return 1 if p < 5000 else 2 if p < 25000 else 3 if p < 60000 else 4 if p < 100000 else 5
r["L"] = r.apply(lik, axis=1); r["I"] = r.pop_lost.apply(imp); r["score"] = r.L * r.I
r = r.sort_values(["score", "pop_lost"], ascending=False).reset_index(drop=True); r["n"] = r.index + 1
r.to_csv(f"{OUT}/risk_register_facilities.csv", index=False)
CL = {1: "#e3f4ec", 2: "#a6e8cf", 3: "#f7e3b5", 4: "#f6b48a", 5: "#e8775b"}
def band(s): return 1 if s <= 3 else 2 if s <= 6 else 3 if s <= 10 else 4 if s <= 15 else 5
fig = plt.figure(figsize=(13.5, 8.4), facecolor=PAPER)
fig.text(0.035, 0.955, "KHARTOUM LOCALITY · FACILITY RISK MATRIX", fontsize=8.5, color="#6b7471", va="top")
fig.text(0.035, 0.925, "Which hospitals the network cannot afford to lose", fontsize=22, fontweight="bold", va="top")
fig.text(0.035, 0.862, "Likelihood of disruption × impact of losing each facility in the planned network (11 hospitals + 4 robust sites)", fontsize=10.5, color="#56605d", va="top")
ax = fig.add_axes([0.08, 0.1, 0.42, 0.68]); ax.set_xlim(0.5, 5.5); ax.set_ylim(0.5, 5.5); ax.set_aspect("equal")
for i in range(1, 6):
    for j in range(1, 6):
        ax.add_patch(Rectangle((i - .5, j - .5), 1, 1, fc=CL[band(i * j)], ec=PAPER, lw=2.5, zorder=1))
LB = ["Low", "Low–Med", "Medium", "Med–High", "High"]
ax.set_xticks(range(1, 6)); ax.set_xticklabels(["< 5k", "5–25k", "25–60k", "60–100k", "> 100k"], fontsize=8)
ax.set_yticks(range(1, 6)); ax.set_yticklabels(["> 5 km from a\nclosed hospital", "2–5 km", "≤ 2 km", "Disrupted\n(Apr 2023)", "Closed or\nattacked"], fontsize=7.5)
for s in ax.spines.values(): s.set_visible(False)
ax.tick_params(length=0)
ax.set_xlabel("Impact: residents who would lose 5-min access", fontsize=9, labelpad=8)
ax.set_ylabel("Likelihood of disruption (evidence-based proxy)", fontsize=9, labelpad=8)
from collections import defaultdict
cell = defaultdict(list)
for _, z in r.iterrows(): cell[(z.I, z.L)].append(z)
for (i, l), zs in cell.items():
    k = len(zs); cols = min(k, 3)
    for m, z in enumerate(zs):
        dx = ((m % cols) - (cols - 1) / 2) * 0.3; dy = -((m // cols) - ((k - 1) // cols) / 2) * 0.3
        kind = "rec" if z.code.startswith("C") else ("closed" if z.status != "operating/new" else "hosp")
        SY.draw(ax, kind, np.array([i + dx]), np.array([l + dy]), 15 if kind != "rec" else 18)
        ax.text(i + dx + 0.12, l + dy + 0.12, str(z.n), fontsize=7, fontweight="bold", zorder=20,
                path_effects=[pe.withStroke(linewidth=2, foreground="w")])
# register
fig.text(0.56, 0.79, "Risk register", fontsize=12, fontweight="bold", family="Crimson Text")
hdr = ["#", "Facility", "L", "I", "Residents losing\n5-min access", "Status / evidence"]
xs = [0.56, 0.58, 0.79, 0.81, 0.835, 0.9]
for x, h in zip(xs, hdr): fig.text(x, 0.765, h, fontsize=7.3, fontweight="bold", va="top")
for k, z in r.iterrows():
    y = 0.725 - k * 0.04
    st = {"closed S1": "Closed, Apr 2023", "disrupted S1b": "Power cut, Apr 2023"}.get(z.status, "New site" if z.code.startswith("C") else "Operating")
    vals = [str(z.n), f"{z.code} {z['name'][:30]}", str(z.L), str(z.I), f"{z.pop_lost:,.0f}", st]
    for x, v in zip(xs, vals): fig.text(x, y, v, fontsize=7.3, va="top", color=INK if z.score >= 10 else "#56605d", fontweight="bold" if z.score >= 15 else "normal")
fig.text(0.035, 0.022, "Impact = residents (2008 census) who drop beyond 5 min if that single facility fails, from the 332 × 39 network OD matrix. Likelihood = documented April 2023 status, else distance to the nearest closed hospital — "
         "an evidence-based proxy and expert judgement, not a probability.", fontsize=6.4, color="#7a827f")
fig.savefig(f"{OUT}/Fig10_risk_matrix.png", dpi=300, facecolor=PAPER); plt.close()
print(r[["n", "code", "L", "I", "score", "pop_lost"]].to_string())
