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
for host in (".agents", ".claude", ".gemini/config"):
    for name in report["skills"]:
        d = home / host / "skills" / name
        s = (d / "SKILL.md").read_text(encoding="utf-8")
        assert f"name: {name}\n" in s and "@@" not in s and "social-edit" in s, name
        assert (d / "agents/openai.yaml").is_file()
    for name, ref in [
        ("social-creator", "results"),
        ("social-review", "delivery"),
        ("social-taste", "learning"),
    ]:
        resource = home / host / "skills" / name / "references" / (ref + ".md")
        assert "@@" not in resource.read_text(encoding="utf-8")
cli = root / ("social-edit.cmd" if os.name == "nt" else "social-edit")
# Only exercise recovery on the disposable CI fixture.
if (
    os.environ.get("GITHUB_ACTIONS") == "true"
    and home.parent == Path(os.environ["RUNNER_TEMP"]).resolve()
    and home.name == "social check"
):
    card = root / "example/card/01.png"
    card.rename(card.with_suffix(".backup"))
    sample = root / "example/card.html"
    sample.write_text("Retain local edits", encoding="utf-8")
    subprocess.run([str(cli), "selftest"], check=True, timeout=240)
    assert card.is_file() and sample.read_text(encoding="utf-8") == "Retain local edits"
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
