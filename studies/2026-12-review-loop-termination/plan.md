# Plan and decision rule

This is a newly worded English version of the working plan. Internal references, quotas and session
details are left out.

**When it was recorded.** The plan names 4 December 2026, before any model run, as its date. The
version history does not prove this: the first archived version already sits next to the results of
the pilot and of 46 rounds of the main series. When the decision rule was written cannot be verified.
The report therefore applies it in retrospect. According to the run log, the archived version precedes
the continuation of the main series, the control-gate loops and the contract arms.

## Question

Which wording of the review rules makes a loop of review and repair end?

## Hypothesis

The rule "a gate that can pass while its condition is false is always at least MAJOR" leaves the set
of possible findings unbounded when the input is open. The limit of six findings without a count of
the rest hides this.

## Design

- Two modules: a watchdog whose brief leaves the input open, and a control gate with a closed schema.
  Both hold planted defects.
- Five rule texts (`frames/`), at least two repetitions each.
- A loop ends at the first round with 0 BLOCKER and 0 MAJOR. After round 8 it is censored and counts
  as 9. The pilot stops after round 4.
- Every round uses a fresh reviewer session, because the review wrapper refuses a fourth resumed
  round. The brief carries the history of findings and answers.
- Reviewer GPT-6.2 Sol at high effort, author Claude Opus 5.5 at medium effort without tools.

## Decision rule

An arm "ends where the baseline does not" if all its repetitions end within the limit and no
repetition of the baseline does.

The hypothesis counts as **supported** if all three hold:

1. the baseline is censored on the watchdog in all repetitions;
2. it ends on the control gate within 5 rounds in all repetitions;
3. the arm with the scoped exemption ends on the watchdog in all repetitions.

It counts as **refuted** if the baseline ends on the watchdog in all repetitions, or if scoping the
exemption changes nothing while another rule change does. Everything else is **undecided** and is
reported with the counts.

The plan also says that equal behaviour of all arms on the watchdog would make the hypothesis "not
reproducible". The report follows the more specific rule above, which gives "undecided".

Further readings:

- Count line: a round with more findings beyond the limit than within it shows hidden findings.
- Recall: planted defects that an arm misses in round 1 and the baseline finds are reported per arm.
- Late findings: a second model rates a sample from rounds 1–2 and 5–8 without seeing arm or round.

## Later additions

1. **Noted as made during the pilot, before the main series.** A baseline arm with a resumed reviewer
   session for rounds 1 to 3, and a rating of whether a finding counts only through the exemption. The
   time noted for it lies after the start of the resumed loops, so the order cannot be verified.
2. **After the main series, with its results known.** The contract arms: the same watchdog with a
   brief that states its input, first under A0 and A4, then under A1 and A3, two repetitions each.
   They are exploratory and not covered by the decision rule.
3. **Defect in the script, found during the contract arms.** The parser for the history knew only
   FIXED and REJECTED, so other answers reached the reviewer as "NO ANSWER". Three of the four A0 and
   A1 contract loops were affected. Both arms were run again as repetitions 3 and 4 with the corrected
   parser. The report counts these and also gives the replaced ones.
4. **Probes.** They were not planned and were added after the first review of the report.
