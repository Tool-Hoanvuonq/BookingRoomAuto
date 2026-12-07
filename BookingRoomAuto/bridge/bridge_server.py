import sys
import time
import subprocess
from pathlib import Path
try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass
from flask import Flask, jsonify, request

BRIDGE_DIR = Path(__file__).resolve().parent
app = Flask(__name__)

# Hang doi tin hieu ky (ho tro da thiet bi theo device_id)
pending_command = None
last_result = None
device_queues = {}
online_devices = {}

@app.route("/")
def index():
    return jsonify({"status": "Vinpearl Signing Bridge Online", "time": time.time()})

@app.route("/worker.py")
def get_worker_script():
    try:
        with open(BRIDGE_DIR / "termux_worker.py", "r", encoding="utf-8") as f:
            return f.read(), 200, {"Content-Type": "text/plain; charset=utf-8"}
    except Exception as e:
        return str(e), 500

@app.route("/setup.sh")
def get_setup_script():
    try:
        with open(BRIDGE_DIR / "termux_setup.sh", "r", encoding="utf-8") as f:
            return f.read(), 200, {"Content-Type": "text/plain; charset=utf-8"}
    except Exception as e:
        return str(e), 500

@app.route("/poll", methods=["GET"])
def poll_command():
    """App Android / Termux goi vao day de cho tin hieu tu Tool PC (ho tro device_id rieng)."""
    global pending_command
    dev_id = (request.args.get("device_id") or "").strip()
    if dev_id:
        info = online_devices.setdefault(dev_id, {"device_id": dev_id, "device_name": dev_id, "status": "Online"})
        info["last_seen"] = time.time()
        info["bridge_connected"] = True
        info["status"] = "Online"
        info["proxy_ip"] = request.remote_addr or "LAN"
        q = device_queues.get(dev_id)
        if q:
            cmd = q.pop(0)
            return jsonify({"has_command": True, "action": cmd, "command": cmd})

    if pending_command:
        cmd = pending_command
        pending_command = None
        return jsonify({"has_command": True, "action": cmd, "command": cmd})
    return jsonify({"has_command": False})


@app.route("/heartbeat", methods=["POST"])
def device_heartbeat():
    """App Android bao cao trang thai thiet bi (man hinh khoa/mo, pin, so app nhan ban, tro nang)."""
    data = request.json or {}
    dev_id = str(data.get("device_id") or "").strip()
    if not dev_id:
        return jsonify({"error": "missing device_id"}), 400
    data["last_seen"] = time.time()
    data["bridge_connected"] = True
    data["status"] = "Online"
    data["proxy_ip"] = data.get("proxy_ip") or request.remote_addr or "LAN"
    online_devices[dev_id] = data
    return jsonify({"status": "ok", "device_id": dev_id})


@app.route("/devices", methods=["GET"])
def list_connected_devices():
    """Tra ve danh sach cac thiet bi Android dang online ket noi vao Bridge Server."""
    now = time.time()
    result = []
    for dev_id, info in list(online_devices.items()):
        age = now - float(info.get("last_seen", 0))
        item = dict(info)
        item["status"] = "Online" if age < 15 else "Offline"
        item["bridge_connected"] = (age < 15)
        item["sync_status"] = f"Đã kết nối ({int(age * 1000)}ms)" if age < 15 else "Mất kết nối"
        result.append(item)
    return jsonify({"devices": result, "count": len(result)})

@app.route("/execute", methods=["POST"])
def execute_command():
    """Tool tren PC gui bat ky lenh nao sang Termux va cho ket qua tra ve."""
    global pending_command, last_result
    data = request.json or {}
    last_result = None
    pending_command = data
    
    # Cho Termux tra ket qua (timeout 15 giay)
    start_time = time.time()
    while time.time() - start_time < 15:
        if last_result is not None:
            res = last_result
            last_result = None
            return jsonify({"status": "success", "result": res})
        time.sleep(0.1)
    return jsonify({"status": "timeout", "message": "Termux khong phan hoi trong 15s"}), 504

@app.route("/get_integrity_token", methods=["GET", "POST"])
def get_integrity_token():
    """Tool gọi vào đây để yêu cầu Termux trên Redfinger lấy Google Play Integrity Token."""
    global pending_command, last_result
    req_hash = request.args.get("hash")
    if not req_hash and request.is_json:
        req_hash = (request.json or {}).get("hash", "")
    req_hash = req_hash or ""

    last_result = None
    pending_command = {
        "action": "get_integrity_token",
        "type": "get_integrity_token",
        "hash": req_hash,
        "timestamp": time.time()
    }
    print(f"[BridgeServer] Đã nhận yêu cầu lấy Token từ Tool PC! Đang chuyển lệnh tới Redfinger...")

    # Chờ Termux trên Redfinger phản hồi lại (timeout 12s)
    start_time = time.time()
    while time.time() - start_time < 12:
        if last_result is not None:
            res = last_result
            last_result = None
            token = res.get("token") or res.get("integrity_token")
            if token:
                print(f"[BridgeServer] -> ĐÃ NHẬN TOKEN THÀNH CÔNG TỪ REDFINGER ({token[:30]}...) trong {round((time.time() - start_time) * 1000)}ms!")
                return jsonify({"status": "success", "token": token, "duration_ms": round((time.time() - start_time) * 1000, 1)})
            elif res.get("error"):
                return jsonify({"status": "error", "message": res.get("error")}), 500
        time.sleep(0.05)
    return jsonify({"status": "timeout", "message": "Redfinger không phản hồi token trong 12s"}), 504

@app.route("/status", methods=["GET"])
def get_status():
    global pending_command, last_result
    return jsonify({
        "server": "online",
        "pending_command": pending_command,
        "last_result": last_result,
        "time": time.time()
    })

@app.route("/trigger_sign", methods=["POST", "GET"])
def trigger_sign():
    """Tool tren PC/VPS goi vao day de ra lenh cho Termux bam nut ky."""
    global pending_command, last_result
    last_result = None
    x = request.args.get("x", 360)
    y = request.args.get("y", 1200)
    wait = request.args.get("wait", "0")
    pending_command = {"action": "tap", "x": x, "y": y, "timestamp": time.time()}
    
    if wait == "1":
        start_t = time.time()
        while time.time() - start_t < 10:
            if last_result is not None:
                return jsonify({"status": "executed", "result": last_result, "duration_ms": round((time.time() - start_t) * 1000, 1)})
            time.sleep(0.05)
        return jsonify({"status": "timeout", "message": "Termux chua phan hoi trong 10s"}), 504

    return jsonify({"status": "Command queued", "target": {"x": x, "y": y}})

@app.route("/trigger_login", methods=["POST", "GET"])
def trigger_login():
    """Tool tren PC/VPS goi vao day de ra lenh cho Termux tu dong dang nhap vao app MyVinpearl."""
    global pending_command, last_result
    last_result = None
    wait = request.args.get("wait", "1")
    email = request.args.get("email", "Yen64dhhp@yahoo.com.vn")
    password = request.args.get("password", "Chiyen64@")
    pending_command = {"action": "login", "type": "login", "email": email, "password": password, "timestamp": time.time()}
    
    if wait == "1":
        start_t = time.time()
        while time.time() - start_t < 20:
            if last_result is not None:
                return jsonify({"status": "login_executed", "result": last_result, "duration_ms": round((time.time() - start_t) * 1000, 1)})
            time.sleep(0.1)
        return jsonify({"status": "timeout", "message": "Termux chua phan hoi trong 20s"}), 504

    return jsonify({"status": "Command queued", "target": "login"})

@app.route("/dispatch_booking", methods=["POST"])
def dispatch_booking():
    """Tool PC bắn gói lệnh (tài khoản + phòng + ngày + booker) sang đúng device_id & app slot."""
    global pending_command, last_result
    data = request.json or {}
    data.setdefault("action", "dispatch_booking")
    data["timestamp"] = time.time()
    last_result = None
    dev_id = str(data.get("device_id") or "").strip()
    if dev_id:
        device_queues.setdefault(dev_id, []).append(data)
        print(f"[BridgeServer] Đã đẩy lệnh tới [{dev_id} / Slot {data.get('slot_index', 1)}]: {data.get('hotel_name')}")
        return jsonify({"status": "queued", "device_id": dev_id, "action": data["action"]})
    pending_command = data
    print(f"[BridgeServer] Đã đẩy lệnh chung sang App Android: {data.get('hotel_name')}")
    return jsonify({"status": "queued", "action": data["action"]})


@app.route("/report_status", methods=["POST"])
def report_status():
    """App Android bao cao ket qua sau khi da thuc hien lenh (va tu dong chuyen tiep canh bao crack APK len Vercel/Sheet)."""
    global last_result
    data = request.json or {}
    data["reported_at"] = time.time()
    last_result = data
    print(f"[BridgeServer] Ket qua tu Phone: {data}")
    if str(data.get("status") or "") == "app_tamper_alert":
        try:
            sys.path.insert(0, str(BRIDGE_DIR.parent))
            from core.license_manager import push_security_event
            push_security_event(
                threat_type=str(data.get("error_type") or "APP_TAMPER_ALERT"),
                details=f"[ANDROID {data.get('device_id', '')}] {data.get('message', 'Tamper APK detected')}",
                extra={"source": "ANDROID_APP", "android_device_id": data.get("device_id", "")},
                lock_key_remote=False,
            )
        except Exception as ex:
            print(f"[BridgeServer] Forward tamper alert error: {ex}")
    elif str(data.get("status") or "") == "client_debug_log":
        try:
            sys.path.insert(0, str(BRIDGE_DIR.parent))
            from core.license_manager import _vercel_server_post
            _vercel_server_post("/report_status", data, timeout=4.0)
        except Exception as ex:
            print(f"[BridgeServer] Forward debug log error: {ex}")
    return jsonify({"status": "acknowledged"})

active_tunnel_url = None

@app.route("/tunnel_url")
def get_tunnel_url():
    return jsonify({"tunnel_url": active_tunnel_url})

def start_cloudflared_tunnel():
    global active_tunnel_url
    import re
    cf_path = str(BRIDGE_DIR / "cloudflared.exe")
    if not (BRIDGE_DIR / "cloudflared.exe").exists():
        return
    print(f"[BridgeServer] Đang khởi động Cloudflare Tunnel ({cf_path})...")
    try:
        p = subprocess.Popen(
            [cf_path, "tunnel", "--url", "http://127.0.0.1:8765"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )
        for line in iter(p.stdout.readline, ''):
            m = re.findall(r'https://[a-zA-Z0-9-]+\.trycloudflare\.com', line)
            if m:
                active_tunnel_url = m[-1]
                print("\n" + "=" * 65)
                print(f"  [BRIDGE ONLINE] LINK KẾT NỐI TỪ REDFINGER:")
                print(f"  {active_tunnel_url}")
                print("=" * 65 + "\n")
                try:
                    worker_file = BRIDGE_DIR / "termux_worker.py"
                    with open(worker_file, "r", encoding="utf-8") as f:
                        worker_code = f.read()
                    updated = re.sub(r'SERVER\s*=\s*"[^"]*"', f'SERVER = "{active_tunnel_url}"', worker_code)
                    with open(worker_file, "w", encoding="utf-8") as f:
                        f.write(updated)
                    with open(BRIDGE_DIR / "tunnel_url.txt", "w", encoding="utf-8") as f:
                        f.write(active_tunnel_url)
                except Exception as ex:
                    print(f"[BridgeServer] Lỗi ghi tunnel_url: {ex}")
    except Exception as err:
        print(f"[BridgeServer] Không thể khởi động cloudflared: {err}")

if __name__ == "__main__":
    import socket
    import threading
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        lan_ip = s.getsockname()[0]
        s.close()
    except Exception:
        lan_ip = "127.0.0.1"
    threading.Thread(target=start_cloudflared_tunnel, daemon=True).start()
    print(f"Starting Vinpearl Bridge Server on 0.0.0.0:8765 (LAN Wi-Fi: http://{lan_ip}:8765)...")
    app.run(host="0.0.0.0", port=8765, debug=False)

