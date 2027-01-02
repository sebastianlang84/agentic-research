# Placement guideline for agent context, v3

Apply to one instruction unit at a time (a sentence or list item). Answer P1–P6 in order; the
first that applies decides the PLACE. Then answer L for the LAYER. Decide from the unit, its file
and the file system alone; never ask the user. Label the unit as a whole.

## Terms

- Task trigger: the kind of task can be read from the user's request alone, before any tool call
  ("write a Dockerfile", "write a paper", "review this").
- Standing trigger: anything else: every reply or turn, or a kind of action that occurs inside
  many different tasks (committing, filing a ticket, finishing, delegating, writing to memory,
  searching code, changing a flow).
- Location fact: says where something is or what a file contains (a path, a file, a command).

## PLACE

P1 No obligation, no step, no location fact, and not the reason for one: the unit only describes
how a product works, records a decision, open work, or history. → OTHER (repo docs, ADR, ticket,
memory). A unit that explains a rule, step or tool behavior stated in the same file is not P1:
label it where that rule or step belongs (go on with its trigger).

P2 Derivable: an agent doing the task would anyway read a file or run a command that states the
same (code, config, `--help`, schema, a README the task opens, the file's own header, git log);
or the unit only names another skill to route there. A source the agent would first have to
search for does not count. → NONE (delete).

P3 Fully checkable: a script can decide every part of the unit from a tool call's input or the
repository state, without model judgment (a heuristic scanner that can miss cases is judgment).
→ HOOK (or permission rule). If any part needs
judgment, P3 does not apply; go on (a hook may still enforce the checkable part).

P4 Standing trigger, or a location fact used outside one skill's task. → AGENTS.md: REPO if the
unit names something that exists only in one repository (a repo-relative path, a repo-specific
tool, service, gate or data set), else GLOBAL. Decide by content, not by the file it sits in.
Reason: on this machine a skill named in AGENTS.md was loaded before its trigger in 2 of 91
interactive sessions for commits and 9 of 78 for ticket filing; an obligation with a standing
trigger therefore lives as text in AGENTS.md (or a hook injects it at the action), never only in
a skill.

P5 Task trigger (including a location fact only one skill's task uses). → SKILL: the skill whose
description covers the task (or a new one). Whether that skill is global or a repository's
own does not change the label.

## LAYER

L MACHINE if the unit contains: an absolute or `~` path; a host name, IP address or port; a
person's name; or a dated decision of a named person. Everything else is PORTABLE, including
command names, tool names, model names, repository-relative paths and "the user".

Consequence (not part of the label): MACHINE content is never committed to a repository with a
remote. It lives in the local layer: the global AGENTS.md and hooks under `~/.agents` (local git,
no remote), or a local file a session-start hook prints (Claude Code never reads
`AGENTS.local.md`, and a `CLAUDE.local.md` stops it from reading `AGENTS.md`).
