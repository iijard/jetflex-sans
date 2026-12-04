# Install JetFlex Sans for the current user on Windows (no admin needed).
# Usage: powershell -ExecutionPolicy Bypass -File install.ps1 [-Kind ttf|otf|variable|complete|complete-otf|mono|mono-variable|icons]
param([ValidateSet('ttf','otf','variable','complete','complete-otf','mono','mono-variable','icons')][string]$Kind = 'ttf')
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$map = @{ 'complete' = 'complete\ttf'; 'complete-otf' = 'complete\otf'; 'mono' = 'mono\ttf'; 'mono-variable' = 'mono\variable' }
if ($map.ContainsKey($Kind)) { $path = $map[$Kind] } else { $path = $Kind }
$src = Join-Path $here "..\dist\$path"
if (-not (Test-Path $src)) { $src = Join-Path $here "..\$Kind" }
if (-not (Test-Path $src)) { throw "Font folder not found: $Kind" }
$dest = Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\Fonts'
New-Item -ItemType Directory -Force -Path $dest | Out-Null
$reg = 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts'
Get-ChildItem $src -Filter 'JetFlex*' | Where-Object { $_.Extension -in '.ttf', '.otf' } | ForEach-Object {
  $target = Join-Path $dest $_.Name
  Copy-Item $_.FullName $target -Force
  $type = if ($_.Extension -eq '.otf') { '(OpenType)' } else { '(TrueType)' }
  New-ItemProperty -Path $reg -Name "$($_.BaseName) $type" -Value $target -PropertyType String -Force | Out-Null
}
Write-Host "Installed JetFlex ($Kind) for the current user. Restart open apps to see it."
