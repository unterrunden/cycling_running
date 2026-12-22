"""weather_backfill.py (18 Dec 2026): fill data/weather_cache.csv for outdoor sessions that have no weather row yet.

The digest's HCI uses the apparent temperature of every outdoor ride and run (digest_tool.factors); a session without a row loses
its temperature term (18 Dec run: HCI 57 without, 73 with). This ports the 20 Nov sandbox prototype (weather2.py): hourly values from
the Open-Meteo historical-forecast API (the archive API hits a shared daily limit from the sandbox), averaged over the hours the
session ran (start_local from session_context.csv, duration from metrics.csv), at the Brühl point the existing rows use.

  python3 helpers/weather_backfill.py            # list what is missing and what would be written (dry run)
  python3 helpers/weather_backfill.py --write    # append the rows (wx_src "open-meteo historical-forecast (weather_backfill)")

Rows from the Strava connector or the export (Strava's own activity weather) are kept; this only adds missing ones.
"""
import os, sys, json, math, urllib.request, datetime as dt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(HERE, "data")
LOC = {"bruehl": (50.83, 6.90)}
VARS = "temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,wind_gusts_10m,precipitation,cloud_cover,shortwave_radiation"
UA = {"User-Agent": "cycling_running toolkit (github.com/unterrunden/cycling_running)"}


def hourly(date, loc="bruehl"):
    lat, lon = LOC[loc]
    u = ("https://historical-forecast-api.open-meteo.com/v1/forecast?latitude=%.2f&longitude=%.2f&start_date=%s&end_date=%s&hourly=%s"
         "&timezone=Europe%%2FBerlin" % (lat, lon, date, date, VARS))
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as f:
        return json.loads(f.read().decode())["hourly"]


def session_weather(start_local, minutes, loc="bruehl"):
    """Means over the hours touched by the session (hour of the start to hour of the end, inclusive)."""
    t0 = pd.Timestamp(str(start_local).replace(" ", "T")); t1 = t0 + pd.Timedelta(minutes=max(1.0, minutes))
    h = hourly(t0.strftime("%Y-%m-%d"), loc)
    times = pd.DatetimeIndex(pd.to_datetime(h["time"])); sel = np.asarray((times >= t0.floor("h")) & (times <= t1.floor("h")))
    m = lambda k: float(pd.Series(h[k])[sel].mean())
    return dict(temp=m("temperature_2m"), apparent=m("apparent_temperature"), rh=m("relative_humidity_2m"), wind_kmh=m("wind_speed_10m"),
                gust_kmh=m("wind_gusts_10m"), precip_mm=float(pd.Series(h["precipitation"])[sel].sum()), cloud=m("cloud_cover"),
                rad=m("shortwave_radiation"), hours=int(sel.sum()))


def missing():
    w = pd.read_csv(os.path.join(DATA, "weather_cache.csv"), dtype={"id": str})
    c = pd.read_csv(os.path.join(DATA, "session_context.csv"), dtype=str, keep_default_na=False)
    m = pd.read_csv(os.path.join(DATA, "metrics.csv"), dtype={"id": str})
    c = c[c.kind.isin(["ride", "run"]) & ~c.id.isin(w.id)]
    out = []
    for _, r in c.iterrows():
        mm = m[m.id == r.id]
        out.append((r.date, r.id, r.start_local, float(mm["sec"].iloc[0]) / 60 if len(mm) else 60.0))
    return out


def main(argv):
    rows = []
    for date, i, start, minutes in missing():
        if not start:
            print("  %s %s: no start time in session_context.csv, skipped" % (date, i)); continue
        x = session_weather(start, minutes)
        rows.append(dict(date=date, id=i, loc="bruehl", **{k: round(v, 1) if isinstance(v, float) else v for k, v in x.items()},
                         wx_src="open-meteo historical-forecast (weather_backfill %s)" % dt.date.today().isoformat()))
        print("  %s %s (%s, %.0f min): %.1f C, feels %.1f, wind %.1f km/h, %d h" % (date, i, start, minutes, x["temp"], x["apparent"], x["wind_kmh"], x["hours"]))
    if not rows:
        print("nothing missing"); return
    if "--write" in argv:
        p = os.path.join(DATA, "weather_cache.csv"); w = pd.read_csv(p, dtype={"id": str})
        w = pd.concat([w, pd.DataFrame(rows)], ignore_index=True).sort_values(["date", "id"]); w.to_csv(p, index=False)
        print("wrote %d rows to data/weather_cache.csv" % len(rows))
    else:
        print("dry run: add --write to append %d rows" % len(rows))


if __name__ == "__main__":
    main(sys.argv[1:])
