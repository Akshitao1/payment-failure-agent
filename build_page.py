"""Puts the recorded runs and scores into one self-contained page: index.html"""
import json, os
from pathlib import Path

import tools

HERE = Path(__file__).resolve().parent
results, cases = json.loads((HERE / "results.json").read_text()), []
for c in results["cases"]:
    run = json.loads((HERE / "runs" / (c["id"] + ".1.json")).read_text())
    os.chdir(HERE / "cases" / c["id"])
    rows = tools.load([])
    day = lambda d, f: sum(int(r[f]) for r in rows if int(r["day"]) == d)
    cases.append({"id": c["id"], "title": c["title"], "truth": c["truth"], "answer": run["answer"], "steps": run["steps"],
                  "series": [round(100 * day(d, "succeeded") / day(d, "attempts"), 2) for d in range(1, tools.TODAY + 1)]})
data = json.dumps({"results": results, "cases": cases}, ensure_ascii=False).replace("</", "<\\/")
(HERE / "index.html").write_text((HERE / "page.html").read_text().replace("__DATA__", data))
print("index.html", len(data) // 1024, "KB of data")
