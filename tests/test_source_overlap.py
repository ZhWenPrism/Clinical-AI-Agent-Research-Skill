import tempfile
import unittest
from pathlib import Path

from installer_fixture import BASH, NAME, POWERSHELL, invoke, prepare


class SourceOverlapTest(unittest.TestCase):
    def exercise(self, backend):
        with tempfile.TemporaryDirectory(prefix="overlap-") as directory:
            repo = prepare(directory)
            original = (repo / NAME / "SKILL.md").read_bytes()
            result = invoke(backend, repo, repo, repo)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("overlap", (result.stdout + result.stderr).lower())
            self.assertEqual((repo / NAME / "SKILL.md").read_bytes(), original)
            self.assertFalse((repo / ".clinical-ai-agent-research-backups").exists())
            self.assertFalse(list(repo.glob(".clinical-ai-agent-research-stage*")))

    @unittest.skipUnless(BASH, "Bash is not installed")
    def test_bash_cannot_replace_its_own_source(self):
        self.exercise("bash")

    @unittest.skipUnless(POWERSHELL, "PowerShell is not installed")
    def test_powershell_cannot_replace_its_own_source(self):
        self.exercise("powershell")
