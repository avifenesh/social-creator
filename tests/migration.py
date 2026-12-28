"""Exercise migration without downloading runtimes. Pass an extracted prior release."""

import json
import runpy
import shutil
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

source = Path(sys.argv[1]).resolve()
current = Path(__file__).resolve().parents[1]


def installer(folder, *options):
    with patch.object(
        sys, "argv", ["install.py", "--home", str(home), "--profile", "core", *options]
    ):
        return runpy.run_path(str(folder / "install.py"))["main"].__globals__


with tempfile.TemporaryDirectory() as scratch:
    home = Path(scratch)
    old = installer(source, "--agent", "both")
    root = old["ROOT"]
    edition = old["verified"]()
    shutil.copytree(source / "app", root / "app")
    old["write"](root / "managed.txt", edition)
    old["write"](old["LAUNCHER"], old["LAUNCHER_TEXT"])
    previous = {
        "status": "ready",
        "edition": edition,
        "profile": "core",
        "locations": list(map(str, old["TARGETS"])),
    }
    old["write"](root / "report.json", json.dumps(previous))

    def originals():
        for host in old["TARGETS"]:
            for name in old["SKILLS"]:
                for path, content in old["skill_content"](name).items():
                    yield host / name / path, content
                yield host / name / ".social-creator", edition.encode()

    for path, content in originals():
        old["write"](path, content.decode())
    agy = home / ".gemini/config/skills"

    def run(*args, **kwargs):
        return '{"ok":true,"checks":{}}'

    def migrate(*flags, interrupt=False):
        learn = [] if "--rollback" in flags else ["--learn", "auto"]
        kit = installer(current, "--agent", "all", *flags, *learn)
        kit["run"] = run
        write = kit["write"]

        def register(path, body):
            if interrupt and path.is_relative_to(agy):
                raise OSError("interrupted")
            write(path, body)

        kit["write"] = register

        # A same-profile upgrade must include every new host in the transaction.
        def unexpected(*args, **kwargs):
            raise AssertionError(
                "Unexpected second install outside the recovery journal"
            )

        kit["install"] = unexpected
        kit["main"]()

    try:
        migrate("--upgrade", interrupt=True)
    except OSError as error:
        assert str(error) == "interrupted"
    else:
        raise AssertionError("New host did not join migration")
    assert json.loads((root / "report.json").read_text()) == previous
    assert (root / "managed.txt").read_text() == edition
    assert not (home / ".codex/AGENTS.md").exists()
    migrate("--upgrade")
    assert "creative context" in (home / ".codex/AGENTS.md").read_text()
    assert (agy / "social-taste/references/learning.md").is_file()
    assert str(agy) in json.loads((root / "report.json").read_text())["locations"]
    unlink = Path.unlink

    def interrupt_rule(path, *args, **kwargs):
        if path == home / ".claude/rules/social-creator.md":
            raise OSError("rule interrupted")
        return unlink(path, *args, **kwargs)

    with patch.object(Path, "unlink", interrupt_rule):
        try:
            migrate("--rollback")
        except OSError as exc:
            assert "rule interrupted" in str(exc)
        else:
            raise AssertionError("No rule removal")
    assert (root / "upgrade-v1.3.1.json").is_file()
    migrate("--rollback")
    assert json.loads((root / "report.json").read_text()) == previous
    assert not (agy / "social-taste").exists()
    assert not (home / ".codex/AGENTS.md").exists()
    for path, content in originals():
        assert path.read_bytes() == content
    print("Recovered an interrupted host expansion and reversed a completed upgrade")
    if (source / "app/lib/creative_rules.py").exists():
        rules = runpy.run_path(str(source / "app/lib/creative_rules.py"))
        original = rules["install"](home, old["LAUNCHER"], ("codex",), "noa")
        rules["save"](home, original, dict(original, paused=True))
        migrate("--upgrade")
        assert set(rules["read"](home)["rules"]) == {"codex", "agy", "claude"}
        migrate("--rollback")
        restored = rules["read"](home)
        assert restored == dict(original, paused=True)
        assert not (home / ".claude/rules/social-creator.md").exists()
        assert not (home / ".gemini/config/rules/social-creator.md").exists()
        assert "creative context" in (home / ".codex/AGENTS.md").read_text()
        print("Restored just the original paused Codex integration")


with tempfile.TemporaryDirectory() as scratch:
    home = Path(scratch).resolve()
    kit = installer(current, "--agent", "all", "--learn", "auto")

    def partial(*args, **kwargs):
        kit["report"].update(
            status="partial", components={"editor": "ready", "ocr": "missing"}
        )
        raise SystemExit(2)

    kit["install"] = partial
    try:
        kit["main"]()
    except SystemExit as exc:
        assert exc.code == 2
    else:
        raise AssertionError("Partial installation reported success")
    assert "creative context" in (home / ".codex/AGENTS.md").read_text()
    if sys.platform != "win32":
        with tempfile.TemporaryDirectory() as links:
            alias = Path(links) / "home"
            alias.symlink_to(home, target_is_directory=True)
            module = runpy.run_path(str(current / "app/lib/creative_rules.py"))
            launcher = alias / kit["LAUNCHER"].relative_to(home)
            module["install"](alias, launcher, (), None, remove=True)
            assert not (home / ".codex/AGENTS.md").exists()
            assert not module["read"](home)
            module["install"](alias, launcher, module["HOSTS"], "noa")
            module["install"](home, kit["LAUNCHER"], module["HOSTS"], "noa")
            alias.unlink()
            module["install"](home, kit["LAUNCHER"], (), None, remove=True)
            assert not module["read"](home)
    print("Kept creative memory active when an optional component failed")
