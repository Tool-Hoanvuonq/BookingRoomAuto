import os
import sys
import time
import subprocess
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

SERVER = "https://remix-con-mlb-click.trycloudflare.com"
ADB = "adb -s 127.0.0.1:5555 shell"

def run_cmd(cmd):
    try:
        res = subprocess.run(f"{ADB} {cmd}", shell=True, capture_output=True, text=True, timeout=10)
        return res.stdout.strip()
    except Exception as e:
        return str(e)

print("=" * 55)
print("  VINPEARL SMART WORKER - REDFINGER (TERMUX)")
print("=" * 55)
print(f"[*] Ket noi toi server: {SERVER}")
print("[*] Dang cho lenh tu Tool tren PC...")

while True:
    try:
        r = requests.get(f"{SERVER}/poll", timeout=5, verify=False).json()
        if r.get("has_command"):
            act = r.get("action") or {}
            cmd_type = act.get("type", "tap")
            
            if cmd_type == "tap" or "x" in act:
                x = act.get("x", 360)
                y = act.get("y", 1200)
                print(f"-> [TAP] Bam toa do ({x}, {y})...")
                run_cmd(f"input tap {x} {y}")
                
            elif cmd_type == "login":
                print("-> [LOGIN] Tu dong dang nhap MyVinpearl...")
                run_cmd("monkey -p net.cloudhms.booking.vinpearl 1")
                time.sleep(2)
                run_cmd("input tap 250 120")
                time.sleep(1)
                run_cmd("input text Yen64dhhp@yahoo.com.vn")
                run_cmd("input keyevent 66")
                run_cmd("input text Chiyen64@")
                run_cmd("input tap 360 700")

            elif cmd_type == "shell":
                sh_cmd = act.get("command", "")
                print(f"-> [SHELL] Chay lenh: {sh_cmd}")
                out = run_cmd(sh_cmd)
                requests.post(f"{SERVER}/report_status", json={"status": "ok", "output": out}, timeout=3, verify=False)
                continue

            requests.post(f"{SERVER}/report_status", json={"status": "ok", "action": act}, timeout=3, verify=False)
            print("-> [THANH CONG] Da bao cao ve PC!")
    except Exception as err:
        print(f"[!] Loi: {err}")
    time.sleep(0.5)
