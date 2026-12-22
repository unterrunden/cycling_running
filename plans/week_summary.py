"""week_summary.py (18 Dec 2026): what was done in each plan week, next to the plan's own week totals.

  python3 plans/week_summary.py            # all plan weeks so far (markdown table)
  python3 plans/week_summary.py --week 6

Done = the digest tables (data/metrics.csv: one row per session with seconds, km and TSS / rTSS; data/pmc.csv for CTL / ATL at the
week's end). Planned = the plan's week total text (make_plan.py `tot`) and its rows (sessions that are not rest). Rides and indoor
rides are counted together; runs apart. Weeks run Monday to Sunday from 9 Nov 2026 (plan week 1).
"""
import os, sys, re, datetime as dt
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEEK1 = dt.date(2026, 11, 9)


def week_of(d):
    return (pd.Timestamp(d).date() - WEEK1).days // 7 + 1


def plan_totals():
    """{week: text} from make_plan.py's `tot` dict (read as text, nothing executed)."""
    src = open(os.path.join(HERE, "plans", "make_plan.py"), encoding="utf-8").read()
    m = re.search(r"^tot = \{(.*?)\}\s*$", src, re.M | re.S)
    out = {}
    if m:
        for k, v in re.findall(r'(\d+): "((?:[^"\\]|\\.)*)"', m.group(1)): out[int(k)] = v
    return out


def summary(weeks=None):
    m = pd.read_csv(os.path.join(HERE, "data", "metrics.csv"), dtype={"id": str})
    p = pd.read_csv(os.path.join(HERE, "data", "pmc.csv"))
    pl = pd.read_csv(os.path.join(HERE, "plans", "full_plan_weeks.csv"))
    m = m[m.date >= WEEK1.isoformat()].copy(); m["week"] = m.date.map(week_of)
    tot = plan_totals(); rows = []
    for w in sorted(set(m.week) | set(pl.week)):
        if weeks and w not in weeks: continue
        x = m[m.week == w]; rides = x[x.kind.isin(["ride", "vride"])]; runs = x[x.kind == "run"]
        end = (WEEK1 + dt.timedelta(days=7 * w - 1)).isoformat(); start = (WEEK1 + dt.timedelta(days=7 * (w - 1))).isoformat()
        pp = p[(p.date <= end) & (p.date >= start)]                   # empty for weeks not started yet
        planned = pl[(pl.week == w) & ~pl.session.str.lower().str.startswith("rest")]
        rows.append(dict(week=w, dates="%s-%s" % ((WEEK1 + dt.timedelta(days=7 * (w - 1))).strftime("%d %b"), (WEEK1 + dt.timedelta(days=7 * w - 1)).strftime("%d %b")),
                         rides=len(rides), ride_h=rides.sec.sum() / 3600, ride_km=rides.km.sum(), runs=len(runs), run_km=runs.km.sum(),
                         tss=x.tss.sum(), ctl=float(pp.ctl.iloc[-1]) if len(pp) else float("nan"), atl=float(pp.atl.iloc[-1]) if len(pp) else float("nan"),
                         planned_rows=len(planned), planned=tot.get(w, "")))
    return pd.DataFrame(rows)


def main(argv):
    weeks = [int(argv[argv.index("--week") + 1])] if "--week" in argv else None
    d = summary(weeks)
    print("| week | dates | rides (h, km) | runs (km) | TSS | CTL / ATL at the end | plan rows | plan total (make_plan.py) |")
    print("|---|---|---|---|---|---|---|---|")
    for _, r in d.iterrows():
        if r.ctl != r.ctl:                                            # not started: plan only
            print("| %d | %s | - | - | - | - | %d | %s |" % (r.week, r.dates, r.planned_rows, r.planned)); continue
        print("| %d | %s | %d (%.1f h, %.0f km) | %d (%.1f km) | %.0f | %.1f / %.1f | %d | %s |" % (r.week, r.dates, r.rides, r.ride_h, r.ride_km, r.runs,
              r.run_km, r.tss, r.ctl, r.atl, r.planned_rows, r.planned))


if __name__ == "__main__":
    main(sys.argv[1:])
