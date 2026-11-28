$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$env:DEMO_MODE='1';$env:PYTHONUTF8='1'
$python=Join-Path $repo '.runtime/scene312-env/Scripts/python.exe'
$node='C:/Program Files/nodejs/node.exe'
if(-not(Test-Path $python)){throw 'Python 3.12 runtime is missing. Install Python 3.12 or use the full project package.'}
if(-not(Test-Path $node)){throw 'Node.js is missing. Install Node.js LTS or use the full project package.'}
& powershell -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'start-demo.ps1') | Out-Host
Start-Sleep -Seconds 2
Start-Process 'C:/Program Files/Google/Chrome/Application/chrome.exe' -ArgumentList '--kiosk','--start-fullscreen','--window-position=0,0','--window-size=1920,1080','http://127.0.0.1:5174/competition.html'
