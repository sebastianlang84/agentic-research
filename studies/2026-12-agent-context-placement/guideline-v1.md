# Placement guideline for agent context, v1 (draft for the dev sample)

Apply to one instruction unit at a time (a sentence or list item). Answer the questions in order;
the first that applies decides the PLACE. Then answer L for the LAYER. Decide from the unit, its
file and the file system alone; never ask the user.

## PLACE

P1 Not an instruction to an agent? The unit records product truth (how a system works, its
API, its data), a decision with its reasons, open work, or history, and changes no agent action.
→ OTHER (its repo docs, an ADR, the ticket, or memory).

P2 Derivable? An agent doing the task the unit is about would anyway read a file or run a command
that states the same thing (code, config, `--help`, schema, the README it must open, git log).
Also: the unit only names another skill to route there, and that skill's description already
covers the situation. → NONE (delete).

P3 Mechanically checkable? A violation is visible in a tool call's input (command, path, file
content) and a script can decide it without model judgment. → HOOK (a hook or permission rule;
text keeps at most one sentence saying what is blocked and why).

P4 Always on? The unit governs every reply, every turn or every task in its scope, or it is a gate
that must fire although the user's request does not name it ("before X, do Y", "never Z").
→ AGENTS.md: GLOBAL if it holds in every repository and directory, else REPO.
A gate whose "how" needs more than this one sentence names the skill that holds the how.

P5 Otherwise: the unit is a step, threshold, tool or model choice, example, check or reason
for a task that has a nameable trigger ("when writing a Dockerfile"). → SKILL (the skill whose
description covers that trigger; a repository's own skill if the task exists only there).

## LAYER

L MACHINE if the unit contains any of: an absolute or `~` path outside the repository it lives
in; a host name, IP or port of a deployment; a person's name or a dated decision of a person;
the name of a local session, board, service or repository that a stranger could not resolve.
Repository-relative paths and a tool's own commands are not machine specific.
Otherwise PORTABLE.

Consequence (not part of the label): MACHINE content is never committed to a repository that
has a remote. It lives in the local layer: the global AGENTS.md and hooks under `~/.agents`
(local git, no remote), an untracked `AGENTS.local.md` in the repository, or a local adapter
file next to a skill. PORTABLE content may be committed and published.

## Ties

- Two places seem to fit → take the one loaded less often: SKILL over REPO over GLOBAL.
- A unit with two statements that fall in different places is split; label the part that
  carries the instruction and note the split.
