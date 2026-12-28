"""Scores saved runs against the known answers, next to a simple rule-based alert. Writes results.json."""
import json, os, re
from pathlib import Path

import tools

HERE = Path(__file__).resolve().parent


def rule(case):
    """What a basic alert does: fire when the total drops 0.5 points, and blame the single worst value and reason."""
    os.chdir(HERE / "cases" / case)
    rows = tools.load([])
    before, now = [r for r in rows if int(r["day"]) < tools.TODAY], [r for r in rows if int(r["day"]) == tools.TODAY]
    rate = lambda rs, f: tools.total(rs, f) / tools.total(rs, "attempts")
    if rate(before, "succeeded") - rate(now, "succeeded") < .005:
        return {"incident": False, "segment": {}, "reason": "none", "lost_payments": 0}
    col, val, extra = max(((c, g[0], g[4]) for c in tools.COLUMNS for g in tools.breakdown(c, [])), key=lambda x: x[2])
    return {"incident": True, "segment": {col: val}, "reason": max(tools.REASONS, key=lambda r: rate(now, r) - rate(before, r)), "lost_payments": round(extra)}


def norm(also):
    return sorted(json.dumps([a["segment"], a["reason"]], sort_keys=True) for a in also or [])


def grade(answer, truth):
    if not answer:
        return {"detected": False, "located": False, "sized": False}
    detected = answer["incident"] == truth["incident"]
    located = detected and answer["segment"] == truth["segment"] and answer["reason"] == truth["reason"] and norm(answer.get("also")) == norm(truth["also"])
    sized = located and abs(answer["lost_payments"] - truth["lost_payments"]) <= .1 * max(truth["lost_payments"], 1)
    return {"detected": detected, "located": located, "sized": sized}


def ungrounded(run):
    """Figures in the write-up that never appeared in a tool result, allowing for rounding."""
    a, seen = run["answer"] or {}, " ".join(s.get("result", "") for s in run["steps"])
    pattern = r"\d[\d,]*\.?\d*"
    clean = lambda t: [x.replace(",", "").rstrip(".") for x in re.findall(pattern, t)]
    known = [float(x) for x in clean(seen)]
    ticket = a.get("ticket") or {}
    text = " ".join([a.get("summary", ""), a.get("ruled_out", ""), ticket.get("title", ""), ticket.get("body", "")])
    bad = []
    for x in clean(text):
        places = len(x.split(".")[1]) if "." in x else 0
        if not any(abs(k - float(x)) <= .5 * 10 ** -places + 1e-9 for k in known) and float(x) > 15:
            bad.append(x)
    return bad


if __name__ == "__main__":
    truth, out = json.loads((HERE / "answers.json").read_text()), {"cases": [], "runs": 0}
    for case, t in truth.items():
        r = rule(case)
        runs = [json.loads(p.read_text()) for p in sorted((HERE / "runs").glob(case + ".*.json"))]
        out["cases"].append({"id": case, "title": t["title"], "truth": t, "rule": dict(r, **grade(r, t)),
                             "runs": [dict(grade(x["answer"], t), seconds=x["seconds"], cost=x["cost"], ungrounded=ungrounded(x)) for x in runs]})
    allruns = [r for c in out["cases"] for r in c["runs"]]
    out["runs"] = len(allruns)
    for k in ("detected", "located", "sized"):
        out[k] = sum(r[k] for r in allruns)
        out["rule_" + k] = sum(c["rule"][k] for c in out["cases"])
    out["seconds"] = sorted(r["seconds"] for r in allruns)[len(allruns) // 2] if allruns else 0
    out["cost"] = round(sum(r["cost"] for r in allruns) / max(len(allruns), 1), 3)
    (HERE / "results.json").write_text(json.dumps(out, indent=1))
    for c in out["cases"]:
        print("%-12s rule %s  agent %s  %s" % (c["id"], [int(c["rule"][k]) for k in ("detected", "located", "sized")],
              [[int(r[k]) for k in ("detected", "located", "sized")] for r in c["runs"]], [r["ungrounded"] for r in c["runs"] if r["ungrounded"]]))
    print({k: v for k, v in out.items() if k != "cases"})
