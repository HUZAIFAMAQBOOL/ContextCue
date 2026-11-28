#Requires -Version 5.1
param([switch]$CheckOnly)
$RootLauncher = Join-Path (Split-Path -Parent $PSScriptRoot) "start-local.ps1"
if ($CheckOnly) {
    & $RootLauncher -CheckOnly
} else {
    & $RootLauncher
}
