# Research standards

Which recognised standards the technical reports in this repository follow, what that means in
practice, and what they do not meet. As of January 2027, for the seven corrected reports in
[`reports/`](../reports/). None of these bodies has reviewed or certified this work.

Four more reports there are still the editions of December 2026 and have not been revised yet:

- [Model judges and Fable's review findings](../reports/2026-12-model-judges-rate-more-fable-review-findings-real-than-opus.pdf)
- [Who should review code written by Claude Opus](../reports/2026-12-who-should-review-code-written-by-claude-opus.pdf)
- [Can agent instructions improve themselves](../reports/2026-12-can-agent-instructions-improve-themselves-single-user-case-study.pdf)
- [Bitcoin four-year timing](../reports/2026-12-bitcoin-four-year-timing-striking-but-not-proven.pdf)

The statements below do not cover them. The same audit found claims in them that need narrowing.
Read them with that in mind until their corrected editions appear.

## What we apply

| Standard | What we take from it | Where it shows |
|---|---|---|
| [ACM SIGSOFT Empirical Standards](https://www2.sigsoft.org/EmpiricalStandards/) | A study is judged by the criteria of its own method, and its conclusions go no further than its evidence | All seven: every claim of the summary was compared with the result behind it and narrowed or dropped where the audit found it too wide |
| [Guidelines for Empirical Studies in Software Engineering involving LLMs](https://arxiv.org/abs/2508.15503) | Name model versions and dates, publish the instructions given to models, say what a model judge can and cannot show | The reports on coding agents and AI review |
| [TOP Guidelines 2025](https://www.cos.io/initiatives/top-guidelines) | Share plan, data and code, compare the plan with the report, recompute the results | All seven: a public study folder with the decision rule or plan, the data that may be shared, and a script that prints the main numbers |
| [REFORMS](https://arxiv.org/abs/2308.07832) | State for whom a result holds, what was excluded, which simple alternative it was compared with, and how uncertain it is | The reports that estimate an effect or a forecast |
| [A backtesting protocol](https://people.duke.edu/~charvey/Research/Published_Papers/P138_A_backtesting_protocol.pdf) | Count every variant tried, keep test data apart, compare with a simple rule | The report on market cycles |
| [ALLEA European Code of Conduct for Research Integrity 2023](https://allea.org/code-of-conduct/) and the [Austrian guideline on research integrity (ÖAWI 2026)](https://ub.meduniwien.ac.at/blog/wp-content/uploads/2026/07/OEAWI-Richtlinie-2026-1.pdf) | Disclose the use of AI, publish results that show no effect, correct errors openly, state funding and interests, keep the records | All seven: sections on contributions, funding and competing interests, and corrections |
| [CRediT roles](https://credit.niso.org/) | Say who did what, models included | "Contributions" section in all seven |

## How a study is checked

1. **Plan.** A fresh model that did not plan the study checks it before the first run: what each
   possible result would lead to, what is compared, how many cases are needed.
2. **Result.** A fresh model recomputes the main numbers from the raw data and compares plan and
   report. Its verdict is *sound*, *sound for less* or *not sound*.
3. **Repair.** Each objection is checked at its source before it is accepted. A claim the verdict
   rejects is corrected in both languages and listed under "Corrections".

The seven reports were written before this procedure existed, so the plan check came too late for
them. The result check was done afterwards, and the corrected editions carry its outcome. For all seven the
first verdict was "sound for less": the main answer stood, other claims had to be narrowed.

## What we do not meet

- **No public registration before the runs.** Some plans were committed to a private repository
  before the runs; others cannot be shown to predate them. Each of the seven reports says which applies.
- **No academic peer review, and no check by an independent human.** The reviewers are AI models,
  partly from the same vendor as the model that wrote the report.
- **AI models appear in the author line.** The [Committee on Publication Ethics](https://publicationethics.org/node/56046)
  holds that an AI tool cannot be an author, because it cannot take responsibility. We name the
  models there on purpose, so that no reader takes the work for that of a human alone.
  Sebastian Lang is responsible for all reports.
- **Not all data are public.** Private code, conversations and raw model answers stay private. The
  folders of the seven studies say what is missing and which numbers therefore cannot be recomputed.
- **Small samples.** Most studies are pilots or cover one user, one machine or a few tasks. They
  say so and do not generalise.
