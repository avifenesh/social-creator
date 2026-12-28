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


def call(*args, bad=False, folder=None, vault=None):
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
    env.pop("SOCIAL_CREATOR_PROFILES", None)
    if vault:
        env["SOCIAL_CREATOR_PROFILES"] = str(vault)
    if args[0] in ("prefer", "note", "retire"):
        args = (*args, "--manager", "noa")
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
    alternate = home / "other vault"
    alternate.mkdir()
    for key in ["account1", "account2"]:
        (alternate / f"manager-{key}.sqlite3").touch()
    call("enable", "auto", "--host", "codex", bad=True, vault=alternate)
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

    def blind(source, bad):
        table = home / "votes.json"
        table.write_text(
            json.dumps([{"id": source, "channel": "visual", "choice": "A"}])
        )
        env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
        env.pop("SOCIAL_CREATOR_PROFILES", None)
        (other / "brief.json").write_text('{"brand":"another"}')
        child = subprocess.run(
            [*tool, "predict", other, table, "--manager", "noa"],
            env=env,
            capture_output=True,
            timeout=20,
            check=False,
        )
        assert bool(child.returncode) == bad, child.stderr

    blind("cover-1", True)
    blind("blind", False)
    call(
        "note",
        "visual",
        "color",
        "green",
        "--signal",
        "revise",
        "--item",
        "blind",
        bad=True,
    )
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
    call("prefer", "visual", "color", "wrong owner", "--personal", bad=True)
    assert not call("context")["rules"] and not call("context")["hints"]
    call("use", "noa")
    assert "soft sage" in str(call("context", folder=other))
    call("prefer", "visual", "palette", "cool grey", "--personal")
    assert "soft sage" not in str(call("context"))
    call("retire", "visual", "palette", "--personal")
    assert "cool grey" not in str(call("context"))
    assert not list(job.iterdir())
    cc.write_bytes(cc.read_bytes() + b"Owner addition\n")
    call("remove", bad=True)
    assert agy.exists() and "creative context" in cx.read_text()
    cc.write_bytes(cc.read_bytes().split(b"Owner addition")[0])
    override = cx.parent / "AGENTS.override.md"
    override.write_text("Owner override")
    call("enable", "noa", "--host", "all")
    assert cx.read_bytes() == owner and "creative context" in override.read_text()
    override.unlink()
    call("enable", "noa", "--host", "all")
    assert "creative context" in cx.read_text()
    cx.rename(override)
    call("remove")
    assert override.read_bytes() == owner and not cx.exists()
    call("enable", "noa", "--host", "all")
    override.rename(cx)
    call("enable", "noa", "--host", "all")
    assert cx.read_text().count("creative context") == 1
    override.write_text("Owner override")
    call("remove")
    assert override.read_text() == "Owner override"
    assert cx.read_bytes() == owner and not cc.exists() and not agy.exists()
    assert not call("context")["enabled"]
    print("Continuous learning, scope, deduplication, pause and rule removal passed")
