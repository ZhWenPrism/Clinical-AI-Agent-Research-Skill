import tempfile
import unittest
from pathlib import Path

from installer_fixture import NAME, POWERSHELL, invoke, prepare


@unittest.skipUnless(POWERSHELL, "PowerShell is not installed")
class SkillFileContractTest(unittest.TestCase):
    def test_directory_named_skill_md_is_rejected_before_installation(self):
        with tempfile.TemporaryDirectory(prefix="skill-file-") as directory:
            repo = prepare(directory)
            source = repo / NAME / "SKILL.md"
            source.unlink()
            source.mkdir()
            target = Path(directory) / "skills"
            result = invoke("powershell", repo, target, target)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("custom skill folder is missing", result.stderr)
            self.assertFalse((target / NAME).exists())
            self.assertFalse(list(target.glob(".clinical-ai-agent-research-stage*")))

    def test_regular_skill_file_still_installs(self):
        with tempfile.TemporaryDirectory(prefix="skill-file-") as directory:
            repo = prepare(directory)
            target = Path(directory) / "skills"
            result = invoke("powershell", repo, target, target)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((target / NAME / "SKILL.md").read_text(), "edition one")
