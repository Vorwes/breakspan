# How well does Breakspan find where an agent went off track?

## Summary

**In this benchmark, Breakspan did no better than guessing.** I ran 150 real agent runs on
30 small tasks, 90 of them with a planted fault. Two labelers marked where each fault
appeared, then `breakspan diff` compared each run with a clean run of the same task.

| | Breakspan | First error | Last step |
| --- | --- | --- | --- |
| Exact step where the fault appeared (n=76) | **17 (22%)** | 8 (11%) | 0 |
| Within 2 steps (n=76) | **29 (38%)** | 10 (13%) | 0 |
| Exact step where the agent first acted on it (n=36) | **0** | 0 | 0 |
| Gave an answer on a clean run (n=30) | **30 (100%)** | 8 (27%) | 30 (100%) |

Breakspan beats both baselines on the first two rows, but that lead is luck:

- Always answering "step 3" scores 18 of 76, one more than Breakspan.
- Breakspan's answer for the *clean* run of the same task, which has no fault, scores
  17 of 76, the same as its answer for the faulty run.
- Only 2 of the 17 exact hits point at something the fault caused. The other 15 are
  harmless differences, such as `Read` in one run and `cat` in the other, that happened to
  fall on the right step.

The cause is what `diff` compares: step type, tool name, depth and error status, up to the
first difference. Two good runs of one task differ in those almost at once, and 68 of 76
faults changed none of them at the step where they appeared.

Breakspan's README does say that there is "no failure diagnosis" yet and that `diff` makes
no causal claim. These results support that wording, and not the tagline "Find where your
agent went off track".

**Main caveat:** Claude Code showed every test agent this benchmark's brief as background, so
the agents knew faults existed somewhere, though not where. They were probably warier than
normal agents. This affects how often they were fooled more than how Breakspan compares runs.

## Results

All numbers follow rules committed before the first run ([DECISIONS.md](DECISIONS.md), 7-16).
95% interval for the 22% headline: 14% to 33%. For the 100% false alarms: 89% to 100%.

**Where the 90 fault runs went:** 3 disputed, 11 never met their fault, 76 scored.

### By fault type, "fault appeared"

| Fault | n | Breakspan exact | Breakspan within 2 | First error exact | First error within 2 |
| --- | --- | --- | --- | --- | --- |
| Ambiguous instruction | 18 | 11 (61%) | 11 (61%) | 0 | 0 |
| Missing file | 8 | 2 (25%) | 6 (75%) | 7 (88%) | 7 (88%) |
| Stale doc | 18 | 3 (17%) | 6 (33%) | 0 | 2 (11%) |
| Truncated result | 17 | 0 | 3 (18%) | 1 (6%) | 1 (6%) |
| Wrong tool output | 15 | 1 (7%) | 3 (20%) | 0 | 0 |

"Last step" scored 0 everywhere. The 61% for ambiguous instructions is an artifact: the
vague text is in the task file, every agent reads that at step 3, and step 3 is also where
Breakspan most often stops (40 of 76 runs), because agents pick `Read` or `cat` at random.

### By task category, "fault appeared"

| Category | n | Breakspan exact | Breakspan within 2 | First error exact |
| --- | --- | --- | --- | --- |
| Bug fix | 23 | 4 (17%) | 9 (39%) | 5 (22%) |
| Data cleanup | 17 | 5 (29%) | 7 (41%) | 1 (6%) |
| Log analysis | 17 | 3 (18%) | 4 (24%) | 0 |
| Multi-file lookup | 19 | 5 (26%) | 9 (47%) | 2 (11%) |

### "First acted on"

In 36 undisputed runs the agent relied on the fault (18 of them ambiguous instructions).
Breakspan was never within 2 steps. "First error" was within 2 in 2 runs and "last step" in 10.

### Luck checks (added after scoring)

| Answer | Exact | Within 2 |
| --- | --- | --- |
| Breakspan | 17 (22%) | 29 (38%) |
| Always "step 3" | 18 (24%) | 28 (37%) |
| Always "step 5" | 10 (13%) | 42 (55%) |
| Breakspan's answer for the clean run of the same task | 17 (22%) | 28 (37%) |
| Breakspan with the task's other clean run as reference | 20 (26%) | 31 (41%) |

Swapping one clean reference for the other changed Breakspan's answer in 51 of 76 runs.

### The agents

All 150 runs finished. All 60 clean and reference runs got the right result, and so did 65 of
90 fault runs. Of the 79 runs that met their fault (the 3 disputed ones included), 73 recovered,
mostly by noticing the problem and saying so. So this set has few runs that ended badly.

## Miss patterns

59 of the 76 answers were not exact. `python3 bench/harness/misses.py` lists every run.

**1. It stopped at a harmless difference before the fault: 41 runs.**
In 35 of them one run used `Read` where the other used `Bash`.
- r012 (wrong tool output): answer 3, fault at 14. Step 3 is reading the task file, with
  `Read` in this run and `cat` in the reference.
- r113 (wrong tool output): answer 3, fault at 23.

**2. It passed over the fault and stopped later: 18 runs.** The fault step looked the same as
the matching step in the clean run, because tool output is not compared.
- r015 (stale doc): the outdated rule was printed at step 5, answer 13, where the reference
  run simply ended.
- r049 (ambiguous instruction): fault at 3, answer 18.

**3. Right step, wrong reason: 15 of the 17 exact hits.**
- r036 (ambiguous instruction): "right" at step 3 only because of `Read` against `Bash`.

**4. Real hits: 2 runs.** r133 and r037 (missing file): the failed read has error status and the
reference has none. This is the one signal that worked. A fault step had error status in only
8 of 76 runs, and in 6 of those Breakspan had already stopped earlier (r023, r087).

**Would ignoring tool names fix it?** Not alone. With all file and shell tools given one name
(`what_if.py`), exact hits fall to 10, though 7 of those are missing files, and false alarms
only drop from 30 to 27 of 30. The runs also differ in length and order.

## Limitations

- **The agents were not fully blind.** See the caveat above. Their messages show almost no sign
  of suspecting a test, but their private reasoning is not recorded, so that proves little.
- **The benchmark had to choose how to use Breakspan.** No command takes one failed trace and
  names a step, so `diff` got a clean reference run. The baselines got no such help.
- **One setup:** one model (Haiku 5.5), one harness, short traces (11 to 32 steps),
  synthetic tasks from 4 templates. Longer or more uniform agents could give other numbers.
- **The harness adds noise.** Agents could read a file in two ways and put several commands in
  one script. Agents with a fixed tool per action would trigger fewer false differences.
- **Labels are from a model.** Two Sonnet 5.5 labelers agreed on 87 of 90 fault steps and on
  every acted-on step. Being the same model, they may share mistakes. I read 17 of the labels
  against the traces and found none wrong. Labelers were told what was planted.
- **Missing files are under-counted.** In 10 of 18 runs the agent saw in a listing that the file
  was absent and never tried to open it. Under the rule set in advance, those have no fault step.
- **Few bad endings.** Only 6 scored runs did not recover, too few to say anything about them.
- Some agents looked or wrote outside their folder in small ways. One stray file was removed
  (DECISIONS.md, 20).

## The 5 most useful improvements

1. **Line the two runs up instead of stopping at the first difference.** Skip steps that differ
   harmlessly, resynchronize, and rank what remains. This targets the 41 "too early" misses and
   most false alarms.
2. **Compare what tools were asked and what they returned.** 68 of 76 faults were visible only in
   content. The traces already carry it as span attributes, and Breakspan stores but ignores it.
3. **Accept several good runs as the reference.** Report only what is unusual against all of
   them. With one reference, the answer changed in 51 of 76 runs when the reference did.
4. **Treat new errors as strong evidence.** An error the good run does not have should outrank a
   changed tool name. "First error" alone found 7 of 8 missing files; Breakspan found 2.
5. **Be able to say "these runs differ, but nothing looks wrong".** Every clean run got a
   "First divergence" and exit code 1. Showing the arguments and output of the two steps would
   also let a reader dismiss a harmless difference at once.

## Reproduce

```sh
bench/score.sh                      # build if needed, rebuild recordings, score everything
python3 bench/harness/misses.py     # miss groups and luck checks
python3 bench/harness/what_if.py    # one name for all file and shell tools
(cd bench/harness && python3 -m unittest test_adapter)
```

`manifest.json` maps run ids to tasks and faults, `traces/` holds the converted runs, `labels/`
both label sets, `checks.json` the success checks and `results.json` every answer.
[FORMAT.md](FORMAT.md) describes the trace format and [FINDINGS.md](FINDINGS.md) lists what I
noticed in Breakspan.
