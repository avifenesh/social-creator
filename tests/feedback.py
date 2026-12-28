"""End-to-end file measurements, isolated profiles and a reviewer-blind ballot."""

import base64
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

repository = Path(__file__).resolve().parents[1]
if len(sys.argv) > 1:
    root = Path(sys.argv[1]).resolve() / ".social-creator"
    tool = [
        root
        / ("runtime/Scripts/python.exe" if os.name == "nt" else "runtime/bin/python"),
        root / "app/social.py",
    ]
else:
    tool = [sys.executable, repository / "app/lib/project.py"]


def run(*args, bad=False, client="one", owner="noa"):
    cmd = [*tool, "creative", *args]
    if args[0] in (
        "edit",
        "compare",
        "results",
        "vote",
        "prefer",
        "brief",
        "dismiss",
        "note",
        "retire",
    ):
        cmd += ["--manager", owner]
    if (
        args[0]
        in (
            "context",
            "edit",
            "compare",
            "results",
            "vote",
            "prefer",
            "brief",
            "dismiss",
            "note",
            "retire",
        )
        and client
    ):
        cmd += ["--brand", client]
    r = subprocess.run(
        cmd,
        cwd=work,
        env=env,
        capture_output=True,
        check=False,
        text=True,
        encoding="utf-8",
        timeout=80,
    )
    assert (r.returncode != 0) == bad and "Traceback" not in r.stderr, (cmd, r.stderr)
    if not bad:
        return json.loads(r.stdout)


with tempfile.TemporaryDirectory() as area:
    work = Path(area).resolve()
    env = dict(os.environ, HOME=str(work), USERPROFILE=str(work), PYTHONUTF8="1")
    env.pop("SOCIAL_CREATOR_PROFILES", None)
    first, second = work / "draft.txt", work / "approved.txt"
    first.write_text(
        "מה נשתנה השנה בפינת הקפה שלנו?\nלמה דווקא עכשיו?\n#secret_canary",
        encoding="utf-8",
    )
    second.write_text("ספל אחד.\nכל בוקר.", encoding="utf-8")
    # Confirm layout detection without depending on an image codec or OCR engine.
    test_bands = """import sys
sys.path.insert(0,sys.argv[1])
import edit_lens, numpy
img=numpy.random.default_rng(0).integers(0,255,(120,120,3),dtype=numpy.uint8)
assert edit_lens.moved_band(img,numpy.roll(img,-24,axis=0))==("20% strip at top","matching strip at bottom")
assert edit_lens.moved_band(img,img) is None
from pathlib import Path
from PIL import ImageDraw
still=edit_lens.photo(Path(sys.argv[2]))
w,h=still.size
changed=still.copy()
ImageDraw.Draw(changed).rectangle((w//3,h//3,w//2,4*h//10),fill="black")
assert edit_lens.crop_hint(still,changed) is None
from unittest.mock import patch
f,g=Path("a.mp4"),Path("b.mp4")
def samples(p,d):
    return numpy.full((2,120,120,3),255 if p==f else 0),d/120
with patch.object(edit_lens,"kind",return_value="video"),patch.object(edit_lens,"timeline",side_effect=[dict(duration=i,audio=False) for i in (45,40)]),patch.object(edit_lens,"frames",side_effect=samples):
    assert {c["element"] for c in edit_lens.inspect(f,g)["changes"]}=={"duration","opening"}

assert edit_lens.crop_hint(still,still.crop((w//8,h//8,7*w//8,7*h//8))) is not None
"""
    lib = root / "app/lib" if len(sys.argv) > 1 else repository / "app/lib"
    subprocess.run(
        [tool[0], "-c", test_bands, lib, repository / "docs/images/slide-1.jpg"],
        check=True,
        cwd=work,
        env=env,
        timeout=30,
    )
    measured = run("inspect", first, second)
    fields = {c["element"] for c in measured["changes"]}
    assert {
        "length",
        "lines",
        "opening",
        "tags",
    } <= fields and "secret_canary" not in str(measured)
    run("enable", "noa", "--host", "all")
    edit = [
        "edit",
        first,
        second,
        "--item",
        "s1",
        "--only",
        "lines",
        "--only",
        "opening",
    ]
    run(*edit, "--only", "unknown", bad=True)
    assert not run("context")["hints"]
    assert len(run(*edit)["saved_as_hints"]) == 2
    assert not run(*edit)["saved_as_hints"]
    run(*edit, owner="other", bad=True)
    assert not run("context", client="two")["hints"]
    assert not run("context", client=None)["hints"]
    assert not run("context", "--baseline")["hints"]
    assert not run("context")["rules"]
    assert len(run("context")["hints"]) == 2
    db = work / ".local/share/social-creator/profiles/manager-noa.sqlite3"
    assert (
        b"secret_canary" not in db.read_bytes() and b"draft.txt" not in db.read_bytes()
    )
    run("prefer", "voice", "opening", "direct")
    run("prefer", "voice", "opening", "question", client="two")
    run("prefer", "voice", "tone", "personal-only", "--personal", client=None)
    assert "question" in str(run("context", client="two")["rules"])
    assert "direct" in str(run("context")["rules"])
    brief = work / "brief1.json"
    run("brief", "--out", brief)
    assert "personal-only" not in brief.read_text() and "direct" in brief.read_text()
    run("brief", "--against", brief, "--out", work / "new.json", client="two", bad=True)
    run("retire", "voice", "opening")
    assert "opening" not in [x["element"] for x in run("context")["hints"]]
    assert "question" in str(run("context", client="two")["rules"])
    assert run("brief", "--against", brief, "--out", work / "new.json")["diff"]
    assert not run(*edit)["saved_as_hints"]
    run("use", "maya")
    assert not run("context")["hints"]
    run("use", "noa")
    run("pause")
    run(*edit, bad=True)
    run("resume")
    card = work / "vote.html"

    def compare(a, b, label, bad=False):
        return run(
            "compare",
            a,
            b,
            "--channel",
            "voice",
            "--element",
            "lines",
            "--out",
            card,
            "--item",
            label,
            bad=bad,
        )

    compare(first, second, "studied", True)
    x, y = work / "x.txt", work / "y.txt"
    x.write_text("Morning <script>test()</script>", encoding="utf-8")
    y.write_text("Morning cup.", encoding="utf-8")
    compare(x, y, "s1", True)
    card.write_text("existing", encoding="utf-8")
    compare(x, y, "test1", True)
    assert card.read_text() == "existing"
    card.unlink()
    result = compare(x, y, "test1")
    page = card.read_text(encoding="utf-8")
    assert (
        "x.txt" not in page
        and "personalized" not in page
        and "<script>test()" not in page
        and "&lt;script&gt;" in page
    )
    code = result["comparison"]
    assert (
        len(run("results")["pending"]) == 1
        and not run("results", client="two")["pending"]
    )
    run("edit", x, y, "--only", "length", "--item", "other", client="two", bad=True)
    run(
        "note",
        "voice",
        "line",
        "long",
        "--signal",
        "choose",
        "--item",
        "test1",
        client="two",
        bad=True,
    )
    run("vote", code, "A", client="two", bad=True)
    run("vote", code, "A", owner="other", bad=True)
    # Test-only oracle to exercise the miss path. Never used in a live vote.
    with sqlite3.connect(db) as con:
        key = con.execute(
            "SELECT personal FROM creative_pairs WHERE code=?", (code,)
        ).fetchone()[0]
    con.close()
    answer = run("vote", code, "B" if key == "A" else "A")
    assert answer["selected"] == "baseline" and not answer["rule_added"]
    run("vote", code, key, bad=True)
    assert run("results")["completed_by_channel"]["voice"]["baseline"] == 1
    assert "caution" in run("context")["hints"][0]
    assert "caution" in run("context", "--placement", "reel")["hints"][0]
    assert run("dismiss", "voice", "lines", "--placement", "cover")["dismissed"] == 1
    assert not run("context", "--placement", "cover")["hints"]
    assert run("context", "--placement", "reel")["hints"]
    assert run("context")["hints"][0]["excluded_placements"] == ["cover"]
    assert run("dismiss", "voice", "lines")["dismissed"] == 1
    assert not run("context")["hints"]
    for label in ("tie", "neither", "A", "B"):
        card.unlink()
        x.write_text("a " + label, encoding="utf-8")
        y.write_text("b " + label, encoding="utf-8")
        choice = run("vote", compare(x, y, label)["comparison"], label)
        assert (
            choice["selected"] == label
            if label in ("tie", "neither")
            else choice["selected"] in ("personalized", "baseline")
        )
    totals = run("results")["completed_by_channel"]["voice"]
    assert totals["total"] == 5 and totals["neither"] == totals["tie"] == 1
    photos = [repository / "docs/images" / f"slide-{n}.jpg" for n in range(1, 4)]
    assert len(run("look", *photos)["in_input_order"]) == 3
    assert run("inspect", photos[0], photos[0])["changes"] == []
    run(
        "compare",
        *photos[:2],
        "--channel",
        "visual",
        "--element",
        "crop",
        "--out",
        work / "photo.html",
        "--item",
        "pictures",
    )
    wavs = [work / "first.wav", work / "second.wav"]
    for count, path in enumerate(wavs, 1):
        with wave.open(str(path), "wb") as f:
            f.setparams((1, 2, 8000, 0, "NONE", ""))
            f.writeframes(bytes(16000 * count))
    run(
        "compare",
        *wavs,
        "--channel",
        "sound",
        "--element",
        "duration",
        "--out",
        work / "audio.html",
        "--item",
        "audio",
    )
    streams = re.findall(
        r'audio/flac;base64,([^"]+)', (work / "audio.html").read_text(encoding="utf-8")
    )
    assert len(streams) == 2
    # FLAC STREAMINFO stores the total number of samples in its low 36 bits.
    assert sorted(
        int.from_bytes(base64.b64decode(payload)[21:26], "big") & ((1 << 36) - 1)
        for payload in streams
    ) == [8000, 16000]
    if len(sys.argv) > 1:
        clip = root / "example/sample.mp4"
        assert run("look", clip)["in_input_order"][0]["frames"]
        assert run("inspect", clip, clip)["changes"] == []
    print(
        "Verified actual files, consent, retirement, brand scope, isolated baseline, blind cards, answers and lost votes"
    )
