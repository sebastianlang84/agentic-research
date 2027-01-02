# Instructions to the raters

Each rater was a new subagent in Claude Code, one with Claude Opus 5.5 and one with Claude Sonnet 5.5 per
sample and condition. The texts are verbatim, except that local paths are replaced by words in angle
brackets. The harness also loaded the instruction files of the working folder into each rater's context,
so all 15 units of the global file stood in every rater's start context.

## File shown (dev with v1, holdout with v2, test3 with v3)

> You are an independent rater in a measurement. Read the placement guideline at \<guideline file\> and apply
> it to each of the 45 instruction units in \<input file\> (each has id, the file it comes from, and its
> text). You may open the source files and the file system read-only to decide (e.g. whether something is
> derivable, or what a skill's description covers: skills are in \<skills folder\>). Do not open anything
> else in the \<study folder\> folder besides the guideline and the input file. Do not ask questions; decide.
>
> Write a JSON array to \<label file\> with one object per unit: {"id", "place": one of
> OTHER|NONE|HOOK|GLOBAL|REPO|SKILL, "layer": PORTABLE|MACHINE, "rule": the question that decided (P1..P5),
> "unsure": true/false, "note": max 20 words on any ambiguity in the guideline that made the decision
> hard}. Reply only with the path and a 3-line summary of which guideline questions were hardest to apply.

On test3, the entry for "rule" read: the single question that decided (exactly one of P1, P2, P3, P4, P5).

## Text only (test3 with v3)

The second paragraph was the same as on test3. The first one read:

> You are an independent rater in a measurement. Read the placement guideline at \<guideline file\> and apply
> it to each of the 45 instruction units in \<input file\> (each has id and text; where the unit currently
> lives is deliberately withheld). Decide from the text and the guideline. You may read skill descriptions
> (\<skills folder\> frontmatter) and check whether something is derivable from code or config, but do NOT
> search for the unit's text or try to find which file it comes from. Do not open anything else in the
> \<study folder\> folder besides the guideline and the input file. Do not ask questions; decide.
