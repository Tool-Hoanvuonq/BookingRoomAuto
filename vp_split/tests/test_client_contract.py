# -*- coding: utf-8 -*-
"""Test hợp đồng của client + kiểm tra repo không chứa code tự sinh token."""

import ast
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from client.token_service import (TokenService, ServiceError,  # noqa: E402
                                  ServiceUnavailable)
from tests.fakes import StubServer  # noqa: E402


# ----------------------------------------------------------------------
def test_health_ok():
    with StubServer() as url:
        assert TokenService(url).health()["ok"] is True


def test_device_token():
    with StubServer() as url:
        assert TokenService(url).token("device") == "DEV"


def test_gateway_token():
    with StubServer() as url:
        assert TokenService(url).token("gateway") == "GW"


def test_bundle_returns_both():
    with StubServer() as url:
        b = TokenService(url).bundle()
        assert b["device"] == "DEV" and b["gateway"] == "GW"


def test_empty_token_raises():
    with StubServer(mode="empty") as url:
        with pytest.raises(ServiceError):
            TokenService(url).bundle()


def test_service_error_propagates():
    with StubServer(mode="error") as url:
        with pytest.raises(ServiceError):
            TokenService(url).token("device")


def test_unreachable_raises_unavailable():
    svc = TokenService("http://127.0.0.1:1", timeout=2)
    with pytest.raises(ServiceUnavailable):
        svc.health()


def test_submit_flow_passthrough():
    with StubServer() as url:
        r = TokenService(url).submit(arrival="2027-03-03", departure="2027-03-04")
        assert r["ok"] is True and r["http"] == 200


# ----------------------------------------------------------------------
FORBIDDEN_MODULES = {
    "google", "googleapis", "playintegrity", "com.google.android.play",
    "selenium", "playwright", "appium", "uiautomator2",
}


def _iter_py(path):
    for base, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in
                   {".git", "__pycache__", "node_modules", "client", "tests"}]
        for f in files:
            if f.endswith(".py"):
                yield os.path.join(base, f)


def test_repo_has_no_token_issuing_code():
    """Không file nào ngoài client/ được import SDK phát hành token."""
    bad = []
    for p in _iter_py(ROOT):
        try:
            tree = ast.parse(open(p, encoding="utf-8").read())
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            for n in names:
                if any(n.startswith(f) for f in FORBIDDEN_MODULES):
                    bad.append("%s: import %s" % (os.path.relpath(p, ROOT), n))
    assert not bad, "code tự sinh token xuất hiện trong repo:\n" + "\n".join(bad)


def test_no_token_cache():
    """Client không được cache token."""
    src = open(os.path.join(ROOT, "client", "token_service.py"), encoding="utf-8").read()
    for pat in ("lru_cache", "self._cached", "CACHE["):
        assert pat not in src, "client có cache token: %s" % pat
