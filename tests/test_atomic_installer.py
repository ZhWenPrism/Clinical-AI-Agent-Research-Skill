import os
from pathlib import Path
import stat
import re
import shutil
import subprocess
import tempfile
import unittest
from test_installer_options import BASH, ROOT

POWERSHELL = shutil.which("pwsh")
NAME = "clinical-ai-agent-research"


def quoted_ps(path):
    return "'" + str(path).replace("'", "''") + "'"


def invoke_bash(root, failure):
    text = (ROOT / "install.sh").read_text(encoding="utf-8")
    function = re.search(r"(?ms)^install_skill_folder\(\) \{\n.*?^\}", text).group(0)
    script = "set -euo pipefail\n" + function + "\nbackup_stamp=fixed\n"
    if failure == "copy":
        script += 'cp() { command cp "$@"; return 1; }\n'
    if failure == "rename":
        script += 'mv() { case "${@: -2:1}" in */.clinical-ai-agent-research-stage.*) return 1;; esac; command mv "$@"; }\n'
    script += 'install_skill_folder "$1" clinical-ai-agent-research "$2"\n'
    return subprocess.run([BASH, "-c", script, "installer-test",
                           (ROOT / NAME).as_posix(), root.as_posix()],
                          capture_output=True, text=True, encoding="utf-8", timeout=30)


def invoke_powershell(root, failure):
    script = r"""
$ErrorActionPreference = "Stop"
$ApprovedRoot = [System.IO.Path]::GetFullPath(@@ROOT@@)
$Prefix = $ApprovedRoot.TrimEnd([System.IO.Path]::DirectorySeparatorChar) + [System.IO.Path]::DirectorySeparatorChar
$Failure = "@@FAILURE@@"
function Move-Item {
    [CmdletBinding()]
    param([string]$LiteralPath, [string]$Destination)
    foreach ($Candidate in @($LiteralPath, $Destination)) {
        if (-not ([System.IO.Path]::GetFullPath($Candidate)).StartsWith($Prefix)) {
            throw "Test move escaped its temporary root"
        }
    }
    if ($Failure -eq "rename" -and ([System.IO.Path]::GetFileName($LiteralPath)).StartsWith(".clinical-ai-agent-research-stage-")) {
        throw "simulated rename failure"
    }
    Microsoft.PowerShell.Management\Move-Item @PSBoundParameters
}
function Remove-Item {
    [CmdletBinding()]
    param([string]$LiteralPath, [switch]$Recurse, [switch]$Force)
    if (-not ([System.IO.Path]::GetFullPath($LiteralPath)).StartsWith($Prefix)) {
        throw "Test cleanup escaped its temporary root"
    }
    Microsoft.PowerShell.Management\Remove-Item @PSBoundParameters
}
if ($Failure -eq "copy") {
    function Copy-Item {
        [CmdletBinding()]
        param([string]$LiteralPath, [string]$Destination, [switch]$Recurse, [switch]$Force)
        Microsoft.PowerShell.Management\Copy-Item @PSBoundParameters
        throw "simulated copy failure"
    }
}
$Tokens = $null
$ParseErrors = $null
$Ast = [System.Management.Automation.Language.Parser]::ParseFile(@@INSTALLER@@, [ref]$Tokens, [ref]$ParseErrors)
if ($ParseErrors.Count -gt 0) { throw $ParseErrors[0].Message }
$ResolverAst = $Ast.Find({ param($Node) $Node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $Node.Name -eq "Resolve-SkillDirectory" }, $true)
if ($ResolverAst) { . ([scriptblock]::Create($ResolverAst.Extent.Text)) }
$FunctionAst = $Ast.Find({ param($Node) $Node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $Node.Name -eq "Install-SkillFolder" }, $true)
. ([scriptblock]::Create($FunctionAst.Extent.Text))
Install-SkillFolder -Source @@SOURCE@@ -Name clinical-ai-agent-research -Root $ApprovedRoot -BackupStamp fixed
"""
    script = script.replace("@@ROOT@@", quoted_ps(root)).replace("@@FAILURE@@", failure)
    script = script.replace("@@INSTALLER@@", quoted_ps(ROOT / "install.ps1"))
    script = script.replace("@@SOURCE@@", quoted_ps(ROOT / NAME))
    return subprocess.run([POWERSHELL, "-NoProfile", "-NonInteractive", "-Command", script],
                          capture_output=True, text=True, encoding="utf-8", timeout=30)


class AtomicInstallerTest(unittest.TestCase):
    def exercise(self, backend, failure):
        with tempfile.TemporaryDirectory(prefix="installer scoped ") as directory:
            root = Path(directory).resolve() / "skills with spaces"
            current = root / NAME
            current.mkdir(parents=True)
            (current / "SKILL.md").write_text("previous installation", encoding="utf-8")
            result = backend(root, failure)
            if failure:
                self.assertNotEqual(result.returncode, 0, result.stdout)
                if backend is invoke_powershell:
                    self.assertIn("simulated " + failure + " failure", result.stderr)
                self.assertEqual((current / "SKILL.md").read_text(encoding="utf-8"), "previous installation", result.stderr)
            else:
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual((current / "SKILL.md").read_bytes(), (ROOT / NAME / "SKILL.md").read_bytes())
                if backend is invoke_bash and os.name != "nt":
                    self.assertEqual(stat.S_IMODE(current.stat().st_mode), stat.S_IMODE((ROOT / NAME).stat().st_mode))
                backup = root / ".clinical-ai-agent-research-backups/fixed" / NAME / "SKILL.md"
                self.assertEqual(backup.read_text(encoding="utf-8"), "previous installation")
            self.assertFalse(list(root.glob(".clinical-ai-agent-research-stage*")))

    @unittest.skipUnless(BASH, "Bash is not installed")
    def test_bash_copy_failure_keeps_the_previous_skill_active(self):
        self.exercise(invoke_bash, "copy")

    @unittest.skipUnless(BASH, "Bash is not installed")
    def test_bash_rename_failure_restores_the_previous_skill(self):
        self.exercise(invoke_bash, "rename")

    @unittest.skipUnless(BASH, "Bash is not installed")
    def test_bash_success_keeps_a_recoverable_backup(self):
        self.exercise(invoke_bash, "")

    @unittest.skipUnless(POWERSHELL, "PowerShell is not installed")
    def test_powershell_copy_failure_keeps_the_previous_skill_active(self):
        self.exercise(invoke_powershell, "copy")

    @unittest.skipUnless(POWERSHELL, "PowerShell is not installed")
    def test_powershell_rename_failure_restores_the_previous_skill(self):
        self.exercise(invoke_powershell, "rename")

    @unittest.skipUnless(POWERSHELL, "PowerShell is not installed")
    def test_powershell_success_keeps_a_recoverable_backup(self):
        self.exercise(invoke_powershell, "")
