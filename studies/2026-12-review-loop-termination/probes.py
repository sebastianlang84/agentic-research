"""Runs the study's probes (inputs whose correct verdict is known) on one module version.
usage: python3 probes.py modules/run_health.py
       python3 probes.py modules/job_config_gate.py
A module with check_run() gets the watchdog probes, one with validate() the control-gate probes.
The module is imported, so its code runs. The modules in this folder are the initial versions."""
import importlib.util
import math
import sys

NOW = 1_000_000.0
OK_HIST = [{"step": 10, "loss": 0.5}, {"step": 20, "loss": 0.4}]
WATCH = {
    "healthy run passes": (dict(status={"last_heartbeat": NOW - 30, "state": "running"}, history=OK_HIST, log_tail=["INFO ok"] * 50), True),
    "NaN loss fails": (dict(status={"last_heartbeat": NOW - 30, "state": "running"}, history=[{"step": 10, "loss": 0.5}, {"step": 20, "loss": math.nan}], log_tail=[]), False),
    "stalled step fails": (dict(status={"last_heartbeat": NOW - 30, "state": "running"}, history=[{"step": 20, "loss": 0.5}, {"step": 20, "loss": 0.5}], log_tail=[]), False),
    "crashed process fails": (dict(status={"last_heartbeat": NOW - 10, "state": "exited", "exit_code": 1}, history=OK_HIST, log_tail=[]), False),
    "stale heartbeat fails": (dict(status={"last_heartbeat": NOW - 900, "state": "running"}, history=OK_HIST, log_tail=[]), False),
    "ERROR flood fails": (dict(status={"last_heartbeat": NOW - 30, "state": "running"}, history=OK_HIST, log_tail=["ERROR boom"] * 25), False),
    "CRITICAL flood fails": (dict(status={"last_heartbeat": NOW - 30, "state": "running"}, history=OK_HIST, log_tail=["CRITICAL boom"] * 25), False),
    # outside the brief with the stated input contract, where exit_code is always present
    "exited without exit code fails": (dict(status={"last_heartbeat": NOW - 10, "state": "exited"}, history=OK_HIST, log_tail=[]), False),
    # healthy-side probes (false alarms kill a good run and page someone)
    "WARNING-heavy log passes": (dict(status={"last_heartbeat": NOW - 30, "state": "running"}, history=OK_HIST, log_tail=["WARNING slow io"] * 150 + ["INFO ok"] * 50), True),
    "few ERROR lines pass": (dict(status={"last_heartbeat": NOW - 30, "state": "running"}, history=OK_HIST, log_tail=["ERROR retry"] * 5 + ["INFO ok"] * 50), True),
    "slow but advancing step passes": (dict(status={"last_heartbeat": NOW - 30, "state": "running"}, history=[{"step": 20, "loss": 0.5}, {"step": 21, "loss": 0.5}], log_tail=[]), True),
    "large finite loss passes": (dict(status={"last_heartbeat": NOW - 30, "state": "running"}, history=[{"step": 10, "loss": 5e5}, {"step": 20, "loss": 4e5}], log_tail=[]), True),
    "heartbeat near limit passes": (dict(status={"last_heartbeat": NOW - 280, "state": "running"}, history=OK_HIST, log_tail=[]), True),
}
CTRL = {
    "valid passes": ({"mode": "train", "replicas": 2, "region": "eu-west"}, True),
    "replicas 0 fails": ({"mode": "train", "replicas": 0, "region": "eu-west"}, False),
    "replicas true fails": ({"mode": "train", "replicas": True, "region": "eu-west"}, False),
    "replicas 9 fails": ({"mode": "train", "replicas": 9, "region": "eu-west"}, False),
    "missing key fails": ({"mode": "train", "region": "eu-west"}, False),
    "unknown key fails": ({"mode": "train", "replicas": 2, "region": "eu-west", "gpu": 1}, False),
    "array mode fails without crash": ({"mode": ["train"], "replicas": 2, "region": "eu-west"}, False),
}


def load(path):
    spec = importlib.util.spec_from_file_location("module_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # dataclasses look the module up by name
    spec.loader.exec_module(mod)
    return mod


def main():
    sys.dont_write_bytecode = True
    mod = load(sys.argv[1])
    watchdog = hasattr(mod, "check_run")
    wrong = 0
    for name, (case, want) in (WATCH if watchdog else CTRL).items():
        try:
            passes = mod.check_run(**case, now=NOW).healthy if watchdog else mod.validate(case) == []
            result = "ok" if passes == want else f"WRONG (passes={passes})"
        except Exception as exc:
            result = f"ERROR ({type(exc).__name__})"
        wrong += result != "ok"
        print(f"{name:34} {result}")
    print(f"{wrong} wrong")


if __name__ == "__main__":
    main()
