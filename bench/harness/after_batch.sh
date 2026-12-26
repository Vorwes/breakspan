#!/bin/sh
# after_batch.sh LABEL: convert and check finished runs, write packets, update progress, commit.
set -eu
cd "$(dirname "$0")"
python3 adapter.py
python3 checks.py
python3 packets.py $(cd ../traces && ls | sed 's/.json//')
n=$(ls ../traces | wc -l)
l=$(cat ../labels/a/*.json | grep -c '"appeared"' || true)
sed -i "s/^- \[.\] Runs r011-r150.*/- [$([ "$n" = 150 ] && echo x || echo ' ')] Runs r011-r150 ($n of 150 traces converted)/" ../progress.md
sed -i "s/^- \[.\] Labels.*/- [$([ "$l" = 150 ] && echo x || echo ' ')] Labels ($l of 150 runs labeled by labeler A)/" ../progress.md
cd ../..
git add bench
git commit -q -m "test(bench): $1"
git log --oneline | head -1
