import tempfile
import unittest
from pathlib import Path

from installer_fixture import BASH, NAME, POWERSHELL, prepare
from fake_git_fixture import invoke_fake


class DependencyPreflightTest(unittest.TestCase):
    def exercise(self, backend):
        with tempfile.TemporaryDirectory(prefix="deps-") as directory:
            repo = prepare(directory)
            root = Path(directory) / "skills"
            current = root / NAME
            current.mkdir(parents=True)
            (current / "SKILL.md").write_text("previous")
            result, log = invoke_fake(backend, repo, root, "missing")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Invalid skill source", result.stdout + result.stderr)
            self.assertEqual((current / "SKILL.md").read_text(), "previous")
            self.assertEqual(sorted(p.name for p in root.iterdir()), [NAME])
            self.assertFalse(list((Path(directory) / "scratch").iterdir()))
            self.assertEqual(log.count("|rev-parse HEAD"), 2)

    @unittest.skipUnless(BASH, "Bash is not installed")
    def test_bash_checks_every_dependency_before_replacing_any_skill(self):
        self.exercise("bash")

    @unittest.skipUnless(POWERSHELL, "PowerShell is not installed")
    def test_powershell_checks_every_dependency_before_replacing_any_skill(self):
        self.exercise("powershell")
