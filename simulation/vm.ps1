param([string]$Action = 'status')
$ErrorActionPreference = 'Stop'
$nativeProductRoot = Split-Path -Parent $PSScriptRoot
& python (Join-Path $nativeProductRoot 'repos/tools/simulation-host/native-snapshot/client.py') --root $nativeProductRoot $Action
exit $LASTEXITCODE
