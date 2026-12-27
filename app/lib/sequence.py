"""Open the straight-cut FCPXML subset exported by social-edit ff render in the Blender sequencer."""

import argparse
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname

import bpy


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def read_cuts(path):
    root = ET.parse(path).getroot()
    seq = root.find("./library/event/project/sequence")
    require(
        seq is not None and len(root.findall(".//sequence")) == 1,
        "Expected a single project",
    )
    fmt = next(
        f for f in root.findall("resources/format") if f.get("id") == seq.get("format")
    )
    rate = 1 / Fraction(fmt.attrib["frameDuration"].removesuffix("s"))
    require(
        rate.denominator == 1 and seq.get("tcStart", "0s") == "0s",
        "Use an integer frame rate and zero-based sequence",
    )

    def frames(t):
        f = Fraction(t.removesuffix("s")) * rate
        require(f.denominator == 1, f"Time {t} is between frames")
        return int(f)

    assets = {}
    for asset in root.findall("resources/asset"):
        url = urlsplit(asset.find("media-rep").attrib["src"])
        require(
            url.scheme == "file"
            and not url.netloc
            and asset.get("start", "0s") == "0s",
            "Expected local zero-based clips",
        )
        file = Path(url2pathname(url.path))
        require(file.is_absolute() and file.is_file(), f"Missing source {file}")
        require(
            asset.get("hasAudio") == "1" and asset.get("hasVideo") == "1",
            "Expected video with sound",
        )
        assets[asset.attrib["id"]] = file
    edits = []
    pos = 0
    for item in seq.find("spine"):
        require(
            item.tag == "asset-clip" and not len(item),
            "Use straight cuts without retiming, effects or connected clips",
        )
        start, offset, n = (
            frames(item.attrib[k]) for k in ("start", "offset", "duration")
        )
        require(offset == pos and start >= 0 and n > 0, "Gap or overlap in edit")
        edits.append((assets[item.attrib["ref"]], offset + 1, start, n))
        pos += n
    require(edits and pos == frames(seq.attrib["duration"]), "Sequence length mismatch")
    return int(rate), int(fmt.attrib["width"]), int(fmt.attrib["height"]), pos, edits


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("xml", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    out = args.output.absolute()
    require(not out.exists() and out.suffix == ".blend", "Choose a fresh .blend output")
    rate, width, height, total, edits = read_cuts(args.xml)
    bpy.ops.wm.read_factory_settings(app_template="Video_Editing")
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, total
    r = scene.render
    r.fps, r.fps_base = rate, 1.0
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100
    r.threads_mode, r.threads = "FIXED", 3
    r.use_sequencer = True
    v = scene.sequence_editor_create()
    for i, (file, at, src, n) in enumerate(edits, 1):
        label = f"{i:02d} {file.stem}"
        movie = v.strips.new_movie(label, str(file), 2, at - src)
        sound = v.strips.new_sound(label + " audio", str(file), 1, at - src)
        require(
            abs(movie.fps - rate) < 0.001,
            "Conform sources to the project frame rate first",
        )
        for strip in (movie, sound):
            require(
                strip.frame_duration >= src + n,
                f"Source too short in strip {strip.name}",
            )
            strip.frame_offset_start = src
            strip.frame_offset_end = strip.frame_duration - src - n
            strip.select = False
        sound.show_waveform = True
        scene.timeline_markers.new(label, frame=at)
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(out), load_ui=True, use_scripts=False)
    scene = bpy.context.scene
    strips = scene.sequence_editor.strips
    require(
        len(strips) == len(edits) * 2 and scene.frame_end == total,
        "Reopened length mismatch",
    )
    for kind in ("MOVIE", "SOUND"):
        ordered = sorted(
            (x for x in strips if x.type == kind), key=lambda x: x.frame_final_start
        )
        for strip, (file, at, src, n) in zip(ordered, edits, strict=True):
            path = strip.filepath if kind == "MOVIE" else strip.sound.filepath
            require(Path(bpy.path.abspath(path)).samefile(file), "Relink failed")
            require(
                (
                    strip.frame_final_start,
                    strip.frame_offset_start,
                    strip.frame_final_end,
                )
                == (at, src, at + n),
                f"Timing changed for {strip.name}",
            )
    print(
        f"Reopened {len(edits)} cuts with linked sound. {total} frames, {rate} fps, {width}x{height}. Cuts only. Reapply titles, music, processing and captions."
    )


if __name__ == "__main__":
    main()
