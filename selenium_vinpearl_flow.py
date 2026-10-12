import time
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

opts = Options()
# Let's run headless first with a good resolution
opts.add_argument('--headless=new')
opts.add_argument('--window-size=1920,1080')
opts.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')

driver = webdriver.Chrome(options=opts)
wait = WebDriverWait(driver, 15)

try:
    print("[1] Navigating to Vinpearl login...")
    driver.get('https://vinpearl.com/vi/login')
    time.sleep(3)

    # Fill username
    email_inp = wait.until(EC.presence_of_element_located((By.XPATH, "//input[@type='text']")))
    email_inp.clear()
    email_inp.send_keys("Yen64dhhp@yahoo.com.vn")
    print("[2] Entered email.")

    # Fill password
    pwd_inp = wait.until(EC.presence_of_element_located((By.XPATH, "//input[@type='password']")))
    pwd_inp.clear()
    pwd_inp.send_keys("Chiyen64@")
    print("[3] Entered password.")

    # Check terms checkbox if not checked
    checkboxes = driver.find_elements(By.XPATH, "//input[@type='checkbox']")
    for cb in checkboxes:
        if not cb.is_selected():
            try:
                driver.execute_script("arguments[0].click();", cb)
            except Exception:
                pass
    print("[4] Checked agreements.")

    # Click login button
    login_btn = driver.find_element(By.XPATH, "//button[contains(., 'ĐĂNG NHẬP') or contains(., 'Đăng nhập') or @type='submit']")
    driver.execute_script("arguments[0].click();", login_btn)
    print("[5] Clicked login button. Waiting for redirect...")

    time.sleep(5)
    print(f"[6] Current URL after login: {driver.current_url}")
    driver.save_screenshot("step1_after_login.png")

    # Let's inspect cookies and localStorage
    tokens = driver.execute_script("return {localStorage: Object.keys(localStorage), cookies: document.cookie};")
    print(f"[7] LocalStorage keys: {tokens.get('localStorage', [])[:10]}")

    # Check if there's any user profile or villa owner section
    time.sleep(2)
    driver.save_screenshot("step2_profile.png")
    print("[8] Done initial login step!")

except Exception as e:
    print(f"[ERROR] {e}")
    driver.save_screenshot("step_error.png")
finally:
    driver.quit()
