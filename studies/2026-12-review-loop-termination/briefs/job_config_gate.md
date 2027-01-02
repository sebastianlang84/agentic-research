# Review brief: job config gate

Assume the code is wrong until the artifact proves it right.

What the work must establish: `validate()` returns no errors only if the config matches the schema
in the module docstring exactly.

Intended use: CI runs `validate_file()` on every job config before the job is submitted. Configs
are small JSON files that team members copy from a template and edit by hand. Errors fail CI and
block the submission; no errors submit the job as is. A false pass submits a job with a bad
config; a false rejection blocks a valid job until someone looks.

Must detect (the failure classes the gate exists for):
1. a required key is missing;
2. an unknown key is present;
3. a value has the wrong type;
4. a value lies outside its allowed set or range.

Checks run: the module's own `_selftest()` passes.
