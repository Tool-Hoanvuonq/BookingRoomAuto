#!/bin/bash
echo "======================================================="
echo "   VINPEARL REDFINGER AUTO SETUP (1-CLICK INSTALL)     "
echo "======================================================="

echo "[1/4] Dang cai dat Python va Android Tools (ADB)..."
pkg update -y
pkg install -y python android-tools

echo "[2/4] Dang cai dat thu vien requests..."
pip install requests

echo "[3/4] Dang ket noi ADB cuc bo (127.0.0.1:5555)..."
adb connect 127.0.0.1:5555
adb devices

echo "[4/4] Dang tai Smart Worker tu PC..."
SERVER="https://measurements-anne-worcester-fireplace.trycloudflare.com"
curl -sO "$SERVER/worker.py"

echo "======================================================="
echo "   CAI DAT HOAN TAT! DANG BAT WORKER DON LENH TU PC... "
echo "======================================================="
python worker.py
