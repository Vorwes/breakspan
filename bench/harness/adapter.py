"""Convert Claude Code subagent transcripts into Breakspan traces.

adapter.py            convert every finished run to bench/traces/RUN.json
adapter.py --bspan    encode bench/traces/*.json as bench/raw/RUN.bspan

See bench/FORMAT.md for the mapping. Stdlib only.
"""
import datetime, glob, hashlib, json, os, re, struct, sys

BENCH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ns(ts):
    t = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    return int(t.timestamp() * 1000) * 1_000_000


def as_text(content):
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content or [])


def tool_output(entry, block):
    """The nested call's own output; the transcript blanks it in the block."""
    text = as_text(block.get("content"))
    if text:
        return text
    for host in entry.get("hostContent") or []:
        if host.get("type") == "tool_result" and as_text(host.get("content")):
            return as_text(host["content"])
    r = entry.get("toolUseResult")
    if isinstance(r, str):
        return r
    if isinstance(r, dict):
        if isinstance(r.get("file"), dict):
            return str(r["file"].get("content", ""))
        for key in ("stdout", "content"):
            if isinstance(r.get(key), str):
                return r[key]
    return ""


def parse(lines, run):
    """Transcript entries -> {run, model, steps, wrappers}, in transcript order.

    Step 1 is the agent. Every model message is a step. Every tool call made
    from inside a REPL script is a step; the script itself is a transparent
    wrapper unless it called no tool, in which case it is the step. Poll only
    waits for a script, so it is not a step.
    """
    entries = [json.loads(l) if isinstance(l, str) else l for l in lines]
    events, results, inner, order, messages = {}, {}, {}, [], {}
    last_time = None
    for e in entries:
        m = e.get("message") or {}
        blocks = m.get("content") if isinstance(m.get("content"), list) else []
        texts = []
        if e.get("type") == "attachment" and e["attachment"].get("type") == "poll_events":
            texts = e["attachment"].get("envelopes") or []
        if e.get("type") == "user":
            for b in blocks:
                if b.get("type") == "tool_result":
                    results[b["tool_use_id"]] = (e, b)
                    texts.append(as_text(b.get("content")))
        for text in texts:
            for x in re.finditer(r'<event [^>]*kind="repl-eval"[^>]*eval="(\d+)"[^>]*>(.*?)</event>', text, re.S):
                events[x[1]] = x[2]
        if e.get("type") == "assistant":
            if e.get("isVirtual"):
                for b in blocks:
                    if b.get("type") == "tool_use":
                        inner.setdefault(e.get("ranByToolUseId"), []).append((e, b))
                continue
            if not m.get("id"):
                continue
            if m["id"] not in messages:
                messages[m["id"]] = dict(model=m.get("model"), text=[], calls=[], start=last_time or e["timestamp"], end=e["timestamp"])
                order.append(m["id"])
            msg = messages[m["id"]]
            msg["end"] = e["timestamp"]
            for b in blocks:
                if b.get("type") == "text":
                    msg["text"].append(b["text"])
                elif b.get("type") == "tool_use":
                    msg["calls"].append((e, b))
        if e.get("timestamp"):
            last_time = e["timestamp"]
    steps, wrappers, clock = [], [], [0]

    def add(kind, name, start, end, **more):
        # Strictly increasing starts keep Breakspan's sibling order equal to
        # the transcript order when timestamps tie.
        clock[0] = max(ns(start), clock[0] + 1)
        step = dict(n=len(steps) + 1, kind=kind, name=name, start=clock[0], end=max(ns(end), clock[0]), error=False)
        step.update(more)
        steps.append(step)
        return step

    prompt = next((e for e in entries if e.get("type") == "user"), None)
    if prompt is None or not order:
        raise ValueError(run + ": transcript has no prompt or no model output")
    add("agent", "general-purpose", prompt["timestamp"], prompt["timestamp"], input=as_text(prompt["message"]["content"]))
    for mid in order:
        msg = messages[mid]
        calls = [c for c in msg["calls"] if c[1]["name"] != "Poll"]
        add("model", msg["model"], msg["start"], msg["end"], output="\n".join(msg["text"]),
            calls=[dict(tool=b["name"], input=b["input"]) for _, b in calls])
        for e, b in calls:
            entry, block = results.get(b["id"], (e, {}))
            text, error = as_text(block.get("content")), bool(block.get("is_error"))
            end = entry["timestamp"]
            dispatched = re.match(r"\(dispatched #(\d+)\)", text)
            if dispatched:
                text = events.get(dispatched[1], "")
            error = error or bool(re.search(r"^\s*(<repl-output>\s*)?(<log>.*?</log>\s*)?<error>", text, re.S))
            kids = inner.get(b["id"], [])
            if not kids:
                add("tool", b["name"], e["timestamp"], end, error=error, input=b["input"], output=text)
                continue
            w = dict(id=b["id"], tool=b["name"], input=b["input"], output=text, error=error, steps=[])
            for ke, kb in kids:
                re_, rb = results.get(kb["id"], (ke, {}))
                s = add("tool", kb["name"], max(e["timestamp"], ke["timestamp"]), re_["timestamp"],
                        error=bool(rb.get("is_error")), input=kb["input"], output=tool_output(re_, rb), wrapper=len(wrappers))
                w["steps"].append(s["n"])
            wrappers.append(w)
    steps[0]["end"] = max(s["end"] for s in steps)
    return dict(run=run, steps=steps, wrappers=wrappers)


# -------------------------------------------------- .bspan (OTLP protobuf)
def varint(n):
    out = bytearray()
    while True:
        out.append(n & 127 | (128 if n > 127 else 0))
        n >>= 7
        if not n:
            return bytes(out)


def field(num, data):
    if isinstance(data, str):
        data = data.encode("utf-8", "replace")
    return varint(num << 3 | 2) + varint(len(data)) + data


def attr(key, value):
    return field(1, key) + field(2, field(1, value))


def span_id(*parts):
    return hashlib.sha256("/".join(map(str, parts)).encode()).digest()[:8]


def span(trace, sid, parent, name, start, end, attrs, error=False):
    out = field(1, trace) + field(2, sid) + (field(4, parent) if parent else b"") + field(5, name)
    out += varint(7 << 3 | 1) + struct.pack("<Q", start) + varint(8 << 3 | 1) + struct.pack("<Q", end)
    out += b"".join(field(9, attr(k, v)) for k, v in attrs.items())
    return out + (field(15, varint(3 << 3) + varint(2)) if error else b"")


OPERATION = {"agent": ("invoke_agent", "gen_ai.agent.name"), "model": ("chat", "gen_ai.request.model"),
             "tool": ("execute_tool", "gen_ai.tool.name")}


def encode(trace):
    """One .bspan recording. Raises if a payload would exceed the 1 MiB frame."""
    tid = hashlib.sha256(trace["run"].encode()).digest()[:16]
    root, spans = span_id(trace["run"], 1), []
    for i, w in enumerate(trace["wrappers"]):
        kids = [trace["steps"][n - 1] for n in w["steps"]]
        spans.append(span(tid, span_id(trace["run"], "w", i), root, "script " + w["tool"], kids[0]["start"],
                          max(k["end"] for k in kids), {"tool.call.id": w["id"]}, w["error"]))
    for s in trace["steps"]:
        op, key = OPERATION[s["kind"]]
        parent = None if s["n"] == 1 else span_id(trace["run"], "w", s["wrapper"]) if "wrapper" in s else root
        attrs = {"gen_ai.operation.name": op, key: s["name"]}
        if s["kind"] == "tool":
            attrs["gen_ai.tool.call.arguments"] = json.dumps(s["input"])
            attrs["gen_ai.tool.call.result"] = s["output"]
        spans.append(span(tid, span_id(trace["run"], s["n"]), parent, op + " " + s["name"], s["start"], s["end"], attrs, s["error"]))
    out = b"BRKSPAN\x01"
    batch = []
    for sp in spans + [None]:
        if batch and (sp is None or sum(map(len, batch)) + len(sp) > 900_000):
            body = field(1, field(2, b"".join(field(2, x) for x in batch)))
            if len(body) > 1 << 20:
                raise ValueError(trace["run"] + ": span too large for one frame")
            out += struct.pack("<I", len(body)) + body
            batch = []
        batch.append(sp)
    return out


PRIVATE = re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}|sk-ant-|organizationUuid", re.I)


def main():
    if "--bspan" in sys.argv:
        os.makedirs(BENCH + "/raw", exist_ok=True)
        for path in sorted(glob.glob(BENCH + "/traces/*.json")):
            trace = json.load(open(path))
            with open("%s/raw/%s.bspan" % (BENCH, trace["run"]), "wb") as f:
                f.write(encode(trace))
        return
    import transcripts
    os.makedirs(BENCH + "/traces", exist_ok=True)
    for run, paths in sorted(transcripts.by_run().items()):
        out = "%s/traces/%s.json" % (BENCH, run)
        if os.path.exists(out) or not transcripts.finished(paths[-1]):
            continue
        with open(paths[-1]) as f:
            trace = parse(f, run)
        text = json.dumps(trace, indent=1)
        if PRIVATE.search(text):
            sys.exit("%s: private-looking text in trace, not written" % run)
        with open(out, "w") as f:
            f.write(text + "\n")


if __name__ == "__main__":
    main()
