$ErrorActionPreference = 'Stop'
$root = Join-Path $env:RUNNER_TEMP ("Harness " + [char]0x0416 + " " + [guid]::NewGuid())
New-Item -ItemType Directory -Path $root | Out-Null
Copy-Item bin,core,entry,specialists,tools,VERSION -Destination $root -Recurse
$ah = Join-Path $root 'bin/ah.ps1'
if ((& $ah --version) -ne "Agent Harness $(Get-Content VERSION)") { throw 'Wrong version' }
& $ah route codex deep
if ($LASTEXITCODE) { throw 'Route failed' }
& $ah install --clients codex --target-home "$root/test home"
if ($LASTEXITCODE) { throw 'Install failed' }
if (!(Test-Path "$root/test home/.agents/skills/agent-harness/SKILL.md")) { throw 'Missing skill' }
New-Item -ItemType Directory -Path "$root/project" | Out-Null
& $ah hooks --clients codex --write "$root/project"
if ($LASTEXITCODE) { throw 'Hooks failed' }
& $ah cards reviewer "query & two words" --no-log --compact | Out-Null
if ($LASTEXITCODE) { throw 'Cards failed' }
