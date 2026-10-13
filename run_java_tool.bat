@echo off
chcp 65001 >nul
echo ==========================================================
echo   KÍCH HOẠT VINPEARL BOOKING TOOL (JAVA EDITION)
echo ==========================================================

set "JAVA_EXE=C:\Program Files\Microsoft\jdk-17.0.20.101-hotspot\bin\java.exe"
set "JAVAC_EXE=C:\Program Files\Microsoft\jdk-17.0.20.101-hotspot\bin\javac.exe"

if not exist "%JAVA_EXE%" (
    set "JAVA_EXE=java"
    set "JAVAC_EXE=javac"
)

echo [*] Biên dịch mã nguồn Java...
"%JAVAC_EXE%" -encoding UTF-8 -d java_booking_tool\bin java_booking_tool\src\main\java\com\vinpearl\booking\*.java
if %errorlevel% neq 0 (
    echo [!] Lỗi biên dịch Java!
    pause
    exit /b %errorlevel%
)

echo [*] Khởi chạy ứng dụng Java...
"%JAVA_EXE%" -cp java_booking_tool\bin com.vinpearl.booking.Main
pause
