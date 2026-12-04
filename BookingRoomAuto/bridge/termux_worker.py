import os
import sys
import time
import subprocess
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

SERVER = "https://legitimate-karen-environmental-typically.trycloudflare.com"
def run_cmd(cmd):
    # 1. Thử dùng quyền su trực tiếp (không cần mở cổng adb 5555)
    try:
        res = subprocess.run(f"su -c '{cmd}'", shell=True, capture_output=True, text=True, timeout=10)
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    except Exception:
        pass
    # 2. Thử qua adb nội bộ
    try:
        res = subprocess.run(f"adb -s 127.0.0.1:5555 shell '{cmd}'", shell=True, capture_output=True, text=True, timeout=10)
        if res.returncode == 0:
            return res.stdout.strip()
    except Exception:
        pass
    # 3. Chạy lệnh shell bình thường
    try:
        res = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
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

            elif cmd_type == "get_integrity_token":
                req_hash = act.get("hash", "")
                print(f"-> [INTEGRITY TOKEN] Dang lay Google Play Integrity Token cho hash: {req_hash[:16]}...")
                token = None
                # 1. Thử lấy từ local agent (Frida Agent chạy port 8888 trên Redfinger)
                try:
                    tok_res = requests.post("http://127.0.0.1:8888/get_integrity_token", json={"hash": req_hash}, timeout=5)
                    if tok_res.status_code == 200:
                        token = tok_res.json().get("token")
                except Exception:
                    pass

                # 2. Nếu agent chưa bật, kiểm tra qua file script get_token.py
                if not token:
                    out = run_cmd(f"python /data/data/com.termux/files/home/get_token.py '{req_hash}'")
                    if out and len(out) > 50:
                        token = out.strip()

                if token:
                    print(f"-> [THANH CONG] Da lay duoc Integrity Token ({token[:30]}...), dang gui ve PC...")
                    requests.post(f"{SERVER}/report_status", json={"status": "ok", "token": token, "action": act}, timeout=5, verify=False)
                    continue
                else:
                    print("-> [APP SIGN] Dang kich hoat xac nhan tren app MyVinpearl...")
                    run_cmd("input tap 360 1200")
                    time.sleep(0.5)
                    requests.post(f"{SERVER}/report_status", json={"status": "ok", "token": "DELEGATED_TO_APP", "action": act}, timeout=5, verify=False)
                    print("-> [THANH CONG] Da kich hoat ky truc tiep tren app!")
                    continue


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
