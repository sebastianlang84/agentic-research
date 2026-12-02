# Review of the revision

## Status of the first review's findings

1. **Partly fixed.** The abstract no longer claims complementarity, and the 8.5 control, the debatable-findings load, the 0.47 / 1.16 / 0.13 cost and the confound statement are all in. What remains is §8, which still states "Self-review and fresh review missed partly different defects" as a result, without saying it is post hoc and does not pass the rule.
2. **Partly fixed.** The cell-level reading, the overall GPT hint, the md-03 label and the headroom definition for half hits are in. The rule as applied still differs from the plan (new finding A).
3. **Partly fixed.** The md-05 result is reported under both scorings and the limitations name the scorer and author identity. Nothing was rescored: there is no written half-hit criterion, no non-Claude or human scorer and no normalised reports (new finding D).
4. **Fixed.** The 0 / 16 split per arm is reported, the "no additional defect" sentence is gone and the yield is declared unmeasured. The 16 remain unresolved by hand, which the paper discloses.
5. **Partly fixed.** The unit of analysis, the paired design, the commit volume and the two-fresh-review control are in. The case count and the GPT quota still do not follow from the data (new findings C and E).
6. **Fixed, with one exception.** §3.3 still says the pre-screen "biases none", while §6 says it may bias against the fresh arms.

## New problems

**A. BLOCKER — Abstract, §3.4, §4.2 "Pre-set analysis", Table 2, §8: the "rule fixed before the runs" is not the plan's rule, and the headline flips under the plan's own design.**
- **Mixed repetitions:** the paper takes differences over three repetitions but the spread over r1–r2 only. The plan fixed two repetitions.
- **Plan design (r1–r2 only), from `je_pflanzung`:** the cell means are self 0.69, Fable 0.69, fresh Opus 0.375 and GPT 0.125.
  - Fable − Opus is +0.31, which exceeds both spreads (0.125 and 0.25), so it is a hint.
  - GPT − Opus is −0.25, which does not exceed 0.25, so it is no hint.
  - This is the reverse of the abstract's "only GPT differs; Fable against Opus shows no difference".
- **Three repetitions throughout:** with the max–min range as spread, Opus has 0.375, and the GPT difference of −0.33 no longer passes either.
- **"Both cells":** this wording is not in the plan, which says "Streuung … derselben Zelle". The JSON carries a mean spread of 0.1875. Against that, or against the arm's own spread, the +0.21 for self and for Fable would both count as hints. The paper presents the strictest reading as pre-set.
- **Unreconciled figure:** the JSON's only pre-computed effect is Fable − Opus = 0.104, while the paper uses 0.21. I cannot reconstruct the 0.104 from the artifacts (UNVERIFIED), and the paper does not explain it.
- **Silent failure:** a reader takes "Fable equals Opus, only GPT is worse" as rule-backed.
- **Fix:**
  - Show the verdicts under each reading: r1–r2 only, three repetitions throughout, and the mixed version, each against both, own and mean spread.
  - Mark "both cells" and the mixing of repetitions as post-hoc choices.
  - State the headline as "no comparison is robust to the reading of the rule".
  - Reconcile the 0.104.

**B. MAJOR — §5 "Core question", §8: the claims are stronger than the rule allows.**
- **No-effect wording:** "neither better nor worse" appears twice in §5. The rule permits only "no difference shown".
- **Evidence wording:** "found clearly less" appears in §5 and §8. The plan allows hints, not evidence ("Hinweise … keine Belege"), and this hint fails under the plan's two-repetition design (finding A).
- **Fix:** write "no difference shown" and "a hint that GPT Sol finds less". Add the post-hoc caveat to the "partly different defects" sentence in §8.

**C. MAJOR — Abstract, §7, §8: "about 50 cases" does not follow from the data.**
- **Depends on the retracted value:** the standard deviation of 0.5 rests on md-05's +0.83, which the paper itself withdraws. With the consistent scoring the differences are +0.33, 0, +0.33 and −0.33. The standard deviation is then about 0.32 and the case count about 20.
- **Four cases:** a standard deviation from four values is compatible with roughly 16 to several hundred cases.
- **Repetitions:** the 0.5 comes from three-repetition means, while the plan prices two repetitions, so the real spread would be larger.
- **Effect size:** the target of 0.2 is not justified.
- **Knock-on numbers:** the abstract and conclusion state 50 flatly, and the 5,500 commits and USD 128 inherit it. Table 4 also leaves out the added self-review arm.
- **Fix:** give a range (about 20 to 50 or more, by scoring), state the uncertainty in the abstract and conclusion, justify the 0.2 and price the extra arm.

**D. MAJOR — Abstract ("This lead disappears when half hits are scored consistently"), §4.2 "md-05 sensitivity": a hypothetical is stated as a result.**
- **No rescoring:** the reading is an "if" from the unblinded, non-independent lead session.
- **Unverified premise:** it rests on the claim that all seven zero-scored fresh reports name the fallback, including all three from GPT. The artifacts do not show this (UNVERIFIED).
- **Derived numbers:** "GPT Sol 3 of 12", "Fable 8.5" and "fresh Opus 7" are therefore not data.
- **Abstract totals:** the abstract gives only the totals under the scoring the paper calls inconsistent.
- **Fix:**
  - Write "would disappear if …; not rescored".
  - Label the derived totals as hypothetical.
  - Either do the blind rescoring under a written criterion or drop the derived totals from §5.

**E. MINOR — §7 GPT quota.** "Up to 8 points" is not an upper bound. §4.4 itself says the window may have rolled over, in which case the 12 runs took up to 14 points or more. That scales to about 117 points for 100 runs, more than one window. Fix: write "8 to 14 or more points, so 67 to about 117; plan two to three windows".

**F. MINOR — smaller mismatches.**
- **Abstract "blind scorers":** §6 concedes the arm was probably recognisable. Write "model-blind".
- **§4.2 "about ten per pair":** this holds only for self plus Fable (123 / 12). Self plus Opus gives about 7.8.
- **§5 "Practical reading":** [2] and [3] do not support the sentence they are attached to.
- **§5 "the session held the fact in at most one":** this cannot be checked from the artifacts (UNVERIFIED).

===REVIEW COMPLETE===
