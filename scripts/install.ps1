[CmdletBinding()]
param(
    [switch]$DryRun,
    [switch]$Overwrite,
    [switch]$Rollback,
    [string]$TargetHome
)
$ErrorActionPreference = 'Stop'
$arguments = @('-B', '-X', 'utf8', (Join-Path $PSScriptRoot 'install.py'))
if ($DryRun) { $arguments += '--dry-run' }
if ($Overwrite) { $arguments += '--overwrite' }
if ($Rollback) { $arguments += '--rollback' }
if ($TargetHome) { $arguments += @('--home', $TargetHome) }
& python @arguments
if ($LASTEXITCODE -ne 0) { throw "Installation stopped with exit code $LASTEXITCODE" }
