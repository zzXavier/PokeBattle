$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$nodeDir = Join-Path $root ".tools\node-v22.11.0-win-x64"
$env:PATH = "$nodeDir;$env:PATH"
Set-Location (Join-Path $root "frontend")
& (Join-Path $nodeDir "npm.cmd") run build
