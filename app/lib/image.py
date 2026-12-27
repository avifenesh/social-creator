"""Offline generation or masked repair, for hosts without an image connector."""

import argparse
import os
from pathlib import Path

from PIL import Image

p = argparse.ArgumentParser()
s = p.add_subparsers(dest="action", required=True)
g = s.add_parser("illustrate")
g.add_argument("prompt")
g.add_argument("out", type=Path)
g.add_argument("--seed", type=int, default=1)
g.add_argument("--width", type=int, default=512)
g.add_argument("--height", type=int, default=512)
g.add_argument("--steps", type=int, default=22)
r = s.add_parser("retouch")
r.add_argument("source", type=Path)
r.add_argument("mask", type=Path, help="White on black at source size")
r.add_argument("out", type=Path)
r.add_argument("--radius", type=int, default=4)
a = p.parse_args()
if a.out.exists():
    p.error("Use a new PNG path")
if a.action == "illustrate":
    if min(a.width, a.height, a.steps) < 1 or a.width % 8 or a.height % 8:
        p.error("Use positive dimensions in multiples of eight")
    import torch
    from diffusers import DPMSolverMultistepScheduler, StableDiffusionPipeline

    pipe = StableDiffusionPipeline.from_pretrained(
        str(Path(os.environ["M"]) / "sd"),
        variant="fp16",
        torch_dtype=torch.float32,
        local_files_only=True,
        use_safetensors=True,
    )
    pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config)
    with torch.inference_mode():
        result = pipe(
            prompt=a.prompt,
            num_inference_steps=a.steps,
            width=a.width,
            height=a.height,
            generator=torch.Generator("cpu").manual_seed(a.seed),
        )
    if any(result.nsfw_content_detected or []):
        p.error("Output withheld by image safety check")
    out = result.images[0]
else:
    import cv2
    import numpy as np

    base = Image.open(a.source)
    mask = Image.open(a.mask).convert("L")
    if base.size != mask.size or not mask.getbbox() or a.radius <= 0:
        p.error("Expected a source-sized, nonempty mask and positive radius")
    fixed = cv2.inpaint(
        np.array(base.convert("RGB")), np.array(mask), a.radius, cv2.INPAINT_TELEA
    )
    out = Image.fromarray(fixed)
    if "A" in base.getbands():
        out.putalpha(base.getchannel("A"))
a.out.parent.mkdir(parents=True, exist_ok=True)
with a.out.open("xb") as file:
    out.save(file, format="PNG")
print(a.out)
