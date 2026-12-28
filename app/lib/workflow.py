"""Local decisions and revisions. A role or a human decision cannot grant publishing rights."""

import datetime as dt
import json
import re
import shutil
import tempfile
import unicodedata
from pathlib import Path

from project import data, digest, emit, save


def require(ok, message):
    if not ok:
        raise ValueError(message)


def scope(q):
    for key in ("collection", "placement", "element", "job"):
        q.add_argument("--" + key, default="")


def context(root, a):
    return dict(
        brand=data(root / "brief.json")["brand"],
        collection=a.collection,
        placement=a.placement,
        element=a.element,
        job=a.job,
    )


def resolve(root, a):
    ctx = context(root, a)
    rules = []
    for project in [root, *([a.profile.resolve()] if a.profile else [])]:
        require(
            project == root
            or a.profile
            and data(project / "brief.json")["brand"] == ctx["brand"],
            "Choose an approved project of this brand",
        )
        rows = data(project / "taste.json")
        retired = {x.get("supersedes") for x in rows}
        for x in rows:
            if x["id"] in retired or x["status"] == "rejected":
                continue
            if project != root and (x["status"] != "confirmed" or x.get("job")):
                continue
            if x["scope"] not in (a.scope, "*"):
                continue
            if any(
                x.get(k) and x[k] != v for k, v in ctx.items() if k != "element" or v
            ):
                continue
            if x["status"] == "exception" and not x.get("job"):
                continue
            rules.append(dict(x, origin="project" if project == root else "prior"))
    if getattr(a, "manager", None):
        import manager

        saved = manager.run(root, a, manager.defaults)
        local = {r.get("element") for r in rules if r["status"] != "candidate"}
        rules.extend(r for r in saved if r["element"] not in local)
    chosen = [r for r in rules if r["status"] != "candidate"]
    active = [
        r
        for r in chosen
        if r["status"] == "exception"
        or not any(
            e["status"] == "exception"
            and e.get("element") == r.get("element")
            and e["scope"] == r["scope"]
            for e in chosen
        )
    ]
    conflicts = sorted(
        {
            r.get("element", "") or r["scope"]
            for r in active
            for x in active
            if r.get("element") == x.get("element")
            and r["observation"] != x["observation"]
        }
    )
    emit(
        dict(
            context=ctx,
            active=active,
            possible_conflicts=conflicts,
            candidates=[r for r in rules if r["status"] == "candidate"],
        )
    )


def same_span(a, b):
    return all(a.get(k) == b.get(k) for k in ("asset", "start", "end")) and (
        a.get("beat") or ""
    ) == (b.get("beat") or "")


def current(rows):
    result = {}
    for i, row in enumerate(rows, 1):
        for key in row.get("replaces", []):
            result.pop(key, None)
        for k in list(result):
            if same_span(result[k], row):
                result.pop(k)
        result[i] = row
    return list(result.items())


def hits(conn, phrase):
    def norm(text):
        return re.findall(r"\w+", unicodedata.normalize("NFKC", text).casefold())

    target = norm(phrase)
    require(target, "Enter words to search")
    results = []
    indexed = set()
    for asset, body in conn.execute("SELECT asset,body FROM tokens"):
        indexed.add(asset)
        words = json.loads(body)
        stream = [(s, i) for i, w in enumerate(words) for s in norm(w["word"])]
        for k, (_, i) in enumerate(stream):
            chunk = stream[k : k + len(target)]
            if [s for s, _ in chunk] == target:
                j = chunk[-1][1]
                results.append(
                    [
                        asset,
                        words[i]["start"],
                        words[j]["end"],
                        " ".join(
                            w["word"].strip() for w in words[max(i - 6, 0) : j + 7]
                        ),
                    ]
                )
    query = '"' + phrase.replace('"', '""') + '"'
    for row in conn.execute(
        "SELECT asset,start,end,words FROM phrases WHERE phrases MATCH ? ORDER BY rank",
        (query,),
    ):
        if row[0] not in indexed:
            results.append(row)
    return results


def revision(root):
    files = {f.name: data(f) for f in root.glob("*.json") if not f.is_symlink()}
    files["__editable_files__"] = {
        f.relative_to(root).as_posix(): digest(f)
        for f in root.rglob("*")
        if f.is_file()
        and not f.is_symlink()
        and f.relative_to(root).parts[0] not in ("versions", "contact", ".proof")
        and f.suffix.lower()
        in (
            ".json",
            ".woff",
            ".woff2",
            ".ttf",
            ".otf",
            ".webp",
            ".avif",
            ".cube",
            ".xml",
            ".html",
            ".css",
            ".ass",
            ".vtt",
            ".srt",
            ".fcpxml",
            ".otio",
            ".txt",
            ".svg",
            ".md",
            ".mp4",
            ".mov",
            ".jpg",
            ".png",
            ".jpeg",
            ".wav",
            ".blend",
        )
    }
    return files


def remember(root, a):
    files = revision(root)
    folder = root / "versions" / a.name
    require(re.fullmatch(r"[\w-]+", a.name), "Use a new revision name")
    folder.mkdir(mode=0o700)
    for rel in files["__editable_files__"]:
        f = folder / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / rel, f)
    save(
        folder / "version.record",
        dict(
            files=files,
            reviewer=a.reviewer,
            decision=a.decision,
            note=a.note,
            at=dt.datetime.now(dt.timezone.utc).isoformat(),
            authorization="draft only",
        ),
    )
    emit(dict(folder=str(folder), files=len(files["__editable_files__"])))


def reopen(root, a):
    require(re.fullmatch(r"[\w-]+", a.name), "Specify a saved revision name")
    stored = root / "versions" / a.name
    checks = data(stored / "version.record")["files"]["__editable_files__"]
    require("brief.json" in checks, "Missing revision metadata")
    dest = a.folder.absolute()
    require(
        not dest.exists()
        and not dest.is_symlink()
        and dest.parent.is_dir()
        and not dest.resolve().is_relative_to(root),
        "Choose a new project outside the working folder",
    )
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        draft = Path(tmp) / "reopened"
        draft.mkdir(mode=0o700)
        for sub in ["contact", "versions", "exports"]:
            (draft / sub).mkdir()
        for rel, h in checks.items():
            f = stored / rel
            require(
                not Path(rel).is_absolute()
                and ".." not in Path(rel).parts
                and not f.is_symlink()
                and f.resolve().is_relative_to(stored.resolve())
                and digest(f) == h,
                "Revision file changed: " + rel,
            )
            dst = draft / rel
            dst.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(f, dst)
        draft.rename(dest)
    emit(
        dict(
            folder=str(dest),
            next="Review original paths, reconnect any moved sources and rebuild to new export paths. No old approvals transferred.",
        )
    )


def capabilities(app, query):
    aliases = {
        "תמלול": "transcribe",
        "כתוביות": "caption",
        "חיפוש": "search",
        "עריכה": "edit",
        "חיתוך": "cut",
        "מיתוג": "brand",
        "מותג": "brand",
        "מעקב": "track",
        "קול": "audio",
        "קרוסלה": "carousel",
        "ריל": "reel",
        "וידאו": "video",
        "נגישות": "alt text",
        "טקסט": "text",
        "תמונה": "image",
        "תרגום": "localize",
    }
    term = aliases.get(query, query)
    report = app.parent / "report.json"
    if report.exists():
        r = data(report)
        print(r.get("version", "local"), r.get("profile"), r.get("status"))
        if term in ("caption", "transcribe", "asr"):
            term = "transcribe" if term == "asr" else term
            print("Supplied subtitles: ff caption --srt | כתוביות מקובץ")
            for lang, name in (("he", "Hebrew"), ("en", "English")):
                ready = r.get("components", {}).get(name + " transcription") == "ready"
                last = app.parent / "data" / ("speech-" + lang + ".json")
                if ready and last.is_file():
                    check = data(last)
                    print(
                        "Latest local",
                        lang,
                        "transcription:",
                        check["at"],
                        check["words"],
                        "words. Verify the transcript against speech.",
                    )
                print(
                    "asr --language",
                    lang,
                    "· CPU faster-whisper installed, test on speech"
                    if ready
                    else "· unavailable, use approved transcript",
                )
    return term


def preflight(root, a):
    from proofs import inspect_job

    report = inspect_job(root)
    if a.action == "package":
        require(
            a.folder.is_dir() and not a.folder.is_symlink(),
            "Inventory needs an existing folder. To stage new files use deliver.",
        )
        candidates = list(a.folder.iterdir())
        allowed = {
            ".mp4",
            ".mov",
            ".png",
            ".jpg",
            ".jpeg",
            ".webp",
            ".srt",
            ".vtt",
            ".txt",
        }
        report["files"] = [
            dict(file=f.name, sha256=digest(f), bytes=f.stat().st_size)
            for f in sorted(candidates)
            if f.is_file()
            and not f.is_symlink()
            and f.suffix.lower() in allowed
            and not f.name.startswith(".")
        ]
        if len(report["files"]) != len(candidates) or not candidates:
            report["source_checks"].append(
                [
                    "inventory",
                    "Unexpected or missing files. Use an explicit delivery plan.",
                ]
            )
        report["status"] = "private inventory only"
        # Private inventory stays with the project, never in the client directory.
        history = root / ".proof"
        history.mkdir(exist_ok=True)
        save(
            history
            / ("inventory-" + dt.datetime.now().strftime("%Y%m%d%H%M%S%f") + ".json"),
            report,
        )
    emit(report)
    if report["source_checks"]:
        raise SystemExit(1)


def commands(s):
    from proofs import build, design, verify, compare, deliver, audition, export_image
    from outcomes import assess, learn

    def cmd(name, func, detail):
        q = s.add_parser(name, help=detail)
        q.add_argument("project", type=Path)
        q.set_defaults(handler=func)
        return q

    import manager

    import creative

    creative.commands(s)
    manager.commands(cmd)
    q = cmd("resolve", resolve, "Read applicable preferences and exceptions")
    q.add_argument("scope")
    scope(q)
    q.add_argument("--manager", help="Opt into this manager's confirmed defaults")
    q.add_argument("--profile", type=Path, help="Explicit same-brand prior project")
    q = cmd(
        "choices",
        lambda root, a: emit([r for _, r in current(data(root / "selects.json"))]),
        "Current shot decisions",
    )
    q = cmd(
        "remember",
        remember,
        "Save a private, named revision with editables and decision",
    )
    q.add_argument("name")
    q.add_argument("--reviewer", required=True)
    q.add_argument(
        "--decision", choices=["pending", "changes", "accepted"], default="pending"
    )
    q.add_argument("--note", required=True)
    q = cmd("reopen", reopen, "Open a saved revision as a new, unreviewed project")
    q.add_argument("name")
    q.add_argument("folder", type=Path)
    q = cmd(
        "build", build, "Render a reviewed timeline and record its actual dependencies"
    )
    q.add_argument("plan", type=Path)
    q.add_argument("--plan-only", action="store_true")
    q = cmd("design", design, "Render trusted HTML cards and record file dependencies")
    q.add_argument("page", type=Path)
    q.add_argument("folder", type=Path)
    q.add_argument("width", type=int)
    q.add_argument("height", type=int)
    q = cmd(
        "jpeg", export_image, "Create a tracked JPEG derivative from a checked master"
    )
    q.add_argument("master", type=Path)
    q.add_argument("output", type=Path)
    q = cmd("compare", compare, "Compare an edit to the agreed change")
    for key in ("before", "after"):
        q.add_argument(key, type=Path)
    q.add_argument(
        "--picture", action="append", help="START-END@X,Y,W,H or none (default)"
    )
    q.add_argument("--sound", action="append", help="START-END or none (default)")
    q.add_argument("--cues", nargs=2, type=Path)
    q = cmd(
        "audition", audition, "Compare two local versions with timing and cut evidence"
    )
    q.add_argument("left", type=Path)
    q.add_argument("right", type=Path)
    q.add_argument(
        "--join", required=True, type=float, help="End of differing opening in seconds"
    )
    q.add_argument(
        "--captions", nargs=2, type=Path, help="One SRT or WebVTT per opening"
    )
    q.add_argument("--language", default="he")
    q.add_argument("--reason", nargs=2, required=True)
    q.add_argument("--pick", choices=["A", "B"], required=True)
    q.add_argument("--output", type=Path, required=True)
    q = cmd("destination", assess, "Inspect a file against a named publishing route")
    q.add_argument("route")
    q.add_argument("file", type=Path)
    q = cmd("results", learn, "Read a local JSON or CSV results table")
    q.add_argument("table", type=Path)
    q = cmd(
        "review", verify, "Bind explicit file roles and local review to their hashes"
    )
    q.add_argument("plan", type=Path)
    q.add_argument("--reviewer", required=True)
    q.add_argument("--note", required=True)
    q = cmd("deliver", deliver, "Stage just the reviewed roles in a new folder")
    q.add_argument("plan", type=Path)
    q.add_argument("folder", type=Path)
