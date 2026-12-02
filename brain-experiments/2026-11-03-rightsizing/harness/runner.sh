#!/usr/bin/env bash
# Drive the grid detached; arms interleaved per case so drift hits all arms alike.
#   WORK=... REPS=2 setsid nohup runner.sh > $WORK/runner.log 2>&1 &
set -uo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
SCORE=$HERE/score.py
WORK=${WORK:?}; REPS=${REPS:-2}; PAR=${PAR:-3}; CASES=${CASES:-"C1 V1"}; ARMS=${ARMS:-"plain ws dbug"}
mkdir -p "$WORK/runs"
echo "grid: cases=[$CASES] arms=[$ARMS] reps=$REPS parallel=$PAR"; date -Is
for rep in $(seq 1 "$REPS"); do for case in $CASES; do for arm in $ARMS; do
  while [ "$(jobs -rp | wc -l)" -ge "$PAR" ]; do sleep 5; done
  echo "[$(date +%H:%M:%S)] start $case-$arm-$rep"
  if [ "${VENDOR:-claude}" = codex ]; then RUNDIR="$WORK/runs/$case-$arm-codex-$rep"; else RUNDIR="$WORK/runs/$case-$arm-$rep"; fi
  ( "$HERE/run.sh" "$case" "$arm" "$rep" && python3 "$SCORE" "$RUNDIR" \
      || echo "FAILED $case-$arm-$rep" ) &
done; done; done
wait; echo "=== grid complete ==="; date -Is
