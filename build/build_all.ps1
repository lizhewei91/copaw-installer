# CoPaw Build Script
# Usage: cd build && .\build_all.ps1
# Requires: pip install pyinstaller customtkinter psutil requests

$ErrorActionPreference = "Stop"
$Root = Split-Path $PSScriptRoot -Parent

function Write-Step { param([string]$Msg) Write-Host "`n==> $Msg" -ForegroundColor Cyan }
function Write-OK   { param([string]$Msg) Write-Host "[OK] $Msg" -ForegroundColor Green }
function Write-Fail { param([string]$Msg) Write-Host "[FAIL] $Msg" -ForegroundColor Red }

Set-Location $Root
Write-Step "CoPaw Build System"
Write-Host "Root: $Root"

# ── Check dependencies ─────────────────────────────────────────────────────
Write-Step "Checking dependencies..."
$deps = @("pyinstaller", "customtkinter", "psutil", "requests")
foreach ($dep in $deps) {
    pip show $dep 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Installing $dep..." -ForegroundColor Yellow
        pip install $dep --quiet
        if ($LASTEXITCODE -ne 0) { Write-Fail "Failed to install $dep"; exit 1 }
    }
}
Write-OK "All dependencies available"

# ── Step 1: Build copaw-manager.exe ───────────────────────────────────────
Write-Step "Step 1/3: Building copaw-manager.exe..."
pyinstaller build/manager.spec --distpath dist --workpath build/work --noconfirm --clean
if ($LASTEXITCODE -ne 0) { Write-Fail "copaw-manager build failed"; exit 1 }

$managerExe = Join-Path $Root "dist\copaw-manager\copaw-manager.exe"
if (-not (Test-Path $managerExe)) {
    Write-Fail "copaw-manager.exe not found at $managerExe"
    exit 1
}
Write-OK "copaw-manager.exe built: $managerExe"

# ── Step 2: Build CoPaw-Uninstall.exe ─────────────────────────────────────
Write-Step "Step 2/3: Building CoPaw-Uninstall.exe (one-file)..."
pyinstaller build/uninstall.spec --distpath dist --workpath build/work --noconfirm --clean
if ($LASTEXITCODE -ne 0) { Write-Fail "CoPaw-Uninstall build failed"; exit 1 }

$uninstallExe = Join-Path $Root "dist\CoPaw-Uninstall.exe"
if (-not (Test-Path $uninstallExe)) {
    Write-Fail "CoPaw-Uninstall.exe not found at $uninstallExe"
    exit 1
}
$uninstallMB = [math]::Round((Get-Item $uninstallExe).Length / 1MB, 1)
Write-OK "CoPaw-Uninstall.exe built: $uninstallExe ($uninstallMB MB)"

# ── Step 3: Build CoPaw-SetUp.exe ─────────────────────────────────────────
Write-Step "Step 3/3: Building CoPaw-SetUp.exe (one-file)..."
pyinstaller build/setup.spec --distpath dist --workpath build/work --noconfirm --clean
if ($LASTEXITCODE -ne 0) { Write-Fail "CoPaw-SetUp build failed"; exit 1 }

$setupExe = Join-Path $Root "dist\CoPaw-SetUp.exe"
if (-not (Test-Path $setupExe)) {
    Write-Fail "CoPaw-SetUp.exe not found at $setupExe"
    exit 1
}

$sizeMB = [math]::Round((Get-Item $setupExe).Length / 1MB, 1)
Write-OK "CoPaw-SetUp.exe built: $setupExe ($sizeMB MB)"

Write-Host "`n" -NoNewline
Write-Host "Build complete!" -ForegroundColor Green
Write-Host "  Manager:   dist\copaw-manager\copaw-manager.exe"
Write-Host "  Uninstall: dist\CoPaw-Uninstall.exe"
Write-Host "  Installer: dist\CoPaw-SetUp.exe"
Write-Host ""
Write-Host "To test: .\dist\CoPaw-SetUp.exe"
