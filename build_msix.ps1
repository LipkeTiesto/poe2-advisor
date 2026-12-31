param(
    [string]$Version = "",
    [string]$IdentityName = "LipkeTiesto.PoE2Advisor",
    [string]$Publisher = "CN=LipkeTiesto",
    [string]$DisplayName = "PoE2 Advisor",
    [string]$PublisherDisplayName = "LipkeTiesto",
    [switch]$SkipExeBuild,
    [switch]$SelfSign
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
if ($ver -match '^(\d+)\.(\d+)\.(\d+)(?:\.\d+)?$') {
    $ver3 = "$($Matches[1]).$($Matches[2]).$($Matches[3])"
    $ver4 = "$ver3.0"
    if ([int]$Matches[1] -lt 1) {
        throw "Microsoft Store MSIX major version cannot be 0 (got '$ver4'). Bump app version to >= 1.0.0."
    }
} else {
    throw "Invalid version format: '$Version' (expected X.Y.Z)"
}

if (-not $SkipExeBuild) {
    Write-Host "Building PoE2 Advisor v$ver3 (onedir)..."
    & ".\build_exe.ps1" -Mode onedir -Version $ver3
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
}

$appDir = "dist\PoE2Advisor"
if (-not (Test-Path (Join-Path $appDir "PoE2Advisor.exe"))) {
    throw "Built app directory not found at $appDir (missing PoE2Advisor.exe)"
}

$kitsRoot = "C:\Program Files (x86)\Windows Kits\10\bin"
if (-not (Test-Path $kitsRoot)) {
    throw "Windows 10/11 SDK not found at $kitsRoot"
}

$sdkDir = Get-ChildItem $kitsRoot -Directory |
    Where-Object {
        $_.Name -match '^\d+\.\d+\.\d+\.\d+$' -and
        (Test-Path (Join-Path $_.FullName "x64\makepri.exe")) -and
        (Test-Path (Join-Path $_.FullName "x64\makeappx.exe"))
    } |
    Sort-Object { [version]$_.Name } -Descending |
    Select-Object -First 1

if (-not $sdkDir) {
    throw "Could not find a Windows SDK x64 bin folder containing makepri.exe and makeappx.exe under $kitsRoot"
}

$sdkBin = Join-Path $sdkDir.FullName "x64"
$makePri = Join-Path $sdkBin "makepri.exe"
$makeAppx = Join-Path $sdkBin "makeappx.exe"
$signTool = Join-Path $sdkBin "signtool.exe"
Write-Host "Using Windows SDK tools from $sdkBin"

$stageDir = (Resolve-Path ".").Path | Join-Path -ChildPath "dist\msix_stage"
$outDir = (Resolve-Path ".").Path | Join-Path -ChildPath "dist\msix"
$outMsix = Join-Path $outDir "PoE2Advisor-v$ver3-x64.msix"
$priCfg = Join-Path $outDir "priconfig.xml"

if (Test-Path $stageDir) {
    Remove-Item -Recurse -Force $stageDir
}
New-Item -ItemType Directory -Force -Path $stageDir | Out-Null
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

Write-Host "Staging app files to $stageDir..."
Copy-Item -Path (Join-Path $appDir "*") -Destination $stageDir -Recurse -Force

$py = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    $py = "python"
}
$assetsDir = Join-Path $stageDir "Assets"
Write-Host "Generating MSIX visual assets..."
& $py "scripts\generate_msix_assets.py" --icon "assets\icon.ico" --out-dir $assetsDir
if ($LASTEXITCODE -ne 0) {
    throw "Failed to generate MSIX assets"
}

$manifestTpl = Get-Content "installer\msix\AppxManifest.template.xml" -Raw -Encoding UTF8
$manifestXml = $manifestTpl.
    Replace("{{IDENTITY_NAME}}", [System.Security.SecurityElement]::Escape($IdentityName)).
    Replace("{{PUBLISHER}}", [System.Security.SecurityElement]::Escape($Publisher)).
    Replace("{{VERSION_4}}", [System.Security.SecurityElement]::Escape($ver4)).
    Replace("{{DISPLAY_NAME}}", [System.Security.SecurityElement]::Escape($DisplayName)).
    Replace("{{PUBLISHER_DISPLAY_NAME}}", [System.Security.SecurityElement]::Escape($PublisherDisplayName))

$manifestPath = Join-Path $stageDir "AppxManifest.xml"
[System.IO.File]::WriteAllText($manifestPath, $manifestXml, (New-Object System.Text.UTF8Encoding($false)))

Write-Host "Generating PRI resource index..."
& $makePri createconfig /cf $priCfg /dq en-US /pv 10.0.0 /o
if ($LASTEXITCODE -ne 0) {
    throw "makepri createconfig failed with exit code $LASTEXITCODE"
}
[xml]$priXml = Get-Content -Raw $priCfg
$packagingNode = $priXml.SelectSingleNode("/resources/packaging")
if ($packagingNode) {
    [void]$packagingNode.ParentNode.RemoveChild($packagingNode)
}
$priXml.Save($priCfg)

& $makePri new /pr $stageDir /cf $priCfg /mn $manifestPath /of (Join-Path $stageDir "resources.pri") /o
if ($LASTEXITCODE -ne 0) {
    throw "makepri new failed with exit code $LASTEXITCODE"
}

Write-Host "Packing MSIX archive to $outMsix..."
& $makeAppx pack /d $stageDir /p $outMsix /o
if ($LASTEXITCODE -ne 0) {
    throw "makeappx pack failed with exit code $LASTEXITCODE"
}

Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [System.IO.Compression.ZipFile]::OpenRead($outMsix)
try {
    $entrySet = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($entry in $zip.Entries) {
        [void]$entrySet.Add($entry.FullName.Replace('\', '/'))
    }
    foreach ($required in @(
        "AppxManifest.xml",
        "resources.pri",
        "PoE2Advisor.exe",
        "Assets/StoreLogo.png",
        "Assets/Square44x44Logo.png",
        "Assets/Square150x150Logo.png"
    )) {
        if (-not $entrySet.Contains($required)) {
            throw "MSIX validation failed: missing required entry '$required'"
        }
    }
} finally {
    $zip.Dispose()
}

if ($SelfSign) {
    if (-not (Test-Path $signTool)) {
        throw "signtool.exe not found at $signTool"
    }
    Write-Host "Self-signing MSIX for local testing (publisher: $Publisher)..."
    $cert = Get-ChildItem Cert:\CurrentUser\My |
        Where-Object { $_.Subject -eq $Publisher -and $_.HasPrivateKey } |
        Select-Object -First 1
    if (-not $cert) {
        $cert = New-SelfSignedCertificate -Type Custom -Subject $Publisher `
            -KeyUsage DigitalSignature -FriendlyName "PoE2 Advisor Local MSIX Test" `
            -CertStoreLocation "Cert:\CurrentUser\My" `
            -TextExtension @("2.5.29.37={text}1.3.6.1.5.5.7.3.3", "2.5.29.19={text}")
    }
    $pfxPath = Join-Path $outDir "local-test-signing.pfx"
    $pwdSec = ConvertTo-SecureString -String "poe2-local-test" -Force -AsPlainText
    Export-PfxCertificate -Cert $cert -FilePath $pfxPath -Password $pwdSec | Out-Null
    try {
        & $signTool sign /fd SHA256 /f $pfxPath /p "poe2-local-test" $outMsix
        if ($LASTEXITCODE -ne 0) {
            throw "signtool failed with exit code $LASTEXITCODE"
        }
    } finally {
        Remove-Item -Force $pfxPath -ErrorAction SilentlyContinue
    }
}

$mb = [math]::Round((Get-Item $outMsix).Length / 1MB, 2)
Write-Host "Built and validated $outMsix ($mb MB, version=$ver4)"
