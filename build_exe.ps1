$ErrorActionPreference = "Stop"

$py = ".\.venv\Scripts\pyinstaller.exe"
if (-not (Test-Path $py)) {
    throw "PyInstaller not found at $py. Activate or recreate .venv first."
}

& $py `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name PoE2Advisor `
    --icon "assets/icon.ico" `
    --add-data "poe2advisor/web;poe2advisor/web" `
    --add-data "assets;assets" `
    --collect-all webview `
    --collect-all clr_loader `
    --collect-all pythonnet `
    --exclude-module PySide6 `
    --exclude-module shiboken6 `
    main.py

if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

$exe = "dist\PoE2Advisor.exe"
if (Test-Path $exe) {
    $mb = [math]::Round((Get-Item $exe).Length / 1MB, 2)
    Write-Host "Built $exe ($mb MB)"
}
