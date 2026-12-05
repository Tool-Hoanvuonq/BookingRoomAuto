# AGENTS.md — MyVinpearl booking tool (HARD RULES)

This file is the single source of truth for any AI coding agent (Antigravity, Cursor,
Copilot, Claude Code...) working in this repository. Read it fully before writing code.

If anything in this file conflicts with your own assumptions, this file wins.
If a task cannot be done without breaking a rule here, STOP and report — do not improvise.

---

## 0. What this project is

A PC-side tool that creates MyVinpearl bookings through the official API.

Two attestation tokens are REQUIRED by the backend and can ONLY be produced inside the
official Android app process (package `net.cloudhms.booking.vinpearl`, Play build,
unmodified, original signing cert):

1. Play Integrity token  -> header `X-Integrity-Token`
2. reCAPTCHA Enterprise token -> body field `CaptchaToken`

The phone is a **token provider only**. The PC builds the body and sends the HTTP request.

This is the architecture. It is final. Do not propose alternatives
(no "mint Integrity in our own app", no "solve reCAPTCHA on PC", no "mod APK + keybox").

---

## 1. FROZEN FILES — never edit, never reformat, never "improve"

| File | Rule |
|---|---|
| `contract.py` | FROZEN. Constants, hash algorithm, dataclasses, validation. |
| `CONTRACT.sha256` | FROZEN. Integrity hash of `contract.py`. |
| `tests/test_contract.py` | FROZEN. Guard tests. Never weaken a test to make code pass. |
| `bridge/frida_myvinpearl.js` | FROZEN. RPC surface: `config`, `mint_integrity`, `mint_recaptcha`, `both`, `reset_provider`. |
| `AGENTS.md` | FROZEN. If you think it is wrong, say so in your answer, do not edit it. |

**AI-EDITABLE zones:** `api/`, `flow/`, `cli/`, plus new tests that ADD coverage
(you may add tests, you may not delete or relax existing ones).

If you believe a frozen file must change, STOP and write:
`CONTRACT CHANGE REQUIRED: <file> / <reason>` — a human decides.

## 2. Non-negotiable technical facts

These come from reading the real APK smali (not guesses). Do not re-derive, do not
"simplify", do not replace with what seems more standard.

| Item | Value |
|---|---|
| Play Integrity mode | Standard API (`prepareIntegrityToken` + `provider.request`) |
| cloudProjectNumber | `644881130770` (from Firebase Remote Config, key `keys` field `CLOUD_PROJECT_NUMBER`) |
| integrity action | `"create_booking_" + currentTimeMillis()` |
| requestHash | `base64url_no_padding( sha256( action_utf8 ) )` — **NOT a hash of the request body** |
| integrity header | `X-Integrity-Token` (exact spelling, exact case) |
| booking endpoint | `POST mobile-vinpearl/booking/create` |
| payment endpoint | `POST mobile-vinpearl/payment/create` |
| reCAPTCHA action | `create_booking_btb` |
| reCAPTCHA site key | `6LfaQp4rAAAAAAdnqLOPQ5enDJZrAjuWUYQXop1T` |
| reCAPTCHA body field | `CaptchaToken` — capital C, capital T |

Rules that follow from the above:

- **R1** Hash is computed from the action string, not from JSON. Never serialize the
  body to compute it. Never sort keys "to match the app". Body serialization freedom
  is intentional.
- **R2** A token is single-use per booking attempt. Never cache, never reuse, never
  "warm up" a pool. Mint immediately before the POST. If > `TOKEN_TTL_SECONDS`
  elapsed between mint and send, mint again.
- **R3** Never mint tokens in this codebase. Tokens come only from the phone bridge.
  Any attempt to call Google endpoints directly from PC code is forbidden.
- **R4** If reCAPTCHA token is missing/empty -> abort the request client-side.
  The real app cancels the request in that case; do the same.
- **R5** Backend error `1012` / "Android version not support" means **attestation failed**.
  It does not mean the body is wrong, it is not a version check, and it is not a
  signal to retry with a different body shape. On 1012: re-check both tokens first.
- **R6** No parallel booking floods. Integrity quota is billed to Vinpearl's cloud
  project; bursts return 429 that looks identical to 1012. Sequential by default.
- **R7** Never log full tokens to stdout/files. Log length + first 12 chars only.
- **R8** Credentials (email/password/access token) come from env vars or a local
  config file that is gitignored. Never hardcode them, never commit them.

## 3. Layering (dependency direction is one-way)

```
contract.py        <- frozen, imported by everything
bridge/phone.py    <- talks to frida RPC only. Returns contract.TokenBundle.
                     Knows NOTHING about HTTP, JSON payloads, or bookings.
api/client.py      <- HTTP only. Takes a TokenBundle + payload. Knows NOTHING about
                     how tokens were obtained.
flow/booking.py    <- orchestration: search -> build payload -> mint -> send.
cli/main.py        <- argument parsing, human output.
```

Violations to reject on sight:
- `bridge/` importing `requests` / `httpx` / dealing with booking payloads
- `api/` importing `frida` / `contract.integrity_action` / computing hashes
- `flow/` re-implementing hashing or header construction instead of calling `contract`
- any module other than `contract.py` doing `import hashlib` / `import base64`

## 4. Definition of done (enforced)

Before you claim a task is finished you MUST:

1. Run `python -m pytest -q` and paste the real result.
2. Ensure `tests/test_contract.py` passes **without modification**.
3. Report exactly which files you created/modified.
4. State what you did NOT verify (no phone attached, no live API call, etc.).

Never say "done", "works", "tested" if you did not run the tests.
If you cannot run them, say `NOT VERIFIED` and explain why.

## 5. Anti-drift protocol

- One task = one small change. Do not refactor unrelated files "while you are here".
- Do not add dependencies without stating why in the answer.
- Do not rename public functions in frozen files' consumers without being asked.
- Do not silently change error handling: 1012 must stay surfaced to the caller.
- If you are unsure about a value, read `contract.py`. Do not invent it.
- Never rewrite `contract.py` "to match the implementation". The implementation
  matches the contract, always.

---

## 6. Ghi chú cho người dùng (tiếng Việt)

- `contract.py`, `CONTRACT.sha256`, `tests/test_contract.py`, `bridge/frida_myvinpearl.js`,
  và chính file này là **đóng băng** — không cho AI sửa. Muốn đổi thì phải đổi tay + cập nhật hash.
- Mỗi lần giao việc cho Antigravity, mở đầu bằng câu trong `PROMPT_antigravity.txt`.
- Nó code xong: xem diff có chạm file đóng băng không, rồi chạy `python -m pytest -q`.
- Test đỏ thì bắt nó sửa code, **không được sửa test**.
