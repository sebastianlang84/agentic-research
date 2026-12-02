# CodeMap vs rg for the shared Brain

## Goal

Measure where CodeMap improves retrieval over a strong lexical `rg` workflow on the real Markdown Brain, and where `rg` remains the better first tool.

## Frozen comparison

- Corpus: `BRAIN_REPO`, defaulting to `~/dev/brain`; every run records Git HEAD and dirty state.
- CodeMap arm: the natural German question is passed unchanged to `codemap search`.
- CodeMap keyword control: the frozen `rg` terms are joined and passed to `codemap search`.
- `rg` arm: each case has frozen, hand-curated literal terms. Matches are ranked by term coverage, inverse document frequency, occurrence count, then path.
- Both arms are scored on the same expected concept paths at `k = 5`.
- Cases and terms were frozen before the first complete run. Their SHA-256 is emitted with every result.

The `rg` arm intentionally represents a competent agent choosing useful keywords, not a raw copy of the question. This gives `rg` a strong baseline but does not measure the human or model effort needed to formulate those terms.

## Case classes

- `exact`: identifiers, names, commands, and explicit vocabulary.
- `semantic`: paraphrased intent without relying on the title wording.
- `relationship`: questions whose answer depends on a decision, cause, or interaction.
- `architecture`: purpose, construction, retrieval, trust, and schema of the Brain.

## Acceptance and decision rule

Do not choose one universal winner. Keep CodeMap in the Brain workflow only if it improves top-1 or MRR on semantic, relationship, or architecture cases. Keep `rg` as the exact-search path unless CodeMap matches its exact-case quality with acceptable latency and output cost.

This first set is a visible development benchmark, not held-out evidence. New retrieval changes need a separately frozen set before they are judged.

## Run

```bash
npm run score:brain-retrieval > /tmp/brain-retrieval.json
```
