# Findings in Breakspan

Noticed while building the benchmark. Breakspan's code was not changed. I found no crash and
no wrong output: it loaded all 150 recordings and numbered steps as documented. These are gaps.

1. **The tagline promises more than any command does.** "Find where your agent went off track"
   has no single-trace command behind it. `diff` needs a second run and says itself that it
   makes no causal claim. The README is open about this.
2. **`diff` reports a divergence between any two real runs.** 30 of 30 pairs of successful runs of
   the same task gave exit code 1. In a script, that exit code cannot separate good from bad.
3. **Tool content is stored but never compared or shown.** The recordings carry arguments and
   results as attributes. `diff` prints only the tool name, so two different commands look equal
   and a reader has to go elsewhere to learn what the step did.
4. **Equivalent tools count as different.** `Read` against `Bash` running `cat` is the most common
   reported divergence. No option groups tools or ignores names.
5. **Parallel or batched calls need care when exporting.** Siblings with equal start times are
   sorted by name (documented), so an exporter with millisecond timestamps would get a different
   step order than the real one. The adapter spaces them by 1 ns to avoid this.
