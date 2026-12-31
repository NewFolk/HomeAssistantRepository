"""Use the repository's pinned Supervisor options fixture for required credentials."""

from pathlib import Path
import runpy

import voluptuous as vol
import yaml

root = Path(__file__).resolve().parents[2]
validate = runpy.run_path(str(root / "openlist/tests/supervisor-options.py"))["validate"]
config = yaml.safe_load((root / "hindsight/config.yaml").read_text())
valid = dict(config["options"], api_key="a" * 32, ui_key="b" * 32)
assert validate(valid, config["schema"]) == valid
for name in ("api_key", "ui_key"):
    for value in (None, "", "x" * 31):
        options = valid.copy()
        if value is None:
            del options[name]
        else:
            options[name] = value
        try:
            validate(options, config["schema"])
        except vol.Invalid:
            continue
        raise AssertionError(f"Supervisor accepted missing or short {name}")
