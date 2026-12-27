"""Private edit projects, review records and retrieval."""

import argparse
import csv
import datetime
import difflib
import sys
import hashlib
import json
import os
import re
import sqlite3
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CLI = [sys.executable, ROOT / "social.py"]


def digest(p):
    with p.open("rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()


def data(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def save(p, o):
    with p.open("x", encoding="utf-8") as fh:
        json.dump(o, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def emit(o):
    print(json.dumps(o, ensure_ascii=False, indent=2))


def media(*args):
    subprocess.run(
        [*CLI, "ff", *map(str, args)],
        check=True,
        stdout=subprocess.DEVNULL,
        timeout=390,
    )


def title(x):
    return re.sub(r"[^\w-]+", "-", x, flags=re.UNICODE).strip("-") or "source"


def version(p, obj):
    fn = (
        p
        / "versions"
        / (datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".json")
    )
    save(fn, obj)
    print(fn)


def main():
    import workflow

    p = argparse.ArgumentParser(
        prog="social-edit",
        description="Local production. Originals stay read-only. Additional commands: asr, diarize, cutout, track, follow, mask, restore, retouch, illustrate, enhance, separate, cards, capture, motion, generate, node, python, blender, sequence, hf, health, doctor, mcp, ff TOOL --help",
    )
    s = p.add_subparsers(dest="action", required=True)
    s.add_parser("tools").add_argument("filter", nargs="?", default="")
    for k in [
        "init",
        "ingest",
        "taste",
        "select",
        "index",
        "search",
        "snapshot",
        "diff",
        "preflight",
        "package",
    ]:
        q = s.add_parser(k)
        q.add_argument("project", type=Path)
        if k == "init":
            q.add_argument("brief")
            q.add_argument("--brand", required=True)
        if k == "ingest":
            q.add_argument("files", nargs="+", type=Path)
            q.add_argument(
                "--use", choices=["review", "cleared", "restricted"], default="review"
            )
            q.add_argument("--evidence", required=True)
            q.add_argument("--for-destination", action="append", default=[])
            q.add_argument(
                "--document",
                action="store_true",
                help="Record an editable sidecar, reference, font or brand file",
            )
        if k == "taste":
            q.add_argument(
                "decision", choices=["candidate", "confirmed", "rejected", "exception"]
            )
            q.add_argument("scope")
            q.add_argument("source")
            q.add_argument("observation")
            q.add_argument("--reason", default="")
            q.add_argument("--supersedes", type=int)
            workflow.scope(q)
        if k == "select":
            q.add_argument("asset")
            q.add_argument("start", type=float, nargs="?")
            q.add_argument("end", type=float, nargs="?")
            q.add_argument("why")
            q.add_argument("--reject", action="store_true")
            q.add_argument("--beat", default="")
            q.add_argument("--alternate", action="store_true")
        if k == "index":
            q.add_argument("asset")
            q.add_argument("words", type=Path)
        if k == "search":
            q.add_argument("phrase")
        if k == "snapshot":
            q.add_argument("reason")
        if k == "diff":
            q.add_argument("old", type=Path)
        if k == "package":
            q.add_argument("folder", type=Path)
    workflow.commands(s)
    a = p.parse_args()
    if a.action == "tools":
        a.filter = workflow.capabilities(ROOT, a.filter)
        rows = list(csv.DictReader((ROOT / "lib/capabilities.csv").open()))
        for row in rows:
            key = row["Family"] + "." + row["Action"]
            if a.filter.lower() in (key + " " + str(row)).lower():
                print(
                    key,
                    "·",
                    row["Suggested implementation"],
                    "·",
                    row["Acceptance check"],
                )
        if a.filter:
            return
        print(
            "FFmpeg tools:",
            " ".join(sorted(f.stem for f in Path(os.environ["F"]).glob("[a-z]*.py"))),
        )
        return
    root = a.project.resolve()
    if a.action == "init":
        root.mkdir(mode=0o700, parents=True, exist_ok=False)
        for f in ("versions", "contact", "exports"):
            (root / f).mkdir()
        save(
            root / "brief.json",
            dict(
                brief=a.brief,
                brand=a.brand,
                approved_references=[],
                avoid=[],
                audience="",
                placement=[],
                evidence=[],
                reviewer="",
                status="draft",
            ),
        )
        for f in ["sources", "taste", "selects"]:
            save(root / (f + ".json"), [])
        print(root)
        return
    if hasattr(a, "handler"):
        return a.handler(root, a)
    sources = data(root / "sources.json")

    def by_id(k):
        for r in sources:
            if r["id"] == k:
                return r
        p.error("Unknown asset " + k)

    def replace(key, v):
        f = root / (key + ".json")
        t = f.with_suffix(".pending")
        save(t, v)
        t.replace(f)

    def snapshot(reason):
        version(
            root,
            dict(note=reason, files=workflow.revision(root)),
        )

    if a.action == "ingest":
        for path in a.files:
            path = path.resolve(strict=True)
            h = digest(path)
            if any(r["sha256"] == h for r in sources):
                continue
            ident = title(path.stem) + "-" + h[:8]
            sheet = root / "contact" / (ident + ".png")
            im = path.suffix.lower() in (
                ".png",
                ".jpg",
                ".jpeg",
                ".webp",
                ".tif",
                ".tiff",
                ".avif",
            )
            meta = {}
            if a.document:
                if path.suffix.lower() not in {
                    ".ass",
                    ".srt",
                    ".vtt",
                    ".txt",
                    ".md",
                    ".json",
                    ".csv",
                    ".html",
                    ".css",
                    ".pdf",
                    ".ttf",
                    ".otf",
                    ".woff",
                    ".woff2",
                    ".svg",
                    ".cube",
                    ".xml",
                }:
                    p.error("Use regular ingest for media, including video or audio")
                meta["document"] = True
            elif im:
                from PIL import Image, ImageOps

                with Image.open(path) as x:
                    v = ImageOps.exif_transpose(x).convert("RGB")
                    meta["size"] = v.size
                    v.thumbnail((860, 860))
                    v.save(sheet)
            else:
                m = json.loads(
                    subprocess.check_output([*CLI, "ff", "probe", path], timeout=45)
                )
                meta["duration"] = m["duration"]
                if m.get("video"):
                    meta["video"] = {
                        k: m["video"].get(k) for k in ("width", "height", "fps", "hdr")
                    }
                    media("look", path, "--tiles", "3x2", "--width", "900", "-o", sheet)
            row = dict(
                id=ident,
                path=str(path),
                sha256=h,
                use=a.use,
                evidence=a.evidence,
                destinations=a.for_destination,
                contact=str(sheet.relative_to(root)) if sheet.exists() else None,
                **meta,
            )
            sources.append(row)
            replace("sources", sources)
            emit(row)
    if a.action == "taste":
        rows = data(root / "taste.json")
        context = workflow.context(root, a)
        if a.supersedes is not None:
            old = next((x for x in rows if x["id"] == a.supersedes), None)
            if (
                not old
                or old["scope"] != a.scope
                or any(old.get(k, "") != v for k, v in context.items() if k != "brand")
                or any(x.get("supersedes") == a.supersedes for x in rows)
            ):
                p.error(
                    "Supersession requires a current rule with the same scope, collection, placement, element and job"
                )
            if a.decision not in ("confirmed", "rejected"):
                p.error("Only a confirmed replacement or rejection may retire a rule")
        if a.decision == "exception" and not a.job:
            p.error("Give one-off exceptions a --job")
        row = dict(
            **context,
            id=max([r["id"] for r in rows], default=0) + 1,
            status=a.decision,
            scope=a.scope,
            evidence=a.source,
            observation=a.observation,
            reason=a.reason or None,
            supersedes=a.supersedes,
        )
        rows.append(row)
        replace("taste", rows)
        emit(row)
    if a.action == "select":
        r = by_id(a.asset)
        if "size" in r or r.get("document"):
            if a.start is not None or a.end is not None:
                p.error("Use ID and reason only for a still")
            span = dict(kind="still")
        else:
            if (
                a.start is None
                or a.end is None
                or not 0 <= a.start < a.end <= r["duration"] + 0.001
            ):
                p.error("Span outside source")
            span = dict(start=a.start, end=a.end)
        sel = data(root / "selects.json")
        if a.reject and a.alternate:
            p.error("Choose reject or alternate")
        row = dict(
            id=len(sel) + 1,
            asset=a.asset,
            keep=not a.reject and not a.alternate,
            alternate=a.alternate,
            beat=a.beat,
            why=a.why,
            **span,
        )
        row["replaces"] = [
            i
            for i, x in workflow.current(sel)
            if workflow.same_span(x, row)
            or (row["keep"] and x["keep"] and a.beat and x.get("beat") == a.beat)
        ]
        sel.append(row)
        replace("selects", sel)
        emit(sel[-1])
    if a.action in ("index", "search"):
        with sqlite3.connect(root / "words.db") as conn:
            conn.execute(
                "CREATE VIRTUAL TABLE IF NOT EXISTS phrases USING fts5(asset UNINDEXED, start UNINDEXED, end UNINDEXED, words)"
            )
            conn.execute(
                "CREATE TABLE IF NOT EXISTS tokens(asset TEXT PRIMARY KEY, body TEXT)"
            )
            if a.action == "index":
                by_id(a.asset)
                conn.execute("DELETE FROM phrases WHERE asset=?", (a.asset,))
                words = data(a.words)
                conn.execute(
                    "INSERT OR REPLACE INTO tokens VALUES (?,?)",
                    (a.asset, json.dumps(words)),
                )
                for j in range(0, len(words), 12):
                    chunk = words[j : j + 24]
                    conn.execute(
                        "INSERT INTO phrases VALUES (?,?,?,?)",
                        (
                            a.asset,
                            chunk[0]["start"],
                            chunk[-1]["end"],
                            " ".join(x["word"].strip() for x in chunk),
                        ),
                    )
                print(len(words))
            else:
                emit(workflow.hits(conn, a.phrase))
    if a.action == "snapshot":
        snapshot(a.reason)
    if a.action == "diff":
        old = data(a.old)["files"]
        now = workflow.revision(root)
        fmt = lambda x: json.dumps(
            x, indent=2, sort_keys=True, ensure_ascii=False
        ).splitlines()
        print("\n".join(difflib.unified_diff(fmt(old), fmt(now), lineterm="")))
    if a.action in ("preflight", "package"):
        workflow.preflight(root, a)


if __name__ == "__main__":
    try:
        main()
    except (
        ValueError,
        KeyError,
        TypeError,
        OSError,
        subprocess.SubprocessError,
    ) as exc:
        raise SystemExit(f"Cannot complete {sys.argv[1]}: {exc}")
