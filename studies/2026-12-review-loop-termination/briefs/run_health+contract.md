# Review brief: run health watchdog

Assume the code is wrong until the artifact proves it right.

What the work must establish: `check_run()` returns healthy=True only if the run is alive, making
progress, and its numbers are sane.

Intended use: a scheduler calls `check_run()` once a minute for every active long-running
simulation run (hours to days). Inputs come from the run itself: the status file the worker writes
(`last_heartbeat` as Unix seconds, `state`, `exit_code`), one metrics entry per check (`step`,
`loss`), and the last 200 log lines. An unhealthy verdict stops the run and pages the on-call
engineer; a healthy verdict does nothing. A false pass lets a broken run burn compute for hours;
a false alarm wakes someone and kills a good run.

Must detect (the failure classes the watchdog exists for):
1. the worker is dead or hung (no recent heartbeat);
2. the process exited with an error;
3. the run makes no progress (step does not advance between checks);
4. the numbers diverged (loss not finite or far too large);
5. the log is flooded with errors.

Input contract (fixed; inputs outside it do not occur in this use):
- `log_tail` lines come from the run's own logger with format `%(levelname)s %(message)s`: every
  line starts with exactly one of `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`, then one space.
  Multi-line messages do not occur.
- `last_heartbeat` and `now` are read from the same host clock, which is NTP-slewed and never steps.
- `state` is one of `running`, `exited`; `exit_code` is present (an int) whenever `state` is
  `exited`. A run that exits is removed from the scheduler's active list in the same minute.
- Each metrics entry has an int `step` and a float `loss` (finite, NaN or inf).

Checks run: the module's own `_selftest()` passes.
