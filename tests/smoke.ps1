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
$env:HARNESS_MEMORY_DIR = Join-Path $root 'test logs'
$note = "two words & " + [char]0x0416
& $ah hit reviewer full-replace-update-drops-fields --note $note
if ($LASTEXITCODE) { throw 'Hit failed' }
$row = Get-Content -Encoding UTF8 "$env:HARNESS_MEMORY_DIR/memory-hits.jsonl" | ConvertFrom-Json
if ($row.note -cne $note) { throw 'Argument changed' }
$env:AGENT_LANGUAGE_FILE = Join-Path $root 'language settings'
Set-Content -Path $env:AGENT_LANGUAGE_FILE -Value 'steps=en' -Encoding UTF8
$prefs = & $ah language | ConvertFrom-Json
if ($LASTEXITCODE -or $prefs.steps -ne 'en' -or $prefs.reply) { throw 'Partial language settings failed' }
$env:HOME = $env:USERPROFILE = "$root/test home"
$stem = 'plan two words $5'
Set-Content -Path "$root/$stem.md" -Value '# Plan' -Encoding UTF8
$report = & $ah report "$root/$stem.md"
if ($LASTEXITCODE -or -not "$report".EndsWith("--$stem.md")) { throw "Report argument changed: $report" }
& $ah pr open --help | Out-Null
if ($LASTEXITCODE) { throw 'PR help failed' }
