"""Khartoum health-facility location analysis (population-weighted, scenario-based).
Input: road-network OD matrix from the authors' ArcGIS Pro network dataset (332 x 39).
"""
import json, itertools, warnings
import numpy as np, pandas as pd, geopandas as gpd, pulp
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
warnings.filterwarnings("ignore")
U = "input"
OUT = "out"
import os; os.makedirs(OUT, exist_ok=True)

# ---------- data ----------
od = pd.read_csv(f"{U}/OD_matrix.csv")
pop = gpd.read_file(f"{U}/analysis_data/Population.geojson")
H = gpd.read_file(f"{U}/analysis_data/Hospital_goverment.geojson")
C = gpd.read_file(f"{U}/analysis_data/Health_Clinic.geojson")
loc = gpd.read_file(f"{U}/analysis_data/khartoum_localty.geojson")
H["fname"] = H.Name.str.strip(); H["key"] = [f"Hospital_goverment_{i+1}" for i in range(len(H))]
C["fname"] = [str(n).strip() if isinstance(n, str) else f"Unnamed candidate C{i+1}" for i, n in enumerate(C.Name)]
C["key"] = [f"Health_Clinic_{i+1}" for i in range(len(C))]
C["code"] = [f"C{i+1}" for i in range(len(C))]
H["code"] = [f"H{i+1}" for i in range(len(H))]
fac = pd.concat([H[["key", "fname", "code", "geometry"]], C[["key", "fname", "code", "geometry"]]], ignore_index=True)
fac["type"] = ["existing"] * len(H) + ["candidate"] * len(C)
keys = fac.key.tolist()
T = od.pivot(index="Population_OBJECTID", columns="DestName", values="Total_Minutes")[keys].sort_index().values
w = pop.Total_Population2008.values.astype(float)
nI, nJ = T.shape; EX = list(range(len(H))); CA = list(range(len(H), nJ))
Wtot = w.sum()
idx = {n: i for i, n in enumerate(fac.fname)}
war = json.load(open("data/war_scenario.json"))
SCEN = {
    "S0 pre-war": (EX, CA),
    "S1 war core": ([j for j in EX if fac.fname[j] not in war["S1_war_core"]["closed_required"]], CA),
    "S1b war extended": ([j for j in EX if fac.fname[j] not in war["S1b_war_extended"]["closed_required"]],
                         [j for j in CA if fac.fname[j] not in war["S1b_war_extended"]["closed_candidates"]]),
}
CUTS = [5, 10, 15]; PS = range(0, 9)

def wgini(x, wt):
    o = np.argsort(x); x, wt = x[o], wt[o]
    cw = np.cumsum(wt) / wt.sum(); cxw = np.cumsum(x * wt) / (x * wt).sum()
    cw = np.r_[0, cw]; cxw = np.r_[0, cxw]
    return 1 - np.sum((cw[1:] - cw[:-1]) * (cxw[1:] + cxw[:-1]))

def metrics(open_):
    d = T[:, open_].min(1)
    m = {"wmean": (d * w).sum() / Wtot, "max": d.max(),
         "p90": np.interp(0.9, np.cumsum(w[np.argsort(d)]) / Wtot, np.sort(d)),
         "gini": wgini(d, w)}
    for c in CUTS: m[f"cov{c}"] = 100 * w[d <= c].sum() / Wtot
    return m, d

def solve(kind, E, K, p, cut=None):
    prob = pulp.LpProblem(kind, pulp.LpMaximize if kind == "MCLP" else pulp.LpMinimize)
    J = E + K
    x = {j: pulp.LpVariable(f"x{j}", cat="Binary") for j in J}
    for j in E: prob += x[j] == 1
    prob += pulp.lpSum(x[j] for j in K) == p
    if kind == "MCLP":
        y = {i: pulp.LpVariable(f"y{i}", 0, 1) for i in range(nI)}
        prob += pulp.lpSum(w[i] * y[i] for i in range(nI))
        for i in range(nI):
            prob += y[i] <= pulp.lpSum(x[j] for j in J if T[i, j] <= cut)
    else:
        z = {(i, j): pulp.LpVariable(f"z{i}_{j}", 0, 1) for i in range(nI) for j in J}
        for i in range(nI):
            prob += pulp.lpSum(z[i, j] for j in J) == 1
            for j in J: prob += z[i, j] <= x[j]
        if kind == "PMED":
            prob += pulp.lpSum(w[i] * T[i, j] * z[i, j] for i in range(nI) for j in J)
        else:  # PCENTER
            D = pulp.LpVariable("D", 0)
            prob += D
            for i in range(nI): prob += pulp.lpSum(T[i, j] * z[i, j] for j in J) <= D
    prob.solve(pulp.PULP_CBC_CMD(msg=0, timeLimit=120))
    return sorted(j for j in K if x[j].value() > 0.5)

def lscp(E, K, cut):
    cover = [i for i in range(nI) if any(T[i, j] <= cut for j in E + K)]
    prob = pulp.LpProblem("LSCP", pulp.LpMinimize)
    x = {j: pulp.LpVariable(f"x{j}", cat="Binary") for j in K}
    prob += pulp.lpSum(x.values())
    for i in cover:
        if not any(T[i, j] <= cut for j in E):
            prob += pulp.lpSum(x[j] for j in K if T[i, j] <= cut) >= 1
    prob.solve(pulp.PULP_CBC_CMD(msg=0))
    sel = sorted(j for j in K if x[j].value() > 0.5)
    return sel, 100 * w[cover].sum() / Wtot

rows, sel_rows = [], []
base = {}
for s, (E, K) in SCEN.items():
    m, d = metrics(E); base[s] = d
    rows.append(dict(scenario=s, model="baseline (no new site)", cutoff=None, p=0, sites="", **m))
    for p in range(1, 9):
        for kind, cuts in [("MCLP", CUTS), ("PMED", [None]), ("PCENTER", [None])]:
            for cut in cuts:
                sel = solve(kind, E, K, p, cut)
                m2, _ = metrics(E + sel)
                rows.append(dict(scenario=s, model=kind, cutoff=cut, p=p,
                                 sites=";".join(fac.code[j] for j in sel), **m2))
                for j in sel: sel_rows.append(dict(scenario=s, model=kind, cutoff=cut, p=p, site=fac.code[j]))
    for cut in CUTS:
        sel, maxcov = lscp(E, K, cut)
        m2, _ = metrics(E + sel)
        rows.append(dict(scenario=s, model="LSCP", cutoff=cut, p=len(sel), sites=";".join(fac.code[j] for j in sel),
                         lscp_coverable=maxcov, **m2))
    print("done", s)
res = pd.DataFrame(rows); res.to_csv(f"{OUT}/results_all.csv", index=False)
pd.DataFrame(sel_rows).to_csv(f"{OUT}/selections_long.csv", index=False)

# ---------- robust (max-min) MCLP across scenarios ----------
def robust(p, cut):
    prob = pulp.LpProblem("ROB", pulp.LpMaximize)
    x = {j: pulp.LpVariable(f"x{j}", cat="Binary") for j in CA}
    prob += pulp.lpSum(x.values()) == p
    Z = pulp.LpVariable("Z", 0)
    prob += Z
    for s, (E, K) in SCEN.items():
        y = {i: pulp.LpVariable(f"y{s[:3]}{i}", 0, 1) for i in range(nI)}
        for i in range(nI):
            prob += y[i] <= pulp.lpSum(1 for j in E if T[i, j] <= cut) + pulp.lpSum(x[j] for j in K if T[i, j] <= cut)
        prob += Z <= pulp.lpSum(w[i] * y[i] for i in range(nI))
    prob.solve(pulp.PULP_CBC_CMD(msg=0))
    return sorted(j for j in CA if x[j].value() > 0.5)
rob = []
for cut in CUTS:
    for p in [1, 2, 3, 4, 5]:
        sel = robust(p, cut)
        r = dict(cutoff=cut, p=p, sites=";".join(fac.code[j] for j in sel))
        regret = []
        for s, (E, K) in SCEN.items():
            sel_s = [j for j in sel if j in K]
            r[f"cov_{s[:3].strip()}"] = metrics(E + sel_s)[0][f"cov{cut}"]
            best = res[(res.scenario == s) & (res.model == "MCLP") & (res.cutoff == cut) & (res.p == p)][f"cov{cut}"].iloc[0]
            regret.append(best - r[f"cov_{s[:3].strip()}"])
        r["max_regret_pp"] = max(regret)
        # regret of the S0-optimal plan
        s0sel = [fac.code.tolist().index(c) for c in res[(res.scenario == "S0 pre-war") & (res.model == "MCLP") & (res.cutoff == cut) & (res.p == p)].sites.iloc[0].split(";")]
        rg = []
        for s, (E, K) in SCEN.items():
            best = res[(res.scenario == s) & (res.model == "MCLP") & (res.cutoff == cut) & (res.p == p)][f"cov{cut}"].iloc[0]
            rg.append(best - metrics(E + [j for j in s0sel if j in K])[0][f"cov{cut}"])
        r["S0plan_max_regret_pp"] = max(rg)
        rob.append(r)
rob = pd.DataFrame(rob); rob.to_csv(f"{OUT}/robust_mclp.csv", index=False)

# ---------- Pareto (exhaustive p<=3, S0) ----------
par = []
for p in [1, 2, 3]:
    for comb in itertools.combinations(CA, p):
        m, _ = metrics(EX + list(comb))
        par.append(dict(p=p, sites=";".join(fac.code[j] for j in comb), **m))
par = pd.DataFrame(par); par.to_csv(f"{OUT}/pareto_enum.csv", index=False)

fac.drop(columns="geometry").to_csv(f"{OUT}/facility_codes.csv", index=False)
pd.DataFrame({"pid": range(1, nI + 1), "name": pop.Name_Place, "pop2008": w,
              **{f"t_{s[:3].strip()}": base[s] for s in SCEN}}).to_csv(f"{OUT}/demand_baseline_times.csv", index=False)
np.save(f"{OUT}/T.npy", T)
print(res[res.model == "baseline (no new site)"][["scenario", "wmean", "max", "p90", "gini", "cov5", "cov10", "cov15"]])
print(rob)
