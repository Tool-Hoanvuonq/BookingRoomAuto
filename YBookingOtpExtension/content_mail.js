// YBooking OTP Reader - Content Script for Gmail & Yahoo Mail
// Tự nhận diện email đang đăng nhập, quét email OTP MyVinpearl 6.2.4 mới nhất và trả mã 6 số về background.js

(function () {
  const IS_GMAIL = location.hostname.includes("mail.google.com");
  const IS_YAHOO = location.hostname.includes("yahoo.com");
  const VINPEARL_KEYS = [
    "vinpearl",
    "cloudhms",
    "myvinpearl",
    "xác thực",
    "xac thuc",
    "mã xác thực",
    "ma xac thuc",
    "otp",
    "đặt phòng",
    "dat phong",
  ];

  const seenOtpCodes = new Set();
  let watchTimer = null;
  let activeRequestId = null;

  function showToast(text, tone = "info") {
    let el = document.getElementById("ybooking-otp-toast");
    if (!el) {
      el = document.createElement("div");
      el.id = "ybooking-otp-toast";
      el.style.cssText = [
        "position:fixed",
        "right:18px",
        "bottom:18px",
        "z-index:2147483647",
        "padding:10px 14px",
        "border-radius:10px",
        "font-family:Segoe UI,Arial,sans-serif",
        "font-size:13px",
        "font-weight:600",
        "color:#F8FAFC",
        "box-shadow:0 8px 24px rgba(0,0,0,0.35)",
        "border:1px solid rgba(148,163,184,0.3)",
        "max-width:340px",
        "transition:opacity .25s ease",
      ].join(";");
      document.body.appendChild(el);
    }
    const bgMap = {
      info: "rgba(15, 23, 42, 0.94)",
      success: "rgba(6, 78, 59, 0.96)",
      warn: "rgba(120, 53, 15, 0.96)",
      error: "rgba(127, 29, 29, 0.96)",
    };
    el.style.background = bgMap[tone] || bgMap.info;
    el.style.opacity = "1";
    el.textContent = text;
    clearTimeout(el._hideTimer);
    if (tone === "success" || tone === "warn" || tone === "error") {
      el._hideTimer = setTimeout(() => {
        el.style.opacity = "0";
      }, 6500);
    }
  }

  function detectLoggedInEmail() {
    const emailRe = /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/;
    // 1. Tiêu đề tab Gmail thường có dạng "Hộp thư đến - abc@gmail.com - Gmail"
    const mTitle = (document.title || "").match(emailRe);
    if (mTitle) return mTitle[0].toLowerCase();

    // 2. Nút tài khoản Google / Yahoo có aria-label chứa email
    const selectors = IS_GMAIL
      ? ['a[aria-label*="@"]', 'div[aria-label*="@"]', 'button[aria-label*="@"]']
      : ['button[aria-label*="@"]', '[data-test-id="account-menu-button"]', 'a[aria-label*="@"]'];
    for (const sel of selectors) {
      const nodes = document.querySelectorAll(sel);
      for (const n of nodes) {
        const raw = `${n.getAttribute("aria-label") || ""} ${n.textContent || ""}`;
        const m = raw.match(emailRe);
        if (m) return m[0].toLowerCase();
      }
    }
    return "";
  }

  function registerEmailNow() {
    const email = detectLoggedInEmail();
    if (email) {
      try {
        chrome.runtime.sendMessage({ type: "REGISTER_TAB_EMAIL", email });
      } catch (_) {}
    }
    return email;
  }

  function isVinpearlText(text) {
    const low = String(text || "").toLowerCase();
    return VINPEARL_KEYS.some((k) => low.includes(k));
  }

  function extractOtpCode(rawText, skipSeen = true) {
    const cleaned = String(rawText || "").replace(/#[0-9a-fA-F]{6}\b/g, " ");
    const nearPatterns = [
      /(?:mã\s*xác\s*thực|ma\s*xac\s*thuc|mã\s*otp|ma\s*otp|verification\s*code|otp\s*code|otp)\D{0,45}(?<!\d)(\d{6})(?!\d)/i,
      /(?<!\d)(\d{6})(?!\d)\D{0,35}(?:hiệu\s*lực|hieu\s*luc|valid\s*for|phút|phut|minutes)/i,
    ];
    for (const pat of nearPatterns) {
      const m = cleaned.match(pat);
      if (m && m[1]) {
        if (!skipSeen || !seenOtpCodes.has(m[1])) return m[1];
      }
    }
    const all = cleaned.match(/(?<!\d)(\d{6})(?!\d)/g) || [];
    for (const code of all) {
      if (code.startsWith("0000") || code === "123456") continue;
      if (!skipSeen || !seenOtpCodes.has(code)) return code;
    }
    return null;
  }

  function readOpenEmailBody() {
    if (IS_GMAIL) {
      const bodies = Array.from(document.querySelectorAll(".a3s, .ii.gt"));
      if (bodies.length > 0) {
        // Lấy tin nhắn mới nhất trong thread
        return bodies[bodies.length - 1].innerText || "";
      }
    }
    if (IS_YAHOO) {
      const bodies = Array.from(
        document.querySelectorAll('[data-test-id="message-view-body-content"], .msg-body')
      );
      if (bodies.length > 0) {
        return bodies[bodies.length - 1].innerText || "";
      }
    }
    return "";
  }

  function findVinpearlRows() {
    let rows = [];
    if (IS_GMAIL) {
      rows = Array.from(document.querySelectorAll("tr.zA")).slice(0, 15);
    } else if (IS_YAHOO) {
      rows = Array.from(
        document.querySelectorAll('[data-test-id="message-list-item"], li[data-test-id*="message"]')
      ).slice(0, 15);
    }
    return rows.filter((r) => isVinpearlText(r.innerText || r.textContent || ""));
  }

  function clickRefreshButton() {
    if (IS_GMAIL) {
      const btn =
        document.querySelector('[aria-label="Làm mới"]') ||
        document.querySelector('[aria-label="Refresh"]') ||
        document.querySelector('[data-tooltip="Làm mới"]') ||
        document.querySelector('[data-tooltip="Refresh"]');
      if (btn) btn.click();
    } else if (IS_YAHOO) {
      const btn =
        document.querySelector('[data-test-id="check-mail-button"]') ||
        document.querySelector('button[title*="Refresh"], button[aria-label*="Refresh"]');
      if (btn) btn.click();
    }
  }

  function scanOnceForOtp(skipSeen = true, allowOpenRow = true) {
    // 1. Kiểm tra thân thư đang mở trước
    const openBody = readOpenEmailBody();
    if (openBody && isVinpearlText(openBody)) {
      const code = extractOtpCode(openBody, skipSeen);
      if (code) return { code, source: "open_body" };
    }

    // 2. Quét danh sách thư mới nhất
    const rows = findVinpearlRows();
    if (rows.length > 0) {
      // Thử đọc trực tiếp từ snippet của dòng mới nhất (không cần click nếu đã hiện đủ 6 số)
      const topRow = rows[0];
      const snippetCode = extractOtpCode(topRow.innerText || "", skipSeen);
      if (snippetCode) return { code: snippetCode, source: "inbox_snippet" };

      // Nếu snippet bị cắt -> mở thư mới nhất ra đọc body ở nhịp sau
      if (allowOpenRow && !topRow.dataset.ybookingOpened) {
        topRow.dataset.ybookingOpened = "1";
        topRow.click();
      }
    }
    return null;
  }

  function stopWatch() {
    if (watchTimer) {
      clearInterval(watchTimer);
      watchTimer = null;
    }
    activeRequestId = null;
  }

  function startOtpWatch(req) {
    stopWatch();
    activeRequestId = req.requestId;
    const deadline = Date.now() + (req.timeoutMs || 90000);
    let ticks = 0;

    // Đánh dấu mã OTP cũ đang hiện sẵn trên màn (nếu có) để chỉ lấy mã mới khi mail mới tới
    const preHit = scanOnceForOtp(false, false);
    if (preHit && preHit.code) {
      // Chỉ bỏ qua nếu là thư đã đọc từ trước; nếu vừa về trong phiên thì vẫn bắt khi user mở mới
      // Không chặn ở lần đầu nếu là thư chưa đọc (zE trên Gmail)
      const unreadVinpearl = IS_GMAIL
        ? Array.from(document.querySelectorAll("tr.zA.zE")).some((r) => isVinpearlText(r.innerText))
        : false;
      if (!unreadVinpearl) {
        seenOtpCodes.add(preHit.code);
      }
    }

    showToast(`📩 YBooking: Đang chờ OTP 6 số cho máy ${req.deviceId}...`, "info");

    watchTimer = setInterval(() => {
      ticks++;
      if (Date.now() > deadline) {
        const rid = activeRequestId;
        stopWatch();
        showToast(`⚠ YBooking: Hết 90s chưa thấy email OTP cho ${req.deviceId}.`, "warn");
        chrome.runtime.sendMessage({ type: "OTP_TIMEOUT", requestId: rid, deviceId: req.deviceId });
        return;
      }

      const hit = scanOnceForOtp(true, true);
      if (hit && hit.code) {
        const rid = activeRequestId;
        seenOtpCodes.add(hit.code);
        stopWatch();
        showToast(`🔑 YBooking: Đã đọc OTP (${hit.code}) → đang bắn xuống ${req.deviceId}...`, "success");
        chrome.runtime.sendMessage(
          {
            type: "OTP_FOUND",
            requestId: rid,
            deviceId: req.deviceId,
            otpCode: hit.code,
            source: hit.source,
          },
          (resp) => {
            if (resp && resp.ok) {
              showToast(`✅ YBooking: Đã bắn OTP xuống ${req.deviceId} thành công!`, "success");
            } else {
              showToast(`✖ YBooking: Lỗi gửi OTP lên Server cho ${req.deviceId}.`, "error");
            }
          }
        );
        return;
      }

      // Bấm Refresh mỗi 4 giây để kéo thư mới tức thì
      if (ticks % 4 === 0) {
        clickRefreshButton();
      }
    }, 1000);
  }

  chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
    if (!msg || !msg.type) return;
    if (msg.type === "GET_LOGGED_EMAIL") {
      sendResponse({ email: registerEmailNow() });
      return;
    }
    if (msg.type === "START_OTP_WATCH") {
      startOtpWatch(msg);
      sendResponse({ ok: true });
      return;
    }
    if (msg.type === "TEST_SCAN_ONCE") {
      const email = registerEmailNow();
      const hit = scanOnceForOtp(false, false);
      sendResponse({
        ok: true,
        email: email || "(chưa nhận diện được email)",
        otp: hit ? hit.code : "",
        source: hit ? hit.source : "",
        rowsFound: findVinpearlRows().length,
      });
      return;
    }
  });

  // Đăng ký email ngay khi load trang + nhắc lại sau 3s khi Gmail/Yahoo render xong
  registerEmailNow();
  setTimeout(registerEmailNow, 3000);
  setTimeout(registerEmailNow, 8000);
})();

