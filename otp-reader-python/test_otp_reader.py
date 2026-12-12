#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test otp_reader.py không cần hộp thư thật (IMAP giả)."""

import base64
import email.utils
import imaplib
import time
import unittest
from datetime import datetime, timedelta, timezone

import otp_reader
from otp_reader import MailOtpReader, extract_otp, extract_otp_candidates


# ---------------------------------------------------------------------------
# IMAP server giả
# ---------------------------------------------------------------------------

class FakeIMAP:
    """Đủ method mà otp_reader dùng: login/select/search/fetch/logout."""

    server: dict = {}
    password_ok: str = "abcdefghijklmnop"
    fail_auth: bool = False

    def __init__(self, host, port, ssl_context=None, timeout=None):
        self._folder = None

    def login(self, user, pwd):
        if self.fail_auth or pwd != self.password_ok:
            raise imaplib.IMAP4.error("[AUTHENTICATIONFAILED] Invalid credentials (Failure)")
        return "OK", [b"logged in"]

    def select(self, folder, readonly=False):
        self._folder = folder.strip('"')
        if self._folder not in self.server:
            return "NO", [b""]
        return "OK", [str(len(self.server[self._folder])).encode()]

    def search(self, charset, *criteria):
        msgs = self.server.get(self._folder, [])
        return "OK", [b" ".join(str(i + 1).encode() for i in range(len(msgs)))]

    def fetch(self, ids, what):
        wanted = [int(x) for x in ids.split(b",") if x.strip()]
        out = []
        msgs = self.server.get(self._folder, [])
        for n in wanted:
            raw = msgs[n - 1]
            head = b'%d (INTERNALDATE "%s" BODY[] {%d}' % (n, _imap_date(raw[0]).encode(), len(raw[1]))
            out.append((head, raw[1]))
            out.append(b")")
        return "OK", out

    def logout(self):
        return "BYE", [b""]


def _imap_date(ts):
    d = datetime.fromtimestamp(ts, tz=timezone.utc)
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    return f"{d.day:02d}-{months[d.month - 1]}-{d.year} {d.hour:02d}:{d.minute:02d}:{d.second:02d} +0000"


def make_mail(subject, body, ts, sender="MyVinpearl <no-reply@vinpearl.com>",
              html=False, enc="utf-8", transfer=None):
    """Trả (ts, raw_bytes)."""
    msg = f"From: {sender}\r\nTo: me@test.com\r\nSubject: {subject}\r\n"
    msg += "Message-ID: <" + str(abs(hash((subject, ts, body)))) + "@test>\r\n"
    msg += "Date: " + email.utils.formatdate(ts, usegmt=True) + "\r\n"
    msg += "MIME-Version: 1.0\r\n"
    ctype = "text/html" if html else "text/plain"
    if transfer == "base64":
        payload = base64.b64encode(body.encode(enc)).decode()
        msg += f'Content-Type: {ctype}; charset={enc}\r\nContent-Transfer-Encoding: base64\r\n\r\n{payload}'
    elif transfer == "qp":
        from quopri import encodestring
        payload = encodestring(body.encode(enc)).decode()
        msg += f'Content-Type: {ctype}; charset={enc}\r\nContent-Transfer-Encoding: quoted-printable\r\n\r\n{payload}'
    else:
        msg += f"Content-Type: {ctype}; charset={enc}\r\n\r\n{body}"
    return (ts, msg.encode("utf-8"))


OTP_BODY = ("Kính gửi Quý khách,\r\n"
            "Quý khách vui lòng nhập mã xác thực dưới đây vào ứng dụng MyVinpearl:\r\n"
            " 985454 \r\n"
            "Mã có hiệu lực trong 5 phút. Vui lòng không chia sẻ mã này.\r\n")


class TestExtract(unittest.TestCase):
    def test_split_spaces(self):
        self.assertEqual(extract_otp("Mã xác thực: 5 7 6 0 0 6"), "576006")

    def test_split_dots(self):
        self.assertEqual(extract_otp("Mã xác thực: 4.8.2.9.1.7"), "482917")

    def test_tab_split(self):
        self.assertEqual(extract_otp("Mã xác thực:\t5\t7\t6\t0\t0\t6"), "576006")

    def test_vinpearl_exact(self):
        self.assertEqual(extract_otp(OTP_BODY), "985454")

    def test_reject_year_and_long(self):
        self.assertEqual(extract_otp_candidates("Năm 2026 tháng 12"), [])
        self.assertEqual(extract_otp_candidates("Mã đơn 9988776655"), [])

    def test_reject_non_vinpearl_when_flagged(self):
        self.assertIsNone(extract_otp("Shopee OTP 445566", is_vinpearl=True))

    def test_html_body(self):
        html = "<div>Mã xác thực</div><div><b>7 7 1 2 3 4</b></div>"
        self.assertEqual(extract_otp(html), "771234")


class TestReader(unittest.TestCase):
    def setUp(self):
        self.now = time.time()
        FakeIMAP.fail_auth = False
        FakeIMAP.server = {"INBOX": [], "Bulk Mail": []}
        self._orig = imaplib.IMAP4_SSL
        imaplib.IMAP4_SSL = FakeIMAP  # type: ignore

    def tearDown(self):
        imaplib.IMAP4_SSL = self._orig  # type: ignore

    def reader(self, **kw):
        return MailOtpReader("me@test.com", "abcd efgh ijkl mnop",
                             state_path=None, **kw)

    def test_newest_wins(self):
        FakeIMAP.server["INBOX"] = [
            make_mail("Mã xác thực tài khoản", OTP_BODY.replace("985454", "111222"), self.now - 4 * 3600),
            make_mail("Mã xác thực tài khoản", OTP_BODY, self.now - 30),
        ]
        res = self.reader().fetch_latest()
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["otp"], "985454")
        self.assertLess(res["age_s"], 120)

    def test_age_too_old(self):
        FakeIMAP.server["INBOX"] = [
            make_mail("Mã xác thực tài khoản", OTP_BODY, self.now - 25 * 60),
        ]
        res = self.reader(max_age_min=10).fetch_latest()
        self.assertFalse(res["ok"])
        self.assertEqual(res["error"], "AGE_TOO_OLD")

    def test_no_mail(self):
        res = self.reader().fetch_latest()
        self.assertFalse(res["ok"])
        self.assertEqual(res["error"], "NO_MAIL")

    def test_since_ts_ignores_old_mail(self):
        FakeIMAP.server["INBOX"] = [
            make_mail("Mã xác thực tài khoản", OTP_BODY, self.now - 120),
        ]
        res = self.reader().fetch_latest(since_ts=self.now - 5)
        self.assertFalse(res["ok"])
        self.assertEqual(res["error"], "NO_MAIL")

    def test_since_ts_accepts_new_mail(self):
        FakeIMAP.server["INBOX"] = [
            make_mail("Mã xác thực tài khoản", OTP_BODY, self.now - 2),
        ]
        res = self.reader().fetch_latest(since_ts=self.now - 20)
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["otp"], "985454")

    def test_brand_filter_blocks_bank_otp(self):
        FakeIMAP.server["INBOX"] = [
            make_mail("Mã xác thực giao dịch", "Mã OTP của bạn là 556677",
                      self.now - 10, sender="Vietcombank <no-reply@vcb.com>"),
        ]
        res = self.reader().fetch_latest()
        self.assertFalse(res["ok"])
        self.assertEqual(res["error"], "NO_MAIL")

    def test_allow_unbranded_flag(self):
        FakeIMAP.server["INBOX"] = [
            make_mail("Mã xác thực giao dịch", "Mã OTP của bạn là 556677",
                      self.now - 10, sender="Bank <no-reply@vcb.com>"),
        ]
        res = self.reader(allow_unbranded=True).fetch_latest()
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["otp"], "556677")

    def test_yahoo_bulk_mail_folder(self):
        FakeIMAP.server = {"INBOX": [], "Bulk Mail": [
            make_mail("Mã xác thực tài khoản", OTP_BODY, self.now - 40),
        ]}
        r = MailOtpReader("me@yahoo.com", "abcdefghijklmnop", state_path=None)
        self.assertEqual(r.host, "imap.mail.yahoo.com")
        res = r.fetch_latest()
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["otp"], "985454")
        self.assertEqual(res["folder"], "Bulk Mail")

    def test_base64_and_html(self):
        FakeIMAP.server["INBOX"] = [
            make_mail("Mã xác thực tài khoản",
                      "<div>vui lòng nhập mã xác thực dưới đây vào ứng dụng MyVinpearl:</div>"
                      "<div>5&nbsp;7&nbsp;6&nbsp;0&nbsp;0&nbsp;6</div>",
                      self.now - 15, html=True, transfer="base64"),
        ]
        res = self.reader().fetch_latest()
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["otp"], "576006")

    def test_quoted_printable_vietnamese(self):
        FakeIMAP.server["INBOX"] = [
            make_mail("Xác thực tài khoản Vinpearl", OTP_BODY, self.now - 20, transfer="qp"),
        ]
        res = self.reader().fetch_latest()
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["otp"], "985454")

    def test_dedupe_same_mail_twice(self):
        FakeIMAP.server["INBOX"] = [
            make_mail("Mã xác thực tài khoản", OTP_BODY, self.now - 20),
        ]
        r = self.reader()
        first = r.fetch_latest()
        second = r.fetch_latest()
        self.assertTrue(first["ok"])
        self.assertFalse(second["ok"], second)

    def test_auth_failed(self):
        FakeIMAP.fail_auth = True
        res = self.reader().fetch_latest()
        self.assertFalse(res["ok"])
        self.assertEqual(res["error"], "AUTH_FAILED")

    def test_wait_for_new_mail_arrives_later(self):
        FakeIMAP.server["INBOX"] = []
        r = self.reader()

        # mail tới sau 0.5s
        import threading
        def later():
            time.sleep(0.5)
            FakeIMAP.server["INBOX"].append(
                make_mail("Mã xác thực tài khoản", OTP_BODY, time.time()))
        threading.Thread(target=later, daemon=True).start()

        res = r.wait_for_new(since_ts=time.time() - 1, timeout_s=6, interval_s=0.2)
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["otp"], "985454")

    def test_wait_timeout(self):
        res = self.reader().wait_for_new(timeout_s=1, interval_s=0.2)
        self.assertFalse(res["ok"])
        self.assertEqual(res["error"], "TIMEOUT")


class TestHostMap(unittest.TestCase):
    def test_hosts(self):
        self.assertEqual(MailOtpReader("a@gmail.com", "x").host, "imap.gmail.com")
        self.assertEqual(MailOtpReader("a@googlemail.com", "x").host, "imap.gmail.com")
        self.assertEqual(MailOtpReader("a@yahoo.com", "x").host, "imap.mail.yahoo.com")
        self.assertEqual(MailOtpReader("a@ymail.com", "x").host, "imap.mail.yahoo.com")
        self.assertEqual(MailOtpReader("a@outlook.com", "x").host, "outlook.office365.com")

    def test_password_spaces_stripped(self):
        r = MailOtpReader("a@gmail.com", "abcd efgh ijkl mnop")
        self.assertEqual(r.password, "abcdefghijklmnop")

    def test_yahoo_folders_include_bulk(self):
        r = MailOtpReader("a@yahoo.com", "x")
        self.assertIn("Bulk Mail", r.folders)


if __name__ == "__main__":
    unittest.main(verbosity=2)
