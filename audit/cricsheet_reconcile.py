"""Independent reconciliation of data/results.yaml against the Cricsheet Test archive.
Does not import the wtc package. Usage: python -I cs_reconcile.py tests.zip results.yaml fixtures.yaml"""
import json, sys, zipfile, datetime as dt, yaml
NAMES = {"Australia":"AUS","Bangladesh":"BAN","England":"ENG","India":"IND","New Zealand":"NZ",
         "Pakistan":"PAK","South Africa":"SA","Sri Lanka":"SL","West Indies":"WI"}
z = zipfile.ZipFile(sys.argv[1])
cs = []
for n in z.namelist():
    if not n.endswith(".json"): continue
    info = json.loads(z.read(n))["info"]
    d0 = dt.date.fromisoformat(info["dates"][0])
    if d0 < dt.date(2025, 6, 1): continue
    teams = [NAMES.get(t) for t in info["teams"]]
    o = info.get("outcome", {})
    if "winner" in o: res = NAMES.get(o["winner"], o["winner"])
    else: res = o.get("result", "?")  # draw / tie / no result
    cs.append(dict(file=n, teams=teams, d0=d0, d1=dt.date.fromisoformat(info["dates"][-1]),
                   ndays=len(info["dates"]), venue=info.get("venue"), res=res, by=o.get("by"),
                   method=o.get("method"), event=info.get("event", {}).get("name")))
res = yaml.safe_load(open(sys.argv[2], encoding="utf-8"))["matches"]
fx = yaml.safe_load(open(sys.argv[3], encoding="utf-8"))["matches"]
used, problems = set(), []
print(f"Cricsheet Tests since 2025-06-01: {len(cs)}; latest start {max(c['d0'] for c in cs)}")
print(f"{'id':<12}{'repo':<7}{'cs':<7}{'repo start':<11} {'cs dates':<23}{'repo end':<11}cs venue")
for m in res:
    cand = [c for c in cs if set(c["teams"]) == {m["home"], m["away"]} and abs((c["d0"] - m["start"]).days) <= 3]
    if len(cand) != 1:
        problems.append(f"{m['id']}: {len(cand)} Cricsheet candidates"); print(m["id"], "NO UNIQUE MATCH", len(cand)); continue
    c = cand[0]; used.add(c["file"])
    flags = []
    if str(m["result"]) != c["res"]: flags.append("RESULT")
    if c["d0"] != m["start"]: flags.append("START")
    sched_end = m["start"] + dt.timedelta(days=4)
    if m.get("end") not in (sched_end, c["d1"]): flags.append("END?")
    elif m.get("end") != sched_end: flags.append("end=actual-not-scheduled")
    if flags: problems.append(f"{m['id']}: {flags} repo={m['result']} {m['start']}..{m.get('end')} cs={c['res']} {c['d0']}..{c['d1']}")
    print(f"{m['id']:<12}{str(m['result']):<7}{c['res']:<7}{str(m['start']):<11} {str(c['d0'])+'..'+str(c['d1']):<23}{str(m.get('end')):<11}{c['venue']}  {' '.join(flags)}")
print("\nCricsheet Tests between WTC teams since Jun 2025 NOT matched to results.yaml:")
for c in sorted(cs, key=lambda c: c["d0"]):
    if c["file"] in used: continue
    both = all(c["teams"])
    tag = "fixture" if any(set(c["teams"]) == {f["home"], f["away"]} and abs((c["d0"]-f["start"]).days) <= 3 for f in fx) else ""
    print(f"  {c['file']:<14}{c['d0']} {c['teams']} {c['res']} {c['event']} {'<- both WTC teams' if both else '(non-WTC opponent)'} {tag}")
print("\nPROBLEMS:"); print("\n".join(problems) or "none")
