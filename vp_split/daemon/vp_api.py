# -*- coding: utf-8 -*-
"""Phần API đặt phòng Vinpearl — thuần HTTP, không dính token/thiết bị."""

import base64
import hashlib
import json
import os
import random
import time
import uuid

try:
    from curl_cffi import requests as http
    _IMPERSONATE = True
except ImportError:
    import requests as http
    _IMPERSONATE = False


IDENTITY_BASE = "https://booking-identity-api.vinpearl.com"
API_BASES = [
    "https://premium-api.product.cloudhms.io",
    "https://api.product.cloudhms.io",
    "https://api.stg.cloudhms.io",
]
DISTRIBUTION_CHANNEL = "402e1fd7-8d21-4383-9e85-6a18a2aa8844"

BASE_HEADERS = {
    "User-Agent": "VinHMS/vinpearl_experience_android-6.2.3 "
                  "(Build 2011261969; Android 15; SM-S928U1)",
    "X-App-Platform": "android",
    "X-App-Version": "6.2.3",
    "X-Distribution-Channel": DISTRIBUTION_CHANNEL,
    "X-Device-Model": "SM-S928U1",
    "X-OS-Version": "15",
    "Accept-Language": "vi-VN,vi;q=0.9",
    "Accept": "application/json",
    "Content-Type": "application/json; charset=UTF-8",
}


class ApiError(RuntimeError):
    pass


def log(*a):
    print(*a, flush=True)


# ----------------------------------------------------------------------
# HTTP
# ----------------------------------------------------------------------
class Api(object):
    def __init__(self, out_dir):
        self.s = http.Session(impersonate="chrome124") if _IMPERSONATE else http.Session()
        self.base = None
        self.access_token = None
        self.vin3s_token = None
        self.out_dir = out_dir

    def _req(self, method, url, **kw):
        kw.setdefault("timeout", 30)
        kw.setdefault("headers", dict(BASE_HEADERS))
        return self.s.request(method, url, **kw)

    def probe_base(self):
        for b in API_BASES:
            try:
                r = self._req("GET", b + "/mobile-vinpearl/villa-owner")
                txt = (r.text or "")[:200]
                if "cloudflare" in txt.lower() or "Attention Required" in txt:
                    continue
                self.base = b
                return b
            except Exception:
                continue
        raise ApiError("không host API nào vào được (mạng/IP bị chặn)")

    def auth_headers(self):
        h = dict(BASE_HEADERS)
        h["Authorization"] = "Bearer " + (self.access_token or "").strip().replace("Bearer ", "")
        if self.vin3s_token:
            v = self.vin3s_token.strip()
            if "bearer " in v.lower():
                v = v.split("bearer ")[-1].strip()
            h["Vin3S-Authorization"] = "https://vin3s.au.auth0.com/api/v2 bearer " + v
        return h

    def get(self, path):
        return self._req("GET", self.base + path, headers=self.auth_headers())

    def post(self, path, body, extra_headers=None):
        h = self.auth_headers()
        if extra_headers:
            h.update(extra_headers)
        return self._req("POST", self.base + path, headers=h,
                         data=json.dumps(body, ensure_ascii=False).encode("utf-8"))

    def dump(self, name, obj):
        try:
            os.makedirs(self.out_dir, exist_ok=True)
            p = os.path.join(self.out_dir, name)
            with open(p, "w", encoding="utf-8") as f:
                json.dump(obj, f, ensure_ascii=False, indent=2)
            return p
        except Exception:
            return None


# ----------------------------------------------------------------------
# login
# ----------------------------------------------------------------------
def login(api, email, password):
    body = {
        "channel": 3,
        "username": email,
        "password": password,
        "deviceId": uuid.uuid4().hex + uuid.uuid4().hex,
        "gdpr_optin": True,
        "organization_code": "vinpearl",
        "appPlatform": "android",
        "appVersion": "6.2.3",
    }
    r = api._req("POST", IDENTITY_BASE + "/api/frontend/externallogin/login", json=body)
    if r.status_code == 403 and "cloudflare" in (r.text or "").lower():
        raise ApiError(
            "host login bị Cloudflare chặn IP hiện tại. Dùng 4G/mạng nhà, "
            "hoặc nạp token tay vào daemon (xem /v1/session).")
    if r.status_code != 200:
        raise ApiError("login fail HTTP %s: %s" % (r.status_code, (r.text or "")[:400]))
    d = r.json().get("data") or r.json()
    api.access_token = d.get("accessToken") or d.get("access_token")
    api.vin3s_token = d.get("vin3sToken") or d.get("vin3s_token") or api.access_token
    if not api.access_token:
        raise ApiError("không thấy accessToken trong response login")
    return api


# ----------------------------------------------------------------------
# duyệt JSON
# ----------------------------------------------------------------------
def walk(o, path=""):
    yield path, o
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, "%s.%s" % (path, k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, "%s[%d]" % (path, i))


def find_dicts_with(o, keys, limit=None):
    out = []
    for _, v in walk(o):
        if isinstance(v, dict) and all(k in v for k in keys):
            out.append(v)
            if limit and len(out) >= limit:
                break
    return out


def find_value(o, keys):
    for _, v in walk(o):
        if isinstance(v, dict):
            for k in keys:
                if k in v and isinstance(v[k], (str, int)) and v[k] not in ("", None):
                    return v[k], k
    return None, None


def pick_villa_owner(owner_json, year):
    out = []
    for _, v in walk(owner_json):
        if not isinstance(v, dict):
            continue
        y = v.get("validYear") or v.get("year")
        try:
            if y is not None and int(y) == int(year):
                out.append(v)
        except Exception:
            continue
    return out


def pick_property(owner_json, code):
    for _, v in walk(owner_json):
        if not isinstance(v, dict):
            continue
        for k in ("propertyCode", "code", "shortNameCode", "propertyShortName"):
            if str(v.get(k, "")).upper() == str(code).upper():
                return v
    return None


# ----------------------------------------------------------------------
# recon / search / body
# ----------------------------------------------------------------------
def recon(api, cfg, from_capture=None):
    r = api.get("/mobile-vinpearl/villa-owner")
    if r.status_code != 200:
        raise ApiError("villa-owner HTTP %s: %s" % (r.status_code, (r.text or "")[:400]))
    owner = r.json()
    api.dump("01_villa-owner.json", owner)

    ctx = {"email": cfg["email"]}

    uid, _ = find_value(owner, ["userId", "userID"])
    if uid:
        ctx["userId"] = uid

    vs = pick_villa_owner(owner, cfg["year"])
    if vs:
        v0 = vs[0]
        for kk in ("id", "villaOwnerId", "villaOwnerID"):
            if v0.get(kk):
                ctx["villaOwnerId"] = v0[kk]
                break
        ctx["annualPoint"] = v0.get("annualPoint")
        ctx["usedPoint"] = v0.get("usedPoint")
        if isinstance(ctx["annualPoint"], (int, float)) and isinstance(ctx["usedPoint"], (int, float)):
            ctx["pointLeft"] = ctx["annualPoint"] - ctx["usedPoint"]

    prop = pick_property(owner, cfg["property_code"])
    if prop:
        for kk in ("propertyId", "id", "propertyID"):
            if prop.get(kk):
                ctx["propertyId"] = prop[kk]
                break

    if not ctx.get("propertyId") and from_capture:
        ctx["propertyId"] = from_capture.get("propertyId")
        ctx["villaOwnerId"] = ctx.get("villaOwnerId") or from_capture.get("villaOwnerId")

    if ctx.get("propertyId"):
        r = api.get("/mobile-vinpearl/villa-owner/property/%s/allotments" % ctx["propertyId"])
        if r.status_code == 200:
            api.dump("02_allotments.json", r.json())
            ctx["allotments"] = r.json()

    ctx.update({k: cfg.get(k) for k in
                ("property_code", "arrival", "departure", "point", "stay_night", "adult", "child", "rooms")})
    return ctx


def search_rooms(api, ctx, cfg):
    arr = cfg["arrival"] + "T00:00:00Z"
    dep = cfg["departure"] + "T00:00:00Z"
    variants = [
        {"propertyId": ctx["propertyId"], "arrivalDate": arr, "departureDate": dep,
         "numberOfAdult": cfg["adult"], "numberOfChild": cfg["child"],
         "numberOfRoom": cfg["rooms"], "language": "vi"},
        {"propertyId": ctx["propertyId"], "arrivalDate": arr, "departureDate": dep,
         "pageIndex": 1, "pageSize": 50, "numberOfAdult": cfg["adult"],
         "numberOfChild": cfg["child"], "numberOfRoom": cfg["rooms"]},
    ]
    for body in variants:
        r = api.post("/mobile-vinpearl/booking/get-multiple-room-availability-with-paging-new", body)
        if r.status_code == 200:
            j = r.json()
            api.dump("03_search.json", j)
            rates = find_dicts_with(j, ["allotmentId", "ratePlanCode", "roomTypeCode"])
            if rates:
                return j, rates
    return None, []


def build_body(cfg, ctx, rate, signature=None):
    g = cfg["guest"]
    arr = cfg["arrival"] + "T00:00:00Z"
    dep = cfg["departure"] + "T00:00:00Z"
    rate_body = {
        "allotmentId": rate.get("allotmentId"),
        "ratePlanCode": rate.get("ratePlanCode"),
        "ratePlanRefID": rate.get("ratePlanRefID") or rate.get("ratePlanId"),
        "roomTypeCode": rate.get("roomTypeCode"),
        "roomTypeName": rate.get("roomTypeName"),
        "roomTypeRefID": rate.get("roomTypeRefID") or rate.get("roomTypeId"),
        "stayDate": rate.get("stayDate") or arr,
    }
    profile = {
        "dbId": "",
        "email": g["email"],
        "firstName": g["first_name"],
        "gender": "other",
        "identityID": "00000000-0000-0000-0000-000000000000",
        "lastName": g["last_name"],
        "nationality": g["nationality"],
        "phoneNumber": g["phone"],
        "profileRefID": "00000000-0000-0000-0000-000000000000",
        "referenceIds": [
            {"name": "phone", "value": g["phone_short"]},
            {"name": "phoneCode", "value": g["phone_code"]},
        ],
    }
    booker = dict(profile); booker["profileType"] = "Booker"
    guest = dict(profile); guest["profileType"] = "Guest"

    return {
        "arrivalDate": arr,
        "departureDate": dep,
        "benefitTypeString": "None",
        "distributionChannel": DISTRIBUTION_CHANNEL,
        "propertyCode": cfg["property_code"],
        "propertyId": ctx["propertyId"],
        "reservations": [{
            "benefitTypeString": "None",
            "isPackagesSpecified": False,
            "isProfilesSpecified": True,
            "isRoomRatesSpecified": True,
            "isSpecialRequestSpecified": True,
            "profiles": [booker, guest],
            "roomOccupancy": {
                "numberOfAdult": cfg["adult"],
                "numberOfChild": cfg["child"],
                "numberOfInfant": cfg["infant"],
            },
            "roomRates": [rate_body],
            "specialRequests": [{"requestContent": " ", "requestType": "BookerInstruction"}],
        }],
        "specialRequests": [],
        "villaInfo": {
            "point": cfg["point"],
            "stayNight": cfg["stay_night"],
            "userEmail": cfg["email"],
            "userId": ctx.get("userId"),
            "villaOwnerId": ctx.get("villaOwnerId"),
        },
        "signature": signature or {},
        "CaptchaToken": "",
    }


def pick_signature(search_json):
    for _, v in walk(search_json):
        if isinstance(v, dict) and ("keysign" in v or "signature" in v):
            return {k: v[k] for k in v if k in ("keysign", "signature", "nonce", "timestamp")}
    return {}


# ----------------------------------------------------------------------
# hash của chuỗi action (dùng cho requestHash)
# ----------------------------------------------------------------------
def make_action(prefix, now_ms=None):
    if now_ms is None:
        now_ms = int(time.time() * 1000)
    return "%s%d" % (prefix, now_ms)


def make_hash(action):
    d = hashlib.sha256(action.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(d).decode("ascii").rstrip("=")
