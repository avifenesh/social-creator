"""Exercise ordinary conversations outside any social project, in a disposable home."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

if len(sys.argv) > 1:
    base = Path(sys.argv[1]).resolve() / ".social-creator"
    python = base / (
        "runtime/Scripts/python.exe" if os.name == "nt" else "runtime/bin/python"
    )
    tool = [python, "-X", "utf8", base / "app/social.py"]
else:
    tool = [sys.executable, Path(__file__).resolve().parents[1] / "app/lib/project.py"]


def call(*args, bad=False, folder=None):
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
    env.pop("SOCIAL_CREATOR_PROFILES", None)
    result = subprocess.run(
        [*tool, "creative", *args],
        env=env,
        cwd=folder or job,
        capture_output=True,
        check=False,
        timeout=20,
        encoding="utf-8",
    )
    assert (result.returncode != 0) == bad and "Traceback" not in result.stderr, (
        result.stderr
    )
    if not bad:
        return json.loads(result.stdout)


with tempfile.TemporaryDirectory() as area:
    home = Path(area).resolve()
    job, other = home / "website", home / "menu"
    job.mkdir()
    other.mkdir()
    cx = home / ".codex/AGENTS.md"
    cc = home / ".claude/rules/social-creator.md"
    agy = home / ".gemini/config/rules/social-creator.md"
    owner = b"# Existing instructions\r\nkept as written"
    cx.parent.mkdir()
    cx.write_bytes(owner)
    assert not call("context")["enabled"]
    call("prefer", "visual", "type", "smaller", "--personal", bad=True)
    call("enable", "../owner", "--host", "all", bad=True)
    cc.parent.mkdir(parents=True)
    cc.write_text("unrelated")
    call("enable", "noa", "--host", "all", bad=True)
    assert (
        cx.read_bytes() == owner and not agy.exists() and cc.read_text() == "unrelated"
    )
    cc.unlink()
    for _ in range(2):
        call("enable", "noa", "--host", "all")
    for file in (cx, cc, agy):
        assert file.read_text().count("creative context") == 1
    assert cx.read_bytes().startswith(owner)
    assert "trigger: always_on" in agy.read_text()
    assert call("context")["manager"] == "noa"
    call("prefer", "visual", "palette", "no scope", bad=True)
    call("prefer", "visual", "palette", "soft sage", "--personal")
    call("prefer", "visual", "palette", "private coral", "--brand", "cafe")
    call("prefer", "voice", "opening", "ישר לעניין", "--personal")
    brand = call("context", "--brand", "cafe")
    assert "private coral" in str(brand) and "soft sage" not in str(brand)
    assert "ישר לעניין" in str(brand)
    assert "private coral" not in str(call("context", "--brand", "bakery"))
    for item in ("cover-1", "cover-1", "cover-2"):
        call("note", "visual", "crop", "tight", "--signal", "choose", "--item", item)
    call("note", "visual", "crop", "wide", "--signal", "reject", "--item", "cover-2")
    result = call("context")
    assert len(result["hints"]) == 2 and max(r["count"] for r in result["hints"]) == 2
    assert "tight" not in str(result["rules"])
    assert not call("context", folder=other)["hints"]
    assert not call("context", "--brand", "bakery")["hints"]
    call("pause")
    assert not call("context")["enabled"]
    call(
        "note",
        "visual",
        "color",
        "green",
        "--signal",
        "revise",
        "--item",
        "a",
        bad=True,
    )
    call("resume")
    call("use", "yael", "--here")
    assert call("context", folder=other)["manager"] == "noa"
    assert call("context")["manager"] == "yael"
    call("unbind")
    assert call("context")["manager"] == "noa"
    call("use", "yael")
    assert not call("context")["rules"] and not call("context")["hints"]
    call("use", "noa")
    assert "soft sage" in str(call("context", folder=other))
    call("prefer", "visual", "palette", "cool grey", "--personal")
    assert "soft sage" not in str(call("context"))
    call("retire", "visual", "palette", "--personal")
    assert "cool grey" not in str(call("context"))
    assert not list(job.iterdir())
    cc.write_text(cc.read_text() + "Owner addition\n")
    call("remove", bad=True)
    assert agy.exists() and "creative context" in cx.read_text()
    cc.write_bytes(cc.read_bytes().split(b"Owner addition")[0])
    call("remove")
    assert cx.read_bytes() == owner and not cc.exists() and not agy.exists()
    assert not call("context")["enabled"]
    print("Continuous learning, scope, deduplication, pause and rule removal passed")
