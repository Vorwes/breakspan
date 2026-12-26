"""Write bench/manifest.json (once) and create sandboxes: prepare.py [run ...]"""
import json, os, random, shutil, sys
import tasks as t

BENCH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(BENCH, "manifest.json")
PILOT = ["log-auth", "fix-late-fee"]  # together they cover all five faults


def make_manifest():
    pilot, rest = [], []
    for i, tid in enumerate(t.TASKS):
        faults = [t.FAULTS[(i + k) % 5] for k in (0, 1, 3)]
        runs = [dict(task=tid, variant=v) for v in ["clean", "clean"] + faults]
        (pilot if tid in PILOT else rest).extend(runs)
    r = random.Random(20261226)
    r.shuffle(pilot)
    r.shuffle(rest)
    runs = {}
    seen = set()
    for n, x in enumerate(pilot + rest, 1):
        # Fixed before any run: the first clean run of a task is the reference.
        role = "fault" if x["variant"] != "clean" else "clean" if x["task"] in seen else "reference"
        if x["variant"] == "clean":
            seen.add(x["task"])
        runs["r%03d" % n] = dict(x, role=role, category=t.CATEGORY[t.family(x["task"])])
    return runs


if __name__ == "__main__":
    if not os.path.exists(MANIFEST):
        with open(MANIFEST, "w") as f:
            json.dump(make_manifest(), f, indent=1)
    runs = json.load(open(MANIFEST))
    for run in sys.argv[1:] or runs:
        d = os.path.join(BENCH, "work", run)
        if os.path.exists(d):
            continue  # never touch a sandbox an agent may have used
        t.write_sandbox(d, t.build(runs[run]["task"], runs[run]["variant"]))
