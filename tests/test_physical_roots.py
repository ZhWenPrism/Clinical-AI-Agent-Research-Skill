import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from installer_fixture import NAME, POWERSHELL, invoke, prepare, quote_ps


@unittest.skipUnless(POWERSHELL, "PowerShell is not installed")
class PhysicalRootTest(unittest.TestCase):
    def test_aliases_of_the_same_root_are_installed_once(self):
        with tempfile.TemporaryDirectory(prefix="alias-") as directory:
            repo = prepare(directory)
            real = Path(directory) / "real"
            root = real / "skills"
            current = root / NAME
            current.mkdir(parents=True)
            (current / "SKILL.md").write_text("previous")
            alias = Path(directory) / "alias"
            if os.name == "nt":
                script = ("New-Item -ItemType Junction -Path " + quote_ps(alias)
                          + " -Target " + quote_ps(real) + " | Out-Null")
                result = subprocess.run([POWERSHELL, "-NoProfile", "-Command", script],
                                        capture_output=True, text=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stderr)
            else:
                alias.symlink_to(real, target_is_directory=True)
            try:
                result = invoke("powershell", repo, root, alias / "skills")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.count("Installed " + NAME), 1)
                backups = list(root.glob(".clinical-ai-agent-research-backups/*/" + NAME + "/SKILL.md"))
                self.assertEqual(len(backups), 1)
                self.assertEqual(backups[0].read_text(), "previous")
            finally:
                if os.name == "nt":
                    alias.rmdir()
                else:
                    alias.unlink()
