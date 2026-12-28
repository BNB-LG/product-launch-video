"""Local renderer contracts. Set PLV_INTEGRATION=1 for real FFmpeg builds."""

import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave

import numpy as np
from PIL import Image, ImageStat
import skia

SKILL = Path(__file__).resolve().parents[1] / "skills" / "product-launch-video"
SOFTWARE = SKILL / "examples" / "software.zh.json"
sys.path.insert(0, str(SKILL / "scripts"))
import prepare_visual
import score
import studio
import timeline


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


class TimelineTests(unittest.TestCase):
    def test_packaged_briefs_are_self_contained(self):
        for example in (SKILL / "examples").glob("*.json"):
            with self.subTest(file=example.name):
                plan = timeline.load(example)
                score.validate(plan)
                self.assertEqual(plan["brand"]["status"], "concept")
                self.assertEqual(plan["brand"]["direction"]["budget_usd"], 0)
                self.assertNotIn("logo", plan["brand"])
                self.assertFalse(any("media" in s or "after" in s for s in plan["shots"]))

    def test_global_beat_clock_at_fractional_tempo_and_phase(self):
        brief = read(SOFTWARE)
        for phase in (-151, 0, 116):
            with self.subTest(offset_ms=phase):
                plan = timeline.compile_plan(dict(brief, bpm=117.3, offset_ms=phase))
                beats = last = 0
                for shot in plan["shots"]:
                    self.assertEqual(last, shot["start"])
                    self.assertEqual(last, shot["at"]["cut"])
                    beats += shot["beats"]
                    last = round((60 * beats / 117.3 + phase / 1000) * 30)
                    self.assertEqual(last, shot["end"])
                    self.assertTrue(all(shot["start"] <= f < last for f in shot["at"].values()))
                self.assertEqual(plan["frames"], last)
                events = [e["frame"] for e in plan["events"]]
                self.assertEqual(events, sorted(f for s in plan["shots"] for f in s["at"].values()))

    def test_typing_finishes_before_click(self):
        plan = timeline.load(SOFTWARE)
        self.assertEqual((plan["fps"], plan["frames"], len(plan["shots"])), (30, 780, 9))
        prompt = next(s for s in plan["shots"] if s["type"] == "prompt")
        keys = [prompt["at"][f"key{i}"] for i in range(len(prompt["input"]))]
        self.assertEqual(keys, sorted(set(keys)))
        self.assertGreaterEqual(prompt["at"]["click"] - keys[-1], 8)

    def test_facts_timing_and_input_guards(self):
        for patch in (
            dict(status="live"),
            dict(status="beta"),
            dict(status="soon"),
            dict(locale="xx"),
            dict(category="unknown"),
            dict(paper="#abc"),
            dict(offset_ms=201),
            dict(bpm=0),
            dict(bpm=float("nan")),
            dict(feature="two\nlines"),
            dict(cta=""),
            dict(brand="password:"),
        ):
            with self.subTest(fields=list(patch)), self.assertRaises(ValueError):
                timeline.compile_plan(dict(read(SOFTWARE), **patch))
        timeline.compile_plan(dict(read(SOFTWARE), status="beta", evidence="Fixture release notes"))

    def test_bad_scene_contracts_are_rejected(self):
        for kind, patch in (
            ("hook", dict(type="end")),
            ("hook", dict(beats=3)),
            ("canvas", dict(fit="stretch")),
            ("canvas", dict(button="")),
            ("prompt", dict(input="字" * 80)),
            ("prompt", dict(media="unsupported.png")),
            ("sample", dict(points=[[0.1, 0.1]] * 4)),
            ("sample", dict(points=[[0, 0]] * 5)),
            ("reveal", dict(palette=["fff"] * 4)),
            ("reveal", dict(beats=4)),
            ("choices", dict(selected=True)),
            ("choices", dict(selected=3)),
            ("code", dict(lines=[])),
            ("result", dict(rows=[["label"]])),
            ("end", dict(type="canvas")),
        ):
            brief = read(SOFTWARE)
            next(s for s in brief["shots"] if s["type"] == kind).update(patch)
            with self.subTest(kind=kind, fields=list(patch)), self.assertRaises(ValueError):
                timeline.compile_plan(brief)

    def test_runtime_bounds_agree_with_audio(self):
        brief = read(SOFTWARE)
        brief["shots"] = [brief["shots"][i] for i in (0, 1, 7, 8)]
        for beats, valid in ((5, False), (6, True)):
            for shot in brief["shots"]:
                shot["beats"] = beats
            if valid:
                score.validate(timeline.compile_plan(brief))
            else:
                with self.assertRaises(ValueError):
                    timeline.compile_plan(brief)
        brief = read(SOFTWARE)
        for shot in brief["shots"]:
            shot["beats"] = 20
        with self.assertRaises(ValueError):
            timeline.compile_plan(brief)


class ArtworkTests(unittest.TestCase):
    def test_swatches_match_source_and_export(self):
        plan = timeline.load(SOFTWARE)
        studio.init(plan, {})
        shots = {s["type"]: s for s in plan["shots"]}
        sample = shots["sample"]
        studio.draw(sample["end"] - 1, 640)
        pixels = studio.sunset().toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
        h, w = pixels.shape[:2]
        for color, (x, y) in zip(sample["colors"], sample["points"]):
            rgb = np.array(list(bytes.fromhex(color)), dtype=int)
            # The illustration includes deterministic paper grain. Allow rasterizer rounding.
            actual = pixels[round(y * h), round(x * w), :3]
            np.testing.assert_allclose(actual, rgb, rtol=0, atol=5)
        self.assertEqual(sample["colors"], shots["reveal"]["palette"])
        css = "\n".join(shots["code"]["lines"])
        self.assertEqual(re.findall(r"#([A-F0-9]{6})", css), sample["colors"])
        for _, value in shots["result"]["rows"]:
            self.assertIn(value[4:-1] + ":", css)

    def test_contrast_and_readability(self):
        plan = timeline.load(SOFTWARE)
        plan["brand"]["ink"] = plan["brand"]["paper"]
        with self.assertRaises(ValueError):
            studio.init(plan, {})
        plan = timeline.load(SOFTWARE)
        studio.init(plan, {})
        plan["shots"][0]["title"] = "字" * 60
        with self.assertRaises(ValueError):
            studio.draw(22, 640)

    def test_local_visual_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "project"
            root.mkdir()
            inside = root / "frame.png"
            Image.new("RGB", (64, 36), "#EE5D51").save(inside)
            outside = Path(tmp) / "outside.png"
            shutil.copyfile(inside, outside)
            for name in ("../outside.png", str(outside), "missing.png", "https://example.invalid/a.png"):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    prepare_visual.resolve(root, name)
            plan = timeline.load(SOFTWARE)
            media = prepare_visual.collect(plan, root / "brief.json", root, inside)
            reveal = next(s for s in plan["shots"] if s["type"] == "reveal")
            target = f"{reveal['index']}:media"
            self.assertEqual(list(media), [target])
            self.assertEqual(media[target]["kind"], "image")

    def test_portrait_reflows_text_and_preserves_ui(self):
        plan = timeline.load(SOFTWARE)
        plan["brand"]["portrait"] = True
        studio.init(plan, {})
        scene = next(s for s in plan["shots"] if s["type"] == "choices")
        image = studio.draw(scene["at"]["click"] + 10, 640)
        self.assertEqual((image.width(), image.height()), (360, 640))
        rgb = image.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)[:, :, :3]
        # Header, the complete widescreen panel and the footer all carry readable content.
        for y0, y1 in ((100, 200), (220, 410), (480, 565)):
            self.assertGreater(float(rgb[y0:y1].std()), 25)
        active = np.array(list(bytes.fromhex(plan["brand"]["accent"])))
        self.assertGreater(np.count_nonzero(np.all(rgb[220:410] == active, axis=2)), 500)


@unittest.skipUnless(os.getenv("PLV_INTEGRATION") == "1", "Set PLV_INTEGRATION=1 for FFmpeg builds")
class InstalledSkillTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        self.project = home / "my project 拾色"
        install = home / ".agents" / "skills" / SKILL.name
        shutil.copytree(SKILL, install, ignore=shutil.ignore_patterns("__pycache__"))
        self.launch = install / "scripts" / "launch.py"
        # Start with an allowlist so the build never inherits any API credentials.
        self.env = dict(
            PATH=os.environ["PATH"],
            HOME=str(home),
            OPENBLAS_NUM_THREADS="1",
            PYTHONDONTWRITEBYTECODE="1",
            PYTHONUTF8="1",
            PYTHONNOUSERSITE="1",
        )
        self.env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(home), os.getenv("PYTHONPATH")]))
        self.guard = home / "offline"
        (home / "sitecustomize.py").write_text(
            "import sys, pathlib\n"
            "guard = pathlib.Path(__file__).with_name('offline')\n"
            "guard.touch()\n"
            "def offline(event, args):\n"
            "    if event in ('socket.connect','socket.sendto','socket.getaddrinfo','urllib.Request'):\n"
            "        guard.write_text(event)\n"
            "        raise AssertionError('Network access in local renderer')\n"
            "sys.addaudithook(offline)\n",
            encoding="utf-8",
        )
        starter = self.launch.with_name("new_project.py")
        subprocess.run(
            [sys.executable, str(starter), "--template", SOFTWARE.stem, "--out", self.project.name],
            check=True,
            cwd=home,
            env=self.env,
            stdout=subprocess.PIPE,
            timeout=30,
        )
        self.assertEqual(read(self.project / "brief.json"), read(SOFTWARE))

    def run_cli(self, *args, success=True):
        cmd = [
            sys.executable,
            str(self.launch),
            "--brief",
            "brief.json",
            "--out",
            "build",
            "--width",
            "640",
            "--jobs",
            "2",
            *args,
        ]
        proc = subprocess.run(
            cmd,
            cwd=self.project,
            env=self.env,
            text=True,
            timeout=360,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        self.assertEqual(proc.returncode == 0, success, proc.stdout)
        self.assertEqual(self.guard.read_bytes(), b"")
        return self.project / "build"

    def check_outputs(self, out, expected_size):
        plan, mix = read(out / "plan.json"), read(out / "score.json")
        self.assertIsNone(mix["music"])
        self.assertEqual(mix["cue_count"], len(plan["events"]))
        with wave.open(str(out / "master.wav")) as wav:
            self.assertEqual((wav.getnchannels(), wav.getframerate()), (2, 48000))
            self.assertEqual(wav.getnframes(), plan["frames"] * 1600)
        for filename, expected in (("beats.csv", plan["shots"]), ("cues.csv", plan["events"])):
            with (out / filename).open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), len(expected))
            if filename == "cues.csv":
                self.assertEqual([int(r["frame"]) for r in rows], [e["frame"] for e in expected])
            else:
                self.assertEqual([int(r["end_exclusive"]) for r in rows], [s["end"] for s in expected])
        for scene in plan["shots"]:
            proofs = list((out / "proof").glob(scene["id"] + "-*.png"))
            self.assertGreaterEqual(len(proofs), 1)
            for path in proofs:
                with Image.open(path) as im:
                    self.assertEqual(im.size, expected_size)
                    self.assertGreater(ImageStat.Stat(im.convert("L")).stddev[0], 8)
        with Image.open(out / "storyboard.png") as board:
            self.assertGreaterEqual(board.width, expected_size[0] * 3)
            self.assertGreaterEqual(board.height, expected_size[1] * 3)
            board.verify()

    def test_zh_portrait_proof_and_output_collision(self):
        out = self.run_cli("--proof", "--portrait")
        self.check_outputs(out, (360, 640))
        self.assertFalse(list(out.glob("*.mp4")))
        digest = sha256((out / "plan.json").read_bytes()).digest()
        self.run_cli("--proof", success=False)
        self.assertEqual(sha256((out / "plan.json").read_bytes()).digest(), digest)

    def test_zh_landscape_render_and_decode(self):
        out = self.run_cli()
        self.check_outputs(out, (640, 360))
        self.assertTrue((out / "draft.mp4").is_file())
        self.assertFalse((out / "candidate.mp4").exists())
        report = read(out / "qa" / "report.json")
        self.assertTrue(report["technical_pass"], report["errors"])
        self.assertTrue(report["manual_review_required"])
        self.assertEqual(report["video"]["decoded_frames"], 780)
        self.assertLessEqual(report["audio"]["true_peak_dbtp"], -1)
        self.assertAlmostEqual(report["audio"]["decoded_samples_per_channel"], 780 * 1600, delta=1024)


if __name__ == "__main__":
    unittest.main()
