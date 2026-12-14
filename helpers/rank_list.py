"""rank_list.py (14 Dec 2026; from the one-off of 10 Dec): Pat's leaderboard ranks for every segment, by hand.

  python3 helpers/rank_list.py make  OUT.md [ORDER.json]    clickable list in the order of the segment doc tables (Brühl, Hürth, Bornheim,
                                                            other towns, runs; private segments left out: no leaderboard)
  python3 helpers/rank_list.py apply REPLY.txt ORDER.json DATE [--dry]
                                                            Pat's reply, one line per segment in that order ('173 / 4212', '1 (tied) / 473',
                                                            '- / 633' = no effort on the leaderboard; empty lines between groups are ignored)
                                                            -> appended to each segment's 'ranks' in data/segments.json (asof DATE, source
                                                            'Pat'), only when rank or athletes changed; the counts per group must match.
Then `python3 segments_tool.py` rewrites the docs. The browser alternative (a slow page-only run of strava_browser.js) reads the same
values without Pat's work but costs one Strava request per segment."""
import json, os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
GROUPS = [("bruehl", "Brühl (ride)"), ("huerth", "Hürth (ride)"), ("bornheim", "Bornheim (ride)"), ("other", "other towns (ride)"), ("run", "runs")]


def make(out_md, order_json=None, asof=None):
    data = json.load(open(os.path.join(ROOT, "data", "segments.json"), encoding="utf-8"))
    segs = {s["id"]: s for s in data["segments"]}
    order, L, priv = [], [], []
    for key, title in GROUPS:
        t = open(os.path.join(ROOT, "docs", "segments_%s.md" % key), encoding="utf-8").read().split("## Effort archive")[0]
        ids = []
        for m in re.finditer(r"\[(\d+)\]\(https://www\.strava\.com/segments/\1\)", t):
            i = int(m.group(1))
            if i not in ids and i in segs: ids.append(i)
        grp = [i for i in ids if not segs[i].get("private")]
        priv += [segs[i]["name"] for i in ids if segs[i].get("private")]
        order.append(dict(key=key, title=title, ids=grp))
        L += ["## %s: %d segments" % (title, len(grp)), ""]
        for k, i in enumerate(grp, 1):
            s = segs[i]; st = {"attempted": "attempted", "ridden": "ridden", "todo": "to do"}[s["status"]]
            if s.get("far"): st += ", far"
            if s.get("sport") == "run" and s["status"] != "todo": st = {"attempted": "run, tracked", "ridden": "run, counted"}.get(s["status"], st)
            L.append("%d. [%s](https://www.strava.com/segments/%d) (%s)" % (k, s["name"], i, st))
        L.append("")
    n = sum(len(o["ids"]) for o in order)
    head = ["# Rank list%s (one-off, not for the repo)" % ((", " + asof) if asof else ""), "",
            "Reply with one line per segment in this order: `rank / athletes` (for example `173 / 4212`, `1 (tied) / 473`; `- / 633` where you",
            "have no effort on the leaderboard). Leave one empty line between the groups (no headings needed). %d segments in %d groups; left out:"
            % (n, len(order)), "%s (private, no leaderboard). Order = the tables in the segment docs." % (", ".join(priv) or "none"), ""]
    open(out_md, "w", encoding="utf-8").write("\n".join(head + L).rstrip() + "\n")
    if order_json: json.dump(order, open(order_json, "w"), indent=1)
    print(n, [(o["key"], len(o["ids"])) for o in order], "private left out:", priv)
    return order


def parse_reply(text):
    """Pat's reply -> groups of (rank or None, tied, athletes) or "keep". Accepted per line (14 Dec forms included):
    '173 / 4212', '173/4212', '1 (tied) / 473', 't1/474' (tied), '633' or '- / 633' (no effort: athletes only, as Pat writes the to-do
    segments), '^^' or a text line with already / keep / skip / same / unchanged (leave the stored rank). Group headings ending in ':'
    are ignored; empty lines split the groups."""
    groups, cur = [], []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            if cur: groups.append(cur); cur = []
            continue
        if s.endswith(":") and not re.search(r"\d", s): continue
        if s.startswith("^^") or re.search(r"already|keep|skip|same|unchanged", s, re.I):
            cur.append("keep"); continue
        s = re.sub(r"^\d+[.)]\s+(?=\S)", "", s) if re.match(r"^\d+[.)]\s+\S.*/", s) else s
        m = re.match(r"^(t)?\s*(\d+)\s*(\(tied\)|t)?\s*/\s*([\d,.]+)$", s, re.I)
        if m:
            cur.append((int(m.group(2)), bool(m.group(1) or m.group(3)), int(re.sub(r"[,.]", "", m.group(4))))); continue
        m = re.match(r"^(?:-\s*/\s*)?([\d,.]+)$", s)
        if m:
            cur.append((None, False, int(re.sub(r"[,.]", "", m.group(1))))); continue
        raise ValueError("cannot read line: %r" % line)
    if cur: groups.append(cur)
    return groups


def apply(reply_txt, order_json, asof, dry=False):
    order = json.load(open(order_json)); groups = parse_reply(open(reply_txt, encoding="utf-8").read())
    if [len(g) for g in groups] != [len(o["ids"]) for o in order]:
        raise SystemExit("group sizes differ: reply %s, list %s" % ([len(g) for g in groups], [len(o["ids"]) for o in order]))
    sys.path.insert(0, ROOT); import segments_tool as st                  # its loader / writer keep the file's format
    data = st.load_segments()
    segs = {s["id"]: s for s in data["segments"]}; changed = 0
    for o, g in zip(order, groups):
        for i, v in zip(o["ids"], g):
            if v == "keep": continue
            rank, tied, ath = v
            s = segs[i]; last = (s.get("ranks") or [None])[-1]
            if last and last.get("rank") == rank and last.get("athletes") == ath and bool(last.get("tied")) == tied: continue
            s.setdefault("ranks", []).append(dict(asof=asof, rank=rank, tied=tied, athletes=ath, source="Pat")); changed += 1
    print("ranks changed: %d of %d" % (changed, sum(len(g) for g in groups)))
    if not dry: st.save_segments(data)
    return changed


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["make"] and len(a) >= 2: make(a[1], a[2] if len(a) > 2 else None)
    elif a[:1] == ["apply"] and len(a) >= 4: apply(a[1], a[2], a[3], "--dry" in a)
    else: raise SystemExit(__doc__)
