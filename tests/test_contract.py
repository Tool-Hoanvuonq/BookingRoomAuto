"""
FROZEN GUARD TESTS — do not weaken, do not delete.

Purpose: catch an AI agent that quietly re-invents the logic
(own hash, own header name, PC-side captcha, cached tokens, edited contract).

Run:  python -m pytest -q
"""

from __future__ import annotations

import ast
import hashlib
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "contract.py"
AGENTS = ROOT / "AGENTS.md"
LOCK = ROOT / "CONTRACT.sha256"

AI_EDITABLE_DIRS = ("api", "flow", "cli")
SCAN_SUFFIXES = (".py", ".js", ".ts")


# ---------------------------------------------------------------- lock file
def test_contract_is_unmodified():
    """If this fails, someone edited the frozen contract. Revert it."""
    assert LOCK.exists(), "CONTRACT.sha256 missing — restore it"
    expected = LOCK.read_text().strip().split()[0]
    actual = hashlib.sha256(CONTRACT.read_bytes()).hexdigest()
    assert actual == expected, (
        "contract.py was modified. Revert it (git checkout -- contract.py) "
        "or, for a deliberate change, update CONTRACT.sha256 by hand."
    )


def test_agents_md_present():
    assert AGENTS.exists(), "AGENTS.md missing — AI agents lose their rules"
    assert "FROZEN" in AGENTS.read_text(encoding="utf-8")


# ---------------------------------------------------------------- constants
def test_constants_are_exact():
    import contract as c

    assert c.INTEGRITY_HEADER == "X-Integrity-Token"
    assert c.BOOKING_PATH == "mobile-vinpearl/booking/create"
    assert c.PAYMENT_PATH == "mobile-vinpearl/payment/create"
    assert c.INTEGRITY_ACTION_PREFIX == "create_booking_"
    assert c.RECAPTCHA_ACTION == "create_booking_btb"
    assert c.RECAPTCHA_BODY_FIELD == "CaptchaToken"
    assert c.CLOUD_PROJECT_NUMBER == "644881130770"
    assert c.RECAPTCHA_SITE_KEY.startswith("6LfaQp4r")
    assert c.TOKEN_TTL_SECONDS <= 120


def test_hash_vectors():
    import contract as c

    assert c.action_hash("create_booking_1700000000000") == (
        "zIi3J0FY6oZ5JlIwj54jngG3M2zoYB5_RJTBbL8CkRw"
    )
    assert c.action_hash("create_booking_0") == (
        "96jnE6vzX88GV2La73a1KMrc-_lYVbu8Vz1quFfFtEQ"
    )


def test_hash_is_url_safe_without_padding():
    import contract as c

    h = c.action_hash(c.integrity_action())
    assert "=" not in h and "+" not in h and "/" not in h
    assert re.fullmatch(r"[A-Za-z0-9_-]{43}", h), h


# ---------------------------------------------------------------- bundle
def _good_bundle():
    import contract as c

    action = "create_booking_1700000000000"
    return c.TokenBundle(
        integrity_token="a" * 1500,
        recaptcha_token="b" * 700,
        action=action,
        request_hash=c.action_hash(action),
    )


def test_empty_recaptcha_is_rejected():
    import contract as c

    b = _good_bundle()
    b.recaptcha_token = ""
    with pytest.raises(c.ContractError):
        c.validate_bundle(b)


def test_stale_bundle_is_rejected():
    import contract as c

    b = _good_bundle()
    b.minted_at -= c.TOKEN_TTL_SECONDS + 5
    with pytest.raises(c.ContractError):
        c.validate_bundle(b)


def test_hash_mismatch_is_rejected():
    import contract as c

    b = _good_bundle()
    b.request_hash = c.action_hash("something_else")
    with pytest.raises(c.ContractError):
        c.validate_bundle(b)


def test_payload_requires_capital_captchatoken():
    import contract as c

    with pytest.raises(c.ContractError):
        c.validate_payload({"captchaToken": "x"})   # wrong case
    assert c.validate_payload({"CaptchaToken": "x"})


def test_repr_does_not_leak_tokens():
    b = _good_bundle()
    assert b.integrity_token not in repr(b)
    assert b.recaptcha_token not in repr(b)


# ---------------------------------------------------------------- layering
def _iter_sources():
    for d in AI_EDITABLE_DIRS:
        base = ROOT / d
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if p.is_file() and p.suffix in SCAN_SUFFIXES:
                yield p


def test_no_second_hash_implementation():
    """Only contract.py may hash. Prevents 'I recomputed the hash my own way'."""
    offenders = []
    for p in _iter_sources():
        text = p.read_text(encoding="utf-8", errors="replace")
        if re.search(r"^\s*(import|from)\s+(hashlib|base64)", text, re.M):
            offenders.append(str(p.relative_to(ROOT)))
        if "sha256" in text.lower() or "urlsafe_b64encode" in text:
            offenders.append(str(p.relative_to(ROOT)))
    assert not offenders, f"hash re-implemented outside contract.py: {offenders}"


def test_no_hardcoded_attestation_literals():
    """Values must come from contract.py, not be re-typed into flow code."""
    banned = [
        "644881130770",
        "6LfaQp4rAAAAAAdnqLOPQ5enDJZrAjuWUYQXop1T",
        "X-Integrity-Token",
        "mobile-vinpearl/booking/create",
        "create_booking_btb",
    ]
    offenders = []
    for p in _iter_sources():
        text = p.read_text(encoding="utf-8", errors="replace")
        for lit in banned:
            if lit in text:
                offenders.append(f"{p.relative_to(ROOT)} :: {lit}")
    assert not offenders, (
        "hardcoded contract values (import from contract.py instead): "
        + "; ".join(offenders)
    )


def test_no_pc_side_token_minting():
    """Tokens come from the phone bridge. No direct calls to Google endpoints."""
    patterns = [
        r"recaptcha/api\.js",
        r"recaptcha\.google\.com",
        r"www\.google\.com/recaptcha",
        r"play\.google\.com/.*integrity",
        r"firebaseremoteconfig",
        r"IntegrityManager",
    ]
    offenders = []
    for p in _iter_sources():
        text = p.read_text(encoding="utf-8", errors="replace")
        for pat in patterns:
            if re.search(pat, text, re.I):
                offenders.append(f"{p.relative_to(ROOT)} :: {pat}")
    assert not offenders, f"PC-side token minting attempt: {offenders}"


def test_api_layer_does_not_touch_frida_or_hashing():
    api = ROOT / "api"
    if not api.exists():
        pytest.skip("api/ not created yet")
    for p in api.rglob("*.py"):
        text = p.read_text(encoding="utf-8", errors="replace")
        assert "frida" not in text.lower(), f"{p}: api/ must not talk to frida"
        assert "action_hash" not in text, f"{p}: api/ must not compute hashes"


def test_bridge_layer_does_not_send_bookings():
    bridge = ROOT / "bridge"
    if not bridge.exists():
        pytest.skip("bridge/ not created yet")
    for p in bridge.rglob("*"):
        if not p.is_file() or p.suffix not in SCAN_SUFFIXES:
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        for banned in ("import requests", "import httpx", "booking/create"):
            assert banned not in text, f"{p}: bridge/ leaked transport logic ({banned})"


def test_token_cache_is_not_introduced():
    """No module may stash tokens in a module-level dict/list for reuse."""
    suspects = []
    for p in _iter_sources():
        if p.suffix != ".py":
            continue
        tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
        for node in tree.body:
            if isinstance(node, ast.Assign):
                name = " ".join(getattr(t, "id", "") for t in node.targets)
                if re.search(r"(token|bundle).*(cache|pool|store)", name, re.I):
                    suspects.append(f"{p.relative_to(ROOT)} :: {name}")
    assert not suspects, f"token caching introduced: {suspects}"
