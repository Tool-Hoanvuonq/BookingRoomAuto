import time
import subprocess
from flask import Flask, jsonify, request

app = Flask(__name__)

# Hang doi tin hieu ky
pending_command = None
last_result = None

@app.route("/")
def index():
    return jsonify({"status": "Vinpearl Signing Bridge Online", "time": time.time()})

@app.route("/worker.py")
def get_worker_script():
    try:
        with open("termux_worker.py", "r", encoding="utf-8") as f:
            return f.read(), 200, {"Content-Type": "text/plain; charset=utf-8"}
    except Exception as e:
        return str(e), 500

@app.route("/setup.sh")
def get_setup_script():
    try:
        with open("termux_setup.sh", "r", encoding="utf-8") as f:
            return f.read(), 200, {"Content-Type": "text/plain; charset=utf-8"}
    except Exception as e:
        return str(e), 500

@app.route("/poll", methods=["GET"])
def poll_command():
    """Termux goi vao day de cho tin hieu tu Tool."""
    global pending_command
    if pending_command:
        cmd = pending_command
        pending_command = None
        return jsonify({"has_command": True, "action": cmd, "command": cmd})
    return jsonify({"has_command": False})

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

@app.route("/report_status", methods=["POST"])
def report_status():
    """Termux bao cao ket qua sau khi da thuc hien lenh."""
    global last_result
    data = request.json or {}
    data["reported_at"] = time.time()
    last_result = data
    print(f"[BridgeServer] Ket qua tu Termux: {data}")
    return jsonify({"status": "acknowledged"})

if __name__ == "__main__":
    print("Starting Vinpearl Bridge Server on 127.0.0.1:8765...")
    app.run(host="127.0.0.1", port=8765, debug=False)
