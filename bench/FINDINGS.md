# Findings in Breakspan

Bugs and gaps noticed while building the benchmark. Breakspan's code was not changed.

1. **Gap: the tagline promises more than any command does.** "Find where your agent went
   off track" has no single-trace command behind it. `diff` needs a second run and says
   itself that it makes no causal claim. The README is open about this.
