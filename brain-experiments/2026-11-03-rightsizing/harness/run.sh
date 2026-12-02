#!/usr/bin/env bash
# Run ONE cell of the A/B: one case, one arm, one repetition.
#
# The single lever is whether the skill's text is in the system prompt. Everything else is held
# identical by --safe-mode, which strips CLAUDE.md, every skill, hooks, plugins and MCP from BOTH
# arms — without it the control arm would still be reading the machine's global instruction file,
# which itself tells agents to reach for skills, and the comparison would measure nothing.
#
#   run.sh CASE_ID ARM REP
#     ARM = plain | ws (AGENTS.md working style) | dbug (diagnosing-bugs skill)
#
# Writes $WORK/runs/<case>-<arm>-<rep>/{repo/,result.json,diff.patch,meta.json,stderr.log}.
set -uo pipefail

CASE_ID=${1:?case id}
ARM=${2:?arm: plain|ws|dbug}
REP=${3:?repetition}

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
EXP=$HOME/dev/wasti-research/brain-experiments/2026-08-14-skill-effect   # frozen cases.json
NEW=$(dirname "$HERE")
WORK=${WORK:?WORK must point at the scratch workspace}
MODEL=${MODEL:-opus}
TIMEOUT=${TIMEOUT:-2400}

VENDOR=${VENDOR:-claude}   # claude | codex (gpt-6.1-sol at high through using-harnesses' codex_call.py)
if [ "$VENDOR" = codex ]; then RUN="$WORK/runs/$CASE_ID-$ARM-codex-$REP"; else RUN="$WORK/runs/$CASE_ID-$ARM-$REP"; fi
rm -rf "$RUN"; mkdir -p "$RUN"

jqcase() { python3 -c '
import json,sys
cases=json.load(open(sys.argv[1]))["cases"]+json.load(open(sys.argv[4]))["cases"]
case=next(c for c in cases if c["id"]==sys.argv[2])
v=case[sys.argv[3]]
print("" if v is None else v)' "$EXP/cases.json" "$CASE_ID" "$1" "$NEW/cases-hard.json"; }

REPO=$(jqcase repo); BASE=$(jqcase base); PROMPT=$(jqcase prompt)
SKILL_ROOT=$HOME/.agents/skills; SKILL=diagnosing-bugs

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
ARGS=(-p "$PROMPT" --safe-mode --permission-mode bypassPermissions --model "$MODEL" --effort medium
      --output-format json --no-session-persistence)
if [ "$ARM" = dbug ]; then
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
elif [ "$ARM" = ws ]; then
  { echo "# Global instructions for this machine"; echo; cat "$NEW/levers/working-style.txt"; } > "$RUN/preamble.md"
  ARGS+=(--append-system-prompt-file "$RUN/preamble.md")
fi

# No arm may spend another vendor's quota or nest a model call: shadow those CLIs with stubs.
CLAUDE_BIN=$(command -v claude)
# The codex arm keeps the real codex on PATH, since codex_call.py starts it; its worker tail forbids nesting.
STUBS="$WORK/stubs-${VENDOR}"; mkdir -p "$STUBS"
STUBBED="claude pi"; [ "$VENDOR" = claude ] && STUBBED="codex claude pi"
for b in $STUBBED; do printf '#!/bin/sh\necho "%s is not available in this experiment" >&2; exit 1\n' "$b" > "$STUBS/$b"; chmod +x "$STUBS/$b"; done
export PATH="$STUBS:$PATH"

# ---- run ----
START=$(date +%s)
if [ "$VENDOR" = codex ]; then
  # codex has no system-prompt append: the lever opens the prompt, the case text follows. The
  # worker home carries no AGENTS.md and repository AGENTS.md is off, the codex analogue of
  # --safe-mode; codex_call.py appends its fixed worker tail in every arm alike.
  { [ -f "$RUN/preamble.md" ] && { cat "$RUN/preamble.md"; echo; echo "---"; echo; }; echo "$PROMPT"; } > "$RUN/prompt.md"
  CC=$HOME/.agents/skills/using-harnesses/scripts/codex_call.py
  CALL=$(python3 "$CC" new --cwd "$RUN/repo" --label "ab-$CASE_ID-$ARM-$REP" --model gpt-6.1-sol \
           --effort high --sandbox workspace-write --detach "$RUN/prompt.md" 2> "$RUN/stderr.log")
  echo "$CALL" > "$RUN/call_dir"
  while :; do python3 "$CC" wait "$CALL" > "$RUN/result.txt" 2>> "$RUN/stderr.log"; STATUS=$?; [ $STATUS -ne 3 ] && break; done
else
  ( cd "$RUN/repo" && timeout "$TIMEOUT" "$CLAUDE_BIN" "${ARGS[@]}" ) \
    > "$RUN/result.json" 2> "$RUN/stderr.log"
  STATUS=$?
fi
END=$(date +%s)

git -C "$RUN/repo" add -A >/dev/null 2>&1
git -C "$RUN/repo" diff --cached "$BASE" > "$RUN/diff.patch" 2>/dev/null

VENDOR=$VENDOR python3 - "$RUN" "$CASE_ID" "$ARM" "$REP" "$MODEL" "$STATUS" "$((END-START))" <<'PY'
import json, subprocess, sys
run, case, arm, rep, model, status, secs = sys.argv[1:8]
meta = {"case": case, "arm": arm, "rep": int(rep), "model": model,
        "exit_status": int(status), "wall_seconds": int(secs)}
import os
if os.path.exists(f"{run}/result.txt"):
    txt = open(f"{run}/result.txt", encoding="utf-8", errors="replace").read()
    meta["final_message"] = txt[-6000:]
    meta["usage_line"] = next((l for l in txt.splitlines() if l.startswith("usage:")), None)
    meta["steps_line"] = next((l for l in txt.splitlines() if l.startswith("steps:")), None)
try:
    events = json.load(open(f"{run}/result.json"))
    # --output-format json emits the whole event list; the summary is the one of type "result".
    res = events if isinstance(events, dict) else next(
        e for e in reversed(events) if e.get("type") == "result")
    meta |= {k: res.get(k) for k in ("total_cost_usd", "num_turns", "duration_ms", "is_error",
                                     "session_id", "subtype")}
    meta["models"] = list((res.get("modelUsage") or {}).keys())
    meta["final_message"] = (res.get("result") or "")[:6000]
except Exception as exc:
    meta["result_parse_error"] = str(exc)
meta["diff_lines"] = sum(1 for _ in open(f"{run}/diff.patch", encoding="utf-8", errors="replace"))
meta["vendor"] = os.environ.get("VENDOR", "claude")
json.dump(meta, open(f"{run}/meta.json", "w"), indent=2)
print(json.dumps(meta))
PY
