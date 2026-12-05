"""
Phone bridge — the ONLY place that talks to the Android app over frida RPC.

Frozen responsibility:
  in : nothing / action string
  out: contract.TokenBundle

It must never know about HTTP, bookings, JSON payloads or the backend schema.
"""

from __future__ import annotations

import json
import time

import frida  # noqa: F401  (optional dependency, only needed at runtime)

import contract as c


class PhoneBridgeError(RuntimeError):
    pass


class PhoneBridge:
    def __init__(self, device_id: str | None = None, script_path: str = "bridge/frida_myvinpearl.js"):
        dev = frida.get_device(device_id) if device_id else frida.get_usb_device(timeout=10)
        self._pid = dev.spawn([c.PACKAGE_NAME])
        self._session = dev.attach(self._pid)
        with open(script_path, "r", encoding="utf-8") as fh:
            self._script = self._session.create_script(fh.read())
        self._script.on("message", self._on_message)
        self._script.load()
        dev.resume(self._pid)

    @staticmethod
    def _on_message(message, data) -> None:
        if message.get("type") == "error":
            print("[phone]", json.dumps(message, ensure_ascii=False)[:400])

    def info(self) -> dict:
        return self._script.exports_sync.config()

    def mint(self) -> c.TokenBundle:
        """One mint round. Never cache the result, never reuse it."""
        action = c.integrity_action()
        raw = self._script.exports_sync.both(action)
        return c.TokenBundle(
            integrity_token=str(raw["integrity"]["token"]),
            recaptcha_token=str(raw["recaptcha"]),
            action=str(raw["integrity"]["action"]),
            request_hash=str(raw["integrity"]["request_hash"]),
            minted_at=time.time(),
        )

    def close(self) -> None:
        try:
            self._session.detach()
        except Exception:
            pass


def mint_now() -> c.TokenBundle:
    """Convenience for flow/: spawn, mint once, die."""
    bridge = PhoneBridge()
    try:
        return c.validate_bundle(bridge.mint())
    finally:
        bridge.close()
