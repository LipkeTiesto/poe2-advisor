param(
    [ValidateSet("onefile", "onedir")]
    [string]$Mode = "onefile"
)

$ErrorActionPreference = "Stop"

$py = ".\.venv\Scripts\pyinstaller.exe"
if (-not (Test-Path $py)) {
    throw "PyInstaller not found at $py. Activate or recreate .venv first."
}

$modeFlag = if ($Mode -eq "onedir") { "--onedir" } else { "--onefile" }

& $py `
    --noconfirm `
    --clean `
    $modeFlag `
    --windowed `
    --name PoE2Advisor `
    --icon "assets/icon.ico" `
    --add-data "poe2advisor/web;poe2advisor/web" `
    --add-data "poe2advisor/data;poe2advisor/data" `
    --add-data "assets;assets" `
    --hidden-import bottle `
    --collect-all webview `
    --collect-all clr_loader `
    --collect-all pythonnet `
    --exclude-module PySide6 `
    --exclude-module shiboken6 `
    main.py

if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

$exe = if ($Mode -eq "onedir") { "dist\PoE2Advisor\PoE2Advisor.exe" } else { "dist\PoE2Advisor.exe" }
if (-not (Test-Path $exe)) {
    throw "Expected output not found at $exe"
}
$mb = [math]::Round((Get-Item $exe).Length / 1MB, 2)
Write-Host "Built $exe ($mb MB, mode=$Mode)"
