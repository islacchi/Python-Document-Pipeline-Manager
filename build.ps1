# Build the desktop app (and the installer when Inno Setup is available).
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "Installing dependencies..." -ForegroundColor Cyan
pip install -r requirements.txt
pip install pyinstaller

Write-Host "Building dist\PDFToolkit ..." -ForegroundColor Cyan
python -m PyInstaller --noconfirm PDFToolkit.spec

$isccCandidates = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    "C:\Program Files\Inno Setup 6\ISCC.exe"
)
$iscc = $isccCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($iscc) {
    Write-Host "Compiling installer..." -ForegroundColor Cyan
    & $iscc "installer\PDFToolkit.iss"
    Write-Host "Installer written to dist\installer" -ForegroundColor Green
} else {
    Write-Host "Inno Setup not found - skipping installer." -ForegroundColor Yellow
    Write-Host "Install it with: winget install JRSoftware.InnoSetup"
    Write-Host "Then run: ISCC installer\PDFToolkit.iss"
}

Write-Host "Building portable ZIP..." -ForegroundColor Cyan
& (Join-Path $PSScriptRoot "package_portable.ps1")

Write-Host "Done." -ForegroundColor Green
