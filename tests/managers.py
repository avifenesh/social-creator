"""Exercise a complete learning cycle in a disposable profile vault."""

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


def run(action, *args, project="a", manager="noa", bad=False):
    flags = ["--manager", manager] if manager else []
    result = subprocess.run(
        [*tool, action, root / project, *map(str, args), *flags],
        env=dict(os.environ, SOCIAL_CREATOR_PROFILES=str(root / "vault")),
        capture_output=True,
        check=False,
        encoding="utf-8",
        timeout=30,
    )
    assert bool(result.returncode) == bad and "Traceback" not in result.stderr, (
        result.stderr
    )
    if not bad and action not in ("init", "taste"):
        return json.loads(result.stdout)


def batch(rows):
    path = root / "rows.json"
    path.write_text(json.dumps(rows), encoding="utf-8")
    return path


with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    for name, brand in (("a", "לקוח א"), ("b", "לקוח ב"), ("c", "לקוח א")):
        run("init", "brief", "--brand", brand, project=name, manager=None)
    run("profile", manager="../outside", bad=True)
    assert not run("profile")["rules"]
    assert not (root / "vault").exists()
    sample = {
        "id": "1",
        "signal": "published",
        "channel": "visual",
        "placement": "feed",
        "feature": "lighting",
        "value": "window",
        "date": "2026-03-05",
        "inspected": True,
        "note": "PRIVATE",
        "occasion": "work",
    }
    rows = [dict(sample, id=str(i)) for i in range(8)]
    run("study", batch([sample, dict(sample, id="9", inspected=False)]), bad=True)
    assert not run("profile")["patterns"]
    initial = run("study", batch(rows + [sample]))
    csv_path = root / "rows.csv"
    csv_path.write_text(
        "id,signal,channel,placement,feature,value,date,inspected,note,occasion\n1,published,visual,feed,lighting,window,2026-03-05,true,PRIVATE,\n",
        encoding="utf-8",
    )
    assert run("study", csv_path)["added"] == 0
    assert initial["added"] == 8 and run("study", batch(rows))["added"] == 0
    assert run("profile")["patterns"][0]["repeated"]
    run("study", batch([dict(sample, value="flash")]), bad=True)
    run(
        "study",
        batch(
            [
                dict(sample, signal="rejected", id="no", note="glare"),
                dict(sample, signal="saved", id="save", placement="story"),
                dict(sample, signal="liked", id="life", occasion="personal"),
            ]
        ),
    )
    assert not run("profile")["rules"]
    assert len(run("profile")["patterns"]) == 3
    assert "PRIVATE" in str(run("profile", "--evidence", project="c"))
    assert "PRIVATE" not in str(run("profile", "--evidence", project="b"))
    assert not run("profile", manager="yael")["patterns"]
    run("study", batch([sample]), project="b")
    compared = run("signature", root / "b", root / "c")
    assert compared["brands_compared"] == 2 and "PRIVATE" not in str(compared)
    assert compared["candidates"][0]["brands_choosing"] == 2
    assert compared["candidates"][0]["brands_rejecting"] == 1
    run("preference", "visual", "light", "soft", "--reason", "quiet", "--across")
    run("preference", "visual", "light", "hard", "--reason", "PRIVATE")
    assert (
        run("resolve", "visual", "--element", "light", project="c")["active"][0][
            "observation"
        ]
        == "hard"
    )
    other = run("resolve", "visual", "--element", "light", project="b")
    assert "PRIVATE" not in str(other) and other["active"][0]["observation"] == "soft"
    assert not run("resolve", "visual", manager=None)["active"]
    run(
        "preference",
        "visual",
        "light",
        "blue",
        "--reason",
        "season",
        "--placement",
        "story",
    )
    assert (
        run("resolve", "visual", "--placement", "story")["active"][0]["observation"]
        == "blue"
    )
    run(
        "taste",
        "exception",
        "visual",
        "client",
        "red",
        "--job",
        "now",
        "--element",
        "light",
        manager=None,
    )
    assert [
        x["observation"] for x in run("resolve", "visual", "--job", "now")["active"]
    ] == ["red"]
    run("preference", "visual", "light", "fixed", "--reason", "no longer", "--retire")
    assert run("resolve", "visual")["active"][0]["observation"] == "soft"
    assert len(run("profile", "--history")["history"]) == 4
    run("predict", batch([{"id": "1", "channel": "visual", "choice": "A"}]), bad=True)
    predictions = [
        {"id": "unknown", "channel": c, "choice": "A"} for c in ["visual", "voice"]
    ]
    run(
        "predict",
        batch([{"id": "2", "channel": "visual", "choice": "B"}]),
        project="b",
        bad=True,
    )
    run("predict", batch(predictions))
    run("study", batch([dict(sample, id="unknown")]), project="b", bad=True)
    assert run("profile")["checks"][0]["waiting_for"] == {
        "unknown": ["visual", "voice"]
    }
    run("study", batch([dict(sample, id="unknown")]), bad=True)
    run("predict", batch(predictions), bad=True)
    run("score", batch(predictions[:1]), bad=True)
    scored = run("score", batch([predictions[0], dict(predictions[1], choice="B")]))
    assert scored["misses"][0]["channel"] == "voice"
    assert scored["visual"] == {"right": 1, "total": 1}
    assert scored["voice"] == {"right": 0, "total": 1}
    run("score", batch(predictions), bad=True)
    assert run("profile", project="c")["checks"][0]["voice"]["right"] == 0
    assert not run("profile", project="b")["checks"]
    assert not list((root / "a").rglob("*.sqlite*"))
    print("Verified study, deduplication, scope, revisions, isolation and blind checks")
