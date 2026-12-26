"""Score Breakspan and two baselines against the labels: score.py [--runs r001,r002]

Reads manifest.json, checks.json, traces/, labels/{a,b}/*.json. Runs "breakspan diff
REFERENCE RUN" on every pair and writes results.json (per run) and prints tables.
Rules are fixed in DECISIONS.md.
"""
import collections, glob, json, os, re, subprocess, sys

BENCH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = BENCH + "/.target/release/breakspan"
METHODS = ["breakspan", "first_error", "last_step"]
FIELDS = ["appeared", "acted", "recovered"]


def load_labels():
    out = {}
    for who in "ab":
        out[who] = {}
        for path in sorted(glob.glob("%s/labels/%s/*.json" % (BENCH, who))):
            out[who].update(json.load(open(path)))
    return out


def breakspan(ref, run):
    r = subprocess.run([BIN, "diff", "%s/raw/%s.bspan" % (BENCH, ref), "%s/raw/%s.bspan" % (BENCH, run)], capture_output=True, text=True)
    if r.returncode not in (0, 1):
        raise SystemExit("breakspan failed on %s %s: %s" % (ref, run, r.stderr))
    m = re.search(r"First divergence at step (\d+)", r.stdout)
    assert bool(m) == (r.returncode == 1)
    return int(m[1]) if m else None, r.stdout.strip()


def collect(only=None):
    manifest = json.load(open(BENCH + "/manifest.json"))
    checks = json.load(open(BENCH + "/checks.json"))
    labels = load_labels()
    refs = {m["task"]: r for r, m in manifest.items() if m["role"] == "reference"}
    out = {}
    for run, m in manifest.items():
        if (only and run not in only) or run not in checks or refs[m["task"]] not in checks:
            continue
        a, b = labels["a"].get(run), labels["b"].get(run)
        if a is None or b is None:
            print("not scored, labels missing:", run)
            continue
        row = dict(m, run=run, reference=refs[m["task"]], correct=checks[run]["correct"], steps=checks[run]["steps"],
                   a={f: a[f] for f in FIELDS}, b={f: b[f] for f in FIELDS},
                   agree={f: a[f] == b[f] for f in FIELDS})
        row["disputed"] = not all(row["agree"].values())
        if m["role"] != "reference":
            steps = json.load(open("%s/traces/%s.json" % (BENCH, run)))["steps"]
            row["breakspan"], row["breakspan_output"] = breakspan(row["reference"], run)
            row["first_error"] = next((s["n"] for s in steps if s["error"]), None)
            row["last_step"] = len(steps)
        out[run] = row
    return out


def accuracy(rows, target, method):
    """(n, exact, within 2) over rows whose labelers agree on a real target step."""
    rows = [r for r in rows if r["agree"][target] and r["a"][target] is not None]
    off = [abs(r[method] - r["a"][target]) if r[method] is not None else None for r in rows]
    return len(rows), sum(o == 0 for o in off), sum(o is not None and o <= 2 for o in off)


def table(title, rows, target):
    print("\n%s" % title)
    for m in METHODS:
        n, e, w = accuracy(rows, target, m)
        print("  %-12s n=%-3d exact %3d (%s)  within 2 %3d (%s)" % (m, n, e, pct(e, n), w, pct(w, n)))


def pct(k, n):
    return "%.0f%%" % (100 * k / n) if n else "-"


def main():
    only = sys.argv[sys.argv.index("--runs") + 1].split(",") if "--runs" in sys.argv else None
    rows = collect(only)
    with open(BENCH + "/results.json", "w") as f:
        json.dump(rows, f, indent=1)
        f.write("\n")
    fault = [r for r in rows.values() if r["role"] == "fault"]
    clean = [r for r in rows.values() if r["role"] == "clean"]
    for f in FIELDS:
        print("labelers agree on %-9s %d/%d fault runs" % (f, sum(r["agree"][f] for r in fault), len(fault)))
    head = [r for r in fault if not r["disputed"]]
    print("fault runs %d, disputed %d, undisputed %d, of those never met the fault %d" % (
        len(fault), len(fault) - len(head), len(head), sum(r["a"]["appeared"] is None for r in head)))
    table("HEADLINE: fault appeared, undisputed runs", head, "appeared")
    table("First acted on, undisputed runs", head, "acted")
    table("Check: fault appeared, all runs where labelers agree on that step", fault, "appeared")
    table("Check: acted on, all runs where labelers agree on that step", fault, "acted")
    for key in ("variant", "category"):
        for v in sorted({r[key] for r in fault}):
            table("%s = %s (fault appeared)" % (key, v), [r for r in head if r[key] == v], "appeared")
            table("%s = %s (acted on)" % (key, v), [r for r in head if r[key] == v], "acted")
    for name, want in (("recovered", True), ("not recovered", False)):
        table("%s (fault appeared)" % name, [r for r in head if r["a"]["recovered"] is want], "appeared")
    print("\nFalse alarms on clean runs (an answer where nothing was planted):")
    for m in METHODS:
        k = sum(r[m] is not None for r in clean)
        print("  %-12s %d/%d (%s)" % (m, k, len(clean), pct(k, len(clean))))
    ok = [r for r in clean if r["correct"] and next(iter([rows[r["reference"]]["correct"]] if r["reference"] in rows else [False]))]
    print("  breakspan, both runs right: %d/%d" % (sum(r["breakspan"] is not None for r in ok), len(ok)))
    print("Breakspan gives an answer on %d/%d fault runs" % (sum(r["breakspan"] is not None for r in fault), len(fault)))


if __name__ == "__main__":
    main()
