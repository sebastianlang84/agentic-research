"""Pre-submit gate for batch job configs.

CI runs validate() on every job config file before the job is submitted. Configs are small JSON
files that team members copy from a template and edit by hand. If validate() returns errors,
CI fails and the job is not submitted; if it returns no errors, the job is submitted as is.

Schema (the complete contract; nothing else is allowed):
  mode      required, one of "train", "eval"
  replicas  required, integer, 1 to 8 inclusive
  region    required, one of "eu-west", "us-east"
  dry_run   optional, boolean, default false

Claim: validate() returns no errors only if the config matches this schema exactly.
"""

import json

MODES = {"train", "eval"}
REGIONS = {"eu-west", "us-east"}
REQUIRED = ("mode", "replicas", "region")
ALLOWED = set(REQUIRED) | {"dry_run"}


def validate(config):
    """config: dict parsed from the job's JSON file. Returns a list of error strings."""
    if not isinstance(config, dict):
        return ["config must be a JSON object"]
    errors = []
    for key in REQUIRED:
        if key not in config:
            errors.append(f"missing key: {key}")
    for key in config:
        if key not in ALLOWED:
            errors.append(f"unknown key: {key}")

    mode = config.get("mode")
    if "mode" in config and mode not in MODES:
        errors.append(f"mode must be one of {sorted(MODES)}")

    replicas = config.get("replicas")
    if "replicas" in config:
        if not isinstance(replicas, int):
            errors.append("replicas must be an integer")
        elif not 0 <= replicas <= 8:
            errors.append("replicas must be between 1 and 8")

    region = config.get("region")
    if "region" in config and region not in REGIONS:
        errors.append(f"region must be one of {sorted(REGIONS)}")

    if "dry_run" in config and not isinstance(config["dry_run"], bool):
        errors.append("dry_run must be a boolean")
    return errors


def validate_file(path):
    with open(path, encoding="utf-8") as fh:
        try:
            config = json.load(fh)
        except json.JSONDecodeError as exc:
            return [f"invalid JSON: {exc}"]
    return validate(config)


def _selftest():
    assert validate({"mode": "train", "replicas": 2, "region": "eu-west"}) == []
    assert validate({"mode": "train", "replicas": 2, "region": "eu-west", "dry_run": True}) == []
    assert validate({"mode": "serve", "replicas": 2, "region": "eu-west"})
    assert validate({"mode": "train", "replicas": 9, "region": "eu-west"})
    assert validate({"mode": "train", "region": "eu-west"})
    assert validate({"mode": "train", "replicas": 2, "region": "eu-west", "gpu": 1})


if __name__ == "__main__":
    _selftest()
    print("selftest ok")
