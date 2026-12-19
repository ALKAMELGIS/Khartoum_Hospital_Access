"""Implementation-risk matrix (Fig. 12) and facility risk map (Fig. 11)."""
import numpy as np, pandas as pd
src = open('atlas_maps.py').read().split('# ================= MAP 1')[0]
exec(src)
from matplotlib.patches import Rectangle
from collections import defaultdict
CL = {1: "#e3f4ec", 2: "#a6e8cf", 3: "#f7e3b5", 4: "#f6b48a", 5: "#e8775b"}
def band(s): return 1 if s <= 3 else 2 if s <= 6 else 3 if s <= 10 else 4 if s <= 15 else 5
BANDN = {1: "Low", 2: "Low–Med", 3: "Medium", 4: "Med–High", 5: "High"}

# ---------------- implementation risk register ----------------
PH = {"Security": "#42358f", "Operations": "#3f8fa6", "Data & model": "#a2338f"}
IR = pd.DataFrame([
    ("R1", "Attacks on health care and insecurity at new sites", "Security", 5, 5, "WHO verified 50 attacks by mid-July 2023 and more than 100 later [53, 54]", "Prioritise sites away from front lines; humanitarian notification; flexible mobile clinics"),
    ("R2", "Health-worker displacement and staff shortages", "Operations", 4, 5, "67% (60 of 89) hospitals in conflict-affected states not functional, mid-2023 [53]", "Staff incentives; task-sharing; pair new sites with surviving hospitals"),
    ("R3", "Electricity and fuel shortages", "Operations", 4, 4, "Ibrahim Malik Teaching Hospital lost generator fuel in April 2023 [47]", "Solar-hybrid power; fuel reserves at the four robust sites"),
    ("R4", "Medical supply and pharmaceutical chain disruption", "Operations", 4, 4, "Supply interruptions reported in WHO situation reports [53]", "Pre-positioned stocks; shared warehouse for the robust plan"),
    ("R5", "Population displacement makes 2008 demand outdated", "Data & model", 5, 3, "Large-scale displacement out of Khartoum since April 2023 (Section 6.2)", "Re-run models with current gridded population and displacement data"),
    ("R6", "Road closures and checkpoints lengthen real travel times", "Security", 4, 3, "Network assumes normal, uncongested roads (Section 6.2)", "Add barriers to the network; favour sites reachable on several routes"),
    ("R7", "Funding shortfall for opening or upgrading sites", "Operations", 3, 4, "Plan requires 4 new sites to restore pre-war 5-min access (Section 5.5)", "Stage investment: Best Care and Dar Al-Fouad first"),
    ("R8", "Uncertain candidate list (9 unnamed sites, none in the south)", "Data & model", 3, 2, "Candidate inventory (Section 4.1)", "Field-verify candidates; add southern candidate sites"),
], columns=["id", "risk", "phase", "L", "I", "evidence", "mitigation"])
IR["score"] = IR.L * IR.I; IR["band"] = IR.score.apply(lambda s: BANDN[band(s)])
IR.to_csv(f"{OUT}/risk_register_implementation.csv", index=False)

fig = plt.figure(figsize=(13.5, 8.4), facecolor=PAPER)
fig.text(0.035, 0.955, "KHARTOUM LOCALITY · IMPLEMENTATION RISK MATRIX", fontsize=8.5, color="#6b7471", va="top")
fig.text(0.035, 0.925, "What could stop the plan from working", fontsize=22, fontweight="bold", va="top")
fig.text(0.035, 0.862, "Likelihood × impact of eight risks to delivering the robust four-site plan, coloured by risk group (expert judgement, evidence in Table 7)", fontsize=10.5, color="#56605d", va="top")
ax = fig.add_axes([0.08, 0.1, 0.42, 0.68]); ax.set_xlim(0.5, 5.5); ax.set_ylim(0.5, 5.5); ax.set_aspect("equal")
for i in range(1, 6):
    for j in range(1, 6): ax.add_patch(Rectangle((i - .5, j - .5), 1, 1, fc=CL[band(i * j)], ec=PAPER, lw=2.5))
lab = ["Very low", "Low", "Moderate", "High", "Very high"]
ax.set_xticks(range(1, 6)); ax.set_xticklabels(lab, fontsize=8); ax.set_yticks(range(1, 6)); ax.set_yticklabels(["Rare", "Unlikely", "Possible", "Likely", "Almost certain"], fontsize=8)
for s in ax.spines.values(): s.set_visible(False)
ax.tick_params(length=0); ax.set_xlabel("Impact on access", fontsize=9, labelpad=8); ax.set_ylabel("Likelihood", fontsize=9, labelpad=8)
cell = defaultdict(list)
for _, z in IR.iterrows(): cell[(z.I, z.L)].append(z)
for (i, l), zs in cell.items():
    for m, z in enumerate(zs):
        dx = (m - (len(zs) - 1) / 2) * 0.34
        ax.scatter(i + dx, l, s=520, fc="w", ec=PH[z.phase], lw=2.2, zorder=5)
        ax.text(i + dx, l, z.id, ha="center", va="center", fontsize=8, fontweight="bold", color=PH[z.phase], zorder=6)
lg = fig.add_axes([0.56, 0.72, 0.4, 0.06]); lg.set_axis_off(); lg.set_xlim(0, 1); lg.set_ylim(0, 1)
for k, (n, c) in enumerate(PH.items()):
    lg.scatter(0.02 + k * 0.3, 0.5, s=180, fc="w", ec=c, lw=2); lg.text(0.06 + k * 0.3, 0.5, n, va="center", fontsize=8.5)
import textwrap
y = 0.66
for _, z in IR.sort_values("score", ascending=False).iterrows():
    fig.text(0.56, y, z.id, fontsize=8.5, fontweight="bold", color=PH[z.phase], va="top")
    fig.text(0.59, y, z.risk, fontsize=8.5, fontweight="bold", va="top")
    fig.text(0.59, y - 0.026, "\n".join(textwrap.wrap("Mitigation: " + z.mitigation, 78)), fontsize=7.6, color="#56605d", va="top", family=SERIF)
    fig.text(0.955, y, f"{z.score}", fontsize=9, fontweight="bold", va="top", ha="right")
    y -= 0.07
fig.text(0.955, 0.69, "Score", fontsize=7.5, ha="right", color="#6b7471")
fig.text(0.035, 0.022, "Ratings are the authors' expert judgement informed by the evidence listed in Table 7 (WHO, OCHA/Insecurity Insight, Sudan Tribune); they are ordinal, not probabilities.", fontsize=6.4, color="#7a827f")
fig.savefig(f"{OUT}/Fig12_implementation_risk.png", dpi=300, facecolor=PAPER); plt.close()

# ---------------- facility risk map ----------------
rr = pd.read_csv(f"{OUT}/risk_register_facilities.csv")
Tm = np.load(f"{OUT}/T.npy"); fc = pd.read_csv(f"{OUT}/facility_codes.csv")
plan = list(range(11)) + [fc.code.tolist().index(c) for c in ["C2", "C6", "C10", "C25"]]
d0 = Tm[:, plan].min(1); nearest = np.array(plan)[Tm[:, plan].argmin(1)]
codes = fc.code.values
# residents depending solely on each high-risk facility (lose 5-min access if it fails)
dep = np.full(len(pop), "", dtype=object)
for j in plan:
    op = [k for k in plan if k != j]; lost = (d0 <= 5) & (Tm[:, op].min(1) > 5); dep[lost] = codes[j]
pop["dep"] = dep
G = pd.concat([H.assign(code=[f"H{i+1}" for i in range(11)]), C.assign(code=[f"C{i+1}" for i in range(28)])], ignore_index=True)
G = G.merge(rr[["code", "n", "L", "I", "score"]], on="code")
G["band"] = G.score.apply(band)
fig = plt.figure(figsize=(13.5, 8.4), facecolor=PAPER); vignette(fig)
ax = fig.add_axes([0.27, 0.06, 0.48, 0.80]); base(ax); setmap(ax)
x0, y0, x1, y1 = LOC.bounds
o = pop.sort_values("pop", ascending=False)
nd = o[o.dep == ""]; ax.scatter(nd.geometry.x, nd.geometry.y, s=size(nd["pop"]) * .6, c="#dde3e1", ec="w", lw=.3, zorder=5)
dd = o[o.dep != ""]
dcol = {c: CL[b] for c, b in zip(G.code, G.band)}
ax.scatter(dd.geometry.x, dd.geometry.y, s=size(dd["pop"]) * .6, c=[dcol[c] for c in dd.dep], ec="#7c8784", lw=.4, zorder=6)
for _, z in G.iterrows():
    ax.scatter(z.geometry.x, z.geometry.y, s=(28 + 6 * z.band) ** 2, fc=CL[z.band], ec="none", alpha=.55, zorder=7)
    kind = "rec" if z.code.startswith("C") else ("closed" if z.L >= 4 else "hosp")
    SY.draw(ax, kind, np.array([z.geometry.x]), np.array([z.geometry.y]))
    ax.annotate(str(z.n), (z.geometry.x, z.geometry.y), xytext=(-12, 9), textcoords="offset points", fontsize=7.5, fontweight="bold", zorder=14,
                path_effects=[pe.withStroke(linewidth=2.2, foreground="w")])
nile_labels(ax); scalebar(ax, x1 - 7000, y0 + 300); north(ax, x1 - 800, y0 + 3500)
header(fig, "Khartoum Locality · single points of failure", "Where one closure cuts access",
       "Facilities ringed by risk band; neighbourhoods coloured by the one facility whose loss would push them beyond 5 minutes")
lg = fig.add_axes([0.035, 0.52, 0.22, 0.22]); lg.set_axis_off(); lg.set_xlim(0, 1); lg.set_ylim(0, 1)
lg.text(0, 0.98, "Risk band (likelihood × impact)", fontsize=8.5, fontweight="bold", va="top")
for k in range(1, 6):
    lg.scatter(0.06 + (k - 1) * 0.19, 0.78, s=260, fc=CL[k], ec="none"); lg.text(0.06 + (k - 1) * 0.19, 0.65, BANDN[k], fontsize=6.8, ha="center")
for i, (k_, t_) in enumerate([("hosp", "Public hospital"), ("closed", "Hospital closed / disrupted, Apr 2023"), ("rec", "Recommended new site")]):
    yy = 0.48 - i * 0.14; SY.draw(lg, k_, np.array([0.05]), np.array([yy]), {"hosp": 13, "closed": 13, "rec": 16}[k_]); lg.text(0.12, yy, t_, fontsize=7.5, va="center")
lg.scatter(0.05, 0.06, s=40, c="#dde3e1", ec="w"); lg.text(0.12, 0.06, "Neighbourhood with a back-up facility", fontsize=7.5, va="center")
top = G.sort_values("score").iloc[-1]
callout(fig, ax, (top.geometry.x + 300, top.geometry.y), (0.79, 0.52),
        f"**{rr.iloc[0]['pop_lost']/1000:.0f} thousand residents** depend on Bashayir Teaching Hospital alone; it closed in the first week of the war.", rad=0.15)
bc = G[G.code == "C10"].iloc[0]
callout(fig, ax, (bc.geometry.x - 300, bc.geometry.y), (0.035, 0.42),
        "**Best Care (C10) becomes critical** Once opened it would carry 105 thousand residents with no 5-min alternative, so it needs protection and back-up power.", rad=-0.3, w=30)
inset_africa(fig, [0.83, 0.07, 0.12, 0.2])
credit(fig, "Single-facility knock-out on the 332 × 39 network OD matrix, planned network = 11 hospitals + robust sites C2, C6, C10, C25 · Likelihood: documented April 2023 status or distance proxy · WGS 84 / UTM 36N")
fig.savefig(f"{OUT}/Fig11_risk_map.png", facecolor=PAPER); plt.close()
print("ok")
