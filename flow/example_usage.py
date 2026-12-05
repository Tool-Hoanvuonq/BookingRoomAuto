"""
Reference flow — this is the ONLY shape allowed for a booking attempt.

Pattern:  mint -> validate -> attach -> send  (in this order, every time)
Never:    cache tokens | mint after building the request | retry with the same token
"""

from __future__ import annotations

import contract as c
from api.client import ApiClient          # your HTTP layer
from bridge.phone import mint_now          # frozen interface


def create_booking(access_token: str, payload: dict) -> dict:
    # 1) build + structurally validate the payload first (fails fast, no token burned)
    payload = dict(payload)

    # 2) mint fresh tokens on the phone, immediately before sending
    bundle = mint_now()

    # 3) the reCAPTCHA token lives INSIDE the body, capital C
    payload[c.RECAPTCHA_BODY_FIELD] = bundle.recaptcha_token
    c.validate_payload(payload)

    # 4) headers carry the integrity token
    headers = c.build_headers(bundle, access_token)

    # 5) send once; a token is single-use
    client = ApiClient(base_url=client_base_url())
    resp = client.post(c.BOOKING_PATH, json=payload, headers=headers)

    if c.is_attestation_error(resp.status_code, resp.text):
        # attestation gate — tokens were bad, not the body. Do not blind-retry.
        raise RuntimeError(
            "1012: attestation failed (integrity/recaptcha). "
            "Check phone verdict before touching the payload."
        )
    return resp.json()


def client_base_url() -> str:
    """Base URL of the account that actually answers (product / stg / beta)."""
    import os

    base = os.environ.get("VP_BASE_URL")
    if not base:
        raise RuntimeError("VP_BASE_URL not set")
    return base
