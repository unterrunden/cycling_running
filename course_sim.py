"""course_sim.py v1.1 (18 Dec 2026; 20 Dec: route_file, route_roads retry): wind-aware ride physics for Pat's outdoor rides and test planning.

Two halves:
  1. Calibration. Every outdoor ride with Stages power (FIT) is cut into 30-s windows of steady riding; each window gives one
     energy balance  eta * sum(P) = dKE + m g dh + Crr m g sum(v) + CdA * 0.5 rho sum((v + k w_head) |v + k w_head| v),
     with w_head the DWD station wind (Bright Sky, hourly, 10 m) projected on the riding direction and k the shelter factor
     (10 m wind -> wind at the rider). For each k on a grid, every ride gets its own CdA by least squares (clothing and position
     change); k is the value with the smallest pooled error. Meter bias (left-only Stages x 2) ends up in CdA, which is what a
     Stages-scale prediction needs.
  2. Simulation. A route (komoot GPX) is resampled to 10 m; a block list (seconds@watts) is ridden from a start km with a 1-s
     integration of the same equation, forecast winds (yr.no, DWD MOSMIX, Open-Meteo models) scaled by k, corners capped.

  python3 course_sim.py calibrate [--since 2026-09-01] [--crr 0.005] [--refresh]
  python3 course_sim.py effort FIT --at HH:MM:SS --dur 300 [--k 0.25 0.4 0.55 0.7]   # CdA that replays a section's distance
  python3 course_sim.py plan ROUTE.gpx --date 2026-12-20 --time 14:00 --start-km 15.35 \
        --blocks 300@258,300@100,1200@200,300@80,60@330 [--kits 0.55:0.438,0.55:0.352] [--roads]
        (ROUTE: a path, or a file name in the newest exports/all_routes_*.zip, e.g. "4dp v4.gpx")

Data written: data/wind_obs.csv (station observations, cache), data/aero_fit.csv (per-ride CdA at the best k and the k scan),
data/route_roads.csv (road names along routes, cache).
Calibration result (18 Dec): 30-s windows give k 0.25 (attenuated by noise); effort-level matching of the 16 Dec 3 x 5 min (same day,
kit and power, different headwinds) gives the most consistent CdA at k about 0.55 (CdA 0.44, winter kit, hoods); 1 Nov 20 min CdA 0.35
(in the drops [Pat 20 Dec], probably shorts and the jacket over a t-shirt).
Limits: hourly station winds (gusts and local shelter vary within the hour), GPS speed, barometric altitude, Crr fixed by default,
no yaw-angle effect on CdA; the fit is a calibration of this model to Pat's data, not a wind-tunnel CdA.
"""
import os, sys, json, math, csv, urllib.request, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
G = 9.81
UA = {"User-Agent": "cycling_running toolkit (github.com/unterrunden/cycling_running)"}
OBS_CSV = os.path.join(HERE, "data", "wind_obs.csv")
FIT_CSV = os.path.join(HERE, "data", "aero_fit.csv")
TZ_LOCAL = dt.timezone(dt.timedelta(hours=1))      # CET; summer time (from 28 Mar 2027) would need +2


def _cfg():
    import cp_lib as cp
    return cp.CFG


# ----------------------------------------------------------------------------- geometry
def bearing(la1, lo1, la2, lo2):
    p1, p2 = np.radians(la1), np.radians(la2); dl = np.radians(lo2 - lo1)
    y = np.sin(dl) * np.cos(p2); x = np.cos(p1) * np.sin(p2) - np.sin(p1) * np.cos(p2) * np.cos(dl)
    return (np.degrees(np.arctan2(y, x)) + 360) % 360


def hav(la1, lo1, la2, lo2):
    p1, p2 = np.radians(la1), np.radians(la2); dp = p2 - p1; dl = np.radians(lo2 - lo1)
    h = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * 6371000 * np.arcsin(np.sqrt(h))


def head_component(heading, wind_from, wind_speed):
    """Headwind component (same unit as wind_speed; negative = tailwind) for a rider heading `heading` (deg) in a wind blowing
    FROM `wind_from` (deg, meteorological)."""
    return wind_speed * np.cos(np.radians(np.asarray(heading) - np.asarray(wind_from)))


def air_density(temp_c, p_msl_hpa=1013.25, alt_m=80.0):
    p = p_msl_hpa * 100 * math.exp(-alt_m / 8434.0)
    return p / (287.05 * (temp_c + 273.15))


# ----------------------------------------------------------------------------- rides
_RIDES = {}


def load_ride(path):
    """1-Hz arrays from a FIT (Edge, Stages): t (epoch s), lat, lon, v (m/s), h (m, barometric), P (W, NaN if missing), gap
    (True where the record before is not exactly 1 s earlier). Cached per path for the session."""
    if path not in _RIDES: _RIDES[path] = _load_ride(path)
    return _RIDES[path]


def _load_ride(path):
    import fitparse
    rows = []
    for m in fitparse.FitFile(path).get_messages("record"):
        g = m.get_value
        ts = g("timestamp"); la = g("position_lat"); lo = g("position_long")
        if ts is None or la is None or lo is None: continue
        v = g("enhanced_speed"); v = g("speed") if v is None else v
        h = g("enhanced_altitude"); h = g("altitude") if h is None else h
        P = g("power")
        rows.append((ts.replace(tzinfo=dt.timezone.utc).timestamp(), la * 180 / 2 ** 31, lo * 180 / 2 ** 31,
                     np.nan if v is None else v, np.nan if h is None else h, np.nan if P is None else P))
    a = np.array(rows, float)
    if not len(a): return None
    t = a[:, 0]
    return dict(t=t, lat=a[:, 1], lon=a[:, 2], v=a[:, 3], h=a[:, 4], P=a[:, 5], gap=np.r_[True, np.diff(t) != 1])


def _smooth(x, n):
    if n <= 1: return x
    k = np.ones(n) / n; xp = np.pad(x, (n // 2, n - 1 - n // 2), mode="edge")
    return np.convolve(xp, k, mode="valid")


def ride_heading(r, span=5):
    """Heading (deg) from positions `span` s apart (centred), so GPS jitter at low speed matters less."""
    n = len(r["t"]); i0 = np.clip(np.arange(n) - span, 0, n - 1); i1 = np.clip(np.arange(n) + span, 0, n - 1)
    return bearing(r["lat"][i0], r["lon"][i0], r["lat"][i1], r["lon"][i1])


# ----------------------------------------------------------------------------- station observations (Bright Sky = DWD)
def _get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as f:
        return json.loads(f.read().decode())


def _read_obs():
    if not os.path.exists(OBS_CSV): return []
    with open(OBS_CSV, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def station_obs(lat, lon, t0, t1, refresh=False):
    """Hourly DWD observations (Bright Sky 'historical' / 'synop') around a point for epoch range t0..t1 (+-1 h), cached in
    data/wind_obs.csv. Returns a list of dicts: ts (epoch, the observation time), temp, p_msl, wind (km/h), wdir, gust, station."""
    key = "%.2f,%.2f" % (lat, lon)
    d0 = dt.datetime.fromtimestamp(t0 - 3600, TZ_LOCAL); d1 = dt.datetime.fromtimestamp(t1 + 3600, TZ_LOCAL)
    want = set()
    x = d0.replace(minute=0, second=0, microsecond=0)
    while x <= d1:
        want.add(x.strftime("%Y-%m-%d %H")); x += dt.timedelta(hours=1)
    cache = [r for r in _read_obs() if r["key"] == key]
    have = {r["hour"] for r in cache}
    if refresh or not want <= have:
        u = ("https://api.brightsky.dev/weather?lat=%.2f&lon=%.2f&date=%s&last_date=%s&tz=Europe/Berlin"
             % (lat, lon, d0.strftime("%Y-%m-%dT%H:00%%2B01:00"), d1.strftime("%Y-%m-%dT%H:00%%2B01:00")))
        d = _get(u); src = {s["id"]: s for s in d.get("sources", [])}
        new = []
        for w in d.get("weather", []):
            ts = dt.datetime.fromisoformat(w["timestamp"]).astimezone(TZ_LOCAL)
            s = src.get(w.get("source_id"), {})
            new.append(dict(key=key, hour=ts.strftime("%Y-%m-%d %H"), temp=w.get("temperature"), p_msl=w.get("pressure_msl"),
                            wind=w.get("wind_speed"), wdir=w.get("wind_direction"), gust=w.get("wind_gust_speed"),
                            station="%s %s" % (s.get("dwd_station_id", ""), s.get("station_name", "")),
                            kind=s.get("observation_type", "")))
        allr = [r for r in _read_obs() if not (r["key"] == key and r["hour"] in {n["hour"] for n in new})] + new
        allr.sort(key=lambda r: (r["key"], r["hour"]))
        os.makedirs(os.path.dirname(OBS_CSV), exist_ok=True)
        with open(OBS_CSV, "w", newline="", encoding="utf-8") as f:
            wr = csv.DictWriter(f, fieldnames=["key", "hour", "temp", "p_msl", "wind", "wdir", "gust", "station", "kind"])
            wr.writeheader(); wr.writerows(allr)
        cache = [r for r in allr if r["key"] == key]
    out = []
    for r in cache:
        if r["hour"] not in want: continue
        f = lambda k: (None if r[k] in ("", None, "None") else float(r[k]))
        ts = dt.datetime.strptime(r["hour"], "%Y-%m-%d %H").replace(tzinfo=TZ_LOCAL).timestamp()
        out.append(dict(ts=ts, temp=f("temp"), p_msl=f("p_msl"), wind=f("wind"), wdir=f("wdir"), gust=f("gust"), station=r["station"]))
    return sorted(out, key=lambda o: o["ts"])


def wind_at(obs, t):
    """Wind (speed km/h, from-direction deg) at epoch times t, interpolated as vectors between hourly observations."""
    ts = np.array([o["ts"] for o in obs if o["wind"] is not None and o["wdir"] is not None])
    W = np.array([o["wind"] for o in obs if o["wind"] is not None and o["wdir"] is not None])
    D = np.radians([o["wdir"] for o in obs if o["wind"] is not None and o["wdir"] is not None])
    u = np.interp(t, ts, W * np.sin(D)); v = np.interp(t, ts, W * np.cos(D))
    return np.hypot(u, v), (np.degrees(np.arctan2(u, v)) + 360) % 360


# ----------------------------------------------------------------------------- calibration
def ride_windows(r, obs, win=30, mass=None, eta=None, vmin=4.5, max_turn=35.0):
    """Cut a ride into `win`-s windows of continuous, steady riding; returns dict of per-window arrays for the energy balance."""
    c = _cfg(); mass = mass or c["mass"]; eta = eta or c["eta"]
    n = len(r["t"])
    v = _smooth(np.nan_to_num(r["v"], nan=0.0), 3); h = _smooth(np.nan_to_num(r["h"], nan=np.nanmean(r["h"])), 9)
    hd = ride_heading(r)
    W, Wd = wind_at(obs, r["t"])
    temp = np.interp(r["t"], [o["ts"] for o in obs], [o["temp"] if o["temp"] is not None else 8.0 for o in obs])
    pms = np.interp(r["t"], [o["ts"] for o in obs], [o["p_msl"] if o["p_msl"] is not None else 1013.0 for o in obs])
    rho = np.array([air_density(a, b, hh) for a, b, hh in zip(temp, pms, h)])
    wh = head_component(hd, Wd, W) / 3.6                     # m/s, at 10 m
    out = {k: [] for k in ("E", "dKE", "dPE", "S1", "Pm", "vm", "whm", "hd", "t0", "rho")}
    i = 1
    while i + win < n:
        sl = slice(i, i + win)
        ok = (not r["gap"][i + 1:i + win].any()) and np.isfinite(r["P"][sl]).all() and (v[sl] > vmin).all()
        if ok:
            d_turn = np.abs(((np.diff(hd[sl]) + 180) % 360) - 180).sum()
            decel_coast = ((np.diff(v[sl]) < -0.35) & (r["P"][sl][1:] < 5)).any()      # braking likely
            if d_turn <= max_turn and not decel_coast:
                out["E"].append(eta * np.sum(r["P"][sl])); out["Pm"].append(np.mean(r["P"][sl]))
                v0, v1 = v[i - 1], v[i + win - 1]
                out["dKE"].append(0.5 * (mass + 1.5) * (v1 ** 2 - v0 ** 2))
                out["dPE"].append(mass * G * (h[i + win - 1] - h[i - 1]))
                out["S1"].append(np.sum(v[sl])); out["vm"].append(np.mean(v[sl])); out["whm"].append(np.mean(wh[sl]))
                out["hd"].append(hd[i + win // 2]); out["t0"].append(r["t"][i]); out["rho"].append(np.mean(rho[sl]))
                out.setdefault("_v", []).append(v[sl].copy()); out.setdefault("_wh", []).append(wh[sl].copy())
                out.setdefault("_rho", []).append(rho[sl].copy())
            i += win
        else:
            i += 5
    return out


def aero_term(w, k):
    """sum over each window of 0.5 rho (v + k wh)|v + k wh| v."""
    return np.array([np.sum(0.5 * rr * (vv + k * ww) * np.abs(vv + k * ww) * vv) for vv, ww, rr in zip(w["_v"], w["_wh"], w["_rho"])])


def calibrate(rides, k_grid=np.round(np.arange(0.0, 1.21, 0.05), 2), crr=0.005, mass=None, trim=0.10):
    """rides: list of (label, windows). Returns (best_k, table per k, per-ride CdA at best k, residual sd in W)."""
    c = _cfg(); mass = mass or c["mass"]
    scan = []
    for k in k_grid:
        sse = 0.0; nn = 0; per = []
        for lab, w in rides:
            if len(w["E"]) < 20: continue
            E = np.array(w["E"]); y = E - np.array(w["dKE"]) - np.array(w["dPE"]) - crr * mass * G * np.array(w["S1"])
            A = aero_term(w, k)
            cda = float(np.sum(A * y) / np.sum(A * A))
            res = (y - cda * A) / 30.0                               # W per window (30 s)
            if trim:                                                  # refit without the worst windows (traffic, braking, gusts)
                keep = np.abs(res) <= np.quantile(np.abs(res), 1 - trim)
                cda = float(np.sum(A[keep] * y[keep]) / np.sum(A[keep] * A[keep])); res = (y[keep] - cda * A[keep]) / 30.0
            sse += float(np.sum(res ** 2)); nn += len(res); per.append((lab, cda, float(np.sqrt(np.mean(res ** 2))), len(res)))
        scan.append((float(k), math.sqrt(sse / nn), per))
    best = min(scan, key=lambda s: s[1])
    return best[0], [(k, s) for k, s, _ in scan], best[2]


def outdoor_rides(since="2026-09-01"):
    """(label, path) for every outdoor ride with a FIT in tests/ or the newest export (via data/session_context.csv)."""
    import pandas as pd, zipfile, gzip, glob
    import cp_lib as cp
    d = pd.read_csv(os.path.join(HERE, "data", "session_context.csv"), dtype=str, keep_default_na=False)
    d = d[(d.kind == "ride") & (d.file != "") & (d.date >= since)]
    ex = sorted(glob.glob(os.path.join(HERE, "exports", "strava_export_*.zip")), key=cp.date_key)
    z = zipfile.ZipFile(ex[-1]) if ex else None
    cache = os.path.join(HERE, ".cache", "rides"); os.makedirs(cache, exist_ok=True)
    out = []
    for _, r in d.iterrows():
        f = r.file
        if f.startswith("export:"):
            if z is None: continue
            name = f.split(":", 1)[1]; dst = os.path.join(cache, "%s_%s.fit" % (r.date, r.id))
            if not os.path.exists(dst):
                try:
                    raw = z.read(name)
                except KeyError:
                    continue
                open(dst, "wb").write(gzip.decompress(raw) if name.endswith(".gz") else raw)
            out.append(("%s %s" % (r.date, r.id), dst))
        else:
            out.append(("%s %s" % (r.date, r.id), os.path.join(HERE, f)))
    return out


def calibrate_all(since="2026-09-01", crr=0.005, refresh=False, verbose=True):
    rides = []
    for lab, path in outdoor_rides(since):
        r = load_ride(path)
        if r is None or np.isfinite(r["P"]).mean() < 0.8: continue
        la, lo = float(np.nanmedian(r["lat"])), float(np.nanmedian(r["lon"]))
        obs = station_obs(round(la, 2), round(lo, 2), r["t"][0], r["t"][-1], refresh=refresh)
        if len(obs) < 2: continue
        w = ride_windows(r, obs)
        meanw = np.mean([o["wind"] for o in obs if o["wind"] is not None])
        rides.append((lab, w)); w["_meanwind"] = meanw; w["_station"] = obs[0]["station"]
        if verbose: print("  %s: %d windows, station %s, wind %.1f km/h" % (lab, len(w["E"]), obs[0]["station"], meanw))
    k, scan, per = calibrate(rides, crr=crr)
    return k, scan, per, rides


def save_fit(k, scan, per, rides, crr):
    meta = {lab: w for lab, w in rides}
    with open(FIT_CSV, "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["# course_sim calibration %s; crr %.4f; best k %.2f; k scan: %s" % (dt.date.today().isoformat(), crr, k,
                     " ".join("%.2f:%.1f" % (a, b) for a, b in scan))])
        wr.writerow(["ride", "cda", "resid_sd_W", "windows", "mean_wind_kmh", "station"])
        for lab, cda, sd, n in per:
            wr.writerow([lab, "%.4f" % cda, "%.1f" % sd, n, "%.1f" % meta[lab]["_meanwind"], meta[lab]["_station"]])


def load_fit():
    """(k, crr, {ride: cda}) from data/aero_fit.csv."""
    with open(FIT_CSV, encoding="utf-8") as f:
        head = f.readline()
        k = float(head.split("best k ")[1].split(";")[0]); crr = float(head.split("crr ")[1].split(";")[0])
        rows = list(csv.DictReader(f))
    return k, crr, {r["ride"]: float(r["cda"]) for r in rows}


# ----------------------------------------------------------------------------- routes and forecasts
def route_file(name):
    """A GPX path for `name`: the path itself if it exists, else the file of that name (or glob pattern) in the newest
    exports/all_routes_<yy_mm_dd>.zip, extracted once to /tmp (20 Dec). None if not found."""
    import glob, fnmatch, zipfile, tempfile
    if os.path.exists(name): return name
    import cp_lib as cp
    zips = sorted(glob.glob(os.path.join(HERE, "exports", "all_routes_*.zip")), key=lambda p: cp.date_key(os.path.basename(p)) or (0, 0, 0))
    for z in reversed(zips):
        with zipfile.ZipFile(z) as zf:
            hits = [n for n in zf.namelist() if fnmatch.fnmatch(os.path.basename(n), name)]
            if hits:
                out = os.path.join(tempfile.gettempdir(), "course_sim_routes", os.path.basename(z)[:-4])
                zf.extract(hits[0], out); return os.path.join(out, hits[0])
    return None


def load_route(path, step=10.0, smooth_m=150.0):
    """Route resampled every `step` m: s (m), lat, lon, ele (smoothed over smooth_m), heading (deg), turn (deg over +-20 m).
    `path` may also be a bare file name from the newest routes zip, e.g. "4dp v4.gpx" (route_file)."""
    import routes_tool as rt
    found = route_file(path)
    if found is None: raise FileNotFoundError("%s: not a file and not in exports/all_routes_*.zip" % path)
    path = found
    la, lo, el, _ = rt.parse(path)
    la, lo = np.array(la, float), np.array(lo, float)
    el = np.array(el, float) if len(el) == len(la) else np.zeros(len(la))
    return route_from_points(la, lo, el, step, smooth_m, os.path.basename(path))


def route_from_points(la, lo, el, step=10.0, smooth_m=150.0, name="track"):
    """Resample a polyline (e.g. a ride's own GPS track with barometric altitude) like load_route."""
    la, lo, el = np.asarray(la, float), np.asarray(lo, float), np.asarray(el, float)
    d = np.r_[0, np.cumsum(hav(la[:-1], lo[:-1], la[1:], lo[1:]))]
    keep = np.r_[True, np.diff(d) > 0.01]; la, lo, el, d = la[keep], lo[keep], el[keep], d[keep]
    s = np.arange(0, d[-1], step)
    LA, LO, EL = np.interp(s, d, la), np.interp(s, d, lo), np.interp(s, d, el)
    EL = _smooth(EL, max(1, int(smooth_m / step)))
    hd = np.r_[bearing(LA[:-1], LO[:-1], LA[1:], LO[1:]), 0.0]; hd[-1] = hd[-2]
    n2 = max(1, int(20 / step))
    i0 = np.clip(np.arange(len(s)) - n2, 0, len(s) - 1); i1 = np.clip(np.arange(len(s)) + n2, 0, len(s) - 2)
    turn = np.abs(((hd[i1] - hd[i0]) + 180) % 360 - 180)
    return dict(s=s, lat=LA, lon=LO, ele=EL, hd=hd, turn=turn, name=name)


def replay(path, t_from, t_to, k=None, cda=None, crr=None, smooth_m=60.0):
    """Ride the measured power of a ride section (epoch t_from..t_to) through the model along the ride's own track, with the
    station wind of that day. Returns (actual km, modelled km, per-km table [(km, actual s, model s, headwind km/h)])."""
    k0, crr0, cdas = load_fit() if os.path.exists(FIT_CSV) else (0.25, 0.005, {})
    k = k0 if k is None else k; crr = crr0 if crr is None else crr; cda = cda or 0.45
    r = load_ride(path); m = (r["t"] >= t_from) & (r["t"] <= t_to)
    idx = np.where(m)[0]; i0 = max(0, idx[0] - 30); i1 = min(len(r["t"]) - 1, idx[-1] + 600)
    route = route_from_points(r["lat"][i0:i1], r["lon"][i0:i1], np.nan_to_num(r["h"][i0:i1], nan=np.nanmean(r["h"])), 10.0, smooth_m)
    d_act = np.r_[0, np.cumsum(hav(r["lat"][i0:i1 - 1], r["lon"][i0:i1 - 1], r["lat"][i0 + 1:i1], r["lon"][i0 + 1:i1]))]
    off = idx[0] - i0; x0 = d_act[off] / 1000
    obs = station_obs(round(float(np.median(r["lat"][m])), 2), round(float(np.median(r["lon"][m])), 2), t_from, t_to)
    W = lambda t: (*wind_at(obs, np.array([t])), )
    wf = lambda t: (float(W(t)[0][0]), float(W(t)[1][0]), float(np.interp(t, [o["ts"] for o in obs], [o["temp"] or 8 for o in obs])))
    P = np.nan_to_num(r["P"][idx], nan=0.0)
    blocks = [(1, p) for p in P]
    v0 = float(np.nan_to_num(r["v"][idx[0]], nan=8.0))
    res = simulate(route, blocks, x0, r["t"][idx[0]], wf, k, cda, crr, v0=v0, corner_caps=())
    km_model = np.array([b["km1"] for b in res]) - x0
    km_act = (d_act[off:off + len(idx)] - d_act[off]) / 1000
    tab = []
    for kk in range(1, int(km_act[-1]) + 1):
        ta = float(np.interp(kk, km_act, np.arange(len(km_act)))); tm = float(np.interp(kk, km_model, np.arange(len(km_model))))
        heads = [b["head"] for b in res][int(max(0, ta - 60)):int(ta)]
        tab.append((kk, ta, tm, float(np.mean(heads)) if heads else float("nan")))
    return float(km_act[-1]), float(km_model[-1]), tab


def forecast_wind(lat, lon, date, sources="all"):
    """{source: {hour 'YYYY-mm-dd HH': (wind km/h, from deg, temp C, gust)}} for the date, from weather_tool's sources."""
    import weather_tool as wt
    out = {}
    try:
        y, _ = wt.yr(lat, lon); out["yr.no"] = {h: (v["wind"], v["wdir"], v["T"], v["gust"]) for h, v in y.items() if h.startswith(date)}
    except Exception as e:
        print("  yr.no failed:", e)
    try:
        d, _ = wt.dwd(lat, lon, date, date); out["DWD MOSMIX"] = {h: (v["wind"], v["wdir"], v["T"], v["gust"]) for h, v in d.items()}
    except Exception as e:
        print("  DWD failed:", e)
    try:
        models = ["icon_seamless", "ecmwf_ifs025", "gfs_seamless"] if sources == "all" else ["icon_seamless", "ecmwf_ifs025"]
        om = wt.openmeteo(lat, lon, date, date, models)
        for m in models:
            out["Open-Meteo " + m.split("_")[0].upper()] = {h: (v["wind"], v["wdir"], v["T"], v["gust"]) for h, v in om[m].items()}
    except Exception as e:
        print("  Open-Meteo failed:", e)
    return {k: {h: x for h, x in v.items() if x[0] is not None and x[1] is not None} for k, v in out.items()}


def wind_fn(series, date):
    """Function epoch -> (speed km/h, from deg, temp C) from an hourly series {hour: (w, dir, T, gust)}."""
    hs = sorted(series)
    ts = np.array([dt.datetime.strptime(h, "%Y-%m-%d %H").replace(tzinfo=TZ_LOCAL).timestamp() for h in hs])
    W = np.array([series[h][0] for h in hs], float); D = np.radians([series[h][1] for h in hs]); T = np.array([series[h][2] or 8.0 for h in hs], float)
    u, v = W * np.sin(D), W * np.cos(D)
    def f(t):
        uu, vv = np.interp(t, ts, u), np.interp(t, ts, v)
        return float(np.hypot(uu, vv)), float((np.degrees(np.arctan2(uu, vv)) + 360) % 360), float(np.interp(t, ts, T))
    return f


# ----------------------------------------------------------------------------- simulation
def simulate(route, blocks, start_km, t_start, wind, k, cda, crr=0.005, mass=None, eta=None, v0=None, corner_caps=((60, 7.0), (100, 5.0)),
             p_msl=1015.0):
    """Ride `blocks` [(seconds, watts), ...] from start_km on `route` (load_route) starting at epoch t_start.
    wind: function epoch -> (km/h, from deg, temp C) at 10 m, or None. Speed caps (m/s) where the route turns more than the
    given degrees within +-20 m. Returns a list of dicts per block: start/end km, average km/h, average headwind at the rider (km/h)."""
    c = _cfg(); mass = mass or c["mass"]; eta = eta or c["eta"]; m_eff = mass + 1.5
    s_max = route["s"][-1]; x = start_km * 1000.0; t = t_start
    def at(xx, arr): return float(np.interp(xx, route["s"], arr))
    def grade(xx): return (at(xx + 25, route["ele"]) - at(xx - 25, route["ele"])) / 50.0
    hs, hc = np.sin(np.radians(route["hd"])), np.cos(np.radians(route["hd"]))
    def head(xx): return float(np.degrees(np.arctan2(np.interp(xx, route["s"], hs), np.interp(xx, route["s"], hc))) % 360)
    def forces(v, xx, tt):
        if wind is None: wh, rho = 0.0, 1.25
        else:
            W, D, T = wind(tt); wh = k * head_component(head(xx), D, W) / 3.6; rho = air_density(T, p_msl, at(xx, route["ele"]))
        va = v + wh
        return 0.5 * rho * cda * va * abs(va) + crr * mass * G + mass * G * grade(xx), wh
    if v0 is None:                                            # steady speed for the first block's power at the start
        P0 = blocks[0][1]; v = 8.0
        for _ in range(60):
            F, _ = forces(v, x, t); v = max(2.0, v + 0.3 * (eta * P0 / v - F) / max(F, 5.0))
    else:
        v = v0
    res = []
    for dur, P in blocks:
        x0 = x; whs = []; vs = []
        for _ in range(int(dur)):
            F, wh = forces(v, x, t)
            a = (eta * P / max(v, 1.0) - F) / m_eff
            v = max(1.5, v + a)
            turn = at(x, route["turn"])
            for deg, cap in corner_caps:
                if turn >= deg: v = min(v, cap)
            x = min(s_max, x + v); t += 1; whs.append(wh * 3.6); vs.append(v * 3.6)
        res.append(dict(P=P, dur=dur, km0=x0 / 1000, km1=x / 1000, kmh=float(np.mean(vs)), head=float(np.mean(whs)), v_end=v * 3.6))
    return res


def match_cda(path, t_from, t_to, k=None, crr=None, lo=0.25, hi=0.70):
    """CdA at which the replayed section covers exactly the measured distance (bisection); the effort-specific CdA for planning."""
    for _ in range(22):
        mid = 0.5 * (lo + hi); a, m, _ = replay(path, t_from, t_to, k=k, cda=mid, crr=crr)
        if m > a: lo = mid
        else: hi = mid
    return 0.5 * (lo + hi)


def turns_near(route, km0, km1, min_deg=45.0):
    """Turns (km, degrees) on the route between km0 and km1."""
    m = (route["s"] >= km0 * 1000) & (route["s"] <= km1 * 1000) & (route["turn"] >= min_deg)
    idx = np.where(m)[0]; out = []
    for i in idx:
        if out and route["s"][i] / 1000 - out[-1][0] < 0.05:
            if route["turn"][i] > out[-1][1]: out[-1] = (out[-1][0], float(route["turn"][i]))
            continue
        out.append((float(route["s"][i] / 1000), float(route["turn"][i])))
    return out


# ----------------------------------------------------------------------------- road names (OpenStreetMap / Nominatim)
ROADS_CSV = os.path.join(HERE, "data", "route_roads.csv")


def route_roads(route, kms, refresh=False):
    """{km: (ref, road, place)} for points on a route, from Nominatim reverse geocoding (1 request per second, cached in
    data/route_roads.csv by route name and km rounded to 0.1)."""
    import time
    rows = []
    if os.path.exists(ROADS_CSV):
        with open(ROADS_CSV, newline="", encoding="utf-8") as f: rows = list(csv.DictReader(f))
    have = {(r["route"], r["km"]): r for r in rows}
    out = {}; dirty = False
    for km in kms:
        key = (route["name"], "%.1f" % km)
        if key not in have or refresh:
            i = int(np.argmin(np.abs(route["s"] - km * 1000)))
            u = ("https://nominatim.openstreetmap.org/reverse?lat=%.5f&lon=%.5f&format=jsonv2&zoom=17&namedetails=1&extratags=1"
                 % (route["lat"][i], route["lon"][i]))
            err = None
            for attempt in range(2):                                   # 20 Dec: one retry; errors are never cached
                try:
                    d = _get(u); a = d.get("address", {}); nd = d.get("namedetails") or {}; et = d.get("extratags") or {}
                    have[key] = dict(route=key[0], km=key[1], ref=nd.get("ref") or et.get("ref") or "", road=a.get("road", ""),
                                     place=a.get("village") or a.get("town") or a.get("suburb") or a.get("hamlet") or "", kind=d.get("type", ""))
                    dirty = True; err = None; break
                except Exception as e:
                    err = e; time.sleep(3)
            time.sleep(1.1)
            if err is not None:
                out[km] = ("?", str(err)[:30], ""); continue
        r = have[key]; out[km] = (r["ref"], r["road"], r["place"])
    if dirty:
        with open(ROADS_CSV, "w", newline="", encoding="utf-8") as f:
            wr = csv.DictWriter(f, fieldnames=["route", "km", "ref", "road", "place", "kind"]); wr.writeheader()
            wr.writerows(sorted(have.values(), key=lambda r: (r["route"], float(r["km"]))))
    return out


def road_at(route, km):
    """Nearest cached road (ref or name) for a km on a route, or '' (no network call)."""
    if not os.path.exists(ROADS_CSV): return ""
    with open(ROADS_CSV, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["route"] == route["name"]]
    if not rows: return ""
    r = min(rows, key=lambda r: abs(float(r["km"]) - km))
    return r["ref"] or r["road"]


# ----------------------------------------------------------------------------- planning tables
def plan_table(route, blocks, start_km, t_start, forecasts, kits, date):
    """End km of every block for every (forecast source, kit). kits: {label: (k, cda)}. Returns rows of dicts."""
    rows = []
    for src, ser in forecasts.items():
        wf = wind_fn(ser, date)
        for kl, (k, cda) in kits.items():
            r = simulate(route, blocks, start_km, t_start, wf, k, cda)
            W, D, T = wf(t_start)
            rows.append(dict(src=src, kit=kl, wind=W, wdir=D, ends=[b["km1"] for b in r], kmh=[b["kmh"] for b in r],
                             head=[b["head"] for b in r]))
    return rows


# ----------------------------------------------------------------------------- CLI
def _parse_blocks(s):
    return [(float(b.split("@")[0]), float(b.split("@")[1])) for b in s.split(",")]


def _parse_kits(s):
    """'0.55:0.438,0.55:0.352' -> {'k .55 / CdA .438': (0.55, 0.438), ...}"""
    out = {}
    for x in s.split(","):
        k, c = (float(v) for v in x.split(":")); out["k %.2f / CdA %.3f" % (k, c)] = (k, c)
    return out


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    c1 = sub.add_parser("calibrate"); c1.add_argument("--since", default="2026-09-01"); c1.add_argument("--crr", type=float, default=0.005)
    c1.add_argument("--refresh", action="store_true")
    c2 = sub.add_parser("effort"); c2.add_argument("fit"); c2.add_argument("--at", required=True, help="local start HH:MM:SS")
    c2.add_argument("--dur", type=float, required=True); c2.add_argument("--k", type=float, nargs="+", default=[0.25, 0.40, 0.55, 0.70])
    c3 = sub.add_parser("plan"); c3.add_argument("route"); c3.add_argument("--date", required=True)
    c3.add_argument("--time", default="13:00", help="local time of the first block"); c3.add_argument("--start-km", type=float, required=True)
    c3.add_argument("--blocks", required=True, help="seconds@watts,... e.g. 1200@200,300@80,60@330")
    c3.add_argument("--kits", default="0.55:0.438,0.55:0.352", help="k:CdA pairs (effort-matched; see coach_notes section 6)")
    c3.add_argument("--sources", default="all"); c3.add_argument("--roads", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "calibrate":
        k, scan, per, rides = calibrate_all(a.since, a.crr, a.refresh)
        save_fit(k, scan, per, rides, a.crr)
        print("best k %.2f; pooled residual by k: %s" % (k, " ".join("%.2f:%.1f" % s for s in scan)))
        for lab, cda, sd, n in per: print("  %s  CdA %.3f  resid %.1f W  (%d windows)" % (lab, cda, sd, n))
    elif a.cmd == "effort":
        r = load_ride(a.fit)
        day = dt.datetime.fromtimestamp(r["t"][0], TZ_LOCAL).date()
        hh, mm, ss = (int(x) for x in a.at.split(":"))
        t0 = dt.datetime(day.year, day.month, day.day, hh, mm, ss, tzinfo=TZ_LOCAL).timestamp(); t1 = t0 + a.dur
        m = (r["t"] >= t0) & (r["t"] <= t1)
        print("%s %s-%s: %.0f W, %.1f km/h" % (os.path.basename(a.fit), a.at, dt.datetime.fromtimestamp(t1, TZ_LOCAL).strftime("%H:%M:%S"),
                                              np.nanmean(r["P"][m]), np.nanmean(r["v"][m]) * 3.6))
        for k in a.k: print("  k %.2f: CdA %.3f" % (k, match_cda(a.fit, t0, t1, k=k)))
    elif a.cmd == "plan":
        route = load_route(a.route); blocks = _parse_blocks(a.blocks); kits = _parse_kits(a.kits)
        lat, lon = float(np.median(route["lat"])), float(np.median(route["lon"]))
        fc = forecast_wind(round(lat, 2), round(lon, 2), a.date, a.sources)
        hh, mm = (int(x) for x in a.time.split(":"))
        t0 = dt.datetime.strptime(a.date, "%Y-%m-%d").replace(tzinfo=TZ_LOCAL).timestamp() + hh * 3600 + mm * 60
        rows = plan_table(route, blocks, a.start_km, t0, fc, kits, a.date)
        print("route %s (%.2f km), start km %.2f at %s; blocks %s" % (route["name"], route["s"][-1] / 1000, a.start_km, a.time, a.blocks))
        for r in rows:
            print("  %-20s %-20s wind %4.1f km/h from %3.0f: ends %s" % (r["src"], r["kit"], r["wind"], r["wdir"],
                  " -> ".join("%.2f" % e for e in r["ends"])))
        print("summary (all sources and kits): block end km min-max (median)")
        ends = np.array([r["ends"] for r in rows])
        names = []
        for j, (dur, P) in enumerate(blocks):
            med = float(np.median(ends[:, j])); names.append(med)
            print("  block %d (%d s at %d W): %.2f-%.2f (%.2f)  %s" % (j + 1, dur, P, ends[:, j].min(), ends[:, j].max(), med, road_at(route, med)))
        if a.roads:
            kms = sorted({round(x, 1) for x in np.r_[ends.min(0), ends.max(0), names]})
            for km, (ref, road, place) in route_roads(route, kms).items(): print("  km %.1f: %s %s (%s)" % (km, ref, road, place))
        for km, deg in turns_near(route, a.start_km, float(ends.max()) + 1.0, 45): print("  turn at km %.2f: %.0f deg" % (km, deg))
    else:
        ap.print_help()


if __name__ == "__main__":
    main(sys.argv[1:])
