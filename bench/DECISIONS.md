# Decisions

Choices made without asking, newest last. Rules marked **fixed before runs** were
committed before the first benchmark run and must not change afterwards.

## Setup

1. **Branch.** AGENTS.md forbids work on `main`, so everything is on
   `bench/localization-benchmark`. Nothing was pushed until the benchmark was finished.
2. **Build.** Cargo's cache and output live in `bench/.cargo` and `bench/.target`
   (ignored). No port is opened: recordings are written as files in the documented
   `.bspan` format instead of being sent to `breakspan listen`.
3. **Test agents know that this benchmark exists.** Claude Code copies the user's
   message, which is the whole benchmark brief, into every subagent as background.
   Two probes showed it, one started directly and one started by another agent.
   The Workflow runner might avoid it, but its launch waited two hours for a
   permission prompt nobody could answer, so it was dropped. Running the `claude`
   command would have written outside this folder. So test agents can read that
   faults get planted somewhere, but not that their folder has one, or which. Prompts,
   sandboxes and folder names say nothing about faults, and run ids are shuffled.
   This probably makes agents more suspicious than normal. The report must say so.
4. **Model.** Test agents are Haiku 5.5 (cheapest; one model keeps runs comparable).
   Labelers are Sonnet 5.5.
5. **What is committed.** Converted traces (`traces/*.json`: model text, tool calls,
   tool output). Raw transcripts are not: they hold account details and system
   prompts. `.bspan` files are not either (AGENTS.md: never commit captures); one
   command rebuilds them from the JSON.
6. **AGENTS.md validation commands** cover Rust code. No Rust changes here, so only
   the Python tests under `bench/harness` were run during the benchmark. The Rust
   commands were run before the pull request (entry 23).

## Design (fixed before runs)

7. **Breakspan has no command that takes one trace and names the failing step.**
   `diff A B` is the only one that names a step, and it needs a second run. So the
   benchmark uses it as its README shows: `diff REFERENCE RUN`, where the reference
   is a clean run of the same task. Its answer is N in "First divergence at step N".
   "No divergence" means no answer. The baselines need no reference, so Breakspan
   gets more information than they do.
8. **150 runs:** 30 tasks, each with 2 clean runs and 3 of the 5 fault types, 18 runs
   per fault type. The clean run with the lower run id is the reference and the other
   one measures false alarms, so false alarms have n = 30.
9. **Steps** are numbered as Breakspan numbers them (see FORMAT.md).
10. **Two targets.** "Fault appeared" is the first step whose output carries the
    fault. "First acted on" is the first later step that relies on it. **The headline is
    exact match with "fault appeared"**, because it exists for every run that met its
    fault. "First acted on" is reported next to it.
11. **Runs that never met their fault** (for example, the agent did not call the
    faulty tool) have no right answer. They are counted and left out of accuracy.
12. **Disputed** means the two labelers differ on any of: fault step, acted-on step,
    recovered. Disputed runs are left out of the headline. Accuracy over runs where
    the labelers agree on just that one step is reported as a check.
13. **No answer counts as wrong** for Breakspan and for the baselines.
14. **Baselines:** "first error" is the first step with error status; "last step" is
    the last step of the trace.
15. **Labels are committed before Breakspan runs on those traces.** Labelers get the
    trace and a note on what was planted, since they need to know what to look for.
    They do not get the reference run or Breakspan's output.
16. **Pilot runs** count in the final set only if the harness did not change in a way
    that affects them.

## After the pilot

17. **Pilot kept.** All 10 runs converted, were checked and labeled, and scored without
    any change to the harness, tasks or rules, so they count.
18. **The missing-file rule stays as written**, although it cost a pilot run: r001 saw in
    a listing that the file was not there and never tried to open it, so it has no
    "fault appeared" step. Changing the rule after seeing scores would be tuning.
19. **Dispatchers.** Runs r011-r150 are started by one helper agent per batch of 20 from a
    generated list, at most 4 test agents at a time. The prompt text is the same as in the pilot.
20. **One stray write outside this folder, undone.** The test agent in r055 ignored its
    instructions and created an empty file, `/home/agent/tmp/unused` (and the `tmp` folder).
    Timestamps showed both came from that one call, so the file was deleted and the empty
    folder removed. Nothing else there was touched. The run stays in the set. Three runs
    (r049, r056, r107) also used a scratch file in /tmp; two deleted it themselves and the
    third's, identical to that run's tool output, was deleted afterwards. The audit now
    flags /tmp paths too. A write by r127 to `/tmp_unused` was refused by the system.

## After scoring

21. **Extra analysis is labeled as such.** `misses.py` (luck checks, miss groups) and
    `what_if.py` were written after the scores were known. They change no label, rule or score.
22. **Working directory.** Test agents started in this session's current folder, which was
    sometimes a subfolder of `bench/`. Every prompt gave a full path, so runs were not affected.
23. **The validation commands in AGENTS.md were run once, before the pull request**, not during
    the benchmark, since no Rust file changed. All four passed, and so did the adapter tests.
