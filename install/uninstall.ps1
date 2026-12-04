$dest = Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\Fonts'
$reg = 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts'
Get-ChildItem $reg -ErrorAction SilentlyContinue | Out-Null
(Get-Item $reg).Property | Where-Object { $_ -like 'JetFlex*' } | ForEach-Object { Remove-ItemProperty -Path $reg -Name $_ }
Remove-Item (Join-Path $dest 'JetFlex*') -Force -ErrorAction SilentlyContinue
Write-Host 'Removed. Restart open apps.'
