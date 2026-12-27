"""Run against an installed user tree. Files stay in a disposable workspace."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

base = Path(sys.argv[1]).resolve() / ".social-creator"
python = base / (
    "runtime/Scripts/python.exe" if os.name == "nt" else "runtime/bin/python"
)
tool = [python, "-X", "utf8", base / "app/social.py"]


def put(p, o):
    p.write_text(json.dumps(o, ensure_ascii=False), encoding="utf-8")


def run(*args, bad=False):
    r = subprocess.run(
        [*tool, *map(str, args)],
        timeout=180,
        encoding="utf-8",
        capture_output=True,
        errors="replace",
    )
    assert bool(r.returncode) == bad and "Traceback" not in r.stderr, (
        args,
        r.stdout[-900:],
        r.stderr[-900:],
    )
    return r.stdout + r.stderr if bad else r.stdout


subprocess.run(
    [python, "-X", "utf8", Path(__file__).with_name("decisions.py")],
    timeout=60,
    check=True,
)
with tempfile.TemporaryDirectory() as td:
    d = Path(td)
    p = d / "project"
    run("init", p, "קפה", "--brand", "coffee")
    assert "source" in run("preflight", p, bad=True)
    assert "transcribe" in run("tools", "תמלול")
    run(
        "taste",
        p,
        "confirmed",
        "covers",
        "brief",
        "Show handle",
        "--collection",
        "spring",
    )
    run(
        "taste",
        p,
        "confirmed",
        "stories",
        "brief",
        "Close ups",
        "--supersedes",
        1,
        bad=True,
    )
    run(
        "taste",
        p,
        "exception",
        "covers",
        "counterexample",
        "Tight crop",
        "--collection",
        "spring",
        "--job",
        "promo",
    )
    assert "Show handle" in run("resolve", p, "covers", "--collection", "spring")
    assert "Show handle" not in run(
        "resolve", p, "covers", "--collection", "spring", "--job", "promo"
    )
    other = d / "other"
    run("init", other, "unrelated", "--brand", "tea")
    run("resolve", other, "covers", "--profile", p, bad=True)
    sample = base / "example/sample.mp4"
    second = d / "discard.mp4"
    second.write_bytes(sample.read_bytes() + b"\0" * 8)
    ids = []
    for path, use in [(sample, "cleared"), (second, "restricted")]:
        row = json.loads(run("ingest", p, path, "--use", use, "--evidence", "fixture"))
        ids.append(row["id"])
    a, b = ids
    unknown = d / "new.mp4"
    unknown.write_bytes(sample.read_bytes() + b"new")
    run("ingest", p, unknown, "--document", bad=True)
    run("select", p, a, 0, 2, "keep")
    run("select", p, b, 0, 2, "reject", "--reject")
    run("select", p, a, 0, 9, "too long", bad=True)
    words = d / "words.json"
    put(
        words,
        [
            dict(start=i / 20, end=(i + 1) / 20, word="מזיגה" if i == 14 else "קפה")
            for i in range(30)
        ],
    )
    run("index", p, a, words)
    assert len(json.loads(run("search", p, "מזיגה"))) == 1
    out = p / "exports"

    def plan(path):
        put(
            p / "timeline.json",
            dict(
                output="exports/movie.mp4",
                clips=[dict(src=str(path))],
                transition=dict(type="none"),
            ),
        )

    plan(second)
    run("preflight", p, bad=True)
    assert "confirm use" in run("build", p, "timeline.json", bad=True)
    assert not (out / "movie.mp4").exists()
    plan(sample)
    run("build", p, "timeline.json")
    run("preflight", p)
    run("select", p, a, 0, 2, "withdraw", "--reject")
    run("preflight", p, bad=True)
    assert len(json.loads(run("choices", p))) == 2
    run("select", p, a, 0, 2, "restore")
    run("destination", p, "fb-page-api", out / "movie.mp4", bad=True)
    run("destination", p, "fb-native", out / "movie.mp4")
    sha = hashlib.sha256((out / "movie.mp4").read_bytes()).hexdigest()
    result = dict(
        file="exports/movie.mp4",
        sha256=sha,
        route="ig-native",
        placement="reel",
        language="he",
        audience="followers",
        distribution="organic",
        crosspost="none",
        source="fixture",
        hypothesis="Show cup",
        metric="saves",
        count=0,
        denominator=40,
        denominator_label="reach",
        unit="count",
        published="2026-12-01T02:00:00+02:00",
        observed="2026-12-02T02:00:00+02:00",
        dip_second=0.7,
    )
    put(d / "measure.json", [result, dict(result, count=None, distribution="paid")])
    groups = json.loads(run("results", p, d / "measure.json"))["groups"]
    assert (
        len(groups) == 2 and groups[0][0]["rate"] == 0 and groups[1][0]["rate"] is None
    )
    assert groups[0][0]["moment"]["source"] == a
    put(d / "measure.json", [result, result])
    run("results", p, d / "measure.json", bad=True)

    def page(left, top):
        (p / "art.html").write_text(
            f'<html dir="rtl" lang="he"><body style="margin:0"><article data-card style="position:relative;width:400px;height:500px"><div data-check style="position:absolute;top:40px;left:40px">מחיר ₪159</div><div style="position:absolute;top:{top}px;left:{left}px"><bdi>XYZ-04</bdi></div></article></body></html>',
            encoding="utf-8",
        )

    page(-30, 120)
    run("design", p, "art.html", "exports/hidden", 400, 500, bad=True)
    page(40, 40)
    assert "collision" in run(
        "design", p, "art.html", "exports/overlap", 400, 500, bad=True
    )
    page(40, 110)
    run("design", p, "art.html", "exports/art", 400, 500)
    run("jpeg", p, "exports/art/01.png", "exports/01.jpg")
    run("destination", p, "ig-api", out / "01.jpg")
    (out / "post.txt").write_text("159", encoding="utf-8")
    (out / "alt.txt").write_text("A label showing a price", encoding="utf-8")
    (out / "raw.pdf").write_bytes(b"private")
    (out / ".notes").mkdir()
    (out / ".notes/private.txt").write_text("internal")
    inventory = run("package", p, out, bad=True)
    assert "private.txt" not in inventory and "raw.pdf" not in inventory
    (p / "type").mkdir()
    (p / "type/face.woff2").write_bytes(b"font")
    destination = d / "deliverable"
    manifest = dict(
        route="ig-api",
        kind="photo",
        files=[
            dict(role=k, path=f)
            for k, f in [("image", "01.jpg"), ("copy", "post.txt"), ("alt", "alt.txt")]
        ],
    )
    put(p / "handoff.json", manifest)

    def review():
        run(
            "review",
            p,
            "handoff.json",
            "--reviewer",
            "workflow test",
            "--note",
            "Reviewed the fixture files",
        )

    review()
    run("deliver", p, "handoff.json", destination)
    assert {x.name for x in destination.iterdir()} == {"01.jpg", "post.txt", "alt.txt"}
    run("deliver", p, "handoff.json", destination, bad=True)
    run("remember", p, "one", "--reviewer", "fixture", "--note", "pre-revision")
    (out / "post.txt").write_text("160")
    run("deliver", p, "handoff.json", d / "stale", bad=True)
    assert "post.txt" in run("diff", p, p / "versions/one/version.record")
    assert (p / "versions/one/exports/post.txt").read_text() == "159"
    run("reopen", p, "one", d / "reopened")
    assert (d / "reopened/type/face.woff2").read_bytes() == b"font"
    assert (d / "reopened/exports/post.txt").read_text() == "159"
    run("reopen", p, "one", d / "reopened", bad=True)
    (out / "post.txt").write_text("159")
    page(55, 140)
    run("deliver", p, "handoff.json", d / "untracked", bad=True)
    assert not (d / "untracked").exists()
    print(
        "Selections, rights, snapshots, Hebrew layout, delivery, destination and measurement controls passed."
    )
