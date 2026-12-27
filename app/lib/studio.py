"""Local audio and vision operations. CPU only, in isolated processes."""

import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

M = Path(os.environ["M"])
p = argparse.ArgumentParser()
s = p.add_subparsers(dest="action", required=True)
for name in ("asr", "diarize", "cutout", "track", "follow", "restore"):
    a = s.add_parser(name)
    a.add_argument("source", type=Path)
    a.add_argument("out", type=Path)
    if name == "asr":
        a.add_argument("--language", default="he")
        a.add_argument("--model", help="Locally available CTranslate2 model")
    if name == "diarize":
        a.add_argument("--speakers", type=int, default=-1)
    if name in ("track", "follow"):
        a.add_argument(
            "--box",
            nargs=4,
            type=int,
            required=True,
            metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"),
        )
        a.add_argument(
            "--frames",
            type=int,
            required=True,
            help="Frames from the start of the supplied shot",
        )
args = p.parse_args()
src = args.source.resolve(strict=True)
dst = args.out.resolve()
if dst.exists():
    p.error("Use a new output path")
dst.parent.mkdir(parents=True, exist_ok=True)


def dump(data):
    dst.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


if args.action in {"asr", "diarize"}:
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly

    with tempfile.TemporaryDirectory() as td:
        voice = src
        if src.suffix.lower() not in {".flac", ".wav", ".aiff"}:
            voice = Path(td) / "speech.wav"
            subprocess.run(
                [
                    sys.executable,
                    Path(os.environ["P"]) / "social.py",
                    "ff",
                    "audio",
                    str(src),
                    "-o",
                    str(voice),
                    "--json-brief",
                ],
                check=True,
                stdout=subprocess.DEVNULL,
            )
        data, sr = sf.read(voice, dtype="float32", always_2d=True)
        g = math.gcd(sr, 16000)
        data = np.ascontiguousarray(
            resample_poly(data.mean(axis=1), 16000 // g, sr // g), dtype="float32"
        )
    if args.action == "asr":
        from faster_whisper import WhisperModel

        engine = args.model or {"he": str(M / "he"), "en": str(M / "en")}.get(
            args.language
        )
        if not engine:
            p.error("Specify a compatible cached --model for this language")
        model = WhisperModel(
            engine,
            device="cpu",
            compute_type="int8",
            cpu_threads=6,
            local_files_only=True,
        )
        segments, info = model.transcribe(
            data,
            language=args.language,
            word_timestamps=True,
            vad_filter=True,
            beam_size=5,
        )
        words = [
            dict(
                start=w.start,
                end=w.end,
                word=w.word,
                probability=round(w.probability, 4),
            )
            for seg in segments
            for w in seg.words
        ]
        dump(words)
        if not args.model:
            # Store diagnostics only. Never retain the transcript or client filename.
            import datetime

            status = M.parent / ("speech-" + args.language + ".json")
            summary = dict(
                backend="faster-whisper CPU",
                words=len(words),
                at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            )
            with tempfile.TemporaryDirectory(dir=M.parent) as td:
                staged = Path(td) / "result"
                staged.write_text(json.dumps(summary), encoding="utf-8")
                staged.replace(status)
    else:
        import sherpa_onnx as sh

        cfg = sh.OfflineSpeakerDiarizationConfig(
            segmentation=sh.OfflineSpeakerSegmentationModelConfig(
                pyannote=sh.OfflineSpeakerSegmentationPyannoteModelConfig(
                    model=str(M / "sherpa-onnx-pyannote-segmentation-3-0/model.onnx")
                )
            ),
            embedding=sh.SpeakerEmbeddingExtractorConfig(model=str(M / "speaker.onnx")),
            clustering=sh.FastClusteringConfig(num_clusters=args.speakers),
        )
        if not cfg.validate():
            raise RuntimeError("Check speaker models")
        diar = sh.OfflineSpeakerDiarization(cfg)
        dump(
            [
                dict(start=round(t.start, 3), end=round(t.end, 3), speaker=t.speaker)
                for t in diar.process(data).sort_by_start_time()
            ]
        )
elif args.action == "cutout":
    from PIL import Image
    from rembg import new_session, remove

    remove(
        Image.open(src),
        session=new_session("u2netp", providers=["CPUExecutionProvider"]),
    ).save(dst, format="PNG")
elif args.action == "restore":
    from PIL import Image, ImageFilter

    im = Image.open(src).convert("RGB")
    im = (
        im.filter(ImageFilter.MedianFilter(3))
        .resize((im.width * 2, im.height * 2), Image.Resampling.LANCZOS)
        .filter(ImageFilter.UnsharpMask(2, 85, 3))
    )
    im.save(dst)
else:
    import numpy as np
    from PIL import Image

    if args.frames <= 0:
        p.error("Set a positive number of frames")
    left, top, right, bottom = args.box
    if args.action == "follow":
        import cv2

        cap = cv2.VideoCapture(str(src))
        ok, img = cap.read()
        if not ok:
            p.error("Cannot read first frame")
        tracker = cv2.TrackerCSRT_create()
        tracker.init(img, (left, top, right - left, bottom - top))
        result = [dict(frame=0, box=args.box)]
        for i in range(1, args.frames):
            ok, img = cap.read()
            if not ok:
                break
            ok, box = tracker.update(img)
            x, y, w, h = box
            result.append(dict(frame=i, box=[x, y, x + w, y + h] if ok else None))
        cap.release()
        dump(result)
    else:
        from itertools import islice

        import av
        import torch
        from transformers import Sam2VideoModel, Sam2VideoProcessor

        key = str(M / "sam")
        with av.open(str(src)) as f:
            frames = [x.to_image() for x in islice(f.decode(video=0), args.frames)]
        model = Sam2VideoModel.from_pretrained(key, local_files_only=True).eval()
        processor = Sam2VideoProcessor.from_pretrained(key, local_files_only=True)
        with torch.inference_mode():
            session = processor.init_video_session(video=frames, inference_device="cpu")
            processor.add_inputs_to_inference_session(
                session,
                frame_idx=0,
                obj_ids=1,
                input_boxes=[[[left, top, right, bottom]]],
            )
            dst.mkdir()
            for o in model.propagate_in_video_iterator(
                inference_session=session, start_frame_idx=0
            ):
                mask = processor.post_process_masks(
                    [o.pred_masks], original_sizes=[frames[0].size[::-1]], binarize=True
                )[0]
                Image.fromarray(
                    mask.squeeze().cpu().numpy().astype("uint8") * 255
                ).save(dst / f"{o.frame_idx:06}.png")
print(dst)
