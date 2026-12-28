"""Failure-focused tests for editors using their own products."""

import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills" / "product-launch-video"
sys.path.insert(0, str(SKILL / "scripts"))
import timeline
import board
import verify
import score


class EditorTests(unittest.TestCase):
    def setUp(self):
        self.brief = json.loads((SKILL / "examples/projector.json").read_text(encoding="utf-8"))

    def test_hardware_with_only_licensed_footage(self):
        shots = self.brief["shots"]
        self.brief["shots"] = [
            shots[0],
            dict(shots[4], media="use.mov"),
            dict(shots[4], media="outcome.mp4"),
            shots[-1],
        ]
        self.assertEqual(timeline.compile_plan(self.brief)["frames"], 360)

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg needed")
    def test_sparse_hardware_effects(self):
        shots = self.brief["shots"]
        self.brief["shots"] = [
            shots[0],
            dict(shots[4], media="use.mov"),
            dict(shots[4], media="outcome.mp4"),
            shots[-1],
        ]
        plan = timeline.compile_plan(self.brief)
        with tempfile.TemporaryDirectory() as d:
            mix = score.render(plan, None, Path(d) / "master.wav")
            self.assertTrue(-17.4 <= mix["lufs_i"] <= -15)
            self.assertLess(mix["dBTP"], -2.5)

    def test_procedural_media_and_caption_guards(self):
        for i, patch in (
            (0, dict(media="ignored.png")),
            (2, dict(media="ignored.png")),
            (3, dict(portrait_caption=123)),
            (4, dict(palette=["FF0000"] * 3)),
        ):
            b = copy.deepcopy(self.brief)
            b["shots"][i].update(patch)
            with self.assertRaises(ValueError):
                timeline.compile_plan(b)

    def test_private_fields_never_copied_into_plan(self):
        for name in ["api_key", "leaplark_api_key", "Token", "password", "private-key"]:
            self.brief["direction"]["references"] = [{name: "omitted"}]
            with self.assertRaises(ValueError):
                timeline.compile_plan(self.brief)

    def test_board_shows_post_click_feedback(self):
        for scene in timeline.compile_plan(self.brief)["shots"]:
            f = board.preview_frame(scene)
            self.assertTrue(scene["start"] <= f < scene["end"])
            if "click" in scene["at"]:
                self.assertGreater(f, scene["at"]["click"])

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg needed")
    def test_portrait_blank_detection_ignores_preview_margins(self):
        with tempfile.TemporaryDirectory() as d:
            for color in ["black", "white"]:
                path = Path(d) / (color + ".mp4")
                subprocess.run(
                    [
                        "ffmpeg",
                        "-v",
                        "error",
                        "-f",
                        "lavfi",
                        "-i",
                        f"color={color}:size=90x160:duration=0.3:rate=30",
                        "-c:v",
                        "libx264",
                        "-threads",
                        "1",
                        str(path),
                    ],
                    check=True,
                )
                y, _, sample = verify.decode_video(path, {0}, portrait=True)
                self.assertEqual(sample[0].size, (640, 360))
                self.assertTrue((y < 3).all() if color == "black" else (y > 252).all())


if __name__ == "__main__":
    unittest.main()
