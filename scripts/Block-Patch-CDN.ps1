#Requires -RunAsAdministrator
$ErrorActionPreference = 'Stop'
$hostsPath = Join-Path $env:windir 'System32\drivers\etc\hosts'
$marker = '# poe2vi-block-patch'
$hostsToBlock = @(
  'patch-poe2.poecdn.com'
)
$resultPath = Join-Path $PSScriptRoot '..\logs\block-patch-cdn.txt'
New-Item -ItemType Directory -Force -Path (Split-Path $resultPath) | Out-Null

$lines = @()
$existing = @()
if (Test-Path $hostsPath) {
  $existing = Get-Content -LiteralPath $hostsPath
}

foreach ($h in $hostsToBlock) {
  $already = $existing | Where-Object { $_ -match [regex]::Escape($h) -and $_ -match 'poe2vi-block-patch' }
  if (-not $already) {
    Add-Content -LiteralPath $hostsPath -Value "127.0.0.1 $h $marker"
    $lines += "hosts added: $h"
  } else {
    $lines += "hosts already present: $h"
  }
}

ipconfig /flushdns | Out-Null
$lines += 'dns flushed'
$lines += (Get-Content -LiteralPath $hostsPath | Select-String 'poe2vi-block-patch')
$lines | Set-Content -LiteralPath $resultPath -Encoding UTF8
Write-Host ($lines -join "`n")
