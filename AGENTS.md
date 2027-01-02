# agentic-research: rules for agents

This repository is a curated public export. Studies are worked on in private working
repositories; this repo only receives exports from them. Do not edit a study here as a second
source: change it in its working repository and export again.

## Technical reports

1. Every report names everyone involved, as papers do: in the author line Sebastian Lang and
   the models and agents that took part, plus a "Contributions" section in CRediT style (who did
   conceptualization, methodology, software, investigation, formal analysis, writing, review and
   supervision). The point is transparency: no reader may get the impression that a human did the
   work alone. No quotes from Sebastian, no dates of his contributions.
2. Every report lists the literature it used in a "References" section in IEEE style: numbered
   entries `[1]`, cited in the text as `[1]`. This includes internal sources (notes, repositories)
   with their path.
   - Cite only what was used.
   - A source read only through another one is marked as such ("cited after [n]").
3. Reports are written in English, whatever language the session uses, and each is also published
   in a German translation of the same text (Sebastian, 2026-12-13).
4. A report follows paper style: abstract, introduction, method, results, discussion,
   limitations and future work (the next study, the cases it needs, what it would settle).
   Abstract and short version open with what the study showed or where it points, with the number;
   the limitation follows once, and the result never sounds stronger than it is. Figures are made
   with the `diagram-design` skill. The report is reviewed by GPT-6.3 Astra and filed as PDF.
5. Report files carry descriptive names and live in `reports/`: `<yyyy-mm>-<topic-in-words>.pdf`, for example
   `2026-12-who-should-review-code-written-by-claude-opus.pdf`; the German translation adds `_de`
   (`…-claude-opus_de.pdf`). Never `report.pdf` or similar. The title page carries the label "Technical Report"; reports are
   not peer-reviewed and are not called papers.

## Publication rules

Everything committed here is public. Before an export:

1. No private third-party code or diffs, and no code, diffs or task texts from private
   repositories. Cases from such repositories stay in the working repository; the study README
   says they are withheld.
2. No depot, portfolio, holdings or other financial or personal data.
3. No raw transcripts, run outputs, model reports, scoring keys or scores; summaries in
   `results.tsv` and in reports are fine.
4. No secrets: no API keys, tokens, private keys, credentials or `.env` contents.
5. No absolute home paths or host names; write paths as `~/…` or derive them from the home
   directory in code.
6. No file over 1 MB.
7. Before committing, search all files for API-key prefixes (Anthropic, OpenAI, GitHub, Slack),
   private-key headers, absolute home paths (`/home/<user>/`), host names, e-mail addresses and
   finance terms (depot, portfolio, positions), and review every hit. Search PDFs through
   `pdftotext`, and check that commit author and committer use the GitHub noreply address.

## Licenses

Code is MIT (`LICENSE`); reports, notes, plans, briefs, figures, cases, case data and docs are CC BY 4.0
(`LICENSES/CC-BY-4.0.txt`). Code excerpts in cases keep their source repository's license. New files follow the same split.
