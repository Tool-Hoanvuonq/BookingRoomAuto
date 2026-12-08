# YUNO TECH — Build & Đóng gói YUNO_BookingAuto.exe gửi khách
# Chế độ 1 (Chống dịch ngược tối đa - C/C++ Native x64): .\build_protected.ps1 -Mode nuitka
# Chế độ 2 (Rối bytecode PyArmor + PyInstaller):          .\build_protected.ps1 -Mode pyarmor
# Chế độ 3 (Đóng gói nhanh PyInstaller):                  .\build_protected.ps1 -Mode pyinstaller

param(
    [ValidateSet("nuitka", "pyarmor", "pyinstaller")]
    [string]$Mode = "pyinstaller",
    [string]$Version = "2.1.0"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $Root
Set-Location $Root

Write-Host "=== YUNO TECH BUILD ($Mode · v$Version) ===" -ForegroundColor Cyan

$ExePath = ""
if ($Mode -eq "nuitka") {
    python -m nuitka `
        --standalone `
        --onefile `
        --assume-yes-for-downloads `
        --windows-console-mode=disable `
        --enable-plugin=pyqt5 `
        --windows-icon-from-ico="$Root\assets\yuno_logo.ico" `
        --include-data-dir="$Root\assets=assets" `
        --include-data-dir="$Root\ui_qt\assets=ui_qt/assets" `
        --include-package=core `
        --include-package=api `
        --include-package=engine `
        --include-package=models `
        --include-package=ui_qt `
        --nofollow-import-to=PySide6 `
        --nofollow-import-to=PySide2 `
        --nofollow-import-to=tkinter `
        --output-dir=dist_protected `
        --output-filename=YUNO_BookingAuto.exe `
        main.py
    $ExePath = Join-Path $Root "dist_protected\YUNO_BookingAuto.exe"
} elseif ($Mode -eq "pyarmor") {
    if (Test-Path "dist_obf") { Remove-Item -Recurse -Force "dist_obf" }
    pyarmor gen -O dist_obf -r main.py core api engine models ui_qt
    Copy-Item -Recurse -Force "assets" "dist_obf\assets"
    Set-Location "dist_obf"
    pyinstaller --noconfirm --onefile --windowed --icon=assets/yuno_logo.ico --add-data "assets;assets" --name "YUNO_BookingAuto" main.py
    $ExePath = Join-Path $Root "dist_obf\dist\YUNO_BookingAuto.exe"
    Set-Location $Root
} else {
    python -m PyInstaller `
        --noconfirm `
        --clean `
        --onefile `
        --windowed `
        --icon="$Root\assets\yuno_logo.ico" `
        --add-data "$Root\assets;assets" `
        --add-data "$Root\ui_qt\assets;ui_qt/assets" `
        --hidden-import=PyQt5.QtSvg `
        --hidden-import=cryptography `
        --hidden-import=cryptography.hazmat.primitives.asymmetric.rsa `
        --hidden-import=cryptography.hazmat.primitives.asymmetric.padding `
        --hidden-import=cryptography.hazmat.primitives.serialization `
        --hidden-import=cryptography.hazmat.primitives.hashes `
        --hidden-import=requests `
        --exclude-module=PySide6 `
        --exclude-module=PySide2 `
        --exclude-module=tkinter `
        --distpath dist_protected `
        --workpath build_pyi `
        --specpath build_pyi `
        --name "YUNO_BookingAuto" `
        main.py
    $ExePath = Join-Path $Root "dist_protected\YUNO_BookingAuto.exe"
}

if (-not (Test-Path $ExePath)) {
    throw "Build failed: $ExePath not found"
}

# Đóng gói thư mục phát hành SẠCH (không chứa data/*.json tài khoản cá nhân)
$ReleaseName = "YUNO_BookingAuto_v$Version"
$ReleaseDir = Join-Path $RepoRoot "release\$ReleaseName"
$ZipPath = Join-Path $RepoRoot "$ReleaseName.zip"

if (Test-Path $ReleaseDir) { Remove-Item -Recurse -Force $ReleaseDir }
New-Item -ItemType Directory -Force $ReleaseDir | Out-Null
New-Item -ItemType Directory -Force (Join-Path $ReleaseDir "data") | Out-Null

Copy-Item -Force $ExePath (Join-Path $ReleaseDir "YUNO_BookingAuto.exe")
Copy-Item -Recurse -Force (Join-Path $Root "assets") (Join-Path $ReleaseDir "assets")
if (Test-Path (Join-Path $Root "tools\platform-tools")) {
    New-Item -ItemType Directory -Force (Join-Path $ReleaseDir "tools") | Out-Null
    Copy-Item -Recurse -Force (Join-Path $Root "tools\platform-tools") (Join-Path $ReleaseDir "tools\platform-tools")
}
if (Test-Path (Join-Path $Root "data\hotels_basic.json")) {
    Copy-Item -Force (Join-Path $Root "data\hotels_basic.json") (Join-Path $ReleaseDir "data\hotels_basic.json")
}
$ApkSrc = Join-Path $RepoRoot "YUNO_Booking_Companion.apk"
if (Test-Path $ApkSrc) {
    Copy-Item -Force $ApkSrc (Join-Path $ReleaseDir "YUNO_Booking_Companion.apk")
}

$ProgressPreference = "SilentlyContinue"
if (Test-Path $ZipPath) { Remove-Item -Force $ZipPath }
Compress-Archive -Path $ReleaseDir -DestinationPath $ZipPath -Force

Write-Host "DONE EXE -> $ReleaseDir\YUNO_BookingAuto.exe" -ForegroundColor Green
Write-Host "DONE ZIP -> $ZipPath" -ForegroundColor Green
