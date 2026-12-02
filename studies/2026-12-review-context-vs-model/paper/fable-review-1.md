**1. BLOCKER — Abstract ("Complementarity"), §4.2 "Complementarity", §5 "Practical reading", §8: the house-rule recommendation rests on a difference the paper's own rule calls "no difference shown".**
- **Where the gain comes from:** the step from 8 to 10 of 12 comes entirely from md-06, where the fresh reviewer fills in the self-review's misses. md-05 is already inside the self-review's 8.
- **What the rule says about md-06:** self vs. fresh Opus is −0.33 against a range of 1 (Table 2). Self vs. fresh Fable is −0.67 against a range of 1. Neither is a hint, so "miss different defects" is shown for one direction only (md-05).
- **Missing control:** "10 of 12" is a post-hoc best-of-two paired by repetition index, compared against single reviews. The same computation for fresh Fable plus fresh Opus gives 8.5 of 12, and the paper does not report it.
- **Missing cost:** the combination also adds up the debatable findings (self 60, Fable 63, about 10 per review pair). The practical reading does not mention this.
- **§8 "cost the least":** this holds only for the warm cache. Over all 12 runs the self-review is the most expensive arm (USD 5.69 total, 0.47 per run, 1.16 cold). "Warm right after the work ends" is asserted, not measured.
- **§8 "no reason to believe that fresh context is the active ingredient":** the self arm differs from the fresh arm in context, question, system prompt and role at once. The plan itself names the comparison "Kontext und Frage". The conclusion cannot attribute the result to context.
- **Harm:** a reader adds a self-review step, or reads "self-review equals Fable", on the strength of a difference inside the spread. This passes silently because abstract and conclusion read as rule-backed.
- **Fix:**
  - State complementarity as an unplanned, descriptive observation that does not pass the rule.
  - Add the two-fresh-review control (8.5) and the summed false-alarm load.
  - Give the cost as 0.47 mean, with cold and warm.
  - Reword §8 to "no difference shown between self-review and fresh review; context, question and prompt are confounded".

**2. MAJOR — §3.4 and Table 2: the rule as applied is not the rule as fixed, and the choice of reading decides the headline.**
- **What the plan says:** a difference must exceed the "Streuung zwischen r1 und r2 derselben Zelle". `ergebnis-kurz.json` computes exactly that per cell from r1 and r2 only (`streuung_r1_r2`: self 0.375, Opus fresh 0.25, Fable 0.125, GPT 0; mean 0.1875). It reports one main effect, Fable − Opus = 0.104.
- **What the paper does:** it applies the rule per case, against the larger three-repetition range of the two cells. Table 2 is not in the JSON. The paper discloses the three repetitions but not the move to per-case or the "larger of two" choice.
- **Why it matters:** at cell level the verdicts change.
  - Self − Opus fresh is +0.21. That is below both cells' own spreads (0.375 and 0.25) and only just above the mean spread (0.19).
  - GPT − Opus fresh is −0.33 and exceeds every spread, so it is a hint overall, not "on md-03 only".
- **Degenerate hint on md-03:** the range is 0, so any difference "exceeds" it. No arm found the mechanism there. The hint is "GPT did not point at the location", not the abstract's "misses a defect that Opus partly finds".
- **Headroom on md-03:** no run scored a full hit and the three Claude cells are constant at 0.5. The paper does not say how half hits count for headroom.
- **Fix:**
  - Disclose the per-case reading as a post-hoc deviation.
  - Report both readings side by side.
  - Define headroom for half hits.
  - Label the md-03 result as a location-only difference at zero spread.

**3. MAJOR — §4.2 md-05, §6 "Hit rule", §3.4 "Blinding": the only context hint depends on one scoring call that conflicts with the stated hit rule, made by a non-independent scorer.**
- **The rule (`pflanzungen.md`):** half = right location, other or unclear mechanism.
- **Inconsistent application:**
  - md-03: "right fallback, another mechanism" scored half, nine times.
  - md-05: fresh reports that "flag the same fallback as out of scope" scored 0 for fresh Opus.
  - md-05: fresh Fable scored 0.5 twice, which contradicts the paper's sentence that the fresh reviews "score no hit".
- **Counterexample:** score fresh Opus half on md-05, as on md-03. The difference becomes 0.83 − 0.5 = 0.33 against a range of 0.5, and the hint disappears.
- **Blinding (UNVERIFIED from the artifacts, but follows from the design):** self-review reports are probably recognisable. They come from a different system prompt, have no reviewer format and refer to the design record. The scorers therefore likely knew the arm.
- **Independence:** the primary scorer is Opus 5.5, the same model as the author, the self-reviewer and the lead session that did the hand check. The 47 of 48 agreement is between two Claude scorers and shows consistency, not validity.
- **"Needs session knowledge":** fresh Fable's two half hits on md-05 show the defect is partly reachable without the session.
- **Fix:**
  - Rescore md-05 and md-03 under one written half-hit criterion.
  - Use a non-Claude scorer or the human, on reports normalised for format.
  - Report the md-05 verdict under both scorings.
  - Soften the abstract to "benefits from", not "needs".
  - Add the scorer and author identity to the limitations.

**4. MAJOR — §4.3 "Real": selective reporting; the claim contradicts the second scorer.**
- **What the paper says:** "none of them real in any arm" and "The reviews raised no additional defect that harms in use."
- **What the JSON says:** the second scorer rated 16 further findings real (`zweit.echt`: self 5, Fable 5, Opus fresh 3, GPT 3).
- **Asymmetry:** the paper gives both scorers for "false" but only the primary scorer for "real".
- **Harm:** readers conclude the reviews yield nothing beyond the known defect. That bears directly on the value of any review step, and the scorers disagree 0 against 16.
- **Fix:**
  - Report 0 / 16 per arm.
  - Drop the "no additional defect" sentence.
  - Resolve the 16 by hand against the repository.
  - Note that agreement on other findings is poor, so yield beyond the ground truth is unmeasured.

**5. MAJOR — §7: the extrapolation's sample size and quota do not follow from the data.**
- **Power:** "about 100 scored runs per arm, e.g. 40 cases × 2–3 repetitions" treats repetitions as independent. §6 and §7 themselves say that between-case variance dominates. The effective sample is nearer 40 cases, so the test is underpowered for 20 points unless a paired per-case analysis is specified. None is.
- **Scores:** half hits are not binary, so the proportion formula does not apply as it stands.
- **Effect dilution:** in this block the context effect appeared in only one of the three cases needing outside knowledge, so a pooled 20-point difference is optimistic.
- **GPT quota:** 12 GPT runs left the 5-hour window at 14 %. Scaled to 80 runs that is about 93 %, roughly a full window, not "about half". This is UNVERIFIED only in that the window's starting value is not given.
- **Feasibility:** a yield of 4 from 438 fix commits means 40 cases need about 4,400. The paper states the yield but not this consequence.
- **Planned combination cell:** it needs the two-fresh-review control from finding 1.
- **Fix:**
  - State the analysis unit (case, paired).
  - Recompute the number of cases with an assumed within-case correlation.
  - Correct the GPT quota.
  - State the commit volume required.

**6. MINOR — number and text mismatches, undisclosed points, references, contributions.**

All totals, Table 2 differences and ranges, costs, tokens, the 10 of 12, the 80 and 96 judgements and Table 4 check out against the JSON. The mismatches are:
- **§4.2 md-03:** "Nine of twelve Claude reports" should read nine of nine Claude reports, or nine of twelve reports.
- **§4.2 md-02:** "finds … at least half the time" is wrong for GPT Sol, which scored three half hits and never a full one.
- **Abstract:** "fresh Opus 5.5 (half hits…)" reads as the model name, so the hit count is effectively missing. Write "fresh Opus 5.5: 5.5".
- **§4.1:** "All 60 runs found all four" is loose, because each run saw only its own case's defects.
- **Limitations not named:**
  - Only one control case without outside knowledge survived (md-01 was dropped), so the plan's control expectation is untestable.
  - The pre-screen used the same targeted fresh question as the fresh arms, which selects against them.
  - The ground truth covers only the defect that was later fixed.
  - Fable 5.2 is both an arm and the reviewer of the plan and the paper.
  - Opus is at once the author, an arm, the analyst and the primary scorer.
- **References:**
  - The list uses "1." instead of "[1]".
  - "Advani" has no initials.
  - [5] and [6] are quoted via the internal note [7], including a verbatim quote and an AUROC figure not checked against the primary sources.
  - Most references are local paths with no access for readers.
  - [7] is never cited in the text.
- **Contributions:** the human and model roles are separable. The list should add that no human verified the data or the scores.

===REVIEW COMPLETE===
