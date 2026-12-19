import numpy as np, pandas as pd, pulp, json, time
T = np.load("out/T.npy"); d = pd.read_csv("out/demand_baseline_times.csv"); w0 = d.pop2008.values
fc = pd.read_csv("out/facility_codes.csv"); war = json.load(open("data/war_scenario.json"))
EX = list(range(11)); CA = list(range(11, 39))
E1 = [j for j in EX if fc.fname[j] not in war["S1b_war_extended"]["closed_required"]]
K1 = [j for j in CA if fc.fname[j] not in war["S1b_war_extended"]["closed_candidates"]]
def mclp(Tm, w, E, K, p, S=5):
    a = Tm <= S; pre = a[:, E].any(1)
    pr = pulp.LpProblem("m", pulp.LpMaximize); x = {j: pulp.LpVariable(f"x{j}", cat="Binary") for j in K}
    idx = [i for i in range(len(w)) if not pre[i]]
    y = {i: pulp.LpVariable(f"y{i}", 0, 1) for i in idx}
    pr += pulp.lpSum(w[i] * y[i] for i in idx); pr += pulp.lpSum(x.values()) == p
    for i in idx: pr += y[i] <= pulp.lpSum(x[j] for j in K if a[i, j])
    pr.solve(pulp.PULP_CBC_CMD(msg=0)); return [j for j in K if x[j].value() > .5]
rng = np.random.default_rng(42); N = 300; rows = []; t0 = time.time()
for r in range(N):
    Tm = T * np.exp(rng.normal(0, 0.15, T.shape))          # ±15% travel-time noise per OD pair
    Tm = Tm * rng.uniform(1.0, 1.3)                          # network-wide wartime slowdown 0-30%
    w = w0 * rng.lognormal(0, 0.3, len(w0))                 # demand uncertainty (displacement, growth)
    for scen, E, K in [("S0", EX, CA), ("S1b", E1, K1)]:
        for j in mclp(Tm, w, E, K, 4): rows.append(dict(run=r, scen=scen, code=fc.code[j]))
res = pd.DataFrame(rows)
freq = (res.groupby(["scen", "code"]).size() / N * 100).unstack(0).fillna(0).sort_values("S1b", ascending=False)
freq["name"] = freq.index.map(dict(zip(fc.code, fc.fname)))
freq.to_csv("out/montecarlo_selection.csv"); print(freq.head(12).round(1)); print("sec", round(time.time() - t0))
