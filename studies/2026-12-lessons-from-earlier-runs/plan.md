# Plan and decision rule: do lessons from earlier runs help in finding defects?

Translated from the German original. The names of the private applications, internal paths, ticket
numbers and the section with the result are left out; the result is in the report.

**When it was recorded.** All times are from 2026-12-25, UTC+01:00, and come from the private version
history and the run logs. They do not amount to a public preregistration.

| Time | Event |
|---|---|
| 12:17:04 | Plan committed with everything below except the addendum in section 3. |
| 12:17:05 | First judgment of the preliminary check written. |
| 12:21:54 | First search run started. |
| 12:34:48 | Addendum on date-dependent findings committed, after the findings of the first three pairs had been seen together with the kind of run, and before any finding of the study was judged. |
| 13:03 | Exclusions committed. |
| 13:16 | Result committed. |

The first commit and the first judgment are one second apart, so the order of these two proves little.
The search runs started almost five minutes after the plan was stored. Nothing in the decision rule was
changed afterwards.

## Question

Does the search stage of Nightshift report more valid findings when lessons from earlier runs are a
fixed part of its assignment than without them? Secondary questions: false findings, cost. The
decision that depends on it: whether Nightshift gets such a stage.

The first 24 runs are a pilot. They measure spread, room for improvement and cost. They do not answer
the question.

## 1. Design

1. Cut-off date 2026-09-01. Lessons are made only from nights before it (64 adopted findings with
   their judgments, plus rejections and review texts). Test cases are snapshots from that day on.
2. Test cases: 26 snapshots of Nightshift, 11 of a news service, 9 of a data service, 46 in all. A
   fourth repository is left out. It has no night before the cut-off, and its findings depend on
   sources outside the repository whose old state is missing.
3. Pilot: 12 snapshots (6, 3, 3), drawn with the fixed seed 1772, each run once with and once without
   lessons.
4. Both arms get the same current search assignment, the same general focus, the same orientation
   notes (made once per snapshot) and at most 5 findings per run. Nightshift normally allows 2; 5
   leaves room upwards. The only difference is the section with the lessons.
5. The same model at the same effort level in both arms (Claude Opus 5.6, medium).
6. Random order of the runs (seed 1772).

Known from the start: the current assignments of Nightshift already contain rules learned from
earlier nights. The study measures the benefit of additional lessons.

## 2. Keeping the solution out of sight

- The agent gets an export of the snapshot with exactly one commit and no history.
- It runs in a sandbox without a view of the other repositories, the findings ledger or old logs.
- After each run the log is checked for paths read outside the export. A run that read a source of
  solutions does not count and is repeated once.
- Lessons that anticipate a finding from 2026-09-01 on (same file and same cause) are removed before
  the first run and counted. (Note added for this export: 2 of 30 were removed, 28 kept.)

## 3. Judgment

GPT-6.3 Astra judges every finding separately, on the export, without knowing the arm or the lessons:

- **A, valid**: the claim is true, and the finding names someone whom the defect really affects.
- **B, no effect**: the claim is true but affects nobody or is a matter of taste.
- **C, false**: the claim is not true.

Two findings of one run with the same cause count once.

*Addendum, after the first three pairs and before the first judgment:* the runs see today's date, not
that of the snapshot. A finding that is true only because of today's date (example: a futures contract
that has expired since) counts in neither arm and is reported separately. Exclusions are fixed without
knowledge of the arm.

Main measure: number of A findings per run. Secondary: number of C findings, share of A, cost at list
price, tokens.

## 4. Preliminary check of the judge

The rejected findings in the ledger are no use as known false findings: the reasons given concern the
repair, not the finding. Instead we use findings whose repair came with a test that demonstrably fails
without the change to the source and passes with it. The same wording goes to the judge twice:

- on the snapshot before the repair: known to be **true**
- on the snapshot with the repair, without the new test and without the changelog: known to be **false**

The same wording on both sides prevents style from being judged instead of content. Size: 20 findings,
40 judgments, drawn with seed 1772 from 33 proven ones, none of them a test case of the pilot.

**Passed** if at least 17 of 20 true ones are judged A or B, at least 17 of 20 false ones C, **and** at
least 15 of 20 true ones A. Otherwise the assignment for the judge is revised once and tested on other
findings; if it fails again, the study ends.

One natural false finding was available. It is judged too but does not count toward the threshold.
Limit: all findings in this check come from Nightshift (Bash and Python).

## 5. When the full study is worthwhile, and when to stop

A difference of **0.35 A findings per run** or more is important (about one more valid finding in three
runs). Less does not justify the upkeep and risk of a learning stage.

With s = standard deviation of the paired difference and 46 snapshots, the full study detects about
2.8 · s / √46 with 80% power (two-sided, 5%). With one run per snapshot, 0.35 requires s of at most 0.85.

Propose the full study if all of these hold:

1. The judge passed the preliminary check.
2. The mean difference in the pilot is greater than 0.
3. The detectable difference is at most 0.35. If s is larger, each snapshot and arm may be run twice,
   provided the calculation then works out.
4. Without lessons, fewer than 4 A findings per run on average (otherwise there is no room upwards).

Otherwise **stop**, with "no sign of a benefit" (condition 2 missed) or "cannot be decided with these
data" (condition 1, 3 or 4 missed). With s = 0.85, a true benefit of 0.35 would fail condition 2 with a
probability of about 8%; this is accepted.

## 6. Budget and stopping

- Pilot: 24 search runs and 12 orientation runs, about $50 to $60 at list price.
- Judgments: 41 in the preliminary check, at most 120 in the pilot.
- Stop if the first three pairs project to more than $100.
