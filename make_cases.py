"""Creates the made-up payment data. Every number here is invented; nothing comes from a real company."""
import csv, json, random
from pathlib import Path

BANKS = {"Bank A": .34, "Bank B": .27, "Bank C": .20, "Bank D": .14, "Bank E": .05}
APPS = {("android", "9.3"): .42, ("android", "9.4"): .30, ("ios", "9.3"): .17, ("ios", "9.4"): .11}
METHODS = {"upi_qr": (.48, .955), "upi_intent": (.27, .93), "card": (.17, .87), "net_banking": (.08, .81)}
REASONS = {"insufficient_funds": .34, "user_cancelled": .30, "bank_timeout": .16, "otp_timeout": .11, "app_error": .09}
DAYS, VOLUME = 15, 200000

# drop = share of payments that newly fail inside the segment on the last day
CASES = [
    dict(id="bank-outage", title="One bank slows down", segment={"bank": "Bank B"}, reason="bank_timeout", drop=.16,
         log=["Day 13: refund screen copy updated", "Day 15: loyalty banner shown to 10% of users"]),
    dict(id="release-bug", title="A bug in one release", segment={"platform": "android", "version": "9.4", "method": "upi_intent"}, reason="app_error", drop=.22,
         log=["Day 14: Android 9.4 moved from 20% to 100% of eligible devices", "Day 15: Bank C maintenance window announced for next week"]),
    dict(id="quiet-day", title="Nothing is wrong", segment=None, volume=.82,
         log=["Day 15: public holiday", "Day 12: new card icon"]),
    dict(id="mix-shift", title="The total falls, but nothing broke", segment=None, mix={"card": 2.1, "net_banking": 2.0},
         log=["Day 15: card cashback offer started", "Day 14: iOS 9.4 released"]),
    dict(id="otp-delay", title="One-time passwords arrive late", segment={"bank": "Bank A", "method": "card"}, reason="otp_timeout", drop=.30,
         log=["Day 15: SMS supplier changed for some traffic", "Day 11: checkout colour test ended"]),
    dict(id="camera-bug", title="Scanning fails on one phone type", segment={"platform": "ios", "version": "9.4", "method": "upi_qr"}, reason="app_error", drop=.25,
         log=["Day 15: Bank A reported slow responses for 5 minutes overnight", "Day 14: iOS 9.4 released"]),
    dict(id="small-bank", title="One small bank starts failing", segment={"bank": "Bank E"}, reason="bank_timeout", drop=.20,
         log=["Day 15: Android 9.4 promoted in the app store", "Day 13: help centre search improved"]),
    dict(id="false-lead", title="The release looks guilty, but is not", segment={"bank": "Bank D", "method": "upi_intent"}, reason="bank_timeout", drop=.28,
         log=["Day 15: Android 9.4 moved to 100% of eligible devices", "Day 15: UPI intent screen redesigned on Android 9.4"]),
    dict(id="faint", title="A fault too small to see in the total", segment={"bank": "Bank C", "method": "net_banking"}, reason="bank_timeout", drop=.07,
         log=["Day 15: new onboarding screen for 5% of users", "Day 14: iOS 9.4 released"]),
    dict(id="two-faults", title="Two faults on the same day", segment={"bank": "Bank A", "method": "card"}, reason="otp_timeout", drop=.25,
         also=dict(segment={"platform": "ios", "version": "9.4", "method": "upi_qr"}, reason="app_error", drop=.12),
         log=["Day 15: SMS supplier changed for some traffic", "Day 14: iOS 9.4 released"]),
]
FIELDS = ["day", "bank", "platform", "version", "method", "attempts", "succeeded"] + list(REASONS)


def noisy(rng, n, p):
    return max(0, min(n, round(rng.gauss(n * p, (n * p * (1 - p)) ** .5))))


def build(case, seed):
    rng, rows, lost = random.Random(seed), [], 0
    for day in range(1, DAYS + 1):
        last = day == DAYS
        volume = VOLUME * rng.uniform(.96, 1.04) * (case.get("volume", 1) if last else 1)
        mix = {m: s * (case.get("mix", {}).get(m, 1) if last else 1) for m, (s, _) in METHODS.items()}
        for bank, b in BANKS.items():
            for (platform, version), a in APPS.items():
                for method, (_, rate) in METHODS.items():
                    n = round(volume * b * a * mix[method] / sum(mix.values()) * rng.uniform(.98, 1.02))
                    good, extra = noisy(rng, n, rate), 0
                    cell = {"bank": bank, "platform": platform, "version": version, "method": method}
                    fault = next((f for f in (case, case.get("also")) if last and f and f["segment"] and all(cell[k] == v for k, v in f["segment"].items())), None)
                    if fault:
                        extra = noisy(rng, good, fault["drop"])
                        good, lost = good - extra, lost + (extra if fault is case else 0)
                    left, why = n - good - extra, {}
                    for r, share in REASONS.items():
                        why[r] = noisy(rng, n - good - extra, share)
                    why["user_cancelled"] = max(0, why["user_cancelled"] + left - sum(why.values()))
                    if extra:
                        why[fault["reason"]] += extra
                    rows.append(dict(cell, day=day, attempts=n, succeeded=good, **why))
    return rows, lost


if __name__ == "__main__":
    here, truth = Path(__file__).parent / "cases", {}
    for i, case in enumerate(CASES):
        rows, lost = build(case, 100 + i)
        folder = here / case["id"]
        folder.mkdir(parents=True, exist_ok=True)
        with open(folder / "payments.csv", "w", newline="") as f:
            w = csv.DictWriter(f, FIELDS)
            w.writeheader()
            w.writerows(rows)
        (folder / "changes.txt").write_text("\n".join(case["log"]) + "\n")
        truth[case["id"]] = {"title": case["title"], "incident": bool(case["segment"]), "segment": case["segment"] or {}, "reason": case.get("reason", "none"), "lost_payments": lost,
                             "also": [{k: case["also"][k] for k in ("segment", "reason")}] if case.get("also") else []}
    (Path(__file__).parent / "answers.json").write_text(json.dumps(truth, indent=1))
