"""Portable entry point. Keep tools and settings scoped to this invocation."""

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import nodejs_wheel

APP = Path(__file__).resolve().parent
ROOT = APP.parent
DATA = ROOT / "data"
LIB = APP / "lib"
FF = APP / "vendor/ffmpeg-skill/scripts"
WIN = os.name == "nt"
EXE = ".exe" if WIN else ""
BIN = "Scripts" if WIN else "bin"
NODEHOME = Path(nodejs_wheel.__file__).parent
NODE = next(
    p
    for p in [NODEHOME / "node.exe", NODEHOME / "bin/node.exe", NODEHOME / "bin/node"]
    if p.is_file()
)
PY = Path(sys.executable)
ME = [PY, APP / "social.py"]
FFMPEG = ROOT / "tools" / ("ffmpeg" + EXE)
env = os.environ
env.update(
    P=str(APP),
    C=str(DATA),
    M=str(DATA / "models"),
    F=str(FF),
    HF_HUB_DISABLE_IMPLICIT_TOKEN="1",
    HF_HUB_OFFLINE="1",
    TRANSFORMERS_OFFLINE="1",
    PYTHONDONTWRITEBYTECODE="1",
    PYTHONUTF8="1",
    U2NET_HOME=str(DATA / "models"),
    HYPERFRAMES_NO_TELEMETRY="1",
    DO_NOT_TRACK="1",
    PLAYWRIGHT_BROWSERS_PATH=str(DATA / "browsers"),
    NODE_PATH=str(APP / "node_modules"),
    PYTHONNOUSERSITE="1",
)
if (ROOT / "browser.txt").is_file():
    env["SOCIAL_BROWSER"] = (ROOT / "browser.txt").read_text(encoding="utf-8").strip()
env["PATH"] = os.pathsep.join(
    [
        str(ROOT / "tools"),
        str(NODE.parent),
        str(PY.parent),
        str(APP / "node_modules/.bin"),
        env.get("PATH", ""),
    ]
)
env["SOCIAL_STABILIZER"] = (
    "vidstab"
    if json.loads((ROOT / "filters.json").read_text())["vidstab"]
    else "deshake"
)
for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    env.setdefault(k, "4")


def data(f):
    return json.loads(f.read_text(encoding="utf-8"))


def binary(kit, cmd="python"):
    return ROOT / kit / BIN / (cmd + EXE)


def capture(cmd, timeout=120):
    x = subprocess.run(
        cmd, capture_output=True, encoding="utf-8", errors="replace", timeout=timeout
    )
    if x.returncode:
        raise RuntimeError((x.stderr + x.stdout)[-1200:])
    return x.stdout


def health():
    report = data(ROOT / "report.json")
    choices = report.get("components", {})
    result = {"status": report.get("status"), "components": choices, "checks": {}}
    tests = result["checks"]
    tests["skill files"] = len(report["skills"]) == 7 and all(
        (Path(d) / n / "SKILL.md").is_file()
        for n in report["skills"]
        for d in report["locations"]
    )
    tools = json.loads(capture([*ME, "doctor", "--json"]))
    tests["FFmpeg commands"] = len(tools["tools"]) == 42 and tools["ok"]
    result["stabilizer"] = env["SOCIAL_STABILIZER"]
    tests["capabilities"] = (
        len(list(csv.DictReader((LIB / "capabilities.csv").open(encoding="utf-8-sig"))))
        == 72
    )
    tests["FFmpeg and ffprobe"] = all(
        bool(capture([ROOT / "tools" / (n + EXE), "-version"]))
        for n in ("ffmpeg", "ffprobe")
    )
    tests["layout"] = bool(
        capture(
            [
                NODE,
                "-e",
                "for (const n of ['sharp','gsap','playwright','remotion','@remotion/renderer','@remotion/bundler']) require(n); console.log('ok')",
            ]
        )
    )
    tests["HyperFrames"] = bool(
        capture(
            [NODE, APP / "node_modules/hyperframes/bin/hyperframes.mjs", "--version"]
        )
    )
    tests["last render"] = bool(report.get("test")) and all(
        (ROOT / "example" / f).is_file() for f in ["card/01.png", "sample.mp4"]
    )
    tests["source files"] = all(
        (APP / f).is_file()
        for f in ["lib/project.py", "lib/studio.py", "lib/layout.cjs", "fonts/plex.ttf"]
    )
    if report["profile"] == "full":
        tests["full installation"] = all(
            name in choices
            for name in (
                "editor",
                "ocr",
                "tracking and repair",
                "cutout",
                "transcription",
                "English transcription",
                "Hebrew transcription",
                "speaker detection",
                "speech cleanup and stems",
                "Blender",
                "local generation and tracking libraries",
                "object masks",
                "image generation",
                "video generation",
                "Runway SDK only",
            )
        )
        for key, folder in zip(
            [
                "ivrit-ai/whisper-large-v3-turbo-ct2",
                "Systran/faster-whisper-base.en",
                "facebook/sam2.1-hiera-tiny",
                "stable-diffusion-v1-5/stable-diffusion-v1-5",
                "ByteDance/AnimateDiff-Lightning",
            ],
            ["he", "en", "sam", "sd", "motion"],
        ):
            files = data(APP / "models.json")[key][1]
            tests[folder + " model"] = all(
                (DATA / "models" / folder / k).is_file()
                and (DATA / "models" / folder / k).stat().st_size == v[1]
                for k, v in files.items()
            )
        for name, base in [("speech cleanup", "sound"), ("Blender", "blender")]:
            tests[name] = binary(base).is_file()
        tests["OCR, speaker and audio models"] = all(
            (
                DATA
                / (
                    "audio"
                    if name.startswith("UVR") or name.endswith(".json")
                    else "models"
                )
                / name
            ).is_file()
            for name in data(APP / "assets.json")
        )
    result["ok"] = (
        report["status"] == "ready"
        and all(tests.values())
        and all(v == "ready" for v in choices.values())
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 2


def selftest():
    from PIL import Image

    with tempfile.TemporaryDirectory(prefix="check-", dir=ROOT) as td:
        d = Path(td)
        page = d / "card.html"
        font = (APP / "fonts/plex.ttf").as_uri()
        page.write_text(
            """<!doctype html><html dir="rtl" lang="he"><meta charset="utf-8"><style>
@font-face{font-family:he;src:url('"""
            + font
            + """')}*{box-sizing:border-box}body{margin:0}
article{width:720px;height:900px;background:#fcf6ec;color:#103d3b;font:32px he,sans-serif;padding:64px}
header{border-top:4px solid;padding-top:16px}strong{display:block;font-size:84px;line-height:1.08;letter-spacing:-2px;margin-top:65px}
i{display:block;background:#cce8d5;width:100%;height:291px;border-radius:180px 180px 0 0;margin:36px 0 22px;position:relative;overflow:hidden}
i:after{content:'';position:absolute;width:260px;height:260px;right:90px;bottom:-57px;background:#eb632e;border-radius:50%}</style>
<article data-card><header data-check>בדיקת עריכה • דוגמה</header><strong data-check>רגע אחד<br>מתוך הצילומים</strong><i></i><div data-check>הטיוטה הראשונה מוכנה לבדיקה.</div></article>""",
            encoding="utf-8",
        )
        capture([*ME, "cards", page, d / "card", "720", "900"])
        img = d / "card/01.png"
        with Image.open(img) as v:
            if v.size != (720, 900) or v.convert("L").getextrema()[0] > 100:
                raise ValueError("Card render failed")
        capture(
            [
                FFMPEG,
                "-loglevel",
                "error",
                "-loop",
                "1",
                "-framerate",
                "24",
                "-i",
                img,
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=48000:cl=stereo",
                "-t",
                "2",
                "-vf",
                "scale=360:450,fade=t=in:d=0.25,format=yuv420p",
                "-threads",
                "2",
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                d / "sample.mp4",
            ]
        )
        info = json.loads(capture([*ME, "ff", "probe", d / "sample.mp4"]))
        if not (
            info.get("video")
            and info.get("audio")
            and 1.9 <= float(info["duration"]) <= 2.1
        ):
            raise ValueError("Video probe failed")
        pr = d / "project"
        capture([*ME, "init", pr, "דוגמה מקומית", "--brand", "דוגמה"])
        capture(
            [
                *ME,
                "ingest",
                pr,
                img,
                d / "sample.mp4",
                "--use",
                "cleared",
                "--evidence",
                "Bundled starter artwork",
            ]
        )
        src = data(pr / "sources.json")[-1]
        if not src["contact"] or not (pr / src["contact"]).is_file():
            raise ValueError("Missing contact sheet")
        capture(
            [*ME, "taste", pr, "candidate", "example", "demo only", "Light background"]
        )
        capture([*ME, "select", pr, src["id"], "0.2", "1.8", "Inspect middle of shot"])
        capture([*ME, "preflight", pr])
        example = ROOT / "example"
        for folder in (example, example / "card"):
            if folder.is_symlink():
                raise ValueError("Sample folder is a link: " + str(folder))
            folder.mkdir(exist_ok=True)
        for name in ("card/01.png", "sample.mp4", "card.html"):
            dest = example / name
            if dest.is_symlink() or (dest.exists() and not dest.is_file()):
                raise ValueError("Unrelated example path preserved: " + str(dest))
            if not dest.exists():
                with (d / name).open("rb") as inp, dest.open("xb") as out:
                    shutil.copyfileobj(inp, out)
    print(
        json.dumps(
            {
                "hebrew_card": "720x900",
                "video": "360x450",
                "seconds": info["duration"],
                "audio": "silent AAC test track",
                "ingest": True,
                "taste": True,
                "selects": True,
            }
        )
    )
    return 0


def main():
    cmd, *rest = sys.argv[1:] or ["--help"]
    if cmd == "health":
        return health()
    if cmd == "selftest":
        return selftest()
    if cmd == "ocr":
        import tesserocr
        from PIL import Image

        if len(rest) != 1:
            raise SystemExit("ocr IMAGE")
        with tesserocr.PyTessBaseAPI(path=str(DATA / "models"), lang="heb+eng") as api:
            api.SetImage(Image.open(rest[0]))
            print(api.GetUTF8Text())
        return 0
    if cmd == "ff":
        if (
            not rest
            or not re.fullmatch("[a-z]+", rest[0])
            or not (FF / (rest[0] + ".py")).is_file()
        ):
            raise SystemExit("Use tools to see the list of FFmpeg commands.")
        tool, *rest = rest
        run = [PY, FF / (tool + ".py"), *rest]
    elif cmd in ["asr", "diarize", "cutout", "track", "follow", "restore"]:
        run = [PY, LIB / "studio.py", cmd, *rest]
    elif cmd in ["illustrate", "retouch"]:
        run = [PY, LIB / "image.py", cmd, *rest]
    elif cmd in ["mask", "generate"]:
        run = [PY, LIB / (cmd + ".py"), *rest]
    elif cmd in ["motion", "cards", "capture"]:
        run = [NODE, LIB / "layout.cjs", cmd, *rest]
    elif cmd == "sequence":
        run = [binary("blender"), LIB / "sequence.py", *rest]
    elif cmd == "blender":
        run = [binary("blender"), *rest]
    elif cmd == "doctor":
        run = [PY, FF / "_contract.py", "doctor", *rest]
    elif cmd == "mcp":
        run = [PY, FF.parent / "mcp/server.py", *rest]
    elif cmd == "enhance":
        run = [
            binary("sound", "deep-filter-py"),
            "--model-base-dir",
            DATA / "models/DeepFilterNet3",
            *rest,
        ]
    elif cmd == "separate":
        run = [
            binary("sound", "audio-separator"),
            "--model_file_dir",
            DATA / "audio",
            "-m",
            "UVR-MDX-NET-Inst_HQ_5.onnx",
            *rest,
        ]
    elif cmd == "hf":
        run = [NODE, APP / "node_modules/hyperframes/bin/hyperframes.mjs", *rest]
    elif cmd == "node":
        run = [NODE, *rest]
    elif cmd == "python":
        run = [PY, *rest]
    else:
        run = [PY, LIB / "project.py", cmd, *rest]
    if not Path(run[0]).is_file():
        raise SystemExit(
            "This component is unavailable. See " + str(ROOT / "report.json")
        )
    return subprocess.call(run)


if __name__ == "__main__":
    sys.exit(main())
