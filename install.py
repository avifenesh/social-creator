"""Per-user installer. Use setup.sh or setup.ps1 from the unpacked folder."""

import argparse
import base64
import hashlib
import json
import os
import platform
import re
import runpy
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from time import monotonic

VERSION = "v1.4.0"
PREVIOUS = {
    "2137c2c9e5b293676dc8ffc4c6fd43b14d282dbab02265a83fb5a3099f352049": "v1.3.1-manifest.json",
    "4f08d61c750cc409a2941a7b9fc74119180af2d3e831f1a87b6a4461592219aa": "v1.3-manifest.json",
    "9677734585865a0511e339a0e46775665a6764361eace9025c76bba6273d3d71": "v1.2-manifest.json",
    "df2221f1435e4c3b88e5b4c3a8c1ef58115ddbd23b27a2277c4bce67396ea5b5": "v1.1-manifest.json",
}
LEGACY = "9d8d3154650e67e074a7da532d372aa9ccb4146ca5e63dd68872f57508eaef90"
SRC = Path(__file__).resolve().parent
WIN = os.name == "nt"
PREVIOUS[LEGACY] = "v1-manifest.json"
SUFFIX = ".exe" if WIN else ""
B = "Scripts" if WIN else "bin"
OS = {"Darwin": "mac", "Windows": "win", "Linux": "linux"}[platform.system()]
CPU = platform.machine().lower()
if CPU not in ("arm64", "aarch64", "amd64", "x86_64"):
    raise SystemExit("A 64-bit x86 or ARM host is required")
HOST = OS + ("arm64" if CPU in ("arm64", "aarch64") else "64")
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--uv", default="uv")
parser.add_argument("--profile", choices=["full", "core"], default="full")
parser.add_argument(
    "--home",
    type=Path,
    default=Path.home(),
    help="Alternate test home. Does not change the OS account.",
)
parser.add_argument(
    "--agent",
    choices=["all", "agy", "both", "codex", "claude", "custom"],
    default="both",
)
parser.add_argument("--skills-dir", type=Path, help="For a custom skills host")
parser.add_argument(
    "--learn",
    metavar="ID",
    help="Enable continuous creative memory for this agent with a manager ID or auto",
)
parser.add_argument("--plan", action="store_true")
change = parser.add_mutually_exclusive_group()
change.add_argument(
    "--upgrade",
    action="store_true",
    help="Upgrade a managed v1.0.0, v1.1.0, v1.2.0, v1.3.0 or v1.3.1 installation or resume an interrupted upgrade",
)
change.add_argument(
    "--rollback",
    action="store_true",
    help="Restore the prior managed program and skill files",
)
args = parser.parse_args()
HOME = args.home.absolute()
ROOT = HOME / ".social-creator"
APP = ROOT / "app"
CACHE = ROOT / "data"
V = ROOT / "runtime"
PY = V / B / ("python" + SUFFIX)
ENV = dict(
    os.environ,
    PYTHONUTF8="1",
    PYTHONDONTWRITEBYTECODE="1",
    HF_HUB_DISABLE_IMPLICIT_TOKEN="1",
    HYPERFRAMES_NO_TELEMETRY="1",
    DO_NOT_TRACK="1",
    UV_HTTP_TIMEOUT="180",
    PLAYWRIGHT_BROWSERS_PATH=str(CACHE / "browsers"),
)
for name in [
    "VIRTUAL_ENV",
    "CONDA_PREFIX",
    "PYTHONHOME",
    "PYTHONPATH",
    "NODE_PATH",
    "NODE_OPTIONS",
    "UV_PROJECT_ENVIRONMENT",
]:
    ENV.pop(name, None)
SKILLS = [
    f.name
    for f in sorted((SRC / "app" / "skills").iterdir())
    if (f / "SKILL.md").is_file()
]
TARGETS = []
AGY = HOME / ".gemini/config/skills"
if args.agent in ("codex", "both", "all"):
    TARGETS.append(HOME / ".agents/skills")
if args.agent in ("claude", "both", "all"):
    TARGETS.append(HOME / ".claude/skills")
if args.agent in ("agy", "all"):
    TARGETS.append(AGY)
if args.agent == "custom":
    if not args.skills_dir:
        parser.error("--agent custom requires --skills-dir")
    TARGETS.append(args.skills_dir.absolute())


def read(f):
    return json.loads(f.read_text(encoding="utf-8"))


def sha(f):
    with f.open("rb") as h:
        return hashlib.file_digest(h, "sha256").hexdigest()


def say(*a):
    print(*a, flush=True)


def check(cond, msg):
    if not cond:
        raise RuntimeError(msg)


def write(f, text):
    f.parent.mkdir(exist_ok=True, parents=True)
    if f.is_symlink():
        raise RuntimeError("Refusing to replace link " + str(f))
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=f.parent, delete=False
    ) as h:
        h.write(text)
    Path(h.name).replace(f)


def run(cmd, timeout=500, cwd=None):
    r = subprocess.run(
        [str(x) for x in cmd],
        env=ENV,
        cwd=cwd or ROOT,
        capture_output=True,
        timeout=timeout,
    )
    detail = (r.stdout + r.stderr).decode("utf-8", "replace")
    if r.returncode:
        raise RuntimeError(
            Path(cmd[0]).name + " returned " + str(r.returncode) + "\n" + detail[-1400:]
        )
    return r.stdout.decode("utf-8", "replace").strip()


def fetch(target, url, digest):
    if target.is_file() and sha(target) == digest:
        return
    check(
        url.startswith("https://") and re.fullmatch("[a-f0-9]{64}", digest),
        "Invalid download record",
    )
    target.parent.mkdir(exist_ok=True, parents=True)
    if target.is_symlink():
        raise RuntimeError("Unexpected link " + str(target))
    for attempt in range(3):
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as f:
                tmp = Path(f.name)
                with urllib.request.urlopen(
                    urllib.request.Request(
                        url, headers={"User-Agent": "SocialCreator-Setup/1.0"}
                    ),
                    timeout=100,
                ) as r:
                    check(
                        r.url.startswith("https://"),
                        "Only HTTPS downloads are supported",
                    )
                    start = monotonic()
                    while chunk := r.read(1024 * 1024):
                        check(
                            monotonic() - start < 600,
                            "Timed out downloading " + target.name,
                        )
                        f.write(chunk)
            check(sha(tmp) == digest, "Checksum did not match for " + target.name)
            tmp.replace(target)
            return
        except Exception as exc:
            if tmp:
                tmp.unlink(missing_ok=True)
            if attempt == 2:
                raise RuntimeError(
                    "Download failed for "
                    + target.name
                    + " from "
                    + url.split("/")[2]
                    + " ("
                    + str(exc)[:165]
                    + ")"
                ) from exc


def extract(f, names, dest):
    result = set()
    iszip = zipfile.is_zipfile(f)
    with zipfile.ZipFile(f) if iszip else tarfile.open(f) as archive:
        for member in archive.infolist() if iszip else archive.getmembers():
            path = member.filename if iszip else member.name
            if member.is_dir() if iszip else not member.isfile():
                continue
            leaf = path.rsplit("/", 1)[-1]
            if names is not None and leaf not in names:
                continue
            rel = Path(leaf if names else path)
            check(
                not rel.is_absolute() and ".." not in rel.parts and not rel.drive,
                "Invalid archive member",
            )
            out = dest / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            check(out.resolve().is_relative_to(dest.resolve()), "Invalid destination")
            with (
                archive.open(member) if iszip else archive.extractfile(member) as raw,
                out.open("wb") as h,
            ):
                shutil.copyfileobj(raw, h)
            if names:
                out.chmod(0o755)
            result.add(leaf)
    if names:
        check(names == result, "Missing program in " + f.name)


def verified():
    files = read(SRC / "manifest.json")
    actual = {
        f.relative_to(SRC).as_posix()
        for f in (SRC / "app").rglob("*")
        if f.is_file() and f.name != ".DS_Store" and "__pycache__" not in f.parts
    }
    check(
        actual == {k for k in files if k.startswith("app/")},
        "Incomplete package or extra code in app. Fetch a clean copy of the tagged release.",
    )
    for file, h in files.items():
        f = SRC / file
        check(
            f.resolve().is_relative_to(SRC)
            and f.is_file()
            and not f.is_symlink()
            and sha(f) == h,
            "Package changed: " + file,
        )
    check(len(SKILLS) == 7, "Incomplete skill set")
    check(sha(SRC / "v1-manifest.json") == LEGACY, "Unexpected compatibility manifest")
    check(
        sha(SRC / "v1.1-manifest.json")
        == "4b6dfb24cec2ab7cd5a597fcc70455cd0363b2000c53e61a2a02f067b1440792",
        "Unexpected v1.1 compatibility manifest",
    )
    check(
        sha(SRC / "v1.2-manifest.json")
        == "284f240eee15a497dd2ce4d6d397c63a2b3e58396a0ed988183e272d98013b8a",
        "Unexpected v1.2 compatibility manifest",
    )
    check(
        sha(SRC / "v1.3-manifest.json")
        == "a3691387bc735ed795aeabddbf1f409201c7ce7873c165a8cf436a8a5c117f6d",
        "Unexpected v1.3 compatibility manifest",
    )
    check(
        sha(SRC / "v1.3.1-manifest.json")
        == "744b1368af15af82f2dc707c01c1ff0dc958deee5e9de8656731e78312b744cf",
        "Unexpected v1.3.1 compatibility manifest",
    )
    payload = {k: v for k, v in files.items() if k.startswith("app/")}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


LAUNCHER = ROOT / ("social-edit.cmd" if WIN else "social-edit")
LAUNCHER_TEXT = (
    '@echo off\n"%~dp0runtime\\Scripts\\python.exe" -X utf8 "%~dp0app\\social.py" %*\nexit /b %errorlevel%\n'
    if WIN
    else '#!/bin/sh\nset -eu\nr=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)\nexec "$r/runtime/bin/python" -X utf8 "$r/app/social.py" "$@"\n'
)


def verify_target(release):
    if ROOT.is_symlink() or (
        ROOT.exists()
        and (
            not (ROOT / "managed.txt").is_file()
            or (ROOT / "managed.txt").read_text().strip() != release
        )
    ):
        raise RuntimeError(
            "Existing installation or unrelated files at "
            + str(ROOT)
            + ". No changes made. Keep the existing folder and report the conflict."
        )
    if LAUNCHER.is_symlink() or LAUNCHER.exists():
        check(
            not LAUNCHER.is_symlink()
            and LAUNCHER.is_file()
            and LAUNCHER.read_bytes() == LAUNCHER_TEXT.encode(),
            "Existing launcher preserved at " + str(LAUNCHER),
        )
    for d in TARGETS:
        for name in SKILLS:
            f = d / name
            if f.is_symlink() or f.exists():
                check(
                    not f.is_symlink()
                    and (f / ".social-creator").is_file()
                    and (f / ".social-creator").read_text().strip() == release,
                    "Existing skill preserved at "
                    + str(f)
                    + ". Install with --agent custom --skills-dir NEW_FOLDER or use the existing installation.",
                )
                for rel, expected in skill_content(name).items():
                    verify_plain(f / rel, d)
                    check(
                        (f / rel).is_file() and (f / rel).read_bytes() == expected,
                        "Edited skill preserved: " + str(f / rel),
                    )


def skill_content(name, source=SRC):
    import shlex

    base = source / "app/skills" / name
    if WIN:
        var = "$S='" + str(ROOT / "social-edit.cmd").replace("'", "''") + "'"
        call = "& $S"
    else:
        var = "S=" + shlex.quote(str(ROOT / "social-edit"))
        call = '"$S"'
    return {
        f.relative_to(base): f.read_text(encoding="utf-8")
        .replace("@@SET@@", var)
        .replace("@@CALL@@", call)
        .replace("@@REPORT@@", str(ROOT / "report.json"))
        .encode()
        for f in base.rglob("*")
        if f.is_file() and f.suffix in (".md", ".yaml")
    }


def register(release):
    for d in TARGETS:
        d.mkdir(exist_ok=True, parents=True)
        for name in SKILLS:
            folder = d / name
            if folder.exists():
                continue
            temp = Path(tempfile.mkdtemp(prefix=".social-install-", dir=d))
            for rel, content in skill_content(name).items():
                f = temp / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(content)
            (temp / ".social-creator").write_text(release)
            temp.rename(folder)
    for d in TARGETS:
        for name in SKILLS:
            for rel, data in skill_content(name).items():
                check(
                    (d / name / rel).read_bytes() == data,
                    "Skill registration incomplete",
                )


def venv(path, version):
    py = path / B / ("python" + SUFFIX)
    if not py.is_file():
        run(
            [
                args.uv,
                "venv",
                "--no-config",
                "--managed-python",
                "--python",
                version,
                path,
            ]
        )
    return py


def pip(py, *deps, torch=False):
    extra = ["--torch-backend", "cpu"] if torch and OS != "mac" else []
    run(
        [args.uv, "pip", "install", "--no-config", "--python", py, *extra, *deps],
        timeout=1100,
    )


def media():
    url, h = read(APP / "ffmpeg.json")[HOST]
    f = CACHE / "ffmpeg.archive"
    fetch(f, url, h)
    extract(f, {"ffmpeg" + SUFFIX, "ffprobe" + SUFFIX}, ROOT / "tools")
    ENV["PATH"] = (
        str(ROOT / "tools") + os.pathsep + str(V / B) + os.pathsep + ENV["PATH"]
    )
    run([ROOT / "tools" / ("ffprobe" + SUFFIX), "-version"])
    filters = run([ROOT / "tools" / ("ffmpeg" + SUFFIX), "-hide_banner", "-filters"])
    check(
        all(key in filters for key in ("subtitles", "loudnorm", "scale", "deshake")),
        "FFmpeg lacks required filters",
    )
    write(
        ROOT / "filters.json",
        json.dumps(
            {"vidstab": "vidstabdetect" in filters and "vidstabtransform" in filters}
        ),
    )


def layouts():
    node, npm = read_node()
    ENV["PATH"] = str(Path(node).parent) + os.pathsep + ENV["PATH"]
    run(
        [
            node,
            npm,
            "ci",
            "--no-fund",
            "--no-audit",
            "--ignore-scripts",
            "--include=optional",
        ],
        cwd=APP,
    )
    try:
        run(
            [
                node,
                APP / "node_modules/playwright/cli.js",
                "install",
                "chromium",
                "--no-shell" if OS == "mac" else "--only-shell",
            ],
            cwd=APP,
        )
    except Exception:
        candidates = [
            shutil.which(x)
            for x in ["chromium", "chromium-browser", "google-chrome", "msedge"]
        ]
        candidates += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
        if WIN:
            for k in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
                if os.getenv(k):
                    candidates.extend(
                        [
                            os.path.join(
                                os.environ[k], r"Google\Chrome\Application\chrome.exe"
                            ),
                            os.path.join(
                                os.environ[k], r"Microsoft\Edge\Application\msedge.exe"
                            ),
                        ]
                    )
        chosen = next((v for v in candidates if v and Path(v).is_file()), None)
        if not chosen:
            raise
        write(ROOT / "browser.txt", chosen)


def read_node():
    return json.loads(
        run(
            [
                PY,
                "-c",
                """import nodejs_wheel, pathlib,json,os
p=pathlib.Path(nodejs_wheel.__file__).parent
n=next(k for k in [p/'node.exe',p/'bin/node',p/'bin/node.exe'] if k.is_file())
m=next(k for k in [p/'lib/node_modules/npm/bin/npm-cli.js',p/'node_modules/npm/bin/npm-cli.js'] if k.is_file())
print(json.dumps([str(n),str(m)]))""",
            ]
        )
    )


def asset(name):
    f = (
        CACHE
        / ("audio" if name.startswith("UVR") or name.endswith(".json") else "models")
        / name
    )
    fetch(f, *read(APP / "assets.json")[name])
    return f


def model(key, sub):
    rev, files = read(APP / "models.json")[key]
    for rel, (h, size) in files.items():
        f = CACHE / "models" / sub / rel
        fetch(
            f,
            "https://huggingface.co/"
            + key
            + "/resolve/"
            + rev
            + "/"
            + rel
            + "?download=true",
            h,
        )


def group(label, *funcs):
    say("Checking", label)
    try:
        for fn in funcs:
            fn()
        report["components"][label] = "ready"
    except Exception as e:
        report["components"][label] = str(e)[:1500]
        say("Unavailable:", label, str(e)[-330:])
    record()


def record():
    write(ROOT / "report.json", json.dumps(report, indent=2, ensure_ascii=False) + "\n")


def voice():
    py = venv(ROOT / "sound", "3.11")
    pip(
        py,
        "numpy==1.26.4",
        "torch==2.8.0",
        "torchaudio==2.8.0",
        "torchvision==0.23.0",
        "deepfilternet==0.5.6",
        "audio-separator==0.30.2",
        "onnxruntime>=1.18",
        "soundfile",
        "setuptools<81",
        torch=True,
    )
    extract(asset("DeepFilterNet3.zip"), None, CACHE / "models")
    check(
        (CACHE / "models/DeepFilterNet3/config.ini").is_file(),
        "DeepFilterNet model missing",
    )
    for name in (
        "UVR-MDX-NET-Inst_HQ_5.onnx",
        "vr_model_data.json",
        "mdx_model_data.json",
        "download_checks.json",
    ):
        asset(name)
    run([py, "-c", "import df, audio_separator, torchaudio, onnxruntime"])


def blender():
    py = venv(ROOT / "blender", "3.11")
    pip(py, "bpy==5.0.1", "numpy==1.26.4")
    run([py, "-c", "import bpy; print(bpy.app.version_string)"])


def vision():
    pip(
        PY,
        "torch==2.16.0",
        "torchvision==0.29.2",
        "transformers==5.27.1",
        "diffusers==0.43.0",
        "accelerate==1.16.0",
        "safetensors>=0.6",
        torch=True,
    )
    run(
        [
            PY,
            "-c",
            "from transformers import Sam2VideoModel,Sam2VideoProcessor; from diffusers import StableDiffusionPipeline, AnimateDiffPipeline, MotionAdapter",
        ]
    )


def speakers():
    pip(PY, "sherpa-onnx==2.0.4")
    asset("speaker.onnx")
    f = asset("vad.tbz")
    extract(f, {"model.onnx"}, CACHE / "models/sherpa-onnx-pyannote-segmentation-3-0")
    run([PY, "-c", "import sherpa_onnx"])


def transcribe():
    pip(PY, "faster-whisper==1.2.1", "soundfile>=0.13", "scipy>=1.13", "av==18.1.1")
    run([PY, "-c", "import faster_whisper, soundfile, scipy.signal"])


def ocr():
    pip(PY, "tesserocr>=2.8,<3")
    asset("heb.traineddata")
    asset("eng.traineddata")
    check(
        "רגע" in run([PY, APP / "social.py", "ocr", ROOT / "example/card/01.png"]),
        "Could not read the Hebrew test card",
    )


def install(release):
    verify_target(release)
    say(HOST, args.profile, "→", ROOT)
    for d in TARGETS:
        say("Skill folder", d)
    if args.plan:
        return
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not (ROOT / "managed.txt").exists():
        write(ROOT / "managed.txt", release)
    with tempfile.TemporaryDirectory(dir=ROOT) as td:
        staging = Path(td) / "app"
        if not APP.exists():
            shutil.copytree(
                SRC / "app",
                staging,
                ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"),
            )
            staging.rename(APP)
        else:
            for f, h in read(SRC / "manifest.json").items():
                if f.startswith("app/"):
                    verify_plain(ROOT / f, ROOT)
                    check(
                        sha(ROOT / f) == h,
                        "Edited program preserved at " + str(ROOT / f),
                    )
    report.update(
        {
            "edition": release,
            "version": VERSION,
            "manifest": sha(SRC / "manifest.json"),
            "python": run([PY, "--version"]).strip() if PY.is_file() else None,
            "host": HOST,
            "profile": args.profile,
            "components": {},
            "skills": [],
            "locations": [str(x) for x in TARGETS],
            "status": "installing",
        }
    )
    record()
    say("Preparing the editor, FFmpeg, Node and browser")
    venv(V, "3.12")
    pip(
        PY,
        "pillow>=11,<14",
        "av==18.1.1",
        "nodejs-wheel==24.19.0",
        "numpy>=1.26,<3",
        "certifi",
        "pyyaml",
    )
    report["python"] = run([PY, "--version"]).strip()
    media()
    layouts()
    if not LAUNCHER.exists():
        with LAUNCHER.open("x", encoding="utf-8", newline="\n") as out:
            out.write(LAUNCHER_TEXT)
        if not WIN:
            LAUNCHER.chmod(0o755)
    say("Running a Hebrew card, audio, video and project test")
    proof = run([PY, APP / "social.py", "selftest"])
    report["test"] = json.loads(proof)
    register(release)
    report["skills"] = SKILLS
    report["components"]["editor"] = "ready"
    record()
    if args.profile == "full":
        group("ocr", ocr)
        group(
            "tracking and repair",
            lambda: pip(PY, "opencv-contrib-python-headless==5.1.0.95"),
            lambda: run([PY, "-c", "import cv2;cv2.TrackerCSRT_create()"]),
        )
        group(
            "cutout",
            lambda: pip(PY, "rembg[cpu]==2.0.98"),
            lambda: asset("u2netp.onnx"),
            lambda: run([PY, "-c", "import rembg"]),
        )
        group("transcription", transcribe)
        if report["components"]["transcription"] == "ready":
            group(
                "English transcription",
                lambda: model("Systran/faster-whisper-base.en", "en"),
            )
            group(
                "Hebrew transcription",
                lambda: model("ivrit-ai/whisper-large-v3-turbo-ct2", "he"),
            )
        group("speaker detection", speakers)
        group("speech cleanup and stems", voice)
        group("Blender", blender)
        group("local generation and tracking libraries", vision)
        if report["components"]["local generation and tracking libraries"] == "ready":
            group("object masks", lambda: model("facebook/sam2.1-hiera-tiny", "sam"))
            group(
                "image generation",
                lambda: model("stable-diffusion-v1-5/stable-diffusion-v1-5", "sd"),
            )
            group(
                "video generation",
                lambda: model("ByteDance/AnimateDiff-Lightning", "motion"),
            )
        group(
            "Runway SDK only",
            lambda: pip(PY, "runwayml==5.32.0"),
            lambda: run([PY, "-c", "import runwayml"]),
        )
    report["test"] = json.loads(run([PY, APP / "social.py", "selftest"]))
    failures = [k for k, v in report["components"].items() if v != "ready"]
    report["status"] = "partial" if failures else "ready"
    record()
    if not failures:
        checks = json.loads(run([PY, APP / "social.py", "health"]))
        check(checks["ok"], "Health check failed")
        report["health"] = checks["checks"]
        report["stabilization"] = checks["stabilizer"]
        record()
    say(
        "Status",
        report["status"],
        "Example",
        ROOT / "example",
        "Report",
        ROOT / "report.json",
    )
    for d in TARGETS:
        prefix = (
            "/social-creator"
            if d in (HOME / ".claude/skills", AGY)
            else "$social-creator"
            if d == HOME / ".agents/skills"
            else "social-creator"
        )
        say(
            "First job in a fresh session",
            prefix,
            "Compare two openings and stop for my selection.",
        )
    say(
        "Registered on disk. Verify skill discovery and a real first job inside your agent."
    )
    if failures:
        raise SystemExit(2)


# These releases share the same runtime layout, dependency set and launcher. Keep
# model caches and every user project in place. Stage only owned program files.
def payload(folder):
    return {
        name: value
        for name, value in read(SRC / folder).items()
        if name.startswith("app/")
    }


def registrations(base, edition):
    for folder in TARGETS:
        for name in SKILLS:
            path = folder / name
            for rel, content in skill_content(name, base).items():
                yield path / rel, content
            yield path / ".social-creator", edition.encode()


def verify_plain(path, base):
    while path != base:
        check(
            path.is_relative_to(base) and not path.is_symlink(),
            "Preserving link or foreign path: " + str(path),
        )
        path = path.parent


def content(path):
    return path.read_bytes() if path.exists() else None


def update(release, rollback_rules=None):
    journal = ROOT / "upgrade-v1.4.json"
    check(not journal.is_symlink(), "Preserve linked recovery data")
    prior_edition = (
        read(journal)["report"]["edition"]
        if journal.is_file()
        else (ROOT / "managed.txt").read_text().strip()
    )
    check(prior_edition in PREVIOUS, "Unsupported original edition")
    old = payload(PREVIOUS[prior_edition])
    new = payload("manifest.json")
    check(
        old.keys() <= new.keys()
        and old["app/package-lock.json"] == new["app/package-lock.json"],
        "Incompatible runtime",
    )
    check(
        not journal.is_symlink() and not (ROOT / "managed.txt").is_symlink(),
        "Preserve linked installation",
    )
    check(
        not LAUNCHER.is_symlink() and content(LAUNCHER) == LAUNCHER_TEXT.encode(),
        "Preserving local launcher",
    )
    check(not (ROOT / "report.json").is_symlink(), "Linked install report")
    if journal.is_file():
        history = read(journal)
        check(
            history["destination"] == release,
            "Use the original upgrade installer for recovery",
        )
    else:
        check(not args.rollback, "No previous version recorded")
        check(
            (ROOT / "managed.txt").read_text().strip() == prior_edition,
            "Unsupported edition. Existing files preserved.",
        )
        previous = read(ROOT / "report.json")
        check(
            previous.get("edition") == prior_edition
            and previous.get("status") == "ready",
            "Finish or repair the original installation before upgrading",
        )
        history = dict(destination=release, report=previous, originals={})
        if "app/lib/creative_rules.py" in old:
            module = runpy.run_path(str(SRC / "app/lib/creative_rules.py"))
            if module["owns"](HOME, LAUNCHER):
                history["prior_rules"] = sorted(module["read"](HOME)["rules"])
    check(
        content(ROOT / "managed.txt") in (prior_edition.encode(), release.encode()),
        "Unrecognized installation marker",
    )
    check(history["report"]["edition"] == prior_edition, "Invalid recovery journal")
    previous = history["report"]
    remembered = [Path(d) for d in previous["locations"]]
    allowed = [HOME / ".agents/skills", HOME / ".claude/skills", AGY, *TARGETS]
    check(
        remembered and all(d in allowed for d in remembered),
        "Specify the original --agent custom --skills-dir path",
    )
    if not journal.exists():
        # v1 overwrote its locations on successive single-host runs. Discover every
        # managed host before staging anything, including previously omitted hosts.
        for d in dict.fromkeys(allowed):
            if d in remembered:
                continue
            if any(
                content(d / name / ".social-creator") == prior_edition.encode()
                for name in SKILLS
            ):
                remembered.append(d)
            elif d in TARGETS:
                check(
                    not d.is_symlink()
                    and not any(
                        (d / name).exists() or (d / name).is_symlink()
                        for name in SKILLS
                    ),
                    "Preserve unrelated skills in " + str(d),
                )
        previous["locations"] = [str(d) for d in remembered]
        history["added"] = [str(d) for d in TARGETS if d not in remembered]
    added = [Path(d) for d in history["added"]]
    check(
        all(d in allowed and d not in remembered for d in added),
        "Unexpected added host",
    )
    check(
        all(not d.is_symlink() for d in remembered + added),
        "Preserve linked skill directories",
    )
    TARGETS[:] = list(dict.fromkeys(remembered))
    if args.rollback:
        installed = read(ROOT / "report.json")
        check(
            set(installed.get("locations", []))
            <= set(previous["locations"] + history["added"]),
            "Additional registered hosts found. Keep them intact and review their registrations before reverting.",
        )
    check(not APP.is_symlink(), "Refusing a linked app")
    # A reload can resume only if each file is either the expected old or new
    # version. A user-edited file stops the transaction before further writes.
    staged = {}
    fresh = not journal.exists()
    for name, h in new.items():
        dst = ROOT / name
        verify_plain(dst, ROOT)
        prior = old.get(name)
        buf = content(dst)
        cur = hashlib.sha256(buf).hexdigest() if buf is not None else None
        check(
            cur == prior or (not fresh and cur == h),
            "Edited program preserved at " + str(dst),
        )
        if prior == h:
            continue
        if fresh and prior:
            history["originals"][name] = base64.b64encode(buf).decode()
        original = base64.b64decode(history["originals"][name]) if prior else None
        check(
            original is None or hashlib.sha256(original).hexdigest() == prior,
            "Damaged backup",
        )
        staged[dst] = (original, (SRC / name).read_bytes())
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        for name in old:
            if name.startswith("app/skills/"):
                target = folder / name
                target.parent.mkdir(exist_ok=True, parents=True)
                target.write_bytes(
                    staged[ROOT / name][0]
                    if ROOT / name in staged
                    else (ROOT / name).read_bytes()
                )
        originals = dict(registrations(folder, prior_edition))
        TARGETS.extend(added)
        for path, desired in registrations(SRC, release):
            base = next(d for d in TARGETS if path.is_relative_to(d))
            verify_plain(path, base)
            prior = originals.get(path)
            check(
                content(path) == prior or (not fresh and content(path) == desired),
                "Edited skill preserved at " + str(path),
            )
            if prior != desired:
                staged[path] = (prior, desired)
    staged[ROOT / "managed.txt"] = (prior_edition.encode(), release.encode())
    say(
        "Restore previous installation" if args.rollback else "Upgrade to " + VERSION,
        "after checking",
        len(staged),
        "managed files",
    )
    prior_rules = history.get("prior_rules", ())
    if rollback_rules:
        rollback_rules(keep=prior_rules, plan=True)
    if args.plan:
        return
    if fresh:
        write(journal, json.dumps(history, ensure_ascii=False))

    def apply(index):
        for path, pair in staged.items():
            actual = content(path)
            check(actual in pair, "Changed during installation: " + str(path))
            if actual == pair[index]:
                continue
            if pair[index] is None:
                path.unlink()
            else:
                write(path, pair[index].decode("utf-8"))

    def restore():
        history["complete"] = False
        write(journal, json.dumps(history, ensure_ascii=False))
        if rollback_rules:
            rollback_rules(keep=prior_rules)
        apply(0)
        # Only prune empty directories created for previously absent skills.
        for host in added:
            folders = set()
            for path in staged:
                if path.is_relative_to(host):
                    parent = path.parent
                    while parent != host:
                        folders.add(parent)
                        parent = parent.parent
            for directory in sorted(folders, key=lambda d: -len(d.parts)):
                if (
                    directory.is_dir()
                    and not directory.is_symlink()
                    and not any(directory.iterdir())
                ):
                    directory.rmdir()
        write(ROOT / "report.json", json.dumps(previous, ensure_ascii=False, indent=2))
        report.clear()
        journal.unlink()

    if args.rollback:
        restore()
        say("Previous program, skills and report restored. Project files untouched.")
        return
    try:
        apply(1)
        verify_target(release)
        report.update(previous)
        report.update(
            edition=release,
            locations=[str(d) for d in TARGETS],
            version=VERSION,
            manifest=sha(SRC / "manifest.json"),
            python=run([PY, "--version"]).strip(),
        )
        record()
        report["test"] = json.loads(run([PY, APP / "social.py", "selftest"]))
        checks = json.loads(run([PY, APP / "social.py", "health"]))
        check(checks["ok"], "Health check failed")
        report["health"] = checks["checks"]
        record()
        history["complete"] = True
        write(journal, json.dumps(history, ensure_ascii=False))
        say("Verified", VERSION, report["profile"], ROOT / "report.json")
    except BaseException:
        restore()
        raise


def main():
    release = verified()
    if not args.learn and not args.rollback:
        return install_or_upgrade(release)
    check(
        not (args.rollback and args.learn), "Do not activate learning during rollback"
    )
    check(
        args.rollback or args.agent != "custom",
        "Use a supported host for continuous memory",
    )
    module = runpy.run_path(str(SRC / "app/lib/creative_rules.py"))
    configure = module["install"]
    hosts = {"all": module["HOSTS"], "both": ("codex", "claude")}.get(
        args.agent, (args.agent,)
    )
    if args.rollback:
        if not module["owns"](HOME, LAUNCHER):
            return install_or_upgrade(release)
        hosts = ()
    options = dict(
        home=HOME,
        launcher=LAUNCHER,
        hosts=hosts,
        manager=args.learn,
        remove=args.rollback,
    )
    if args.rollback:
        say("Restore previous creative registrations")
        return install_or_upgrade(
            release, rollback_rules=lambda **kw: configure(**options, **kw)
        )
    configure(**options, plan=True)
    say("Enable local creative memory for", *hosts)
    partial = False
    try:
        install_or_upgrade(release)
    except SystemExit as exc:
        if (
            exc.code != 2
            or report.get("status") != "partial"
            or report.get("components", {}).get("editor") != "ready"
        ):
            raise
        partial = True
    if not args.plan:
        report.clear()
        state = configure(**options)
        say(
            "Continuous creative memory",
            "enabled" if state and not state["paused"] else "off",
        )

    if partial:
        raise SystemExit(2)


def install_or_upgrade(release, rollback_rules=None):
    marker = ROOT / "managed.txt"
    check(
        not ROOT.is_symlink() and not marker.is_symlink(),
        "Preserve linked tool directory",
    )
    current = marker.read_text().strip() if marker.is_file() else None
    journal = ROOT / "upgrade-v1.4.json"
    check(not journal.is_symlink(), "Preserve linked recovery data")
    interrupted = journal.is_file() and not read(journal).get("complete")
    if args.rollback or (args.upgrade and (current in PREVIOUS or interrupted)):
        wanted = TARGETS.copy()
        update(release, rollback_rules)
        if args.rollback or args.plan:
            return
        for target in wanted:
            if target not in TARGETS:
                TARGETS.append(target)
        if report["profile"] == args.profile and set(map(str, TARGETS)) == set(
            report["locations"]
        ):
            return
    elif current in PREVIOUS or interrupted:
        raise RuntimeError(
            "Earlier managed release detected. Re-run with --upgrade to preserve this installation and enable rollback."
        )
    existing = ROOT / "report.json"
    if current == release and existing.is_file():
        prior = read(existing)
        for dst in [HOME / ".agents/skills", HOME / ".claude/skills", AGY]:
            if str(dst) in prior.get("locations", []) and dst not in TARGETS:
                TARGETS.append(dst)
    install(release)


report = {}
if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        if report:
            report["status"] = "incomplete"
            report["error"] = str(e)[-1500:]
            record()
        raise
