@echo off
setlocal
powershell -ExecutionPolicy Bypass -File "%~dp0start-competition-demo.ps1"
if errorlevel 1 pause
