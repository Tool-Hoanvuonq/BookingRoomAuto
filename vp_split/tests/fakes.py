# -*- coding: utf-8 -*-
"""Stub service cho test — không gọi mạng thật, không cần điện thoại."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    mode = "ok"

    def log_message(self, *a):
        pass

    def _send(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.startswith("/health"):
            return self._send(200, {"ok": True, "agent_ok": True,
                                    "agent": {"pkg": "test", "sdk": 34}})
        if self.path.startswith("/v1/status"):
            return self._send(200, {"ok": True, "has_session": True})
        self._send(404, {"error": "nope"})

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n).decode() or "{}") if n else {}
        kind = body.get("kind", "both")

        if self.path.startswith("/v1/token"):
            if self.mode == "empty":
                return self._send(200, {"ok": False, "device_token": "",
                                        "gateway_token": "", "hint": "máy test không đạt"})
            if self.mode == "error":
                return self._send(500, {"ok": False, "error": "boom"})
            return self._send(200, {
                "ok": True, "action": "create_booking_1", "request_hash": "HASH",
                "device_token": "DEV" if kind in ("device", "both") else "",
                "gateway_token": "GW" if kind in ("gateway", "both") else ""})

        if self.path.startswith("/v1/recon"):
            return self._send(200, {"ok": True, "ctx": {"pointLeft": 25, "propertyId": "P1"}})
        if self.path.startswith("/v1/prepare"):
            return self._send(200, {"ok": True, "body": {"a": 1}, "rate": {}})
        if self.path.startswith("/v1/submit"):
            return self._send(200, {"ok": True, "http": 200, "response": {"code": "0"}})
        if self.path.startswith("/v1/session"):
            return self._send(200, {"mode": "manual"})
        self._send(404, {"error": "nope"})


class StubServer(object):
    def __init__(self, mode="ok"):
        handler = type("H", (_Handler,), {"mode": mode})
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.httpd.daemon_threads = True
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return "http://127.0.0.1:%d" % self.port

    def __exit__(self, *a):
        self.httpd.shutdown()
        self.httpd.server_close()
