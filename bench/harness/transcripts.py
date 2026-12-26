"""Find this session's subagent transcripts by the run id in their prompt."""
import glob, json, os, re

ROOT = os.path.expanduser("~/.claude/projects/-home-agent-projects-breakspan")


def first_prompt(path):
    with open(path) as f:
        for line in f:
            d = json.loads(line)
            if d.get("type") == "user":
                c = (d.get("message") or {}).get("content")
                return c if isinstance(c, str) else "".join(b.get("text", "") for b in c or [])
    return ""


def by_run():
    """run id -> transcript paths, oldest first."""
    out = {}
    for path in sorted(glob.glob(ROOT + "/*/subagents/agent-*.jsonl"), key=os.path.getctime):
        m = re.match(r"Read /\S+/bench/work/(r\d{3})/TASK\.md", first_prompt(path))
        if m:
            out.setdefault(m[1], []).append(path)
    return out


def finished(path):
    try:
        with open(path.replace(".jsonl", ".meta.json")) as f:
            if json.load(f).get("finished"):
                return True
    except (OSError, ValueError):
        pass
    return False
