import sys
import time
from smart_phone_driver import phone_driver

sys.stdout.reconfigure(encoding='utf-8')

print("[*] Đang xóa sạch ô mật khẩu và nhập lại đúng 'Chiyen64@'...")
phone_driver.click_element(res_id='password_tiet', desc='Ô mật khẩu')
time.sleep(0.5)

# Bấm End rồi xóa 50 lần backspace
backspaces = " ".join(["67"] * 50)
phone_driver.exec_shell(f"input keyevent 123 {backspaces}")
time.sleep(1)

# Nhập mật khẩu đúng: Chiyen64@
phone_driver.exec_shell("input text Chiyen64\\@")
time.sleep(1)

# Kiểm tra lại nội dung
root = phone_driver.dump_hierarchy()
pwd_val = ""
for n in root.iter('node'):
    if 'password_tiet' in n.attrib.get('resource-id', ''):
        pwd_val = n.attrib.get('text', '')
print(f"[*] Mật khẩu sau khi sửa: {repr(pwd_val)}")

# Bấm Đăng nhập ngay
print("[*] Bấm nút 'Đăng nhập ngay'...")
phone_driver.click_element(res_id='btnLogin', desc='Nút Đăng nhập')
time.sleep(4)

texts = phone_driver.get_all_screen_texts()
print("[*] Giao diện sau khi đăng nhập:", texts[:6])
