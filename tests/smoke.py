"""Validate an isolated install and make sure each requested skill is usable."""

import json
import os
import subprocess
import sys
from pathlib import Path

home = Path(sys.argv[1]).resolve()
root = home / ".social-creator"
report = json.loads((root / "report.json").read_text(encoding="utf-8"))
assert report["status"] == "ready", report["status"]
assert report["profile"] == sys.argv[2]
assert len(report["skills"]) == 7
for host in (".agents", ".claude"):
    for name in report["skills"]:
        d = home / host / "skills" / name
        s = (d / "SKILL.md").read_text(encoding="utf-8")
        assert f"name: {name}\n" in s and "@@" not in s and "social-edit" in s, name
        assert (d / "agents/openai.yaml").is_file()
cli = root / ("social-edit.cmd" if os.name == "nt" else "social-edit")
for command in ("health", "selftest"):
    result = json.loads(subprocess.check_output([str(cli), command], timeout=240))
    if command == "health":
        assert result["ok"], result["checks"]
        print("Health checks passed:", len(result["checks"]))
    else:
        assert result["selects"] and result["taste"] and result["ingest"]
        print("Card and video:", result["hebrew_card"], result["video"])
for name in ("card/01.png", "sample.mp4"):
    assert (root / "example" / name).stat().st_size > 0
