@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ==========================================================
echo   KICH HOAT VINPEARL BOOKING TOOL (JAVA EDITION)
echo ==========================================================

set "JAVA_EXE=C:\Program Files\Microsoft\jdk-17.0.20.101-hotspot\bin\java.exe"
set "JAVAC_EXE=C:\Program Files\Microsoft\jdk-17.0.20.101-hotspot\bin\javac.exe"

if not exist "%JAVA_EXE%" (
    set "JAVA_EXE=java"
    set "JAVAC_EXE=javac"
)

if not exist "bin" mkdir bin

echo [*] Bien dich ma nguon Java...
"%JAVAC_EXE%" -encoding UTF-8 -d bin src\main\java\com\vinpearl\booking\*.java
if %errorlevel% neq 0 (
    echo [!] Loi bien dich Java!
    pause
    exit /b %errorlevel%
)

echo [*] Khoi chay ung dung Java...
"%JAVA_EXE%" -cp bin com.vinpearl.booking.Main
pause
