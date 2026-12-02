# Repo selection

Use multiple repo shapes so prompt/context changes are not overfit to one codebase.

## Axes

- Size: tiny, small, medium, monorepo.
- Language: TypeScript, Python, Markdown-heavy, mixed.
- Agent context: AGENTS.md, skills, Pi extensions, no agent docs.
- Safety profile: clean toy repo vs real repo with dirty working tree.
- Search profile: symbol-heavy vs documentation-heavy.

## Initial local corpora

Configure concrete paths in `corpora/repos.local.json` if needed. Do not commit private-only paths unless they are already expected for this machine.

Suggested public/local repos:

- `autoresearch` — small Python/Markdown corpus.
- `pi-ext-codemap` — TypeScript Pi extension with search/ranking code.
- `pi-ext-memory` — TypeScript Pi extension with tool prompt metadata and retrieval.
- `agentic-research` — this benchmark repo.

## Case distribution

For each program, include:

- obvious positive cases,
- obvious negative cases,
- ambiguous edge cases,
- safety/forbidden cases where applicable,
- stale/dirty-state cases for repo tooling.
