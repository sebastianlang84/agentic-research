# Review decisions on fixed submissions

This is a descriptive comparison. [Lu et al.](https://arxiv.org/abs/2505.17928)
evaluate review context and filtering on C++ changes. They cannot price this
local workflow or establish its detection performance. The unit is a given
first submission from the concurrent 60-attempt study. Use all 20 attempts
of sequence 1 for development and report sequences 2 and 3 separately as
40 repeat observations. They cover the same ten tasks. They are not 40
independent requirements or unseen tasks. Freeze inputs, retrieval and review
rules at the development boundary, with a record of any deviations.
In the first 18 records an initial review averaged about eight seconds and
a repair round 136 seconds. Small changes in repair frequency can dominate.
There is no paired variance estimate for these policies. Even zero additional
misses in ten independent tasks would permit a one-sided 95% upper risk of
1 - 0.05^(1/10), about 26%, under a common Bernoulli risk. This is a pilot,
not a statistical equivalence test.

* A uses the original brief, patch, review and measured workflow.
* B adds deterministic extracts of the base code, callers and contracts to
  the same initial review task. No answers, findings, test results or later
  state. The diff takes precedence over excerpts of the unchanged base.
* C starts with A. For a flagged review only, a fresh verifier receives its
  individual objections, the request, patch and the same context bundle as B.
  Suppress only objections explicitly refuted with evidence. A failed
  reproduction alone, an ambiguous response or incomplete evidence keeps the
  objection. Preserve the wording of retained findings. No rescoring with the
  hidden tests. Every review uses Astra medium with no tools. Counterbalance
  B/C execution order. Count fresh input, cache reads and output separately.
* Hold all implementation work up to and including the original focused tests
  fixed. Apply the same one-repair rule, same model, limits and installed
  skills as the original author. Reuse an identical delivered repair prompt on
  the same starting submission, with its exact measured cost. Otherwise perform
  the repair on a separate copy. Recheck using the assigned review policy
  and focused tests. No second repair. C's extra verifier also applies on
  disputed follow-up reviews. Count costs even when a result is rejected.
* Compare discovery on the same initial patches, separately from remaining
  faults after repair. Match concrete defects across reviewers by requirement,
  trigger and effect. Inspect independently, with original and repaired code,
  focused tests, independent examples including clean reviews, source guarantees,
  and hidden failures. Keep disagreements and unverified evidence explicit.
  Review a case without showing the policy label, verdict or cost where
  feasible. The adjudicator's own errors remain possible. Keep counts of
  prevented false alarms, additional findings, lost detections, and new
  regressions. Reconcile retained earlier behavior against the same prior
  accepted changes within each original chain.
* Report measured work per attempt and per accepted result, including failures.
  The common author, policy-specific review, context extraction, verification,
  repair, retest and follow-up review all count. Local CPU measures commands and
  context preparation. Wall time includes in-call commands. Do not double
  charge. Independent adjudication, comparison infrastructure, earlier practice
  and application-wide integration are separate. A's integration time may be
  shown only as a common sensitivity assumption, as alternative chains are not
  built or deployed. B and C operate on A's fixed input histories. No estimate
  of downstream work on a hypothetical alternate product, fees or human hours.
* No observed improvement unless every confirmed A defect remains identified,
  no new material fault escapes, accepted coverage is preserved and total cost
  falls. Disclose conflicting dimensions, insufficient evidence and missing
  usage. Report results by task, prior test system, development vs repeats.

## Accounting and reproducibility

Use compare_run.py pilot once before the cost check. compare_run.py 20
records development. The resume entrypoint starts at the boundary and
reacts to later additions to the parent progress file. compare_quality.py
is triggered by the resulting summary. A stopped model attempt requires
inspection of its durable receipts before resuming. Never replace a
completed model call. The same task-local source selection was prepared
once by a separate reader without the findings. In addition to per-call
extraction, show the full selection effort once per contextual strategy
and the amortized cost over all 60 positions. This estimate covers the
reader's assignment, not a fully automated retrieval service. The physical
experiment shares calls across strategies. Never add policy totals to
estimate physical consumption.

The checks folder holds disposable probe receipts. Probes beyond the frozen
suite are diagnostic only. They include examples motivated by reviewer
claims, so they cannot measure absolute recall. A known delivered change
can itself fail one. The monitor probe observes invocation, not delivery.
The initial five conditional-brief examples were extended to ten after the
first baseline follow-up uncovered five further claims. Apply the ten
uniformly to all corresponding submissions. A supplemental failure needs
inspection of the call path and the assertion. A skip is never a success.

For each position, masked.json identifies the claims and candidate hashes.
The separate rulings.json binds the digest of that file to evidence per
claim (label, evidence, detects) and patch (defects, evidence, open).
An empty defects mapping requires evidence even on clean reviews. A claim
may detect several defect IDs. Repeated mentions of one defect earn one
hit per stage. compare_result.py checks coverage before group reporting.
Report fresh tokens, cached tokens, outputs, command CPU and elapsed seconds
separately. Include the common work in both denominators. Review and
focused checks, automatic admission, independently supported errors and
unresolved cases are distinct. A green automatic admission containing a
confirmed defect is an escape. A rejected patch is not a delivered result,
even if the rejection is subsequently shown to be wrong.

## Development decisions before validation

For positions 1–20 C required a named file and line in the verifier's
explanation. A control showed that even “not reproducible” could pass
this syntactic check. For 21–60 the verifier also has to quote text from
a numbered source line. The parser checks the quote and rejects explicit
failure to reproduce. Reasons still require human assessment against the
evidence. A literal match cannot establish logical entailment. Compare
the two phases separately. A total across all 60 describes a changing
workflow. Treat any additional escape as a loss even if the same defect
was present in a rejected A candidate. Pre-lock the validation files
before development ends and verify the lock at the boundary.
