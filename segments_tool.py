"""segments_tool.py - Strava segments: reference geometry, effort archive and PR fingerprinting (v2.1, 2026-12-25: the run tracking threshold read from segments.json in the run file text; v2.0, 2026-12-20: a line with more than one athlete is public whatever its private flag; v1.9, 2026-12-10).

Strava's connector has no segment tool and the bulk export has no segment efforts, so this rebuilds them from the ride files:
  1. segments.json holds each segment's metadata (Pat's Strava values) and a 25-point reference line along its course. The line was taken from
     the ride in which the PR was set, found by its fingerprint (elapsed time, distance, avg power, cadence, HR avg/max).
  2. find_efforts() scans every ride for passes: a start crossing (within 40 m), the next end crossing 0.8-1.3 x the length later, the course
     within 40 m of every reference point, in the right order (out-and-back passes are rejected). Validated against Strava's own efforts on
     27 Sep: time within 0-3 s, power within about 1 W, HR within 0.2 bpm.
  3. build_archive() -> one row per effort; only real efforts are tracked (track_flags, v1.5 [Pat 22 Nov]: elapsed-based power >= 80% of the
     PR power AND >= 70% of his ability at that duration (segments.json 'capability', his best power curve) AND >= 90% of FTP; efforts without
     power by time against the fastest tracked powered effort; segments marked 'track': false are counted only); archive_md() lists at most
     'max_listed' tracked efforts per segment (the fastest plus the 'keep_worst' slowest of them);
     HR is checked for strap artefacts (hr_flag) and blanked for rides Pat marked unusable (segments.json 'hr_unusable');
     archive_md() -> markdown tables for the segments.md Project doc. Thresholds live in segments.json ('tracking', 'hr_check').

Conventions: power and cadence are averaged over the recorded samples; this equals Strava's segment values when the effort has no
auto-paused stop. Garmin auto-pause drops records while stopped (`stopped_s` shows standing time inside the effort); Strava then counts
the stop as 0 W, i.e. its segment power equals the elapsed-based `w_el` (31 Oct Long and windy road, 67 s stop: Strava 147 W, w 157 W,
w_el 148 W), and the stop flag shows w_el. Time is elapsed. Power is on the Stages scale (left-only meter).
Usage:
    python3 segments_tool.py                       # newest exports/strava_export_*.zip + tests/*.fit -> data/segments_archive.csv and the
                                                   # segment docs: docs/segments_<town>.md (generated) + the auto blocks of docs/segments.md
    st.on_route('route.gpx')                       # v1.5: tracked segments along a planned route, with direction
    import segments_tool as st; acts = st.load_rides(); st.fingerprint(acts, km=1.56, time_s=221, w=248, cad=88, hr=183, hrmax=189)
New segment: take its PR values from Strava, run fingerprint(), check the best candidate (score near 0-3, distance and climb plausible),
then add_segment() and save_segments(). Segments without power/HR on the PR ride need `dalt` and a check of the effort count.
v1.6 (28 Nov): Strava's segment power AND cadence are elapsed-based (auto-paused seconds count as 0): with a stop inside the effort,
fingerprint() (recorded samples) misses it; restrict the search to the PR-date ride and compare w_el / cad_el (L264 Full run to Kreisel:
65 s stop, 144.9 W / 72.9 rpm vs Strava 144 / 73; Up to Hürthpark: 21 s stop, 124.9 / 53.1 vs 125 / 53). Always validate a candidate
with find_efforts(): its pass count must equal Strava's effort count and the fastest pass the PR time.
Segment fields (v1.6): status 'attempted' | 'ridden' (efforts exist, none a real effort: counted, not tracked [Pat 28 Nov]) | 'todo';
'far': true for to-do segments more than about 30 km from home (own table); 'ranks': [{asof, rank, tied, athletes}] = Pat's Strava
leaderboard placement of his best effort (rank None = not attempted), newest last; 'exclude_keys': ride keys whose pass Strava does not
count (GPS), so the found count stays equal to Strava's. rank_cells() / todo_md() / ridden_md() write the tables for segments.md.
v1.7 (9 Dec): segments.json / segments_archive.csv in data/; the docs split by town [Pat 9 Dec]: write_docs() writes one generated file per
town in segments.json 'docs' -> 'split' (Brühl, Hürth, Bornheim) and one for all other towns ('other'), each with the attempted, ridden and
to-do tables and the effort archive of its segments; docs/segments.md keeps the hand-written parts (how to read, observations, updating)
and gets only its <!-- auto:... --> blocks replaced (status line, the file list with counts, the ability curve).
v1.8 (9 Dec): Strava sync (see the STRAVA SYNC section): Strava's effort lists are the archive; new fields 'sport' (ride / run),
'private', 'strava_name', 'added', 'local_legend' {asof, efforts_90d}, strava_pr 'activity' (linked under the ID), 'physics': false =
no physics estimate for rides without a power meter on this segment (MTB lap); run segments are tracked at a share of his running
ability ('tracking_run' min_cap_frac: 85% from 9 Dec, 78% from 25 Dec; 'capability_run'). Physics estimates (August rides) are scaled by his measured efforts on the same segment,
kept between his faster and slower measured ones, flagged, and count by time like before plus >= 70% of his ability.
v1.9 (10 Dec) [Pat: refresh right after each ride, only the segments ridden]: ride_refresh_plan(connector result) -> the segment IDs for
strava_browser.js's history-only mode (H lines; one request each) and the few pages to read (new PR or no rank yet); merge_strava()
merges a batch into the stored snapshot; sync_segments() takes H lines (efforts and PR only). MyWhoosh segments (sport 'vride') go to
docs/segments_indoor.md (placeholder until Pat names some; Strava W of virtual rides = the KICKR).
"""
import os, io, re, gzip, glob, json, zipfile
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
TZ = "Europe/Berlin"
SC = 180 / 2 ** 31
SEG_JSON = os.path.join(HERE, "data", "segments.json")          # v1.7 (9 Dec): segments.json and segments_archive.csv live in data/
RIDER_KG = 56.0          # Pat 12 Nov, measured (60 kg until v1.3 was never weighed); only the W/kg column depends on it


def hav(a, b, c, d):
    """Haversine distance in metres (arrays allowed)."""
    R = 6371000.0; a, b, c, d = map(np.radians, (a, b, c, d))
    return 2 * R * np.arcsin(np.sqrt(np.sin((c - a) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((d - b) / 2) ** 2))


# ----------------------------------------------------------------------------- LOADING
def _from_fit_bytes(raw):
    from fitparse import FitFile
    rows = []
    for m in FitFile(io.BytesIO(raw)).get_messages("record"):
        v = m.get_values()
        rows.append((v.get("timestamp"), v.get("position_lat"), v.get("position_long"), v.get("distance"),
                     v.get("enhanced_altitude", v.get("altitude")), v.get("power"), v.get("heart_rate"), v.get("cadence")))
    sess = list(FitFile(io.BytesIO(raw)).get_messages("session"))
    sport = [m.get_value("sport") for m in sess]; sub = [m.get_value("sub_sport") for m in sess]
    df = pd.DataFrame(rows, columns=["ts", "lat", "lon", "dist", "alt", "p", "hr", "cad"])
    df = df[df.ts.notna()]
    t = (pd.to_datetime(df.ts, utc=True) - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds().values
    f = lambda c: pd.to_numeric(df[c], errors="coerce").astype(float).values
    return dict(t=t, lat=f("lat") * SC, lon=f("lon") * SC, dist=f("dist"), alt=f("alt"), p=f("p"), hr=f("hr"), cad=f("cad"), sport=str(sport[0] if sport else ""), sub_sport=str(sub[0] if sub else ""))


def _from_gpx_text(txt):
    pts = re.findall(r'<trkpt lat="([^"]+)" lon="([^"]+)">(.*?)</trkpt>', txt, re.S)
    def g(pat, body):
        m = re.search(pat, body); return float(m.group(1)) if m else np.nan
    la = np.array([float(a) for a, _, _ in pts]); lo = np.array([float(b) for _, b, _ in pts])
    t = np.array([pd.Timestamp(re.search(r"<time>([^<]+)</time>", body).group(1)).timestamp() for _, _, body in pts])
    d = np.r_[0, np.cumsum(hav(la[:-1], lo[:-1], la[1:], lo[1:]))] if len(la) > 1 else np.zeros(len(la))
    return dict(t=t, lat=la, lon=lo, dist=d, alt=np.array([g(r"<ele>([^<]+)</ele>", b) for _, _, b in pts]),
                p=np.array([g(r"<power>([^<]+)<", b) for _, _, b in pts]), hr=np.array([g(r"hr>([^<]+)<", b) for _, _, b in pts]),
                cad=np.array([g(r"cad>([^<]+)<", b) for _, _, b in pts]))


def _newest_export():
    """v1.7: the newest exports/strava_export_<yy_mm_dd>.zip (cp_lib.newest_file; also the repo root and data/, old dd_mm names)."""
    import cp_lib as cp
    return cp.newest_file("strava_export_*.zip", root=HERE)


def load_rides(export_zip=None, extra=None, cache_dir=None, show=True):
    """Outdoor rides from the Strava export zip (Ride / E-Bike Ride; virtual rides skipped) plus extra FIT files (default tests/*.fit
    that are rides). Returns {key: dict(t, lat, lon, dist, alt, p, hr, cad, name)}; key = Strava activity id or the file name.
    Duplicates (same start within 2 min) are dropped, keeping the export copy. cache_dir: optional folder for .npz caches."""
    export_zip = export_zip or _newest_export(); acts = {}
    if export_zip:
        with zipfile.ZipFile(export_zip) as z:
            csv = pd.read_csv(z.open([n for n in z.namelist() if n.endswith("activities.csv")][0]))
            for _, r in csv.iterrows():
                if str(r["Activity Type"]) not in ("Ride", "E-Bike Ride") or not isinstance(r["Filename"], str): continue
                key = str(r["Activity ID"]); cp = os.path.join(cache_dir, key + ".npz") if cache_dir else None
                if cp and os.path.exists(cp): acts[key] = dict(np.load(cp)); continue
                raw = z.read(r["Filename"]); fn = r["Filename"]
                if fn.endswith(".gz"): raw = gzip.decompress(raw); fn = fn[:-3]
                if fn.endswith(".fit"): a = _from_fit_bytes(raw)
                elif fn.endswith(".gpx"): a = _from_gpx_text(raw.decode("utf-8", "ignore"))
                else: continue
                if not np.isfinite(a["lat"]).any(): continue
                acts[key] = a
                if cp: os.makedirs(cache_dir, exist_ok=True); np.savez(cp, **a)
    for f in (extra if extra is not None else sorted(glob.glob(os.path.join(HERE, "tests", "*.fit")))):
        try: a = _from_fit_bytes(open(f, "rb").read())
        except Exception: continue
        if a.get("sport") not in ("cycling", "e_biking") or a.get("sub_sport") in ("virtual_activity", "indoor_cycling") \
                or not np.isfinite(a["lat"]).any() or np.nanmax(a["dist"]) < 2000: continue   # runs, trainer and virtual (MyWhoosh) files
        if any(abs(b["t"][0] - a["t"][0]) < 120 for b in acts.values()): continue
        acts[os.path.basename(f)] = a
    if show: print("rides loaded: %d (%s)" % (len(acts), os.path.basename(export_zip) if export_zip else "no export"))
    return acts


# ----------------------------------------------------------------------------- SEGMENTS
def load_segments(path=None):
    """segments.json -> dict (meta + list 'segments')."""
    return json.load(open(path or SEG_JSON, encoding="utf-8"))


def save_segments(data, path=None):
    json.dump(data, open(path or SEG_JSON, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def fingerprint(acts, km, time_s, w=None, cad=None, hr=None, hrmax=None, dalt=None, n=5, tol_km=None, show=True):
    """Find the ride window that matches a Strava effort: exact elapsed time, distance within 6%, then score by |W|+|cad|+|HR|+|HRmax|
    (+|dalt| if given, for rides without power). Returns candidates [(score, key, i0, i1, km, w, cad, hr, hrmax, dalt)] best first."""
    tol_km = tol_km or 0.06 * km + 0.03; out = []
    for key, a in acts.items():
        t, d = a["t"], a["dist"]
        if len(t) < 3: continue
        j = np.searchsorted(t, t + time_s); ok = j < len(t); i = np.where(ok)[0]; j = j[ok]
        ex = t[j] - t[i] == time_s; i, j = i[ex], j[ex]
        m = np.abs((d[j] - d[i]) / 1000 - km) < tol_km
        for i0, i1 in zip(i[m], j[m]):
            s = slice(i0, i1 + 1); P, H, C, A = a["p"][s], a["hr"][s], a["cad"][s], a["alt"][s]
            ww = np.nanmean(np.nan_to_num(P)) if np.isfinite(P).any() else np.nan
            hh = np.nanmean(H) if np.isfinite(H).any() else np.nan
            hm = np.nanmax(H) if np.isfinite(H).any() else np.nan
            cc = np.nanmean(C[C > 0]) if (C > 0).any() else np.nan
            da = A[-1] - A[0] if np.isfinite(A[[0, -1]]).all() else np.nan
            sc = abs((d[i1] - d[i0]) / 1000 - km) * 50
            for want, got, pen in ((w, ww, 50), (cad, cc, 20), (hr, hh, 30), (hrmax, hm, 30), (dalt, da, 30)):
                if want is not None: sc += abs(got - want) if np.isfinite(got) else pen
            out.append((round(sc, 1), key, int(i0), int(i1), (d[i1] - d[i0]) / 1000, ww, cc, hh, hm, da))
    out.sort(key=lambda x: x[0]); best = []
    for c in out:
        if any(c[1] == b[1] and abs(c[2] - b[2]) < 60 for b in best): continue
        best.append(c)
        if len(best) == n: break
    if show:
        for c in best:
            print("score %6.1f  %-14s %s  idx %d-%d  %.3f km  W %.1f cad %.1f HR %.1f/%.0f  dAlt %+.1f" % (
                c[0], c[1], _local(acts[c[1]]["t"][c[2]]).strftime("%d.%m.%Y %H:%M"), c[2], c[3], c[4], c[5], c[6], c[7], c[8], c[9]))
    return best


def ref_from(a, i0, i1, n=25):
    """25-point reference line (lat, lon) from samples i0..i1 of ride a, evenly spaced by distance."""
    d = a["dist"][i0:i1 + 1]; tgt = np.linspace(d[0], d[-1], n); k = np.searchsorted(d, tgt).clip(0, len(d) - 1)
    return dict(lat=[round(float(x), 6) for x in a["lat"][i0:i1 + 1][k]], lon=[round(float(x), 6) for x in a["lon"][i0:i1 + 1][k]],
                km=round(float((d[-1] - d[0]) / 1000), 3), src_start_utc=float(a["t"][i0]))


def add_segment(data, a, i0, i1, sid, name, place, km, time_s, method="fingerprint of the PR effort", **meta):
    """Add or replace a segment in `data` with geometry from ride a, samples i0..i1 (from fingerprint())."""
    seg = dict(id=int(sid), name=name, place=place, status="attempted", km=km, strava_pr=dict(time_s=time_s), ref=dict(ref_from(a, i0, i1), method=method))
    seg.update(meta); data["segments"] = [s for s in data["segments"] if s["id"] != int(sid)] + [seg]; return seg


def find_efforts(acts, ref, rad=40.0, trk=40.0):
    """All passes of one segment over all rides (see module docstring). Returns a list of dicts sorted by time."""
    out = []; RL, RO = np.array(ref["lat"]), np.array(ref["lon"]); L = ref["km"] * 1000
    for key, a in acts.items():
        la, lo, t, d = a["lat"], a["lon"], a["t"], a["dist"]; ok = np.isfinite(la)
        if not ok.any(): continue
        ds = np.where(ok, hav(la, lo, RL[0], RO[0]), 1e9); de = np.where(ok, hav(la, lo, RL[-1], RO[-1]), 1e9)
        def passes(dd):
            near = np.where(dd < rad)[0]
            return [g[np.argmin(dd[g])] for g in np.split(near, np.where(np.diff(near) > 5)[0] + 1)] if len(near) else []
        S, used = passes(ds), set()
        for j in passes(de):
            cand = [i for i in S if i < j and 0.8 * L < d[j] - d[i] < 1.3 * L]
            if not cand: continue
            i = max(cand)                                       # latest start crossing before this end, as Strava does
            if i in used: continue
            sla, slo = la[i:j + 1], lo[i:j + 1]
            nn = [int(np.argmin(hav(sla, slo, x, y))) for x, y in zip(RL, RO)]
            dev = max(float(hav(sla[k], slo[k], x, y)) for k, x, y in zip(nn, RL, RO))
            if dev > trk or np.any(np.diff(nn) < -3): continue    # off course, or wrong direction
            used.add(i); s = slice(i, j + 1); P, H, C, A = a["p"][s], a["hr"][s], a["cad"][s], a["alt"][s]
            dt, dd = np.diff(t[s]), np.diff(d[s]); el = float(t[j] - t[i])
            sm = pd.Series(A).rolling(15, center=True, min_periods=1).mean().values
            out.append(dict(key=key, start=_local(t[i]), time_s=el, km=float((d[j] - d[i]) / 1000),
                            w=float(np.nanmean(np.nan_to_num(P))) if np.isfinite(P).any() else np.nan,
                            cad=float(np.nanmean(C[C > 0])) if (C > 0).any() else np.nan,
                            hr=float(np.nanmean(H)) if np.isfinite(H).any() else np.nan,
                            hrmax=float(np.nanmax(H)) if np.isfinite(H).any() else np.nan,
                            dalt=float(A[-1] - A[0]) if np.isfinite(A[[0, -1]]).all() else np.nan,
                            gain=float(np.nansum(np.clip(np.diff(sm), 0, None))),
                            stopped_s=float(el - np.sum(dt[(dd > 0.5) & (dt <= 3)])), i=int(i), j=int(j), maxdev_m=dev,
                            w_el=float(np.nansum(np.nan_to_num(P[1:]) * np.minimum(dt, 2.0)) / el) if np.isfinite(P).any() and el > 0 else np.nan,
                            hr_start=float(np.nanmean(H[:10])) if np.isfinite(H[:10]).any() else np.nan,
                            hr_end=float(np.nanmean(H[-10:])) if np.isfinite(H[-10:]).any() else np.nan,
                            hr_cov=float((np.isfinite(H) & (H > 0)).mean()) if len(H) else 0.0,
                            ride_min=float((t[i] - t[0]) / 60), ride_min_end=float((t[j] - t[0]) / 60)))
    return sorted(out, key=lambda x: x["start"])


def _local(ts):
    return pd.Timestamp(ts, unit="s", tz="UTC").tz_convert(TZ)


# ----------------------------------------------------------------------------- ARCHIVE
DEFAULTS = dict(tracking=dict(min_rel_power=0.80, time_factor_climb=1.25, time_factor_flat=1.08, climb_grade_pct=3.0,
                              min_cap_frac=0.70, min_ftp_frac=0.90, ftp=175.0, max_listed=10, keep_worst=2),
                hr_check=dict(min_w=200.0, min_s=30.0, end_hr=145.0, long_s=120.0, avg_hr_long=140.0, drop_bpm=5.0,
                              mod_w=150.0, mod_s=120.0, mod_end_hr=135.0, min_cov=0.8))


def _cfg(data, k):
    return {**DEFAULTS[k], **(data.get(k) or {})}


def hr_unusable(data, e):
    """Note text if Pat marked the HR of this ride (or a minute range of it) as unusable in segments.json 'hr_unusable', else ''."""
    u = (data.get("hr_unusable") or {}).get(str(e["key"]))
    if not u: return ""
    if isinstance(u, str): return u
    lo, hi = u.get("from_min", 0), u.get("to_min", 1e9)
    return u.get("note", "HR unusable") if e["ride_min_end"] >= lo and e["ride_min"] <= hi else ""


def hr_flag(e, cfg=None):
    """'HR?' when the HR cannot be right for the power (strap artefact). Average HR alone is not enough: HR lags 30-90 s, so genuine
    45-s efforts at 200+ W often average only 128-142 bpm (rising from about 100-125 to 155-170). Flag an effort of >= min_s at >= min_w
    when HR at its end (last 10 s) is below end_hr, when HR falls by more than drop_bpm across it, or when an effort of >= long_s
    averages below avg_hr_long; also an effort of >= mod_s at >= mod_w ending below mod_end_hr (5 Sep: 75-130 bpm at 180 W), and
    'HR partial' when less than min_cov of the effort has HR. Defaults for Pat in Nov 2026: 200 W, 30 s, end 145, 2 min / 140, drop 5;
    150 W / 2 min / 135; coverage 80% (raise them as fitness changes)."""
    c = {**DEFAULTS["hr_check"], **(cfg or {})}
    if np.isfinite(e.get("hr", np.nan)) and e.get("hr_cov", 1.0) < c["min_cov"]: return "HR partial"
    if not (np.isfinite(e.get("hr", np.nan)) and np.isfinite(e.get("w", np.nan))): return ""
    if e["w"] >= c["mod_w"] and e["time_s"] >= c["mod_s"] and np.isfinite(e.get("hr_end", np.nan)) and e["hr_end"] < c["mod_end_hr"]: return "HR?"
    if e["w"] < c["min_w"] or e["time_s"] < c["min_s"]: return ""
    if np.isfinite(e.get("hr_end", np.nan)) and e["hr_end"] < c["end_hr"]: return "HR?"
    if np.isfinite(e.get("hr_start", np.nan)) and np.isfinite(e.get("hr_end", np.nan)) and e["hr_start"] - e["hr_end"] > c["drop_bpm"]: return "HR?"
    if e["time_s"] >= c["long_s"] and e["hr"] < c["avg_hr_long"]: return "HR?"
    return ""


def is_tracked(e, pr, grade_pct, cfg=None):
    """Keep an effort in the archive if it was a real effort: elapsed-based power (standing time counts as 0 W, so efforts with stops
    drop out unless they are still strong) >= min_rel_power x the power of the current PR effort. Without power on either side, use
    time: <= time_factor x PR time (1.25 on climbs >= climb_grade_pct, 1.08 elsewhere; power ~ speed^3 on the flat, ~ speed on climbs)."""
    c = cfg or DEFAULTS["tracking"]
    if e is pr: return True
    if np.isfinite(e.get("w_el", np.nan)) and np.isfinite(pr.get("w", np.nan)):
        return e["w_el"] >= c["min_rel_power"] * pr["w"]
    f = c["time_factor_climb"] if (grade_pct or 0) >= c["climb_grade_pct"] else c["time_factor_flat"]
    return e["time_s"] <= f * pr["time_s"]


def capability(data, t):
    """Pat's ability at duration t (s): his best power curve (segments.json 'capability': [[s, W], ...], outdoor and indoor Stages bests),
    interpolated in log time; NaN without a curve."""
    pts = (data.get("capability") or {}).get("points")
    if not pts: return np.nan
    xs = np.log([p[0] for p in pts]); ys = np.array([p[1] for p in pts], float)
    return float(np.interp(np.log(min(max(t, pts[0][0]), pts[-1][0])), xs, ys))


def track_flags(ef, seg, data):
    """v1.5 tracking [Pat 22 Nov: only efforts near what he can do are kept; counts stay complete]. A powered effort is tracked when its
    elapsed-based power is >= min_rel_power x the PR effort's power (is_tracked), >= min_cap_frac x capability(time) and >= min_ftp_frac x
    FTP (so long Z2 passes on 6-13 min segments drop out). Efforts without power: time <= time_factor x the fastest TRACKED powered effort;
    if the segment has powered efforts but none tracked, only no-power efforts faster than all of them; if it has no powered effort at
    all, time against the PR (the old rule). seg['track'] False: nothing tracked. Returns a list of bools (one per effort)."""
    c = _cfg(data, "tracking")
    if seg.get("track") is False or not ef: return [False] * len(ef)
    pr = min(ef, key=lambda x: x["time_s"]); out = []
    meas = lambda e: np.isfinite(e.get("w_el", np.nan)) and not np.isfinite(e.get("w_est", np.nan))   # v1.8: physics estimates count by time
    pw = [e for e in ef if meas(e)]
    f = c["time_factor_climb"] if (seg.get("grade_pct") or 0) >= c["climb_grade_pct"] else c["time_factor_flat"]
    pr_w = pr["w"] if meas(pr) and np.isfinite(pr.get("w", np.nan)) else (max(pw, key=lambda x: x["w_el"])["w"] if pw else np.nan)
    def real(e):
        cap = capability(data, e["time_s"]); ok = e["w_el"] >= c["min_rel_power"] * pr_w if np.isfinite(pr_w) else True
        if np.isfinite(cap): ok = ok and e["w_el"] >= c["min_cap_frac"] * cap
        return ok and e["w_el"] >= c["min_ftp_frac"] * c["ftp"]
    flags = {id(e): real(e) for e in pw}
    tracked_pw = [e for e in pw if flags[id(e)]]
    def plaus(e):                                                         # v1.8: and the physics estimate near his ability
        if not np.isfinite(e.get("w_est", np.nan)): return True
        cap = capability(data, e["time_s"]); return not np.isfinite(cap) or e["w_est"] >= c["min_cap_frac"] * cap
    for e in ef:
        if id(e) in flags: out.append(flags[id(e)]); continue
        if tracked_pw: ok = e["time_s"] <= f * min(x["time_s"] for x in tracked_pw)
        elif pw: ok = e["time_s"] < min(x["time_s"] for x in pw)
        else: ok = e["time_s"] <= f * pr["time_s"]
        out.append(ok and plaus(e))
    return out


def on_route(path, data=None, tol_m=45.0):
    """Tracked segments (with a reference line) that lie on a planned route (GPX or ride FIT): [(km_start, name, 'fwd' | 'rev')], every
    reference point within tol_m of the route; 'rev' = the route runs the segment backwards (no effort possible). For pre-ride notes."""
    import routes_tool as rt
    data = data or load_segments(); r = rt.analyse(path); la, lo, s = r["rla"], r["rlo"], r["s"] / 1000; out = []
    for sg in data["segments"]:
        ref = sg.get("ref")
        if not ref: continue
        idx, dm = [], []
        for x, y in zip(ref["lat"], ref["lon"]):
            d = hav(la, lo, x, y); i = int(np.argmin(d)); idx.append(i); dm.append(float(d[i]))
        if max(dm) < tol_m: out.append((round(float(s[idx[0]]), 1), sg["name"], "fwd" if s[idx[-1]] > s[idx[0]] else "rev"))
    return sorted(out)

def build_archive(acts=None, data=None, show=True):
    """One row per effort for every attempted segment, with `tracked` (see is_tracked) and HR checks. Columns: id, name, date, start,
    time_s, km, kmh, w (moving, as Strava), w_el (elapsed-based), wkg, cad, hr, hrmax, hr_end, dalt, gain, stopped_s, rank (by time),
    pr_gap_s, rel_w (w_el / PR power), tracked, flags. HR of rides Pat marked unusable is blanked. Prints found / tracked / Strava counts."""
    acts = acts if acts is not None else load_rides(); data = data or load_segments(); rows = []
    tc, hc = _cfg(data, "tracking"), _cfg(data, "hr_check")
    for s in data["segments"]:
        if not s.get("ref"): continue
        ef = [e for e in find_efforts(acts, s["ref"]) if e["key"] not in s.get("exclude_keys", [])]
        if not ef: continue
        pr = min(ef, key=lambda x: x["time_s"]); tf = track_flags(ef, s, data)
        for e, trk in zip(ef, tf):
            fl = []; un = hr_unusable(data, e)
            if un: fl.append(un); e["hr"] = e["hrmax"] = e["hr_end"] = np.nan
            else:
                f = hr_flag(e, hc)
                if f: fl.append(f)
            if e["stopped_s"] >= 5:
                gap = np.isfinite(e["w"]) and np.isfinite(e["w_el"]) and abs(e["w"] - e["w_el"]) >= 3
                fl.append("stop %ds" % e["stopped_s"] + (" (elapsed-based %.0f W, as Strava)" % e["w_el"] if gap else ""))
            rows.append(dict(id=s["id"], name=s["name"], date=e["start"].strftime("%Y-%m-%d"), start=e["start"].strftime("%H:%M"),
                             ts=e["start"].timestamp(), time_s=e["time_s"], km=e["km"], kmh=e["km"] / e["time_s"] * 3600, w=e["w"], w_el=e["w_el"], wkg=e["w"] / RIDER_KG,
                             cad=e["cad"], hr=e["hr"], hrmax=e["hrmax"], hr_end=e["hr_end"], dalt=e["dalt"], gain=e["gain"], stopped_s=e["stopped_s"],
                             rel_w=e["w_el"] / pr["w"] if np.isfinite(pr["w"]) else np.nan, tracked=trk,
                             cap_w=capability(data, e["time_s"]), rel_cap=e["w_el"] / capability(data, e["time_s"]) if np.isfinite(e["w_el"]) else np.nan,
                             flags=", ".join(fl), strava_efforts=(s.get("strava_pr") or {}).get("efforts"), key=e["key"]))
    df = pd.DataFrame(rows)
    if len(df):
        df["rank"] = df.groupby("id")["time_s"].rank(method="min").astype(int)
        df["pr_gap_s"] = df["time_s"] - df.groupby("id")["time_s"].transform("min")
    if show and len(df):
        c = df.groupby(["id", "name"]).agg(found=("time_s", "size"), tracked=("tracked", "sum")).reset_index()
        c["strava"] = c["id"].map({s["id"]: (s.get("strava_pr") or {}).get("efforts") for s in data["segments"]})
        print(c.to_string(index=False))
    return df


def _f(x, fmt="%.0f"):
    return fmt % x if isinstance(x, (int, float, np.floating)) and np.isfinite(x) else "-"


def _mmss(s):
    s = int(round(s)); return "%d:%02d" % (s // 60, s % 60)


def archive_md(df, data=None, asof="", ids=None):
    """Markdown for segments.md (v1.5): overview table of the attempted segments (Strava's effort count, tracked count, best tracked power and
    its share of his ability at that duration), one table per segment with tracked efforts (newest first; at most 'max_listed': the fastest
    plus the 'keep_worst' slowest), and a table of attempted segments without a tracked effort yet (their best effort)."""
    data = data or load_segments(); segs = {s["id"]: s for s in data["segments"] if ids is None or s["id"] in ids}; L = []; c = _cfg(data, "tracking")
    tr = df[df["tracked"]] if "tracked" in df else df
    pct = lambda v: "%.0f%%" % (v * 100) if isinstance(v, (int, float, np.floating)) and np.isfinite(v) else "-"
    L.append("| ID | Segment | Place | km | Gain m | Grade % | Strava PR | Efforts | Tracked | Best tracked W | Best vs ability | Rank / athletes | Top % |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    none = []
    for sid, s in segs.items():
        if s["status"] != "attempted": continue
        g = df[df.id == sid]; t = tr[tr.id == sid]; pr = s.get("strava_pr") or {}; n_st = pr.get("efforts")
        eff = ("%s" % n_st) if n_st is not None and n_st == len(g) else ("%s (found %d)" % (n_st if n_st is not None else "-", len(g)))
        est = t["flags"].astype(str).str.contains("estimated") if len(t) else t["w"]
        tm = t[~est] if len(t) and t[~est]["w"].notna().any() else t                     # measured power first; an estimate only without one
        bt = tm.loc[tm["w"].idxmax()] if len(tm) and tm["w"].notna().any() else None
        bt_est = bool(bt is not None and "estimated" in str(bt["flags"]))
        L.append("| %s | %s | %s | %.2f | %s | %s | %s%s | %s | %d | %s | %s | %s | %s |" % (
            id_cell(s), s["name"], s["place"], s["km"], s.get("gain_m", "-") if s.get("gain_m") is not None else "0 (?)", s.get("grade_pct", "-"),
            _mmss(pr.get("time_s", 0)), " (%s.%s.)" % (pr["date"][8:10], pr["date"][5:7]) if pr.get("date") else "", eff, len(t),
            ("~" if bt_est else "") + _f(bt["w"]) if bt is not None else "-", pct(bt["rel_cap"]) if bt is not None else "-", *rank_cells(s)))
        if not len(t) and len(g): none.append((s, g))
    for sid, s in segs.items():
        g = tr[tr.id == sid].sort_values("time_s")
        if not len(g): continue
        nmax, kw = int(c["max_listed"]), int(c["keep_worst"]); cut = 0
        if len(g) > nmax: cut = len(g) - nmax; g = pd.concat([g.iloc[:nmax - kw], g.iloc[len(g) - kw:]])
        g = g.sort_values(["date", "start"], ascending=False)
        hidden = int((df.id == sid).sum() - len(g) - cut)
        L.append(""); L.append("### %s (%d), %.2f km, %s m, %s %%%s" % (s["name"], sid, s["km"], s.get("gain_m", "-") if s.get("gain_m") is not None else "0 (?)", s.get("grade_pct", "-"), " - " + s["note"] if s.get("note") else ""))
        L.append("| Date | Time | Rank | km/h | W | W/kg | % of PR W | % of ability | Cad | HR avg/max | Notes |"); L.append("|---|---|---|---|---|---|---|---|---|---|---|")
        for _, r in g.iterrows():
            L.append("| %s %s | %s | %d | %.1f | %s | %s | %s | %s | %s | %s/%s | %s |" % (r["date"], r["start"], _mmss(r["time_s"]), r["rank"], r["kmh"], _f(r["w"]),
                     _f(r["wkg"], "%.2f"), _f(r["rel_w"] * 100) if np.isfinite(r["rel_w"]) else "-", pct(r["rel_cap"]), _f(r["cad"]), _f(r["hr"]), _f(r["hrmax"]),
                     r["flags"] if isinstance(r["flags"], str) else ""))
        if cut: L.append("%d more tracked effort(s) between the fastest %d and the slowest %d not listed." % (cut, nmax - kw, kw))
        if hidden: L.append("%d more effort(s) below the tracking threshold not listed." % hidden)
    if none:
        L.append(""); L.append("### Attempted, no tracked effort yet (every effort below the threshold, or counted only)")
        L.append("| Segment | Efforts | Best effort | W | % of ability | Note |"); L.append("|---|---|---|---|---|---|")
        for s, g in none:
            b = g.loc[g["time_s"].idxmin()]
            L.append("| %s (%d) | %d | %s %s (%s) | %s | %s | %s |" % (s["name"], s["id"], len(g), b["date"], b["start"], _mmss(b["time_s"]), _f(b["w_el"]),
                     pct(b["rel_cap"]), "counted only (Pat)" if s.get("track") is False else (s.get("note") or "")))
    return "\n".join(L)

def id_cell(s):
    """v1.8 [Pat 9 Dec]: the segment link, and below it (in brackets) the activity of his best (fastest) effort."""
    a = (s.get("strava_pr") or {}).get("activity")
    return "[%d](https://www.strava.com/segments/%d)%s" % (s["id"], s["id"], "<br>([%s](https://www.strava.com/activities/%s))" % (a, a) if a else "")


def rank_cells(s):
    """(rank text, top-% text) from the newest 'ranks' entry [Pat's Strava leaderboard placement of his best effort]; top % = rank / athletes
    (Pat 28 Nov: 10 of 100 -> 10%); one decimal below 10%."""
    r = (s.get("ranks") or [None])[-1]
    if s.get("private") or (r and r.get("private")): return "- (private)", "-"
    if not r or not r.get("athletes"): return "-", "-"
    if r.get("rank") is None: return "- / %d" % r["athletes"], "-"
    top = 100.0 * r["rank"] / r["athletes"]
    return "%d%s / %d" % (r["rank"], " (tied)" if r.get("tied") else "", r["athletes"]), ("%.1f%%" % top if top < 10 else "%.0f%%" % top)


def _gain(s):
    return s.get("gain_m") if s.get("gain_m") is not None else "0 (?)"


def todo_md(data=None, far=False, ids=None):
    """Table of the to-do segments (status 'todo'), near (far=False) or far away ('far': true)."""
    data = data or load_segments()
    L = ["| ID | Segment | Place | km | Gain m | Grade % | Elev. diff m | Cat | Athletes | Note |", "|---|---|---|---|---|---|---|---|---|---|"]
    for s in data["segments"]:
        if s["status"] != "todo" or bool(s.get("far")) != far or (ids is not None and s["id"] not in ids): continue
        rk, top = rank_cells(s)
        L.append("| [%d](https://www.strava.com/segments/%d) | %s | %s | %.2f | %s | %s | %s | %s | %s | %s |" % (
            s["id"], s["id"], s["name"], s["place"], s["km"], _gain(s), s.get("grade_pct", "-"), s.get("elev_diff", "-"),
            s.get("cat") or "-", rk.replace("- / ", "") if rk.startswith("- / ") else (rk + " (" + top + ")" if rk != "-" else "-"), s.get("note") or ""))
    return "\n".join(L)


def ridden_md(df=None, data=None, ids=None):
    """Table of the 'ridden' segments (efforts exist but none was a real effort: counted, not tracked [Pat 28 Nov]); Strava's PR values
    [Pat] and the found count from the archive df (build_archive)."""
    data = data or load_segments()
    L = ["| ID | Segment | Place | km | Gain m | Grade % | Elev. diff m | Strava PR | W | Cad | HR avg/max | Efforts | Rank / athletes | Top % | Note |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in data["segments"]:
        if s["status"] != "ridden" or (ids is not None and s["id"] not in ids): continue
        pr = s.get("strava_pr") or {}; n_st = pr.get("efforts")
        n_f = int((df.id == s["id"]).sum()) if df is not None and len(df) else None
        eff = "-" if n_st is None else ("%d" % n_st if n_f is None or n_f == n_st else "%d (found %d)" % (n_st, n_f))
        rk, top = rank_cells(s); g = lambda k: _f(pr.get(k)) if pr.get(k) is not None else "-"
        L.append("| %s | %s | %s | %.2f | %s | %s | %s | %s%s | %s | %s | %s/%s | %s | %s | %s | %s |" % (
            id_cell(s), s["name"], s["place"], s["km"], _gain(s), s.get("grade_pct", "-"), s.get("elev_diff", "-"),
            _mmss(pr.get("time_s", 0)), " (%s.%s.)" % (pr["date"][8:10], pr["date"][5:7]) if pr.get("date") else "", g("w"), g("cad"), g("hr"), g("hrmax"),
            eff, rk, top, s.get("note") or ""))
    return "\n".join(L)


# ----------------------------------------------------------------------------- STRAVA SYNC (v1.8)
# Pat's own segment data read in his Chrome (strava_browser.js, 9 Dec): the segment page (town, distance, gain, grade, elevations,
# climb category, attempts / athletes, his current place, Local Legend) and his effort history (every effort: activity, local start,
# elapsed and moving time, power, HR, cadence). Strava's effort list is the authority for counts, PRs and the archive rows; the ride
# files add stops, HR at the start / end (HR checks) and the moving-time power where a pass matches.
STRAVA_SEG = os.path.join(HERE, "data", "strava_segments.json")
STRAVA_EFF = os.path.join(HERE, "data", "strava_efforts.csv")
NAME_FIX = [(r"^\s*\[[^\]]{1,12}\]\s*", ""), (r"^\s*[A-Z]{1,4}:\s+", ""), (r"\s*\((?:DE|D|GER|NRW)\)\s*$", ""),
            (r"\s*[-\u2013|]\s*(?:DE|GER)\s*$", ""), (r"\s*\(\s*[\u2190-\u2193]?\s*\)\s*$", ""),
            (r"[\U0001F1E6-\U0001F1FF\U0001F300-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F]", ""), (r"\s{2,}", " ")]


def clean_name(n):
    """Pat 9 Dec: drop prefixes and suffixes the title does not need ('[StaBo] ...', country letters, emoji); Strava's name is kept
    in 'strava_name'."""
    for a, b in NAME_FIX: n = re.sub(a, b, n)
    return n.strip(" -–|")


def _fl(x):
    try: return float(x) if x not in ("", None) else None
    except ValueError: return None


def parse_strava_lines(text):
    """Lines of strava_browser.js's batch format -> (meta {id: dict}, efforts DataFrame, problems [str]).
    M|id|type|private|name|town|km|gain|grade|lo|hi|diff|cat|attempts|people|place|of|ll|ll_n|n|sum
    E|id|activity|start local|elapsed|moving|W|HR|HR max|cadence|own rank. Checks every segment: efforts listed = n, their elapsed sum = sum."""
    meta, E, bad = {}, [], []
    for ln in text.splitlines():
        p = ln.strip().split("|")
        if p[0] == "M" and len(p) >= 21:
            sid = int(p[1]); f = [_fl(x) for x in p[6:12]]
            meta[sid] = dict(type=p[2], private=p[3] == "1" and (_fl(p[14]) or 0) <= 1, name=p[4], town=p[5] or None, km=f[0], gain=f[1],
                             grade=f[2], lo=f[3], hi=f[4],                  # v2.0 (20 Dec): more than one athlete = public, whatever the flag says
                             diff=f[5], cat=p[12] or None, attempts=_fl(p[13]), people=_fl(p[14]), place=_fl(p[15]), of=_fl(p[16]),
                             ll=p[17] == "1", ll_n=_fl(p[18]), n=int(_fl(p[19]) or 0), sum=int(_fl(p[20]) or 0))
        elif p[0] == "P" and len(p) >= 21:                                    # v1.8: page only (rank refresh), no effort list
            sid = int(p[1]); f = [_fl(x) for x in p[6:12]]
            meta[sid] = dict(type=p[2], private=p[3] == "1" and (_fl(p[14]) or 0) <= 1, name=p[4], town=p[5] or None, km=f[0], gain=f[1],
                             grade=f[2], lo=f[3], hi=f[4],
                             diff=f[5], cat=p[12] or None, attempts=_fl(p[13]), people=_fl(p[14]), place=_fl(p[15]), of=_fl(p[16]),
                             ll=p[17] == "1", ll_n=_fl(p[18]), n=int(_fl(p[19]) or 0), pr_page=p[20] or None, page_only=True)
        elif p[0] == "H" and len(p) >= 4:                                     # v1.9: history only (the per-ride refresh), no page values
            meta[int(p[1])] = dict(history_only=True, n=int(_fl(p[2]) or 0), sum=int(_fl(p[3]) or 0))
        elif p[0] in ("M", "H"): meta[int(p[1])] = dict(err=True); bad.append("segment %s: not read" % p[1])
        elif p[0] == "E" and len(p) >= 11:
            E.append(dict(id=int(p[1]), act=p[2], start=p[3], elapsed=int(p[4]), moving=_fl(p[5]), w=_fl(p[6]), hr=_fl(p[7]),
                          hrmax=_fl(p[8]), cad=_fl(p[9]), own_rank=_fl(p[10])))
    df = pd.DataFrame(E, columns=["id", "act", "start", "elapsed", "moving", "w", "hr", "hrmax", "cad", "own_rank"])
    for sid, m in meta.items():
        if m.get("err") or m.get("page_only"): continue
        g = df[df.id == sid]
        if len(g) != m["n"] or int(g.elapsed.sum()) != m["sum"]:
            bad.append("segment %d: %d efforts / %d s copied, page says %d / %d s" % (sid, len(g), int(g.elapsed.sum()), m["n"], m["sum"]))
    return meta, df, bad


def save_strava(meta, eff, asof):
    """Keep the synced snapshot: data/strava_segments.json (meta per segment) and data/strava_efforts.csv (every effort)."""
    json.dump({"asof": asof, "source": "Pat's Strava in his Chrome (strava_browser.js)", "segments": {str(k): v for k, v in meta.items()}},
              open(STRAVA_SEG, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    eff.to_csv(STRAVA_EFF, index=False)


def merge_strava(meta_new, eff_new):
    """v1.9: merge a new batch into the stored snapshot (data/strava_segments.json / strava_efforts.csv): full (M) and history-only (H)
    segments replace their effort lists; page-only (P) segments keep their stored efforts and count fields; H keeps the stored page
    values. Returns (meta, eff) for save_strava / sync_segments."""
    meta, eff = load_strava()
    meta = dict(meta or {}); eff = eff if eff is not None else pd.DataFrame(columns=eff_new.columns)
    full = [k for k, m in meta_new.items() if not m.get("err") and not m.get("page_only")]
    for k, m in meta_new.items():
        if m.get("err"): continue
        if m.get("history_only") and k in meta: meta[k] = dict(meta[k], n=m["n"], sum=m["sum"])
        elif m.get("page_only") and k in meta: meta[k] = dict(m, n=meta[k].get("n", m["n"]), sum=meta[k].get("sum"), page_n=m["n"], page_only=False)
        else: meta[k] = m
    eff = pd.concat([eff[~eff.id.isin(full)], eff_new[eff_new.id.isin(full)]], ignore_index=True)
    eff["act"] = eff["act"].astype(str)
    return meta, eff.sort_values(["id", "start"]).reset_index(drop=True)


def ride_refresh_plan(perf, data, max_req=48):
    """v1.9 [Pat 10 Dec: refresh the segments right after each ride, only the ones ridden]: from the connector's get_activity_performance
    result of one ride (dict or JSON text) -> dict(history=[ids], page=[ids], skipped=[names]): every segment of the list ridden on it gets
    its history (one request: his efforts, PR, count); the page (rank / athletes, Local Legend) only where the ride beat the stored PR or
    the segment has no rank yet. Segments not in the list are ignored. More than max_req requests: the page reads drop first."""
    if isinstance(perf, str): perf = json.loads(perf)
    segs = {s["id"]: s for s in data["segments"]}; hist, page, seen = [], [], set()
    for e in perf.get("segment_efforts") or []:
        sid = int(e["segment_id"]); s = segs.get(sid)
        if s is None or sid in seen: continue
        seen.add(sid); hist.append(sid)
        pr = (s.get("strava_pr") or {}).get("time_s"); best = min(int(x["elapsed_time"]) for x in perf["segment_efforts"] if int(x["segment_id"]) == sid)
        if (pr is None or best < pr or not s.get("ranks")) and not s.get("private"): page.append(sid)
    while len(hist) + len(page) > max_req and page: page.pop()
    return dict(history=hist[:max_req], page=page, skipped=[segs[i]["name"] for i in hist[max_req:]])


def load_strava():
    if not (os.path.exists(STRAVA_SEG) and os.path.exists(STRAVA_EFF)): return None, None
    j = json.load(open(STRAVA_SEG, encoding="utf-8"))
    eff = pd.read_csv(STRAVA_EFF, dtype={"act": str})
    return {int(k): v for k, v in j["segments"].items()}, eff


def _utc(start_local):
    return pd.Timestamp(start_local).tz_localize(TZ).tz_convert("UTC").timestamp()


def ref_from_effort(acts, act, start_local, elapsed, n=25, km=None, w=None):
    """A reference line cut from the ride file at Strava's effort window (local start, elapsed s); None if the ride is not loaded.
    v1.9 (10 Dec): the start from strava_browser.js up to v3 has minutes only (the seconds were cut), so the window start is searched
    from 5 s before to 64 s after that minute: the offset whose distance matches the segment's km and whose elapsed-based mean power
    matches Strava's W best (distance alone for rides without power). The 9 Dec lines were cut at the full minute (up to 59 s early):
    Katzenbuckel Weilerswist matched 2 of 5 passes, its 8 Sep pass read 163 W against Strava's 206 W."""
    a = acts.get(str(act))
    if a is None: return None
    t0 = _utc(start_local); t = a["t"]; d = a["dist"]; P = np.nan_to_num(a["p"]) if a.get("p") is not None else None
    exact = len(str(start_local)) > 16                                       # seconds given (v4 lines): no search
    best = None
    for o in ([0] if exact else range(-5, 65)):
        i0 = int(np.searchsorted(t, t0 + o - 0.5)); i1 = int(np.searchsorted(t, t0 + o + elapsed - 0.5))
        if i1 - i0 < 5 or i1 >= len(t) or not np.isfinite(a["lat"][i0:i1 + 1]).any(): continue
        sc = 0.0
        if km: sc += abs((d[i1] - d[i0]) / 1000.0 - km) / km
        if w and P is not None and np.isfinite(w) and w > 0:
            sc += abs(float(P[i0:i1].sum()) / elapsed - w) / w
        if best is None or sc < best[0]: best = (sc, o, i0, i1)
    if best is None: return None
    sc, o, i0, i1 = best
    r = ref_from(a, i0, i1, n)
    r["method"] = "cut from the ride at Strava's effort window (activity %s, %s%s, %d s; fit %.3f), 10 Dec" % (
        act, start_local, "" if exact else " + %d s" % o, elapsed, sc)
    return r


def capability_run(data, t):
    """Pat's running ability at duration t (s) as speed (m/s): segments.json 'capability_run' points [[s, m/s], ...], log-time interpolation."""
    pts = (data.get("capability_run") or {}).get("points")
    if not pts: return np.nan
    xs = np.log([p[0] for p in pts]); ys = np.array([p[1] for p in pts], float)
    return float(np.interp(np.log(min(max(t, pts[0][0]), pts[-1][0])), xs, ys))


def build_archive_strava(acts, data, eff, show=True):
    """v1.8: one row per Strava effort for every segment with efforts (Strava's list is complete by definition). Ride rows: W = Strava's
    (elapsed-based, as on the segment page), matched to the pass in the ride file (same activity, start within 90 s) for stops, the
    moving-time W, HR at the start / end and the HR checks; run rows: pace and speed vs capability_run. Columns as build_archive plus
    sport, act, pace_s (s/km), rel_cap (W or speed vs ability), fit (pass found in the ride file)."""
    tc, hc = _cfg(data, "tracking"), _cfg(data, "hr_check"); rows = []; check = []
    rc = {**dict(min_cap_frac=0.85), **(data.get("tracking_run") or {})}
    synced = set(eff.id.unique()) | set((data.get("_strava_full") or []))
    rest = [s for s in data["segments"] if s["id"] not in synced and s.get("ref") and s.get("sport", "ride") == "ride"]
    if rest:                                                                # not (yet) synced from Strava: the ride files, as v1.7
        d0 = build_archive(acts, {**data, "segments": rest}, show=False)
        if len(d0):
            d0 = d0.assign(sport="ride", act=d0["key"].astype(str), pace_s=d0["time_s"] / d0["km"], fit=True)
            rows += _estimate_missing_power(d0.drop(columns=[c for c in ("rank", "pr_gap_s") if c in d0]).to_dict("records"), data)
    for s in data["segments"]:
        g = eff[eff.id == s["id"]]
        if not len(g): continue
        run = s.get("sport") == "run"; km = s["km"]
        passes = find_efforts(acts, s["ref"]) if (s.get("ref") and not run) else []
        if passes or (s.get("ref") and not run):
            check.append((s["id"], s["name"], len(g), len([p for p in passes if p["key"] not in s.get("exclude_keys", [])])))
        ef = []
        for _, x in g.iterrows():
            st = pd.Timestamp(x.start).tz_localize(TZ)
            m = [p for p in passes if str(p["key"]) == str(x.act) and abs((p["start"] - st).total_seconds()) <= 90]
            p = m[0] if m else {}
            w_st = x.w if pd.notna(x.w) else np.nan
            w_est = np.nan
            if not run and s.get("physics", True) and not np.isfinite(w_st) and not np.isfinite(p.get("w_el", np.nan)):   # v1.8: no power meter (Aug): physics
                w_est = _physics_w(s, km, x.elapsed)
            e = dict(key=str(x.act), start=p.get("start", st), time_s=float(x.elapsed), km=km, w_est=w_est,     # v1.9: the pass start (to the second)
                     w_el=w_st if np.isfinite(w_st) else (p["w_el"] if np.isfinite(p.get("w_el", np.nan)) else w_est),
                     w=p["w"] if np.isfinite(p.get("w", np.nan)) else (w_st if np.isfinite(w_st) else w_est), cad=x.cad if pd.notna(x.cad) else p.get("cad", np.nan),
                     hr=x.hr if pd.notna(x.hr) else p.get("hr", np.nan), hrmax=x.hrmax if pd.notna(x.hrmax) else p.get("hrmax", np.nan),
                     hr_end=p.get("hr_end", np.nan), hr_start=p.get("hr_start", np.nan), hr_cov=p.get("hr_cov", 1.0),
                     dalt=p.get("dalt", np.nan), gain=p.get("gain", np.nan),
                     stopped_s=p.get("stopped_s", (x.elapsed - x.moving) if pd.notna(x.moving) else 0.0),
                     ride_min=p.get("ride_min", 0.0), ride_min_end=p.get("ride_min_end", 1e9), fit=bool(p), own_rank=x.own_rank)
            if run and run is True and np.isfinite(e["cad"]) and e["cad"] < 120: e["cad"] = e["cad"] * 2      # Strava stores one leg
            ef.append(e)
        if not run and any(np.isfinite(e["w_est"]) for e in ef):           # scale the estimates by his measured efforts on this segment
            ms = [(km, e["time_s"], e["w_el"], e.get("stopped_s", 0) or 0) for e in ef if not np.isfinite(e["w_est"]) and np.isfinite(e["w_el"])]
            for e in ef:
                if np.isfinite(e["w_est"]):
                    f, n = _model_factor(s, data, ms, e["time_s"])
                    e["w_est"] = e["w_el"] = e["w"] = _bounded(e["w_est"] * f, e["time_s"], ms); e["est_fn"] = (f, n)
        if run:
            cap = lambda e: capability_run(data, e["time_s"]); spd = lambda e: km * 1000 / e["time_s"]
            tf = [False if s.get("track") is False else spd(e) >= rc["min_cap_frac"] * cap(e) for e in ef]
        else:
            tf = track_flags(ef, s, data)
        pr = min(ef, key=lambda x: x["time_s"])
        for e, trk in zip(ef, tf):
            fl = []
            if not run:
                un = hr_unusable(data, e)
                if un: fl.append(un); e["hr"] = e["hrmax"] = e["hr_end"] = np.nan
                elif e["fit"]:
                    f = hr_flag(e, hc)
                    if f: fl.append(f)
                if e["stopped_s"] >= 5:
                    fl.append("stop %ds" % e["stopped_s"])
                if np.isfinite(e.get("w_est", np.nan)): fl.append(_est_flag(e["w_est"], *e.get("est_fn", (1.0, 0))))
            cap_v = capability_run(data, e["time_s"]) if run else capability(data, e["time_s"])
            val = (km * 1000 / e["time_s"]) if run else e["w_el"]
            rows.append(dict(id=s["id"], name=s["name"], sport="run" if run else "ride", act=e["key"], date=e["start"].strftime("%Y-%m-%d"),
                             start=e["start"].strftime("%H:%M"), ts=e["start"].timestamp(), time_s=e["time_s"], km=km, kmh=km / e["time_s"] * 3600,
                             pace_s=e["time_s"] / km if km else np.nan, w=e["w"], w_el=e["w_el"], wkg=e["w"] / RIDER_KG if np.isfinite(e["w"]) else np.nan,
                             cad=e["cad"], hr=e["hr"], hrmax=e["hrmax"], hr_end=e["hr_end"], dalt=e["dalt"], gain=e["gain"], stopped_s=e["stopped_s"],
                             rel_w=(e["w_el"] / pr["w_el"]) if (not run and np.isfinite(pr["w_el"]) and np.isfinite(e["w_el"])) else
                                   ((pr["time_s"] / e["time_s"]) if run else np.nan),
                             tracked=bool(trk), cap_w=cap_v, rel_cap=(val / cap_v) if (np.isfinite(cap_v) and val is not None and np.isfinite(val)) else np.nan,
                             flags=", ".join(fl), strava_efforts=len(g), key=e["key"], fit=e["fit"]))
    df = pd.DataFrame(rows)
    if len(df):
        df["rank"] = df.groupby("id")["time_s"].rank(method="min").astype(int)
        df["pr_gap_s"] = df["time_s"] - df.groupby("id")["time_s"].transform("min")
    if show:
        bad = [c for c in check if c[2] != c[3]]
        print("ride-file check: %d segments with a reference line, %d with a different pass count (Strava / ride files): %s" % (
            len(check), len(bad), "; ".join("%s %d/%d" % (c[1], c[2], c[3]) for c in bad[:12])))
    return df


def _physics_w(s, km, time_s):
    """Power needed for the segment's average speed (cp.power_needed with the segment's net grade): the v1.8 estimate for rides without a
    power meter (August). Wind and drafting are not known, so it is a rough guide, flagged in the archive."""
    try:
        import cp_lib as _cp
        gr = (s.get("elev_diff") or 0) / (km * 1000) * (1 if (s.get("grade_pct") or 0) >= 0 else -1) if km else 0.0
        return float(_cp.power_needed(km / (time_s / 3600.0), grade=gr))
    except Exception:
        return np.nan


def _model_factor(s, data, measured, time_s, k=3):
    """Scale for the physics estimate of one effort: median of measured / modelled power over (up to) k of his measured efforts on the
    same segment nearest in time (similar speed, so similar share of accelerations and coasting). 9 Dec, 248 efforts: the model reads
    about 10% high on climbs and low on flat sprints with accelerations (up to x1.8). Without a measured effort the factor is 1.
    Returns (factor, n)."""
    measured = [x for x in measured if (x[3] if len(x) > 3 else 0) < 10]       # a stop inside an effort distorts the ratio (9 Dec)
    r = sorted(((abs(np.log(t / time_s)), w / m) for kk, t, w, *_ in measured for m in [_physics_w(s, kk, t)] if np.isfinite(m) and m > 60))
    r = [x[1] for x in r[:k]]
    return (float(np.median(r)), len(r)) if r else (1.0, 0)


def _bounded(w, time_s, measured):
    """Keep an estimate between his measured efforts on the same segment: not above a faster one, not below a slower one (if they agree)."""
    hi = min([m for _, t, m, *_ in measured if t < time_s] or [np.inf]); lo = max([m for _, t, m, *_ in measured if t > time_s] or [-np.inf])
    return w if lo > hi else min(max(w, lo), hi)


def _est_flag(w, f, n):
    return "no power meter: about %.0f W estimated (physics%s)" % (w, ", x%.2f from his %d measured effort%s here nearest in time" % (
        f, n, "" if n == 1 else "s") if n else ", unscaled")


def _estimate_missing_power(rows, data):
    """v1.8 (9 Dec): the physics estimate for ride-file passes without power (segments not yet synced from Strava), as for the synced ones;
    % of PR W and % of ability follow from it; the row is flagged."""
    segs = {s["id"]: s for s in data["segments"]}; fac = {}
    for r in rows:
        if np.isfinite(r.get("w_el", np.nan)) or np.isfinite(r.get("w", np.nan)): continue
        sg = segs.get(r["id"], {})
        if sg.get("physics") is False: continue                              # 'physics': false = the road-bike model does not fit (MTB)
        if r["id"] not in fac:
            fac[r["id"]] = [(x["km"], x["time_s"], x["w_el"], x.get("stopped_s", 0) or 0) for x in rows
                            if x["id"] == r["id"] and np.isfinite(x.get("w_el", np.nan))]
        f, n = _model_factor(sg, data, fac[r["id"]], r["time_s"])
        w = _bounded(_physics_w(sg, r["km"], r["time_s"]) * f, r["time_s"], fac[r["id"]])
        if not np.isfinite(w): continue
        r["w"] = r["w_el"] = w; r["wkg"] = w / RIDER_KG
        r["rel_cap"] = w / r["cap_w"] if np.isfinite(r.get("cap_w", np.nan)) else np.nan
        if r.get("tracked") and np.isfinite(r["rel_cap"]) and r["rel_cap"] < _cfg(data, "tracking")["min_cap_frac"]:
            r["tracked"] = False                                            # as in track_flags: the estimate must be near his ability
        fl = r.get("flags") if isinstance(r.get("flags"), str) else ""
        r["flags"] = (fl + ", " if fl else "") + _est_flag(w, f, n)
    for sid in {r["id"] for r in rows}:                                    # % of PR W against the fastest pass
        g = [r for r in rows if r["id"] == sid]; pr = min(g, key=lambda r: r["time_s"])
        for r in g:
            if np.isfinite(r["w_el"]) and np.isfinite(pr["w_el"]) and pr["w_el"] > 0: r["rel_w"] = r["w_el"] / pr["w_el"]
    return rows


def fill_pr_activity(df, data, tol_s=2):
    """v1.8 [Pat 9 Dec: link the activity of the best effort]: for segments whose Strava PR has no activity yet (not synced from Strava),
    take the ride-file pass with the PR time (same date, within tol_s). Returns the number filled; Strava's own value replaces it at the sync."""
    n = 0
    for s in data["segments"]:
        pr = s.get("strava_pr") or {}
        if pr.get("activity") or not pr.get("time_s"): continue
        g = df[(df.id == s["id"]) & ((df["time_s"] - pr["time_s"]).abs() <= tol_s)]
        if pr.get("date"): g = g[g["date"] == pr["date"]]                  # the PR date decides (ties in time: 11 Aug / 5 Dec)
        if not len(g): continue
        b = g.loc[(g["time_s"] - pr["time_s"]).abs().idxmin()]
        pr["activity"] = str(b["act"]); pr["activity_src"] = "ride file (PR date and time matched)"; n += 1
    return n


def sync_segments(data, meta, eff, acts, asof, towns_far=None, show=True):
    """v1.8: update data/segments.json from the synced Strava data. New segments are added with Strava's values (clean_name; place =
    Strava's town; sport ride / run; private), existing ones get Strava's PR (time, date, W, HR, cadence, activity), effort count, the
    current place / athletes appended to 'ranks' (dated), Local Legend, missing elevations. Rides without a reference line get one cut
    from the PR effort's ride (ref_from_effort). Statuses are set afterwards by set_status (they need the tracking)."""
    segs = {s["id"]: s for s in data["segments"]}; added, changed = [], []
    for sid, m in meta.items():
        if m.get("err"): continue
        s = segs.get(sid)
        if m.get("history_only"):                                           # v1.9: per-ride refresh: only his efforts and PR
            if s is None: continue
            g = eff[eff.id == sid].sort_values(["elapsed", "start"])
            if len(g):
                b = g.iloc[0]; old = s.get("strava_pr") or {}
                pr = dict(old, time_s=int(b.elapsed), date=b.start[:10], activity=str(b.act), efforts=int(m["n"]),
                          w=None if pd.isna(b.w) else round(float(b.w)), hr=None if pd.isna(b.hr) else int(b.hr),
                          hrmax=None if pd.isna(b.hrmax) else int(b.hrmax), cad=None if pd.isna(b.cad) else int(b.cad), asof=asof + " (Strava)")
                pr.pop("activity_src", None)
                if old.get("time_s") != pr["time_s"] or old.get("efforts") != pr["efforts"]: changed.append((sid, old.get("time_s"), pr["time_s"], old.get("efforts"), pr["efforts"]))
                s["strava_pr"] = pr; s.pop("needs_history", None)
            continue
        if s is None:
            I = lambda v: int(round(v)) if v is not None else None
            s = dict(id=sid, name=clean_name(m["name"]), place=m["town"], status="todo", km=m["km"], gain_m=I(m["gain"]), grade_pct=m["grade"],
                     elev_lo=I(m["lo"]), elev_hi=I(m["hi"]), elev_diff=I(m["diff"]), cat=m["cat"], strava_pr=None, note="", ref=None, ranks=[],
                     added=asof)
            data["segments"].append(s); segs[sid] = s; added.append(sid)
        s["strava_name"] = m["name"]
        s["sport"] = "run" if m["type"] == "Run" else ("vride" if (m["type"] or "").lower().startswith("virtual") or s.get("sport") == "vride" else "ride")
        if m["private"]: s["private"] = True
        for k_s, k_m in (("elev_lo", "lo"), ("elev_hi", "hi"), ("elev_diff", "diff"), ("cat", "cat")):
            if s.get(k_s) is None and m.get(k_m) is not None: s[k_s] = int(round(m[k_m])) if k_m != "cat" else m[k_m]
        if not s.get("place") and m["town"]: s["place"] = m["town"]
        if m["town"] and s.get("place") != m["town"]: s["strava_town"] = m["town"]
        g = eff[eff.id == sid].sort_values(["elapsed", "start"])
        if m.get("page_only") and s.get("strava_pr") and m["n"] != (s["strava_pr"] or {}).get("efforts"):
            changed.append((sid, "page", None, (s["strava_pr"] or {}).get("efforts"), m["n"])); s["needs_history"] = asof
        if len(g):
            b = g.iloc[0]
            pr = dict(time_s=int(b.elapsed), date=b.start[:10], activity=str(b.act), efforts=int(m["n"]),
                      w=None if pd.isna(b.w) else round(float(b.w)), hr=None if pd.isna(b.hr) else int(b.hr),
                      hrmax=None if pd.isna(b.hrmax) else int(b.hrmax), cad=None if pd.isna(b.cad) else int(b.cad), asof=asof + " (Strava)")
            old = s.get("strava_pr") or {}
            if old.get("time_s") != pr["time_s"] or old.get("efforts") != pr["efforts"]: changed.append((sid, old.get("time_s"), pr["time_s"], old.get("efforts"), pr["efforts"]))
            s["strava_pr"] = pr
            if s.get("sport") == "ride" and not s.get("ref"):
                r = ref_from_effort(acts, b.act, b.start, int(b.elapsed), km=s.get("km"), w=b.w)
                if r is None:
                    for _, x in g.iloc[1:].iterrows():
                        r = ref_from_effort(acts, x.act, x.start, int(x.elapsed), km=s.get("km"), w=x.w)
                        if r is not None: break
                if r is not None: s["ref"] = r
        rk = dict(asof=asof, rank=None if (m["private"] or m["place"] is None) else int(m["place"]), tied=False,
                  athletes=None if m["private"] else (int(m["of"]) if m["of"] else (int(m["people"]) if m["people"] else None)), source="Strava page")
        if m["private"]: rk["private"] = True
        last = (s.get("ranks") or [None])[-1]
        if not last or last.get("rank") != rk["rank"] or last.get("athletes") != rk["athletes"] or last.get("private") != rk.get("private"):
            s.setdefault("ranks", []).append(rk)
        if m["ll"]: s["local_legend"] = dict(asof=asof, efforts_90d=int(m["ll_n"]) if m["ll_n"] else None)
        else: s.pop("local_legend", None)
        if towns_far and s["status"] == "todo" and s.get("place") in towns_far: s["far"] = True
    if show: print("sync: %d added, %d with a new PR time or effort count" % (len(added), len(changed)))
    return added, changed


def set_status(data, df, added):
    """New segments: 'attempted' with a tracked effort, 'ridden' with efforts but none tracked, 'todo' without efforts. Existing ones
    keep Pat's status, except 'todo' -> attempted / ridden once efforts exist and 'ridden' -> 'attempted' once an effort is tracked."""
    moved = []
    for s in data["segments"]:
        g = df[df.id == s["id"]] if len(df) else df
        if not len(g): continue
        trk = bool(g["tracked"].any()); new = "attempted" if trk else "ridden"
        if s["id"] in added or s["status"] == "todo" or (s["status"] == "ridden" and trk):
            if s["status"] != new: moved.append((s["id"], s["name"], s["status"], new)); s["status"] = new
            s.pop("far", None)
    return moved


def overlaps(df, data, min_shared=1):
    """{inner id: [outer ids]}: segments whose efforts (archive rows: id, act, ts = start in UTC s, time_s) all lie inside an effort of a
    longer segment on the same ride (e.g. Col de Berrenrath inside Berrenrath lift off), for the short 'part of' notes [Pat 9 Dec]."""
    segs = {s["id"]: s for s in data["segments"]}
    E = df[["id", "act", "ts", "time_s"]].copy(); E["act"] = E["act"].astype(str); E["t1"] = E.ts + E.time_s; out = {}
    G = {k: g for k, g in E.groupby("id")}
    for a, ga in G.items():
        for b, gb in G.items():
            if a == b or (segs.get(a, {}).get("km") or 0) >= (segs.get(b, {}).get("km") or 0): continue
            sh = ga.merge(gb, on="act", suffixes=("_a", "_b"))
            if not len(sh): continue
            ins = sh[(sh.ts_a >= sh.ts_b - 3) & (sh.t1_a <= sh.t1_b + 3)]
            if len(ins) >= min_shared and len(ins) >= 0.8 * min(len(ga), len(gb)): out.setdefault(a, []).append(b)
    return out


def run_md(df, data, ids):
    """v1.8: the run segment file [Pat 9 Dec: one file for all run segments]: segments run (with the best effort's pace, its share of his
    running ability at that duration, rank / athletes), the ones not run yet, and every tracked effort (speed >= 'tracking_run' min_cap_frac of capability_run; v2.1: the text reads the value)."""
    segs = [s for s in data["segments"] if s["id"] in ids]; L = []
    thr = {**dict(min_cap_frac=0.85), **(data.get("tracking_run") or {})}["min_cap_frac"]
    pct = lambda v: "%.0f%%" % (v * 100) if isinstance(v, (int, float, np.floating)) and np.isfinite(v) else "-"
    done = [s for s in segs if s["status"] != "todo"]; todo = [s for s in segs if s["status"] == "todo"]
    if done:
        L += ["## Run (%d)" % len(done), "| ID | Segment | Place | km | Gain m | Grade % | Strava PR | Pace /km | HR avg/max | Efforts | Tracked | Best vs ability | Rank / athletes | Top % | Note |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for s in done:
            g = df[df.id == s["id"]] if len(df) else df; pr = s.get("strava_pr") or {}
            t = g[g.tracked] if len(g) else g; b = g.loc[g.time_s.idxmin()] if len(g) else None
            L.append("| %s | %s | %s | %.2f | %s | %s | %s%s | %s | %s/%s | %s | %d | %s | %s | %s | %s |" % (
                id_cell(s), s["name"], s["place"], s["km"], _gain(s), s.get("grade_pct", "-"), _mmss(pr.get("time_s", 0)),
                " (%s.%s.)" % (pr["date"][8:10], pr["date"][5:7]) if pr.get("date") else "", _mmss(b.pace_s) if b is not None else "-",
                _f(pr.get("hr")), _f(pr.get("hrmax")), pr.get("efforts", "-"), len(t), pct(b.rel_cap) if b is not None else "-", *rank_cells(s), s.get("note") or ""))
    if todo:
        L += ["", "## Not run yet (%d)" % len(todo), "| ID | Segment | Place | km | Gain m | Grade % | Elev. diff m | Athletes | Note |", "|---|---|---|---|---|---|---|---|---|"]
        for s in todo:
            rk, top = rank_cells(s)
            L.append("| %s | %s | %s | %.2f | %s | %s | %s | %s | %s |" % (id_cell(s), s["name"], s["place"], s["km"], _gain(s), s.get("grade_pct", "-"),
                     s.get("elev_diff", "-"), rk.replace("- / ", "") if rk.startswith("- / ") else rk, s.get("note") or ""))
    arch = []
    for s in done:
        if not len(df): break
        g = df[(df.id == s["id"]) & df.tracked].sort_values(["date", "start"], ascending=False)
        if not len(g): continue
        hidden = int((df.id == s["id"]).sum() - len(g))
        arch += ["", "### %s (%d), %.2f km, %s m, %s %%%s" % (s["name"], s["id"], s["km"], _gain(s), s.get("grade_pct", "-"), " - " + s["note"] if s.get("note") else ""),
                 "| Date | Time | Rank | Pace /km | % of PR speed | % of ability | HR avg/max | Cad | Notes |", "|---|---|---|---|---|---|---|---|---|"]
        for _, r in g.iterrows():
            arch.append("| %s %s | %s | %d | %s | %s | %s | %s/%s | %s | %s |" % (r.date, r.start, _mmss(r.time_s), r["rank"], _mmss(r.pace_s), _f(r.rel_w * 100),
                        pct(r.rel_cap), _f(r.hr), _f(r.hrmax), _f(r.cad), r.flags if isinstance(r.flags, str) else ""))
        if hidden: arch.append("%d more effort(s) below the tracking threshold (%.0f%% of his running ability) not listed." % (hidden, 100 * thr))
    if arch: L += ["", "## Effort archive (tracked efforts, newest first)"] + arch
    return "\n".join(L)


# ----------------------------------------------------------------------------- DOCS (v1.7)
def doc_groups(data):
    """{file key: [segment ids]} after segments.json 'docs': 'split' = {town: key} gets its own file, every other town goes to 'other'."""
    cfg = data.get("docs") or {}; split = cfg.get("split") or {}; other = cfg.get("other", "other"); out = {}
    for s in data["segments"]:
        k = (cfg.get("run", "run") if s.get("sport") == "run" else cfg.get("indoor", "indoor") if s.get("sport") == "vride"
             else split.get(s.get("place"), other))        # v1.8: all run segments in one file [Pat 9 Dec]; v1.9: MyWhoosh segments [Pat 10 Dec]
        out.setdefault(k, []).append(s["id"])
    return out


def _splice(text, name, content):
    """Replace the block between <!-- auto:name --> and <!-- /auto:name --> (markers kept); unchanged text if the block is missing."""
    a, b = "<!-- auto:%s -->" % name, "<!-- /auto:%s -->" % name
    i, j = text.find(a), text.find(b)
    if i < 0 or j < i: return text
    return text[:i + len(a)] + "\n" + content.strip("\n") + "\n" + text[j:]


def _de(d):
    """'2026-12-05' -> '5 Dec'."""
    import datetime as _dt
    x = _dt.date.fromisoformat(d); return "%d %s" % (x.day, x.strftime("%b"))


def write_docs(df, data=None, docs_dir=None, asof=None, export_name=""):
    """v1.7: the segment docs [Pat 9 Dec: split by town, nothing removed]. Writes docs/segments_<key>.md for every group of doc_groups()
    (fully generated) and replaces the auto blocks of docs/segments.md ('status', 'files', 'll', 'obs', 'ability'). Returns {path: characters}."""
    import datetime as _dt
    data = data or load_segments(); docs_dir = docs_dir or os.path.join(HERE, "docs")
    cfg = data.get("docs") or {}; titles = cfg.get("titles") or {}
    asof = asof or _dt.datetime.now().strftime("%Y-%m-%d")
    last = df["date"].max() if len(df) else None; segs = {s["id"]: s for s in data["segments"]}
    head = "status %s, efforts to %s" % (_de(asof) + " " + asof[:4], _de(last) if last else "-")
    groups = doc_groups(data); out = {}; rows = []
    order = list((cfg.get("split") or {}).values()) + [cfg.get("other", "other"), cfg.get("run", "run"), cfg.get("indoor", "indoor")]
    if cfg.get("indoor"): groups.setdefault(cfg["indoor"], [])            # v1.9: the indoor file exists before its first segment
    for key in sorted(groups, key=lambda k: order.index(k) if k in order else 99):
        ids = set(groups[key]); S = [segs[i] for i in groups[key]]
        n = {st: sum(1 for x in S if x["status"] == st) for st in ("attempted", "ridden", "todo")}
        nf = sum(1 for x in S if x["status"] == "todo" and x.get("far"))
        g = df[df.id.isin(ids)] if len(df) else df
        n_eff = int(len(g)); n_tr = int(g["tracked"].sum()) if len(g) else 0
        mism = []
        for x in S:
            st_n = (x.get("strava_pr") or {}).get("efforts"); f_n = int((g.id == x["id"]).sum()) if len(g) else 0
            if x["status"] != "todo" and st_n is not None and st_n != f_n: mism.append("%s (Strava %d, found %d)" % (x["name"], st_n, f_n))
        towns = sorted({x.get("place") for x in S if x.get("place")}); title = titles.get(key) or ", ".join(towns)
        L = ["# Segments: %s (%s)" % (title, head), "",
             "Generated by `segments_tool.py` v2.1 from `data/segments.json` and %s: edit the data, not this file. Conventions, the ability curve, "
             "the observations and the update steps are in segments.md (same name in the Project); the other towns have their own files." % (export_name or "the newest export"),
             "%d attempted segments (%d efforts, %d tracked), %d ridden without a real effort yet, %d to do%s.%s" % (
                 n["attempted"], n_eff, n_tr, n["ridden"], n["todo"], " (%d of them far away)" % nf if nf else "",
                 " Every found effort count equals Strava's." if not mism else " Found count differs from Strava's: " + "; ".join(mism) + "."),
             ""]
        if not S:
            L = L[:3] + ["", cfg.get("empty_note", {}).get(key, "No segments yet."), ""]
        if key == cfg.get("other", "other"): L += ["Towns: " + ", ".join("%s %d" % (t, sum(1 for x in S if x.get("place") == t)) for t in towns) + ".", ""]
        k = -1; is_run = key == cfg.get("run", "run")
        if is_run:
            L += [run_md(df, data, ids), ""]
        if n["attempted"] and not is_run:
            L += ["## Attempted segments (%d)" % n["attempted"]]
            md = archive_md(df[df.id.isin(ids)] if len(df) else df, data, ids=ids)
            k = md.find("\n\n### ")
            L += [md[:k] if k >= 0 else md, ""]
        if n["ridden"] and key != cfg.get("run", "run"): L += ["## Ridden, no real effort yet (%d; counted, not tracked)" % n["ridden"], ridden_md(df, data, ids=ids), ""]
        if n["todo"] - nf and key != cfg.get("run", "run"): L += ["## Not attempted yet (%d)" % (n["todo"] - nf), todo_md(data, False, ids=ids), ""]
        if nf: L += ["## Far away (%d; more than about 30 km from home)" % nf, todo_md(data, True, ids=ids), ""]
        if n["attempted"] and k >= 0:
            L += ["## Effort archive (tracked efforts, newest first)", md[k + 2:], ""]
        path = os.path.join(docs_dir, "segments_%s.md" % key)
        open(path, "w", encoding="utf-8").write("\n".join(L).rstrip("\n") + "\n"); out[path] = len("\n".join(L))
        rows.append("| segments_%s.md | %s | %d | %d | %d (%d far) | %d / %d |" % (key, ", ".join(towns) or "-", n["attempted"], n["ridden"], n["todo"], nf, n_eff, n_tr))
    idx = os.path.join(docs_dir, "segments.md")
    if os.path.exists(idx):
        t = open(idx, encoding="utf-8").read()
        t = _splice(t, "status", "# Segments: conventions, ability and observations (%s)" % head)
        tot = {st: sum(1 for x in data["segments"] if x["status"] == st) for st in ("attempted", "ridden", "todo")}
        files = ["| File (Project and docs/) | Towns | Attempted | Ridden | To do | Efforts / tracked |", "|---|---|---|---|---|---|"] + rows + [
            "| all | %d towns | %d | %d | %d | %d / %d |" % (len({x.get("place") for x in data["segments"]}), tot["attempted"], tot["ridden"], tot["todo"],
                                                      len(df), int(df["tracked"].sum()) if len(df) else 0)]
        t = _splice(t, "files", "\n".join(files))
        LL = sorted([x for x in data["segments"] if x.get("local_legend")], key=lambda x: x["name"])      # v1.8 [Pat 9 Dec: concise, not in the rows]
        t = _splice(t, "ll", "Local Legend (Strava page, %s; his efforts in the last 90 days): %s." % (
            _de(asof), "; ".join("%s (%s, %s)" % (x["name"], x.get("place") or "-", x["local_legend"].get("efforts_90d") or "-") for x in LL) if LL else "none"))
        t = _splice(t, "obs", obs_md(df, data))
        cp_ = data.get("capability") or {}
        cap = ", ".join("%s %d W" % (("%d s" % c[0]) if c[0] < 60 else ("%d min" % (c[0] // 60)), c[1]) for c in cp_.get("points", []))
        t = _splice(t, "ability", "Ability (capability curve, %s; max of his outdoor and indoor Stages bests): %s." % (cp_.get("asof", asof), cap))
        open(idx, "w", encoding="utf-8").write(t); out[idx] = len(t)
    return out


def obs_md(df, data):
    """v1.8: the generated observation bullets of segments.md (auto block 'obs'): closest to his ability, most room, attempted without a
    tracked effort, PR dates, most ridden. Ride segments; measured power preferred (an estimate only where nothing was measured)."""
    segs = {s["id"]: s for s in data["segments"]}; L = []
    att = [s for s in data["segments"] if s["status"] == "attempted" and s.get("sport", "ride") == "ride"]
    t = df[df["tracked"] & (df["sport"] == "ride")] if len(df) else df
    best = []
    for s in att:
        g = t[t.id == s["id"]]
        if not len(g): continue
        m = g[~g["flags"].astype(str).str.contains("estimated")]
        g = m if len(m) and m["rel_cap"].notna().any() else g
        if not g["rel_cap"].notna().any(): continue
        b = g.loc[g["rel_cap"].idxmax()]; best.append((b["rel_cap"], s["name"], b["date"], b["w"], "estimated" in str(b["flags"])))
    best.sort(reverse=True)
    f = lambda x: "%s %.0f%% (%s, %s%.0f W)" % (x[1], x[0] * 100, x[2], "~" if x[4] else "", x[3])
    if best:
        L.append("- Closest to his ability (best tracked effort / capability curve): " + "; ".join(f(x) for x in best[:6]) +
                 ". These PRs need a fresh, full effort to beat.")
        L.append("- Most room: " + "; ".join(f(x) for x in sorted(best)[:8]) + ". A fresh full effort should beat these.")
    none = [s["name"] for s in att if not len(t[t.id == s["id"]])]
    if none: L.append("- Attempted, no tracked effort yet (%d; PRs from easy riding or counted only): %s." % (len(none), ", ".join(none)))
    from collections import Counter
    c = Counter((s.get("strava_pr") or {}).get("date") for s in att if (s.get("strava_pr") or {}).get("date"))
    if c: L.append("- PR dates (attempted ride segments, Strava's PR): " + ", ".join("%s %d" % (_de(d), n) for d, n in c.most_common(8)) + ".")
    n = sorted(((int((s.get("strava_pr") or {}).get("efforts") or 0), s["name"]) for s in data["segments"]), reverse=True)[:5]
    L.append("- Most ridden (Strava's effort count): " + ", ".join("%s (%d)" % (x[1], x[0]) for x in n) + ".")
    return "\n".join(L)


def write_archive(df):
    out = os.path.join(HERE, "data", "segments_archive.csv"); t = df[df["tracked"]]
    t.drop(columns=[c for c in ("key", "tracked", "fit") if c in t]).round(1).assign(wkg=t["wkg"].round(2), rel_w=t["rel_w"].round(3), rel_cap=t["rel_cap"].round(3)).to_csv(out, index=False)
    return out, len(t)


if __name__ == "__main__":
    acts = load_rides(); data = load_segments(); meta, eff = load_strava()
    # v1.8: with the synced Strava data (data/strava_efforts.csv) the archive comes from Strava's effort lists; else the ride files alone
    df = build_archive_strava(acts, data, eff) if eff is not None else build_archive(acts, data)
    n_pa = fill_pr_activity(df, data)
    if n_pa: save_segments(data); print("PR activity taken from the ride files for", n_pa, "segments")
    out, n_t = write_archive(df); t = df[df["tracked"]]
    print("written", out, len(t), "tracked efforts of", len(df))
    ex = _newest_export()
    for p_, n_ in write_docs(df, data, export_name=os.path.relpath(ex, HERE) if ex else "").items(): print("written", os.path.relpath(p_, HERE), n_, "characters")
