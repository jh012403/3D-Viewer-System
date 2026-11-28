$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$stage=Join-Path $repo ('PRISM_SCENE_Competition_Demo_'+(Get-Date -Format 'yyyyMMddHHmmss'))
$zip=Join-Path $repo 'PRISM_SCENE_Competition_Demo.zip'
New-Item -ItemType Directory -Path $stage | Out-Null
Copy-Item -LiteralPath (Join-Path $repo 'demo') -Destination (Join-Path $stage 'demo') -Recurse -Force
Copy-Item -LiteralPath (Join-Path $repo 'demo_assets') -Destination (Join-Path $stage 'demo_assets') -Recurse -Force
Copy-Item -LiteralPath (Join-Path $repo 'frontend') -Destination (Join-Path $stage 'frontend') -Recurse -Force
Remove-Item -LiteralPath (Join-Path $stage 'demo/obs.local.json') -ErrorAction SilentlyContinue
if(Test-Path $zip){Remove-Item -LiteralPath $zip -Force}
Compress-Archive -Path (Join-Path $stage '*') -DestinationPath $zip -CompressionLevel Fastest
Write-Output "Created $zip"
