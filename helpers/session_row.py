"""session_row.py (14 Dec 2026; 23 Dec: keeps the CSV's line endings): add or update one session's row in data/session_context.csv (the session line Pat sends after each
session: RPE, feel, legs, soreness, sleep, fuel, fan, room) without hand-editing the CSV.

  python3 helpers/session_row.py ID key=value [key=value ...]          add (new ID) or update (existing ID) one row
  python3 helpers/session_row.py --show ID                              print the row

Columns: id,date,start_local,kind,src,file,rpe,rpe_src,desc,feel,feel_note,feel_src,fan,room_start,room_end,notes,hr_bad,km_override,
alt_m,ill,sec_override. Rules (as used since 9 Dec): kind ride / vride / run; src F (a FIT in tests/) or E (the export); fan as L1, L2,
L3, or L1/L3 for a change during the session (a bare 1 / 2 / 3 is turned into L1 / L2 / L3); room_start / room_end in C; rpe as
Strava's field unless Pat says otherwise (rpe_src names the source); feel_note collects legs, soreness, sleep, fuel and Pat's words.
Unknown keys are refused, so a typo cannot add a column. Example:
  python3 helpers/session_row.py 21323204488 date=2026-12-12 kind=vride src=F file=tests/26_12_12_garmin.fit rpe=5.0 feel=6 fan=1 room_start=15.5 room_end=19"""
import csv, os, re, sys
import pandas as pd

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "session_context.csv")


def upsert(sid, **kv):
    d = pd.read_csv(P, dtype=str, keep_default_na=False)
    bad = [k for k in kv if k not in d.columns]
    if bad: raise SystemExit("unknown column(s): %s" % bad)
    if "fan" in kv: kv["fan"] = "/".join(("L" + x) if re.fullmatch(r"\d", x) else x for x in str(kv["fan"]).split("/"))
    m = d.id == str(sid)
    if m.sum() > 1: raise SystemExit("id %s appears %d times" % (sid, m.sum()))
    if m.sum() == 0:
        row = {c: "" for c in d.columns}; row["id"] = str(sid); row.update({k: str(v) for k, v in kv.items()})
        d = pd.concat([d, pd.DataFrame([row])], ignore_index=True); act = "added"
    else:
        for k, v in kv.items(): d.loc[m, k] = str(v)
        act = "updated"
    eol = "\r\n" if b"\r\n" in open(P, "rb").read(4096) else "\n"     # 23 Dec: keep the file's line endings (CRLF in the repo), so a commit diff shows only the changed row
    d.to_csv(P, index=False, quoting=csv.QUOTE_MINIMAL, lineterminator=eol)
    print(act, sid, {k: kv[k] for k in kv})


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"): raise SystemExit(__doc__)
    if a[0] == "--show":
        d = pd.read_csv(P, dtype=str, keep_default_na=False); print(d[d.id == a[1]].T.to_string())
    elif not re.fullmatch(r"\d+", a[0]):                       # 17 Dec: '--help' had been written as an ID row
        raise SystemExit("the ID must be a Strava activity id (digits), got %r" % a[0])
    else:
        upsert(a[0], **dict(x.split("=", 1) for x in a[1:]))
