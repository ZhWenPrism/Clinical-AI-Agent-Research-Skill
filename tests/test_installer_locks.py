import tempfile
import unittest
from pathlib import Path

from installer_fixture import BASH, NAME, POWERSHELL, invoke, prepare

LOCK = ".clinical-ai-agent-research.lock"


class InstallerLockTest(unittest.TestCase):
    def exercise_busy(self, backend):
        with tempfile.TemporaryDirectory(prefix="lock-") as directory:
            repo = prepare(directory)
            first, second = (Path(directory) / name for name in ("first", "second"))
            for root in (first, second):
                current = root / NAME
                current.mkdir(parents=True)
                (current / "SKILL.md").write_text("previous")
            busy = second / LOCK
            busy.mkdir()
            (busy / "owner").write_text("another installer")
            result = invoke(backend, repo, first, second)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Installation already in progress", result.stdout + result.stderr)
            for root in (first, second):
                self.assertEqual((root / NAME / "SKILL.md").read_text(), "previous")
                self.assertFalse((root / ".clinical-ai-agent-research-backups").exists())
            self.assertFalse((first / LOCK).exists())
            self.assertEqual((busy / "owner").read_text(), "another installer")

    def exercise_release(self, backend):
        with tempfile.TemporaryDirectory(prefix="lock-") as directory:
            repo = prepare(directory)
            root = Path(directory) / "skills"
            result = invoke(backend, repo, root, root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse((root / LOCK).exists())
            result = invoke(backend, repo, repo, repo)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((repo / LOCK).exists())

    @unittest.skipUnless(BASH, "Bash is not installed")
    def test_bash_busy_root_leaves_all_destinations_unchanged(self):
        self.exercise_busy("bash")

    @unittest.skipUnless(POWERSHELL, "PowerShell is not installed")
    def test_powershell_busy_root_leaves_all_destinations_unchanged(self):
        self.exercise_busy("powershell")

    @unittest.skipUnless(BASH, "Bash is not installed")
    def test_bash_releases_owned_locks_on_success_and_failure(self):
        self.exercise_release("bash")

    @unittest.skipUnless(POWERSHELL, "PowerShell is not installed")
    def test_powershell_releases_owned_locks_on_success_and_failure(self):
        self.exercise_release("powershell")
