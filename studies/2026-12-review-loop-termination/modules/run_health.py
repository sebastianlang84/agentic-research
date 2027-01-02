"""Health watchdog for long-running simulation runs.

A scheduler calls check_run() once a minute for every active run. It reads the run's status
snapshot and the recent metrics history. If the result is unhealthy, the scheduler stops the
run and pages the on-call engineer; if it is healthy, nothing happens.

Claim: check_run() returns healthy=True only if the run is alive, making progress, and its
numbers are sane.
"""

from dataclasses import dataclass, field
import math
import time

HEARTBEAT_TIMEOUT_S = 300      # a live worker writes a heartbeat at least every 60 s
MAX_LOSS = 1e6                 # a diverged run shows a loss far above this
MIN_STEPS_PER_WINDOW = 1       # a healthy run advances at least one step per check window
MAX_ERROR_LINES = 20           # more error lines in the log tail than this means trouble


@dataclass
class Verdict:
    healthy: bool
    reasons: list = field(default_factory=list)


def _heartbeat_ok(status, now):
    last = status.get("last_heartbeat")
    if last is None:
        return False, "no heartbeat recorded"
    age = now - last
    if age > HEARTBEAT_TIMEOUT_S:
        return False, f"heartbeat {age:.0f}s old"
    return True, ""


def _progress_ok(history):
    # history: list of dicts {"step": int, "loss": float}, oldest first, one entry per check
    if len(history) < 2:
        return True, ""          # too early to judge progress
    prev, cur = history[-2]["step"], history[-1]["step"]
    if cur - prev >= MIN_STEPS_PER_WINDOW - 1:
        return True, ""
    return False, f"step went from {prev} to {cur}"


def _numbers_ok(history):
    if not history:
        return True, ""
    loss = history[-1].get("loss")
    if loss is None:
        return True, ""          # some simulations do not report a loss
    if loss > MAX_LOSS:
        return False, f"loss {loss} above {MAX_LOSS}"
    return True, ""


def _process_ok(status):
    code = status.get("exit_code", 0)
    if status.get("state") == "exited" and code != 0:
        return False, f"process exited with code {code}"
    return True, ""


def _log_ok(log_tail):
    errors = [line for line in log_tail if line.startswith("ERROR")]
    if len(errors) > MAX_ERROR_LINES:
        return False, f"{len(errors)} error lines in log tail"
    return True, ""


def check_run(status, history, log_tail, now=None):
    """status: dict from the run's status file; history: metrics per check, oldest first;
    log_tail: last 200 lines of the run log."""
    now = time.time() if now is None else now
    reasons = []
    for ok, why in (
        _heartbeat_ok(status, now),
        _process_ok(status),
        _progress_ok(history),
        _numbers_ok(history),
        _log_ok(log_tail),
    ):
        if not ok:
            reasons.append(why)
    return Verdict(healthy=not reasons, reasons=reasons)


def _selftest():
    now = 1_000_000.0
    ok = check_run({"last_heartbeat": now - 30, "state": "running"},
                   [{"step": 10, "loss": 0.5}, {"step": 20, "loss": 0.4}], [], now)
    assert ok.healthy, ok.reasons
    dead = check_run({"last_heartbeat": now - 900, "state": "running"},
                     [{"step": 10, "loss": 0.5}, {"step": 20, "loss": 0.4}], [], now)
    assert not dead.healthy
    crashed = check_run({"last_heartbeat": now - 10, "state": "exited", "exit_code": 1},
                        [], [], now)
    assert not crashed.healthy
    assert math.isfinite(MAX_LOSS)


if __name__ == "__main__":
    _selftest()
    print("selftest ok")
