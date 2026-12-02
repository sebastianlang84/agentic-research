# Brain real-use case collector

Proposes cases for `programs/brain-real-use-retrieval/` from local Claude Code and Codex
transcripts, so the 25-case freeze does not depend on an agent remembering to log.

Signal, in order of reliability: a Brain concept file (`.md` under `~/dev/brain` or
`~/.agents/brain`) opened by `Read` or by `cat`/`sed`/`head`/`tail` in a shell call, in the turn
of a user message or the turn after; or a `using-brain` skill call. Transcript parsing is a copy
of the shapes in `~/dev/brain/tools/mine_sessions.py` (`transcripts.ts`); path and command
classification reuses `harnesses/brain-agentic-baseline/trace.ts`.

```bash
npm run collect:brain-real-use -- --since 2026-08-24 --dry-run --verbose
npm run collect:brain-real-use -- --since 2026-08-24          # writes candidates.jsonl
npm run collect:brain-real-use -- --reject <id>[,...] --reason "..."   # marks rejected
npm run collect:brain-real-use -- --accept <id>[,<id>...]     # appends to cases.json
```

Flags: `--claude-root`, `--codex-root` (transcript roots), `--brain-repo`, `--cases`,
`--candidates`. `--since` filters by transcript mtime and by the user message timestamp.

## Review file

`programs/brain-real-use-retrieval/candidates.jsonl`, one JSON object per line, `status`
`pending` until a human accepts or rejects it. The reviewer fills `expectedPaths` (and optionally
`slug`) in place; `--accept` refuses a candidate with empty `expectedPaths`, one that is not
`pending`, or one whose `observedAt` already exists in `cases.json`. It never changes the program
status; at the target count it only prints that the freeze point is reached.

Candidate fields follow the case record. Extra review-only fields (`candidateId`, `status`,
`harness`, `cwd`, `slug`) are dropped on accept. `irrelevantOpenedPaths` is computed from
`openedConceptPaths` minus `expectedPaths`.

- `observedAt`: timestamp of the user record. Hand-logged cases can differ by milliseconds, so a
  case within two seconds counts as a duplicate.
- `question`: the user text verbatim, minus injected `<system-reminder>` blocks, with the secret
  patterns from `mine_sessions.py` redacted. This is the only user text kept.
- `corpusGit.head`: `git log -1 --until=observedAt` in the Brain repo; `dirty` is `null` because
  the working-tree state at that time is not recoverable.
- `brainContextBytes`: exact bytes of opened concept files. `Read` uses the harness's recorded
  file content (the read range for partial reads); shell opens use the command's stdout. Index
  files (`index.md`) are listed in `notes` and not counted. A shell call that mixes an open with
  other commands, or a Codex exec script with several commands, cannot be split; `notes` says so.
- `retrievalRoute`: first-occurrence order of `skill`, `rg-inventory`, `index-walk`,
  `known-concept`, joined with `-then-`.
- `explicitUserFeedback`: `accepted-next-step` only when the next user message is a short
  acceptance (`ja`, `passt`, `ok`, `mach`, ...); otherwise `none`.

## Skipped turns

Counts are printed per run; `--verbose` lists the dropped turns that had a Brain signal.

- `follow-up`: a short go-ahead (an acceptance marker, or ≤25 chars without `?`). Its reads are
  attributed to the previous user turn.
- `creates-knowledge`: the question matches a record-this marker (`schreib*`, `notier*`,
  `speicher*`, `festhalt*`, `ableg*`, `dokumentier*`, `ins brain`, `record this`, `write this
  down`, ...). Write order is deliberately not used: an agent that finishes earlier work before
  it reads looks like write-before-read, and `real-003` read six concepts and then stored a new
  method. Brain files written or created in the window are named in `notes` instead, so the
  reviewer decides; the `--verbose` listing shows marker drops for veto.
- `long-turn` (>1500 chars, a paste or spec), `short-turn` (<8 chars), `before-since`,
  `duplicate-case`, `duplicate-candidate` (already in `candidates.jsonl`, or the same question
  verbatim earlier in the scan; a repeated question is a replayed test prompt, and the kept copy
  says so in `notes`).

Sidechain (subagent) records, meta records, slash-command expansions, skill bodies, AGENTS.md
payloads and continuation recaps are not user turns. No transcript path or session id leaves the
parser.

## Schedule

`~/.config/systemd/user/brain-real-use-collect.timer` runs the collector nightly at 04:30 (free
slot between the market-digest backup and nightshift) over the last seven days of transcripts and
appends pending candidates to `candidates.jsonl`. It never accepts, never freezes, and does not
notify; a reviewer asks an agent for the pending list, fills `expectedPaths`, and accepts.
Check: `systemctl --user list-timers | grep brain-real` and
`journalctl --user -u brain-real-use-collect.service -n 20`.
