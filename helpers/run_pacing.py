"""run_pacing.py (18 Dec 2026; 22 Dec: the benchmark of 21 Dec): running predictions, track splits and the 24 Dec benchmark reading for the
January assessment.

  python3 helpers/run_pacing.py predict 5000 23:30                 # equivalents (Daniels VDOT, Riegel 1.06 / 1.08 / 1.10)
  python3 helpers/run_pacing.py splits 5000 22:15 [--km 4:38,4:32,4:28,4:24,4:13]   # 400 m track: line crossings + km marks
  python3 helpers/run_pacing.py splits 1500 5:50
  python3 helpers/run_pacing.py laps 0.87 4:25-4:30                # lap times for a loop of 0.87 km at a pace range
  python3 helpers/run_pacing.py benchmark --p1 5:55 --p1-rpe 8 --p1-hand 9 --p2 13:30 --p2-rpe 7.5   # the 24 Dec session (1500 m + 3000 m, 21 Dec)
  python3 helpers/run_pacing.py benchmark17 --a 8:55 --a-rpe 7 --b 4:40 --b-reserve 300           # its first version (2000 m + 1200 m, 17 Dec)

Track geometry: a 1500 m starts at the 300 m mark (first crossing after 300 m, then every 400 m); a 5000 m starts at the 200 m mark
(first crossing after 200 m, then 12 full laps). Splits are elapsed times at each crossing (read Strava's elapsed time on the phone at the
line, not GPS distance: Project memory areas/running-assessment-jan-2027.md).

The benchmark reading uses the rules saved in that memory file and in plans/running_block_schedule.md (Claude's proposals, labelled [mine]:
the 1500 m + 3000 m version of 21 Dec; the 2000 m + 1200 m version of 17 Dec as benchmark17) next to a VDOT reading of the actual times;
both are estimates, not measurements.
"""
import os, sys, math

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)


def t2s(x):
    """'22:15' -> 1335.0; '1:46.5' -> 106.5; '1:02:30' -> 3750; a number passes through."""
    if isinstance(x, (int, float)): return float(x)
    p = [float(v) for v in str(x).split(":")]
    return p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else (p[0] * 60 + p[1] if len(p) == 2 else p[0])


def s2t(s, dec=0):
    s = float(s); neg = s < 0; s = abs(s)
    h, r = divmod(s, 3600); m, x = divmod(r, 60)
    xs = ("%0*.*f" % (3 + dec if dec else 2, dec, x)) if dec else "%02d" % round(x)
    if not dec and round(x) == 60: m += 1; xs = "00"
    return ("-" if neg else "") + ("%d:%02d:%s" % (h, m, xs) if h else "%d:%s" % (m, xs))


def vdot_time(vd, dist_m):
    """Time (s) for a distance at a VDOT (inverse of cp.vdot)."""
    import cp_lib as cp
    from scipy.optimize import brentq
    return brentq(lambda t: cp.vdot(dist_m, t) - vd, dist_m / 8.0, dist_m / 1.0)


def predict(dist_m, time_s, targets=(800, 1000, 1500, 2000, 3000, 5000, 10000, 21097.5)):
    """[(target m, VDOT time, Riegel 1.06, 1.08, 1.10)] from one performance."""
    import cp_lib as cp
    vd = cp.vdot(dist_m, time_s); out = []
    for d in targets:
        out.append((d, vdot_time(vd, d), cp.riegel_time(dist_m, time_s, d, 1.06), cp.riegel_time(dist_m, time_s, d, 1.08),
                    cp.riegel_time(dist_m, time_s, d, 1.10)))
    return vd, out


def km_profile(dist_m, target_s, km_paces=None):
    """Cumulative-time function t(d) for a race: even pace, or per-km paces (s/km; the last km may be partial) scaled so the total
    equals target_s exactly."""
    if not km_paces:
        return lambda d: target_s * d / dist_m
    paces = [t2s(p) for p in km_paces]
    edges = [0.0]; times = [0.0]
    for i, p in enumerate(paces):
        d1 = min(dist_m, (i + 1) * 1000.0); seg = d1 - edges[-1]
        if seg <= 0: break
        edges.append(d1); times.append(times[-1] + p * seg / 1000.0)
    while edges[-1] < dist_m:                                    # pad with the last pace
        d1 = min(dist_m, edges[-1] + 1000.0); times.append(times[-1] + paces[-1] * (d1 - edges[-1]) / 1000.0); edges.append(d1)
    f = target_s / times[-1]; times = [t * f for t in times]
    def t_of(d):
        for i in range(1, len(edges)):
            if d <= edges[i] + 1e-9:
                return times[i - 1] + (times[i] - times[i - 1]) * (d - edges[i - 1]) / (edges[i] - edges[i - 1])
        return times[-1]
    return t_of


def track_splits(dist_m, target_s, km_paces=None, lap=400.0):
    """Line crossings [(distance run, elapsed, lap time)] on a 400 m track plus km marks [(km, elapsed)]."""
    t_of = km_profile(dist_m, target_s, km_paces)
    first = dist_m % lap or lap
    marks = [first + i * lap for i in range(int((dist_m - first) / lap) + 1)]
    out = []; prev = 0.0
    for d in marks:
        t = t_of(d); out.append((d, t, t - prev)); prev = t
    kms = [(k, t_of(k * 1000.0)) for k in range(1, int(dist_m // 1000) + 1)]
    return out, kms


def loop_laps(lap_km, pace_lo, pace_hi=None):
    """Lap times for a loop of lap_km at a pace (range), s per lap."""
    lo = t2s(pace_lo); hi = t2s(pace_hi) if pace_hi else lo
    return lap_km * lo, lap_km * hi


def benchmark17(a_time, a_rpe, b_time, b_reserve_m, a_dist=2000.0, b_dist=1200.0):
    """Reading of the first version of the 24 Dec session (17 Dec; replaced on 21 Dec by benchmark()). Rules from Project memory areas/running-assessment-jan-2027.md ([mine], 17 Dec): part A
    (2000 m, RPE at the end) sets the 5000 m aim; part B (1200 m plus the estimated metres more at the same pace) sets the 1500 m.
    Next to it a VDOT reading: B as an all-out effort over 1200 m + reserve at the same pace; A as given (not all-out: a floor)."""
    import cp_lib as cp
    a = t2s(a_time); b = t2s(b_time)
    if a_rpe <= 6: aim5 = "22:15 is about his level already: aim at 22:00 or faster"
    elif a_rpe < 8: aim5 = "on course for 22:15"
    else: aim5 = "plan for 22:45"
    if b_reserve_m <= 100: aim15 = "1500 m about 5:55-6:00"
    elif b_reserve_m < 600: aim15 = "1500 m about 5:50" if b_reserve_m >= 300 else "1500 m about 5:50-5:55"
    else: aim15 = "1500 m about 5:45 or faster (and the 5000 m forecast goes up too)"
    vd_a = cp.vdot(a_dist, a); d_b = b_dist + b_reserve_m; t_b = b * d_b / b_dist; vd_b = cp.vdot(d_b, t_b)
    return dict(rule_5000=aim5, rule_1500=aim15, vdot_a=vd_a, vdot_b=vd_b,
                a_pace=a / a_dist * 1000, b_pace=b / b_dist * 1000,
                pred_5000_from_a=vdot_time(vd_a, 5000), pred_1500_from_b=vdot_time(vd_b, 1500), pred_5000_from_b=vdot_time(vd_b, 5000))


def benchmark(p1_time, p1_rpe, p1_in_hand_s, p2_time=None, p2_rpe=None, p2_stopped_km=None, p1_dist=1500.0, p2_dist=3000.0):
    """Reading of the 24 Dec session as rebuilt on 21 Dec ([mine], plans/running_block_schedule.md): part 1 = 1500 m even at 3:55-3:58 /km,
    hard but not all-out (finishing RPE and the seconds he could still have saved); 8-10 min walk / jog; part 2 = 3000 m even at 4:28-4:32 /km
    (RPE at 3 km; stopped at RPE 9 before 2 km -> p2_stopped_km). Rules: part 1 -> the 1500 m on 14 Jan; part 2 -> the 5000 m on 14-18 Jan
    and the 10K opening on 31 Dec. Next to them a VDOT reading: part 1 minus the seconds in hand as an all-out 1500 m (his estimate, so
    an estimate too), part 2 as a floor (not all-out, and run after the 1500 m). 24 Dec: a part 1 outside 5:53-5:57 is read from its
    time instead of the table (done: 5:50 at RPE 9, 10 s in hand -> all-out now about 5:41-5:44, 14 Jan about 5:37-5:43)."""
    import cp_lib as cp
    t1 = t2s(p1_time); hand = float(p1_in_hand_s or 0)
    if t1 < 353 or t1 > 357:                                              # 24 Dec: outside the controlled 5:53-5:57 the table does not
        # apply (it ran 5:50 at RPE 9 with stitches): read from the time [mine 24 Dec]: RPE 9 against 10 costs about 1.25% per point,
        # 20-50% of his own 'seconds in hand' counted (pacing, stitches); 14 Jan: 1% faster at the fast end (fresh legs, the track, the
        # specific weeks), 0.3% at the slow end (cold, a standing start, nerves)
        base = t1 * (1 - 0.0125 * max(0.0, 10 - p1_rpe)); now_lo, now_hi = base - 0.5 * hand, base - 0.2 * hand
        lo, hi = now_lo * 0.99, now_hi * 0.997
        r15 = ("outside the 5:53-5:57 band: read from the time: all-out now about %s-%s, 1500 m on 14 Jan about %s-%s"
               % (s2t(now_lo), s2t(now_hi), s2t(lo), s2t(hi)))
    elif p1_rpe >= 9 or hand <= 3: r15 = "1500 m on 14 Jan about 5:52-5:58"
    elif p1_rpe <= 8 and hand >= 8: r15 = "1500 m on 14 Jan about 5:40-5:45"
    else: r15 = "1500 m on 14 Jan about 5:46-5:50"
    allout = t1 - hand; vd1 = cp.vdot(p1_dist, allout)
    out = dict(rule_1500=r15, p1_pace=t1 / p1_dist * 1000, p1_allout=allout, vdot_p1=vd1, pred_1500_now=allout, pred_5000_from_p1=vdot_time(vd1, 5000))
    if p2_stopped_km is not None or (p2_rpe is not None and p2_rpe >= 9):
        out.update(rule_5000="5000 m about 22:45 or slower", opening_10k="5:02-5:06 /km")
    elif p2_rpe is not None:
        out["rule_5000"] = "5000 m on 14-18 Jan about 22:00-22:15" if p2_rpe <= 7.5 else "5000 m on 14-18 Jan about 22:20-22:35"
        out["opening_10k"] = "4:52-4:56 /km" if p2_rpe <= 8 else "5:02-5:06 /km"
    if p2_time is not None and p2_stopped_km is None:
        t2 = t2s(p2_time); vd2 = cp.vdot(p2_dist, t2)
        out.update(p2_pace=t2 / p2_dist * 1000, vdot_p2=vd2, pred_5000_from_p2=vdot_time(vd2, 5000))
    return out


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0]); sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("predict"); p.add_argument("dist", type=float); p.add_argument("time")
    s = sub.add_parser("splits"); s.add_argument("dist", type=float); s.add_argument("time"); s.add_argument("--km", default="")
    l = sub.add_parser("laps"); l.add_argument("lap_km", type=float); l.add_argument("pace", help="4:25 or 4:25-4:30 (per km)")
    b = sub.add_parser("benchmark17"); b.add_argument("--a", required=True); b.add_argument("--a-rpe", type=float, required=True)
    b.add_argument("--b", required=True); b.add_argument("--b-reserve", type=float, default=0.0)
    n = sub.add_parser("benchmark"); n.add_argument("--p1", required=True); n.add_argument("--p1-rpe", type=float, required=True)
    n.add_argument("--p1-hand", type=float, default=0.0, help="seconds he could still have saved on the 1500 m")
    n.add_argument("--p2", default=None); n.add_argument("--p2-rpe", type=float, default=None); n.add_argument("--p2-stopped-km", type=float, default=None)
    a = ap.parse_args(argv)
    if a.cmd == "predict":
        vd, rows = predict(a.dist, t2s(a.time))
        print("%.0f m in %s: VDOT %.1f" % (a.dist, a.time, vd))
        print("  %8s  %9s  %9s  %9s  %9s" % ("dist", "VDOT", "R 1.06", "R 1.08", "R 1.10"))
        for d, *ts in rows: print("  %8.0f  %s" % (d, "  ".join("%9s" % s2t(t) for t in ts)))
    elif a.cmd == "splits":
        km = [x for x in a.km.split(",") if x] or None
        cr, kms = track_splits(a.dist, t2s(a.time), km)
        print("%.0f m in %s%s:" % (a.dist, a.time, " (km profile %s)" % a.km if km else " (even)"))
        print("  crossings: " + "  ".join("%.0f %s (%s)" % (d, s2t(t), s2t(lt, 1)) for d, t, lt in cr))
        if kms: print("  km marks: " + "  ".join("%d km %s" % (k, s2t(t)) for k, t in kms))
    elif a.cmd == "laps":
        lo, hi = (a.pace.split("-") + [None])[:2]
        x, y = loop_laps(a.lap_km, lo, hi)
        print("%.3f km lap at %s /km: %s%s per lap" % (a.lap_km, a.pace, s2t(x, 1), "-" + s2t(y, 1) if hi else ""))
    elif a.cmd == "benchmark":
        r = benchmark(a.p1, a.p1_rpe, a.p1_hand, a.p2, a.p2_rpe, a.p2_stopped_km)
        print("Part 1: 1500 m %s (%s /km), RPE %.1f, %.0f s in hand -> %s" % (a.p1, s2t(r["p1_pace"]), a.p1_rpe, a.p1_hand, r["rule_1500"]))
        print("        as an all-out 1500 m now: %s (VDOT %.1f) -> 5000 m by VDOT %s" % (s2t(r["p1_allout"]), r["vdot_p1"], s2t(r["pred_5000_from_p1"])))
        if "rule_5000" in r:
            where = ("stopped at %.1f km" % a.p2_stopped_km) if a.p2_stopped_km is not None else ("%s (%s /km)" % (a.p2, s2t(r["p2_pace"])) if "p2_pace" in r else "-")
            print("Part 2: 3000 m %s, RPE %s %s -> %s; 10K opening on 31 Dec %s" % (where, a.p2_rpe if a.p2_rpe is not None else "-",
                  "at the stop" if a.p2_stopped_km is not None else "at 3 km", r["rule_5000"], r["opening_10k"]))
        if "vdot_p2" in r: print("        as a floor (not all-out, after the 1500 m): VDOT %.1f -> 5000 m %s or faster" % (r["vdot_p2"], s2t(r["pred_5000_from_p2"])))
    elif a.cmd == "benchmark17":
        r = benchmark17(a.a, a.a_rpe, a.b, a.b_reserve)
        print("A 2000 m %s (%s /km), RPE %.1f -> %s" % (a.a, s2t(r["a_pace"]), a.a_rpe, r["rule_5000"]))
        print("B 1200 m %s (%s /km) + %.0f m reserve -> %s" % (a.b, s2t(r["b_pace"]), a.b_reserve, r["rule_1500"]))
        print("VDOT: A %.1f (a floor, not all-out) -> 5000 m %s; B %.1f (1200 m + reserve as all-out) -> 1500 m %s, 5000 m %s"
              % (r["vdot_a"], s2t(r["pred_5000_from_a"]), r["vdot_b"], s2t(r["pred_1500_from_b"]), s2t(r["pred_5000_from_b"])))
    else:
        ap.print_help()


if __name__ == "__main__":
    main(sys.argv[1:])
