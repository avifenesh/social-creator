"""Offline draft motion from a prompt. Render an approved take separately."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("prompt")
p.add_argument("out", type=Path)
p.add_argument("--seed", type=int, default=1)
p.add_argument("--width", type=int, default=384)
p.add_argument("--height", type=int, default=512)
p.add_argument("--frames", type=int, default=16)
p.add_argument("--fps", type=int, default=8)
a = p.parse_args()
if a.out.exists():
    p.error("Set a new output directory")
if a.width % 8 or a.height % 8 or min(a.frames, a.width, a.height, a.fps) < 1:
    p.error("Positive sizes in multiples of eight and positive fps/frames required")

import torch
from diffusers import AnimateDiffPipeline, EulerDiscreteScheduler, MotionAdapter
from safetensors.torch import load_file

device = os.environ.get("SOCIAL_DEVICE", "cpu")
dt = torch.float32 if device == "cpu" else torch.float16
adapter = MotionAdapter().to(dtype=dt)
adapter.load_state_dict(
    load_file(
        os.path.join(
            os.environ["M"],
            "motion",
            "animatediff_lightning_4step_diffusers.safetensors",
        )
    )
)
pipe = AnimateDiffPipeline.from_pretrained(
    str(Path(os.environ["M"]) / "sd"),
    motion_adapter=adapter,
    torch_dtype=dt,
    variant="fp16",
    use_safetensors=True,
    local_files_only=True,
)
pipe.scheduler = EulerDiscreteScheduler.from_config(
    pipe.scheduler.config, timestep_spacing="trailing", beta_schedule="linear"
)
pipe.vae.enable_slicing()
pipe.to(device)
with torch.inference_mode():
    frames = pipe(
        prompt=a.prompt,
        guidance_scale=1.0,
        num_inference_steps=4,
        num_frames=a.frames,
        width=a.width,
        height=a.height,
        generator=torch.Generator("cpu").manual_seed(a.seed),
    ).frames[0]
assert len(frames) == a.frames
a.out.mkdir(parents=True)
for i, f in enumerate(frames):
    f.save(a.out / f"{i:06}.png")
subprocess.run(
    [
        sys.executable,
        Path(os.environ["P"]) / "social.py",
        "ff",
        "sequence",
        "--dir",
        a.out,
        "--pattern",
        "%06d.png",
        "--fps",
        str(a.fps),
        "--no-hw",
        "-o",
        a.out / "draft.mp4",
        "--json-brief",
    ],
    check=True,
    timeout=300,
)
