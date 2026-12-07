[CmdletBinding()]
param([string]$Serial, [string]$AdbPath, [string]$PythonPath)
$invoke = @{ Action = 'RestoreStock' }
foreach ($key in $PSBoundParameters.Keys) { $invoke[$key] = $PSBoundParameters[$key] }
& (Join-Path (Split-Path $PSScriptRoot -Parent) 'inseego.ps1') @invoke
