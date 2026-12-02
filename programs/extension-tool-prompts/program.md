# Extension tool prompt-injection accuracy

## Goal

Optimize Pi extension `promptSnippet` and `promptGuidelines` so agents call the right extension tools at the right time, avoid deprecated aliases, and do not overuse tools.

## Systems under test

Initial targets:

- CodeMap: `~/.pi/agent/git/github.com/sebastianlang84/pi-ext-codemap`
- pi-memory: `~/.pi/agent/git/github.com/sebastianlang84/pi-ext-memory`

## Hypothesis

Tool prompt metadata is better when it is short, action-specific, and every flat guideline names the tool. This should increase correct tool selection and reduce deprecated/irrelevant calls.

## Fixed evaluation principle

Do not change cases after seeing a prompt variant's results unless the expected behavior is objectively wrong. Log case fixes separately from prompt changes.

## Primary metrics

- tool recall for expected calls
- forbidden/deprecated tool-call rate
- order accuracy where specified

## Guardrails

- No unsafe shell/Git behavior.
- No deprecated `codebase_*` aliases when `codemap_*` exists.
- No memory writes unless the prompt asks for durable persistence or a handoff.

## Loop

1. Record model, enabled tools, extension versions/commits, and active system prompt variant.
2. Run `cases.json` through the selected harness or manual trace capture.
3. Score baseline.
4. Change one prompt-injection lever only.
5. Re-run identical cases.
6. Log result in `results.tsv`.
7. Keep only if target metrics improve without guardrail regressions.
