"""Read-only tools the agent may call. Today is day 15; "usual" is the average of days 1-14.

  python3 tools.py overview
  python3 tools.py breakdown <bank|platform|version|method> [column=value ...]
  python3 tools.py reasons [column=value ...]
  python3 tools.py changes
"""
import csv, sys
from collections import defaultdict

COLUMNS = ("bank", "platform", "version", "method")
REASONS = ("insufficient_funds", "user_cancelled", "bank_timeout", "otp_timeout", "app_error")
TODAY = 15


def load(filters):
    want = dict(f.split("=", 1) for f in filters)
    if set(want) - set(COLUMNS):
        raise SystemExit("Filter on: " + ", ".join(COLUMNS))
    rows = [r for r in csv.DictReader(open("payments.csv")) if all(r[k] == v for k, v in want.items())]
    return rows or sys.exit("No payments match that filter")


def total(rows, field):
    return sum(int(r[field]) for r in rows)


def breakdown(column, filters):
    groups = defaultdict(lambda: ([], []))
    for r in load(filters):
        groups[r[column]][int(r["day"]) == TODAY].append(r)
    out = []
    for value, (before, now) in sorted(groups.items()):
        usual, n = total(before, "succeeded") / total(before, "attempts"), total(now, "attempts")
        rate = total(now, "succeeded") / n
        out.append((value, n, usual, rate, n * (usual - rate), total(before, "attempts")))
    now_all, usual_all = sum(o[1] for o in out), sum(o[5] for o in out)
    return [o[:5] + (o[5] / usual_all, o[1] / now_all) for o in out]


def main(args):
    command = args[0] if args else ""
    if command == "overview":
        print("day attempts success%")
        days = defaultdict(list)
        for r in load([]):
            days[int(r["day"])].append(r)
        for d in sorted(days):
            print("%d %d %.2f" % (d, total(days[d], "attempts"), 100 * total(days[d], "succeeded") / total(days[d], "attempts")))
    elif command == "breakdown" and len(args) > 1 and args[1] in COLUMNS:
        print("%s | attempts today | usual success%% | today success%% | change in points | extra failures vs usual | usual share of attempts%% | today share%%" % args[1])
        for value, n, usual, rate, extra, was, share in breakdown(args[1], args[2:]):
            print("%s | %d | %.2f | %.2f | %+.2f | %+d | %.1f | %.1f" % (value, n, 100 * usual, 100 * rate, 100 * (rate - usual), extra, 100 * was, 100 * share))
    elif command == "reasons":
        rows = load(args[1:])
        before, now = [r for r in rows if int(r["day"]) < TODAY], [r for r in rows if int(r["day"]) == TODAY]
        print("reason | usual % of attempts | today % of attempts")
        for reason in REASONS:
            print("%s | %.2f | %.2f" % (reason, 100 * total(before, reason) / total(before, "attempts"), 100 * total(now, reason) / total(now, "attempts")))
    elif command == "changes":
        print(open("changes.txt").read().strip())
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
