# -*- coding: utf-8 -*-
"""
test_emulator_signal.py - Script test nhanh trên giả lập Android (LDPlayer / MuMu / BlueStacks / AVD):
- Liệt kê giả lập & các User slot đã cài MyVinpearl
- Tự tạo 4 User sạch + bật chế độ chia màn hình Freeform
- Bắn 1 lệnh tín hiệu mở đúng App & điền Login để test luồng ngay
"""

import argparse
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from core.emulator_controller import EmulatorSignalController


def main():
    ap = argparse.ArgumentParser(description="Test tín hiệu mở App & Login MyVinpearl trên giả lập Android")
    ap.add_argument("--serial", default="", help="Serial ADB (bỏ trống tự lấy máy đầu tiên)")
    ap.add_argument("--list", action="store_true", help="Liệt kê thiết bị & các User slot MyVinpearl")
    ap.add_argument("--setup", type=int, default=0, help="Tạo đủ N Android User sạch (vd: --setup 4) + bật Freeform")
    ap.add_argument("--apk", default="", help="Đường dẫn file APK gốc (nếu User 0 chưa cài MyVinpearl)")
    ap.add_argument("--fire", action="store_true", help="Bắn 1 lệnh mở App + điền Login trên slot chỉ định")
    ap.add_argument("--slot", type=int, default=1, help="Số thứ tự slot (1..5)")
    ap.add_argument("--split", action="store_true", help="Mở dạng cửa sổ nổi Freeform chia 4 góc")
    ap.add_argument("--email", default="toanprosimex@gmail.com", help="Email đăng nhập test")
    ap.add_argument("--password", default="Toan2026@@", help="Mật khẩu đăng nhập test")
    args = ap.parse_args()

    ctrl = EmulatorSignalController()
    devices = ctrl.list_devices()
    if not devices:
        print("[!] Không thấy giả lập nào qua ADB. Hãy mở giả lập (bật ADB Debugging) rồi chạy lại.")
        return 1

    serial = args.serial or devices[0]
    print(f"[+] Đang dùng giả lập: {serial} (ADB: {ctrl.adb})")

    if args.setup > 0:
        slots = ctrl.setup_multi_users(serial, count=args.setup, apk_path=args.apk or None)
        print("\n=== DANH SÁCH SLOT SAU KHI SETUP ===")
        for sl in slots:
            print(f"  Slot {sl.slot_index} | User {sl.user_id:>3} | {sl.user_name:<12} | MyVinpearl: {'OK' if sl.installed else 'CHƯA CÀI'}")
        return 0

    slots = ctrl.list_slots(serial)
    if args.list or not args.fire:
        print("\n=== DANH SÁCH USER SLOT HIỆN CÓ ===")
        for sl in slots:
            print(f"  Slot {sl.slot_index} | User {sl.user_id:>3} | {sl.user_name:<12} | MyVinpearl: {'OK' if sl.installed else 'CHƯA CÀI'}")
        if not args.fire:
            return 0

    target = next((s for s in slots if s.slot_index == args.slot), slots[0])
    print(f"\n[>>>] BẮN TÍN HIỆU → Slot {target.slot_index} (User {target.user_id}) | Freeform={args.split}")
    res = ctrl.dispatch_login_signal(
        serial=serial,
        user_id=target.user_id,
        email=args.email,
        password=args.password,
        use_freeform=args.split,
        slot_index=target.slot_index,
    )
    print(f"[RESULT] {res}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

