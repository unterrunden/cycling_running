#!/usr/bin/env python3
"""weather_tool.py: one forecast table from several independent sources, so run days, test days and long rides are checked the same way.

Sources (all reachable from the sandbox, no key) [9 Dec 2026, Pat asked for 2-4 sources cross-referenced, the same ones every time]:
  1. yr     MET Norway locationforecast (api.met.no; needs a User-Agent; hourly for about 2.5 days, then 6-hourly)
  2. dwd    Deutscher Wetterdienst MOSMIX via Bright Sky (api.brightsky.dev; the official German point forecast)
  3. icon   Open-Meteo, DWD ICON model (icon_seamless)
  4. ecmwf  Open-Meteo, ECMWF IFS 0.25 deg
  (optional) gfs  Open-Meteo, NOAA GFS: only when the others disagree.
Open-Meteo has a daily request limit for the free API: one call fetches all its models. wetter.net (WebFetch) stays a manual extra.
Pat checks against his own apps (Android weather app, Apple Weather on the iPad).

Usage: python3 weather_tool.py --dates 2026-12-12 2026-12-13 --hours 10-17 [--lat 50.83 --lon 6.90] [--gfs]
Columns: T (C), feels (C, where given), rain mm in that hour (yr: mm in the next 1 h or 6 h, marked 6h), p% (rain probability),
wind / gust (km/h), from (deg), cloud %.
"""
import argparse, datetime as dt, json, urllib.request

UA = {"User-Agent": "pat-coach/1.0 github.com/unterrunden/cycling_running"}
TZ = dt.timezone(dt.timedelta(hours=1))   # Europe/Berlin in winter (CET); summer time is not handled (from 29 Mar 2027 use +2)


def _get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return json.loads(r.read().decode())


def yr(lat, lon):
    d = _get("https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=%.2f&lon=%.2f" % (lat, lon)); out = {}
    for t in d["properties"]["timeseries"]:
        ts = dt.datetime.fromisoformat(t["time"].replace("Z", "+00:00")).astimezone(TZ)
        i = t["data"]["instant"]["details"]; n1 = t["data"].get("next_1_hours"); n6 = t["data"].get("next_6_hours")
        n = n1 or n6 or {}
        out[ts.strftime("%Y-%m-%d %H")] = dict(T=i.get("air_temperature"), rain=(n.get("details") or {}).get("precipitation_amount"),
                                                rain6=n1 is None and n6 is not None, wind=i.get("wind_speed", 0) * 3.6,
                                                gust=(i.get("wind_speed_of_gust") or 0) * 3.6 or None, wdir=i.get("wind_from_direction"),
                                                cloud=i.get("cloud_area_fraction"), sym=(n.get("summary") or {}).get("symbol_code", ""))
    return out, d["properties"]["meta"]["updated_at"]


def dwd(lat, lon, d0, d1):
    d = _get("https://api.brightsky.dev/weather?lat=%.2f&lon=%.2f&date=%sT00:00%%2B01:00&last_date=%sT23:00%%2B01:00&tz=Europe/Berlin"
             % (lat, lon, d0, d1)); out = {}
    for w in d.get("weather", []):
        ts = dt.datetime.fromisoformat(w["timestamp"]).astimezone(TZ)
        out[ts.strftime("%Y-%m-%d %H")] = dict(T=w.get("temperature"), rain=w.get("precipitation"), p=w.get("precipitation_probability"),
                                                wind=w.get("wind_speed"), gust=w.get("wind_gust_speed"), wdir=w.get("wind_direction"),
                                                cloud=w.get("cloud_cover"), sym=w.get("icon") or w.get("condition") or "")
    src = (d.get("sources") or [{}])[0]
    return out, "%s %s" % (src.get("observation_type", ""), src.get("station_name", ""))


def openmeteo(lat, lon, d0, d1, models):
    v = "temperature_2m,apparent_temperature,precipitation,precipitation_probability,wind_speed_10m,wind_gusts_10m,wind_direction_10m,cloud_cover"
    d = _get("https://api.open-meteo.com/v1/forecast?latitude=%.2f&longitude=%.2f&hourly=%s&models=%s&timezone=Europe%%2FBerlin&start_date=%s&end_date=%s"
             % (lat, lon, v, ",".join(models), d0, d1))
    h = d["hourly"]; out = {m: {} for m in models}
    for i, t in enumerate(h["time"]):
        for m in models:
            g = lambda k: (h.get("%s_%s" % (k, m)) or [None] * len(h["time"]))[i]
            out[m][t.replace("T", " ")[:13]] = dict(T=g("temperature_2m"), feels=g("apparent_temperature"), rain=g("precipitation"),
                                                     p=g("precipitation_probability"), wind=g("wind_speed_10m"), gust=g("wind_gusts_10m"),
                                                     wdir=g("wind_direction_10m"), cloud=g("cloud_cover"))
    return out


def fmt(x, f="%.0f"):
    return "-" if x is None else f % x


def table(dates, hours, lat=50.83, lon=6.90, gfs=False):
    models = ["icon_seamless", "ecmwf_ifs025"] + (["gfs_seamless"] if gfs else [])
    S = {}
    try: S["yr"], yu = yr(lat, lon)
    except Exception as e: S["yr"], yu = {}, "failed: %s" % e
    try: S["dwd"], du = dwd(lat, lon, dates[0], dates[-1])
    except Exception as e: S["dwd"], du = {}, "failed: %s" % e
    try:
        om = openmeteo(lat, lon, dates[0], dates[-1], models)
        for m in models: S[m.split("_")[0]] = om[m]
    except Exception as e: print("open-meteo failed:", e)
    print("yr.no updated %s UTC; DWD MOSMIX %s; Open-Meteo %s" % (yu, du, ", ".join(models)))
    print("%-13s %-5s %5s %5s %6s %4s %9s %4s %5s %s" % ("time", "src", "T", "feels", "rain", "p%", "wind/gust", "from", "cloud", ""))
    for day in dates:
        for hh in hours:
            k = "%s %02d" % (day, hh)
            for s, data in S.items():
                r = data.get(k)
                if not r: continue
                rain = fmt(r.get("rain"), "%.1f") + ("/6h" if r.get("rain6") else "")
                print("%-13s %-5s %5s %5s %6s %4s %9s %4s %5s %s" % (k[5:], s, fmt(r.get("T"), "%.1f"), fmt(r.get("feels"), "%.1f"), rain,
                      fmt(r.get("p")), fmt(r.get("wind")) + "/" + fmt(r.get("gust")), fmt(r.get("wdir")), fmt(r.get("cloud")), r.get("sym", "")))
    return S


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--dates", nargs="+", required=True); ap.add_argument("--hours", default="9-17")
    ap.add_argument("--lat", type=float, default=50.83); ap.add_argument("--lon", type=float, default=6.90); ap.add_argument("--gfs", action="store_true")
    a = ap.parse_args(); h0, h1 = [int(x) for x in a.hours.split("-")]
    table(a.dates, range(h0, h1 + 1), a.lat, a.lon, a.gfs)
