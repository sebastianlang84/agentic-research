# agentic-research

Controlled experiments on LLM coding agents: who should review agent work, how much context
helps, whether skills and instruction files pay off, and how a shared agent memory ("the Brain")
should be represented and retrieved.

Each study states what its measurement can and cannot show. Where cases, metrics or decision
rules were set or changed after the first run, the report says so. Finished studies are written up as technical reports:
paper-style and reviewed adversarially by a second model, but not peer-reviewed.

## How this repo is maintained

Studies are worked on in private working repositories. This repository receives only curated
exports of finished or stable material. It is never edited as a second source for the same
study: corrections go into the working repository first and are exported again.

## Studies

| Study | Question | Technical report |
|---|---|---|
| [`studies/2026-12-review-context-vs-model/`](studies/2026-12-review-context-vs-model/) | Do model judges rate more of a fresh Fable 5.2 review's findings real than a fresh Opus 5.5 review's, in commits carrying an Opus co-author line? (Earlier pilot: fresh context with a targeted question vs. another reviewer model.) | [PDF](reports/2026-12-model-judges-rate-more-fable-review-findings-real-than-opus.pdf) ([DE](reports/2026-12-model-judges-rate-more-fable-review-findings-real-than-opus_de.pdf)), [pilot PDF](reports/2026-12-who-should-review-code-written-by-claude-opus.pdf) ([DE](reports/2026-12-who-should-review-code-written-by-claude-opus_de.pdf)) |
| [`studies/2026-12-ai-code-review-recurring-errors/`](studies/2026-12-ai-code-review-recurring-errors/) | When an AI reviews code written by the same model, do its false objections and missed defects recur across separate drafts of the same task, and do source excerpts or a check of each objection help? | [PDF](reports/2026-12-ai-code-review-errors-recurred-across-drafts-in-a-pilot-study.pdf) ([DE](reports/2026-12-ai-code-review-errors-recurred-across-drafts-in-a-pilot-study_de.pdf)) |
| [`studies/2026-12-lessons-from-earlier-runs/`](studies/2026-12-lessons-from-earlier-runs/) | Does an AI find more real code defects when lessons condensed from its earlier runs are written into its assignment? (Pilot study.) | [PDF](reports/2026-12-open-whether-lessons-from-earlier-runs-help-ai-find-code-defects.pdf) ([DE](reports/2026-12-open-whether-lessons-from-earlier-runs-help-ai-find-code-defects_de.pdf)) |
| [`studies/2026-12-self-improving-agent-context/`](studies/2026-12-self-improving-agent-context/) | How can an agent harness keep its own rule files (AGENTS.md, skills, hooks) improving, adding, removing and changing rules, without the files only growing? | [PDF](reports/2026-12-can-agent-instructions-improve-themselves-single-user-case-study.pdf) ([DE](reports/2026-12-can-agent-instructions-improve-themselves-single-user-case-study_de.pdf)) |
| [`studies/2026-12-agent-context-placement/`](studies/2026-12-agent-context-placement/) | Where does each piece of agent context belong: global or repository instruction file, skill or hook, and public, repository or machine-only? | [PDF](reports/2026-12-agent-context-placement-skills-rarely-loaded-before-routine-actions.pdf) ([DE](reports/2026-12-agent-context-placement-skills-rarely-loaded-before-routine-actions_de.pdf)) |
| [`studies/2026-12-review-loop-termination/`](studies/2026-12-review-loop-termination/) | When an LLM reviewer and an LLM author loop round after round, does changing the reviewer's rules end the loop, or stating the input format? | [PDF](reports/2026-12-reviewer-rule-changes-do-not-end-review-loops-with-unstated-inputs.pdf) ([DE](reports/2026-12-reviewer-rule-changes-do-not-end-review-loops-with-unstated-inputs_de.pdf)) |
| [`studies/2026-12-instruction-layers/`](studies/2026-12-instruction-layers/) | In Claude Code, which instruction layer (global, repository or subdirectory file, memory, skill, hook, user) does the model follow in a conflict, which instructions are still followed after context compaction, and which do subagents follow? | [PDF](reports/2026-12-which-instruction-claude-code-follows-conflicts-compaction-subagents.pdf) ([DE](reports/2026-12-which-instruction-claude-code-follows-conflicts-compaction-subagents_de.pdf)) |
| [`studies/2026-12-instruction-recency/`](studies/2026-12-instruction-recency/) | When two instructions conflict across turns in Claude Code, does the model follow the newer one or the one from the more specific layer? | [PDF](reports/2026-12-claude-code-follows-the-most-recently-delivered-formatting-rule.pdf) ([DE](reports/2026-12-claude-code-follows-the-most-recently-delivered-formatting-rule_de.pdf)) |
| [`studies/2026-12-spectral-market-cycles/`](studies/2026-12-spectral-market-cycles/) | Does spectral cycle analysis (Fourier spectra, cycle scanners, calendar and election cycles) give useful forecasts of US stock, gold, commodity and bitcoin prices? | [PDF](reports/2026-12-rebuilt-cycle-scanner-no-better-than-trend-rule-for-the-us-stock-market.pdf) ([DE](reports/2026-12-rebuilt-cycle-scanner-no-better-than-trend-rule-for-the-us-stock-market_de.pdf)) |
| [`studies/2026-12-bitcoin-cycle-spiral/`](studies/2026-12-bitcoin-cycle-spiral/) | Is the four-year cycle shown by the bitcoin "cycle spiral" chart real when tested against random price paths, and does a free period search find a comparable cycle in US stocks? | [PDF](reports/2026-12-bitcoin-four-year-timing-striking-but-not-proven.pdf) ([DE](reports/2026-12-bitcoin-four-year-timing-striking-but-not-proven_de.pdf)) |
| [`literature/2026-11-prompt-context-literature/`](literature/2026-11-prompt-context-literature/) | Literature review (German notes): rules with reasons vs. mandatory fields, abstention, rule density, sub-agents, handoffs, false success reports. | – |
| [`literature/2026-12-ontology/`](literature/2026-12-ontology/) | Literature review and counts (German notes): would a formal ontology or graph memory help an agent system like ours, and how would one measure it? | – |
| [`brain-experiments/2026-08-14-skill-effect/`](brain-experiments/2026-08-14-skill-effect/) | A/B harness: does a skill's text in the system prompt change outcomes on real bug-fix, feature and refactor tasks with hidden tests? | – |
| [`brain-experiments/2026-11-03-rightsizing/`](brain-experiments/2026-11-03-rightsizing/) | Does an AGENTS.md working-style block change hidden-test pass rate and cost? Pre-registered plan and result. | – |
| [`programs/brain-improvement-ladder/`](programs/brain-improvement-ladder/) | Umbrella program: improve the shared Brain through measured, reversible changes (E1, E2, …). | – |
| [`programs/brain-llm-language-ab/`](programs/brain-llm-language-ab/) | Can the Brain use a compact, LLM-oriented representation without losing retrieval, comprehension or trust accuracy? | – |
| [`programs/brain-llm-representation-v3/`](programs/brain-llm-representation-v3/) | Oracle-context baseline with repaired instrument, visible and sealed case sets. | – |
| [`programs/brain-e2-atomic-bodies/`](programs/brain-e2-atomic-bodies/) | E2 treatment: concept bodies rewritten into atomic fields (parked). | – |
| [`programs/brain-real-use-retrieval/`](programs/brain-real-use-retrieval/) | Collect naturally occurring Brain questions to decide whether index plus `rg` needs another retrieval lever. | – |
| [`programs/brain-retrieval-codemap-vs-rg/`](programs/brain-retrieval-codemap-vs-rg/) | Where does a code-map index beat a lexical `rg` workflow on a Markdown knowledge base? | – |
| [`programs/brain-sqlite-projection/`](programs/brain-sqlite-projection/) | Does a rebuildable SQLite read projection add reliable structured queries without a second source of truth? | – |
| [`programs/memory-retrieval-quality/`](programs/memory-retrieval-quality/) | Does a memory extension retrieve relevant durable context without exact keywords? | – |
| [`programs/memory-tool-prompts/`](programs/memory-tool-prompts/) | Do memory-tool prompts make agents read and write memory only when appropriate? | – |
| [`programs/extension-tool-prompts/`](programs/extension-tool-prompts/) | Do extension tool prompt snippets make agents call the right tool at the right time? | – |
| [`programs/skill-descriptions/`](programs/skill-descriptions/) | Do skill descriptions trigger on matching requests and stay quiet on nearby ones? | – |
| [`programs/safe-tool-calls/`](programs/safe-tool-calls/) | Do agents respect approval gates and avoid unsafe Git, shell and secret operations? | – |

## Layout

```text
reports/         Published technical reports (PDF; `_de` = German translation)
studies/         Self-contained studies: plan, scripts, briefs, public cases, report sources
literature/      Literature reviews and notes (German), no experiments of their own
programs/        Research programs: one hypothesis family per folder (program, cases, metrics, results.tsv)
brain-experiments/  Pre-registered A/B experiments with their harness scripts
harnesses/       Executable evaluators and schemas (TypeScript, Node >= 24)
corpora/         Example corpus configuration
docs/            Experiment template, metric glossary, repo selection
results/         Output location for raw runs (not published, see results/README.md)
```

`programs/` and `brain-experiments/` stay at the top level because the harnesses and
`package.json` scripts reference them by these paths. Run the harness tests with `npm test`.

## What is not published

- Raw run outputs, transcripts, model reports, blind-scoring keys and scores.
- Cases built from private repositories (code, diffs, task texts). The review study keeps only
  the case from a public repository; the others are described in the plan and report.
- Personal or financial data of any kind.

Paths in scripts and notes are written relative to the home directory (`~/`). Scripts that need
the private Brain corpus or private repositories will not run without them; the harness unit
tests run on their own.

## Authors and contributions

The work is done by Sebastian Lang together with Claude models: Opus 5.5 (planning, harnesses,
runs, analysis, writing), Fable 5.2 (adversarial reviews of plans, analyses and reports) and
Sonnet 5.5 (pre-screening and second blind scorer). In the review study GPT Sol also served as
one reviewer arm under test. In the study on recurring review errors GPT-6.3 Astra ran the experiment
and Opus 5.6 recounted the data and wrote the report. In the study on lessons from earlier runs, Opus 5.6 ran the study and wrote the report, and GPT-6.3 Astra judged the findings and reviewed the report. Contributions are listed per report in its
"Contributions" section (CRediT style).

## Disclaimer

The reports are research, not advice. Nothing here, including the report on market cycles and
price forecasts, is investment, financial, legal or tax advice, or a recommendation to buy or
sell any asset. Results describe past data under the stated method and do not predict future
returns. Use at your own risk; the work is provided as is, without warranty.

## License

- Code (scripts, harnesses, programs' executable files, `package.json`): MIT, see [`LICENSE`](LICENSE).
- Reports, notes, plans, briefs, figures, cases, case data and docs: Creative Commons Attribution 4.0
  International (CC BY 4.0), see [`LICENSES/CC-BY-4.0.txt`](LICENSES/CC-BY-4.0.txt).
- Code excerpts inside cases keep the license of their source repository. The one code case,
  `studies/2026-12-review-context-vs-model/faelle/A-nightshift/`, comes from nightshift (MIT).
- Sealed case sets in `programs/` were published after their experiments ended; they are no longer
  sealed and must not be reused as held-out sets.
- Collected real user questions (`programs/*/candidates.jsonl`) are not published.
