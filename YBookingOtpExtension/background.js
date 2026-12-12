// YBooking OTP Reader - Background Service Worker (Manifest V3)
// Poll Server Bridge -> khớp đúng tab Gmail/Yahoo theo tài khoản -> lấy OTP 6 số -> POST /submit_otp

const DEFAULT_SERVER = "https://server-my-vinpearl.vercel.app";
const ALARM_NAME = "ybooking_otp_poll";

// Cache trạng thái trong bộ nhớ SW (kèm backup chrome.storage.local vì MV3 SW có thể sleep)
let activeJobs = new Map(); // request_id -> { device_id, startedAt }
let tabEmails = new Map();  // tabId -> email lowercase

function normalizeEmail(e) {
  return String(e || "").trim().toLowerCase();
}

/**
 * Khớp email thật (vd: toanprosimex@yahoo.com) với email bị che từ MyVinpearl (vd: t***********ex@yahoo.com).
 */
function matchesMaskedEmail(realEmail, maskedEmail) {
  const real = normalizeEmail(realEmail);
  const masked = normalizeEmail(maskedEmail);
  if (!real || !masked) return false;
  if (real === masked) return true;
  if (!masked.includes("*")) return false;
  const [mLocal, mDom] = masked.split("@");
  const [rLocal, rDom] = real.split("@");
  if (!mDom || !rDom || mDom !== rDom) return false;
  const escaped = mLocal.replace(/[.+?^${}()|[\]\\]/g, "\\$&").replace(/\*+/g, ".*");
  return new RegExp(`^${escaped}$`, "i").test(rLocal);
}

async function getConfig() {
  const cfg = await chrome.storage.local.get({
    serverUrl: DEFAULT_SERVER,
    licenseKey: "",
    boundEmail: "",
    enabled: true,
    handledRequestIds: [],
    lastLogs: [],
  });
  return cfg;
}

async function appendLog(msg, level = "info") {
  const ts = new Date().toLocaleTimeString("vi-VN", { hour12: false });
  const cfg = await chrome.storage.local.get({ lastLogs: [] });
  const logs = Array.isArray(cfg.lastLogs) ? cfg.lastLogs : [];
  logs.unshift({ ts, level, msg });
  await chrome.storage.local.set({ lastLogs: logs.slice(0, 40) });
}

async function markRequestHandled(reqId) {
  const cfg = await chrome.storage.local.get({ handledRequestIds: [] });
  const list = Array.isArray(cfg.handledRequestIds) ? cfg.handledRequestIds : [];
  if (!list.includes(reqId)) {
    list.unshift(reqId);
    await chrome.storage.local.set({ handledRequestIds: list.slice(0, 60) });
  }
}

async function isRequestHandled(reqId) {
  const cfg = await chrome.storage.local.get({ handledRequestIds: [] });
  return Array.isArray(cfg.handledRequestIds) && cfg.handledRequestIds.includes(reqId);
}

function updateBadge(text, color) {
  chrome.action.setBadgeText({ text: text || "" });
  if (color) chrome.action.setBadgeBackgroundColor({ color });
}

/**
 * Tìm tab Gmail / Yahoo Mail đang mở khớp nhất với account_email / masked_email.
 */
async function findMatchingMailTab(accountEmail, maskedEmail, boundEmail) {
  const tabs = await chrome.tabs.query({
    url: [
      "https://mail.google.com/*",
      "https://mail.yahoo.com/*",
      "https://*.mail.yahoo.com/*",
    ],
  });
  if (!tabs || tabs.length === 0) return null;

  // Hỏi lại email đăng nhập hiện tại của từng tab (fallback sang tab.title)
  const candidates = [];
  for (const tab of tabs) {
    let detected = tabEmails.get(tab.id) || "";
    if (!detected) {
      try {
        const resp = await chrome.tabs.sendMessage(tab.id, { type: "GET_LOGGED_EMAIL" });
        if (resp && resp.email) {
          detected = normalizeEmail(resp.email);
          tabEmails.set(tab.id, detected);
        }
      } catch (_) {
        // Thử tách email trực tiếp từ title của tab Gmail ("Hộp thư đến - abc@gmail.com - Gmail")
        const m = String(tab.title || "").match(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/);
        if (m) detected = normalizeEmail(m[0]);
      }
    }
    candidates.push({ tab, email: detected });
  }

  const targetExact = normalizeEmail(accountEmail || boundEmail);
  // Ưu tiên 1: khớp chính xác account_email
  if (targetExact) {
    const hit = candidates.find((c) => c.email && c.email === targetExact);
    if (hit) return hit.tab;
  }
  // Ưu tiên 2: khớp masked_email (t***********en@yahoo.com)
  if (maskedEmail) {
    const hit = candidates.find((c) => c.email && matchesMaskedEmail(c.email, maskedEmail));
    if (hit) return hit.tab;
  }
  // Ưu tiên 3: nếu chỉ có 1 tab Gmail/Yahoo duy nhất (hoặc trùng domain) -> dùng luôn
  const wantYahoo = (targetExact + " " + maskedEmail).toLowerCase().includes("yahoo");
  const wantGmail = (targetExact + " " + maskedEmail).toLowerCase().includes("gmail");
  if (wantYahoo) {
    const yTab = candidates.find((c) => (c.tab.url || "").includes("yahoo.com"));
    if (yTab) return yTab.tab;
  }
  if (wantGmail) {
    const gTab = candidates.find((c) => (c.tab.url || "").includes("mail.google.com"));
    if (gTab) return gTab.tab;
  }
  return candidates.length === 1 ? candidates[0].tab : (candidates.find((c) => c.tab.active)?.tab || candidates[0].tab);
}

async function submitOtpToServer(serverUrl, deviceId, otpCode, requestId) {
  const url = `${serverUrl.replace(/\/+$/, "")}/submit_otp`;
  const resp = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      device_id: deviceId,
      otp_code: otpCode,
      request_id: requestId,
      source: "chrome_extension",
    }),
  });
  return resp.ok;
}

async function pollServerOnce() {
  const cfg = await getConfig();
  if (!cfg.enabled) {
    updateBadge("OFF", "#64748B");
    return;
  }
  const key = String(cfg.licenseKey || "").trim().toUpperCase();
  if (!key) {
    updateBadge("KEY", "#F59E0B");
    return;
  }

  const serverUrl = (cfg.serverUrl || DEFAULT_SERVER).replace(/\/+$/, "");
  try {
    const res = await fetch(`${serverUrl}/devices`, { cache: "no-store" });
    if (!res.ok) return;
    const data = await res.json();
    const devices = Array.isArray(data.devices) ? data.devices : [];
    const myDevices = devices.filter(
      (d) => d && String(d.license_key || "").trim().toUpperCase() === key
    );
    const onlineCnt = myDevices.filter((d) => d.status === "Online").length;
    updateBadge(onlineCnt > 0 ? String(onlineCnt) : "0", onlineCnt > 0 ? "#10B981" : "#64748B");

    for (const dev of myDevices) {
      const otpReq = dev.otp_request;
      if (!otpReq || !otpReq.request_id) continue;
      const reqId = String(otpReq.request_id);
      if (activeJobs.has(reqId) || (await isRequestHandled(reqId))) continue;

      const devId = String(dev.device_id || otpReq.device_id || "");
      const accEmail = String(otpReq.account_email || "");
      const maskedEmail = String(otpReq.masked_email || "");

      // Nếu khách đã gắn cứng 1 email cụ thể cho profile Chrome này -> bỏ qua request của email khác
      if (cfg.boundEmail) {
        const b = normalizeEmail(cfg.boundEmail);
        const matchExact = accEmail && normalizeEmail(accEmail) === b;
        const matchMasked = maskedEmail && matchesMaskedEmail(b, maskedEmail);
        if (!matchExact && !matchMasked) {
          continue;
        }
      }

      const tab = await findMatchingMailTab(accEmail, maskedEmail, cfg.boundEmail);
      if (!tab) {
        await appendLog(`⚠ Máy ${devId} chờ OTP (${maskedEmail || accEmail}) nhưng chưa mở tab Gmail/Yahoo!`, "warn");
        continue;
      }

      activeJobs.set(reqId, { deviceId: devId, startedAt: Date.now() });
      updateBadge("OTP", "#F59E0B");
      await appendLog(`📩 Máy ${devId} chờ OTP (${maskedEmail || accEmail}) → đang quét tab #${tab.id}...`, "info");

      try {
        await chrome.tabs.sendMessage(tab.id, {
          type: "START_OTP_WATCH",
          requestId: reqId,
          deviceId: devId,
          hotelName: otpReq.hotel_name || "",
          accountEmail: accEmail,
          maskedEmail: maskedEmail,
          timeoutMs: 90000,
        });
      } catch (e) {
        activeJobs.delete(reqId);
        await appendLog(`✖ Không gọi được tab Mail #${tab.id} (hãy F5 tab Gmail/Yahoo): ${e.message}`, "error");
      }
    }
  } catch (e) {
    updateBadge("ERR", "#EF4444");
  }
}

// Vòng lặp nhẹ chạy liên tục khi SW thức + alarm dự phòng mỗi 1 phút để đánh thức SW trên MV3
let pollTimer = null;
function ensureFastLoop() {
  if (pollTimer) return;
  pollTimer = setInterval(() => {
    pollServerOnce();
  }, 2000);
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.alarms.create(ALARM_NAME, { periodInMinutes: 0.5 });
  ensureFastLoop();
  pollServerOnce();
});

chrome.runtime.onStartup.addListener(() => {
  chrome.alarms.create(ALARM_NAME, { periodInMinutes: 0.5 });
  ensureFastLoop();
  pollServerOnce();
});

chrome.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name === ALARM_NAME) {
    ensureFastLoop();
    pollServerOnce();
  }
});

chrome.tabs.onRemoved.addListener((tabId) => {
  tabEmails.delete(tabId);
});

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (!msg || !msg.type) return;

  if (msg.type === "REGISTER_TAB_EMAIL" && sender.tab && msg.email) {
    tabEmails.set(sender.tab.id, normalizeEmail(msg.email));
    sendResponse({ ok: true });
    return;
  }

  if (msg.type === "OTP_FOUND") {
    (async () => {
      const cfg = await getConfig();
      const serverUrl = (cfg.serverUrl || DEFAULT_SERVER).replace(/\/+$/, "");
      const ok = await submitOtpToServer(serverUrl, msg.deviceId, msg.otpCode, msg.requestId);
      activeJobs.delete(msg.requestId);
      if (ok) {
        await markRequestHandled(msg.requestId);
        updateBadge("OK", "#10B981");
        await appendLog(`🔑 Đã đọc OTP (${msg.otpCode.length} số) và bắn xuống máy ${msg.deviceId}!`, "success");
      } else {
        await appendLog(`✖ Đọc được OTP nhưng gửi lên Server thất bại (${msg.deviceId}).`, "error");
      }
      sendResponse({ ok });
    })();
    return true;
  }

  if (msg.type === "OTP_TIMEOUT") {
    activeJobs.delete(msg.requestId);
    appendLog(`⚠ Hết giờ chờ OTP trên tab Mail cho máy ${msg.deviceId}.`, "warn");
    sendResponse({ ok: true });
    return;
  }

  if (msg.type === "MANUAL_POLL_NOW") {
    ensureFastLoop();
    pollServerOnce().then(() => sendResponse({ ok: true }));
    return true;
  }

  if (msg.type === "TEST_READ_ACTIVE_TAB") {
    (async () => {
      const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
      if (!tab || !tab.id) {
        sendResponse({ ok: false, error: "Không tìm thấy tab đang mở." });
        return;
      }
      try {
        const res = await chrome.tabs.sendMessage(tab.id, { type: "TEST_SCAN_ONCE" });
        sendResponse(res || { ok: false, error: "Tab hiện tại không phải Gmail / Yahoo Mail." });
      } catch (e) {
        sendResponse({ ok: false, error: "Hãy mở tab Gmail hoặc Yahoo Mail rồi F5 lại trang." });
      }
    })();
    return true;
  }
});

ensureFastLoop();

