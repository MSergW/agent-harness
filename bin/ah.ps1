# Forward arguments directly, without invoking cmd.exe or re-parsing command text.
$python = Get-Command python.exe -CommandType Application -ErrorAction Stop | Select-Object -First 1
& $python.Source -I -B -X utf8 (Join-Path $PSScriptRoot 'ah.py') @args
exit $LASTEXITCODE
