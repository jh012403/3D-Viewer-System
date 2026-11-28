$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$env:DEMO_MODE='1';$env:PYTHONUTF8='1'
$python=Join-Path $repo '.runtime/scene312-env/Scripts/python.exe'
$node='C:/Program Files/nodejs/node.exe'
if(-not(Test-Path $node)){$node=(Get-Command node -ErrorAction SilentlyContinue).Source}
if(-not$node){throw 'Node.js LTS is required for the portable demo.'}
if(Test-Path $python){& powershell -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'start-demo.ps1') | Out-Host}
else {
  $python=(Get-Command python -ErrorAction SilentlyContinue).Source
  if(-not$python){throw 'Python 3 is required for the portable demo.'}
  $logDir=Join-Path $repo 'storage/obs-demo/demo-server';New-Item -ItemType Directory -Force $logDir | Out-Null
  Start-Process $python -ArgumentList '-u','demo/demo_server_stdlib.py' -WorkingDirectory $repo -WindowStyle Hidden -RedirectStandardOutput (Join-Path $logDir 'stdlib.stdout.log') -RedirectStandardError (Join-Path $logDir 'stdlib.stderr.log') | Out-Null
  Start-Process $node -ArgumentList 'frontend/node_modules/vite/bin/vite.js','--config','demo/vite.demo.mjs' -WorkingDirectory $repo -WindowStyle Hidden -RedirectStandardOutput (Join-Path $logDir 'vite.stdout.log') -RedirectStandardError (Join-Path $logDir 'vite.stderr.log') | Out-Null
}
Start-Sleep -Seconds 2
Start-Process 'C:/Program Files/Google/Chrome/Application/chrome.exe' -ArgumentList '--kiosk','--start-fullscreen','--window-position=0,0','--window-size=1920,1080','http://127.0.0.1:5174/competition.html'
