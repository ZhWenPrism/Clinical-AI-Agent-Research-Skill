from pathlib import Path
import tempfile
import unittest

import installer_fixture as fixture


class InstallBackupCollisionTest(unittest.TestCase):
    def exercise(self, backend):
        with tempfile.TemporaryDirectory() as directory:
            repo = fixture.prepare(directory)
            root = Path(directory).resolve() / "skills"
            current = root / fixture.NAME
            current.mkdir(parents=True)
            (current / "SKILL.md").write_text("previous", encoding="utf-8")
            first = fixture.invoke(backend, repo, root, root, fixed_clock=True)
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            (repo / fixture.NAME / "SKILL.md").write_text("edition two", encoding="utf-8")
            second = fixture.invoke(backend, repo, root, root, fixed_clock=True)
            self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
            self.assertEqual((current / "SKILL.md").read_text(encoding="utf-8"), "edition two")
            backups = list((root / ".clinical-ai-agent-research-backups").glob("*"))
            self.assertEqual(len(backups), 2)
            contents = {(backup / fixture.NAME / "SKILL.md").read_text(encoding="utf-8")
                        for backup in backups}
            self.assertEqual(contents, {"previous", "edition one"})
            self.assertFalse(list(root.glob(".clinical-ai-agent-research-stage*")))

    @unittest.skipUnless(fixture.BASH, "Bash is not installed")
    def test_bash_repeated_updates_keep_both_backups(self):
        self.exercise("bash")

    @unittest.skipUnless(fixture.POWERSHELL, "PowerShell is not installed")
    def test_powershell_repeated_updates_keep_both_backups(self):
        self.exercise("powershell")
