#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""attestd — service local cấp token thiết bị + chạy luồng đặt phòng.

Chạy trên máy có điện thoại Android cắm USB (frida-server đang chạy).
Tool của bạn chỉ nói chuyện với nó qua HTTP 127.0.0.1:8765.

    python attestd.py                 # chạy service
    python attestd.py --self-test     # kiểm tra service + máy + app
"""

import argparse
import copy
import json
import os
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import agent as agent_mod
import vp_api

HERE = os.path.dirname(os.path.abspath(__file__))
CFG_PATH = os.path.join(HERE, "config.json")

STATE_LOCK = threading.Lock()
SERVICE = None


# ======================================================================
def load_cfg():
    with open(CFG_PATH, encoding="utf-8") as f:
        return json.load(f)


def merged(base, over):
    c = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if k in ("guest",) and isinstance(v, dict):
            c.setdefault("guest", {}).update(v)
        else:
            c[k] = v
    return c


class Service(object):
    def __init__(self, cfg):
        self.cfg = cfg
        self.out_dir = os.path.join(HERE, cfg.get("out_dir", "run_out"))
        self.api = vp_api.Api(self.out_dir)
        self.agent = agent_mod.DeviceAgent(cfg)
        self.ctx = None

    # ---------------- session / api ----------------
    def connect(self, access_token=None, vin3s_token=None, force_login=False):
        if not self.api.base:
            self.api.probe_base()
        if access_token:
            self.api.access_token = access_token
            self.api.vin3s_token = vin3s_token or access_token
            return {"mode": "manual"}
        if self.api.access_token and not force_login:
            return {"mode": "cached"}
        vp_api.login(self.api, self.cfg["email"], self.cfg["password"])
        return {"mode": "login"}

    def do_recon(self, cfg):
        ctx = vp_api.recon(self.api, cfg)
        self.ctx = ctx
        return {
            "userId": ctx.get("userId"),
            "villaOwnerId": ctx.get("villaOwnerId"),
            "propertyId": ctx.get("propertyId"),
            "annualPoint": ctx.get("annualPoint"),
            "usedPoint": ctx.get("usedPoint"),
            "pointLeft": ctx.get("pointLeft"),
        }

    def do_search(self, cfg):
        if not self.ctx:
            self.do_recon(cfg)
        j, rates = vp_api.search_rooms(self.api, self.ctx, cfg)
        return j, rates

    # ---------------- token ----------------
    def mint(self, kind, action=None):
        kind = (kind or "both").lower()
        action = action or vp_api.make_action(self.cfg.get("action_prefix", "create_booking_"))
        out = {"action": action, "request_hash": vp_api.make_hash(action)}
        if kind in ("device", "k1", "integrity"):
            d = self.agent.mint_device(action) or {}
            out.update({"device_token": d.get("token") or "",
                        "echo_hash": d.get("request_hash") or ""})
        elif kind in ("gateway", "k2", "recaptcha"):
            out.update({"gateway_token": self.agent.mint_gateway(
                self.cfg.get("gateway_action", "create_booking_btb")) or ""})
        else:
            out.update(self.agent.mint_both(action))
        out["ok"] = bool(out.get("device_token") or out.get("gateway_token"))
        if not out.get("device_token") and kind in ("device", "k1", "both"):
            out["hint"] = ("token thiết bị rỗng — máy hiện tại không qua được mức "
                           "device integrity (thử máy thật khác, hoặc xem log [vp])")
        return out

    # ---------------- booking ----------------
    def prepare(self, cfg):
        j, rates = self.do_search(cfg)
        if j is None or not rates:
            return {"ok": False, "error": "không search được phòng cho ngày này "
                                          "(allotment có thể chưa mở)",
                    "ctx": self.ctx}
        sig = vp_api.pick_signature(j)
        body = vp_api.build_body(cfg, self.ctx, rates[0], sig)
        path = self.api.dump("04_body.json", body)
        return {"ok": True, "body": body, "rate": rates[0],
                "rates_found": len(rates), "body_file": path,
                "ctx": {k: self.ctx.get(k) for k in
                        ("villaOwnerId", "propertyId", "pointLeft")}}

    def submit(self, cfg):
        prep = self.prepare(cfg)
        if not prep.get("ok"):
            return prep
        body = prep["body"]
        tok = self.mint("both")
        if not tok.get("device_token"):
            return {"ok": False, "stage": "token", "detail": tok,
                    "error": "không lấy được token thiết bị, chưa gửi đơn"}
        body["CaptchaToken"] = tok.get("gateway_token") or ""
        r = self.api.post("/mobile-vinpearl/booking/create", body,
                          extra_headers={"X-Integrity-Token": tok["device_token"]})
        try:
            js = r.json()
        except Exception:
            js = None
        if js is not None:
            self.api.dump("05_create_response.json", js)
        return {"ok": r.status_code == 200, "http": r.status_code,
                "response": js if js is not None else (r.text or "")[:2000],
                "body_file": prep.get("body_file")}


# ======================================================================
class Handler(BaseHTTPRequestHandler):
    server_version = "attestd/1.0"
    protocol_version = "HTTP/1.1"

    # ---- helpers ----
    def _send(self, code, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except Exception:
            pass

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if not n:
            return {}
        raw = self.rfile.read(n)
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def _auth_ok(self):
        key = (SERVICE.cfg.get("api_key") or "").strip()
        if not key:
            return True
        return (self.headers.get("X-Service-Key") or "") == key

    def log_message(self, fmt, *a):
        sys.stderr.write("[http] %s - %s\n" % (self.address_string(), fmt % a))

    # ---- routes ----
    def do_GET(self):
        if self.path.startswith("/health"):
            return self._health()
        if self.path.startswith("/v1/status"):
            return self._status()
        self._send(404, {"error": "unknown path"})

    def do_POST(self):
        if not self._auth_ok():
            return self._send(401, {"error": "bad service key"})
        body = self._body()
        try:
            with STATE_LOCK:
                if self.path.startswith("/v1/token"):
                    return self._send(200, self._token(body))
                if self.path.startswith("/v1/session"):
                    return self._send(200, self._session(body))
                if self.path.startswith("/v1/recon"):
                    return self._send(200, self._recon(body))
                if self.path.startswith("/v1/prepare"):
                    return self._send(200, self._prepare(body))
                if self.path.startswith("/v1/submit"):
                    return self._send(200, self._submit(body))
                if self.path.startswith("/v1/agent/reset"):
                    SERVICE.agent.reset()
                    return self._send(200, {"ok": True})
        except Exception as e:
            return self._send(500, {"ok": False, "error": str(e),
                                    "trace": traceback.format_exc()[-1200:]})
        self._send(404, {"error": "unknown path"})

    # ---- implementations ----
    def _health(self):
        out = {"ok": True, "service": "attestd", "time": int(time.time())}
        try:
            out["agent"] = SERVICE.agent.config()
            out["agent_ok"] = True
        except Exception as e:
            out["agent_ok"] = False
            out["agent_error"] = str(e)[:300]
        self._send(200, out)

    def _status(self):
        self._send(200, {
            "ok": True,
            "api_base": SERVICE.api.base,
            "has_session": bool(SERVICE.api.access_token),
            "ctx": SERVICE.ctx,
            "cfg": {k: SERVICE.cfg[k] for k in
                    ("property_code", "arrival", "departure", "point", "rooms", "adult", "child")},
        })

    def _token(self, body):
        return SERVICE.mint(body.get("kind"), body.get("action"))

    def _session(self, body):
        if body.get("relogin"):
            SERVICE.api.access_token = None
        return SERVICE.connect(body.get("access_token"), body.get("vin3s_token"),
                               force_login=bool(body.get("relogin")))

    def _cfg(self, body):
        return merged(SERVICE.cfg, body.get("overrides") or body)

    def _recon(self, body):
        cfg = self._cfg(body)
        SERVICE.connect()
        return {"ok": True, "ctx": SERVICE.do_recon(cfg)}

    def _prepare(self, body):
        cfg = self._cfg(body)
        SERVICE.connect()
        return SERVICE.prepare(cfg)

    def _submit(self, body):
        cfg = self._cfg(body)
        SERVICE.connect()
        return SERVICE.submit(cfg)


# ======================================================================
def self_test():
    print("[1] nạp config ...")
    cfg = load_cfg()
    print("    property=%s  %s -> %s  point=%s"
          % (cfg["property_code"], cfg["arrival"], cfg["departure"], cfg["point"]))
    svc = Service(cfg)
    print("[2] kết nối máy Android + app ...")
    try:
        print("    agent:", json.dumps(svc.agent.config(), ensure_ascii=False))
    except Exception as e:
        print("    [X] không kết nối được:", e)
        return 2
    print("[3] mint thử 2 token ...")
    try:
        t = svc.mint("both")
        print("    action:", t["action"])
        print("    device token len:", len(t.get("device_token") or ""),
              "| hash khớp:", t.get("echo_hash") == t.get("request_hash"))
        print("    gateway token len:", len(t.get("gateway_token") or ""))
    except Exception as e:
        print("    [X] mint lỗi:", e)
        return 3
    print("[4] kiểm tra mạng tới API ...")
    try:
        print("    base:", svc.api.probe_base())
    except Exception as e:
        print("    [!] API không vào được từ máy này:", e)
    print("\nXong. Nếu 3 dòng trên đều có số > 0 thì chạy daemon: python attestd.py")
    return 0


def main():
    global SERVICE
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--host")
    ap.add_argument("--port", type=int)
    args = ap.parse_args()

    if args.self_test:
        sys.exit(self_test())

    cfg = load_cfg()
    SERVICE = Service(cfg)
    host = args.host or cfg.get("listen_host", "127.0.0.1")
    port = args.port or int(cfg.get("listen_port", 8765))

    srv = ThreadingHTTPServer((host, port), Handler)
    srv.daemon_threads = True
    print("attestd chạy tại http://%s:%d  (Ctrl+C để dừng)" % (host, port), flush=True)
    print("  GET  /health          — tình trạng service + máy", flush=True)
    print("  POST /v1/token        — {kind: device|gateway|both}", flush=True)
    print("  POST /v1/session      — {access_token, vin3s_token} nạp tay", flush=True)
    print("  POST /v1/recon        — điểm + propertyId + danh sách quỹ phòng", flush=True)
    print("  POST /v1/prepare      — dựng body, không gửi", flush=True)
    print("  POST /v1/submit       — mint token + gửi đơn thật", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\ndừng.")


if __name__ == "__main__":
    main()
