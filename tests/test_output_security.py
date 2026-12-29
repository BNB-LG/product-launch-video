"""Local output controls with synthetic projects and a permissive child umask."""

import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "product-launch-video" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from private_output import private_directory


@unittest.skipUnless(os.name == "posix", "POSIX output permissions")
class OutputSecurityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()

    def cli(self, script, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / script), *args],
            cwd=self.home,
            env={"HOME": str(self.home), "PATH": os.environ["PATH"], "PYTHONDONTWRITEBYTECODE": "1"},
            capture_output=True,
            text=True,
            timeout=30,
            umask=0,
        )

    def test_private_project_including_missing_intermediate_directories(self):
        parent = self.home / "projects"
        parent.mkdir()
        parent.chmod(0o755)
        out = parent / "client" / "demo"
        args = ["new_project.py", "--template", "assistant", "--out", out]
        result = self.cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(stat.S_IMODE(parent.stat().st_mode), 0o755)
        for path in (out.parent, out):
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o700)
        brief = out / "brief.json"
        self.assertEqual(stat.S_IMODE(brief.stat().st_mode), 0o600)
        brief.write_text("preserve")
        self.assertNotEqual(self.cli(*args).returncode, 0)
        self.assertEqual(brief.read_text(), "preserve")

    def test_block_shared_writable_parent_before_creation(self):
        shared = self.home / "shared"
        shared.mkdir()
        shared.chmod(0o777)
        with self.assertRaises(PermissionError):
            private_directory(shared / "missing" / "review")
        self.assertFalse((shared / "missing").exists())
        self.assertEqual(stat.S_IMODE(shared.stat().st_mode), 0o777)

    def test_resuming_requires_an_existing_private_directory(self):
        job = self.home / "job"
        with self.assertRaises(FileNotFoundError):
            private_directory(job, create=False, exist_ok=True)
        self.assertFalse(job.exists())
        self.assertEqual(private_directory(job), job)
        self.assertEqual(private_directory(job, create=False, exist_ok=True), job)
        job.chmod(0o755)
        with self.assertRaises(PermissionError):
            private_directory(job, create=False, exist_ok=True)
        self.assertEqual(stat.S_IMODE(job.stat().st_mode), 0o755)

    def test_reject_linked_parents_and_ambiguous_paths(self):
        link = self.home / "link"
        link.symlink_to(self.home, target_is_directory=True)
        with self.assertRaises(PermissionError):
            private_directory(link / "out")
        with self.assertRaises(PermissionError):
            private_directory(link, create=False, exist_ok=True)
        with self.assertRaises(ValueError):
            private_directory(self.home / "missing" / ".." / "out")
        self.assertFalse((self.home / "out").exists())
        self.assertFalse((self.home / "missing").exists())

    def test_renderer_never_resolves_a_dangling_output_link(self):
        target = self.home / "unintended"
        alias = self.home / "out"
        alias.symlink_to(target, target_is_directory=True)
        result = self.cli(
            "launch.py",
            "--brief",
            SCRIPTS.parent / "examples" / "assistant.json",
            "--out",
            alias,
            "--proof",
            "--width",
            "640",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("new output directory", result.stderr)
        self.assertTrue(alias.is_symlink())
        self.assertFalse(target.exists())
