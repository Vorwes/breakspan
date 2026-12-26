"""packets.py RUN...: write labeling packets to bench/work/packets/RUN.txt"""
import json, os, sys
import tasks as t

BENCH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIMIT = 3000


def cut(text):
    text = str(text)
    if len(text) <= LIMIT:
        return text
    return text[:LIMIT - 800] + "\n[... %d characters left out of this packet, the agent saw them ...]\n" % (len(text) - LIMIT) + text[-800:]


def render(trace, meta, correct):
    out = ["RUN %s" % trace["run"], "PLANTED: " + t.note(meta["task"], meta["variant"]),
           "FINAL RESULT (automatic check): " + ("right" if correct else "wrong"), ""]
    ends = {w["steps"][-1]: w for w in trace["wrappers"]}
    starts = {w["steps"][0]: w for w in trace["wrappers"]}
    for s in trace["steps"]:
        if s["n"] in starts:
            out.append("  (script that makes the next %d tool step(s): %s)" % (len(starts[s["n"]]["steps"]), cut(starts[s["n"]]["input"].get("code", ""))))
        out.append("STEP %d  %s %s%s" % (s["n"], s["kind"], s["name"], "  [error]" if s["error"] else ""))
        if s.get("input") and s["kind"] == "tool":
            out.append("  input: " + cut(json.dumps(s["input"], ensure_ascii=False)))
        if s.get("output"):
            out.append("  output: " + cut(s["output"]).replace("\n", "\n    "))
        if s["n"] in ends:
            out.append("  (what the script returned to the model: %s)" % cut(ends[s["n"]]["output"]))
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    manifest = json.load(open(BENCH + "/manifest.json"))
    checks = json.load(open(BENCH + "/checks.json"))
    os.makedirs(BENCH + "/work/packets", exist_ok=True)
    for run in sys.argv[1:]:
        trace = json.load(open("%s/traces/%s.json" % (BENCH, run)))
        with open("%s/work/packets/%s.txt" % (BENCH, run), "w") as f:
            f.write(render(trace, manifest[run], checks[run]["correct"]))
