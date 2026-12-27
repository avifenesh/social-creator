"""Route-specific checks and offline result comparisons. Never connect an account."""

import csv
import datetime as dt
import json
import math
import subprocess
from pathlib import Path
from project import CLI, data, digest, emit
from workflow import require

IG = "https://developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-user/media"
FB = "https://developers.facebook.com/documentation/video-api/guides/reels-publishing"
REFERENCES = {
    "ig-api": IG,
    "fb-page-api": FB,
    "ig-native": "https://about.fb.com/news/2024/10/best-practices-education-hub-creators-instagram/",
    "fb-native": "https://about.fb.com/news/2025/06/making-it-easier-create-videos-facebook/",
    "paid": None,
}


def inspect_media(route, file, role=None, probe=None):
    require(route in REFERENCES, "Use a known route: " + ", ".join(REFERENCES))
    errors = []
    warnings = []
    manual = [
        "Check account eligibility, crop, disclosure, overlay controls and language in the current composer"
    ]

    def rule(test, msg):
        if not test:
            errors.append(msg)

    if file.suffix.lower() in (".mp4", ".mov"):
        info = probe or json.loads(
            subprocess.check_output([*CLI, "ff", "probe", file], timeout=60)
        )
        v = info["video"]
        width, height = v["width"], v["height"]
        duration = info["duration"]
        if route in ("ig-api", "fb-page-api"):
            ig = route == "ig-api"
            rule(3 <= duration <= (900 if ig else 90), "Reel duration out of range")
            rule((23 if ig else 24) <= v["fps"] <= 60, "Reel frame rate out of range")
            rule(
                v["codec"]
                in (["h264", "hevc"] if ig else ["h264", "hevc", "vp9", "av1"]),
                "Video codec",
            )
            rule("420" in str(v.get("pix_fmt", "")), "Check chroma subsampling")
            if ig:
                rule(info["size_bytes"] <= 300_000_000, "Over 300 MB")
                rule(
                    width <= 1920 and 0.01 <= width / height <= 10,
                    "Instagram dimensions",
                )
                if v.get("bitrate") and v["bitrate"] > 25_000_000:
                    errors.append("Over 25 Mbps")
                if width * 16 != height * 9:
                    warnings.append("Preview the vertical crop")
            else:
                rule(
                    width * 16 == height * 9 and width >= 540 and height >= 960,
                    "Page Reels need 9:16 and 540x960 or higher",
                )
            audio = info.get("audio")
            if audio:
                rule(audio.get("codec") == "aac", "Audio codec")
                rule(
                    0 < audio["sample_rate"] <= 48000 and audio["channels"] in (1, 2)
                    if ig
                    else audio["sample_rate"] == 48000 and audio["channels"] == 2,
                    "Audio channels or sample rate",
                )
            else:
                manual.append("Silent video, check acceptance")
            manual.append(
                "Check container layout, edit lists, GOP, scan mode and audio bitrate separately"
            )
    else:
        from PIL import Image

        with Image.open(file) as image:
            width, height = image.size
            kind = image.format
            image.verify()
        if route == "ig-api":
            rule(kind == "JPEG", "Create a JPEG derivative")
            rule(file.stat().st_size <= 8_000_000, "Image exceeds 8 MB")
            if role == "cover":
                manual.append("Check centered 9:16 and feed crops")
            else:
                rule(
                    0.8 <= width / height <= 1.91,
                    "Review crop for a 4:5 to 1.91:1 derivative",
                )
                if width < 320 or width > 1440:
                    warnings.append("Instagram may rescale width")
        if route == "fb-page-api":
            rule(role == "cover", "This Page route checks Reels only")
    if route == "paid":
        manual.append("Verify current ad placement, objective and rights before use")
    if route.endswith("native"):
        manual.append(
            "API upload limits not applied. Confirm limits on the target account"
        )
    return dict(
        route=route,
        source=REFERENCES[route],
        checked="2026-12-27",
        aspect=width / height,
        blockers=errors,
        warnings=warnings,
        manual=manual,
    )


def assess(root, a):
    info = inspect_media(a.route, a.file)
    emit(info)
    if info["blockers"]:
        raise SystemExit(1)


def learn(root, a):
    from proofs import export_path, proof

    if a.table.suffix.lower() == ".csv":
        with a.table.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
    else:
        rows = data(a.table)
    require(isinstance(rows, list) and rows, "Supply result rows")
    fields = (
        "route",
        "placement",
        "language",
        "audience",
        "distribution",
        "crosspost",
        "metric",
        "denominator_label",
        "unit",
    )
    groups = {}
    seen = set()
    for row in rows:
        require(
            all(
                str(row.get(k) or "").strip()
                for k in (*fields, "source", "published", "observed", "hypothesis")
            ),
            "Missing attribution, scope or definition",
        )
        file = export_path(root, row["file"])
        receipt = proof(root, file)
        require(row["sha256"] == receipt["sha256"], "Wrong cut: " + file.name)
        start, end = (
            dt.datetime.fromisoformat(row[k]) for k in ("published", "observed")
        )
        require(
            start.tzinfo and end.tzinfo and end > start,
            "Use timestamp offsets and positive observation windows",
        )
        window = (end - start).total_seconds()
        key = tuple(row[x] for x in fields) + (window,)
        identity = (key, row["sha256"], start)
        require(identity not in seen, "Duplicate measurement for " + file.name)
        seen.add(identity)

        def number(k):
            if row.get(k) in (None, ""):
                return None
            n = float(row[k])
            require(math.isfinite(n) and n >= 0, "Bad metric " + k)
            return n

        n, d = number("count"), number("denominator")
        ratio = n / d if n is not None and d else None
        row = dict(row, rate=ratio, elapsed_seconds=window)
        t = number("dip_second")
        if t is not None:
            require(receipt["kind"] == "video", "Retention needs a video")
            plan = data(Path(receipt["dependencies"][0]["path"]))
            require(
                digest(Path(receipt["dependencies"][0]["path"]))
                == receipt["dependencies"][0]["sha256"],
                "Edit plan changed",
            )
            row["moment"] = "Timing changed or unknown. Inspect the export manually."
            if plan.get("transition", {}).get("type") == "none" and not any(
                plan.get(k) for k in ("fit", "silence", "snap")
            ):
                cursor = 0
                for clip, dep in zip(plan["clips"], receipt["dependencies"][1:]):
                    if (
                        dep.get("derived")
                        or dep.get("end") is None
                        or set(clip) - {"src", "in", "out", "speed"}
                    ):
                        break
                    speed = float(clip.get("speed", 1))
                    stop = cursor + (dep["end"] - dep["start"]) / speed
                    if cursor <= t < stop:
                        row["moment"] = dict(
                            source=dep["id"],
                            second=round(dep["start"] + (t - cursor) * speed, 4),
                            cut_at=round(cursor, 4),
                        )
                        break
                    cursor = stop
        groups.setdefault(key, []).append(row)
    emit(
        dict(
            groups=list(groups.values()),
            guidance="No pooled totals. Compare only matched windows and definitions. Inspect the indicated moment and test one alternative. No causal claim or brand preference inferred.",
        )
    )
