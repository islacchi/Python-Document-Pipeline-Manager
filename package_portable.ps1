# Build a portable ZIP of the desktop app.
#
# Unzip it anywhere and run PDFToolkit.exe - nothing to install. The
# portable.txt marker makes the app keep its settings, history and logs in a
# "data" folder next to the executable instead of %APPDATA%.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$appDir = "dist\PDFToolkit"
if (-not (Test-Path "$appDir\PDFToolkit.exe")) {
    throw "Build the app first: python -m PyInstaller --noconfirm PDFToolkit.spec"
}

$version = "1.0.0"
$zip = "dist\PDFToolkit-Portable-$version.zip"
$flag = Join-Path $appDir "portable.txt"

Set-Content -Path $flag -Value "Portable build - settings, history and logs are stored in the data folder next to this file."
try {
    if (Test-Path $zip) { Remove-Item $zip }
    Write-Host "Compressing $appDir ..." -ForegroundColor Cyan
    Compress-Archive -Path $appDir -DestinationPath $zip -CompressionLevel Optimal
} finally {
    Remove-Item $flag -ErrorAction SilentlyContinue
}

$size = [math]::Round((Get-Item $zip).Length / 1MB, 1)
Write-Host "Portable package: $zip ($size MB)" -ForegroundColor Green
