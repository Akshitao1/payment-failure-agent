"""Runs the agent on every case and saves each full run. Usage: python3 run_agent.py [repeats]"""
import json, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = "sonnet"


def run(job):
    case, n = job
    with tempfile.TemporaryDirectory(prefix="payments-") as d:  # the agent sees no case name and no answers
        for f in (HERE / "tools.py", HERE / "cases" / case / "payments.csv", HERE / "cases" / case / "changes.txt"):
            shutil.copy(f, d)
        out = subprocess.run(["claude", "-p", "Is anything wrong with payments today?", "--model", MODEL, "--system-prompt", (HERE / "prompt.md").read_text(),
                              "--tools", "Bash", "--allowedTools", "Bash(python3 tools.py:*)", "--output-format", "stream-json", "--verbose",
                              "--strict-mcp-config", "--setting-sources", "project", "--no-session-persistence", "--max-budget-usd", "0.6"],
                             cwd=d, capture_output=True, text=True, timeout=280, stdin=subprocess.DEVNULL)
    steps, final, info = [], "", {}
    for line in out.stdout.splitlines():
        e = json.loads(line)
        if e["type"] == "system" and e.get("subtype") == "init":
            info["model"] = e.get("model")
        for b in (e.get("message") or {}).get("content", []) if e["type"] in ("assistant", "user") else []:
            if not isinstance(b, dict):
                continue
            if b["type"] == "text" and e["type"] == "assistant":
                final = b["text"]
                steps.append({"say": b["text"].strip()})
            elif b["type"] == "tool_use":
                steps.append({"run": b["input"].get("command", ""), "id": b["id"]})
            elif b["type"] == "tool_result":
                c = b["content"]
                call = next(s for s in steps if s.get("id") == b["tool_use_id"])
                call["result"] = c if isinstance(c, str) else "".join(x.get("text", "") for x in c)
        if e["type"] == "result":
            info.update(seconds=round(e["duration_ms"] / 1000), cost=round(e.get("total_cost_usd", 0), 3))
    found = re.search(r"\{.*\}", final, re.S)
    try:
        answer = json.loads(found.group(0))
    except (AttributeError, ValueError):
        answer = None
    for s in steps:
        s.pop("id", None)
    if answer:
        steps.pop()
    (HERE / "runs").mkdir(exist_ok=True)
    (HERE / "runs" / ("%s.%d.json" % (case, n))).write_text(json.dumps(dict(info, case=case, answer=answer, steps=steps), indent=1, ensure_ascii=False))
    return case, n, info, bool(answer), out.stderr[-200:]


if __name__ == "__main__":
    repeats = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    cases = sys.argv[2:] or sorted(p.name for p in (HERE / "cases").iterdir() if p.is_dir())
    with ThreadPoolExecutor(8) as pool:
        for r in pool.map(run, [(c, n) for n in range(1, repeats + 1) for c in cases]):
            print(*r)
