"""Redact an entire CFR shot using reviewed per-frame boxes or SAM masks."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import av
from PIL import Image, ImageDraw, ImageFilter

p = argparse.ArgumentParser()
p.add_argument("clip", type=Path)
p.add_argument(
    "regions",
    type=Path,
    help="Reviewed follow JSON or sequence of white-on-black masks numbered from zero",
)
p.add_argument("output", type=Path)
p.add_argument(
    "--expand",
    type=int,
    required=True,
    help="Safety margin in pixels around verified region",
)
a = p.parse_args()
if a.output.exists() or a.output.suffix != ".mp4" or a.expand < 0:
    p.error("Choose a new .mp4 file and a nonnegative margin")


def ff(t, *args):
    return subprocess.check_output(
        [sys.executable, Path(os.environ["P"]) / "social.py", "ff", t, *map(str, args)],
        timeout=480,
    )


probe = json.loads(ff("probe", a.clip))
if (
    probe["video"].get("hdr")
    or probe["video"].get("variable_frame_rate_suspected")
    or probe["video"].get("rotation")
):
    p.error("Normalize orientation and color to CFR SDR first")
boxes = json.loads(a.regions.read_text()) if a.regions.is_file() else None
with tempfile.TemporaryDirectory() as td, av.open(str(a.clip)) as src:
    stream = src.streams.video[0]
    rate = stream.average_rate
    if not rate:
        p.error("Define a frame rate on the source")
    count = 0
    for idx, frame in enumerate(src.decode(video=0)):
        im = frame.to_image()
        if idx == 0:
            start = frame.time
        if abs(frame.time - start - idx / float(rate)) > 0.4 / float(rate):
            p.error("Frame gap or variable frame rate. Use a CFR source.")
        if boxes is not None:
            if idx >= len(boxes) or boxes[idx]["frame"] != idx or not boxes[idx]["box"]:
                p.error("Missing box on frame " + str(idx))
            x, y, r, b = boxes[idx]["box"]
            if not (0 <= x < r <= im.width and 0 <= y < b <= im.height):
                p.error("Bad bounds on frame " + str(idx))
            ImageDraw.Draw(im).rectangle(
                (x - a.expand, y - a.expand, r + a.expand, b + a.expand), fill="#19191c"
            )
        else:
            mask = Image.open(a.regions / f"{idx:06}.png").convert("L")
            if mask.size != im.size or not mask.getbbox():
                p.error("Inspect mask on frame " + str(idx))
            mask = mask.point(lambda z: 255 if z else 0)
            if a.expand:
                mask = mask.filter(ImageFilter.MaxFilter(2 * a.expand + 1))
            im.paste((25, 25, 28), mask=mask)
        im.save(Path(td) / f"{idx:06}.png")
        count += 1
    if count == 0 or (boxes is not None and count != len(boxes)):
        p.error("Track length mismatch")
    ff(
        "sequence",
        "--dir",
        td,
        "--pattern",
        "%06d.png",
        "--fps",
        float(rate),
        "-o",
        a.output,
        "--no-hw",
        "--json-brief",
    )
    print(
        json.dumps(
            {
                "frames": count,
                "output": str(a.output),
                "audio": "omitted. Restore only a reviewed audio track.",
                "review": "Watch the entire shot before use.",
            }
        )
    )
