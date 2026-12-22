#!/usr/bin/env python3
"""routes_tool.py (v4, 2026-12-22) - route geometry for the 'cycling | running' project (komoot / Strava GPX, or a ride FIT; needs numpy).

Python:  from routes_tool import analyse, stretches, moderate_bends, loop_closure, elevation_diag, compare_routes, route_entry_md, wind_rel, compass,
                              route_time, route_overlap, shortcuts, near_places   (v3: time model, overlap with other routes, cut options, refill places)
                              route_path, route_list, climbs, route_card          (v4: routes by name from the routes zip, climb list, one-page card)
CLI:     python3 routes_tool.py [DIR]                    table of every route in DIR (default: the newest exports/all_routes_<yy_mm_dd>.zip)
         python3 routes_tool.py --compare A.gpx B.gpx    differences between two versions of a route
         python3 routes_tool.py --diag FILE.gpx          elevation / data-quality diagnostics
         python3 routes_tool.py --entry FILE.gpx [ID]    markdown entry for routes_and_courses.md
         python3 routes_tool.py --time FILE.gpx [W]      moving-time estimate at W (default 120) with the calibrated model
         python3 routes_tool.py --climbs FILE.gpx        climbs (start km, length, gain, mean and steepest-200 m grade)       (v4)
         python3 routes_tool.py --card FILE.gpx [W]      totals, climbs, Strava segments on the route (direction, status, PR), time at W   (v4)
  FILE can be a path or the bare name of a route in the routes zip ('4dp v4', 'century', 'schlosspark 900 m loop'; v4).
Method notes (validated on the 4DP loop: 17 turns with merge_km=0.35 as in the first chat, 19 without; positions/angles within 1-8 degrees):
  * route resampled every 20 m; a sharp turn = heading change >= 55 degrees between the 100 m before and the 100 m after (win);
  * merge_km > 0 merges turns closer than that (keeps the larger angle): merge_km=0.35 reproduces the first chat's counts;
  * elevation is smoothed over 60 m with EDGE padding (zero padding once created fake climbs at every route start) and counted with 2 m hysteresis;
    komoot elevation is noisy, so ascent is only +-10% and the steepest-500 m grade is the safer climb figure;
  * climbs (v4): a rise ended by a drop of 4 m below its top or a flat 300 m, trimmed to its core (first to last 100 m at 1 % or more),
    kept when the core gains at least 12 m at a mean of 2 % or more;
    checked against Strava's segment figures for the climbs the routes share with segments (selfcheck);
  * komoot GPX has no surface, crossing or traffic-light data: counts of turns only say how often the road bends.
"""
import re, glob, os, math
import numpy as np
R = 6371000.0
HOME = (50.8438, 6.8942)   # start of the 4dp loop, near home
COMP = ['N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE', 'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW']


def parse(path):
    """GPX -> (lat, lon, ele, name) arrays; reads track points (<trkpt>) or route points (<rtept>), lat/lon in either order.
    v3: a FIT / FIT.GZ ride works too (positions of the recorded track via cp_lib.load_activity; name = file name)."""
    if not os.path.exists(path):                           # v4: a bare route name from the newest routes zip
        q = route_path(path)
        if q is None: raise FileNotFoundError('%s: no such file and no route of that name in %s' % (path, _newest_zip() or 'exports/ (no routes zip)'))
        path = q
    if path.lower().endswith(('.fit', '.fit.gz')):
        import cp_lib as cp
        a, ex, tl = cp.load_activity(path); ok = np.isfinite(a[:, 1]) & np.isfinite(a[:, 2])
        if ok.sum() < 2: raise ValueError('%s: no GPS positions (indoor file?)' % path)
        return a[ok, 1], a[ok, 2], a[ok, 3], os.path.basename(path)
    txt = open(path, encoding='utf-8').read()
    tag = 'trkpt' if '<trkpt' in txt else 'rtept'          # komoot track export (<trk>) or route export (<rte>, 'komootGPXport')
    pts = re.findall(r'<%s[^>]*lat="(-?[\d.]+)"[^>]*lon="(-?[\d.]+)"[^>]*>(.*?)</%s>' % (tag, tag), txt, re.S)
    if not pts:   # lon before lat
        pts = [(b, a, c) for a, b, c in re.findall(r'<%s[^>]*lon="(-?[\d.]+)"[^>]*lat="(-?[\d.]+)"[^>]*>(.*?)</%s>' % (tag, tag), txt, re.S)]
    if len(pts) < 2:
        raise ValueError('%s: fewer than 2 track/route points found (no <trkpt> or <rtept> with lat/lon)' % path)
    la = np.array([float(p[0]) for p in pts]); lo = np.array([float(p[1]) for p in pts])
    el = np.array([float((re.search(r'<ele>(-?[\d.]+)</ele>', p[2]) or [0, 'nan'])[1]) if re.search(r'<ele>', p[2]) else np.nan for p in pts])
    name = (re.search(r'<name>(.*?)</name>', txt, re.S) or [None, ''])[1].strip()
    return la, lo, el, name


def hav(la1, lo1, la2, lo2):
    """Haversine distance in metres."""
    p1, p2 = np.radians(la1), np.radians(la2); dp = p2 - p1; dl = np.radians(lo2 - lo1)
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(a))


def bearing(la1, lo1, la2, lo2):
    """Initial bearing in degrees (0 = north)."""
    p1, p2 = np.radians(la1), np.radians(la2); dl = np.radians(lo2 - lo1)
    y = np.sin(dl) * np.cos(p2); x = np.cos(p1) * np.sin(p2) - np.sin(p1) * np.cos(p2) * np.cos(dl)
    return (np.degrees(np.arctan2(y, x)) + 360) % 360


def compass(b):
    """16-point compass name of a heading in degrees."""
    return COMP[int((b + 11.25) // 22.5) % 16]


def wind_rel(heading, wind_from):
    """Relation of a wind coming FROM `wind_from` (deg; south = 180, west = 270) to a ride heading: headwind ... tailwind."""
    c = math.cos(math.radians(heading - wind_from))
    if c >= 0.7: return 'headwind'
    if c >= 0.35: return 'quartering headwind'
    if c > -0.35: return 'crosswind'
    if c > -0.7: return 'quartering tailwind'
    return 'tailwind'


def _cmean(x):
    return np.degrees(np.angle(np.mean(np.exp(1j * np.radians(x)))))


def analyse(path, step=20.0, thr=55.0, win=100.0, merge_km=0.0):
    """Geometry of one route. Returns dict: name, km, asc, dsc, start, end, close_m, home_km, turns [(km, degrees)], longest_km (longest stretch without a turn),
    maxgrade (steepest 500 m window, %), mingrade, ele_min, ele_max, and the resampled arrays rla, rlo, rel (smoothed ele), s (m), b (bearings)."""
    la, lo, el, name = parse(path)
    d = hav(la[:-1], lo[:-1], la[1:], lo[1:]); cum = np.concatenate([[0], np.cumsum(d)]); L = cum[-1]
    s = np.arange(0, L, step); rla, rlo = np.interp(s, cum, la), np.interp(s, cum, lo)
    rel = np.interp(s, cum, np.nan_to_num(el, nan=np.nanmean(el))) if np.isfinite(el).any() else np.zeros_like(s)
    k = max(1, int(60 / step)); pad = np.pad(rel, (k, k), mode='edge'); sm = np.convolve(pad, np.ones(k) / k, mode='same')[k:-k]
    asc = dsc = 0.0; ref = sm[0]
    for v in sm[1:]:
        if v - ref >= 2.0: asc += v - ref; ref = v
        elif ref - v >= 2.0: dsc += ref - v; ref = v
    w = int(500 / step); g = np.array([(sm[i + w] - sm[i]) / 500 * 100 for i in range(0, len(sm) - w)]) if len(sm) > w else np.array([0.0])
    b = bearing(rla[:-1], rlo[:-1], rla[1:], rlo[1:]); kw = int(win / step); turns = []; i = kw
    while i < len(b) - kw:
        dlt = (_cmean(b[i:i + kw]) - _cmean(b[i - kw:i]) + 180) % 360 - 180
        if abs(dlt) >= thr:
            j = i; best = (abs(dlt), i, dlt)
            while j < len(b) - kw:
                dd = (_cmean(b[j:j + kw]) - _cmean(b[j - kw:j]) + 180) % 360 - 180
                if abs(dd) < thr: break
                if abs(dd) > best[0]: best = (abs(dd), j, dd)
                j += 1
            turns.append((s[best[1]] / 1000, best[2])); i = j + kw
        else: i += 1
    if merge_km > 0:
        m = []
        for p, c in turns:
            if m and p - m[-1][0] < merge_km:
                if abs(c) > abs(m[-1][1]): m[-1] = (p, c)
            else: m.append((p, c))
        turns = m
    gaps = np.diff([0.0] + [t[0] for t in turns] + [L / 1000])
    return dict(name=name, km=L / 1000, asc=asc, dsc=dsc, start=(la[0], lo[0]), end=(la[-1], lo[-1]), close_m=float(hav(la[0], lo[0], la[-1], lo[-1])),
                home_km=float(hav(la[0], lo[0], *HOME) / 1000), turns=turns, longest_km=float(gaps.max()), maxgrade=float(g.max()), mingrade=float(g.min()),
                ele_min=float(np.nanmin(el)) if np.isfinite(el).any() else float('nan'), ele_max=float(np.nanmax(el)) if np.isfinite(el).any() else float('nan'),
                rla=rla, rlo=rlo, rel=sm, s=s, b=b)


def stretches(r, min_km=0.0, by_length=False):
    """Stretches between sharp turns of an analyse() result: list of dicts k0, k1, L (km), hd (mean heading, deg), gr (mean grade %), in route order
    (by_length=True: longest first). The first/last 50 m of each stretch are ignored for heading and grade."""
    s, b, sm = r['s'], r['b'], r['rel']; tk = [0.0] + [t[0] for t in r['turns']] + [r['km']]; out = []
    for i in range(len(tk) - 1):
        lo, hi = tk[i] * 1000, tk[i + 1] * 1000; m = (s[:-1] >= lo + 50) & (s[:-1] < hi - 50)
        if m.sum() < 5 or tk[i + 1] - tk[i] < min_km: continue
        i0 = np.searchsorted(s, lo + 50); i1 = min(np.searchsorted(s, hi - 50), len(sm) - 1)
        out.append(dict(k0=tk[i], k1=tk[i + 1], L=tk[i + 1] - tk[i], hd=float(_cmean(b[m]) % 360), gr=float((sm[i1] - sm[i0]) / max(hi - lo - 100, 1) * 100)))
    return sorted(out, key=lambda x: -x['L']) if by_length else out


def moderate_bends(path, lo=35.0, hi=55.0, **kw):
    """Bends between lo and hi degrees (the ones that are not counted as sharp turns but still cost speed): list of (km, degrees)."""
    return [(k, d) for k, d in analyse(path, thr=lo, **kw)['turns'] if abs(d) < hi]


def loop_closure(path, search_km=8.0, max_gap_m=300.0):
    """For a file that does not close (e.g. komoot export with an approach / extension): find the early point nearest to the end point.
    Returns dict join_km, gap_m, loop_km, loop_asc, loop_dsc, ext_km, loop_ele (min, max) - or {'closed': False} if nothing within max_gap_m."""
    r = analyse(path); s, la, lo, el = r['s'], r['rla'], r['rlo'], r['rel']; d_end = hav(la, lo, la[-1], lo[-1])
    j = int(np.argmin(np.where(s < search_km * 1000, d_end, 1e9)))
    if d_end[j] > max_gap_m: return {'closed': False, 'nearest_gap_m': float(d_end[j])}
    asc = dsc = 0.0; ref = el[j]
    for v in el[j + 1:]:
        if v - ref >= 2.0: asc += v - ref; ref = v
        elif ref - v >= 2.0: dsc += ref - v; ref = v
    return dict(closed=True, join_km=float(s[j] / 1000), gap_m=float(d_end[j]), loop_km=float((s[-1] - s[j]) / 1000), loop_asc=asc, loop_dsc=dsc,
                ext_km=float(s[j] / 1000), loop_ele=(float(el[j:].min()), float(el[j:].max())))


def elevation_diag(path):
    """Data-quality check of the elevation profile: NaNs, range, biggest single-point jump (km), median point spacing, start-end difference, warnings."""
    la, lo, el, name = parse(path); d = hav(la[:-1], lo[:-1], la[1:], lo[1:]); cum = np.concatenate([[0], np.cumsum(d)]); jump = np.abs(np.diff(el))
    out = dict(points=len(la), nan=int(np.isnan(el).sum()), ele_min=float(np.nanmin(el)), ele_max=float(np.nanmax(el)), first=[float(x) for x in np.round(el[:4], 0)],
               max_jump_m=float(np.nanmax(jump)), max_jump_km=float(cum[np.nanargmax(jump)] / 1000), median_step_m=float(np.median(d)), start_end_diff_m=float(el[-1] - el[0]), warnings=[])
    if out['nan']: out['warnings'].append('%d points without elevation (filled with the mean: spikes)' % out['nan'])
    if out['max_jump_m'] > 25: out['warnings'].append('single-point elevation jump of %.0f m at km %.1f (DEM spike): ascent may be inflated' % (out['max_jump_m'], out['max_jump_km']))
    if out['median_step_m'] > 80: out['warnings'].append('sparse points (median %.0f m): elevation and turn detection are coarse' % out['median_step_m'])
    return out


def compare_routes(a, b, show=True, merge_km=0.0):
    """Compare two versions of a route: totals, turn lists (matched within 0.5 km and same direction), long stretches. Returns dict with only_a / only_b turns.
    Turn positions are matched by km, so once two versions diverge in length most later turns show as unmatched: read the totals and stretches first."""
    ra, rb = analyse(a, merge_km=merge_km), analyse(b, merge_km=merge_km)
    def unmatched(x, y): return [(k, d) for k, d in x['turns'] if not any(abs(k - k2) < 0.5 and d * d2 > 0 for k2, d2 in y['turns'])]
    out = dict(only_a=unmatched(ra, rb), only_b=unmatched(rb, ra), a=ra, b=rb)
    if show:
        for tag, r in (('A', ra), ('B', rb)):
            print('%s: %.1f km, +%.0f/-%.0f m, closes %.0f m, %d turns, longest straight %.1f km' % (tag, r['km'], r['asc'], r['dsc'], r['close_m'], len(r['turns']), r['longest_km']))
            print('   stretches >= 2.5 km: ' + '; '.join('%.1f-%.1f (%.1f km, %.0f deg %s, %+.1f%%)' % (x['k0'], x['k1'], x['L'], x['hd'], compass(x['hd']), x['gr']) for x in stretches(r, 2.5)))
        print('turns only in A:', ['%.1f(%+.0f)' % t for t in out['only_a']]); print('turns only in B:', ['%.1f(%+.0f)' % t for t in out['only_b']])
    return out


def route_entry_md(cid, path, title=None, src='', note='', good='', kind='ride'):
    """Markdown entry for routes_and_courses.md following the file's template (geometry computed; surface/crossings must be added by hand)."""
    r = analyse(path); st = stretches(r, by_length=True); fmt = lambda x: '%.1f km from km %.1f heading %.0f deg (%s), %+.1f%%' % (x['L'], x['k0'], x['hd'], compass(x['hd']), x['gr'])
    L = ['### %s: %s (%s)' % (cid, title or r['name'] or os.path.basename(path), src),
         '- Type: %s, %s, %.1f km, +%.0f/-%.0f m (my 60 m smoothing, 2 m hysteresis; komoot\'s own figure differs), steepest 500 m %+.1f%%, closing gap %.0f m.' % (
             kind, 'loop' if r['close_m'] < 300 else 'point-to-point / open', r['km'], r['asc'], r['dsc'], r['maxgrade'], r['close_m']),
         '- Start: %.4f N, %.4f E (%.1f km from home); highest point %.0f m.' % (r['start'][0], r['start'][1], r['home_km'], r['ele_max']),
         '- Surface/traffic/lights: not in the GPX (check komoot before use).',
         '- Geometry: %d sharp turns (>= 55 degrees within 100 m), %.2f per km; longest straights: %s.' % (len(r['turns']), len(r['turns']) / r['km'], '; '.join(fmt(x) for x in st[:3]))]
    if st and st[0]['L'] >= 4:
        h = st[0]['hd']; L.append('- Wind (longest straight, %.1f km, heading %.0f deg): south wind = %s; west wind = %s; reversed direction flips these.' % (st[0]['L'], h, wind_rel(h, 180), wind_rel(h, 270)))
    if note: L.append('- Notes: ' + note)
    if good: L.append('- Good for: ' + good)
    L.append('- Status: GPX imported (date to add); not yet ridden as part of the plan.')
    return '\n'.join(L)


# ----------------------------------------------------------------------------- v3: TIME MODEL, OVERLAP, CUT OPTIONS, PLACES
# Calibration of the time model on Pat's recorded outdoor rides (moving time / model time at the ride's average Stages power, calm air,
# rho 1.27 (about 4 C), 4 s per sharp turn): 21 Nov 1.043 (60.4 km, 145 W), 22 Nov: see TIME_CAL_RIDES. The factor covers corners, towns,
# traffic, the Stages offset and his real CdA; re-fit it with calibrate_time() after new long rides (mean of TIME_CAL_RIDES).
TIME_CAL_RIDES = {'2026-11-21': 1.043, '2026-11-22': 1.049}     # 60.4 km at 144.7 W / 86.5 km at 131.3 W (moving-mean power, Edge files)
TIME_FACTOR = 1.046


def route_time(path_or_route, P, wind_kmh=0.0, wind_from=0.0, vmax=42.0, corner_s=4.0, factor=None, rho=1.27, **phys):
    """Moving-time estimate (s) for a route at constant pedal power P (W, Stages scale): physics per 20 m step (cp_lib.speed_from_power with the
    step's grade and the wind component; speed capped at vmax on descents) + corner_s per sharp turn, times the calibration factor
    (default TIME_FACTOR). wind_from in degrees (90 = east). Returns dict(sec, km, kmh, at_km(km) -> seconds, T (cumulative s), s (m))."""
    import cp_lib as cp
    r = analyse(path_or_route) if isinstance(path_or_route, str) else path_or_route
    s, e, b = r['s'], r['rel'], r['b']; f = TIME_FACTOR if factor is None else factor; T = [0.0]; t = 0.0
    for i in range(len(s) - 1):
        ds = s[i + 1] - s[i]; gr = (e[i + 1] - e[i]) / ds if ds > 0 else 0.0
        head = wind_kmh * math.cos(math.radians(b[i] - wind_from))
        v = min(cp.speed_from_power(P, gr, head, rho=rho, **phys), vmax); t += ds / (v / 3.6); T.append(t)
    T = (np.array(T) + corner_s * np.searchsorted([k * 1000 for k, _ in r['turns']], s)) * f
    sec = float(T[-1]); km = r['km']
    return dict(sec=sec, km=km, kmh=km / sec * 3600, T=T, s=s, at_km=lambda k: float(np.interp(k * 1000, s, T)), factor=f)


def calibrate_time(path, avg_w, moving_s, **kw):
    """Calibration factor of the time model from a recorded ride: actual moving time / model time at the ride's average power (factor 1)."""
    return moving_s / route_time(path, avg_w, factor=1.0, **kw)['sec']


def _xy(la, lo, lat0=50.8):
    return la * 111195.0, lo * 111195.0 * math.cos(math.radians(lat0))


def route_overlap(path_a, others, thr_m=40.0):
    """Share of route A (by 20 m steps) within thr_m of each route in `others` (paths), best first, plus the stretches of A on none of them.
    Returns (list of (share, name, km), covered_share, [(km_from, km_to), ...] new stretches >= 1 km)."""
    A = analyse(path_a) if isinstance(path_a, str) else path_a; ya, xa = _xy(A['rla'], A['rlo']); res = []; cov = np.zeros(len(ya), bool)
    for f in others:
        try: B = analyse(f)
        except Exception: continue
        yb, xb = _xy(B['rla'], B['rlo']); m = np.zeros(len(ya), bool)
        for i in range(0, len(ya), 300):
            m[i:i + 300] = (np.sqrt((ya[i:i + 300, None] - yb[None, :]) ** 2 + (xa[i:i + 300, None] - xb[None, :]) ** 2).min(1) < thr_m)
        res.append((float(m.mean()), os.path.basename(f), B['km'])); cov |= m
    res.sort(key=lambda x: -x[0]); s = A['s'] / 1000; new = []; i = 0
    while i < len(cov):
        if not cov[i]:
            j = i
            while j < len(cov) and not cov[j]: j += 1
            if s[min(j, len(s) - 1)] - s[i] >= 1.0: new.append((round(float(s[i]), 1), round(float(s[min(j, len(s) - 1)]), 1)))
            i = j
        else: i += 1
    return res, float(cov.mean()), new


def shortcuts(path_or_route, early=(12, 38), late=(42, 62), at=(15, 18, 20, 22, 25, 28, 30)):
    """Cut options of a loop: for route km k in `at` (inside `early`), the nearest point of the later part (`late`, km) by straight line.
    Returns [(k, km_later, gap_km, skipped_km)]: riding the gap (roads permitting) skips skipped_km. Check the roads on a map."""
    r = analyse(path_or_route) if isinstance(path_or_route, str) else path_or_route; s = r['s'] / 1000; y, x = _xy(r['rla'], r['rlo'])
    A = np.where((s >= early[0]) & (s <= early[1]))[0]; B = np.where((s >= late[0]) & (s <= late[1]))[0]; out = []
    if not len(A) or not len(B): return out
    D = np.sqrt((y[A, None] - y[None, B]) ** 2 + (x[A, None] - x[None, B]) ** 2) / 1000
    for k in at:
        ia = int(np.argmin(abs(s[A] - k))); jb = int(np.argmin(D[ia])); out.append((k, float(s[B][jb]), float(D[ia, jb]), float(s[B][jb] - k - D[ia, jb])))
    return out


def near_places(path_or_route, places, max_m=1500.0):
    """Route km and distance off the route of named places {name: (lat, lon)} (e.g. refill stops from a map search). Returns
    [(name, km, metres)] sorted by km; places further than max_m are left out."""
    r = analyse(path_or_route) if isinstance(path_or_route, str) else path_or_route; out = []
    for n, (a, b) in places.items():
        d = hav(r['rla'], r['rlo'], a, b); i = int(np.argmin(d))
        if d[i] <= max_m: out.append((n, float(r['s'][i] / 1000), float(d[i])))
    return sorted(out, key=lambda x: x[1])


# ----------------------------------------------------------------------------- v4: ROUTES BY NAME, CLIMBS, ROUTE CARD (22 Dec)
HERE = os.path.dirname(os.path.abspath(__file__))
ZIP_DIR = '/tmp/routes_tool_routes'


def _newest_zip():
    """The newest exports/all_routes_<yy_mm_dd>.zip of the repo (None if there is none)."""
    import cp_lib as cp
    z = glob.glob(os.path.join(HERE, 'exports', 'all_routes_*.zip'))
    return max(z, key=lambda f: cp.date_key(os.path.basename(f))) if z else None


def route_list():
    """Names (file names without '.gpx') of the routes in the newest routes zip."""
    import zipfile
    z = _newest_zip()
    return sorted(os.path.splitext(os.path.basename(n))[0] for n in zipfile.ZipFile(z).namelist() if n.lower().endswith('.gpx')) if z else []


def route_path(name):
    """A GPX path for `name`: the path itself if it exists, else the route of that name in the newest routes zip (exact file name with or
    without '.gpx', then a case-insensitive glob pattern or substring with exactly one match), extracted once to /tmp. None if not found."""
    import zipfile, fnmatch
    if os.path.exists(name): return name
    z = _newest_zip()
    if not z: return None
    zf = zipfile.ZipFile(z); gp = [n for n in zf.namelist() if n.lower().endswith('.gpx')]
    base = {os.path.basename(n).lower(): n for n in gp}; key = os.path.basename(name).lower()
    hit = base.get(key) or base.get(key + '.gpx')
    if not hit:
        m = [n for b, n in base.items() if fnmatch.fnmatch(b, key) or fnmatch.fnmatch(b, key + '.gpx') or key in b]
        hit = m[0] if len(m) == 1 else None
    if not hit: return None
    out = os.path.join(ZIP_DIR, os.path.basename(os.path.splitext(z)[0]), os.path.basename(hit))
    if not os.path.exists(out):
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with zf.open(hit) as src, open(out, 'wb') as dst: dst.write(src.read())
    return out


def climbs(path_or_route, min_gain=12.0, min_grade=2.0, drop_m=4.0, flat_m=300.0, trim_grade=1.0):
    """Climbs of a route from the smoothed profile: [dict(k0, k1, L (km), gain (m), grade (mean %), max200 (steepest 200 m, %), top (m))].
    A climb starts at a low point, grows while the road keeps rising, and ends at its top once the road has dropped drop_m below it or run
    flat_m without a new top; the false-flat lead-in and tail are trimmed (the core runs from the first to the last 100 m that rise at
    trim_grade % or more); it counts when the core gains min_gain m at a mean of min_grade % or more. komoot elevation is noisy: read gains
    to about +-15% and use Strava's segment figures where a segment covers the climb (route_card shows both)."""
    r = analyse(path_or_route) if isinstance(path_or_route, str) else path_or_route
    s, e = r['s'], r['rel']; st = float(s[1] - s[0]) if len(s) > 1 else 20.0; out = []; i = 0; n = len(e)
    w2 = max(1, int(round(200 / st))); w1 = max(1, int(round(100 / st)))
    while i < n - 1:
        lo = i
        while lo < n - 1 and e[lo + 1] <= e[lo]: lo += 1                 # down to the next low point
        top = lo; j = lo
        while j < n - 1:
            j += 1
            if e[j] > e[top]: top = j
            elif e[top] - e[j] >= drop_m or s[j] - s[top] >= flat_m: break
        a, b = lo, top                                                   # trim the false-flat lead-in and tail: the core starts where the next
        while a < b - w1 and (e[a + w1] - e[a]) / (w1 * st) * 100 < trim_grade: a += 1      # 100 m first rise at trim_grade % or more and
        while b > a + w1 and (e[b] - e[b - w1]) / (w1 * st) * 100 < trim_grade: b -= 1      # ends where the last 100 m still do
        lo_c, top_c = (a, b) if b > a else (lo, top)
        gain = float(e[top_c] - e[lo_c]); L = float(s[top_c] - s[lo_c])
        if L > 0 and gain >= min_gain and gain / L * 100 >= min_grade:
            seg = e[lo_c:top_c + 1]; mx = max(((seg[k + w2] - seg[k]) / (w2 * st) * 100 for k in range(len(seg) - w2)), default=gain / L * 100)
            out.append(dict(k0=float(s[lo_c] / 1000), k1=float(s[top_c] / 1000), L=L / 1000, gain=gain, grade=gain / L * 100, max200=float(mx), top=float(e[top_c])))
        i = max(top, lo + 1)
    return out


def route_card(path, P=120.0, show=True):
    """One-page summary of a route for planning: totals, sharp turns, longest straights, climbs, the tracked Strava segments on it (direction,
    status, PR, Pat's rank) and the moving time at P W (Stages scale, calm air, the calibrated model). Returns the text."""
    import segments_tool as st
    f = route_path(path) or path; r = analyse(f); L = []
    L.append('%s: %.1f km, +%.0f / -%.0f m, %s (closing gap %.0f m), %d sharp turns, longest straight %.1f km, start %.1f km from home' % (
        r['name'] if r['name'] and not str(r['name']).endswith('.gpx') else os.path.basename(f), r['km'], r['asc'], r['dsc'],
        'loop' if r['close_m'] < 300 else 'open', r['close_m'], len(r['turns']), r['longest_km'], r['home_km']))
    sts = stretches(r, 2.0, by_length=True)[:3]
    if sts: L.append('  straights: ' + '; '.join('%.1f km from km %.1f, %s' % (x['L'], x['k0'], compass(x['hd'])) for x in sts))
    cl = climbs(r)
    L.append('  climbs: ' + ('; '.join('km %.1f-%.1f (%.2f km, +%.0f m, %.1f%%, steepest 200 m %.1f%%)' % (c['k0'], c['k1'], c['L'], c['gain'], c['grade'], c['max200']) for c in cl) or 'none of +12 m at 2% or more'))
    data = st.load_segments(); byname = {x['name']: x for x in data['segments']}; on = st.on_route(f, data)
    if on:
        L.append('  segments on it (%d): ' % len(on))
        for k, name, d in on:
            sg = byname.get(name, {}); pr = sg.get('strava_pr') or {}; rk = (sg.get('ranks') or [{}])[-1]
            L.append('    km %5.1f  %-40s %s  %-9s %s%s' % (k, name[:40], d, sg.get('status', '?'),
                     ('PR %d s at %s W' % (pr['time_s'], pr.get('w', '?'))) if pr.get('time_s') else 'no effort',
                     ('  rank %s / %s' % (rk.get('rank'), rk.get('athletes'))) if rk.get('rank') else ''))
    else: L.append('  segments on it: none of the tracked ones (reference lines within 45 m)')
    t = route_time(r, P); L.append('  moving time at %.0f W (calm air, factor %.3f): %d:%02d h, %.1f km/h' % (P, t['factor'], t['sec'] // 3600, t['sec'] % 3600 // 60, t['kmh']))
    txt = '\n'.join(L)
    if show: print(txt)
    return txt

if __name__ == '__main__':
    import sys
    args = sys.argv[1:]
    if args[:1] == ['--compare'] and len(args) == 3: compare_routes(args[1], args[2])
    elif args[:1] == ['--diag'] and len(args) == 2: print(elevation_diag(args[1]))
    elif args[:1] == ['--entry'] and len(args) >= 2: print(route_entry_md(args[2] if len(args) > 2 else 'C?', args[1]))
    elif args[:1] == ['--time'] and len(args) >= 2:
        P = float(args[2]) if len(args) > 2 else 120.0; rt_ = route_time(args[1], P)
        print('%s: %.1f km at %.0f W -> %d:%02d h moving (%.1f km/h; factor %.3f)' % (os.path.basename(args[1]), rt_['km'], P, rt_['sec'] // 3600, rt_['sec'] % 3600 // 60, rt_['kmh'], rt_['factor']))
    elif args[:1] == ['--climbs'] and len(args) == 2:
        for c in climbs(args[1]): print('km %5.1f-%5.1f  %.2f km  +%3.0f m  %4.1f%%  steepest 200 m %4.1f%%  top %.0f m' % (c['k0'], c['k1'], c['L'], c['gain'], c['grade'], c['max200'], c['top']))
    elif args[:1] == ['--card'] and len(args) >= 2: route_card(args[1], float(args[2]) if len(args) > 2 else 120.0)
    else:
        if args and os.path.isdir(args[0]): files = sorted(glob.glob(os.path.join(args[0], '*.gpx')))
        else: files = [route_path(n) for n in route_list()]                    # v4: default = the newest routes zip
        for f in files:
            r = analyse(f)
            print('%-62s %6.1f km +%4.0f/-%4.0f  turns>=55: %2d  longest %5.1f km  start %.4f,%.4f (%5.1f km from home)  closes %5.0f m  steepest500m %4.1f%%' % (
                os.path.basename(f)[:62], r['km'], r['asc'], r['dsc'], len(r['turns']), r['longest_km'], r['start'][0], r['start'][1], r['home_km'], r['close_m'], r['maxgrade']))
