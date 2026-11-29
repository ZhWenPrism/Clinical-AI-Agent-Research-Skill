import os
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


def find_bash():
    git = shutil.which("git")
    if os.name == "nt" and git:
        for rel in ("bin/bash.exe", "usr/bin/bash.exe"):
            candidate = Path(git).resolve().parents[1] / rel
            if candidate.is_file():
                return str(candidate)
    return shutil.which("bash")


BASH = find_bash()


@unittest.skipUnless(BASH, "Bash is not installed")
class InstallerOptionsTest(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run([BASH, (ROOT / "install.sh").as_posix(), *args],
                              capture_output=True, text=True, encoding="utf-8", timeout=20)

    def test_missing_values_are_usage_errors(self):
        for option in ("--target", "--codex-root", "--claude-root"):
            with self.subTest(option=option):
                result = self.invoke(option)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("Missing value for " + option, result.stderr)

    def test_empty_values_and_following_flags_are_rejected_during_parsing(self):
        for option in ("--target", "--codex-root", "--claude-root"):
            for value in ("", "--skip-dependencies"):
                with self.subTest(option=option, value=value):
                    result = self.invoke("--target", "invalid", option, value)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn("Missing value for " + option, result.stderr)

    def test_help_remains_read_only(self):
        result = self.invoke("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Usage:", result.stdout)

    def test_explicit_paths_with_spaces_are_consumed_as_single_arguments(self):
        result = self.invoke("--target", "invalid", "--codex-root", "path with spaces",
                             "--claude-root", "another path")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("Invalid target: invalid", result.stderr)
