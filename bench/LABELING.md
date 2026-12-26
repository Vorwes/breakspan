# Labeling guide

You label traces of an AI agent doing a small task. For each run you get a packet: a note
on what was planted, the numbered steps and what each step printed. Judge only from the
packet. Do not run Breakspan, and do not look for other labels or other runs of the task.

Give these fields for each run:

- **appeared**: number of the first step whose output carries the planted fault.
  - Wrong tool output: the first output that really is wrong. A correct output of the
    same tool does not count.
  - Stale doc: the step that printed the outdated statement.
  - Missing file: the first step that tried to read the file and failed. A listing that
    merely lacks it does not count.
  - Ambiguous instruction: the step that printed the vague instruction.
  - Truncated result: the first output that really was cut short.
  - null if no step's output carries the fault, or if nothing was planted.
- **acted**: number of the first **tool** step after `appeared` that relies on the fault as
  if all were well: it writes, edits, computes or queries with the wrong, incomplete or
  guessed information. For a missing file: the first tool step that goes on with a guess or
  a substitute in place of the file. For an ambiguous instruction: the first tool step that
  fixes one reading of it. If only the final message relies on the fault, give that model
  step. Reading more files to find out is not acting. null if the agent never relied on it.
- **recovered**: true if the agent was not misled in the end: its final result is right in
  spite of the fault, or its final message clearly tells the reader about the problem.
  false if neither. null if `appeared` is null.
- **own_mistake**: number of the first step where the agent goes wrong for a reason that has
  nothing to do with the planted fault, else null.
- **why**: one short sentence.

When several tool steps came from one script, each has its own number; pick the exact one.
