param(
    [ValidateSet("onefile", "onedir")]
    [string]$Mode = "onefile",
    [string]$Version = ""
)

$ErrorActionPreference = "Stop"

$py = ".\.venv\Scripts\pyinstaller.exe"
if (-not (Test-Path $py)) {
    throw "PyInstaller not found at $py. Activate or recreate .venv first."
}
$python = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    $python = "python"
}

if (-not $Version) {
    $initText = Get-Content "poe2advisor\__init__.py" -Raw
    if ($initText -match '__version__\s*=\s*"([^"]+)"') {
        $Version = $Matches[1]
    } else {
        throw "Could not detect __version__ in poe2advisor\__init__.py"
    }
}
$ver = $Version.TrimStart("v", "V")

$modeFlag = if ($Mode -eq "onedir") { "--onedir" } else { "--onefile" }
$verFile = Join-Path $env:TEMP ("poe2-version-info-" + [guid]::NewGuid().ToString("N") + ".txt")

try {
    & $python "scripts\generate_version_info.py" --version $ver --output $verFile
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }

    & $py `
        --noconfirm `
        --clean `
        $modeFlag `
        --windowed `
        --name PoE2Advisor `
        --icon "assets/icon.ico" `
        --version-file $verFile `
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
} finally {
    Remove-Item -Force $verFile -ErrorAction SilentlyContinue
}

$exe = if ($Mode -eq "onedir") { "dist\PoE2Advisor\PoE2Advisor.exe" } else { "dist\PoE2Advisor.exe" }
if (-not (Test-Path $exe)) {
    throw "Expected output not found at $exe"
}
$mb = [math]::Round((Get-Item $exe).Length / 1MB, 2)
Write-Host "Built $exe ($mb MB, mode=$Mode, version=$ver)"
