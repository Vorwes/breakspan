"""What if tool names did not matter? Rerun Breakspan with every shell/file tool
renamed "Bash". A diagnostic made after scoring, not a score."""
import collections, json, os, re, subprocess, tempfile
import adapter, score

rows = json.load(open(score.BENCH + "/results.json"))
rows = {k: r for k, r in rows.items() if r["role"] != "reference"}


def renamed(run):
    t = json.load(open("%s/traces/%s.json" % (score.BENCH, run)))
    for s in t["steps"]:
        if s["kind"] == "tool" and s["name"] in ("Read", "Write", "Edit", "REPL"):
            s["name"] = "Bash"
    return adapter.encode(t)


answer = {}
with tempfile.TemporaryDirectory(dir=score.BENCH + "/raw") as d:
    for k, r in rows.items():
        for name, run in (("a", r["reference"]), ("b", k)):
            with open(os.path.join(d, name), "wb") as f:
                f.write(renamed(run))
        out = subprocess.run([score.BIN, "diff", d + "/a", d + "/b"], capture_output=True, text=True).stdout
        m = re.search(r"at step (\d+)", out)
        answer[k] = int(m[1]) if m else None
fault = [r for r in rows.values() if r["role"] == "fault" and not r["disputed"] and r["a"]["appeared"]]
off = [abs(answer[r["run"]] - r["a"]["appeared"]) if answer[r["run"]] else 99 for r in fault]
print("n=%d exact %d, within 2 %d" % (len(fault), sum(o == 0 for o in off), sum(o <= 2 for o in off)))
print("exact by fault:", collections.Counter(r["variant"] for r, o in zip(fault, off) if o == 0))
c = [r for r in rows.values() if r["role"] == "clean"]
print("false alarms on clean runs: %d/%d" % (sum(answer[r["run"]] is not None for r in c), len(c)))
