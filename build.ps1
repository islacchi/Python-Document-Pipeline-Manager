# Build the desktop app (and the installer when Inno Setup is available).
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "Installing dependencies..." -ForegroundColor Cyan
pip install -r requirements.txt
pip install pyinstaller

Write-Host "Building dist\PDFToolkit ..." -ForegroundColor Cyan
python -m PyInstaller --noconfirm PDFToolkit.spec

$iscc = "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if (Test-Path $iscc) {
    Write-Host "Compiling installer..." -ForegroundColor Cyan
    & $iscc "installer\PDFToolkit.iss"
    Write-Host "Installer written to dist\installer" -ForegroundColor Green
} else {
    Write-Host "Inno Setup not found - skipping installer." -ForegroundColor Yellow
    Write-Host "Install it from https://jrsoftware.org/isinfo.php and run: ISCC installer\PDFToolkit.iss"
}

Write-Host "Done." -ForegroundColor Green
