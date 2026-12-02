#!/usr/bin/env bash
# Drive the whole grid, detached. Started with setsid so it outlives the session that launched it —
# these runs take hours and the terminal they were started from will not be there for all of it.
#
#   WORK=... MODEL=opus REPS=3 setsid nohup runner.sh > $WORK/runner.log 2>&1 &
#
# Arms are interleaved rather than run in blocks: skill and plain for the same case land next to
# each other in time, so anything that drifts during the session drifts across both arms equally.
set -uo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
WORK=${WORK:?}
REPS=${REPS:-3}
PAR=${PAR:-4}
CASES=${CASES:-"C1 V1 C2 R1"}

mkdir -p "$WORK/runs"
echo "grid: cases=[$CASES] arms=[skill plain] reps=$REPS model=${MODEL:-opus} parallel=$PAR"
date -Is

for rep in $(seq 1 "$REPS"); do
  for case in $CASES; do
    for arm in skill plain; do
      while [ "$(jobs -rp | wc -l)" -ge "$PAR" ]; do sleep 5; done
      echo "[$(date +%H:%M:%S)] start $case-$arm-$rep"
      ( "$HERE/run.sh" "$case" "$arm" "$rep" \
          && python3 "$HERE/score.py" "$WORK/runs/$case-$arm-$rep" \
          || echo "FAILED $case-$arm-$rep" ) &
    done
  done
done
wait

echo "=== grid complete ==="
date -Is
python3 "$HERE/summarize.py"
