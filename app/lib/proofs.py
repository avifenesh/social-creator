"""Capture inputs at execution, verify again at handoff. Private records stay local."""

import hashlib
import html
import json
import math
import re
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from project import CLI, data, digest, emit, save
from workflow import require, current
from outcomes import inspect_media


def runtime(*args):
    result = subprocess.run(
        [*CLI, *map(str, args)],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=1800,
    )
    if result.returncode:
        if args[:2] == ("ff", "check") and result.stdout:
            print(result.stdout)
        raise ValueError((result.stderr or result.stdout)[-1600:])
    return json.loads(result.stdout)


def record_name(root, file, kind="render"):
    folder = root / ".proof"
    require(not folder.is_symlink(), "Private record path cannot be a link")
    folder.mkdir(exist_ok=True, mode=0o700)
    key = hashlib.sha256(str(file.resolve()).encode()).hexdigest()
    return folder / (kind + "-" + key + ".json")


def atomic_write(path, record):
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        f = Path(tmp) / "record"
        save(f, record)
        f.replace(path)


def inside(root, p):
    p = Path(p)
    if not p.is_absolute():
        p = root / p
    require(
        p.resolve().is_relative_to(root) and not p.is_symlink(),
        "Use a file inside the project: " + str(p),
    )
    return p.resolve()


def export_path(root, path):
    p = inside(root, path)
    require(
        p.is_relative_to(root / "exports")
        and not any(x.startswith(".") for x in p.relative_to(root).parts),
        "Use non-hidden outputs under exports/",
    )
    return p


def proof(root, path):
    r = record_name(root, path)
    require(
        r.is_file(), "Missing render record for " + path.name + ". Use build or design."
    )
    info = data(r)
    require(info["sha256"] == digest(path), "Output changed: " + path.name)
    return info


class Trace:
    def __init__(self, root, route=None):
        self.root = root
        self.route = route
        self.assets = {
            Path(r["path"]).resolve(): r for r in data(root / "sources.json")
        }
        history = data(root / "selects.json")
        self.selected = {r["asset"] for r in history}
        self.choices = [r for _, r in current(history)]
        self.seen = {}

    def original(self, path, start=None, end=None, *, citation=False):
        src = self.assets.get(path)
        require(src, "Unknown input: " + path.name + ". Register its use first.")
        ident = src["id"]
        require(
            src["use"] == "cleared" and src["evidence"].strip(), f"{ident}: confirm use"
        )
        if self.route and src.get("destinations"):
            require(
                self.route in src["destinations"],
                f"{ident}: restricted for {self.route}",
            )
        if path not in self.seen:
            self.seen[path] = digest(path)
        require(src["sha256"] == self.seen[path], "Original changed: " + ident)
        row = dict(id=ident, sha256=src["sha256"])
        if citation:
            # A factual citation cannot authorize including this clip in the cut.
            return dict(row, citation=True)
        if src.get("video") or src.get("duration") is not None:
            start = 0 if start is None else float(start)
            end = float(src["duration"]) if end is None else float(end)
            require(
                0 <= start < end <= src["duration"] + 0.001,
                "Invalid source range: " + ident,
            )
            row.update(start=start, end=end)
        decisions = [x for x in self.choices if x["asset"] == ident]

        def covers(x):
            return (
                start is None
                or x.get("start", math.inf) <= start + 0.001
                and x.get("end", -1) >= end - 0.001
            )

        def overlaps(x):
            return (
                start is None
                or x.get("start", 0) < end - 0.001
                and x.get("end", math.inf) > start + 0.001
            )

        require(
            not any(
                not x["keep"] and not x.get("alternate") and overlaps(x)
                for x in decisions
            ),
            f"Rejected input {ident} {start}..{end}",
        )
        if src.get("video") or ident in self.selected:
            require(
                any(x["keep"] and covers(x) for x in decisions),
                f"No kept selection covers {ident} {start}..{end}",
            )
        return row

    def trace(self, path, start=None, end=None, parents=()):
        path = path.resolve(strict=True)
        require(path not in parents, "Circular input history")
        if path in self.assets:
            require(
                not path.is_relative_to(self.root / "exports"),
                "Register original files outside exports/",
            )
            return self.original(path, start, end)
        if path.is_relative_to(self.root / "exports"):
            r = proof(self.root, path)
            for dep in r["dependencies"]:
                p = Path(dep["path"])
                require(digest(p) == dep["sha256"], "Changed input: " + p.name)
                if not dep.get("plan"):
                    resolved = self.trace(
                        p, dep.get("start"), dep.get("end"), (*parents, path)
                    )
                    require(
                        resolved["sha256"] == dep["sha256"],
                        "Stale dependency: " + p.name,
                    )
            return dict(sha256=r["sha256"], derived=True, start=start, end=end)
        raise ValueError("Unregistered input: " + path.name)


def inputs(root, plan, trace):
    # Use the exact vendored renderer inventory, including secondary audio and brand files.
    obj = data(plan)
    require(not obj.get("snap"), "Use explicit cut times instead of project snapping")
    sys.path.insert(0, os.environ["F"])
    from render import project_input_files
    from _common.decision import parse_time

    require(obj.get("clips"), "A tracked render needs clips")

    def absolute(x):
        return str((plan.parent / x).resolve())

    sources = project_input_files(obj, absolute)
    clips = obj["clips"]
    deps = [dict(plan=True, path=str(plan), sha256=digest(plan))]
    for clip in clips:
        src = Path(absolute(clip["src"]))
        sources.remove(str(src))
        require(
            not any(k in clip for k in ("snap", "segments", "words", "remove")),
            "Bake automatic clip selection into explicit source ranges first",
        )
        times = [parse_time(str(clip[k])) if k in clip else None for k in ("in", "out")]
        deps.append(dict(path=str(src), **trace.trace(src, *times)))
    for name in sources:
        p = Path(name).resolve()
        deps.append(dict(path=str(p), **trace.trace(p)))
    return deps


def record(root, path, deps, kind):
    require(path.is_file() and not path.is_symlink(), "Missing export")
    for d in deps:
        require(
            digest(Path(d["path"])) == d["sha256"], "An input changed during export"
        )
    doc = dict(kind=kind, sha256=digest(path), output=str(path), dependencies=deps)
    atomic_write(record_name(root, path), doc)
    return dict(file=path.relative_to(root).as_posix(), sha256=doc["sha256"])


def build(root, a):
    plan = inside(root, a.plan)
    obj = data(plan)
    out = export_path(root, plan.parent / obj["output"])
    require(
        out.suffix.lower() in {".mp4", ".mov"} and not out.exists(),
        "Choose a new .mp4 or .mov output",
    )
    deps = inputs(root, plan, Trace(root))
    cmd = ["ff", "render", plan, "--json"]
    runtime(*cmd, "--dry-run")
    if a.plan_only:
        emit(dict(output=str(out), dependencies=deps))
        return
    runtime(*cmd)
    emit(record(root, out, deps, "video"))


def design(root, a):
    page = inside(root, a.page)
    folder = export_path(root, a.folder)
    trace = Trace(root)
    before = digest(page)
    report = runtime("cards", page, folder, a.width, a.height)
    deps = [dict(path=str(page), sha256=before, plan=True)]
    for path, h in report["resources"].items():
        f = Path(path).resolve()
        if f == page:
            continue
        row = trace.trace(f)
        require(row["sha256"] == h, "Resource changed while rendering: " + f.name)
        deps.append(dict(path=str(f), **row))
    emit([record(root, f, deps, "image") for f in sorted(folder.glob("*.png"))])


def export_image(root, a):
    from PIL import Image

    source = export_path(root, a.master)
    out = export_path(root, a.output)
    require(out.suffix.lower() in (".jpg", ".jpeg"), "Choose a new JPEG path")
    dep = Trace(root).trace(source)
    with Image.open(source) as im, out.open("xb") as f:
        im.convert("RGB").save(f, format="JPEG", quality=95, subsampling=0)
    emit(record(root, out, [dict(path=str(source), **dep)], "jpeg"))


def inspect_job(root):
    trace = Trace(root)
    issues = []
    if not trace.assets:
        issues.append(
            [
                "sources",
                "No registered sources. Use review with a text-only plan for original copy.",
            ]
        )
    picks = {r["asset"] for r in trace.choices if r["keep"]}
    for path, x in trace.assets.items():
        if not path.is_file() or digest(path) != x["sha256"]:
            issues.append([x["id"], "missing or changed original"])
        if x["use"] != "cleared" and (x["id"] in picks or not picks):
            issues.append([x["id"], "confirm use"])
    for f in root.glob("*.json"):
        obj = data(f)
        if isinstance(obj, dict) and obj.get("clips"):
            try:
                inputs(root, f, trace)
            except (ValueError, OSError, KeyError) as exc:
                issues.append([f.name, str(exc)])
    for f in (root / "exports").rglob("*"):
        if f.is_file() and f.suffix.lower() in MEDIA:
            try:
                trace.trace(f)
            except (ValueError, OSError) as exc:
                issues.append([f.name, str(exc)])
    return dict(
        status="review required" if issues else "source checks only",
        source_checks=issues,
        authorization="draft only",
    )


def compare(root, a):
    args = [
        "ff",
        "check",
        inside(root, a.after),
        "--compare",
        inside(root, a.before),
        "--json",
    ]
    for flag, spans in (
        ("--expect-changed", a.picture),
        ("--expect-audio-changed", a.sound),
    ):
        for span in spans or ["none"]:
            args.extend([flag, span])
    if a.cues:

        def cues(path):
            return [
                line.strip()
                for line in inside(root, path)
                .read_text(encoding="utf-8-sig")
                .splitlines()
                if "-->" in line
            ]

        old, new = map(cues, a.cues)
        require(old and old == new, "Caption timing changed or cues missing")
    report = runtime(*args)
    emit(report)


def caption_track(root, file, language):
    require(
        re.fullmatch(r"[a-zA-Z]{2,3}(-[a-zA-Z0-9]+)*", language), "Use a language code"
    )
    source = inside(root, file)
    require(source.suffix.lower() in (".srt", ".vtt"), "Choose SRT or WebVTT")
    cues = source.read_text(encoding="utf-8-sig").strip()
    require("-->" in cues, "Provide timed captions")
    if not cues.startswith("WEBVTT"):
        cues = "WEBVTT\n\n" + re.sub(r"(?<=\d\d:\d\d:\d\d),(?=\d{3})", ".", cues)
    from urllib.parse import quote

    return f'<track kind="captions" srclang="{language}" label="{language}" src="data:text/vtt;charset=utf-8,{quote(cues + chr(10))}" default>'


def audition(root, a):
    outputs = [export_path(root, x) for x in (a.left, a.right)]
    info = [proof(root, p) for p in outputs]
    require(math.isfinite(a.join) and a.join > 0, "Give the duration of the opening")
    require(all(d["kind"] == "video" for d in info), "Choose two tracked videos")
    plans = [data(Path(d["dependencies"][0]["path"])) for d in info]
    trace = Trace(root)
    for p in outputs:
        trace.trace(p)
    for p in plans:
        require(
            len(p["clips"]) >= 2
            and p.get("transition", {}).get("type") == "none"
            and not any(p.get(k) for k in ("silence", "fit", "snap"))
            and all(
                set(c) <= {"in", "out", "src", "speed"} and float(c.get("speed", 1)) > 0
                for c in p["clips"]
            ),
            "Use straight cuts with an opening and a shared body",
        )

    def tail(p):
        return {k: v for k, v in p.items() if k not in ("output", "clips")} | {
            "clips": p["clips"][1:]
        }

    require(
        tail(plans[0]) == tail(plans[1]),
        "The two plans have different bodies or finishing settings",
    )
    for p in plans:
        c = p["clips"][0]
        require(
            abs(
                (float(c["out"]) - float(c.get("in", 0))) / float(c.get("speed", 1))
                - a.join
            )
            < 0.001,
            "Opening must match --join in seconds",
        )
    require(info[0]["sha256"] != info[1]["sha256"], "The two exports are identical")
    span = f"0-{a.join}"
    runtime(
        "ff",
        "check",
        outputs[1],
        "--compare",
        outputs[0],
        "--expect-changed",
        span,
        "--expect-audio-changed",
        span,
        "--json",
    )
    page = inside(root, a.output)
    require(page.suffix == ".html", "Use a new private review .html file")
    from urllib.parse import quote

    cards = []
    for label, f, doc, reason in zip("AB", outputs, info, a.reason):
        lines = [
            f"{d.get('id', 'edit')} · {d.get('start'):.3f}–{d.get('end'):.3f}s"
            for d in doc["dependencies"]
            if d.get("start") is not None
        ]
        src = quote(Path(os.path.relpath(f, page.parent)).as_posix())
        track = (
            caption_track(root, a.captions[len(cards)], a.language)
            if a.captions
            else ""
        )
        cards.append(
            f'<article><video controls muted playsinline preload="metadata" src="{src}">{track}</video><h2>{label}</h2><p dir="auto">{html.escape(reason)}</p><small>{html.escape(" / ".join(lines))}</small></article>'
        )
    with page.open("x", encoding="utf-8") as w:
        w.write(
            '<!doctype html><html lang="he" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>בחירת פתיחה</title><style>body{margin:4vw auto;max-width:820px;padding:0 16px;background:#faf8f4;color:#182f31;font:18px/1.5 Arial}main{display:flex;gap:4%}article{width:48%;overflow-wrap:anywhere}video{width:100%;max-height:55vh;background:#121f23}button{background:#154849;color:white;padding:12px 18px;border:0;font:inherit}small{display:block;direction:ltr}@media(max-width:560px){main{display:block}article{width:100%;margin-top:20px}video{max-height:62vh}}</style><h1>בחירת פתיחה</h1><p>טיוטה פרטית · ההמלצה שלי היא '
            + a.pick
            + "</p><button onclick=\"for(const v of document.querySelectorAll('video')){v.currentTime=0;v.muted=true;v.play()}\">השוואה בלי קול</button><main>"
            + "".join(cards)
            + "</main></html>"
        )
    emit(dict(page=str(page), recommended=a.pick, body_compared=True, private=True))


MEDIA = {".mp4", ".mov", ".png", ".jpg", ".jpeg", ".webp"}
ROLES = {
    "reel": {".mp4", ".mov"},
    "cover": MEDIA - {".mp4", ".mov"},
    "slide": MEDIA - {".mp4", ".mov"},
    "image": MEDIA - {".mp4", ".mov"},
    "copy": {".txt"},
    "alt": {".txt"},
    "captions": {".srt", ".vtt"},
}


def fact_in_text(value, text):
    # Avoid treating a different amount or product number as a match.
    before = (
        r"(?<!\d)(?<!\d[.,])"
        if value[0].isdigit()
        else r"(?<![A-Za-z0-9])"
        if value[0].isascii() and value[0].isalpha()
        else ""
    )
    after = (
        r"(?!\d|[.,]\d)"
        if value[-1].isdigit()
        else r"(?![A-Za-z0-9])"
        if value[-1].isascii() and value[-1].isalpha()
        else ""
    )
    return re.search(before + re.escape(value) + after, text) is not None


def evaluate(root, plan):
    obj = data(plan)
    route = obj["route"]
    files = obj["files"]
    require(isinstance(files, list) and files, "Give the exact files for delivery")
    roles = [x["role"] for x in files]
    mode = obj["kind"]
    needed = {
        "reel": {"reel", "cover", "copy", "captions"},
        "carousel": {"slide", "copy", "alt"},
        "photo": {"image", "copy", "alt"},
        "text": {"copy"},
    }[mode]
    require(
        needed <= set(roles) <= needed | {"alt"},
        "Expected roles: " + ", ".join(sorted(needed)),
    )
    for role in set(roles) - {"slide", "alt"}:
        require(roles.count(role) == 1, "Duplicate " + role)
    if mode == "carousel":
        require(
            roles.count("slide") >= 2
            and (route != "ig-api" or roles.count("slide") <= 20),
            "Check slide count",
        )
        require(
            roles.count("slide") == roles.count("alt"),
            "Provide one ordered alt text file per slide",
        )
    if mode == "photo":
        require(roles.count("alt") == 1, "Provide one alt text")
    if mode == "text":
        require(
            roles == ["copy"] and route == "fb-native",
            "Use fb-native for original text-only work",
        )
    if route == "fb-page-api":
        require(mode == "reel", "This profile covers Page Reels only")
    trace = Trace(root, route)
    rows = []
    seen = set()
    ratio = None
    for item in files:
        role = item["role"]
        name = Path(item["path"])
        require(
            not name.is_absolute()
            and ".." not in name.parts
            and not any(s.startswith(".") for s in name.parts),
            "Use explicit non-hidden paths relative to exports",
        )
        p = export_path(root, root / "exports" / name)
        require(
            p.is_file() and p.suffix.lower() in ROLES[role] and p.stat().st_size > 0,
            "Missing or invalid role: " + role,
        )
        require(p.name.casefold() not in seen, "Use distinct filenames")
        seen.add(p.name.casefold())
        report = {}
        if p.suffix.lower() in MEDIA:
            trace.trace(p)
            report = inspect_media(route, p, role)
            require(
                not report["blockers"], p.name + ": " + ", ".join(report["blockers"])
            )
            if role == "slide":
                r = report["aspect"]
                require(
                    ratio is None or math.isclose(r, ratio, rel_tol=0.002),
                    "Review the carousel crop against the first slide",
                )
                ratio = r
        else:
            text = p.read_text(encoding="utf-8-sig").strip()
            require(text and "\x00" not in text, "Empty or invalid copy")
            if role == "captions":
                require("-->" in text, "Captions need timing")
        rows.append(
            dict(role=role, file=p.name, path=str(p), sha256=digest(p), checks=report)
        )
    if mode == "carousel":
        for role in ("slide", "alt"):
            order = [r["file"] for r in rows if r["role"] == role]
            require(
                order == sorted(order),
                "Number slide and alt filenames in the same order",
            )
    references = []
    for ref in obj.get("evidence", []):
        key = next((x for x in trace.assets if trace.assets[x]["id"] == ref), None)
        require(key is not None, "Unknown evidence: " + str(ref))
        references.append(trace.original(key, citation=True))
    for fact in obj.get("facts", []):
        require(
            fact.get("source") in obj.get("evidence", [])
            and fact.get("uses")
            and fact.get("value"),
            "Facts need a registered source, value and dependent filenames",
        )
        for file in fact["uses"]:
            row = next((x for x in rows if x["file"] == file), None)
            require(row, "Missing dependent file: " + file)
            if row["role"] in ("copy", "alt", "captions"):
                require(
                    fact_in_text(
                        str(fact["value"]),
                        Path(row["path"]).read_text(encoding="utf-8-sig"),
                    ),
                    "Outdated fact in " + file,
                )
    return dict(
        plan=digest(plan),
        files=rows,
        route=route,
        evidence=references,
        authorization="draft only",
    )


def verify(root, a):
    plan = inside(root, a.plan)
    result = evaluate(root, plan)
    require(a.reviewer.strip() and a.note.strip(), "Record private inspection evidence")
    receipt = record_name(root, plan, "review")
    atomic_write(receipt, dict(result=result, reviewer=a.reviewer, note=a.note))
    emit(result)


def deliver(root, a):
    plan = inside(root, a.plan)
    last = data(record_name(root, plan, "review"))["result"]
    now = evaluate(root, plan)
    require(
        last == now,
        "Delivery or evidence changed since review. Check affected outputs and repeat review.",
    )
    dest = a.folder.absolute()
    require(
        not dest.exists() and not dest.is_symlink() and dest.parent.is_dir(),
        "Choose a new folder under an existing parent",
    )
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        ready = Path(tmp) / "files"
        ready.mkdir(mode=0o700)
        for row in now["files"]:
            out = ready / row["file"]
            shutil.copyfile(row["path"], out)
            require(digest(out) == row["sha256"], "Changed while copying: " + out.name)
        require(
            not dest.exists() and not dest.is_symlink(),
            "Destination appeared during review",
        )
        ready.rename(dest)
    emit(
        dict(
            folder=str(dest),
            files=[r["file"] for r in now["files"]],
            authorization="draft only",
        )
    )
