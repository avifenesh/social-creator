"""Describe local media changes without sending or storing either work."""

import hashlib
import json
import re
import subprocess
from collections import Counter

import numpy as np
from manager import check
from PIL import Image, ImageOps

KINDS = {
    "text": (".txt", ".md"),
    "image": (".jpg", ".jpeg", ".png", ".webp"),
    "video": (".mov", ".mp4", ".m4v", ".webm", ".mkv"),
    "audio": (".wav", ".m4a", ".mp3", ".aac", ".flac", ".ogg"),
}


def kind(path):
    check(path.is_file(), "Supply a local file")
    for label, extensions in KINDS.items():
        if path.suffix.lower() in extensions:
            return label
    raise ValueError("Use plain text, a still photo, a video or an audio file")


def photo(path):
    with Image.open(path, formats=("JPEG", "PNG", "WEBP")) as im:
        check(
            not getattr(im, "is_animated", False), "Export the animation as video first"
        )
        im = ImageOps.exif_transpose(im)
        canvas = Image.new("RGBA", im.size, "white")
        return Image.alpha_composite(canvas, im.convert("RGBA")).convert("RGB")


def caption(path):
    words = path.read_text(encoding="utf-8-sig").strip()
    check(words, "Empty caption")
    return words


def fingerprint(path):
    """Ignore text encoding, external file names and still photo metadata."""
    typ = kind(path)
    if typ == "text":
        return hashlib.sha256(
            "\n".join(
                " ".join(line.split()) for line in caption(path).splitlines()
            ).encode()
        ).hexdigest()
    if typ == "image":
        image = photo(path)
        h = hashlib.sha256(str(image.size).encode())
        h.update(image.tobytes())
        return h.hexdigest()
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def count(n, unit):
    return f"{n} {unit}" if n == 1 else f"{n} {unit}s"


def caption_features(path):
    content = caption(path)
    lines = [s.strip() for s in content.splitlines() if s.strip()]
    first = re.split(r"(?<=[.!?…؟])\s+", lines[0], maxsplit=1)[0]
    tags = len(re.findall(r"(?<!\w)#\w+", content))
    return {
        "length": count(len(content.split()), "word"),
        "lines": count(len(lines), "nonempty line"),
        "opening": "question" if re.search(r"[?؟]", first) else "statement",
        "first-beat": count(len(first.split()), "word") + " in opening sentence",
        "questions": count(len(re.findall("[?؟]", content)), "question mark"),
        "tags": count(tags, "hashtag"),
        "closing": "ends with a question"
        if lines[-1].rstrip('״”" ').endswith(("?", "؟"))
        else "no closing question",
    }


def media(path, *options, probe=False):
    # No playlist parsing, external data references or network protocols.
    source = [
        "-protocol_whitelist",
        "file,pipe",
        "-format_whitelist",
        "mov,matroska,webm,wav,mp3,aac,flac,ogg",
    ]
    if probe:
        cmd = [
            "ffprobe",
            "-v",
            "error",
            *source,
            "-show_entries",
            "format=duration:stream=codec_type,width,height:stream_disposition=attached_pic",
            "-of",
            "json",
            str(path.resolve()),
        ]
    else:
        cmd = [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-threads",
            "2",
            "-filter_threads",
            "1",
            *source,
            "-i",
            str(path.resolve()),
            *options,
        ]
    result = subprocess.run(cmd, capture_output=True, check=False, timeout=180)
    check(
        result.returncode == 0,
        "Cannot decode local media. Check the format and tracks.",
    )
    return result.stdout


def timeline(path):
    data = json.loads(media(path, probe=True))
    seconds = float(data["format"]["duration"])
    check(seconds > 0 and np.isfinite(seconds), "Need a finite clip duration")
    video = next(
        (
            s
            for s in data["streams"]
            if s["codec_type"] == "video"
            and not s.get("disposition", {}).get("attached_pic")
        ),
        None,
    )
    sound = any(s["codec_type"] == "audio" for s in data["streams"])
    check(
        bool(video) == (kind(path) == "video") and (video or sound),
        "File type differs from actual tracks",
    )
    info = {"duration": round(seconds, 3), "audio": sound}
    if video:
        info["size"] = [video["width"], video["height"]]
    return info


def frames(path, seconds):
    # Sample up to four times per second on short cuts. Bound the memory of long takes.
    step = max(0.25, seconds / 120)
    raw = media(
        path,
        "-an",
        "-vf",
        f"fps=1/{step}:start_time=0:round=up,scale=120:120:flags=area",
        "-frames:v",
        "120",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "pipe:1",
    )
    check(raw, "No frames to inspect")
    return np.frombuffer(raw, dtype=np.uint8).reshape(-1, 120, 120, 3), step


def panel(frame):
    rgb = frame.astype(float) / 255
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    luminance = linear @ [0.2126, 0.7152, 0.0722]
    boxes = []
    for y in (12, 35, 58, 82):
        for x in (10, 40):
            # A half-width, two-line heading in the inner 80% of the frame.
            roi = luminance[
                round(y * 1.2) : round((y + 12) * 1.2),
                round(x * 1.2) : round((x + 50) * 1.2),
            ]
            black = (float(roi.min()) + 0.05) / 0.05
            white = 1.05 / (float(roi.max()) + 0.05)
            boxes.append(
                {
                    "xywh_percent": [x, y, 50, 12],
                    "ink": "black" if black >= white else "white",
                    "minimum_contrast": max(black, white),
                }
            )
    best = max(boxes, key=lambda b: b["minimum_contrast"])
    # A screening test for normal text. Still check the actual type and subject.
    title = None
    if best["minimum_contrast"] >= 4.5:
        title = dict(best, minimum_contrast=round(best["minimum_contrast"], 2))
    return {
        "title_candidate": title,
        "mean_rgb": np.round(rgb.mean(axis=(0, 1)) * 255).astype(int).tolist(),
        "brightness": round(float(rgb.mean()) * 100),
        "color_spread": round(float(np.ptp(rgb, axis=2).mean()) * 100),
    }


def still(im):
    return np.asarray(im.resize((120, 120), Image.Resampling.LANCZOS))


def look(path):
    typ = kind(path)
    if typ == "text":
        return caption_features(path)
    if typ == "image":
        im = photo(path)
        return {"size": list(im.size), **panel(still(im))}
    info = timeline(path)
    if typ == "video":
        stack, step = frames(path, info["duration"])
        jump = np.abs(np.diff(stack.astype(np.int16), axis=0)).mean(axis=(1, 2, 3))
        chosen = {0, len(stack) - 1}
        for n in np.argsort(-jump):
            i = int(n) + 1
            if len(chosen) >= 5:
                break
            if all(abs(i - j) >= len(stack) / 10 for j in chosen):
                chosen.add(i)
        info["frames"] = [
            dict(second=round(step * i, 3), **panel(stack[i])) for i in sorted(chosen)
        ]
        info["sample_step"] = step
    return info


def collection(paths):
    results = [look(path) for path in paths]
    patterns = {}
    for name in (
        "opening",
        "closing",
        "tags",
        "brightness",
        "color_spread",
        "title_candidate",
    ):

        def feature(r, name=name):
            value = r[name]
            if name == "title_candidate":
                return value["ink"] if value else "outside photo"
            if isinstance(value, int):
                return f"{value // 10 * 10}-{value // 10 * 10 + 9}%"
            return value

        rows = {i + 1: feature(r) for i, r in enumerate(results) if name in r}
        counts = Counter(rows.values())
        if counts and max(counts.values()) > 1:
            recurring = [k for k, v in counts.items() if v > 1]
            patterns[name] = {
                "counts": dict(counts),
                "single_examples": [i for i, v in rows.items() if v not in recurring],
            }
    return {
        "in_input_order": results,
        "recurrences": patterns,
        "limits": "Sampled previews only. Inspect subjects, full motion and text at final size. Counted features do not imply approval.",
    }


def crop_hint(original, target):
    """Look for a smaller matching field of view, independent of export size."""
    ow, oh = original.size
    tw, th = target.size
    scale = min(ow / tw, oh / th)
    source = np.asarray(original.convert("L").resize((96, 96)), dtype=float)
    seek = np.asarray(target.convert("L").resize((24, 24)), dtype=float)
    if seek.std() < 12:
        return None
    # Use a coarse search for candidates. Require a close match, not just a new ratio.
    full = np.linspace(0, 95, 24).round().astype(int)
    identity = np.abs(source[full[:, None], full] - seek).mean()
    best = (float("inf"), None)
    for f in np.linspace(1, 0.5, 11):
        w, h = round(96 * tw * scale / ow * f), round(96 * th * scale / oh * f)
        if min(w, h) < 12:
            continue
        if w == h == 96:
            continue
        x = np.linspace(0, w - 1, 24).round().astype(int)
        y = np.linspace(0, h - 1, 24).round().astype(int)
        windows = np.lib.stride_tricks.sliding_window_view(source, (h, w))
        distances = np.abs(windows[:, :, y[:, None], x] - seek).mean(axis=(-1, -2))
        j, i = np.unravel_index(np.argmin(distances), distances.shape)
        if distances[j, i] < best[0]:
            best = (distances[j, i], [round(float(z) * 100 / 96) for z in (i, j, w, h)])
    return best[1] if best[0] < min(18, seek.std() * 0.4, identity * 0.75) else None


def moved_band(x, y):
    """Check a strip swap against the entire frame before reporting it."""
    a = x.astype(float)
    error = np.abs(a - y).mean()
    if error < 5:
        return None
    # A roll models moving a strip from one edge to the opposite edge. Require
    # both regions to align and discard tiny shifts from export rounding.
    for axis, edges in ((0, ("top", "bottom")), (1, ("left", "right"))):
        distance, shift = min(
            (np.abs(np.roll(a, n, axis=axis) - y).mean(), n)
            for n in range(3 - len(x) // 2, len(x) // 2 - 2)
            if abs(n) >= 3
        )
        if distance < min(9, error * 0.2):
            first, last = edges if shift < 0 else edges[::-1]
            size = round(100 * abs(shift) / a.shape[axis])
            return f"{size}% strip at {first}", f"matching strip at {last}"
    return None


def inspect(before, after):
    typ = kind(before)
    check(kind(after) == typ, "Compare two files of the same kind")
    changes = []

    def change(channel, key, a, b):
        if a != b:
            changes.append(
                {"channel": channel, "element": key, "before": a, "after": b}
            )

    detail = {}
    if typ == "text":
        a, b = caption_features(before), caption_features(after)
        for key in a:
            change("voice", key, a[key], b[key])
        detail["wording_changed"] = fingerprint(before) != fingerprint(after)
    elif typ == "image":
        a, b = photo(before), photo(after)
        x, y = still(a), still(b)
        u, v = panel(x), panel(y)
        detail.update(
            sizes=[list(a.size), list(b.size)],
            title_candidates=[u["title_candidate"], v["title_candidate"]],
        )
        # Ignore ordinary compression drift and resampling. Keep change maps observational.
        d = np.abs(x.astype(float) - y).mean(axis=2)
        zones = (d > 20).reshape(3, 40, 3, 40).mean(axis=(1, 3))
        detail["changed_percent"] = round(100 * float((d > 20).mean()), 2)
        regions = [
            f"{row}-{col}"
            for i, row in enumerate(("top", "middle", "bottom"))
            for j, col in enumerate(("left", "center", "right"))
            if zones[i, j] > 0.02
        ]
        if regions:
            detail["changed_regions"] = regions
            band = moved_band(x, y)
            crop = None if band else crop_hint(a, b)
            if band:
                change("visual", "layout", *band)
            elif crop:
                change(
                    "visual",
                    "crop",
                    "original framing",
                    f"possible crop xywh {crop} percent",
                )
            elif len(regions) < 9:
                change(
                    "visual",
                    "layout",
                    "original frame",
                    "pixels changed in " + ", ".join(regions),
                )
            if not crop and not band:
                for k in ("brightness", "color_spread"):
                    if abs(u[k] - v[k]) >= 5:
                        change("visual", k, f"{u[k]} percent", f"{v[k]} percent")
        if abs(a.width / a.height - b.width / b.height) > 0.01:
            change(
                "visual",
                "aspect",
                f"{a.width / a.height:.2f} width/height",
                f"{b.width / b.height:.2f} width/height",
            )
    else:
        a, b = timeline(before), timeline(after)
        detail["timeline"] = [a, b]
        if abs(a["duration"] - b["duration"]) > 0.10:
            change(
                "visual" if typ == "video" else "sound",
                "duration",
                f"{a['duration']} seconds",
                f"{b['duration']} seconds",
            )
        if a["audio"] != b["audio"]:
            change(
                "sound",
                "track",
                "audio" if a["audio"] else "silent",
                "audio" if b["audio"] else "silent",
            )
        if typ == "video":
            # Use the same time grid even if the edits have different runtimes.
            span = max(a["duration"], b["duration"])
            x, s = frames(before, span)
            y, _ = frames(after, span)
            n = min(len(x), len(y))
            first = np.flatnonzero(
                np.abs(x[:n].astype(float) - y[:n]).mean(axis=(1, 2, 3)) > 12
            )
            if len(first):
                detail["first_visible_change_seconds"] = round(float(first[0]) * s, 3)
                if first[0] == 0:
                    change(
                        "visual",
                        "opening",
                        "original opening",
                        "different opening frames",
                    )
        if a["audio"] and b["audio"]:

            def volume(path):
                pcm = media(
                    path,
                    "-vn",
                    "-t",
                    "60",
                    "-ac",
                    "1",
                    "-ar",
                    "8000",
                    "-f",
                    "s16le",
                    "pipe:1",
                )
                samples = np.frombuffer(pcm, dtype="<i2").astype(float) / 32768
                check(len(samples), "Audio track is empty")
                return round(
                    float(20 * np.log10(max(1e-6, np.sqrt(np.mean(samples**2))))), 1
                )

            x, y = volume(before), volume(after)
            if abs(x - y) >= 2:
                change(
                    "sound",
                    "level",
                    f"{x} dBFS RMS first minute",
                    f"{y} dBFS RMS first minute",
                )
    return {
        "kind": typ,
        "changes": changes,
        "review": detail,
        "limits": "Measured differences only. Verify crop, type, timing, voice and intent. Skip export noise and one-off edits.",
    }
