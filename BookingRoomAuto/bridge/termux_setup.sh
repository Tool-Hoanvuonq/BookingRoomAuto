#!/bin/bash
SERVER="https://punk-episode-exclude-forget.trycloudflare.com"

echo "======================================================="
echo "  CAI DAT MOI TRUONG TERMUX REDFINGER (TU DONG 100%)"
echo "======================================================="

# 1. Kiem tra va cai dat python neu chua co
if ! command -v python &> /dev/null; then
    echo "[*] Dang cai dat python..."
    pkg update -y
    pkg install python -y
fi

# 2. Kiem tra va cai dat thu vien requests, urllib3
if ! python -c "import requests" &> /dev/null; then
    echo "[*] Dang cai dat thu vien python (requests, urllib3)..."
    pip install requests urllib3
fi

# 3. Kiem tra va cai dat android-tools (adb)
if ! command -v adb &> /dev/null; then
    echo "[*] Dang cai dat adb (android-tools)..."
    pkg install android-tools -y
fi

# 4. Ket noi ADB noi bo Redfinger
echo "[*] Ket noi ADB noi bo 127.0.0.1:5555..."
adb connect 127.0.0.1:5555

# 5. Tai file worker.py moi nhat tu PC
echo "[*] Cap nhat worker.py tu Bridge PC..."
curl -k -s "$SERVER/worker.py" -o worker.py

# 6. Khoi dong worker
echo "[*] Khoi dong worker ket noi toi PC..."
python worker.py
