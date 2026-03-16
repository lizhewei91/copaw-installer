# Quick script to build just copaw-manager.exe
$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot -Parent
Set-Location $Root

Write-Host "Building copaw-manager.exe..." -ForegroundColor Cyan
pyinstaller build/manager.spec --distpath dist --workpath build/work --noconfirm --clean

if ($LASTEXITCODE -eq 0) {
    $exe = "dist\copaw-manager\copaw-manager.exe"
    if (Test-Path $exe) {
        $size = [math]::Round((Get-Item $exe).Length / 1MB, 1)
        Write-Host "Done: $exe ($size MB)" -ForegroundColor Green
    }
} else {
    Write-Host "Build failed!" -ForegroundColor Red
    exit 1
}
