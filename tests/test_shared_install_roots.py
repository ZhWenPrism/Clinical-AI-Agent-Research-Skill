from pathlib import Path
import tempfile
import unittest

import installer_fixture as fixture


class SharedInstallRootsTest(unittest.TestCase):
    def exercise(self, backend):
        for previous in (False, True):
            with self.subTest(previous=previous), tempfile.TemporaryDirectory() as directory:
                repo = fixture.prepare(directory)
                root = Path(directory).resolve() / "shared skills"
                if previous:
                    current = root / fixture.NAME
                    current.mkdir(parents=True)
                    (current / "SKILL.md").write_text("previous", encoding="utf-8")
                result = fixture.invoke(backend, repo, root, str(root) + "/.")
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(result.stdout.count("Installed "), 1)
                self.assertEqual((root / fixture.NAME / "SKILL.md").read_text(encoding="utf-8"),
                                 "edition one")
                backups = list((root / ".clinical-ai-agent-research-backups").glob("*"))
                self.assertEqual(len(backups), int(previous))

    @unittest.skipUnless(fixture.BASH, "Bash is not installed")
    def test_bash_shared_root(self):
        self.exercise("bash")

    @unittest.skipUnless(fixture.POWERSHELL, "PowerShell is not installed")
    def test_powershell_shared_root(self):
        self.exercise("powershell")
