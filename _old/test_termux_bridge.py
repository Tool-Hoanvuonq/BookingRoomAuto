"""
Script test bắn request từ PC sang Termux (Redfinger) qua Cầu nối Bridge Server.
Dùng để kiểm tra:
1. Trạng thái Bridge Server trên PC (127.0.0.1:8765)
2. Đường hầm Cloudflare Tunnel công khai
3. Bắn lệnh thử nghiệm (tap, wake up, login) sang Termux và đo tốc độ phản hồi (ms)
"""

import sys
import time
import requests

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

LOCAL_BRIDGE = "http://127.0.0.1:8765"
PUBLIC_TUNNEL = "https://gotta-justify-economic-experimental.trycloudflare.com"

def check_bridge_health():
    print("=" * 65)
    print("  [1] KIỂM TRA TRẠNG THÁI HỆ THỐNG CẦU NỐI (PING & HEALTH CHECK)")
    print("=" * 65)
    
    # 1. Kiểm tra Local Bridge trên PC
    print("[*] Đang kiểm tra Bridge Server cục bộ (127.0.0.1:8765)...")
    try:
        t0 = time.time()
        r = requests.get(f"{LOCAL_BRIDGE}/", timeout=3)
        dt = (time.time() - t0) * 1000
        if r.status_code == 200:
            print(f"    [OK] Bridge Server PC: HOẠT ĐỘNG TỐT ({dt:.1f} ms) -> {r.json()}")
        else:
            print(f"    [ERR] Bridge Server PC trả mã {r.status_code}")
    except Exception as e:
        print(f"    [FAILED] Không kết nối được Bridge Server PC: {e}")
        print("    -> Bạn cần chạy: python bridge_server.py")
        return False

    # 2. Kiểm tra Cloudflare Tunnel
    print("\n[*] Đang kiểm tra Cloudflare Tunnel sang Termux...")
    try:
        t0 = time.time()
        r = requests.get(f"{PUBLIC_TUNNEL}/", timeout=5)
        dt = (time.time() - t0) * 1000
        if r.status_code == 200:
            print(f"    [OK] Cloudflare Tunnel: HOẠT ĐỘNG TỐT ({dt:.1f} ms)")
        else:
            print(f"    [ERR] Cloudflare Tunnel trả mã {r.status_code}")
    except Exception as e:
        print(f"    [FAILED] Không truy cập được Cloudflare Tunnel: {e}")

    return True

def send_test_tap(x=360, y=1200, label="Nút Ký Duyệt"):
    print("\n" + "=" * 65)
    print(f"  [2] BẮN REQUEST TEST SANG TERMUX: {label} (x={x}, y={y})")
    print("=" * 65)
    
    url = f"{LOCAL_BRIDGE}/trigger_sign?x={x}&y={y}&wait=1"
    print(f"[*] Đang gửi request sang Bridge: GET {url}")
    print("[*] Đang chờ Termux trên Redfinger bốc lệnh và báo cáo thực thi...")
    t_start = time.time()
    try:
        res = requests.get(url, timeout=12)
        if res.status_code == 200:
            data = res.json()
            ms = data.get("duration_ms", round((time.time() - t_start) * 1000, 1))
            print(f"    [THANH CÔNG] Termux đã bấm xong tại ({x}, {y})!")
            print(f"    -> Tốc độ phản hồi Round-trip: {ms} ms")
            print(f"    -> Chi tiết phản hồi từ Termux: {data.get('result')}")
            print(f"    -> Hãy nhìn màn hình Redfinger: Tọa độ ({x}, {y}) đã được kích hoạt!")
        else:
            print(f"    [ERR] Lỗi gửi lệnh: HTTP {res.status_code} | {res.text}")
    except Exception as e:
        print(f"    [FAILED] Lỗi gửi request: {e}")

def main():
    print("""
=================================================================
    VINPEARL TERMUX BRIDGE TESTER - KIỂM TRA ĐƯỜNG TRUYỀN
=================================================================
    """)
    ok = check_bridge_health()
    if not ok:
        return

    # Nếu có tham số từ dòng lệnh
    if len(sys.argv) >= 3:
        x = int(sys.argv[1])
        y = int(sys.argv[2])
        send_test_tap(x, y, "Tọa độ tùy chỉnh")
        return

    print("\nChọn chức năng test:")
    print("  1. Test bắn lệnh Chạm Ký Duyệt mặc định (x=360, y=1200)")
    print("  2. Test bắn lệnh Chạm góc trên đăng nhập (x=250, y=120)")
    print("  3. Test bắn lệnh Chạm giữa màn hình (x=360, y=600)")
    print("  4. Nhập tọa độ x, y bất kỳ")
    print("  5. Bắn 1 phát test ngay lập tức (Default)")
    
    # Tự động test mặc định nếu không tương tác
    choice = input("\nNhập lựa chọn (1-5, bấm Enter để chọn 1): ").strip()
    if not choice or choice == "1" or choice == "5":
        send_test_tap(360, 1200, "Nút Ký Duyệt Vinpearl")
    elif choice == "2":
        send_test_tap(250, 120, "Khu vực Đăng nhập VinClub")
    elif choice == "3":
        send_test_tap(360, 600, "Tâm màn hình Redfinger")
    elif choice == "4":
        try:
            x = int(input("Nhập tọa độ X (0 - 720): ").strip())
            y = int(input("Nhập tọa độ Y (0 - 1280): ").strip())
            send_test_tap(x, y, f"Tọa độ ({x}, {y})")
        except ValueError:
            print("[!] Tọa độ phải là số nguyên!")
    else:
        send_test_tap(360, 1200, "Nút Ký Duyệt")

if __name__ == "__main__":
    main()
