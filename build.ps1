$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = ".venv\Scripts\python.exe"
& $python -m PyInstaller --clean --noconfirm --onefile --windowed --name ZawetAI --icon logo.ico --add-data "ui;ui" --add-data "catalog.json;." --add-data "THIRD_PARTY.txt;." --hidden-import win32timezone app.py
if ($LASTEXITCODE -ne 0) {throw "Build failed"}
Copy-Item dist/ZawetAI.exe dist/ZawetAI-Setup.exe -Force
Get-FileHash dist/*.exe
