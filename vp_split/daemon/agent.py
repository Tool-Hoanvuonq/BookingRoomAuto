# -*- coding: utf-8 -*-
"""Quản lý phiên Frida tới app thật trên máy Android cắm USB.

Trách nhiệm duy nhất: mở session, load agent.js, expose 3 hàm mint.
Daemon bên ngoài không cần biết gì thêm.
"""

import os
import threading
import time


class AgentError(RuntimeError):
    pass


class DeviceAgent(object):
    def __init__(self, cfg, js_path=None):
        self.cfg = cfg
        self.js_path = js_path or os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "agent_js", "agent.js")
        self._lock = threading.Lock()
        self._session = None
        self._script = None
        self._device = None
        self._boot_ms = 0

    # ------------------------------------------------------------------
    def _connect(self):
        try:
            import frida
        except ImportError:
            raise AgentError("chưa cài frida: pip install frida")

        pkg = self.cfg["pkg"]
        try:
            dev = frida.get_usb_device(timeout=15)
        except Exception as e:
            raise AgentError("không thấy máy Android qua USB: %s" % e)

        try:
            session = dev.attach(pkg)
        except Exception:
            try:
                pid = dev.spawn([pkg])
                session = dev.attach(pid)
                dev.resume(pid)
                time.sleep(6)
            except Exception as e:
                raise AgentError("không attach/spawn được %s: %s" % (pkg, e))

        with open(self.js_path, encoding="utf-8") as f:
            src = f.read()

        script = session.create_script(src)
        script.on("message", self._on_msg)
        script.load()
        time.sleep(0.8)

        self._device, self._session, self._script = dev, session, script
        self._boot_ms = int(time.time() * 1000)
        return script

    def _on_msg(self, msg, data):
        try:
            print("[agent]", msg, flush=True)
        except Exception:
            pass

    def _ensure(self):
        if self._script is not None:
            return self._script
        return self._connect()

    def reset(self):
        with self._lock:
            self._script = None
            self._session = None
            try:
                if self._session is not None:
                    self._session.detach()
            except Exception:
                pass
            return self._connect()

    # ------------------------------------------------------------------
    def _call(self, name, *args):
        with self._lock:
            last = None
            for attempt in (1, 2):
                try:
                    script = self._ensure()
                    fn = getattr(script.exports_sync, name)
                    return fn(*args)
                except Exception as e:
                    last = e
                    self._script = None
                    if attempt == 1:
                        time.sleep(1.2)
            raise AgentError("%s lỗi: %s" % (name, last))

    # ------------------------------------------------------------------
    def config(self):
        return self._call("config")

    def mint_device(self, action):
        """Token loại 1 (X-Integrity-Token). Trả dict {token, request_hash}."""
        return self._call("mint_integrity", action)

    def mint_gateway(self, action):
        """Token loại 2 (CaptchaToken). Trả string."""
        return self._call("mint_recaptcha", action)

    def mint_both(self, action):
        d = self.mint_device(action) or {}
        g = self.mint_gateway(action) or ""
        return {
            "device_token": d.get("token") or "",
            "device_hash": d.get("request_hash") or "",
            "gateway_token": g,
        }

    def alive(self):
        try:
            self._ensure()
            self._call("config")
            return True
        except Exception:
            return False
