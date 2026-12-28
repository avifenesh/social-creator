"""Install a narrowly scoped reminder. No transcript access or background process."""

import json
import os
import re
import shlex
import tempfile
from pathlib import Path

HOSTS = ("codex", "claude", "agy")
START = "<!-- social-creator:creative-start -->"
END = "<!-- social-creator:creative-end -->"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def manager_id(value):
    check(
        isinstance(value, str) and re.fullmatch("[a-z0-9][a-z0-9_-]{0,63}", value),
        "Use a stable manager ID of lowercase letters, digits, underscores or hyphens",
    )
    return value


def config(home):
    return home / ".local/share/social-creator/creative.json"


def read(home):
    path = config(home)
    check(not path.is_symlink(), "Preserve linked settings")
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def rule(launcher, *, legacy=False):
    command = (
        "& '" + str(launcher).replace("'", "''") + "'"
        if os.name == "nt"
        else shlex.quote(str(launcher))
    )
    check(not any(c in command for c in "\n\r`"), "Use a plain installation path")
    edits = (
        ""
        if legacy
        else " For a blind test, add `--baseline` first and finish the control before recall. For a returned manager edit, inspect both files and save only relevant changes as tentative evidence."
    )
    return f"""{START}
## Creative work
For everyday design, layouts, websites, images, editing, video, copy and creative feedback, even short follow-ups or when using another skill, first run `{command} creative context`. Add `--brand KEY` only for the identified client.{edits} Apply relevant choices. If enabled, record the user's choices and corrections in the same turn using the returned commands. Keep one-offs in the draft. Never save prompts, private details or your own suggestions. Skip unrelated work. No skill invocation needed.
{END}
"""


def target(home, host):
    if host == "codex":
        override = home / ".codex/AGENTS.override.md"
        return (
            override
            if override.is_file() and override.stat().st_size
            else home / ".codex/AGENTS.md"
        )
    if host == "claude":
        return home / ".claude/rules/social-creator.md"
    if host == "agy":
        return home / ".gemini/config/rules/social-creator.md"
    raise ValueError("Unsupported host")


def content(path):
    return path.read_bytes() if path.exists() else None


def replace(path, before, after):
    if before == after:
        return
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    check(
        not path.is_symlink() and content(path) == before,
        "Settings changed during installation",
    )
    if after is None:
        path.unlink()
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(after)
    temp = Path(f.name)
    try:
        if before is not None:
            temp.chmod(path.stat().st_mode & 0o777)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def encoded(state):
    return (json.dumps(state, ensure_ascii=False, indent=2) + "\n").encode()


def save(home, previous, state):
    path = config(home)
    before = content(path)
    check(previous == (json.loads(before) if before else {}), "Settings changed")
    replace(path, before, encoded(state) if state else None)


def path_check(home, path):
    while path != home:
        check(
            path.is_relative_to(home) and not path.is_symlink(),
            "Preserve linked settings at " + str(path),
        )
        path = path.parent


def owns(home, launcher):
    owner = read(home).get("launcher")
    return bool(owner) and Path(owner).resolve() == launcher.resolve()


def amend(before, old, host, path, block):
    check(
        Path(old["path"]).resolve() == path.resolve(),
        "Host instruction path changed. Review " + str(path),
    )
    prior = old["block"].encode()
    check(
        old["prefix"] in ("", "\n\n")
        and START.encode() in prior
        and prior.endswith((END + "\n").encode()),
        "Invalid rule record",
    )
    check(
        before is not None
        and before.count(prior) == 1
        and (host == "codex" or before == prior),
        "Preserving edited rule at " + str(path),
    )
    replacement = (old["prefix"] + block).encode() if block else b""
    after = before.replace(prior, replacement, 1)
    return None if not after and old["created"] else after


def install(home, launcher, hosts, manager, *, remove=False, plan=False, keep=()):
    previous = read(home)
    path_check(home, config(home))
    if previous:
        check(
            owns(home, launcher),
            "Another editor owns continuous learning. Use its creative remove command first.",
        )
    if remove and not previous:
        return {}
    if manager == "auto":
        vault = Path(
            os.environ.get("SOCIAL_CREATOR_PROFILES", config(home).parent / "profiles")
        )
        check(
            vault.is_absolute() and not vault.is_symlink(),
            "Use an absolute private profile directory",
        )
        existing = list(vault.glob("manager-*.sqlite3"))
        check(
            previous or len(existing) < 2, "Choose the manager ID for this OS account"
        )
        manager = previous.get("manager") or (
            existing[0].stem[8:] if existing else "personal"
        )
    state = dict(previous)
    if not remove:
        check(
            not previous or previous["manager"] == manager,
            "Switch profiles explicitly with creative use ID",
        )
        state.update(
            manager=manager_id(manager),
            launcher=str(launcher),
            paused=previous.get("paused", False),
        )
    records = dict(previous.get("rules", {}))
    retained = {k: v for k, v in records.items() if k in keep}
    changes = []
    for host in sorted(set(hosts) | set(records)):
        path = target(home, host)
        old = records.get(host)
        drop = remove and host not in retained
        block = rule(launcher, legacy=remove)
        if host == "agy":
            block = "---\ntrigger: always_on\n---\n\n" + block
        if old and host == "codex":
            recorded = Path(old["path"]).resolve()
            original = next(
                (
                    f
                    for f in (
                        home / ".codex/AGENTS.md",
                        home / ".codex/AGENTS.override.md",
                    )
                    if f.resolve() == recorded
                ),
                None,
            )
            check(original is not None, "Unexpected Codex instruction path")
            path_check(home, original)
            if not original.exists():
                # A rename can move the intact block along with the user's text.
                path_check(home, path)
                candidate = content(path) or b""
                if START.encode() in candidate or END.encode() in candidate:
                    old = dict(old, path=str(path))
                elif remove:
                    retained.pop(host, None)
                    continue
                else:
                    old = None
            elif remove:
                path = original
            elif path != original:
                prior = content(original)
                changes.append(
                    (original, prior, amend(prior, old, host, original, None))
                )
                old = None
        path_check(home, path)
        before = content(path)
        if old:
            after = amend(before, old, host, path, None if drop else block)
        else:
            check(not remove, "Missing rule registration")
            check(
                before is None
                or host == "codex"
                and START.encode() not in before
                and END.encode() not in before,
                "Preserving unrelated rule at " + str(path),
            )
            prefix = "\n\n" if before else ""
            old = {"path": str(path), "created": before is None, "prefix": prefix}
            after = (before or b"") + (prefix + block).encode()
        records[host] = dict(old, path=str(path), block=old["prefix"] + block)
        if host in retained:
            retained[host] = records[host]
        changes.append((path, before, after))
    if remove:
        state = dict(previous, rules=retained) if retained else {}
    else:
        state = dict(state, rules=records)
    if not plan:
        applied = []
        try:
            for path, before, after in changes:
                replace(path, before, after)
                applied.append((path, after, before))
            save(home, previous, state)
        except BaseException:
            for reverse in reversed(applied):
                replace(*reverse)
            raise
    return state
