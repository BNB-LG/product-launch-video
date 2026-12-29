"""Keep the Linux wheel lock complete without requiring network access or local wheel files."""

from pathlib import Path
import re
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills" / "product-launch-video"


class DependencyLockTests(unittest.TestCase):
    def test_linux_runtime_wheel_pins(self):
        lines = (SKILL / "requirements-linux-x86_64-cp312.txt").read_text(encoding="utf-8").splitlines()
        self.assertIn("--require-hashes", lines)
        self.assertIn("--only-binary :all:", lines)
        pins = {}
        for line in lines:
            if not line or line.startswith("#") or line in ("--only-binary :all:", "--require-hashes"):
                continue
            pin = re.fullmatch(r"([a-z0-9-]+)==([0-9]+(?:\.[0-9]+)+) --hash=sha256:[0-9a-f]{64}", line)
            self.assertIsNotNone(pin, line)
            self.assertNotIn(pin[1], pins)
            pins[pin[1]] = pin[2]

        portable = (SKILL / "requirements.txt").read_text(encoding="utf-8").splitlines()
        direct = {
            re.split("[<>=]", line)[0].lower() for line in portable if line and not line.startswith("#")
        }
        self.assertEqual(set(pins), direct | {"pybind11"})
        self.assertIn(f"skia-python=={pins['skia-python']}", portable)
