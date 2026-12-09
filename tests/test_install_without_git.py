from pathlib import Path
import tempfile
import unittest

import installer_fixture as fixture


class InstallWithoutGitTest(unittest.TestCase):
    def exercise(self, backend, skip):
        with tempfile.TemporaryDirectory() as directory:
            repo = fixture.prepare(directory)
            roots = [Path(directory).resolve() / name for name in ("codex", "claude")]
            result = fixture.invoke(backend, repo, *roots, no_git=True, skip=skip)
            if skip:
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                for root in roots:
                    self.assertEqual((root / fixture.NAME / "SKILL.md").read_text(encoding="utf-8"),
                                     "edition one")
            else:
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Git is required", result.stdout + result.stderr)
                self.assertFalse(any((root / fixture.NAME).exists() for root in roots))

    @unittest.skipUnless(fixture.BASH, "Bash is not installed")
    def test_bash_local_copy_needs_no_git(self):
        self.exercise("bash", True)

    @unittest.skipUnless(fixture.POWERSHELL, "PowerShell is not installed")
    def test_powershell_local_copy_needs_no_git(self):
        self.exercise("powershell", True)

    @unittest.skipUnless(fixture.BASH, "Bash is not installed")
    def test_bash_dependencies_still_require_git(self):
        self.exercise("bash", False)

    @unittest.skipUnless(fixture.POWERSHELL, "PowerShell is not installed")
    def test_powershell_dependencies_still_require_git(self):
        self.exercise("powershell", False)
