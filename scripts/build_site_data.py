"""Build data/khartoum.json for the story and the map from the analysis outputs.
Inputs: the GeoJSON layers exported from the analysis (demand, facilities, hexagons, locality)
and the 332 x 39 drive-time matrix T.npy (minutes, ArcGIS Network Analyst OD cost matrix)."""
import json, sys, numpy as np, pandas as pd
SRC = sys.argv[1] if len(sys.argv) > 1 else "story_mock/data.json"
OUT = sys.argv[2] if len(sys.argv) > 2 else "kh_an/out"
DST = sys.argv[3] if len(sys.argv) > 3 else "data/khartoum.json"
d = json.load(open(SRC)); T = np.load(f"{OUT}/T.npy")
r5 = lambda c: [round(c[0], 5), round(c[1], 5)]
AR = {"H1":"مستشفى الرباط الجامعي","H2":"مستشفى إبراهيم مالك التعليمي","H3":"مركز السودان للقلب","H4":"المستشفى التركي",
 "H5":"مستشفى مكة للعيون","H6":"مستشفى سوبا الجامعي","H7":"مستشفى بشائر التعليمي","H8":"مستشفى ابن سينا",
 "H9":"مستشفى الأكاديمي الخيري","H10":"مستشفى سعد أبو العلا","H11":"مستشفى الخرطوم","C1":"مستشفى مهرة",
 "C2":"مستشفى جرش الدولي التخصصي","C3":"مستشفى مكة","C4":"مستشفى يسبشن التخصصي","C5":"مستشفى الشيخ","C6":"مستشفى دار الفؤاد",
 "C7":"مركز سمير الصحي","C8":"مركز الخرطوم لرعاية الثدي","C9":"مستشفى الأطباء","C10":"مستشفى بست كير","C11":"مدينة المعلم الطبية",
 "C12":"المركز الطبي لجامعة الخرطوم","C13":"مركز النيلين للتشخيص الطبي","C14":"مركز السجانة الصحي","C15":"مركز حمدنا الله الصحي",
 "C16":"مركز إنقاذ الحي الصحي المرجعي","C17":"عيادة الأمل","C18":"مركز الكلاكلة الصحي","C19":"مركز القلعة الصحي","C28":"مستشفى رويال كير"}
FIX = {"KHARTOUM HOSPITAL":"Khartoum Hospital","yasbshtion Hospital Specializtion":"Yasbshtion Specialised Hospital",
 "khsrtoum besast care center":"Khartoum Breast Care Centre","Alakadimiy charity hospital":"Alakadimiy Charity Hospital",
 "Samir health center":"Samir Health Centre","Health center Hamdana Allah":"Hamdana Allah Health Centre","Hope clinic":"Hope Clinic",
 "Health center of the castle":"Al-Qalaa Health Centre","Health Center District rescue Reference":"District Rescue Reference Health Centre",
 "Al - Sejana Health Center":"Al-Sejana Health Centre","Al - Kalakala Health Center":"Al-Kalakala Health Centre",
 "Khartoum University Medical Ce":"Khartoum University Medical Centre","Neilen Medical Diagnostic Center":"Neelain Medical Diagnostic Centre"}
fac = []
for f in d["fac"]["features"]:
    p = f["properties"]; c = p["Code"]; nm = FIX.get(p["Name"], p["Name"])
    if nm.startswith("Unnamed candidate"): nm = f"Candidate site {c}"
    fac.append(dict(code=c, en=nm, ar=AR.get(c, f"موقع مرشح {c}"), h=int(c[0] == "H"), s1=p["Status_S1"], s1b=p["Status_S1b"],
                    rob=p["Robust_P4"], sel=p["Sel_Count"], mc=round(p["MC_S1b_pct"] or 0, 1), mc0=0,
                    rb=p["Risk_Band"] if p["Risk_Band"] != "None" else None, rs=p["Risk_Score"], lost=p["Pop_Lost5"], xy=r5(f["geometry"]["coordinates"])))
mc = pd.read_csv(f"{OUT}/montecarlo_selection.csv").set_index("code")
for x in fac:
    if x["code"] in mc.index: x["mc0"] = round(float(mc.loc[x["code"], "S0"]), 1)
dem = d["demand"]["features"]
D = dict(xy=[r5(f["geometry"]["coordinates"]) for f in dem], pop=[int(f["properties"]["Pop2008"]) for f in dem],
         nm=[f["properties"]["Name_Place"] or "" for f in dem])
hexes = []
for h in d["hex"]["features"]:
    p = h["properties"]
    if p["Pop2008"]:
        hexes.append(dict(g=[r5(c) for c in h["geometry"]["coordinates"][0]], dt=round(p["dT_War"], 2), pop=int(p["Pop2008"]), t0=round(p["T_S0"], 2), t1=round(p["T_S1b"], 2)))
L = d["loc"]; geo = (L["features"][0] if "features" in L else L)["geometry"]
geo["coordinates"] = [[[r5(c) for c in ring] for ring in poly] for poly in geo["coordinates"]]
res = pd.read_csv(f"{OUT}/results_all.csv")
pc = [35.21] + [round(float(res[(res.scenario.str.startswith("S1b")) & (res.model == "MCLP") & (res.cutoff == 5.0) & (res.p == p)].cov5.iloc[0]), 1) for p in range(1, 7)]
pm = [None] + [round(float(res[(res.scenario.str.startswith("S1b")) & (res.model == "PMED") & (res.p == p)].cov5.iloc[0]), 1) for p in range(1, 7)]
par = pd.read_csv(f"{OUT}/pareto_front_p3.csv")[["sites", "wmean", "gini", "cov5"]].round(4).to_dict("records")
risk = pd.read_csv(f"{OUT}/risk_register_implementation.csv")[["id", "risk", "phase", "L", "I", "score", "band", "mitigation"]].to_dict("records")
codes = [x["code"] for x in fac]
out = dict(codes=codes, fac=fac, dem=D, T=[int(round(v * 100)) for v in T.ravel()], hex=hexes, loc=geo,
           closed=dict(S1=[x["code"] for x in fac if x["h"] and x["s1"] == "Closed"], S1b=[x["code"] for x in fac if x["h"] and x["s1b"] == "Closed"]),
           robust=["C2", "C6", "C10", "C25"], pcurve=dict(mclp=pc, pmed=pm, prewar=57.46), pareto=par, risk=risk)
json.dump(out, open(DST, "w"), ensure_ascii=False, separators=(",", ":"))
print("written", DST)
