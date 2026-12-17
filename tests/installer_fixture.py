import os
from pathlib import Path
import shutil
import subprocess

from test_installer_options import BASH, ROOT

POWERSHELL = shutil.which("pwsh")
NAME = "clinical-ai-agent-research"


def prepare(directory):
    root = Path(directory).resolve()
    repo = root / "repository with spaces"
    repo.mkdir()
    for name in ("install.sh", "install.ps1"):
        (repo / name).write_bytes((ROOT / name).read_bytes())
    (repo / NAME).mkdir()
    (repo / NAME / "SKILL.md").write_text("edition one", encoding="utf-8")
    return repo


def quote_ps(value):
    return "'" + str(value).replace("'", "''") + "'"


def invoke(backend, repo, codex, claude, no_git=False, fixed_clock=False, skip=True, prelude=""):
    approved = repo.parent.resolve()
    for candidate in (codex, claude):
        if not Path(candidate).resolve().is_relative_to(approved):
            raise ValueError("test install root leaves its fixture directory")
    scratch = approved / "scratch"
    scratch.mkdir(exist_ok=True)
    env = os.environ.copy()
    env.update(TEMP=str(scratch), TMP=str(scratch), TMPDIR=scratch.as_posix())
    if backend == "bash":
        script = prelude + "\n"
        if no_git:
            script += 'command() { if [[ "$1" == "-v" && "$2" == "git" ]]; then return 1; fi; builtin command "$@"; }\n'
        if fixed_clock:
            script += 'date() { printf "%s\\n" "20000101-000000"; }\n'
        script += 'installer="$1"; shift; source "$installer" "$@"\n'
        args = [BASH, "-c", script, "installer-test", (repo / "install.sh").as_posix(),
                "--target", "all", "--codex-root", str(codex).replace("\\", "/"),
                "--claude-root", str(claude).replace("\\", "/")]
        if skip:
            args.append("--skip-dependencies")
    else:
        script = '$ErrorActionPreference="Stop"\n' + prelude + "\n"
        if no_git:
            script += 'function Get-Command { [CmdletBinding()] param([string]$Name) if ($Name -eq "git") { return $null }; Microsoft.PowerShell.Core\\Get-Command @PSBoundParameters }\n'
        if fixed_clock:
            script += 'function Get-Date { param([string]$Format) "20000101-000000" }\n'
        script += ("& " + quote_ps(repo / "install.ps1") + " -Target All -CodexRoot " + quote_ps(codex)
                   + " -ClaudeRoot " + quote_ps(claude) + (" -SkipDependencies" if skip else ""))
        args = [POWERSHELL, "-NoProfile", "-NonInteractive", "-Command", script]
    return subprocess.run(args, cwd=repo, env=env, capture_output=True, text=True,
                          encoding="utf-8", timeout=30)
