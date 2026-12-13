param(
    [string]$Destination = (Join-Path $PSScriptRoot '..\dist\browser-companion')
)

$ErrorActionPreference = 'Stop'
$manifest = Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'manifest.json') | ConvertFrom-Json
$packageName = "GhostyFlix-Browser-Companion-$($manifest.version)"
$null = New-Item -ItemType Directory -Force -Path $Destination
$zipPath = Join-Path $Destination "$packageName.zip"
$firefoxZipPath = Join-Path $Destination "$packageName-Firefox.zip"
$xpiPath = Join-Path $Destination "$packageName-unsigned.xpi"
$sourceFiles = @(
    'manifest.json', 'background.js', 'content.js',
    'options.html', 'options.css', 'options.js', 'icon.png'
)

$stage = Join-Path ([System.IO.Path]::GetTempPath()) "ghostyflix-browser-$([guid]::NewGuid().ToString('N'))"
$chromium = Join-Path $stage 'chromium'
$firefox = Join-Path $stage 'firefox'
$null = New-Item -ItemType Directory -Force -Path $chromium, $firefox
try {
    foreach ($file in $sourceFiles) {
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination $chromium
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination $firefox
    }

    # Chromium Manifest V3 uses a service worker. Firefox's MV3 background
    # declaration uses scripts, so ship a browser-specific manifest in its XPI.
    $firefoxManifest = Get-Content -Raw -LiteralPath (Join-Path $firefox 'manifest.json') | ConvertFrom-Json
    $firefoxManifest.background.PSObject.Properties.Remove('service_worker')
    $firefoxManifest.background | Add-Member -NotePropertyName scripts -NotePropertyValue @('background.js') -Force
    $firefoxManifest | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $firefox 'manifest.json') -Encoding utf8

    Compress-Archive -Path (Join-Path $chromium '*') -DestinationPath $zipPath -Force
    Compress-Archive -Path (Join-Path $firefox '*') -DestinationPath $firefoxZipPath -Force
    Copy-Item -LiteralPath $firefoxZipPath -Destination $xpiPath -Force
}
finally {
    Remove-Item -LiteralPath $stage -Recurse -Force
}

Write-Output "Created Chromium/Opera package: $zipPath"
Write-Output "Created Firefox temporary-install package: $firefoxZipPath"
Write-Output "Created Firefox package for Mozilla signing: $xpiPath"
