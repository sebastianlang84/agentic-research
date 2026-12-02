# Skill description optimization

## Goal

Optimize skill frontmatter descriptions so matching user requests load the right skill and nearby unrelated requests do not.

## Systems under test

Initial global skills under `~/.pi/agent/skills/`, especially:

- `git-workflow`
- `manage-agent-context`
- `skill-creator`
- `write-dockerfile`
- `write-docker-compose`
- `secrets-env`
- `subagent-workflow`

The `using-brain` suite additionally measures the current user-level skill installation in Codex
and Claude Code. Its fixed cases include four positive Brain requests and four near misses. The
primary signal is observed skill use; concept-path accuracy and structured self-report are
secondary signals.

## Hypothesis

Skill descriptions with explicit positive and negative trigger boundaries improve trigger precision without hurting recall.

## Metrics

- trigger precision
- trigger recall
- false positive rate
- false negative rate

## Loop

1. Run cases with current skill descriptions.
2. Identify false positives/negatives.
3. Change one description or scope boundary.
4. Re-run the same cases.
5. Keep only if precision/recall improves without worse ambiguity.

## using-brain Promptfoo pilot

Run from the repository root. The runner installs the pinned tools into a temporary directory,
keeps Promptfoo state there and disables sharing, telemetry and cache:

```bash
programs/skill-descriptions/run-using-brain-promptfoo.sh \
  codex programs/skill-descriptions/runs/<date>/using-brain-codex.json

programs/skill-descriptions/run-using-brain-promptfoo.sh \
  claude programs/skill-descriptions/runs/<date>/using-brain-claude.json
```

Before comparing later runs, record the Promptfoo, Codex, Claude Code and model versions plus the
hashes of the active global instruction and `using-brain/SKILL.md` files. Raw outputs remain in the
research repository, not in the Brain.
