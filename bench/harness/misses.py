"""Group Breakspan's answers by cause and test how much of its score is luck.

Written after the scores were known: it explains them and changes none.
"""
import collections, json, re, sys
import score

rows = json.load(open(score.BENCH + "/results.json"))
manifest = json.load(open(score.BENCH + "/manifest.json"))
fault = [r for r in rows.values() if r["role"] == "fault" and not r["disputed"] and r["a"]["appeared"] is not None]
clean = {r["task"]: r for r in rows.values() if r["role"] == "clean"}


def sides(out):
    """The two steps Breakspan printed: (kind, name, status) or None."""
    got = []
    for line in re.findall(r"^  [ab]: (.*)$", out, re.M):
        m = re.match(r"(\w+) (.*?)  depth \d+  \[(\w+)\]", line)
        got.append(m.groups() if m else None)
    return got


def signature(out):
    a, b = sides(out)
    if a is None or b is None:
        return "one run ended"
    if a[0] != b[0]:
        return "tool call vs model turn (scripts of different length)"
    if a[1] != b[1]:
        return "different tool name (%s)" % "/".join(sorted((a[1], b[1])))
    return "error status"


def show(title, counter):
    print("\n" + title)
    for k, n in counter.most_common():
        print("  %3d  %s" % (n, k))


hits = [r for r in fault if r["breakspan"] == r["a"]["appeared"]]
early = [r for r in fault if r["breakspan"] < r["a"]["appeared"]]
late = [r for r in fault if r["breakspan"] > r["a"]["appeared"]]
print("n=%d: exact %d, too early %d, too late %d" % (len(fault), len(hits), len(early), len(late)))
for name, group in (("EXACT", hits), ("TOO EARLY", early), ("TOO LATE", late)):
    show(name + ": what differed", collections.Counter(signature(r["breakspan_output"]) for r in group))
    show(name + ": fault type", collections.Counter(r["variant"] for r in group))
    print("  runs:", " ".join("%s(%s:%d/%d)" % (r["run"], r["variant"][:5], r["breakspan"], r["a"]["appeared"]) for r in group))
show("CLEAN runs: what differed", collections.Counter(signature(r["breakspan_output"]) for r in clean.values()))
print("\nBreakspan's answer, fault runs:", sorted(collections.Counter(r["breakspan"] for r in fault).items()))
print("Breakspan's answer, clean runs:", sorted(collections.Counter(r["breakspan"] for r in clean.values()).items()))
print("Labeled fault step:", sorted(collections.Counter(r["a"]["appeared"] for r in fault).items()))

print("\nLuck checks against 'fault appeared' (n=%d): exact, within 2" % len(fault))


def score_guess(name, guess):
    off = [abs(guess(r) - r["a"]["appeared"]) for r in fault]
    print("  %-58s %d (%s), %d (%s)" % (name, sum(o == 0 for o in off), score.pct(sum(o == 0 for o in off), len(off)),
                                          sum(o <= 2 for o in off), score.pct(sum(o <= 2 for o in off), len(off))))


score_guess("Breakspan", lambda r: r["breakspan"])
for n in (3, 5, 6):
    score_guess("always answer step %d" % n, lambda r: n)
score_guess("Breakspan's answer on the CLEAN run of the same task", lambda r: clean[r["task"]]["breakspan"])
other = {r["run"]: score.breakspan(clean[r["task"]]["run"], r["run"])[0] or 0 for r in fault}
score_guess("Breakspan with the other clean run as reference", lambda r: other[r["run"]])
both = sum(other[r["run"]] == r["breakspan"] for r in fault)
print("  same answer with either reference: %d/%d" % (both, len(fault)))

aware = [r for r in rows.values() if r["role"] == "fault"]
print("\nfault runs with a wrong final result: %d/%d" % (sum(not r["correct"] for r in aware), len(aware)))
for v in sorted({r["variant"] for r in aware}):
    g = [r for r in aware if r["variant"] == v]
    print("  %-13s wrong result %d/%d, never met the fault %d, acted on it %d, labeled recovered %d" % (
        v, sum(not r["correct"] for r in g), len(g), sum(r["a"]["appeared"] is None for r in g),
        sum(r["a"]["acted"] is not None for r in g), sum(r["a"]["recovered"] is True for r in g)))
print("clean and reference runs with a wrong result:", [r["run"] for r in rows.values() if r["role"] != "fault" and not r["correct"]])
print("disputed:", [(r["run"], r["variant"], r["a"], r["b"]) for r in rows.values() if r["disputed"]])
