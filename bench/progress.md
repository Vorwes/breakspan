# Progress

- [x] Read repo, formats documented (FORMAT.md), adapter with tests
- [x] 30 tasks, 150-run manifest, sandboxes (`python3 harness/prepare.py`)
- [x] Pilot r001-r010 (run, labeled, scored; harness unchanged)
- [x] Runs r011-r150 (150 of 150 traces converted)
- [x] Labels (150 of 150 runs labeled by labeler A)
- [ ] Score
- [ ] REPORT.md

Resume: `python3 harness/adapter.py` converts finished runs; any run without a file in
`traces/` still has to be run (prompt: "Read .../bench/work/RUN/TASK.md and do the task it describes.").
