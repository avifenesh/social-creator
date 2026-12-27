"""Check decision boundaries using the same installed libraries as the editor."""

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

LIB = Path(__file__).resolve().parents[1] / "app/lib"
sys.path.insert(0, str(LIB))
import workflow
import proofs
import outcomes


class Decisions(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name).resolve()
        self.out = self.root / "exports"
        self.out.mkdir()
        self.put("selects.json", [])
        self.put("sources.json", [])

    def put(self, path, obj):
        f = self.root / path
        f.write_text(json.dumps(obj), encoding="utf-8")
        return f

    def test_removed_still(self):
        rows = []
        for tag in ["old", "new"]:
            f = self.put(tag + ".svg", tag)
            rows.append(
                dict(
                    id=tag,
                    path=str(f),
                    use="cleared",
                    evidence="fixture",
                    sha256=proofs.digest(f),
                )
            )
        self.put("sources.json", rows)
        self.put(
            "selects.json",
            [
                dict(asset="old", beat="cover", keep=True),
                dict(asset="new", beat="cover", keep=True, replaces=[1]),
            ],
        )
        trace = proofs.Trace(self.root)
        trace.original(self.root / "new.svg")
        with self.assertRaisesRegex(ValueError, "No kept selection"):
            trace.original(self.root / "old.svg")

    def test_normalize_beat(self):
        r = dict(asset="a", start=1, end=2)
        self.assertEqual(
            len(workflow.current([dict(r, keep=False), dict(r, keep=True, beat="")])), 1
        )

    def test_snap(self):
        plan = self.put(
            "cuts.json", dict(clips=[dict(src="source.mp4")], snap={"beats": True})
        )
        with self.assertRaisesRegex(ValueError, "snapping"):
            proofs.inputs(self.root, plan, proofs.Trace(self.root))

    def test_citation_cannot_replace_a_selection(self):
        f = self.put("source.mp4", "fixture")
        self.put(
            "sources.json",
            [
                dict(
                    id="source",
                    path=str(f),
                    use="cleared",
                    evidence="fixture",
                    sha256=proofs.digest(f),
                    duration=10,
                    video={"width": 720},
                )
            ],
        )
        trace = proofs.Trace(self.root)
        self.assertTrue(trace.original(f, citation=True)["citation"])
        with self.assertRaisesRegex(ValueError, "No kept selection"):
            trace.original(f)

    def test_timed_captions(self):
        f = self.root / "sample.srt"
        f.write_text(
            "1\n00:00:00,500 --> 00:00:02,000\nשורה ראשונה\n", encoding="utf-8"
        )
        track = proofs.caption_track(self.root, f, "he")
        from urllib.parse import unquote

        self.assertIn("00:00:00.500", unquote(track))
        self.assertIn("שורה ראשונה", unquote(track))

    def test_prices(self):
        evidence = self.put("price.txt", "159")
        self.put(
            "sources.json",
            [
                dict(
                    id="price",
                    path=str(evidence),
                    sha256=proofs.digest(evidence),
                    use="cleared",
                    evidence="fixture",
                )
            ],
        )
        plan = self.put(
            "text.json",
            dict(
                kind="text",
                route="fb-native",
                files=[dict(role="copy", path="post.txt")],
                evidence=["price"],
                facts=[dict(value="159", source="price", uses=["post.txt"])],
            ),
        )
        for value in ("1159", "1590", "159.95", "1,159", "1.159", "159,99"):
            with (
                self.subTest(value=value),
                self.assertRaisesRegex(ValueError, "Outdated"),
            ):
                (self.out / "post.txt").write_text(value)
                proofs.evaluate(self.root, plan)
        (self.out / "post.txt").write_text("מחיר 159 ₪.", encoding="utf-8")
        proofs.evaluate(self.root, plan)

    def test_audition_changes(self):
        from types import SimpleNamespace

        a = SimpleNamespace(
            left="exports/A.mp4",
            right="exports/B.mp4",
            join=2.0,
            output="review.html",
            reason=["A", "B"],
            pick="A",
        )
        for options in [
            {},
            {"silence": {"min": 1}, "transition": {"type": "none"}},
            {"fit": {"duration": 3}, "transition": {"type": "none"}},
        ]:
            with (
                self.subTest(options=options),
                patch.object(proofs.Trace, "trace"),
                patch.object(proofs, "proof") as proof,
                patch.object(proofs, "runtime") as run,
            ):
                proof.side_effect = [
                    dict(
                        kind="video",
                        sha256=k,
                        dependencies=[
                            dict(
                                path=str(
                                    self.put(
                                        k + ".json",
                                        dict(
                                            clips=[
                                                {"src": k, "out": 2},
                                                {"src": "body"},
                                            ],
                                            **options,
                                        ),
                                    )
                                )
                            )
                        ],
                    )
                    for k in ("A", "B")
                ]
                with self.assertRaisesRegex(ValueError, "straight cuts"):
                    proofs.audition(self.root, a)
                run.assert_not_called()

    def test_120_seconds(self):
        probe = dict(
            video=dict(width=720, height=1280, fps=30, codec="h264", pix_fmt="yuv420p"),
            size_bytes=1_000_000,
            duration=120,
        )
        for route in ("ig-api", "fb-page-api", "fb-native"):
            info = outcomes.inspect_media(route, Path("test.mp4"), probe=probe)
            self.assertEqual(bool(info["blockers"]), route == "fb-page-api", route)


if __name__ == "__main__":
    unittest.main()
