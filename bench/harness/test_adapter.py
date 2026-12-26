"""python3 -m unittest test_adapter (from bench/harness, after build.sh)"""
import os, subprocess, tempfile, unittest
import adapter

BIN = adapter.BENCH + "/.target/release/breakspan"


def ts(s):
    return "2026-01-01T00:00:%06.3fZ" % s


def said(mid, t, *blocks):
    return dict(type="assistant", timestamp=ts(t), message=dict(id=mid, model="m", content=list(blocks)))


def call(cid, name="REPL", **inp):
    return dict(type="tool_use", id=cid, name=name, input=inp)


def result(cid, t, content="", error=False, **more):
    return dict(type="user", timestamp=ts(t), message=dict(content=[dict(type="tool_result", tool_use_id=cid, content=content, is_error=error)]), **more)


def nested(outer, t, *blocks):
    return dict(type="assistant", timestamp=ts(t), isVirtual=True, ranByToolUseId=outer, message=dict(content=list(blocks)))


def transcript(fail=False):
    return [
        dict(type="user", timestamp=ts(0), message=dict(content="do it")),
        said("a", 1, dict(type="text", text="look")), said("a", 1.5, call("t1", code="x")), said("a", 1.6, call("p1", "Poll")),
        result("t1", 2, "(dispatched #7)"),
        dict(type="attachment", timestamp=ts(2.1), attachment=dict(type="poll_events", envelopes=['<event nonce="q" kind="repl-eval" at="z" eval="7" ms="1">\n<result>both</result>\n</event>'])),
        result("p1", 2.2, "(no pending events)"),
        # Same timestamp, names in reverse alphabetical order: order must hold.
        nested("t1", 2, call("k1", "Read", file_path="f")), result("k1", 2, toolUseResult=dict(file=dict(content="hello"))),
        nested("t1", 2, call("k2", "Bash", command="false")), result("k2", 2, "Exit code 1" if fail else "", fail, toolUseResult=dict(stdout="out")),
        said("b", 4, call("t2", code="1+1")), result("t2", 5, "<repl-output>\n<error>boom</error>\n</repl-output>"),
        said("c", 6, dict(type="text", text="done")),
    ]


class Adapter(unittest.TestCase):
    def test_steps_keep_transcript_order(self):
        t = adapter.parse(transcript(), "r001")
        self.assertEqual([(s["n"], s["kind"], s["name"]) for s in t["steps"]],
                         [(1, "agent", "general-purpose"), (2, "model", "m"), (3, "tool", "Read"), (4, "tool", "Bash"),
                          (5, "model", "m"), (6, "tool", "REPL"), (7, "model", "m")])
        starts = [s["start"] for s in t["steps"]]
        self.assertEqual(starts, sorted(set(starts)))

    def test_outputs_and_errors(self):
        t = adapter.parse(transcript(fail=True), "r001")
        self.assertEqual([t["steps"][i]["output"] for i in (2, 3)], ["hello", "Exit code 1"])
        self.assertEqual([s["n"] for s in t["steps"] if s["error"]], [4, 6])
        self.assertIn("both", t["wrappers"][0]["output"])

    def test_empty_transcript_is_an_error(self):
        with self.assertRaises(ValueError):
            adapter.parse([], "r001")

    def diff(self, a, b):
        with tempfile.TemporaryDirectory(dir=adapter.BENCH) as d:
            for name, t in (("a", a), ("b", b)):
                with open(os.path.join(d, name), "wb") as f:
                    f.write(adapter.encode(t))
            return subprocess.run([BIN, "diff", d + "/a", d + "/b"], capture_output=True, text=True)

    def test_breakspan_numbers_steps_like_the_adapter(self):
        ok, bad = adapter.parse(transcript(), "r001"), adapter.parse(transcript(fail=True), "r002")
        same = self.diff(ok, ok)
        self.assertEqual((same.returncode, same.stdout), (0, "No divergence: 7 matching steps.\n"))
        out = self.diff(ok, bad)
        self.assertEqual(out.returncode, 1, out.stderr)
        self.assertIn("First divergence at step 4\n", out.stdout)
        self.assertIn("b: tool Bash  depth 1  [error]", out.stdout)

    def test_large_output_is_split_into_frames(self):
        t = adapter.parse(transcript(), "r001")
        for i in (2, 3):
            t["steps"][i]["output"] = "x" * 700_000
        self.assertEqual(self.diff(t, t).stdout, "No divergence: 7 matching steps.\n")


if __name__ == "__main__":
    unittest.main()
