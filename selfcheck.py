#!/usr/bin/env python3
"""selfcheck.py - regression test of the coaching toolkit (analysis_tools.py, routes_tool.py, cp_lib.py, segments_tool.py, digest_tool.py; 2026-12-22).

Run in a fresh chat after cloning the repo:   pip install fitparse scipy pandas --break-system-packages ; python3 selfcheck.py
It reproduces numbers that were validated against Strava / the chats (20 Sep ride, 22 Sep hour, route geometry, C19 loop, 5K trial, 4DP ...),
so a silent bug introduced by a script change shows up as FAIL. SKIP = the needed data file is not in the repo.
Data (exports/, the repo folder, data/ or tests/): the newest exports/strava_export_<yy_mm_dd>.zip, every exports/all_routes_*.zip (zips can be
replaced by newer ones with the same name pattern) and the files in tests/ (yy_mm_dd_<name>: FITs, streams and digest CSVs; see README.md).
Dates in file names [9 Dec]: year first (26_12_08), read by cp_lib.date_key (old dd_mm names still work).
"""
import os, sys, glob, zipfile, tempfile, traceback
from datetime import date
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
RES = []


BASES = (os.path.join(HERE, "exports"), HERE, os.path.join(HERE, "data"), os.path.join(HERE, "tests"))


def find(*names):
    for base in BASES:
        for n in names:
            p = os.path.join(base, n)
            if os.path.exists(p): return p
    return None


def find_all(pattern):
    """All files matching a glob pattern in exports/, the repo folder, data/ and tests/, newest first (by the date in the name,
    cp_lib.date_key: yy_mm_dd, old dd_mm still read; else file time)."""
    import cp_lib as cp
    out = [p for b in BASES for p in glob.glob(os.path.join(b, pattern))]
    return sorted(out, key=lambda p: (cp.date_key(p) or (0, 0, 0), os.path.getmtime(p)), reverse=True)


def check(name, ok, detail=""):
    RES.append(("PASS" if ok else "FAIL", name, detail)); print("%-5s %-58s %s" % (RES[-1][0], name, detail))


def skip(name, why):
    RES.append(("SKIP", name, why)); print("%-5s %-58s %s" % ("SKIP", name, why))


def guarded(fn):
    try: fn()
    except Exception as e:
        check(fn.__name__, False, "exception: %r" % e); traceback.print_exc()


def main():
    import cp_lib as cp, routes_tool as rt, analysis_tools as at
    tmp = tempfile.mkdtemp(prefix="selfcheck_")

    # ---- pure functions
    def physics():
        d = cp.effort_distance(185, 20, 0.004); t = cp.effort_distance(185, 20, 0.004, -10); h = cp.effort_distance(185, 20, 0.004, 10)
        check("physics: 20 min at 185 W, calm / 10 km/h tail / head", 9.6 <= d <= 10.1 and 11.6 <= t <= 12.2 and 7.7 <= h <= 8.3, "%.2f / %.2f / %.2f km" % (d, t, h))
        a = cp.cp_fit([(300, 213), (600, 202)]); b = cp.cp_fit([(180, 258), (600, 202)])
        check("critical-power sketches (5/10 min and 3/10 min)", abs(cp.cp_predict(*a, 1200) - 196.5) < 1 and abs(cp.cp_predict(*b, 1200) - 190) < 1, "%.1f / %.1f W" % (cp.cp_predict(*a, 1200), cp.cp_predict(*b, 1200)))
        w = [cp.implied_headwind(173.6, 27.2, 0.0056, cda=c) for c in (0.32, 0.36, 0.40)]
        check("implied headwind of the 31 Oct block (CdA 0.32-0.40)", all(0 <= x <= 5 for x in w), str([round(x, 1) for x in w]))
    guarded(physics)

    def sun():
        ok = cp.sun_times(date(2026, 11, 29)) == ("08:10", "16:32") and cp.sun_times(date(2026, 10, 26)) == ("07:12", "17:20")
        check("sun times Cologne (29 Nov, 26 Oct incl. DST switch)", ok, str(cp.sun_times(date(2026, 11, 29))))
    guarded(sun)

    def patch():
        import io, contextlib
        p = cp.Patch(text="a\nline one\nb\n"); p.rep("b", "B"); p.insert_after("line one", "X"); p.rep("zzz", "q", "bad")
        with contextlib.redirect_stdout(io.StringIO()): fails = p.save(os.path.join(tmp, "x.txt"))
        check("Patch: records a missing target and refuses to save", len(p.fails) == 1 and bool(fails) and not os.path.exists(os.path.join(tmp, "x.txt")))
    guarded(patch)

    # ---- data-based tests
    exports = find_all("strava_export_*.zip"); exp = exports[0] if exports else None
    act_dir = csv = None
    if exp:
        zipfile.ZipFile(exp).extractall(os.path.join(tmp, "exp")); act_dir = os.path.join(tmp, "exp"); csv = os.path.join(act_dir, "activities.csv")
        print("using %s" % os.path.basename(exp))

    def csv_loader():
        df = cp.load_activities_csv(csv); old = df[(df["date"] <= "2026-10-26") & df["file"].notna()]; t = cp.csv_totals(old)   # manual entries (no file; from 26 Nov) left out
        check("activities.csv to 26 Oct: 43 rides / 1259.4 km, 6 runs / 33.0 km", len(old) == 49 and t["Ride"]["n"] == 43 and abs(t["Ride"]["km"] - 1259.4) < 0.2 and t["Run"]["n"] == 6 and abs(t["Run"]["km"] - 33.0) < 0.2, "%d activities in the export, %d to 26 Oct" % (len(df), len(old)))
    if csv: guarded(csv_loader)
    else: skip("activities.csv loader", "no strava_export_*.zip found")

    def ride(datestr):
        df = cp.load_activities_csv(csv); row = df[df["date"] == datestr].iloc[0]
        return os.path.join(act_dir, row["file"])

    def rides():
        f20 = ride("2026-09-20"); a, ex, tl = cp.load_activity(f20); m = at.ride_metrics(tl, a, 175, 135)
        check("20 Sep ride: avg 149 W (moving), NP 156 W", abs(m["avg_w_moving"] - 149) < 1.5 and abs(m["np_w"] - 156) < 1.5, "avg %.1f NP %.1f" % (m["avg_w_moving"], m["np_w"]))
        r = cp.ride_session(f20, show=False); dc = r["decoupling"]["decoupling_pct"]
        check("20 Sep ride: decoupling about -2%", -3.5 < dc < -1.0, "%.1f%%" % dc)
        a2, ex2, tl2 = cp.load_activity(ride("2026-09-22")); w = cp.best_window(tl2, 3600, "moving")
        check("22 Sep: best moving 60 min = 170 W (Strava avg of that ride)", abs(w["avg_w"] - 170.0) < 0.5, "%.1f W" % w["avg_w"])
        a3, ex3, tl3 = cp.load_activity(ride("2026-09-19")); w3 = cp.best_window(tl3, 3600, "elapsed")
        check("19 Sep: best elapsed 60 min = 157 W (Strava curve)", abs(w3["avg_w"] - 157.0) < 0.6, "%.1f W" % w3["avg_w"])
        i = cp.fit_inspect(f20, show=False)
        check("fit_inspect: Garmin file with laps, events, HRV", i["n_hrv"] > 1000 and i["n_laps"] >= 1 and i["records"] > 5000, "%d records, %d laps, %d hrv" % (i["records"], i["n_laps"], i["n_hrv"]))
        df, s = cp.hrv_quality(f20)
        check("hrv_quality: returns windows and a sane artefact rate", len(df) > 50 and 0 <= s["artefact_pct"] < 15, str(s))
        w20 = cp.hr_power_windows(cp.load_activity(f20)[2]); sc = cp.hr_zone_score(w20, [133, 148, 162, 173], 180)
        check("hr_power_windows / hr_zone_score on 20 Sep: windows found, scores in range", len(w20) > 50 and 0 <= sc["balanced"] <= 1, "%d windows, balanced %.2f" % (len(w20), sc["balanced"]))
        s10 = cp.hr_artefact_scan(cp.load_activity(ride("2026-09-10"))[2])
        check("hr_artefact_scan: 10 Sep strap dropouts found (min 42-58)", any(a < 50 and b > 44 for a, b, n in s10) and any(a < 58 and b > 52 for a, b, n in s10), str([(float(a), float(b), n) for a, b, n in s10]))
        s5 = cp.hr_artefact_scan(cp.load_activity(ride("2026-09-05"))[2]); g10 = cp.hr_gaps(cp.load_activity(ride("2026-09-10"))[2], 30)
        check("hr_artefact_scan 5 Sep (75-130 bpm at 180 W, min 20-29) and hr_gaps 10 Sep (km 7-14 frozen in Strava = missing)", any(a < 24 and b > 26 for a, b, n in s5) and any(a < 34 and b > 31 for a, b in g10), "%s / %s" % ([(float(a), float(b), n) for a, b, n in s5][:2], g10[:3]))
        check("fit_laps / fit_pauses: tables", len(cp.fit_laps(f20)) >= 1 and len(cp.fit_pauses(f20)) >= 0)
    if csv: guarded(rides)
    else: skip("ride tests (20/22/19 Sep)", "no strava_export_*.zip found")

    route_zips = find_all("all_routes_*.zip")
    for k, z in enumerate(route_zips):
        zipfile.ZipFile(z).extractall(os.path.join(tmp, "gpx", str(k)))

    def g(pat):
        hits = glob.glob(os.path.join(tmp, "gpx", "**", pat), recursive=True)
        return hits[0] if hits else None

    def routes():
        if not route_zips: return skip("route tests", "no all_routes_*.zip found")
        c2 = g("*15km uninterrupted - komoot*")
        if c2:
            r = rt.analyse(c2); st = rt.stretches(r, by_length=True)
            check("C2 (komoot track export): 1 sharp turn, 11.7 km straight at about 172 deg", len(r["turns"]) == 1 and abs(st[0]["L"] - 11.7) < 0.2 and abs(st[0]["hd"] - 172) < 4, "%d turn(s), %.1f km at %.0f deg" % (len(r["turns"]), st[0]["L"], st[0]["hd"]))
        else: skip("C2 geometry", "15km uninterrupted GPX not found")
        c21 = g("20km uninterrupted*")
        if c21:
            r = rt.analyse(c21); st = rt.stretches(r, by_length=True)
            check("C21 (komoot route export, <rtept>): 20.0 km, 2 turns, 17.7 km straight SE", abs(r["km"] - 20.0) < 0.2 and len(r["turns"]) == 2 and abs(st[0]["L"] - 17.7) < 0.2 and abs(st[0]["hd"] - 133) < 4, "%.1f km, %d turns, %.1f km at %.0f deg" % (r["km"], len(r["turns"]), st[0]["L"], st[0]["hd"]))
        else: skip("C21 geometry (route export)", "20km uninterrupted GPX not found")
        c19 = g("*uninterrupted loop*")
        if c19:
            lc = rt.loop_closure(c19); r19 = rt.analyse(c19)
            check("C19: loop only, 16.5 km, closes, +23 m, 4 corners", lc.get("closed") and abs(lc["loop_km"] - 16.5) < 0.2 and abs(lc["loop_asc"] - 23) < 3 and len(r19["turns"]) == 4, "loop %.1f km, +%.0f m, %d turns" % (lc.get("loop_km", 0), lc.get("loop_asc", 0), len(r19["turns"])))
        else: skip("C19 loop closure", "uninterrupted loop GPX not found")
        c1 = g("4dp v4.gpx")                                             # 20 Dec: v4 (new ending from km 43.1 via the Roesberg descent; the first export of 19 Dec had a 180-deg spur at km 43.28, 62.3 km, 35 / 20 turns); v3 55.5 km, 28 / 16 turns, +156/-162 m; v2 55.1 km, 28 / 17
        if c1:
            r0 = rt.analyse(c1); r1 = rt.analyse(c1, merge_km=0.35)
            check("C1 (4dp v4, Pat's export of 20 Dec): 62.0 km, 32 raw / 19 merged turns, no U-turn, +157/-168 m (merge rule, smoothing)", abs(r0["km"] - 61.98) < 0.2 and len(r0["turns"]) == 32 and len(r1["turns"]) == 19 and sum(abs(b) > 150 for a, b in r0["turns"]) == 0 and abs(r0["asc"] - 157) < 6 and abs(r0["dsc"] - 168) < 6, "%.1f km, %d / %d turns, +%.0f/-%.0f" % (r0["km"], len(r0["turns"]), len(r1["turns"]), r0["asc"], r0["dsc"]))
        else: skip("C1 geometry (merge rule, smoothing)", "4dp v4.gpx not found in the routes zip")
    guarded(routes)

    def run5k():
        f = find("26_10_28.fit")
        if not f: return skip("5K trial tests", "tests/26_10_28.fit not in the repo (optional)")
        r = cp.run_finish_report(f, show=False); sp = [round(s["time_s"] * 1000 / (s["to_m"] - s["from_m"])) for s in r["splits"]]
        check("5K 28 Oct: km splits 5:04 4:57 4:51 4:35 4:03", all(abs(x - y) <= 1 for x, y in zip(sp, [304, 297, 291, 275, 243])), str([cp.fmt_t(x) for x in sp]))
        check("5K 28 Oct: second half 11.6-11.8% faster", 11.3 < r["halves"]["faster_pct"] < 12.0, "%.1f%%" % r["halves"]["faster_pct"])
        old = cp.hr_zone_time(cp.run_series(f)["hr"], [130, 160, 175, 190])
        check("5K 28 Oct: HR zones 14 / 65 / 21% (run zones since 17 Nov: 150/164/173/188; old set 17 / 68 / 16%)",
              abs(r["zones"][2] - 0.14) < 0.02 and abs(r["zones"][3] - 0.65) < 0.02 and abs(r["zones"][4] - 0.21) < 0.02 and abs(old[2] - 0.17) < 0.02 and abs(old[3] - 0.68) < 0.02 and abs(old[4] - 0.16) < 0.02,
              "%s / old %s" % ([round(x, 2) for x in r["zones"]], [round(x, 2) for x in old]))
    guarded(run5k)

    def run_zone_tools():
        v = cp.vdot(5000, 1410); p30, p60 = cp.vdot_pace(v, 30), cp.vdot_pace(v, 60); fz = cp.friel_run_hr_zones(181)
        check("run zones: VDOT 41.2 (23:30 5K), all-out 30 / 60 min 4:45 / 4:56, Friel Z4 at LTHR 181 = 172-180",
              abs(v - 41.2) < 0.1 and abs(p30 - 285) < 2 and abs(p60 - 296) < 2 and fz[3] == ("Z4", 172, 180), "VDOT %.2f, %s / %s, %s" % (v, cp.fmt_t(p30), cp.fmt_t(p60), fz[3]))
        f = find("26_10_28.fit")
        if f:
            r = cp.run_tt_report(f, show=False)
            check("run_tt_report 28 Oct 5K: HR 181.8 average, 184.1 over the last 20 min, drift about +0.5 bpm/min",
                  abs(r["hr_avg"] - 181.8) < 0.4 and abs(r["hr_last"] - 184.1) < 0.4 and 0.3 < r["drift_bpm_min"] < 0.65, "%.1f / %.1f, %+.2f" % (r["hr_avg"], r["hr_last"], r["drift_bpm_min"]))
        else: skip("run_tt_report 28 Oct", "tests/26_10_28.fit not in the repo (optional)")
        if not csv: return skip("run HR-pace model and zone fit", "no strava_export_*.zip found")
        df = cp.load_activities_csv(csv); runs = df[df["type"].str.contains("Run") & (df["date"] <= "2026-10-28") & df["file"].notna()]   # no manual entries
        bad = {"2026-10-23": [(22, 31)], "2026-10-26": [(17.3, 20.7)]}            # frozen strap values (held HR during stops / 186 s at 181)
        wins = {d: cp.run_hr_pace_windows(cp.run_1hz(os.path.join(act_dir, fn), bad=bad.get(d))) for d, fn in zip(runs["date"], runs["file"])}
        mdl = cp.run_hr_pace_model(wins, exclude=("2026-10-12",))
        W = np.vstack([wins[d] for d in wins if d != "2026-10-12"]); o = cp.run_hr_zone_optimise(W, [386, 333, 299, 280], step=1)
        check("run HR-pace model (6 runs, 12 Oct heat excluded): 6.7 bpm per km/h, HR at 5:00 about 173; zone fit Z2/Z3 161-164, Z4/Z5 183-186",
              sum(len(w) for w in wins.values()) == 162 and abs(mdl["slope"] - 6.68) < 0.1 and abs(mdl["hr_at"](300) - 173) < 1
              and 160 <= o["edges"][1] <= 165 and 183 <= o["edges"][3] <= 186,
              "%d windows, slope %.2f, HR@5:00 %.1f, fit %s (bal %.2f)" % (sum(len(w) for w in wins.values()), mdl["slope"], mdl["hr_at"](300), o["edges"], o["balanced"]))
    guarded(run_zone_tools)

    def fourdp():
        f = find("26_11_01.fit")
        if not f: return skip("4DP report (1 Nov)", "tests/26_11_01.fit not in the repo (optional)")
        r = cp.fourdp_report(f, show=False); b = r["blocks"]; sp = r["sprints"]
        check("4DP 1 Nov: 5 min 230.8 W, 20 min 183.9 W, 1 min 312.0 W (best windows)", abs(b["5min"]["avg_w"] - 230.8) < 0.5 and abs(b["20min"]["avg_w"] - 183.9) < 0.5 and abs(b["1min"]["avg_w"] - 312.0) < 0.5, "%.1f / %.1f / %.1f W" % (b["5min"]["avg_w"], b["20min"]["avg_w"], b["1min"]["avg_w"]))
        check("4DP 1 Nov: sprints 672 / 686 W, meter consistent with physics", len(sp) == 2 and abs(sp[0]["best5s_w"] - 672) < 2 and abs(sp[1]["best5s_w"] - 686) < 2 and all(0.8 < x["energy"]["ratio"] < 1.25 for x in sp), str([(round(x["best5s_w"]), round(float(x["energy"]["ratio"]), 2)) for x in sp]))
        check("4DP 1 Nov: gap before the 20 min includes a 3:13 stop", abs(r["gaps"]["5min->20min"]["stopped_s"] - 193) <= 3, "%d s stopped" % r["gaps"]["5min->20min"]["stopped_s"])
        h = cp.hour_test_report(f, dur=1200, show=False)
        check("hour_test_report on the 4DP 20 min: 183.9 W, HR 171.9 flat (LTHR estimate)", abs(h["avg_w"] - 183.9) < 0.3 and abs(h["lthr_est"] - 171.9) < 0.3 and abs(h["hr_halves"][0] - h["hr_halves"][1]) < 1, "%.1f W, HR %.1f" % (h["avg_w"], h["lthr_est"]))
    guarded(fourdp)

    def meters():
        f = find("26_11_06_stages_series.json"); j = find("26_11_06_kickr_streams.json")
        if not (f and j): return skip("KICKR vs Stages (6 Nov)", "tests/26_11_06_stages_series.json or tests/26_11_06_kickr_streams.json not in the repo (optional)")
        import json
        s = json.load(open(f)); ref = {k: np.array([np.nan if v is None else v for v in s[k]], float) for k in ("t", "p", "hr", "cad")}; d = json.load(open(j))
        r1 = cp.meter_offset(ref, cp.stream_series(d["vr1"]["streams"], d["vr1"]["start_local"]), show=False)
        r2 = cp.meter_offset(ref, cp.stream_series(d["vr2"]["streams"], d["vr2"]["start_local"]), show=False)
        check("KICKR vs Stages 6 Nov: MyWhoosh clock -51 s / -2 s, KICKR 6-10% above Stages", abs(r1["lag_s"] + 51) <= 3 and abs(r2["lag_s"]) <= 3 and 1.06 < r1["ratio"] < 1.11 and 1.06 < r2["ratio"] < 1.11,
              "lags %+d / %+d s, ratios %.3f / %.3f" % (r1["lag_s"], r2["lag_s"], r1["ratio"], r2["ratio"]))
        g7, k7 = find("26_11_07_garmin.fit"), find("26_11_07_kickr.fit")
        if g7 and k7:
            r7 = cp.meter_offset(cp.fit_series(g7), cp.fit_series(k7), show=False)
            check("KICKR vs Stages 7 Nov (both FITs, 1 Hz): lag -3 s, KICKR about 4% above Stages", abs(r7["lag_s"] + 3) <= 2 and 1.02 < r7["ratio"] < 1.06, "lag %+d s, ratio %.3f" % (r7["lag_s"], r7["ratio"]))
        else: skip("KICKR vs Stages 7 Nov", "tests/26_11_07_*.fit not in the repo (optional)")
        g11, k11 = find("tests/26_11_11_garmin.fit"), find("tests/26_11_11_kickr.fit")
        if g11 and k11:
            gs, ks = cp.fit_series(g11), cp.fit_series(k11); t0 = gs["t"][0]; cut = [(t0 + 3678, t0 + 3814)]     # KICKR power cable out (Edge min 61.3-63.6)
            rh = cp.meter_offset(gs, ks, show=False, mask=cut); rp = cp.meter_offset(gs, ks, show=False, align="power", mask=cut)
            ratio = {(row[0], row[1]): row[6] for row in rp["bands"]}       # band rows: (lo, hi, n, other, ref, diff, ratio)
            check("KICKR vs Stages 11 Nov: MyWhoosh HR 4 s behind the Edge (HR lag -4 s), power lag 0 s, KICKR +2% at 120-150 W",
                  abs(rh["lag_s"] + 4) <= 1 and abs(rp["lag_s"]) <= 1 and rp["align"] == "p" and 1.01 < ratio[(120, 150)] < 1.03,
                  "HR lag %+d s, power lag %+d s, 120-150 W ratio %.3f" % (rh["lag_s"], rp["lag_s"], ratio[(120, 150)]))
        else: skip("KICKR vs Stages 11 Nov", "tests/26_11_11_*.fit not in the repo (optional)")
    guarded(meters)

    def digest():
        rc, uc = find("tests/26_11_09_digest_rides.csv"), find("tests/26_11_09_digest_runs.csv")
        if not (rc and uc): skip("history digest generator", "tests/26_11_09_digest_*.csv not in the repo"); return
        out = os.path.join(tmp, "digest.md")
        virt = cp.parse_bests("8min=176@2026-11-04, 10min=177@2026-11-04")
        cp.make_history_digest(rc, uc, out, strava_now=cp.parse_bests("5s=686@2026-11-01, 20min=184@2026-11-01"), strava_virtual=virt,
                               ftp=180, asof="test", export_name="test export")
        t = open(out, encoding="utf-8").read()
        ok = ["Outdoor rides: 46 (33 with power" in t, "Virtual rides (MyWhoosh, KICKR power): 6" in t, "Runs: 7" in t,
              "### Indoor bests" in t, "10min 177 W > 8min 176 W" in t, "| 2026-11-02 | 6 (6 V) |" in t, "| 2026-11-08 | V |" in t,
              "| 20min | 184 | 01 Nov | 184 | 01 Nov |" in t, t.startswith("# History digest: Pat, cycling | running\n")]
        check("history digest (9 Nov CSVs): outdoor/virtual split 46/6, indoor bests with inversion note, V markers, bests table", all(ok), str(ok))
    guarded(digest)

    def aerobic():
        import numpy as np
        rng = np.random.default_rng(1); p = []; h = []
        for n, w, hr in [(600, 110, 125), (1200, 130, 140), (600, 150, 150), (300, 110, 140), (900, 175, 165), (600, 100, 135)]:
            p += list(w + rng.normal(0, 4, n)); h += list(np.linspace(h[-1] if h else 120, hr, n))
        t = 1.7e9 + np.arange(len(p)); ser = dict(t=t, p=np.array(p), hr=np.array(h), cad=np.full(len(p), 88.0))
        o = dict(t=t + 3, p=np.array(p) * 1.04, hr=np.array(h), cad=np.full(len(p), 88.0))
        r = cp.aerobic_check(ser, other=o, show=False)
        ok = [r[0]["found"] and abs(r[0]["length_s"] - 1200) <= 30 and abs(r[0]["hr_last"] - 136.25) < 0.5, r[1]["found"] and abs(r[1]["avg_w"] - 150) < 1,
              abs(r[0].get("other_ratio", 0) - 1.04) < 0.005, not r[0]["short"]]
        f = find("tests/26_11_07_kickr.fit")
        if f: ok.append(not cp.aerobic_check(f, show=False)[0]["found"])      # hilly 7 Nov ride: no steady 130 W block
        check("aerobic_check: finds the 130 W / 150 W blocks, HR of the last 10 min, meter ratio; none on a hilly ride", all(ok), str(ok))
        k11, g11 = find("tests/26_11_11_kickr.fit"), find("tests/26_11_11_garmin.fit")
        if k11 and g11:
            a = cp.aerobic_check(k11, other=g11, show=False)
            check("aerobic_check 11 Nov (check 0, old fan): 130 W HR 149.6, 150 W HR 160.9, Stages/KICKR 0.979 / 0.991",
                  a[0]["found"] and a[1]["found"] and abs(a[0]["hr_last"] - 149.6) < 0.3 and abs(a[1]["hr_last"] - 160.9) < 0.3
                  and abs(a[0]["other_ratio"] - 0.979) < 0.005 and abs(a[1]["other_ratio"] - 0.991) < 0.005,
                  "HR %.1f / %.1f, ratios %.3f / %.3f" % (a[0]["hr_last"], a[1]["hr_last"], a[0]["other_ratio"], a[1]["other_ratio"]))
        else: skip("aerobic_check 11 Nov", "tests/26_11_11_*.fit not in the repo (optional)")
    guarded(aerobic)

    def peak_and_docs():
        g11 = find("tests/26_11_11_garmin.fit")
        if g11:
            r = cp.hr_peak_clean(g11, show=False)
            check("hr_peak_clean 11 Nov: record max 194, clean peak 192.9 / 192.5 bpm (5 / 10 beats), 98.5% clean",
                  r["record_max"] == 194 and abs(r["peak5"] - 192.9) < 0.2 and abs(r["peak10"] - 192.5) < 0.2 and abs(r["clean_pct"] - 98.5) < 0.2,
                  "max %.0f, %.1f / %.1f, %.1f%%" % (r["record_max"], r["peak5"], r["peak10"], r["clean_pct"]))
        else: skip("hr_peak_clean 11 Nov", "tests/26_11_11_garmin.fit not in the repo (optional)")
        raw = "# A\r\nx\r\n \r\n## B\r\ntext\r\n### C\r\n```\r\n# not a heading\r\n```\r\n \r\n"
        want = "# A\nx\n\n## B\ntext\n\n### C\n```\n# not a heading\n```\n"
        check("normalize_md: CRLF, blank lines with a space, blank line before headings (not inside code fences)", cp.normalize_md(raw) == want)
    guarded(peak_and_docs)

    def cli():
        import subprocess
        f = find("tests/26_11_01.fit")
        if not f: return skip("analysis_tools CLI", "tests/26_11_01.fit not in the repo (optional)")
        out = subprocess.run([sys.executable, os.path.join(HERE, "analysis_tools.py"), f], capture_output=True, text=True, timeout=300).stdout
        check("analysis_tools CLI on the 4DP file: runs, FTP default taken from cp_lib.CFG (%.0f W)" % cp.CFG["ftp"], ("At FTP %d W" % cp.CFG["ftp"]) in out, out[:0])
    guarded(cli)

    def hour_test():
        g12, k12 = find("tests/26_11_12_garmin.fit"), find("tests/26_11_12_kickr.fit")
        if not (g12 and k12): return skip("hour test 12 Nov", "tests/26_11_12_*.fit not in the repo (optional)")
        h = cp.hour_test_report(g12, other=k12, show=False)
        check("hour test 12 Nov: 175.1 W Stages, KICKR ratio 1.00, LTHR estimate 173.2, decoupling about +1%",
              abs(h["avg_w"] - 175.1) < 0.2 and abs(h["other_avg_w"] / h["avg_w"] - 1.0) < 0.01 and abs(h["lthr_est"] - 173.2) < 0.3 and 0 < h["decoupling_pct"] < 2.5,
              "%.1f W, ratio %.3f, LTHR %.1f, decoupling %+.1f%%" % (h["avg_w"], h["other_avg_w"] / h["avg_w"], h["lthr_est"], h["decoupling_pct"]))
    guarded(hour_test)

    def meter_checks():
        g11, k11, g12, k12 = find("tests/26_11_11_garmin.fit"), find("tests/26_11_11_kickr.fit"), find("tests/26_11_12_garmin.fit"), find("tests/26_11_12_kickr.fit")
        if not (g11 and k11 and g12 and k12): return skip("meter_offset checks", "tests/26_11_11_* or 12_11_*.fit not in the repo (optional)")
        m11 = cp.meter_offset(cp.fit_series(g11), cp.fit_series(k11), align="power", show=False)
        m12 = cp.meter_offset(cp.fit_series(g12), cp.fit_series(k12), align="power", show=False)
        e = m11["erg"]; good = [x["lag_s"] for x in m11["seg"] if x["ok"]]
        check("meter_offset v1.12 (11 / 12 Nov): ERG holds 129.5 / 149.6 W KICKR = ratio 1.02 / 1.01, segment lags 0 s, no warnings; 12 Nov low r confirmed by segments (note only)",
              len(e) == 2 and abs(e[0]["other_w"] - 129.5) < 0.5 and abs(e[0]["ratio"] - 1.022) < 0.005 and abs(e[1]["ratio"] - 1.011) < 0.005
              and good and all(abs(g) <= 1 for g in good) and not m11["warn"] and not m12["warn"] and any("confirm" in x for x in m12["notes"]),
              "ERG %s, segment lags %s, warnings %s / %s" % ([(round(x["other_w"], 1), round(x["ratio"], 3)) for x in e], good, m11["warn"], m12["warn"]))
        # synthetic timer freeze: drop 120 s from the middle of the KICKR file and close the gap (what MyWhoosh does)
        k = cp.fit_series(k11); cut = (k["t"] > k["t"][0] + 3000) & (k["t"] <= k["t"][0] + 3120)
        kf = {x: k[x][~cut] for x in ("t", "p", "hr", "cad")}; kf["t"] = np.where(kf["t"] > k["t"][0] + 3120, kf["t"] - 120, kf["t"])
        mf = cp.meter_offset(cp.fit_series(g11), kf, align="power", show=False)
        check("meter_offset: a synthetic 2-min timer freeze is flagged as piecewise offsets", any("piecewise" in w for w in mf["warn"]), str(mf["warn"]))
    guarded(meter_checks)

    def check1_17_11():
        g, k = find("tests/26_11_17_garmin.fit"), find("tests/26_11_17_kickr.fit")
        if not (g and k): return skip("aerobic check #1 17 Nov", "tests/26_11_17_*.fit not in the repo (optional)")
        a = cp.aerobic_check(k, other=g, show=False); e = cp.erg_blocks(cp.fit_series(g), cp.fit_series(k))
        b150 = [x for x in e if abs(x["other_w"] - 149.6) < 1]
        check("aerobic check #1 17 Nov (v1.14): 130 W block from min 10 (not the later Z2 block), HR 135.1 / 146.4 (Edge), 150 W block Stages about 146.5 W (local alignment)",
              abs(a[0]["start_min"] - 10.0) < 0.5 and abs(a[0]["other_hr_last"] - 135.1) < 0.4 and abs(a[1]["other_hr_last"] - 146.4) < 0.4 and abs(a[1]["avg_w"] - 149.6) < 0.5
              and len(b150) == 1 and abs(b150[0]["ref_w"] - 146.5) < 0.6,
              "start %.1f, HR %.1f / %.1f, 150 W block Stages %s" % (a[0]["start_min"], a[0]["other_hr_last"], a[1]["other_hr_last"], [round(x["ref_w"], 1) for x in b150]))
    guarded(check1_17_11)

    def meters_26_11():
        g, k = find("tests/26_11_26_garmin.fit"), find("tests/26_11_26_kickr.fit")
        if not (g and k): return skip("meter_compare 26 Nov", "tests/26_11_26_*.fit not in the repo (optional)")
        r = cp.meter_compare(g, k, windows=[(1210, 1810)], show=False); w = r["windows"][0]
        check("meter_compare 26 Nov (v1.17): lag path through the MyWhoosh freezes (27 s in the 10-min all-out, about 222 s at the end); Stages 232.3 W, KICKR about 223.5 W",
              abs(w["ref_w"] - 232.3) < 0.2 and 222.5 < w["other_w"] < 224.5 and r["lag"][1500] == 27 and abs(r["lag"][-1] - 222) <= 2,
              "Stages %.1f, KICKR %.1f W, lag %d / %d s" % (w["ref_w"], w["other_w"], r["lag"][1500], r["lag"][-1]))
        g28, k28 = find("tests/26_11_28_garmin.fit"), find("tests/26_11_28_kickr.fit")
        if g28 and k28:
            r28 = cp.meter_compare(g28, k28, windows=[(600, 1800)], show=False); w28 = r28["windows"][0]
            check("meter_compare 28 Nov: a ride held at 130 W in ERG flags the alignment as unreliable (r < 0.45) while 26 Nov is clean (r > 0.55); window: Stages 131.2 W, KICKR 129.4 W",
                  r28["align_r"] < 0.45 and r["align_r"] > 0.55 and abs(w28["ref_w"] - 131.2) < 0.3 and abs(w28["other_w"] - 129.4) < 0.3,
                  "r %.2f / %.2f; Stages %.1f, KICKR %.1f W" % (r28["align_r"], r["align_r"], w28["ref_w"], w28["other_w"]))
        kk, f = cp.pd_power_law(600, 232.3, 3600, 175.1)
        check("pd_power_law / pd_predict (v1.17): 10 / 60 min give k -0.158 and 20 min 208 W; CFG CP 185 / W' 28 kJ give 10 min 231.7 W",
              abs(kk + 0.158) < 0.001 and abs(float(f(1200)) - 208.2) < 0.2 and abs(float(cp.pd_predict(600, cp=185.0, wprime=28000.0)) - 231.7) < 0.1,
              "k %.3f, 20 min %.1f W, 2P 10 min %.1f W" % (kk, float(f(1200)), float(cp.pd_predict(600, cp=185.0, wprime=28000.0))))
        g01, k01 = find("tests/26_12_01_garmin.fit"), find("tests/26_12_01_kickr.fit")
        if g01:
            P01 = np.nan_to_num(np.asarray(cp.load_activity(g01)[2]["P"], float)); c01 = np.cumsum(np.r_[0, P01])
            p20 = float(((c01[1200:] - c01[:-1200]) / 1200).max())
            check("20-min test 1 Dec (v1.18): best 20 min 215.3 W on the Stages; with P10 232.3 W the 2P CP is 198.3 W / W' 20.4 kJ; the 1 Dec model CP 198 / W' 20.4 kJ predicts 20 min 215.0 W (CFG since 20 Dec: 205 / 16 kJ)",
                  abs(p20 - 215.3) < 0.1 and abs(2 * p20 - 232.3 - 198.3) < 0.2 and abs(float(cp.pd_predict(1200, cp=198.0, wprime=20400.0)) - 215.0) < 0.1 and cp.ftp_for("2026-12-05") == 185.0,
                  "P20 %.2f W, CP %.1f W, 2P 20 min %.1f W, Dec FTP %.0f" % (p20, 2 * p20 - 232.3, float(cp.pd_predict(1200, cp=198.0, wprime=20400.0)), cp.ftp_for("2026-12-05")))
    guarded(meters_26_11)

    def wprime():
        f = find("tests/26_11_01.fit")
        if not f: return skip("W' tools", "tests/26_11_01.fit not in the repo (optional)")
        a, ex, tl = cp.load_activity(f); P = np.nan_to_num(tl["P"])
        n = cp.wprime_needed(P, 175); w, tau = cp.wbal(P, 175, 18000, "integral")
        fit = cp.pd_fit({120: 279.3, 180: 257.7, 300: 230.8, 480: 202.5, 600: 202.2, 900: 187.4, 1200: 183.9})
        check("W' tools on the 1 Nov 4DP (CP 175): needed 15.2 / 17.5 kJ (integral / differential), 18 kJ leaves 2.8 kJ after the 5 min; 2P fit CP 172 W / W' 15.2 kJ",
              abs(n["integral"] - 15160) < 100 and abs(n["differential"] - 17530) < 150 and abs(w.min() - 2840) < 100 and abs(np.argmin(w) / 60 - 50.5) < 0.3
              and abs(fit["cp"] - 172.4) < 0.2 and abs(fit["wprime"] - 15240) < 100,
              "needed %.1f / %.1f kJ, min %.1f kJ at min %.1f, fit %.1f W / %.1f kJ" % (n["integral"] / 1000, n["differential"] / 1000, w.min() / 1000, np.argmin(w) / 60, fit["cp"], fit["wprime"] / 1000))
    guarded(wprime)

    def virtual_fit_skip():
        import segments_tool as st
        fs = [find("tests/26_11_07_kickr.fit"), find("tests/26_11_07_garmin.fit")]
        if not all(fs): skip("segments: indoor FITs skipped", "tests/26_11_07_*.fit not in the repo"); return
        sub = [st._from_fit_bytes(open(f, "rb").read()).get("sub_sport") for f in fs]
        check("segments: MyWhoosh and Edge indoor FITs are marked indoor (load_rides skips them)", all(x in ("virtual_activity", "indoor_cycling") for x in sub), str(sub))
    guarded(virtual_fit_skip)

    def segment_rules():
        import segments_tool as st
        pr = dict(time_s=69, w=270.3, w_el=270.3)
        ok = [st.is_tracked(dict(time_s=82, w=236, w_el=236.4), pr, -0.2), not st.is_tracked(dict(time_s=83, w=194, w_el=194), pr, -0.2),
              not st.is_tracked(dict(time_s=75, w=280, w_el=180), pr, -0.2),                       # stop inside: elapsed power counts
              st.is_tracked(dict(time_s=74, w=float("nan"), w_el=float("nan")), dict(time_s=69, w=float("nan")), -0.2),
              not st.is_tracked(dict(time_s=76, w=float("nan"), w_el=float("nan")), dict(time_s=69, w=float("nan")), -0.2),   # 1.10 x on the flat
              st.is_tracked(dict(time_s=84, w=float("nan"), w_el=float("nan")), dict(time_s=69, w=float("nan")), 4.2)]        # 1.22 x on a climb
        check("segments: tracking rule (80% of PR power, stops count, time rule without power)", all(ok), str(ok))
        dat = dict(capability=dict(points=[[60, 345], [300, 248], [1200, 184]]), tracking={})
        seg = dict(grade_pct=-0.3); E = lambda t, w: dict(time_s=t, w=w, w_el=w)
        ef = [E(68, 206), E(70, 160), E(75, float("nan"))]                                  # Römersprint-like: PR at 62% of ability
        ef2 = [E(94, 236), E(100, 225), E(110, float("nan")), E(90, float("nan"))]          # Metternich-like: PR at 78%
        cp60 = st.capability(dat, 60); cp300 = st.capability(dat, 300)
        f1 = st.track_flags(ef, seg, dat); f2 = st.track_flags(ef2, dict(grade_pct=8.2), dat)
        f3 = st.track_flags([E(794, 135)], dict(grade_pct=-0.4), dict(capability=dict(points=[[600, 202], [1200, 184]]), tracking={}))
        check("segments v1.5 (22 Nov): ability curve 345 / 248 W; weak PR not tracked (and no-power not faster); 78% PR + 72% tracked, no-power by time; Z2 TT under 90% FTP not tracked",
              cp60 == 345 and cp300 == 248 and f1 == [False, False, False] and f2 == [True, True, True, True] and f3 == [False] and st.track_flags(ef2, dict(track=False), dat) == [False] * 4,
              "%s %s %s %s %s" % (cp60, cp300, f1, f2, f3))
        e = lambda **k: {**dict(time_s=45, w=230, hr=135, hr_start=105, hr_end=165), **k}
        fl = [st.hr_flag(e()), st.hr_flag(e(hr_end=72, hr=70, hr_start=70)), st.hr_flag(e(hr_start=141, hr_end=130, hr=137)), st.hr_flag(e(time_s=150, hr=125, hr_end=150)), st.hr_flag(e(w=150, hr=90, hr_end=90)),
              st.hr_flag(e(w=180, time_s=238, hr=106, hr_start=128, hr_end=96)), st.hr_flag(e(hr_cov=0.5))]
        check("segments: HR check (lagging HR ok; low end HR, falling HR, low 2-min avg, 150 W tier, coverage flagged)", fl == ["", "HR?", "HR?", "HR?", "", "HR?", "HR partial"], str(fl))
        u = st.hr_unusable({"hr_unusable": {"1": "bad", "2": {"from_min": 40, "to_min": 58, "note": "x"}}}, dict(key="2", ride_min=50, ride_min_end=52))
        check("segments: rides / minute ranges with unusable HR", u == "x" and st.hr_unusable({"hr_unusable": {"1": "bad"}}, dict(key="1", ride_min=0, ride_min_end=1)) == "bad")
    guarded(segment_rules)

    def segments():
        if not os.path.exists(os.path.join(HERE, "data", "segments.json")): return skip("segments", "data/segments.json not in the repo")
        if not csv: return skip("segments", "no strava_export_*.zip found")
        import segments_tool as st
        data = st.load_segments(os.path.join(HERE, "data", "segments.json")); seg = {s["id"]: s for s in data["segments"]}
        import gzip
        f = ride("2026-09-27"); raw = open(f, "rb").read(); acts = {"0927": st._from_fit_bytes(gzip.decompress(raw) if f.endswith(".gz") else raw)}
        fp = st.fingerprint(acts, km=1.56, time_s=221, w=248, cad=88, hr=183, hrmax=189, show=False)
        check("segments: fingerprint finds Mount Phantasialand PR on 27 Sep (221 s, 248 W)", fp and fp[0][0] < 3 and abs(fp[0][5] - 248.1) < 0.5, "score %.1f, %.1f W" % (fp[0][0], fp[0][5]) if fp else "none")
        e1 = st.find_efforts(acts, seg[6678444]["ref"]); e2 = st.find_efforts(acts, seg[42273304]["ref"])
        check("segments: 27 Sep Flammgasse 136 s / 270 W; Kierberger 2 efforts 106 s + 69 s (Strava 109 / 69 s)",
              len(e1) == 1 and abs(e1[0]["time_s"] - 136) <= 1 and abs(e1[0]["w"] - 270.3) < 1.5 and len(e2) == 2 and abs(e2[1]["time_s"] - 69) <= 1 and abs(e2[0]["time_s"] - 108) <= 3,
              "%s / %s" % ([round(e["time_s"]) for e in e1], [round(e["time_s"]) for e in e2]))
        f21 = os.path.join(HERE, "tests", "26_11_21_garmin.fit")
        if not os.path.exists(f21) or not all(k in seg for k in (7228295, 17985090, 18357516)):
            return skip("segments: 21 Nov efforts", "tests/26_11_21_garmin.fit or the 22 Nov segments missing")
        a21 = {"21_11": st._from_fit_bytes(open(f21, "rb").read())}
        e3 = st.find_efforts(a21, seg[7228295]["ref"]); e4 = st.find_efforts(a21, seg[17985090]["ref"]); e5 = st.find_efforts(a21, seg[18357516]["ref"])
        check("segments (22 Nov): 21 Nov Erp-Friesheim 303 s / 156 W and Knallgas runter 62 s (Strava 303 s / 156.3 W, 62 s); Romersprint ridden in reverse = no effort",
              len(e3) == 1 and abs(e3[0]["time_s"] - 303) <= 1 and abs(e3[0]["w"] - 156.3) < 1.5 and len(e4) == 1 and abs(e4[0]["time_s"] - 62) <= 1 and not e5,
              "%s / %s / %d" % ([(round(e["time_s"]), round(e["w"], 1)) for e in e3], [round(e["time_s"]) for e in e4], len(e5)))
        if not all(k in seg for k in (33751405, 18071374)): return skip("segments v1.6", "the 28 Nov 'ridden' segments are not in segments.json")
        ld = lambda d: (lambda raw: st._from_fit_bytes(gzip.decompress(raw) if ride(d).endswith(".gz") else raw))(open(ride(d), "rb").read())
        a6 = {"19978540202": ld("2026-08-31"), "20299767791": ld("2026-09-23"), "19698991173": ld("2026-08-11")}
        e6 = st.find_efforts(a6, seg[33751405]["ref"]); e7 = st.find_efforts(a6, seg[18071374]["ref"])
        e7k = [e for e in e7 if e["key"] not in seg[18071374].get("exclude_keys", [])]
        check("segments v1.6 (28 Nov): L264 Full run to Kreisel 661 s with a stop, elapsed-based 144-145 W (Strava 144 W); Up to Hürthpark 2 passes, 1 after 'exclude_keys' (116 s, as Strava)",
              len(e6) == 1 and e6[0]["time_s"] == 661 and 143.5 < e6[0]["w_el"] < 146 and len(e7) == 2 and len(e7k) == 1 and e7k[0]["time_s"] == 116 and seg[18071374]["status"] == "ridden",
              "%s / %d -> %s" % ([(e["time_s"], round(e["w_el"], 1)) for e in e6], len(e7), [e["time_s"] for e in e7k]))
    guarded(segments)

    def tools_v3():
        f22 = os.path.join(HERE, "tests", "26_11_22_garmin.fit")
        if not os.path.exists(f22): return skip("tools v3 (22 Nov)", "tests/26_11_22_garmin.fit not in the repo")
        import routes_tool as rt, analysis_tools as at
        fac = rt.calibrate_time(f22, 131.3, 12973)
        check("routes_tool v3: time model on the 22 Nov ride (86.9 km track, 131.3 W, 216:13 moving) -> factor 1.049 (21 Nov: 1.043; TIME_FACTOR 1.046)",
              abs(fac - 1.049) < 0.004 and abs(rt.TIME_FACTOR - 1.046) < 1e-9, "%.4f" % fac)
        r = at.long_ride_report(f22, show=False)
        check("analysis_tools v3: long-ride report 22 Nov: 86.5 km, NP 143, TSS 241, 29 stops (44:29), finish 17:17 (+39 min vs sunset), decoupling -4.1",
              abs(r["load"]["km"] - 86.5) < 0.1 and abs(r["load"]["np_w"] - 143) < 1 and abs(r["load"]["tss"] - 240.5) < 1.5 and len(r["stops"]) == 29
              and r["elapsed_s"] - r["moving_s"] == 2669 and r["finish"] == "17:17" and r["min_after_sunset"] == 39 and abs(r["dec"]["dec"] + 4.1) < 0.15,
              "%.1f km NP %.0f TSS %.0f stops %d (%d s) %s %+d dec %.1f" % (r["load"]["km"], r["load"]["np_w"], r["load"]["tss"], len(r["stops"]), r["elapsed_s"] - r["moving_s"], r["finish"], r["min_after_sunset"], r["dec"]["dec"]))
        import segments_tool as st
        on = st.on_route(f22); names = {n: d for k, n, d in on}
        check("segments_tool v1.5: on_route of the 22 Nov ride: No10 revers and Metternich Climb forward, Otto-Wels-Sprint and Erp -> Friesheim in reverse",
              names.get("No10 revers") == "fwd" and names.get("Metternich Climb") == "fwd" and names.get("Otto-Wels-Sprint") == "rev" and names.get("Erp -> Friesheim") == "rev", str(on[:6]))
    guarded(tools_v3)

    def digest_sync_guard():
        import digest_tool as dt, pandas as pd, types
        R = types.SimpleNamespace(data=tmp)
        c = pd.DataFrame([dict(id="21170216199", date="2026-11-29", start_local="2026-11-29T18:54:34", kind="vride")])
        t0 = pd.Timestamp("2026-11-29 18:54:37", tz="Europe/Berlin")
        acts = pd.DataFrame([dict(id=21170230192, date="2026-11-29", type="Ride", file="activities/x.fit.gz", start_local=t0, rpe=None, desc=""),
                             dict(id=1, date="2026-11-29", type="Ride", file="activities/y.fit.gz", start_local=t0 + pd.Timedelta(minutes=10), rpe=None, desc="")])
        c2, add = dt.sync_context(R, c, acts)
        check("digest_tool (30 Nov): the sync skips an Edge copy starting 3 s after a context session (29 Nov) but adds a ride 10 min later",
              [a_["id"] for a_ in add] == ["1"], str([a_["id"] for a_ in add]))
    guarded(digest_sync_guard)

    def doc_check():
        import cp_lib as cp
        r = cp.doc_token_check("FTP 175 W [Pat 12 Nov]; sunset 16:38; id 21059503183", "FTP 175 W; sunset 16:38", show=False)
        check("cp_lib v1.16: doc_token_check finds the dropped number and tag", r["numbers"] == ["12", "21059503183"] and r["tags"] == ["[Pat 12 Nov]"], str(r))
    guarded(doc_check)

    def metrics_synthetic():
        import cp_lib as cp
        n = 3600; x = dict(P=np.full(n, 175.0), H=np.full(n, 150.0), C=np.full(n, 85.0), D=np.linspace(0, 36000, n), V=np.full(n, 10.0), mov=np.ones(n, bool))
        L = cp.ride_load(x, 175.0)
        check("metrics: 1 h at FTP -> NP 175, IF 1.00, TSS 100, easy 0 %", abs(L["np_w"] - 175) < 1e-6 and abs(L["tss"] - 100) < 0.1 and L["easy_pct"] == 0, "%.2f" % L["tss"])
        r = dict(x, V=np.full(n, 1000 / 300.0), D=np.linspace(0, 12000, n)); Lr = cp.run_load(r, 300.0)
        check("metrics: 1 h at threshold pace -> rTSS 100", abs(Lr["tss"] - 100) < 0.5 and abs(Lr["IF"] - 1) < 0.01, "%.1f" % Lr["tss"])
        import pandas as pd
        P = cp.pmc({d.strftime("%Y-%m-%d"): 100.0 for d in pd.date_range("2026-01-01", periods=400)}, "2026-01-01", "2027-02-04")
        check("metrics: PMC of a constant 100 TSS/day -> CTL and ATL about 100", abs(P.ctl.iloc[-1] - 100) < 0.5 and abs(P.atl.iloc[-1] - 100) < 0.1)
        h = np.concatenate([np.full(1950, 140.0), np.full(1650, 147.0)]); d = cp.aero_decoupling(dict(x, P=np.full(n, 130.0), H=h), "ride", 175.0)
        check("metrics: decoupling of a 5% HR rise at steady power -> +5.0% (unflagged)", abs(d["dec"] - 5.0) < 0.2 and d["dec_flag"] == "", "%.2f %s" % (d["dec"], d["dec_flag"]))
        P2 = np.concatenate([np.full(600, 120.0), np.full(120, 260.0), np.zeros(300), np.full(600, 120.0)]); m = len(P2); tt = np.arange(m, dtype=float)
        H2 = np.where(tt < 600, 135.0, np.where(tt < 720, 135 + 50 * (1 - np.exp(-(tt - 600) / 30)), 0)); pk = 135 + 50 * (1 - np.exp(-120 / 30))
        H2 = np.where(tt >= 720, 100 + (pk - 100) * np.exp(-(tt - 720) / 45), H2)
        ev = cp.hrr_events(dict(P=P2, H=H2, V=np.full(m, 8.0), mov=np.ones(m, bool)), "ride", 175.0)
        exp_drop = (pk - 100) * (1 - np.exp(-60 / 45))
        check("metrics: HRR finds one recovery after a 2-min effort (peak in Z5 -> max)", len(ev) == 1 and ev[0][3] == "max" and abs(ev[0][2] - exp_drop) < 2, str([(round(e[1]), round(e[2], 1), e[3]) for e in ev]))
        check("metrics: score scale anchors (P50 75, P10 55, P90 88, P97.5 93)", [cp.scale_score(p) for p in (50, 10, 90, 97.5)] == [75, 55, 88, 93])
        check("metrics: HCI context of the reference session is 0", abs(cp.hci_context(dict(temp=18, fancat="out", feel=5, atl=35, rpe=np.nan), dict(t_c=0.4, nofan=10, oldfan=7, feel_d=0.2, atl_d=-0.03, rpe_dev=2), (0, 0, 0))[0]) < 1e-9)
        y = np.linspace(0, 1, 200); f1 = cp.lowpass2(np.r_[np.zeros(10), np.ones(190)], 20, 60)
        check("metrics: HR model lag rises with t_on 20 s (63% after 20 s)", abs(f1[30] - (1 - (1 - 1 / 20) ** 21)) < 0.02, "%.3f" % f1[30])
    guarded(metrics_synthetic)

    def digest_v2():
        exp = sorted(find_all("strava_export_*.zip"))
        if not exp or not find("session_context.csv"): return skip("digest_tool", "export zip or data/session_context.csv missing")
        import digest_tool as dg, tempfile, json
        need = [f for f in ("26_11_14_garmin.fit", "26_11_15_garmin.fit", "26_11_18_garmin.fit", "26_11_20_garmin.fit") if not find(f)]
        if need: return skip("digest_tool", "chat FITs missing in tests/: " + ", ".join(need))
        tmp = tempfile.mkdtemp(); out = os.path.join(tmp, "digest.md")
        M, S, P, B = dg.main(["--root", HERE, "--export", find_all("strava_export_09_11.zip")[0] if find_all("strava_export_09_11.zip") else exp[0],
                              "--out", out, "--tables", tmp, "--asof", "2026-11-20", "--quiet", "--no-sync"])
        g = lambda d, col: float(M[(M.date == d)][col].iloc[0])
        bd = lambda d, col: float(B[B.date == d][col].max())
        check("digest_tool: bests 1 Nov 5 s 685.6 W, 22 Sep 60 min stops excl. 170.0 W", abs(bd("2026-11-01", "el_5s") - 685.6) < 0.2 and abs(bd("2026-09-22", "ro_60min") - 170.0) < 0.1,
              "%.1f / %.1f" % (bd("2026-11-01", "el_5s"), bd("2026-09-22", "ro_60min")))
        check("digest_tool: indoor Stages 20 Nov 30 s 449.0 W, 12 Nov 60 min 175.1 W", abs(bd("2026-11-20", "el_30s") - 449.0) < 0.2 and abs(bd("2026-11-12", "el_60min") - 175.1) < 0.1)
        check("digest_tool: 12 Nov hour test NP 175.5 W, TSS 100.5 (FTP 175)", abs(g("2026-11-12", "np_w") - 175.5) < 0.1 and abs(g("2026-11-12", "tss") - 100.5) < 0.3, "%.1f" % g("2026-11-12", "tss"))
        check("digest_tool: 22 Sep TSS 109 at FTP 170 (NP 177.7)", abs(g("2026-09-22", "tss") - 109.2) < 0.5, "%.1f" % g("2026-09-22", "tss"))
        ref = json.load(open(find("hci_reference.json"))); h = S[(S.flag.fillna("") == "") & (S.date <= ref.get("last", ref.get("calibrated", "2026-11-20")))].HCI.dropna()
        check("digest_tool: HCI of the reference sessions has median 75, P10 about 55, P90 about 88", abs(h.median() - 75) < 1 and abs(h.quantile(.1) - 55) < 3 and abs(h.quantile(.9) - 88) < 3 and len(h) == ref["n"],
              "median %.1f P10 %.1f P90 %.1f n %d" % (h.median(), h.quantile(.1), h.quantile(.9), len(h)))
        check("digest_tool: 11 Nov HR max 194 survives the cleaning; 17 Oct (strap) has no HCI", g("2026-11-11", "hr_max") == 194 and S[S.date == "2026-10-17"].flag.iloc[0] == "-")
        txt = open(out, encoding="utf-8").read()
        check("digest_tool: digest has sections 0-8 and the split per-ride tables 5a / 5b", all(("## %d." % i) in txt for i in range(9)) and "### 5a." in txt and "### 5b." in txt)
    guarded(digest_v2)

    def tidy_26_12_09():                                                  # v1.19 / segments_tool v1.7 (9 Dec): file dates and the doc split
        import cp_lib as cp, segments_tool as st
        ok = (cp.date_key("exports/strava_export_26_12_08.zip") == (26, 12, 8) and cp.date_key("strava_export_08_12.zip") == (26, 12, 8)
              and cp.date_key("tests/26_11_06_kickr_streams.json") == (26, 11, 6) and cp.date_key("tests/06_11_kickr_streams.json") == (26, 11, 6)
              and cp.date_key("all_routes_26_11_28.zip") == (26, 11, 28) and cp.date_key("README.md") is None
              and sorted(["a_27_01_05.zip", "a_26_12_08.zip"], key=cp.date_key)[-1] == "a_27_01_05.zip")
        check("cp.date_key (v1.19): yy_mm_dd and old dd_mm names, sorting across the year change", ok)
        if not os.path.exists(os.path.join(HERE, "data", "segments.json")): return skip("segment doc split", "data/segments.json not in the repo")
        data = st.load_segments(); g = st.doc_groups(data); ids = [i for v in g.values() for i in v]
        t = "x\n<!-- auto:a -->\nold\n<!-- /auto:a -->\ny"
        check("segments_tool v1.7: every segment in exactly one town file (Brühl, Hürth, Bornheim, other); auto blocks replaced",
              len(ids) == len(set(ids)) == len(data["segments"]) and set(g) >= {"bruehl", "huerth", "bornheim", "other"}
              and st._splice(t, "a", "new") == "x\n<!-- auto:a -->\nnew\n<!-- /auto:a -->\ny", "%s" % {k: len(v) for k, v in g.items()})
    guarded(tidy_26_12_09)

    def segments_v18():                                                   # segments_tool v1.8 (9 Dec): Strava sync, names, estimates
        import segments_tool as st, numpy as np
        txt = ("M|1|ride|0|[StaBo] Test (DE)|Brühl|0.5|10|2.0|60|70|10||100|50|7|50|0||2|130\n"
               "E|1|111|2026-12-01T10:00|60|60|250|170|180|90|1\nE|1|112|2026-12-02T10:00|70|70|220|165|175|88|2\n"
               "M|2|ride|0|X|Brühl|0.5|10|2.0|60|70|10||1|1|1|1|0||1|99\nE|2|113|2026-12-03T10:00|98|98||||| 1")
        meta, eff, bad = st.parse_strava_lines(txt)
        ok = (len(eff) == 3 and meta[1]["n"] == 2 and len(bad) == 1 and "segment 2" in bad[0]
              and st.clean_name("[StaBo] Schallenburg-Sprint") == "Schallenburg-Sprint" and st.clean_name("Weg (DE)") == "Weg"
              and st.clean_name("Sprint \U0001F1E9\U0001F1EA") == "Sprint")
        check("segments_tool v1.8: Strava lines parsed with the per-segment checksum; titles cleaned", ok, "%d efforts, problems %s" % (len(eff), bad))
        ms = [(0.5, 60, 250.0), (0.5, 80, 200.0)]
        ok = st._bounded(300.0, 70, ms) == 250.0 and st._bounded(150.0, 70, ms) == 200.0 and st._bounded(220.0, 70, ms) == 220.0
        f, n = st._model_factor({"elev_diff": 10, "grade_pct": 2.0}, None, [], 60)
        check("segments_tool v1.8: physics estimates stay between his faster and slower measured efforts; factor 1 without one", ok and (f, n) == (1.0, 0))
    guarded(segments_v18)

    def segments_v19():                                                   # segments_tool v1.9 (10 Dec): the per-ride refresh
        import segments_tool as st
        meta, eff, bad = st.parse_strava_lines("H|5|2|130\nE|5|111|2026-12-01T10:00|60|60|250|170|180|90|1\nE|5|112|2026-12-02T10:00|70|70|220|165|175|88|2\nH|6|1|50\n")
        ok = meta[5].get("history_only") and meta[5]["n"] == 2 and len(eff) == 2 and bad == ["segment 6: 0 efforts / 0 s copied, page says 1 / 50 s"]
        check("segments_tool v1.9: history-only (H) lines parsed with the checksum", ok, str(bad))
        data = {"segments": [dict(id=1, name="a", status="attempted", strava_pr=dict(time_s=60), ranks=[dict(rank=3)]),
                             dict(id=2, name="b", status="ridden", strava_pr=dict(time_s=100), ranks=[]),
                             dict(id=3, name="c", status="todo", strava_pr=None, ranks=[dict(rank=None)], private=True)]}
        perf = {"segment_efforts": [dict(segment_id="1", elapsed_time=65), dict(segment_id="2", elapsed_time=120), dict(segment_id="1", elapsed_time=58),
                                    dict(segment_id="3", elapsed_time=40), dict(segment_id="9", elapsed_time=10)]}
        pl = st.ride_refresh_plan(perf, data)
        check("segments_tool v1.9: ride_refresh_plan: listed segments only, pages for a new PR or a missing rank, none for private ones",
              pl["history"] == [1, 2, 3] and pl["page"] == [1, 2], str(pl))
        g = st.doc_groups({"segments": [dict(id=1, sport="vride", place="x"), dict(id=2, sport="run"), dict(id=3, place="Brühl")],
                           "docs": {"split": {"Brühl": "bruehl"}, "indoor": "indoor"}})
        check("segments_tool v1.9: MyWhoosh segments go to the indoor file", g == {"indoor": [1], "run": [2], "bruehl": [3]}, str(g))
    guarded(segments_v19)

    def ramp_26_12_10():                                                  # cp.ramp_report (v1.20, 10 Dec)
        f, g = find("26_12_10_garmin.fit"), find("26_12_10_kickr.fit")
        if not f: return skip("ramp report", "tests/26_12_10_garmin.fit missing")
        r = cp.ramp_report(f, other=g, show=False)
        rat = [x.get("ratio") for x in r["steps"] if x["target"] >= 240]
        check("ramp 10 Dec: 11 full steps, MAP 299.4 W (Stages, s 10-60 of the 300 W step), best minute 296.7 W, HR max 194",
              r["n_steps"] == 11 and abs(r["map"] - 299.4) < 0.5 and abs(r["best60"] - 296.7) < 0.3 and r["hr_max"] == 194, "%.1f / %.1f" % (r["map"], r["best60"]))
        check("ramp 10 Dec: HR recovery about 42 bpm; W'bal at the end within 1 kJ of 0 (CFG CP 205 / W' 16 kJ since 20 Dec: a maximal ramp ends empty; CP 198 / 20.4 kJ left 1.5-2.5 kJ); KICKR = Stages within 1% at 240-300 W",
              r["hrr"] and 40 < r["hrr"]["drop"] < 45 and abs(r["wbal_end"]) < 1000 and (not g or all(abs(x - 1) < 0.01 for x in rat)),
              "%.1f / %.0f / %s" % (r["hrr"]["drop"] if r["hrr"] else -1, r["wbal_end"], rat))
    guarded(ramp_26_12_10)

    def tempo_26_12_13():                                                 # cp.tempo_report (v1.21, 14 Dec)
        f, g = find("26_12_13_garmin.fit"), find("26_12_13_kickr.fit")
        if not f or not g: return skip("tempo report", "tests/26_12_13_garmin.fit / _kickr.fit missing")
        r = cp.tempo_report(f, other=g, show=False)
        b = r[0] if len(r) == 1 else None
        check("tempo 13 Dec: one ERG block of about 59.5 min at Stages 144.3 W (KICKR 149.6 W, ratio 1.036), the Z2 blocks below 70% FTP left out",
              b is not None and abs(b["minutes"] - 59.5) < 0.5 and abs(b["stages_w"] - 144.3) < 0.4 and abs(b["ratio"] - 1.036) < 0.004,
              str([(round(x["minutes"], 1), round(x["stages_w"], 1)) for x in r]))
        check("tempo 13 Dec: HR flat (drift within +-1.5 bpm), decoupling within +-2% on both meters; a window without the KICKR gives the same block",
              b is not None and abs(b["drift_bpm"]) < 1.5 and abs(b["dec_stages"]) < 2 and abs(b["dec_kickr"]) < 2
              and abs(cp.tempo_report(f, windows=[(30.5, 90.0)], show=False)[0]["stages_w"] - 144.3) < 0.4,
              "%.1f / %.1f / %.1f" % ((b["drift_bpm"], b["dec_stages"], b["dec_kickr"]) if b else (0, 0, 0)))
    guarded(tempo_26_12_13)

    def helpers_26_12_14():                                               # cp.pmc_project (v1.22) and helpers/ (14 Dec)
        import pandas as pd, importlib.util
        p = pd.read_csv(os.path.join(HERE, "data", "pmc.csv")); last = p.iloc[-1]
        r = cp.pmc_project([("d1", 0), ("d2", 100)], pmc_csv=os.path.join(HERE, "data", "pmc.csv"), show=False)
        c1 = last.ctl - last.ctl / 42.0; a1 = last.atl - last.atl / 7.0
        check("pmc_project: TSB of the first planned day = CTL - ATL of the last pmc.csv day; the next day uses the updated values",
              abs(r[0][4] - round(last.ctl - last.atl, 1)) < 0.06 and abs(r[1][4] - round(c1 - a1, 1)) < 0.06, str(r))
        spec = importlib.util.spec_from_file_location("rank_list", os.path.join(HERE, "helpers", "rank_list.py"))
        rl = importlib.util.module_from_spec(spec); spec.loader.exec_module(rl)
        g = rl.parse_reply("173 / 4212\n1 (tied) / 473\n\n- / 633\n2. 45 / 1,551\n")
        check("rank_list.parse_reply: ranks, ties, no effort, numbered lines, thousands separators, groups split at empty lines",
              g == [[(173, False, 4212), (1, True, 473)], [(None, False, 633), (45, False, 1551)]], str(g))
    guarded(helpers_26_12_14)

    def course_sim_26_12_18():                                            # course_sim.py v1 (18 Dec): wind physics, calibration, simulation
        import course_sim as cs, glob, zipfile, gzip, tempfile
        h = cs.head_component([0, 180, 90], 0, 10.0)
        check("course_sim: headwind component +10 riding into the wind, -10 with it, 0 across; air density 1.25-1.29 at 9.5 C / 1032 hPa",
              abs(h[0] - 10) < 1e-9 and abs(h[1] + 10) < 1e-9 and abs(h[2]) < 1e-9 and 1.25 < cs.air_density(9.5, 1032, 100) < 1.29, str(h))
        obs = [dict(ts=0, wind=10.0, wdir=350.0, temp=8.0), dict(ts=3600, wind=10.0, wdir=10.0, temp=8.0)]
        W, D = cs.wind_at(obs, [1800])
        check("course_sim.wind_at: interpolates winds as vectors (350 and 10 deg -> about 0 deg, not 180)", D[0] < 1 or D[0] > 359, "%.1f / %.1f" % (W[0], D[0]))
        n = 2000; la = 50.80 - np.arange(n) * 10 / 111320.0; lo = np.full(n, 6.70)
        route = cs.route_from_points(la, lo, np.zeros(n))
        r = cs.simulate(route, [(600, 200.0)], 0.5, 0, None, 0.55, 0.44, 0.005)
        v_ref = cp.speed_from_power(200.0, 0.0, 0.0, cda=0.44, crr=0.005, rho=1.25)
        check("course_sim.simulate: flat, calm, 200 W, CdA 0.44: steady speed equals cp.speed_from_power (within 0.3 km/h); 10 m resampling keeps the length",
              abs(r[0]["v_end"] - v_ref) < 0.3 and 0 <= float(np.sum(cs.hav(la[:-1], lo[:-1], la[1:], lo[1:]))) - route["s"][-1] < 10.01,
              "%.2f vs %.2f km/h" % (r[0]["v_end"], v_ref))
        wind = lambda t: (20.0, 180.0, 8.0)                                # 20 km/h from the south; the test route runs south
        a = cs.simulate(route, [(600, 200.0)], 0.5, 0, wind, 0.55, 0.44)[0]; b = cs.simulate(route, [(600, 200.0)], 0.5, 0, wind, 0.0, 0.44)[0]
        check("course_sim.simulate: a headwind slows the rider (k 0.55: 11 km/h at the rider), k 0 ignores it", a["kmh"] < b["kmh"] - 3 and abs(a["head"] - 11.0) < 0.2,
              "%.1f vs %.1f km/h, head %.1f" % (a["kmh"], b["kmh"], a["head"]))
        ex = sorted(glob.glob(os.path.join(HERE, "exports", "strava_export_*.zip")), key=cp.date_key)
        if ex and os.path.exists(cs.OBS_CSV):
            z = zipfile.ZipFile(ex[-1]); tmp = os.path.join(tempfile.mkdtemp(), "nov01.fit")
            open(tmp, "wb").write(gzip.decompress(z.read("activities/21983729526.fit.gz")))
            import datetime as _dt
            t0 = _dt.datetime(2026, 11, 1, 13, 50, 46, tzinfo=_dt.timezone.utc).timestamp()
            act, mod, _ = cs.replay(tmp, t0, t0 + 1196, k=0.55, cda=0.354, crr=0.005)
            check("course_sim.replay: the 1 Nov 20 min (182.8 W, near calm) at CdA 0.354 covers the measured 10.0 km within 1% (DWD obs from the cache)",
                  abs(act - 10.0) < 0.05 and abs(mod - act) / act < 0.01, "%.2f vs %.2f km" % (mod, act))
        else:
            skip("course_sim.replay 1 Nov", "no export or no data/wind_obs.csv")
        f4 = cs.route_file("4dp v4.gpx")                                   # 20 Dec: bare names from the newest routes zip
        if f4:
            r4 = cs.load_route("4dp v4.gpx"); i = int(np.searchsorted(r4["s"], 20810))
            check("course_sim.route_file / load_route: '4dp v4.gpx' from the newest routes zip, 62.0 km; the Vinger Weg turn at km 20.81 heads south",
                  abs(r4["s"][-1] / 1000 - 61.98) < 0.1 and r4["name"] == "4dp v4.gpx" and 160 < r4["hd"][i + 5] < 185 and cs.route_file("no such route.gpx") is None,
                  "%.2f km, heading %.0f after the turn" % (r4["s"][-1] / 1000, r4["hd"][i + 5]))
        else:
            skip("course_sim.route_file", "4dp v4.gpx not in exports/all_routes_*.zip")
    guarded(course_sim_26_12_18)

    def tools_26_12_18():                                                # cp v1.23 (hr_bump_scan, edge_settings), run_pacing, weather_backfill (18 Dec)
        import importlib.util, pandas as pd
        x = cp.run_1hz(os.path.join(HERE, "tests", "26_12_18.fit")); b = cp.hr_bump_scan(x["H"], x["V"])
        y = cp.run_1hz(os.path.join(HERE, "tests", "26_12_11.fit"))
        check("hr_bump_scan: the 18 Dec run has one bump, min 21.5-22.6, peak 173 (session_context hr_bad 21.4-22.6); the 11 Dec run none",
              len(b) == 1 and abs(b[0][0] - 21.5) <= 0.2 and abs(b[0][1] - 22.6) <= 0.2 and b[0][2] == 173 and cp.hr_bump_scan(y["H"], y["V"]) == [], str(b))
        s16, bad16 = cp.edge_settings(os.path.join(HERE, "tests", "26_12_16_garmin.fit"))
        s17, bad17 = cp.edge_settings(os.path.join(HERE, "tests", "26_12_17_garmin.fit"))
        check("edge_settings: 16 Dec as expected (custom zones, max 195, FTP 185, 56 kg); 17 Dec flags the flip (percent_max_hr, max 193)",
              bad16 == [] and s16["hr_mode"] == "custom" and len(bad17) == 2 and s17["max_hr"] == 193, str(bad17))
        spec = importlib.util.spec_from_file_location("run_pacing", os.path.join(HERE, "helpers", "run_pacing.py"))
        rp = importlib.util.module_from_spec(spec); spec.loader.exec_module(rp)
        vd, rows = rp.predict(5000, 23 * 60 + 30); r10 = [r for r in rows if r[0] == 10000][0]
        cr, kms = rp.track_splits(5000, rp.t2s("22:15")); c15, _ = rp.track_splits(1500, rp.t2s("5:50"))
        cn, kn = rp.track_splits(5000, rp.t2s("22:15"), ["4:38", "4:32", "4:28", "4:24", "4:13"])
        check("run_pacing: 23:30 5K = VDOT 41.2, 10K 48:45 (VDOT) / 49:00 (Riegel 1.06); 5000 m in 22:15 = 1:46.8 laps from the 200 m mark; "
              "1500 m in 5:50 = 1:10 to the first line, then 1:33.3; the km profile keeps 22:15 and its km splits",
              abs(vd - 41.2) < 0.05 and abs(r10[1] - 2925) < 3 and abs(r10[2] - 2940) < 3 and cr[0][0] == 200 and abs(cr[1][2] - 106.8) < 0.05
              and len(cr) == 13 and abs(c15[0][1] - 70.0) < 0.05 and abs(c15[1][2] - 93.33) < 0.05 and abs(cn[-1][1] - 1335) < 1e-6
              and abs(kn[0][1] - 278) < 1e-6 and abs(kn[1][1] - 550) < 1e-6, "%.2f %s" % (vd, [round(v) for v in r10[1:3]]))
        bm = rp.benchmark17("8:55", 7, "4:40", 300)
        check("run_pacing.benchmark17: the first 24 Dec reading rules (A RPE 7 -> 22:15 course; B +300 m -> 1500 m about 5:50) and a VDOT reading",
              "22:15" in bm["rule_5000"] and "5:50" in bm["rule_1500"] and abs(bm["pred_1500_from_b"] - 350) < 5, "%.1f s" % bm["pred_1500_from_b"])
        w = pd.read_csv(os.path.join(HERE, "data", "weather_cache.csv"), dtype={"id": str})
        c = pd.read_csv(os.path.join(HERE, "data", "session_context.csv"), dtype=str, keep_default_na=False)
        miss = c[c.kind.isin(["ride", "run"]) & ~c.id.isin(w.id)]
        check("weather_cache: every outdoor ride and run has a weather row (helpers/weather_backfill.py fills gaps; the HCI needs the temperature)",
              len(miss) == 0, ", ".join(miss.date + " " + miss.id))
    guarded(tools_26_12_18)

    def verdict_week_26_12_18():                                         # weather_tool.verdict, plans/week_summary.py (18 Dec)
        import importlib.util, weather_tool as wt
        hrs = range(11, 17)
        dry = {s: {"2026-12-20 %02d" % h: dict(rain=0.0, gust=g) for h in hrs} for s, g in (("a", 24), ("b", 30), ("c", 26))}
        one_wet = {k: dict(v) for k, v in dry.items()}; one_wet["c"] = {"2026-12-20 %02d" % h: dict(rain=0.2 if h == 13 else 0.0, gust=26) for h in hrs}
        two_wet = dict(one_wet); two_wet["b"] = {"2026-12-20 %02d" % h: dict(rain=0.4, gust=30) for h in hrs}
        gusty = {s: {"2026-12-20 %02d" % h: dict(rain=0.0, gust=g) for h in hrs} for s, g in (("a", 36), ("b", 38), ("c", 44))}
        v = [wt.verdict(x, "2026-12-20", hrs)[0].split()[0] for x in (dry, one_wet, two_wet, gusty)]
        yr6 = {"yr": {"2026-12-20 12": dict(rain=0.9, rain6=True, gust=None)}}
        check("weather_tool.verdict: dry -> outdoors, rain in one source still outdoors, two wet sources -> indoors, median gust 38 -> borderline; "
              "yr.no 6-h sums spread (0.9 mm/6 h = 0.15 mm/h, dry)", v == ["outdoors", "outdoors", "indoors", "borderline"]
              and wt.verdict(yr6, "2026-12-20", hrs)[0].startswith("outdoors"), str(v))
        spec = importlib.util.spec_from_file_location("week_summary", os.path.join(HERE, "plans", "week_summary.py"))
        ws = importlib.util.module_from_spec(spec); spec.loader.exec_module(ws)
        d = ws.summary([5]).iloc[0]
        check("week_summary: plan week 5 (7-13 Dec) = 4 rides, 1 run of 7.8 km, 417-418 TSS; the plan's week total text is read from make_plan.py",
              d.rides == 4 and d.runs == 1 and abs(d.run_km - 7.8) < 0.1 and 416 <= d.tss <= 419 and "418 TSS" in d.planned, "%d / %d / %.0f" % (d.rides, d.runs, d.tss))
    guarded(verdict_week_26_12_18)

    def fourdp_26_12_20():                                               # the 20 Dec 4DP, FTP 190 from 21 Dec, CP 205 / W' 16 kJ, segment privacy (20 Dec)
        import segments_tool as st
        f = os.path.join(HERE, "tests", "26_12_20_garmin.fit")
        if os.path.exists(f):
            r = cp.fourdp_report(f, show=False); b = r["blocks"]
            check("fourdp_report 20 Dec: sprints 717 / 683 W, 5 min 256.0 W, 20 min 218.5 W, 1 min 359 W (Stages; 1 Nov 686 / 230.8 / 183.9 / 312)",
                  abs(max(s["best5s_w"] for s in r["sprints"]) - 717) < 1.5 and abs(b["5min"]["avg_w"] - 256.0) < 0.6 and abs(b["20min"]["avg_w"] - 218.5) < 0.6
                  and abs(b["1min"]["avg_w"] - 359) < 1.5, "%.0f / %.1f / %.1f / %.0f" % (max(s["best5s_w"] for s in r["sprints"]), b["5min"]["avg_w"], b["20min"]["avg_w"], b["1min"]["avg_w"]))
            a, ex, tl = cp.load_activity(f); P = np.nan_to_num(np.asarray(tl["P"], float))
            wn = cp.wprime_needed(P, 190)
            check("wprime_needed at FTP 190: the 20 Dec 4DP needs about 18.5 kJ in the integral model (intervals.icu W' 18500 = CFG wprime_icu)",
                  abs(wn["integral"] - 18500) < 400 and cp.CFG["wprime_icu"] == 18500, "%.0f J" % wn["integral"])
        else:
            skip("20 Dec 4DP checks", "tests/26_12_20_garmin.fit missing")
        p5, p10, p20 = (float(cp.pd_predict(t)) for t in (300, 600, 1200))
        check("CFG CP 205 / W' 16 kJ: 5 / 10 / 20 min within 1.5% of 256 (4DP), 232.3 (26 Nov), 218.5 W (4DP); FTP 190 from 21 Dec (ftp_for)",
              abs(p5 / 256 - 1) < 0.015 and abs(p10 / 232.3 - 1) < 0.015 and abs(p20 / 218.5 - 1) < 0.015 and cp.ftp_for("2026-12-20") == 185
              and cp.ftp_for("2026-12-21") == 190 and cp.ftp_for("2026-11-30") == 175 and cp.CFG["ftp"] == 190, "%.0f / %.0f / %.0f W" % (p5, p10, p20))
        m, e, bad = st.parse_strava_lines("M|1|Ride|1|x|Brühl|1|0|0|0|0|0||100|50|10|50|0||0|0\nM|2|Ride|1|y|Brühl|1|0|0|0|0|0||3|1|||0||0|0")
        check("parse_strava_lines: a line flagged private but with 50 athletes is public, one with 1 athlete stays private (strava_browser.js v5)",
              m[1]["private"] is False and m[2]["private"] is True and not bad, str((m[1]["private"], m[2]["private"], bad)))
    guarded(fourdp_26_12_20)

    def block_26_12_21():                                                # the running block schedule, the benchmark, unique segment names (21 Dec)
        import segments_tool as st, re, subprocess
        mp = os.path.join(HERE, "plans", "make_plan.py")
        if not os.path.exists(mp): return skip("running block 21 Dec", "plans/make_plan.py missing")
        out = os.path.join(HERE, "plans", "running_block_schedule.md")
        subprocess.run([sys.executable, mp], check=True, capture_output=True, cwd=os.path.join(HERE, "plans"))
        t = open(out, encoding="utf-8").read()
        rows = [l for l in t.split("\n") if re.match(r"\| \d{1,2} (Dec|Jan) \|", l)]
        ok = (len(rows) == 29 and rows[0].startswith("| 21 Dec | Mon") and rows[-1].startswith("| 18 Jan | Mon") and "## Week 7 (21 Dec - 27 Dec)" in t
              and "planned 1500 m at 3:55-3:58 /km (RPE 8-8.5) and 3000 m at 4:28-4:32 /km; done: 1500 m 5:50" in t and t.count("Tempo run #") == 2
              and "1500 m in about 5:40 (forecast 5:37-5:43" in t and "5000 m in 22:20 (forecast 22:15-22:30)" in t)
        check("running_block_schedule.md: 29 days 21 Dec-18 Jan, the 1500 + 3000 benchmark done (5:50), two tempo runs, 14 Jan forecasts 5:40 / 22:20", ok, "%d day rows" % len(rows))
        data = st.load_segments(os.path.join(HERE, "data", "segments.json")); names = [x["name"] for x in data["segments"]]
        dup = sorted({x for x in names if names.count(x) > 1})
        bad = [x for x in names if re.search(r"(Str\.|strasse|!$|\.\.\.$|[a-z]->|->[A-Za-z])", x) or x != x.strip()]
        check("segment names: unique and in the 21 Dec style (no 'Str.', no trailing '!', spaced arrows)", not dup and not bad, "%d names; dup %s; off-style %s" % (len(names), dup[:3], bad[:3]))
    guarded(block_26_12_21)

    def run_26_12_21():                                                  # the transition run of 21 Dec (Strava-made FIT, separate GPS / HR records)
        f = os.path.join(HERE, "tests", "26_12_21.fit")
        if not os.path.exists(f): return skip("run 21 Dec", "tests/26_12_21.fit missing")
        import numpy as np
        r = cp.run_1hz(f); T, D, V, H = [np.array(r[k], float) for k in "TDVH"]
        v = np.convolve(V, np.ones(3) / 3, "same"); fast = np.where(v > 3.5)[0]
        seg = [x for x in np.split(fast, np.where(np.diff(fast) > 3)[0] + 1) if len(x) >= 4]
        i = seg[0][0]; easy = (T[i] - T[0]) / (D[i] - D[0]) * 1000
        ok = abs(D[-1] - 4002.5) < 1 and abs(T[-1] - T[0] - 1404) < 2 and len(seg) == 3 and abs(easy - 358) < 2 and abs(np.nanmean(H[:i]) - 142.4) < 0.5 and np.nanmax(H) == 177
        check("run 21 Dec: 4.00 km in 23:24, 3 strides, easy part 5:58 /km at HR 142, max 177", ok, "%.1f m, %d strides, easy %.0f s/km, HR %.1f" % (D[-1], len(seg), easy, np.nanmean(H[:i])))
        import segments_tool as st
        k = [x for x in st.load_segments(os.path.join(HERE, "data", "segments.json"))["segments"] if x["id"] == 27604015]
        check("segment 27604015 'Kierberger Straße 36-84': run, 2 efforts, PR 86 s, 105 / 169", len(k) == 1 and k[0]["name"] == "Kierberger Straße 36-84" and k[0].get("sport") == "run"
              and k[0]["strava_pr"]["time_s"] == 86 and k[0]["strava_pr"]["efforts"] == 2 and k[0]["ranks"][-1]["rank"] == 105, str(k[0]["strava_pr"] if k else None)[:80])
    guarded(run_26_12_21)

    def handover_mapping():                                              # the MAPPING steps are numbered 1, 2, ... over the steps present (Pat 22 Dec)
        import tempfile, importlib.util
        spec = importlib.util.spec_from_file_location("handover", os.path.join(HERE, "helpers", "handover.py")); h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
        with tempfile.TemporaryDirectory() as td:
            gh, rp, out = [os.path.join(td, x) for x in ("gh", "repo", "out")]
            for d in (gh, rp): os.makedirs(os.path.join(d, "docs"))
            open(os.path.join(gh, "a.txt"), "w").write("old"); open(os.path.join(gh, "gone.txt"), "w").write("x")
            open(os.path.join(rp, "a.txt"), "w").write("new"); open(os.path.join(rp, "docs", "b.md"), "w").write("b")
            import contextlib, io
            with contextlib.redirect_stdout(io.StringIO()): h.build(rp, gh, out, "t")
            m = [l for l in open(os.path.join(out, "MAPPING_t.txt")).read().split("\n") if l[:1].isdigit()]
        check("handover MAPPING without renames starts at '1. ADD' and numbers on (1. ADD, 2. DELETE)", m == ["1. ADD or REPLACE (flat zip; file -> repo folder):", "2. DELETE:"], str(m))
    guarded(handover_mapping)

    def tools_26_12_22():                                                # routes_tool v4 (routes by name, climbs, card) and the rebuilt benchmark reader (22 Dec)
        import routes_tool as rt, importlib.util, segments_tool as st
        if not rt._newest_zip(): return skip("routes_tool v4", "no exports/all_routes_*.zip")
        names = rt.route_list(); f = rt.route_path("4dp v4")
        cl = rt.climbs("4dp v4"); met = [c for c in cl if 47.0 < c["k0"] < 48.0]
        kat = [c for c in rt.climbs("111km") if 100.0 < c["k0"] < 101.0]
        segs = {s["name"]: s for s in st.load_segments(os.path.join(HERE, "data", "segments.json"))["segments"]}
        ok = (len(names) == 41 and f and f.endswith("4dp v4.gpx") and abs(rt.analyse("4dp v4")["km"] - 61.98) < 0.05 and len(met) == 1 and 25 <= met[0]["gain"] <= 33
              and float(segs["Metternich -> K33"]["elev_diff"]) == 31 and len(kat) == 1 and 34 <= kat[0]["gain"] <= 42 and float(segs["Katzenbuckel Weilerswist"]["elev_diff"]) == 37)
        check("routes_tool v4: 41 routes by name from the newest zip; climbs match Strava's segments (Metternich on 4dp v4 +%.0f m vs 31; Katzenbuckel on 111km +%.0f m vs 37)"
              % (met[0]["gain"] if met else -1, kat[0]["gain"] if kat else -1), ok, "%d routes, %d / %d climbs" % (len(names), len(met), len(kat)))
        card = rt.route_card("4dp v4", show=False)
        check("routes_tool v4: the 4dp v4 card lists 40 segments on the route (Metternich Climb forward) and 2:34 h at 120 W", "segments on it (40)" in card and "Metternich Climb" in card and "2:34 h" in card, card.split("\n")[0][:80])
        spec = importlib.util.spec_from_file_location("run_pacing", os.path.join(HERE, "helpers", "run_pacing.py")); rp = importlib.util.module_from_spec(spec); spec.loader.exec_module(rp)
        a = rp.benchmark("5:55", 8, 9, "13:30", 7.5); b = rp.benchmark("5:56", 9, 2, None, 9, 1.8); c = rp.benchmark("5:54", 8.5, 6, "13:30", 8)
        ok = ("5:40-5:45" in a["rule_1500"] and "22:00-22:15" in a["rule_5000"] and a["opening_10k"] == "4:52-4:56 /km" and abs(a["p1_allout"] - 346) < 0.5
              and "5:52-5:58" in b["rule_1500"] and "22:45" in b["rule_5000"] and b["opening_10k"] == "5:02-5:06 /km"
              and "5:46-5:50" in c["rule_1500"] and "22:20-22:35" in c["rule_5000"] and c["opening_10k"] == "4:52-4:56 /km")
        check("run_pacing.benchmark (21 Dec protocol): the reading tables of the schedule (1500 m bands, 5000 m bands, the 10K opening)", ok, str(a["rule_1500"]))
    guarded(tools_26_12_22)

    def tidy_data():                                                     # no one-off files in data/: every file there is read by a script (Pat 22 Dec)
        import glob
        code = ""
        for f in glob.glob(os.path.join(HERE, "*.py")) + glob.glob(os.path.join(HERE, "helpers", "*.py")) + glob.glob(os.path.join(HERE, "helpers", "*.js")) \
                + glob.glob(os.path.join(HERE, "plans", "*.py")) + glob.glob(os.path.join(HERE, "*.js")):
            if os.path.basename(f) != "selfcheck.py": code += open(f, encoding="utf-8", errors="ignore").read()
        files = sorted(os.listdir(os.path.join(HERE, "data"))); lone = [f for f in files if f not in code]
        check("data/: every file is read by a script (no one-off files; %d files)" % len(files), not lone, "not referenced: %s" % lone)
    guarded(tidy_data)

    def digest_text():                                                   # the digest's FTP line comes from cp_lib, not hand-kept numbers (22 Dec)
        import digest_tool as dt
        ftp, easy = dt.ftp_history_text()
        check("digest_tool: FTP history text from cp_lib (load FTP and easy caps by period)",
              ftp == "Aug-Oct 170 W, Nov 175 W, 1-20 Dec 185 W, from 21 Dec 190 W" and easy == "Aug-Oct 131 W, Nov 135 W, 1-20 Dec 142 W, from 21 Dec 146 W",
              "%s | %s" % (ftp, easy))
    guarded(digest_text)

    def bench_26_12_24():                                                # the benchmark of 24 Dec (1500 m + 3000 m on the 900 m loop) and the easy run of 23 Dec
        f = os.path.join(HERE, "tests", "26_12_24.fit"); g = os.path.join(HERE, "tests", "26_12_23.fit")
        if not (os.path.exists(f) and os.path.exists(g)): return skip("benchmark 24 Dec", "tests/26_12_24.fit or 26_12_23.fit missing")
        import numpy as np
        r = cp.run_1hz(f); T, D, H = [np.array(r[k], float) for k in "TDH"]
        def at(d, i0): return int(np.argmax(D >= D[i0] + d))
        i1 = int(np.argmin(np.abs(T - (T[0] + 524)))); i2 = int(np.argmin(np.abs(T - (T[0] + 1606))))
        t15 = T[at(1500, i1)] - T[i1]; t30 = T[at(3000, i2)] - T[i2]; k1 = T[at(1000, i2)] - T[i2]; k3 = t30 - (T[at(2000, i2)] - T[i2])
        check("benchmark 24 Dec: 1500 m 5:50 and 3000 m 13:25 by the distance field (km 4:37 / 4:15 first / last), HR max 194",
              abs(t15 - 350) <= 1 and abs(t30 - 805) <= 1 and abs(k1 - 277) <= 1 and abs(k3 - 255) <= 1 and np.nanmax(H) == 194,
              "1500 %.0f s, 3000 %.0f s, km1 %.0f, km3 %.0f, HR max %.0f" % (t15, t30, k1, k3, np.nanmax(H)))
        e = cp.run_1hz(g); De = np.array(e["D"], float); Te = np.array(e["T"], float); j = int(np.argmin(np.abs(Te - (Te[0] + 1180))))
        check("easy run 23 Dec: 3.52 km to the strides at 5:35 /km, 5.51 km in all", abs(De[j] - 3522) < 15 and abs((Te[j] - Te[0]) / De[j] * 1000 - 335) < 2 and abs(De[-1] - 5505) < 2,
              "%.0f m at %.0f s/km, %.0f m" % (De[j], (Te[j] - Te[0]) / De[j] * 1000, De[-1]))
        import importlib.util
        spec = importlib.util.spec_from_file_location("run_pacing", os.path.join(HERE, "helpers", "run_pacing.py")); rp = importlib.util.module_from_spec(spec); spec.loader.exec_module(rp)
        b = rp.benchmark("5:50", 9, 10, "13:25", 8)
        check("run_pacing.benchmark: 24 Dec read from the time (all-out now 5:41-5:44, 14 Jan 5:37-5:43), 5000 m 22:20-22:35, 10K opening 4:52-4:56",
              "5:41-5:44" in b["rule_1500"] and "5:37-5:43" in b["rule_1500"] and "22:20-22:35" in b["rule_5000"] and b["opening_10k"] == "4:52-4:56 /km", b["rule_1500"][-60:])
    guarded(bench_26_12_24)

    def seg_26_12_25():                                                  # the private run segment on U10 (25 Dec), the running ability curve of 24 Dec, the run threshold 78%
        import segments_tool as st, pandas as pd
        data = st.load_segments(os.path.join(HERE, "data", "segments.json"))
        s = [x for x in data["segments"] if x["id"] == 42674909]
        thr = data["tracking_run"]["min_cap_frac"]
        E = pd.read_csv(os.path.join(HERE, "data", "strava_efforts.csv")); E = E[E.id.isin([42674909, 42622386])]
        trk = lambda sid, km: int(sum(km * 1000 / t >= thr * st.capability_run(data, t) for t in E[E.id == sid].elapsed))
        n_short, n_main = trk(42674909, 0.84), trk(42622386, 1.27)
        txt = open(os.path.join(HERE, "docs", "segments_run.md"), encoding="utf-8").read()
        ok = (len(s) == 1 and s[0]["name"] == "Schlosspark short loop" and s[0].get("sport") == "run" and s[0].get("private") and s[0]["status"] == "attempted"
              and s[0]["strava_pr"]["time_s"] == 192 and s[0]["strava_pr"]["efforts"] == 7 and int(E[E.id == 42674909].elapsed.sum()) == 2141
              and thr == 0.78 and [378, 4.258] in data["capability_run"]["points"] and n_short == 4 and n_main == 5 and "(78% of his running ability)" in txt)
        check("segment 42674909 'Schlosspark short loop': private run, 7 efforts (sum 2141 s), PR 192 s; run threshold 78% on the 24 Dec curve: 4 tracked there, 5 on the main loop",
              ok, "short %d, main %d, thr %s" % (n_short, n_main, thr))
    guarded(seg_26_12_25)

    n = {k: sum(1 for x in RES if x[0] == k) for k in ("PASS", "FAIL", "SKIP")}
    print("\nSUMMARY: %(PASS)d passed, %(FAIL)d failed, %(SKIP)d skipped" % n)
    return 1 if n["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
