"""compare_sources.py (14 Dec 2026): Pat's training load as three services see it, against the toolkit's own numbers.

Inputs (all in data/): metrics.csv + pmc.csv (digest_tool: TSS on the Stages scale for rides, rTSS for runs, monthly FTP),
icu_activities.csv + icu_wellness.csv (intervals.icu: icu_training_load, CTL / ATL, eFTP; read in the built-in browser with
helpers/browser_pulls.js icuPull), garmin_activities.csv (Garmin Connect: TSS / IF from the Edge, Training Effect, EPOC load,
VO2max; garminPull). Activities are matched by local date and sport (ride / run); a day with two sessions is compared as a sum.

  python3 helpers/compare_sources.py            # per-month load sums, day-level agreement, CTL / ATL now, the largest gaps
  python3 helpers/compare_sources.py --days     # every day with a load in any source

The services differ by design: intervals.icu loads indoor rides on the KICKR (MyWhoosh file) and outdoor ones on the Stages with
its own FTP history; Garmin uses the Edge (Stages) and the FTP stored on the Edge at the time; the toolkit uses the Stages for every
ride (indoor via the Edge file) and the FTP of the month. Large gaps on a day usually mean a duplicate (an Edge copy), a missing
upload, or a run (Garmin has no runs: Pat records them on his phone)."""
import os, sys
import pandas as pd

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")


def load():
    m = pd.read_csv(os.path.join(D, "metrics.csv"))
    m["sport"] = m["kind"].map(lambda k: "run" if str(k).startswith("run") else "ride")
    mine = m.groupby(["date", "sport"], as_index=False)["tss"].sum().rename(columns={"tss": "mine"})
    i = pd.read_csv(os.path.join(D, "icu_activities.csv"))
    i["date"] = i["start_date_local"].str[:10]
    i["sport"] = i["type"].map(lambda t: "run" if "Run" in str(t) else "ride")
    icu = i.groupby(["date", "sport"], as_index=False)["icu_training_load"].sum().rename(columns={"icu_training_load": "icu"})
    g = pd.read_csv(os.path.join(D, "garmin_activities.csv"))
    g["date"] = g["startTimeLocal"].str[:10]
    g["sport"] = "ride"
    gar = g.groupby(["date", "sport"], as_index=False)["trainingStressScore"].sum(min_count=1).rename(columns={"trainingStressScore": "garmin"})
    df = mine.merge(icu, on=["date", "sport"], how="outer").merge(gar, on=["date", "sport"], how="outer").sort_values(["date", "sport"])
    return df


def report(days=False):
    df = load()
    df["month"] = df["date"].str[:7]
    print("Load per month (sum; rides and runs):")
    print(df.groupby("month")[["mine", "icu", "garmin"]].sum(min_count=1).round(0).to_string())
    both = df.dropna(subset=["mine", "icu"])
    print("\nDays with both (toolkit vs intervals.icu): %d, ratio icu / mine median %.2f, mean abs. difference %.0f"
          % (len(both), (both.icu / both.mine).median(), (both.icu - both.mine).abs().mean()))
    rides = df[(df.sport == "ride")].dropna(subset=["mine", "garmin"])
    print("Ride days (toolkit vs Garmin TSS): %d, ratio garmin / mine median %.2f" % (len(rides), (rides.garmin / rides.mine).median()))
    p = pd.read_csv(os.path.join(D, "pmc.csv")); w = pd.read_csv(os.path.join(D, "icu_wellness.csv"))
    j = p.merge(w[["date", "ctl", "atl"]].rename(columns={"ctl": "icu_ctl", "atl": "icu_atl"}), on="date", how="inner")
    print("\nCTL / ATL, last 5 days (toolkit vs intervals.icu):")
    print(j.tail(5)[["date", "ctl", "icu_ctl", "atl", "icu_atl"]].round(1).to_string(index=False))
    df["gap"] = (df[["icu", "garmin"]].max(axis=1) - df["mine"]).abs()
    print("\nLargest day gaps:")
    print(df.sort_values("gap", ascending=False).head(8)[["date", "sport", "mine", "icu", "garmin"]].round(0).to_string(index=False))
    if days:
        print("\nAll days:")
        print(df[["date", "sport", "mine", "icu", "garmin"]].round(0).to_string(index=False))


if __name__ == "__main__":
    report("--days" in sys.argv)
