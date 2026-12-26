# Formats

## What Breakspan reads

A `.bspan` recording: the 8 bytes `BRKSPAN\x01`, then frames of a little-endian
u32 length and an OTLP `ExportTraceServiceRequest` protobuf of at most 1 MiB.

A span becomes a **step** through one attribute, `gen_ai.operation.name`:

| Value | Step kind | Name taken from |
| --- | --- | --- |
| `invoke_agent` | agent | `gen_ai.agent.name` |
| `chat`, `text_completion`, `generate_content`, `embeddings` | model | `gen_ai.request.model` |
| `execute_tool` | tool | `gen_ai.tool.name` |
| anything else | not a step; its children move up to the nearest step | - |

## What Breakspan outputs

- `breakspan show FILE` prints the span tree with durations and `[error]` marks. It
  names no failing step.
- `breakspan diff A B` walks both step lists and prints the first position where depth,
  kind, name or error status differs: `First divergence at step N`, or `No divergence`.
  Exit code 0 is no divergence, 1 divergence, 2 an error. Prompts, arguments, tool
  output, error text and timing are not compared.

## From a Claude Code transcript to steps

`harness/adapter.py` (tests in `harness/test_adapter.py`) reads a subagent's JSONL file.

| Transcript | Trace |
| --- | --- |
| the subagent | step 1, agent `general-purpose` |
| one model message (entries sharing a message id) | model step |
| a tool call made inside a `REPL` script | tool step (`Bash`, `Read`, `Write`, `Edit`...) |
| a `REPL` script that called tools | wrapper span, not a step |
| a `REPL` script that called no tool | tool step `REPL` |
| `Poll` | dropped: it only waits for a script |

A tool step has error status when the transcript marks its result as an error. The order
is transcript order. Calls made by one script often share a millisecond, so equal start
times are moved apart by 1 ns; otherwise Breakspan would sort them by name. System prompts
and account details are never copied.

`traces/RUN.json` holds `steps` (`n`, `kind`, `name`, `error`, input, output) and
`wrappers` (each script, its output and the steps it made).
