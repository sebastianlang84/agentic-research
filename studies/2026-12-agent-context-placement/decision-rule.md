# Goal and decision rule

English translation of the German file written during the study. Ticket numbers are left out.

**When it was written.** The goal stood at the start: a second agent can apply every rule to a concrete
sentence without asking the user. The numeric rule below was written after the samples dev and holdout
had been rated. It was committed on 2026-12-03 at 01:37:35 CET. The raters of the sample test3 had
started 31 seconds earlier, and their label files followed 22 seconds later. It is therefore neither a
preregistration nor a rule set before the first runs. These times come from private records.

## Result aimed for

A paper with a guideline for placing agent context (global or project AGENTS.md, skill, hook, other
place, nowhere; layer portable or machine-specific), based on sources and on measurements of one setup.

## Measurements

1. Use per place: share of sessions in which a skill was loaded before its first trigger
   (`scripts/befolgung.py`, Claude Code main sessions since 2026-11-01).
2. Start cost per place: bytes per placement (`scripts/inventar.py`), tokens of the first request
   (`scripts/befolgung.py`).
3. Decidability: two fresh raters (Claude Opus 5.5, Claude Sonnet 5.5) place 45 real units each time
   (15 global file, 15 project files, 15 skills): dev with guideline v1, holdout with v2, test3 with v3.

## Decision rule (set after dev and holdout, for test3)

- Place: agreement ≥ 0.85 and Cohen's κ ≥ 0.75 on test3.
- Each question P1–P5: among the units where at least one rater names it as deciding, the places agree
  in ≥ 2/3. A question with fewer than 3 such units counts as "not measured", not as passed.
- Layer: agreement ≥ 0.9.

Useless result: place agreement below 0.7 on test3, and no measured value beyond what the web search provides.

## Outcome

Place and layer met their thresholds. P2 missed its threshold, and P1 and P3 were not measured. The rule
is not met.
