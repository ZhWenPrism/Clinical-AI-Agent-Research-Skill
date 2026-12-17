from pathlib import Path

from installer_fixture import invoke, quote_ps


def invoke_fake(backend, repo, root, mode="ok"):
    approved = repo.parent.resolve()
    if not Path(root).resolve().is_relative_to(approved):
        raise ValueError("fake Git fixture escaped its temporary root")
    log = approved / "git.log"
    if backend == "bash":
        prelude = r"""
git() {
  local directory="$2"
  shift 2
  printf '%s|%s\n' "$directory" "$*" >> @@LOG@@
  case "$1" in
    sparse-checkout)
      if [[ "$2" == set ]]; then
        shift 2
        local path
        for path in "$@"; do
          if [[ "@@MODE@@" == missing && "$path" == 11-evaluation/lm-evaluation-harness ]]; then continue; fi
          mkdir -p -- "$directory/$path"
          printf '%s\n' dependency > "$directory/$path/SKILL.md"
        done
      fi
      ;;
    fetch)
      [[ "@@MODE@@" != fetch-failure ]] || return 1
      printf '%s\n' "${@: -1}" > "$directory/.pin"
      ;;
    rev-parse)
      if [[ "@@MODE@@" == wrong-pin ]]; then
        printf '%040d\n' 0
      else
        cat "$directory/.pin"
      fi
      ;;
  esac
  return 0
}
sleep() { :; }
"""
        prelude = prelude.replace("@@LOG@@", "'" + log.as_posix().replace("'", "'\"'\"'") + "'")
    else:
        prelude = r"""
function git {
    $Directory = [string]$args[1]
    $Arguments = @($args | Select-Object -Skip 2)
    Add-Content -LiteralPath @@LOG@@ -Value ($Directory + "|" + ($Arguments -join " "))
    $global:LASTEXITCODE = 0
    if ($Arguments[0] -eq "sparse-checkout" -and $Arguments[1] -eq "set") {
        foreach ($Path in @($Arguments | Select-Object -Skip 2)) {
            if ("@@MODE@@" -eq "missing" -and $Path -eq "11-evaluation/lm-evaluation-harness") { continue }
            $Folder = Join-Path $Directory $Path
            New-Item -ItemType Directory -Path $Folder -Force | Out-Null
            Set-Content -LiteralPath (Join-Path $Folder "SKILL.md") -Value dependency
        }
    } elseif ($Arguments[0] -eq "fetch") {
        if ("@@MODE@@" -eq "fetch-failure") { $global:LASTEXITCODE = 1; return }
        Set-Content -LiteralPath (Join-Path $Directory ".pin") -Value $Arguments[-1]
    } elseif ($Arguments[0] -eq "rev-parse") {
        if ("@@MODE@@" -eq "wrong-pin") { "0000000000000000000000000000000000000000" }
        else { Get-Content -LiteralPath (Join-Path $Directory ".pin") }
    }
}
function Start-Sleep { param([int]$Seconds) }
"""
        prelude = prelude.replace("@@LOG@@", quote_ps(log))
    result = invoke(backend, repo, root, root, skip=False,
                    prelude=prelude.replace("@@MODE@@", mode))
    return result, log.read_text(encoding="utf-8-sig")
