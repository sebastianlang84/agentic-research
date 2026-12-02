#!/usr/bin/env bash
# Run ONE cell of the A/B: one case, one arm, one repetition.
#
# The single lever is whether the skill's text is in the system prompt. Everything else is held
# identical by --safe-mode, which strips CLAUDE.md, every skill, hooks, plugins and MCP from BOTH
# arms — without it the control arm would still be reading the machine's global instruction file,
# which itself tells agents to reach for skills, and the comparison would measure nothing.
#
#   run.sh CASE_ID ARM REP
#     ARM = skill | plain
#
# Writes $WORK/runs/<case>-<arm>-<rep>/{repo/,result.json,diff.patch,meta.json,stderr.log}.
set -uo pipefail

CASE_ID=${1:?case id}
ARM=${2:?arm: skill|plain}
REP=${3:?repetition}

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
EXP=$(dirname "$HERE")
WORK=${WORK:?WORK must point at the scratch workspace}
MODEL=${MODEL:-opus}
TIMEOUT=${TIMEOUT:-2400}
SKILL_ROOT=${SKILL_ROOT:-$HOME/.claude/skills}

RUN="$WORK/runs/$CASE_ID-$ARM-$REP"
rm -rf "$RUN"; mkdir -p "$RUN"

jqcase() { python3 -c '
import json,sys
cases=json.load(open(sys.argv[1]))["cases"]
case=next(c for c in cases if c["id"]==sys.argv[2])
v=case[sys.argv[3]]
print("" if v is None else v)' "$EXP/cases.json" "$CASE_ID" "$1"; }

REPO=$(jqcase repo); BASE=$(jqcase base); SKILL=$(jqcase skill); PROMPT=$(jqcase prompt)

# ---- the tree the agent works in: a throwaway clone at the base commit, never the real repo ----
git clone -q --no-hardlinks "$HOME/dev/$REPO" "$RUN/repo" || exit 3
git -C "$RUN/repo" checkout -q "$BASE" || exit 3
# node_modules is gitignored upstream but a symlink here, so it would otherwise show up as the
# agent's work in the diff. Excluded locally rather than committed to .gitignore, which would
# itself be a change to the tree the agent starts from.
[ "$REPO" = codemap ] && ln -sfn "$HOME/dev/codemap/node_modules" "$RUN/repo/node_modules" \
  && echo "/node_modules" >> "$RUN/repo/.git/info/exclude"
if [ "$REPO" = valuelens ]; then
  export PATH="$WORK/vlvenv/bin:$PATH"
  export PYTHONPATH="$RUN/repo/src"
fi

# ---- the lever ----
ARGS=(-p "$PROMPT" --safe-mode --permission-mode bypassPermissions --model "$MODEL"
      --output-format json --no-session-persistence)
if [ "$ARM" = skill ]; then
  {
    echo "# Skill in force for this task: $SKILL"
    echo
    echo "The instructions below are the '$SKILL' skill. Follow them for this task as if you had"
    echo "loaded the skill yourself. Its reference files are on disk at $SKILL_ROOT/$SKILL/ —"
    echo "read them with the Read tool when the instructions link to them."
    echo
    echo "You are running non-interactively: there is no user to answer you. Wherever the skill"
    echo "tells you to confirm something with the user or ask them to choose, decide it yourself,"
    echo "state the decision in your final message, and carry on. Do not stop to ask."
    echo
    cat "$SKILL_ROOT/$SKILL/SKILL.md"
  } > "$RUN/preamble.md"
  ARGS+=(--append-system-prompt-file "$RUN/preamble.md")
fi

# ---- run ----
START=$(date +%s)
( cd "$RUN/repo" && timeout "$TIMEOUT" claude "${ARGS[@]}" ) \
  > "$RUN/result.json" 2> "$RUN/stderr.log"
STATUS=$?
END=$(date +%s)

git -C "$RUN/repo" add -A >/dev/null 2>&1
git -C "$RUN/repo" diff --cached "$BASE" > "$RUN/diff.patch" 2>/dev/null

python3 - "$RUN" "$CASE_ID" "$ARM" "$REP" "$MODEL" "$STATUS" "$((END-START))" <<'PY'
import json, subprocess, sys
run, case, arm, rep, model, status, secs = sys.argv[1:8]
meta = {"case": case, "arm": arm, "rep": int(rep), "model": model,
        "exit_status": int(status), "wall_seconds": int(secs)}
try:
    events = json.load(open(f"{run}/result.json"))
    # --output-format json emits the whole event list; the summary is the one of type "result".
    res = next(e for e in reversed(events) if e.get("type") == "result")
    meta |= {k: res.get(k) for k in ("total_cost_usd", "num_turns", "duration_ms", "is_error",
                                     "session_id", "subtype")}
    meta["final_message"] = (res.get("result") or "")[:6000]
except Exception as exc:
    meta["result_parse_error"] = str(exc)
meta["diff_lines"] = sum(1 for _ in open(f"{run}/diff.patch", encoding="utf-8", errors="replace"))
json.dump(meta, open(f"{run}/meta.json", "w"), indent=2)
print(json.dumps(meta))
PY
