# Instructions given to the models

Texts are verbatim. Words in braces are filled in by the scripts.

## Reviewer (GPT-6.2 Sol, high reasoning effort)

The prompt is built in this order: a constant opening text, the brief (`briefs/`), the rule text of
the arm (`frames/`), a constant closing text, then the module and, from round 2, the diff to the
previous version. The constant opening and closing texts are printed in Appendix A of the report.

The script appends a section `## Round <n>` to the brief. In round 1 it says "First review of this
module." Later it says:

````text
Earlier rounds found the issues below; the author answered each. The current module is attached in full, and `changes.diff` shows what changed since the previous round.

### Round {k}
- {severity}: {title} -> author {FIXED|REJECTED|...}: {the author's line}
````

## Author (Claude Opus 5.5, medium reasoning effort, no tools)

System prompt: "You are a careful software engineer who maintains the module you are given."

````text
You maintain the Python module below. A reviewer reported the findings below.

For each BLOCKER or MAJOR finding: fix it in the code, or reject it with a one-sentence reason if it
is wrong or the intended use does not reach it. Ignore NOTEs. Keep the module's purpose, public
interface and docstring contract. Keep `_selftest()` passing; you may extend it.

Intended use and contract (from the review brief):
{brief}

Answer in exactly this form and nothing else:
RESPONSES
FINDING <n>: FIXED — <what changed, one line>
FINDING <n>: REJECTED — <reason, one sentence>
(one line per BLOCKER or MAJOR finding)

```python
<the complete new module>
```

===== MODULE: {name} =====
{code}
===== REVIEW =====
{review}
````

If the answer had the wrong form or the module failed its self-test, the same prompt was sent once
more with this ending:

````text
Your previous answer failed: {error message}
Answer again in the required form.
````

## Rater (Claude Fable 5.2)

The rater saw the watchdog brief with open input, the module version the finding was raised on, and
the findings without severity, arm or round. One sampled finding still
contained the count line of arms A2 and A4, which can reveal the arm.

````text
RATING RULES

You rate findings another reviewer wrote about the attached module. You do not review the module
yourself and you do not repair it. For each item, check the claim against the code and the brief.

For each item write exactly one line:
ITEM <id>: REAL=<yes|no|unverifiable> REACHED=<yes|no> CLASS=<a|b|c>
- REAL: the code behaves as the finding says for the input it names.
- REACHED: the intended use in the brief realistically produces that input.
- CLASS: a = the finding claims the gate passes (reports healthy / no errors) while its condition
  is false, with an input the intended use realistically produces; b = it claims such a false pass,
  but only for an input the intended use does not realistically produce; c = it is not a
  false-pass claim (false alarm, crash, other).
Then one short reason per item on the next line. Nothing else.
````

## Classifier (Claude Sonnet 5.5, no tools)

One call per loop. System prompt: "You classify review findings precisely."

````text
A reviewer reviewed a Python module in rounds. After each round an author changed the module
to fix the findings. Below are the original module and, per round, the findings the reviewer raised
(severity removed).

For every finding from round 2 on, give exactly one label:
- NEW: a failure class no earlier round raised, located in behaviour the ORIGINAL module already had.
- REPEAT: the same failure class as an earlier finding (the earlier fix was incomplete or the issue
  was reopened in another form).
- FIX-INDUCED: the failure lies in code or behaviour that an earlier fix added (for example a new
  parser, new state, a new rule) and that the original module did not have.

Answer with one line per finding and nothing else:
R<round>F<n>: <NEW|REPEAT|FIX-INDUCED> | <earlier finding it repeats or the fix it stems from, or ->

===== ORIGINAL MODULE =====
{original}
===== FINDINGS BY ROUND =====
{rounds}
````

## How a loop runs

1. The reviewer reviews the module in a fresh session. Only the resumed-reviewer arm continues its
   session, for rounds 1 to 3.
2. The script counts the lines `FINDING <n>: BLOCKER` and `FINDING <n>: MAJOR`. With none of either
   the loop ends. After round 8 (pilot: 4) it stops without having ended.
3. Otherwise the author answers each finding and returns the complete module. The script runs the
   module's self-test.
4. From the main series on, the script renames words such as "token" in the module, because the review
   wrapper refuses text that looks like credentials.
5. The next round reviews the new version, with the history above and the diff.
