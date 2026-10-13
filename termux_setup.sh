#!/bin/bash
SERVER="https://remix-con-mlb-click.trycloudflare.com"
adb connect 127.0.0.1:5555
echo "[*] Cap nhat worker.py (bo qua SSL)..."
curl -k -sO "$SERVER/worker.py"
echo "[*] Chay worker..."
python worker.py
