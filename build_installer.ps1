param(
    [string]$Version = ""
)

$ErrorActionPreference = "Stop"

if (-not $Version) {
    $initText = Get-Content "poe2advisor\__init__.py" -Raw
    if ($initText -match '__version__\s*=\s*"([^"]+)"') {
        $Version = $Matches[1]
    } else {
        throw "Could not detect __version__ in poe2advisor\__init__.py"
    }
}
$ver = $Version.TrimStart("v", "V")

Write-Host "Building PoE2 Advisor v$ver (onedir)..."
& ".\build_exe.ps1" -Mode onedir -Version $ver
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

$appExe = ".\dist\PoE2Advisor\PoE2Advisor.exe"
if (-not (Test-Path $appExe)) {
    throw "Built executable not found at $appExe"
}

Write-Host "Smoke-testing $appExe..."
$tmp = Join-Path ([System.IO.Path]::GetTempPath()) ("poe2-smoke-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
$prevAppData = $env:APPDATA
try {
    $env:APPDATA = $tmp
    $p = Start-Process -FilePath $appExe -ArgumentList "--smoke-test" -Wait -PassThru -NoNewWindow
    if ($p.ExitCode -ne 0) {
        throw "Smoke test failed with exit code $($p.ExitCode)"
    }
} finally {
    $env:APPDATA = $prevAppData
    Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
}

$iscc = $null
$cmd = Get-Command iscc -ErrorAction SilentlyContinue
if ($cmd) {
    $iscc = $cmd.Source
}
if (-not $iscc) {
    $candidates = @(
        "C:\Program Files\Inno Setup 7\ISCC.exe",
        "C:\Program Files (x86)\Inno Setup 7\ISCC.exe",
        "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        "C:\Program Files\Inno Setup 6\ISCC.exe"
    )
    foreach ($c in $candidates) {
        if (Test-Path $c) {
            $iscc = $c
            break
        }
    }
}
if (-not $iscc) {
    throw "Inno Setup compiler (ISCC.exe) not found. Install it with: winget install JRSoftware.InnoSetup"
}

Write-Host "Compiling installer with $iscc..."
& $iscc "/DAppVersion=$ver" ".\installer\PoE2Advisor.iss"
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

$outExe = "dist\installer\PoE2Advisor-Setup-v$ver.exe"
if (-not (Test-Path $outExe)) {
    throw "Installer output not found at $outExe"
}
$mb = [math]::Round((Get-Item $outExe).Length / 1MB, 2)
Write-Host "Built $outExe ($mb MB)"
