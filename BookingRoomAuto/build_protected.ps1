# YUNO TECH — Build Hardened Native Binary cho BookingRoomAuto (Chống dịch ngược tối đa)
# Chế độ 1 (Khuyên dùng - C/C++ Native x64): .\build_protected.ps1 -Mode nuitka
# Chế độ 2 (PyArmor rối bytecode + PyInstaller): .\build_protected.ps1 -Mode pyarmor

param(
    [ValidateSet("nuitka", "pyarmor")]
    [string]$Mode = "nuitka"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host "=== YUNO TECH PROTECTED BUILD ($Mode) ===" -ForegroundColor Cyan

if ($Mode -eq "nuitka") {
    # Biên dịch toàn bộ Python -> mã máy C/x64 (không thể giải nén bằng pyinstxtractor)
    python -m nuitka `
        --standalone `
        --onefile `
        --windows-console-mode=disable `
        --enable-plugin=pyqt5 `
        --windows-icon-from-ico=assets/yuno_logo.ico `
        --include-data-dir=assets=assets `
        --include-package=core `
        --include-package=api `
        --include-package=engine `
        --include-package=models `
        --include-package=ui_qt `
        --include-package=bridge `
        --output-dir=dist_protected `
        --output-filename=YUNO_BookingAuto.exe `
        main.py
    Write-Host "DONE -> $Root\dist_protected\YUNO_BookingAuto.exe" -ForegroundColor Green
} else {
    # Rối toàn bộ mã nguồn Python bằng PyArmor rồi đóng gói
    if (Test-Path "dist_obf") { Remove-Item -Recurse -Force "dist_obf" }
    pyarmor gen -O dist_obf -r main.py core api engine models ui_qt bridge
    Copy-Item -Recurse -Force "assets" "dist_obf\assets"
    Set-Location "dist_obf"
    pyinstaller --noconfirm --onefile --windowed --icon=assets/yuno_logo.ico --add-data "assets;assets" --name "YUNO_BookingAuto" main.py
    Write-Host "DONE -> $Root\dist_obf\dist\YUNO_BookingAuto.exe" -ForegroundColor Green
}

