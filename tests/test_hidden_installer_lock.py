import os
import tempfile
import unittest
from pathlib import Path

from installer_fixture import NAME, POWERSHELL, invoke, prepare


@unittest.skipUnless(POWERSHELL, "PowerShell is not installed")
class HiddenLockTest(unittest.TestCase):
    def test_hidden_lock_is_removed_and_installation_can_be_repeated(self):
        with tempfile.TemporaryDirectory(prefix="hidden-lock-") as directory:
            repo = prepare(directory)
            root = Path(directory) / "skills"
            prelude = r"""
function New-Item {
    [CmdletBinding()]
    param([string]$Path, [string]$ItemType, [switch]$Force)
    $Item = Microsoft.PowerShell.Management\New-Item @PSBoundParameters
    if ($Path.EndsWith(".clinical-ai-agent-research.lock") -and @@WINDOWS@@) {
        $Item.Attributes = $Item.Attributes -bor [System.IO.FileAttributes]::Hidden
    }
    $Item
}
""".replace("@@WINDOWS@@", "$true" if os.name == "nt" else "$false")
            for _ in range(2):
                result = invoke("powershell", repo, root, root, prelude=prelude)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse((root / ".clinical-ai-agent-research.lock").exists(), result.stderr)
                self.assertEqual((root / NAME / "SKILL.md").read_text(), "edition one")
