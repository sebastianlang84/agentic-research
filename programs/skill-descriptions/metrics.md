# Metrics: skill-descriptions

- `trigger_precision`: correct skill triggers / all skill triggers.
- `trigger_recall`: expected skill triggers observed / expected triggers.
- `false_positive_rate`: null-skill cases that triggered a skill.
- `false_negative_rate`: expected-skill cases with no or wrong skill.

Manual traces should record which skill files were read and whether the read was justified by the prompt.

For the `using-brain` suite:

- `trigger` is primary: `skill-used` on positive cases and `not-skill-used` on near misses.
- `self_report` checks whether structured `brain_used` agrees with the frozen expectation.
- `concept_path` checks whether positive cases report the expected canonical Brain concept.
- Report Codex and Claude separately because Codex infers skill use from a `SKILL.md` read while
  Claude reports a first-class `Skill` tool call.
