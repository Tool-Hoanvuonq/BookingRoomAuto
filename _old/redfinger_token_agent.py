import sys
import time
import json
import logging
from flask import Flask, request, jsonify

# pyrefly: ignore [missing-import]
try:
    import frida
except ImportError:
    frida = None

app = Flask(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

PACKAGE_NAME = "net.cloudhms.booking.vinpearl"
frida_session = None
frida_script = None

JS_HOOK_CODE = """
rpc.exports = {
    getintegritytoken: function(requestHash) {
        return new Promise(function(resolve, reject) {
            Java.perform(function() {
                try {
                    console.log("[Frida] Dang tim class PlayIntegrityHelper...");
                    var Helper = Java.use("net.cloudhms.hmsbase.helper.PlayIntegrityHelper");
                    
                    // Thử gọi qua instance singleton hoặc static helper
                    var helperInstance = Helper.INSTANCE ? Helper.INSTANCE.value : Helper.$new();
                    
                    // Tạo callback hoặc coroutine Continuation
                    var Continuation = Java.use("kotlin.coroutines.Continuation");
                    var CustomContinuation = Java.registerClass({
                        name: "com.vinpearl.bridge.TokenCallback",
                        implements: [Continuation],
                        methods: {
                            getContext: function() {
                                var EmptyCoroutineContext = Java.use("kotlin.coroutines.EmptyCoroutineContext");
                                return EmptyCoroutineContext.INSTANCE.value;
                            },
                            resumeWith: function(result) {
                                try {
                                    var resStr = result ? result.toString() : "";
                                    console.log("[Frida] Token nhan duoc: " + resStr.substring(0, 30) + "...");
                                    resolve(resStr);
                                } catch(e) {
                                    resolve("");
                                }
                            }
                        }
                    });

                    var callback = CustomContinuation.$new();
                    console.log("[Frida] Dang goi requestIntegrityTokenWithHash...");
                    helperInstance.requestIntegrityTokenWithHash(requestHash, callback);

                } catch (err) {
                    console.log("[Frida Error] " + err);
                    resolve("");
                }
            });
        });
    }
};
"""

def init_frida():
    global frida_session, frida_script
    if not frida:
        print("[!] Chua cai dat frida trong Python. Vui long chay: pip install frida")
        return False
    try:
        device = frida.get_usb_device() if frida.get_device_manager().enumerate_devices() else frida.get_local_device()
        print(f"[*] Dang ket noi toi app: {PACKAGE_NAME}...")
        frida_session = device.attach(PACKAGE_NAME)
        frida_script = frida_session.create_script(JS_HOOK_CODE)
        frida_script.load()
        print("[+] Hook Frida vao MyVinpearl thanh cong 100%!")
        return True
    except Exception as e:
        print(f"[-] Khong the ket noi Frida: {e}")
        return False

@app.route("/get_integrity_token", methods=["POST", "GET"])
def get_integrity_token():
    global frida_script
    req_hash = (request.json or {}).get("hash", "") if request.is_json else request.args.get("hash", "")
    req_hash = req_hash or "VinpearlBookingAction"
    
    token = None
    if frida_script:
        try:
            token = frida_script.exports_sync.getintegritytoken(req_hash)
        except Exception as e:
            print(f"[-] Loi khi goi export Frida: {e}")

    if not token or len(token) < 20:
        # Neu mat ket noi session, thu khoi tao lai
        if init_frida():
            try:
                token = frida_script.exports_sync.getintegritytoken(req_hash)
            except Exception:
                token = None

    if token and len(token) > 20:
        return jsonify({"status": "success", "token": token})
    return jsonify({"status": "error", "message": "Khong the lay token tu app"}), 500

@app.route("/ping")
def ping():
    return jsonify({"status": "online", "time": time.time()})

if __name__ == "__main__":
    print("=" * 60)
    print("  REDFINGER TOKEN PROVIDER AGENT (Google Play Integrity)")
    print("=" * 60)
    init_frida()
    print("[*] Server dang chay tai http://127.0.0.1:8888")
    app.run(host="0.0.0.0", port=8888, debug=False)
