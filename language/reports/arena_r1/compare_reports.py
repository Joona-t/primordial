import json, sys
def load(p): return json.load(open(p))
def summarize(d):
    a = d["aggregates"]
    out = {"generated": d["generated"], "started": d["started"], "finished": d["finished"],
           "cases": len(d["cases"]), "valid": sum(1 for c in d["cases"] if c.get("valid")),
           "failed": len(d["failures"])}
    samples = {}
    for c in d["cases"]:
        if not c.get("timed"): continue
        for cand in ("primordial","rust"):
            t=(c.get("timing") or {}).get(cand) or {}
            samples[cand] = samples.get(cand, 0) + len(t.get("samples") or [])
            samples[cand+"_warmup"] = samples.get(cand+"_warmup", 0) + len(t.get("warmup_samples") or [])
    out["timed_cases"] = sum(1 for c in d["cases"] if c.get("timed"))
    out["samples"] = samples
    out["aggregates"] = a
    out["runtime_hash"] = {k: (v.get("runtime_hash") or v.get("runtime") or v) for k, v in d["candidates"].items()} if isinstance(d["candidates"], dict) else d["candidates"]
    return out
for p in sys.argv[1:]:
    print("==", p)
    o=summarize(load(p)); o.pop("runtime_hash",None)
    for k,v in o["aggregates"].items():
        if isinstance(v,dict) and "point" in v: o["aggregates"][k]={x:v[x] for x in ("point","low","high")}
    o["aggregates"].pop("note",None)
    print(json.dumps(o, indent=1, default=str))
