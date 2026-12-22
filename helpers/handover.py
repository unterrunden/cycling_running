"""handover.py (14 Dec 2026): the cumulative handover against Pat's last GitHub commit, and its check.

Claude cannot write to GitHub; Pat merges and commits himself. This script compares the working repo with a fresh clone of GitHub and
writes one flat zip of every new or changed file plus a MAPPING text (file -> repo folder, renames, deletions), then rebuilds the repo
from the clone + the zip on a scratch copy and compares the two trees file by file (optionally running selfcheck.py there).

  python3 helpers/handover.py build  REPO GITHUB_CLONE OUT_DIR TAG [--own exports/strava_export_26_12_08.zip ...]
  python3 helpers/handover.py verify REPO GITHUB_CLONE OUT_DIR TAG [--selfcheck]

Renames are found by content: a file that exists only on GitHub and has the same bytes as a file that exists only in REPO is listed as
a rename (Pat renames it in place; renaming loses nothing, tests/ keeps every file). A GitHub-only file without a twin is listed for
deletion. --own: files Pat adds himself (his Strava export); left out of the zip and named in the MAPPING. Skipped everywhere: .git,
__pycache__, .cache (the export cache), *.pyc. The record of each build goes to OUT_DIR/handover_TAG.json (used by verify)."""
import hashlib, json, os, shutil, subprocess, sys, zipfile

SKIP_DIRS = {".git", "__pycache__", ".cache"}


def tree(root):
    out = {}
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            if f.endswith(".pyc"): continue
            p = os.path.join(dp, f); rel = os.path.relpath(p, root)
            out[rel] = hashlib.sha1(open(p, "rb").read()).hexdigest()
    return out


def build(repo, gh, out, tag, own=()):
    R, G = tree(repo), tree(gh); own = set(own)
    only_r = {f: h for f, h in R.items() if f not in G and f not in own}
    only_g = {f: h for f, h in G.items() if f not in R}
    by_hash = {}
    for f, h in only_r.items(): by_hash.setdefault(h, []).append(f)
    moves, dele = {}, []
    for f, h in sorted(only_g.items()):
        twins = [t for t in by_hash.get(h, []) if t not in moves.values()]
        if twins: moves[f] = sorted(twins)[0]
        else: dele.append(f)
    add = sorted(f for f in R if f not in own and f not in moves.values() and (f not in G or G[f] != R[f]))
    names = [os.path.basename(f) for f in add]
    clash = sorted({n for n in names if names.count(n) > 1})
    if clash: raise SystemExit("flat zip name clash: %s (rename one or hand those over separately)" % clash)
    os.makedirs(out, exist_ok=True)
    zp = os.path.join(out, "handover_%s.zip" % tag)
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for f in add: z.write(os.path.join(repo, f), os.path.basename(f))
    rec = dict(files=add, moves=moves, dele=dele, own=sorted(own))
    json.dump(rec, open(os.path.join(out, "handover_%s.json" % tag), "w"), indent=1)
    L = ["handover %s: every file changed since the GitHub clone (%s)." % (tag, gh), ""]
    steps = []                                                           # numbered 1, 2, 3 ... over the steps present (21 Dec: no gap when a step is empty)
    if moves:
        steps.append(["RENAME these files in place (same bytes) - github.dev: F2 or drag; a new folder is created by typing the path:"]
                     + ["   %s -> %s" % (a, b) for a, b in sorted(moves.items())])
    steps.append(["ADD or REPLACE (flat zip; file -> repo folder):"]
                 + ["   %s -> %s" % (os.path.basename(f), (os.path.dirname(f) + "/") if os.path.dirname(f) else "(repo root)") for f in add])
    if dele: steps.append(["DELETE:"] + ["   " + f for f in dele])
    if own: steps.append(["YOUR OWN FILES (not in this zip):"] + ["   " + f for f in sorted(own)])
    for k, st in enumerate(steps, 1):
        L += ["%d. %s" % (k, st[0])] + st[1:] + [""]
    open(os.path.join(out, "MAPPING_%s.txt" % tag), "w").write("\n".join(L))
    print("add %d, renames %d, deletions %d, own %d -> %s" % (len(add), len(moves), len(dele), len(own), zp))
    return rec


def verify(repo, gh, out, tag, selfcheck=False):
    rec = json.load(open(os.path.join(out, "handover_%s.json" % tag)))
    V = os.path.join(out, "verify_%s" % tag)
    shutil.rmtree(V, ignore_errors=True); shutil.copytree(gh, V, ignore=shutil.ignore_patterns(".git"))
    for a, b in rec["moves"].items():
        os.makedirs(os.path.dirname(os.path.join(V, b)) or V, exist_ok=True); shutil.move(os.path.join(V, a), os.path.join(V, b))
    for f in rec["dele"]: os.remove(os.path.join(V, f))
    dest = {os.path.basename(f): f for f in rec["files"]}
    with zipfile.ZipFile(os.path.join(out, "handover_%s.zip" % tag)) as z:
        for n in z.namelist():
            t = os.path.join(V, dest[n]); os.makedirs(os.path.dirname(t), exist_ok=True); open(t, "wb").write(z.read(n))
    for f in rec["own"]: shutil.copy(os.path.join(repo, f), os.path.join(V, f))
    A, B = tree(V), tree(repo)
    diff = sorted(f for f in set(A) | set(B) if A.get(f) != B.get(f))
    print("rebuilt tree: %d files, %s" % (len(A), "identical" if not diff else "DIFFERS: %s" % diff[:10]))
    if selfcheck:
        r = subprocess.run([sys.executable, "selfcheck.py"], cwd=V, capture_output=True, text=True, timeout=1800)
        print((r.stdout.strip().splitlines() or ["(no output)"])[-1])
    return not diff


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 5 or a[0] not in ("build", "verify"): raise SystemExit(__doc__)
    cmd, repo, gh, out, tag = a[:5]
    if cmd == "build":
        own = a[a.index("--own") + 1:] if "--own" in a else []
        build(repo, gh, out, tag, own)
    else:
        verify(repo, gh, out, tag, "--selfcheck" in a)
