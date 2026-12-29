"""Offline checks. No test in this module runs a compiler or loads a native plugin."""

from contextlib import redirect_stderr
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills" / "product-launch-video"
sys.path.insert(0, str(SKILL / "scripts"))
import glass
import launch
import studio
import timeline


class NativeGlassTests(unittest.TestCase):
    def setUp(self):
        glass.library.cache_clear()
        self.addCleanup(glass.library.cache_clear)

    def test_untrusted_brief_cannot_enable_compilation(self):
        with tempfile.TemporaryDirectory() as tmp, patch("glass.subprocess.run") as build:
            brief = Path(tmp) / "brief.json"
            out = Path(tmp) / "review"
            data = json.loads((SKILL / "examples/poster.json").read_text(encoding="utf-8"))
            data["allow_native_glass"] = True
            brief.write_text(json.dumps(data), encoding="utf-8")
            args = ["launch.py", "--brief", str(brief), "--out", str(out), "--proof"]
            with patch.object(sys, "argv", args), redirect_stderr(io.StringIO()) as log:
                with self.assertRaises(SystemExit) as stop:
                    launch.main()
            self.assertEqual(stop.exception.code, 2)
            self.assertIn("--allow-native-glass", log.getvalue())
            self.assertFalse(out.exists())
            plan = timeline.load(brief)
            studio.init(plan, {}, True)
            studio.init(plan, {})
            with self.assertRaisesRegex(ValueError, "--allow-native-glass"):
                studio.draw(15, 640)
            build.assert_not_called()

    def test_unverified_source_is_never_built(self):
        with patch("glass.SOURCE_SHA256", "0" * 64), patch("glass.subprocess.run") as build:
            with self.assertRaisesRegex(ValueError, "Unexpected optic.cpp"):
                glass.library(allow_native_glass=True)
            build.assert_not_called()

    def test_no_fallback_to_environment_compiler(self):
        with patch.object(Path, "resolve", return_value=Path("/outside/compiler")):
            with self.assertRaises(RuntimeError):
                glass.system_compiler()

    @unittest.skipUnless(sys.platform in ("linux", "darwin"), "Unsupported native host")
    def test_system_path_is_independent_of_environment(self):
        approved = Path("/usr/bin/clang++" if sys.platform == "darwin" else "/usr/bin/g++")
        with patch.dict(os.environ, {"PATH": "/ignored", "CXX": "/ignored"}, clear=True):
            if approved.is_file():
                self.assertEqual(glass.system_compiler(), str(approved.resolve()))
            else:
                with self.assertRaises(RuntimeError):
                    glass.system_compiler()

    @unittest.skipUnless(sys.platform in ("linux", "darwin"), "Unsupported native host")
    def test_private_build_ignores_compiler_and_temp_overrides(self):
        compiler = "/usr/bin/g++"
        fake = {k: "/ignored" for k in ("CXX", "PATH", "TMPDIR", "HOME", "CPATH", "COMPILER_PATH")}

        def check(command, *, cwd, env, input, check, timeout):
            self.assertEqual(command[0], compiler)
            self.assertEqual(Path(cwd).parent, Path("/tmp"))
            self.assertEqual(Path(cwd).stat().st_mode & 0o777, 0o700)
            self.assertEqual(Path(command[-1]).parent, Path(cwd).resolve())
            self.assertEqual(input, (SKILL / "scripts/optic.cpp").read_bytes())
            self.assertEqual(env, {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "TMPDIR": cwd, "HOME": cwd})
            self.assertTrue(check)
            self.assertGreater(timeout, 0)

        with (
            patch.dict(os.environ, fake, clear=True),
            patch("glass.system_compiler", return_value=compiler),
            patch("glass.subprocess.run", side_effect=check) as build,
            patch("glass.ct.CDLL") as load,
        ):
            glass.library(allow_native_glass=True)
            self.assertFalse(Path(build.call_args.kwargs["cwd"]).exists())
            with self.assertRaises(ValueError):
                glass.library()
            build.assert_called_once()
            load.assert_called_once()
