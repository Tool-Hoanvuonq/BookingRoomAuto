require("dotenv").config();
const express = require("express");
const cors = require("cors");
const path = require("path");
const store = require("./store");

const app = express();
const PORT = Number(process.env.PORT || 8765);
const ADMIN_TOKEN = (process.env.YUNO_ADMIN_TOKEN || "yuno-admin-2026").trim();

app.use(cors());
app.use(express.json({ limit: "2mb" }));
app.use(express.urlencoded({ extended: true }));

const publicDir = path.join(__dirname, "..", "public");
app.use(express.static(publicDir));

// In-memory real-time Relay state (cho chạy LAN / VPS trực tiếp)
const onlineDevices = new Map();
const onlineExtensions = new Map(); // ext_key -> { license_key, email, has_mail_tab, last_seen, ... }
const deviceQueues = new Map();
const globalPending = [];
let lastPhoneReport = null;

function clientIp(req) {
  const xff = String(req.headers["x-forwarded-for"] || "").split(",")[0].trim();
  return xff || req.socket?.remoteAddress || "127.0.0.1";
}

function requireAdmin(req, res, next) {
  const token =
    req.headers["x-admin-token"] ||
    req.query.token ||
    (req.body && req.body.admin_token);
  if (String(token || "").trim() !== ADMIN_TOKEN) {
    return res.status(401).json({ success: false, error: "Unauthorized admin token" });
  }
  next();
}

// =============================================================================
// 0. DASHBOARD & HEALTH
// =============================================================================
app.get(["/", "/admin"], (req, res) => {
  res.sendFile(path.join(publicDir, "index.html"));
});

app.get("/health", async (req, res) => {
  const now = Date.now() / 1000;
  let onlineCnt = 0;
  for (const info of onlineDevices.values()) {
    if (now - Number(info.last_seen || 0) < 15) onlineCnt++;
  }
  const keys = await store.listLicenses();
  res.json({
    status: "ok",
    app: "YUNO TECH — Node.js License, Security Log & Relay Server",
    googleSheetsConnected: Boolean(store.getSheetWebhookUrl()),
    online_devices: onlineCnt,
    total_keys: keys.length,
    time: now,
  });
});

// =============================================================================
// 1. LICENSE & ANTI-CRACK API (/api/license/*)
// =============================================================================
app.post("/api/license/activate", async (req, res) => {
  const data = req.body || {};
  const key = String(data.key || "").trim().toUpperCase();
  const hwid = String(data.hwid || "").trim();
  const pubIp = String(data.public_ip || clientIp(req)).trim();
  const lanIp = String(data.local_ip || "").trim();
  const devName = String(data.device_name || "").trim();

  if (!key || !hwid) {
    return res.status(400).json({ success: false, message: "Thiếu key hoặc HWID" });
  }

  const lic = await store.getLicense(key);
  if (!lic) {
    await store.addAccessLog({ key, event: "ACTIVATE_NOT_FOUND", hwid, public_ip: pubIp, local_ip: lanIp, device_name: devName, details: "Key không tồn tại" });
    return res.status(404).json({ success: false, message: "Key bản quyền không tồn tại" });
  }

  if (!lic.is_active || lic.status === "locked") {
    await store.addSecurityAlert({
      key,
      threat_type: "USE_LOCKED_KEY",
      details: "Cố tình kích hoạt key đã bị khóa",
      hwid,
      bound_hwid: lic.hwid,
      public_ip: pubIp,
      bound_public_ip: lic.bound_public_ip,
      local_ip: lanIp,
      device_name: devName,
    });
    return res.status(403).json({ success: false, message: `Key đã bị khóa: ${lic.lock_reason || "Admin locked"}` });
  }

  if (lic.expires_at && Math.floor(Date.now() / 1000) > Number(lic.expires_at)) {
    return res.status(403).json({ success: false, message: "Key bản quyền đã hết hạn" });
  }

  if (lic.hwid && lic.hwid !== hwid) {
    await store.addSecurityAlert({
      key,
      threat_type: "KEY_SHARED_OTHER_PC",
      details: `Key đã gắn máy ${lic.hwid} (${lic.bound_public_ip}), phát hiện máy lạ ${hwid} (${pubIp}) kích hoạt!`,
      hwid,
      bound_hwid: lic.hwid,
      public_ip: pubIp,
      bound_public_ip: lic.bound_public_ip,
      local_ip: lanIp,
      device_name: devName,
    });
    return res.status(403).json({ success: false, message: "Key đã gắn cho thiết bị khác! Hệ thống đã gửi cảnh báo." });
  }

  const updated = await store.updateLicense(key, {
    hwid,
    bound_public_ip: lic.bound_public_ip || pubIp,
    bound_local_ip: lic.bound_local_ip || lanIp,
    device_name: devName || lic.device_name,
    last_seen_at: store.nowStr(),
  });
  await store.addAccessLog({ key, event: "ACTIVATE_OK", hwid, public_ip: pubIp, local_ip: lanIp, device_name: devName, details: "Kích hoạt thành công" });
  res.json({ success: true, license: updated });
});

function parseBoundPhones(raw) {
  if (Array.isArray(raw)) return raw;
  if (!raw || typeof raw !== "string") return [];
  try {
    const arr = JSON.parse(raw);
    return Array.isArray(arr) ? arr : [];
  } catch (_) {
    return [];
  }
}

app.post("/api/license/activate-phone", async (req, res) => {
  const data = req.body || {};
  const key = String(data.key || "").trim().toUpperCase();
  const androidId = String(data.android_id || "").trim();
  const deviceId = String(data.device_id || androidId || "Phone").trim();
  const deviceName = String(data.device_name || "").trim();
  const osType = String(data.os_type || "").trim();
  const pubIp = String(data.public_ip || clientIp(req)).trim();

  if (!key || !androidId) {
    return res.status(400).json({ success: false, message: "Thiếu License Key hoặc mã thiết bị Android" });
  }

  const lic = await store.getLicense(key);
  if (!lic) {
    await store.addAccessLog({ key, event: "PHONE_KEY_NOT_FOUND", hwid: androidId, public_ip: pubIp, device_name: deviceName, details: "Android nhập key không tồn tại" });
    return res.status(404).json({ success: false, message: "Key bản quyền không tồn tại" });
  }

  if (!lic.is_active || lic.status === "locked") {
    await store.addSecurityAlert({
      source: "ANDROID_APP",
      key,
      threat_type: "PHONE_USE_LOCKED_KEY",
      details: `Điện thoại ${deviceName} (${deviceId}) cố kích hoạt key đã bị khóa`,
      hwid: androidId,
      public_ip: pubIp,
      device_name: deviceName,
    });
    return res.status(403).json({ success: false, message: `Key đã bị khóa: ${lic.lock_reason || "Admin locked"}` });
  }

  if (lic.expires_at && Math.floor(Date.now() / 1000) > Number(lic.expires_at)) {
    return res.status(403).json({ success: false, message: "Key bản quyền đã hết hạn" });
  }

  const maxDevices = Math.max(1, Number(lic.max_devices || 4));
  const maxSlots = Math.max(1, Number(lic.max_slots || 4));
  const phones = parseBoundPhones(lic.bound_phones);
  const existingIdx = phones.findIndex((p) => String(p.android_id || "") === androidId);

  if (existingIdx >= 0) {
    phones[existingIdx] = {
      ...phones[existingIdx],
      device_id: deviceId,
      device_name: deviceName || phones[existingIdx].device_name,
      os_type: osType || phones[existingIdx].os_type,
      last_seen_at: store.nowStr(),
    };
    await store.updateLicense(key, { bound_phones: JSON.stringify(phones), last_seen_at: store.nowStr() });
    return res.json({
      success: true,
      max_devices: maxDevices,
      max_slots: maxSlots,
      used_devices: phones.length,
      message: `Kích hoạt thành công (${phones.length}/${maxDevices} thiết bị · tối đa ${maxSlots} app/máy)`,
    });
  }

  if (phones.length >= maxDevices) {
    const msg = `Key này chỉ giới hạn tối đa ${maxDevices} thiết bị! Hiện đã kích hoạt đủ ${phones.length}/${maxDevices} máy.`;
    await store.addSecurityAlert({
      source: "ANDROID_APP",
      key,
      threat_type: "PHONE_LIMIT_EXCEEDED",
      details: `${deviceName} (${androidId}) vượt giới hạn ${phones.length}/${maxDevices} thiết bị`,
      hwid: androidId,
      public_ip: pubIp,
      device_name: deviceName,
    });
    return res.status(403).json({
      success: false,
      code: "DEVICE_LIMIT_EXCEEDED",
      max_devices: maxDevices,
      used_devices: phones.length,
      message: msg,
    });
  }

  phones.push({
    android_id: androidId,
    device_id: deviceId,
    device_name: deviceName,
    os_type: osType,
    bound_at: store.nowStr(),
    last_seen_at: store.nowStr(),
  });
  await store.updateLicense(key, { bound_phones: JSON.stringify(phones), last_seen_at: store.nowStr() });
  await store.addAccessLog({
    key,
    event: "PHONE_ACTIVATE_OK",
    hwid: androidId,
    public_ip: pubIp,
    device_name: deviceName,
    details: `Kích hoạt điện thoại ${phones.length}/${maxDevices} (${deviceId})`,
  });
  res.json({
    success: true,
    max_devices: maxDevices,
    max_slots: maxSlots,
    used_devices: phones.length,
    message: `Kích hoạt thành công (${phones.length}/${maxDevices} thiết bị · tối đa ${maxSlots} app/máy)`,
  });
});

app.post("/api/license/heartbeat", async (req, res) => {
  const data = req.body || {};
  const key = String(data.key || "").trim().toUpperCase();
  const hwid = String(data.hwid || "").trim();
  const pubIp = String(data.public_ip || clientIp(req)).trim();
  const lanIp = String(data.local_ip || "").trim();
  const devName = String(data.device_name || "").trim();
  const geo = String(data.geo_location || "").trim();

  const lic = await store.getLicense(key);
  if (!lic) return res.status(404).json({ is_active: false, reason: "KEY_NOT_FOUND" });

  if (!lic.is_active || lic.status === "locked") {
    return res.status(403).json({ is_active: false, reason: "KEY_LOCKED", lock_reason: lic.lock_reason });
  }
  if (lic.expires_at && Math.floor(Date.now() / 1000) > Number(lic.expires_at)) {
    return res.status(403).json({ is_active: false, reason: "KEY_EXPIRED" });
  }

  if (lic.hwid && hwid && lic.hwid !== hwid) {
    await store.addSecurityAlert({
      key,
      threat_type: "KEY_SHARED_OTHER_PC",
      details: `Lệch HWID khi heartbeat: gốc ${lic.hwid} ≠ hiện tại ${hwid}`,
      hwid,
      bound_hwid: lic.hwid,
      public_ip: pubIp,
      bound_public_ip: lic.bound_public_ip,
      local_ip: lanIp,
      device_name: devName,
      geo_location: geo,
    });
    await store.updateLicense(key, { status: "locked", is_active: false, lock_reason: "KEY_SHARED_OTHER_PC" });
    return res.status(403).json({ is_active: false, reason: "KEY_SHARED_OTHER_PC" });
  }

  if (lic.bound_public_ip && pubIp && pubIp !== "Unknown" && lic.bound_public_ip !== pubIp) {
    await store.addSecurityAlert({
      key,
      threat_type: "IP_CHANGED_ALERT",
      details: `Key ${key} đổi IP mạng: ${lic.bound_public_ip} → ${pubIp}`,
      hwid,
      bound_hwid: lic.hwid,
      public_ip: pubIp,
      bound_public_ip: lic.bound_public_ip,
      local_ip: lanIp,
      device_name: devName,
      geo_location: geo,
    });
    if (lic.strict_ip_lock) {
      await store.updateLicense(key, { status: "locked", is_active: false, lock_reason: `IP_LOCK: ${lic.bound_public_ip} -> ${pubIp}` });
      return res.status(403).json({ is_active: false, reason: "IP_LOCK_VIOLATION" });
    }
  }

  await store.updateLicense(key, { last_seen_at: store.nowStr() });
  await store.addAccessLog({ key, event: "HEARTBEAT", hwid, public_ip: pubIp, local_ip: lanIp, device_name: devName, details: `Geo: ${geo}` });
  res.json({
    is_active: true,
    plan: lic.plan,
    max_devices: lic.max_devices,
    max_slots: lic.max_slots,
    strict_ip_lock: Boolean(lic.strict_ip_lock),
    allow_update: lic.allow_update !== false,
    expires_at: lic.expires_at,
  });
});

app.post(["/api/license/report-tamper", "/api/license/tamper-alert"], async (req, res) => {
  const data = req.body || {};
  const key = String(data.key || "UNACTIVATED").trim().toUpperCase();
  const threatType = String(data.threat_type || data.reason_code || "TAMPER_DETECTED");
  const details = String(data.details || "Phát hiện can thiệp trái phép");
  const hwid = String(data.hwid || "");
  const pubIp = String(data.public_ip || clientIp(req));
  const lanIp = String(data.local_ip || "");
  const devName = String(data.device_name || "");
  const geo = String(data.geo_location || "");

  const lic = key && key !== "UNACTIVATED" ? await store.getLicense(key) : null;
  const source = String(data.source || (threatType.startsWith("APP_") ? "ANDROID_APP" : "PC_TOOL")).toUpperCase();
  const alert = await store.addSecurityAlert({
    source,
    key,
    threat_type: threatType,
    details,
    hwid,
    bound_hwid: lic?.hwid || "",
    public_ip: pubIp,
    bound_public_ip: lic?.bound_public_ip || "",
    local_ip: lanIp,
    device_name: devName,
    geo_location: geo,
  });
  if (lic) {
    await store.updateLicense(key, { status: "locked", is_active: false, lock_reason: `${threatType}: ${details}`.slice(0, 180) });
  }
  res.json({ success: true, alert_id: alert.id });
});

// =============================================================================
// 2. PC <-> PHONE SIGNAL RELAY (/api/bridge/* + route gốc tương thích)
// =============================================================================
const OTP_META_SEP = "||OTPJSON:";

function packDeviceForCloud(entry) {
  const cleanScreen = String(entry.screen_state || "Đã mở khóa").split(OTP_META_SEP)[0];
  const meta = {};
  if (entry.otp_request) meta.otp_request = entry.otp_request;
  if (entry.last_otp) meta.last_otp = entry.last_otp;
  if (entry.last_report) meta.last_report = entry.last_report;
  return {
    ...entry,
    screen_state: Object.keys(meta).length ? `${cleanScreen}${OTP_META_SEP}${JSON.stringify(meta)}` : cleanScreen,
  };
}

function unpackDeviceFromCloud(d) {
  if (!d || typeof d !== "object") return d;
  const rawScreen = String(d.screen_state || "");
  if (!rawScreen.includes(OTP_META_SEP)) return d;
  const [cleanScreen, jsonPart] = rawScreen.split(OTP_META_SEP);
  let meta = {};
  try { meta = JSON.parse(jsonPart || "{}"); } catch (_) {}
  return {
    ...d,
    screen_state: cleanScreen,
    otp_request: d.otp_request !== undefined ? d.otp_request : (meta.otp_request || null),
    last_otp: d.last_otp !== undefined ? d.last_otp : (meta.last_otp || null),
    last_report: d.last_report !== undefined ? d.last_report : (meta.last_report || null),
  };
}

async function collectAllDevices(forceFresh = false) {
  const now = Date.now() / 1000;
  const merged = new Map();
  const cloudList = await store.listDevicesCloud(forceFresh);
  if (Array.isArray(cloudList)) {
    for (const rawD of cloudList) {
      const d = unpackDeviceFromCloud(rawD);
      if (d && d.device_id) merged.set(String(d.device_id), d);
    }
  }
  for (const [devId, info] of onlineDevices.entries()) {
    const prev = merged.get(devId);
    if (!prev || Number(info.last_seen || 0) >= Number(prev.last_seen || 0)) {
      merged.set(devId, unpackDeviceFromCloud(info));
    }
  }
  const result = [];
  for (const [devId, info] of merged.entries()) {
    const age = now - Number(info.last_seen || 0);
    const on = age < 35;
    result.push({
      ...info,
      status: on ? "Online" : "Offline",
      bridge_connected: on,
      sync_status: on ? `Đã kết nối (${Math.round(age)}s)` : "Mất kết nối",
      pending_queue: (deviceQueues.get(devId) || []).length + (info.pending_cmd ? 1 : 0),
    });
  }
  return result;
}

async function getDeviceForUpdate(devId) {
  let cur = onlineDevices.get(devId);
  if (cur && cur.license_key) return unpackDeviceFromCloud(cur);
  const all = await collectAllDevices(false);
  const found = all.find((d) => String(d.device_id) === String(devId));
  return found ? unpackDeviceFromCloud(found) : (cur ? unpackDeviceFromCloud(cur) : { device_id: devId, device_name: devId });
}

app.post(["/heartbeat", "/api/bridge/heartbeat"], async (req, res) => {
  const data = req.body || {};
  const devId = String(data.device_id || "").trim();
  if (!devId) return res.status(400).json({ error: "missing device_id" });
  const prev = onlineDevices.get(devId);
  const entry = {
    ...data,
    device_id: devId,
    license_key: String(data.license_key || "").trim().toUpperCase(),
    android_id: String(data.android_id || "").trim(),
    last_seen: Math.floor(Date.now() / 1000),
    bridge_connected: true,
    status: "Online",
    proxy_ip: data.proxy_ip || clientIp(req),
    otp_request: data.otp_request !== undefined ? data.otp_request : (prev?.otp_request || null),
    last_otp: data.last_otp !== undefined ? data.last_otp : (prev?.last_otp || null),
    last_report: data.last_report !== undefined ? data.last_report : (prev?.last_report || null),
  };
  onlineDevices.set(devId, entry);
  await store.upsertDeviceCloud(packDeviceForCloud(entry));
  res.json({ status: "ok", device_id: devId });
});

app.get(["/devices", "/api/bridge/devices"], async (req, res) => {
  const result = await collectAllDevices(req.query.fresh === "1");
  const now = Date.now() / 1000;
  const extensions = [];
  for (const [k, ext] of onlineExtensions.entries()) {
    const age = now - Number(ext.last_seen || 0);
    if (age < 45) {
      extensions.push({ ...ext, status: "Online", age_sec: Math.round(age) });
    } else {
      onlineExtensions.delete(k);
    }
  }
  res.json({ devices: result, count: result.length, extensions });
});

app.post(["/api/ext/heartbeat", "/ext_heartbeat"], async (req, res) => {
  const data = req.body || {};
  const licKey = String(data.license_key || "").trim().toUpperCase();
  const email = String(data.email || "").trim().toLowerCase();
  const extId = String(data.ext_id || `${licKey}:${email || "auto"}`);
  if (!licKey) return res.status(400).json({ error: "missing license_key" });
  const entry = {
    ext_id: extId,
    license_key: licKey,
    email,
    has_mail_tab: Boolean(data.has_mail_tab),
    browser: String(data.browser || "Chrome"),
    last_seen: Math.floor(Date.now() / 1000),
    public_ip: clientIp(req),
  };
  onlineExtensions.set(extId, entry);
  res.json({ status: "ok", ext_id: extId });
});

app.post(["/dispatch_booking", "/api/bridge/dispatch"], async (req, res) => {
  const data = { ...(req.body || {}) };
  const action = String(data.action || "execute_ui_booking");
  data.action = action;
  data.timestamp = Date.now() / 1000;
  const devId = String(data.device_id || "").trim();
  const summary = `KS=${data.hotel_name || "-"} | ${data.preferred_points || 20}đ | Backup=${(data.backup_hotels || []).length}`;

  if (devId) {
    if (!deviceQueues.has(devId)) deviceQueues.set(devId, []);
    deviceQueues.get(devId).push(data);
    await store.queueDeviceCommandCloud(devId, data);

    // Đồng thời kích hoạt (ARM) Extension canh sẵn tab Gmail/Yahoo ngay lúc PC bấm Chạy
    const isBookingAction = ["execute_ui_booking", "prepare_ui_booking", "fire_ui_booking", "start_hunt"].includes(action);
    if (isBookingAction && !data.stop_at_payment) {
      const cur = await getDeviceForUpdate(devId);
      const armedReq = {
        request_id: `arm_${devId}_${Date.now()}`,
        stage: "armed",
        device_id: devId,
        hotel_name: String(data.hotel_name || ""),
        account_email: String(data.username || data.booker_email || ""),
        masked_email: "",
        created_at: Math.floor(Date.now() / 1000),
      };
      const updated = { ...cur, otp_request: armedReq };
      onlineDevices.set(devId, updated);
      await store.upsertDeviceCloud(packDeviceForCloud(updated));
    }

    store.addRelayLog({ direction: "PC -> PHONE", device_id: devId, action, status: "queued", payload_summary: summary }).catch(() => {});
    return res.json({ status: "queued", device_id: devId, action, otp_armed: isBookingAction && !data.stop_at_payment });
  }
  globalPending.push(data);
  await store.queueDeviceCommandCloud("*", data);
  store.addRelayLog({ direction: "PC -> ALL", device_id: "BROADCAST", action, status: "queued", payload_summary: summary }).catch(() => {});
  res.json({ status: "queued", action });
});

app.post(["/submit_otp", "/api/bridge/submit_otp"], async (req, res) => {
  const data = req.body || {};
  const devId = String(data.device_id || "").trim();
  const otpCode = String(data.otp_code || "").replace(/\D/g, "").slice(0, 8);
  const reqId = String(data.request_id || "").trim();
  if (!devId || otpCode.length < 4) {
    return res.status(400).json({ error: "missing device_id or valid otp_code" });
  }
  const cmd = {
    action: "submit_otp",
    device_id: devId,
    otp_code: otpCode,
    request_id: reqId,
    timestamp: Date.now() / 1000,
  };
  if (!deviceQueues.has(devId)) deviceQueues.set(devId, []);
  deviceQueues.get(devId).push(cmd);
  await store.queueDeviceCommandCloud(devId, cmd);

  const cur = await getDeviceForUpdate(devId);
  const lastOtp = {
    otp_code: otpCode,
    request_id: reqId || `otp_${Date.now()}`,
    source: String(data.source || "extension"),
    submitted_at: Math.floor(Date.now() / 1000),
  };
  const updated = { ...cur, otp_request: null, last_otp: lastOtp };
  onlineDevices.set(devId, updated);
  await store.upsertDeviceCloud(packDeviceForCloud(updated));
  store.addRelayLog({
    direction: "PC -> PHONE",
    device_id: devId,
    action: "submit_otp",
    status: "queued",
    payload_summary: `OTP ${otpCode.length} số (${reqId || "manual"})`,
  }).catch(() => {});
  res.json({ status: "queued", device_id: devId, action: "submit_otp" });
});

app.get(["/poll", "/api/bridge/poll"], async (req, res) => {
  const devId = String(req.query.device_id || "").trim();
  if (devId) {
    const cur = onlineDevices.get(devId) || { device_id: devId, device_name: devId };
    onlineDevices.set(devId, { ...cur, last_seen: Math.floor(Date.now() / 1000), bridge_connected: true, status: "Online", proxy_ip: cur.proxy_ip || clientIp(req) });
    const q = deviceQueues.get(devId);
    if (q && q.length > 0) {
      const cmd = q.shift();
      // Cũng xóa khỏi cloud queue để tránh chạy trùng nếu lambda khác xử lý
      store.popDeviceCommandCloud(devId).catch(() => {});
      store.addRelayLog({ direction: "SERVER -> PHONE", device_id: devId, action: cmd.action, status: "delivered", payload_summary: cmd.hotel_name || "" }).catch(() => {});
      return res.json({ has_command: true, action: cmd, command: cmd });
    }
    const cloudCmd = await store.popDeviceCommandCloud(devId);
    if (cloudCmd) {
      store.addRelayLog({ direction: "SERVER -> PHONE", device_id: devId, action: cloudCmd.action || "cmd", status: "delivered", payload_summary: cloudCmd.hotel_name || "" }).catch(() => {});
      return res.json({ has_command: true, action: cloudCmd, command: cloudCmd });
    }
  }
  if (globalPending.length > 0) {
    const cmd = globalPending.shift();
    await store.addRelayLog({ direction: "SERVER -> PHONE", device_id: devId || "ANY", action: cmd.action, status: "delivered", payload_summary: cmd.hotel_name || "" });
    return res.json({ has_command: true, action: cmd, command: cmd });
  }
  res.json({ has_command: false });
});

app.post(["/report_status", "/api/bridge/report"], async (req, res) => {
  const data = { ...(req.body || {}), reported_at: Date.now() / 1000 };
  lastPhoneReport = data;
  const devId = String(data.device_id || "Unknown");
  const st = String(data.status || "info");
  const msg = String(data.message || data.hotel_name || "");
  store.addRelayLog({ direction: "PHONE -> SERVER", device_id: devId, action: st, status: data.error_type || "ok", payload_summary: msg }).catch(() => {});

  if (devId && devId !== "Unknown") {
    const cur = await getDeviceForUpdate(devId);
    if (st === "waiting_otp") {
      const prevReq = cur.otp_request && cur.otp_request.stage === "armed" ? cur.otp_request : null;
      const otpReq = {
        request_id: String(data.otp_request_id || (prevReq && prevReq.request_id) || `${devId}_${Date.now()}`),
        stage: "waiting",
        device_id: devId,
        hotel_name: String(data.hotel_name || (prevReq && prevReq.hotel_name) || ""),
        account_email: String(data.account_email || (prevReq && prevReq.account_email) || ""),
        masked_email: String(data.masked_email || ""),
        created_at: Math.floor(Date.now() / 1000),
      };
      const updated = { ...cur, last_seen: Math.floor(Date.now() / 1000), otp_request: otpReq };
      onlineDevices.set(devId, updated);
      await store.upsertDeviceCloud(packDeviceForCloud(updated));
    } else if (
      st === "prepared_ready" ||
      st === "booking_done" ||
      st === "booking_step_done" ||
      st === "otp_submitted" ||
      st === "stopped_at_payment" ||
      st === "otp_locked" ||
      st === "otp_quota_exceeded" ||
      st === "otp_timeout" ||
      st === "otp_wrong_limit" ||
      st === "fail_cash_mode" ||
      st === "stopped" ||
      st === "error"
    ) {
      const clearOtp = st !== "prepared_ready";
      const reportObj = {
        status: st,
        hotel_name: String(data.hotel_name || ""),
        booking_code: String(data.booking_code || ""),
        completed: Number(data.completed || 0),
        target: Number(data.target || 1),
        error_type: String(data.error_type || ""),
        message: String(data.message || "").slice(0, 140),
        reported_at: Math.floor(Date.now() / 1000),
      };
      const updated = {
        ...cur,
        last_seen: Math.floor(Date.now() / 1000),
        otp_request: clearOtp ? null : cur.otp_request,
        last_report: reportObj,
      };
      onlineDevices.set(devId, updated);
      await store.upsertDeviceCloud(packDeviceForCloud(updated));
    }
  }

  if (st === "app_tamper_alert") {
    const licKey = String(data.license_key || data.key || "").trim().toUpperCase();
    await store.addSecurityAlert({
      source: "ANDROID_APP",
      key: licKey || devId,
      threat_type: String(data.error_type || "APP_TAMPER_ALERT"),
      details: msg || "Phát hiện can thiệp APK trên điện thoại",
      hwid: String(data.android_id || ""),
      public_ip: clientIp(req),
      device_name: devId,
    });
    if (licKey) {
      const lic = await store.getLicense(licKey);
      if (lic) {
        await store.updateLicense(licKey, {
          status: "locked",
          is_active: false,
          lock_reason: `${data.error_type || "APP_TAMPER"}: ${msg}`.slice(0, 180),
        });
      }
    }
  }
  res.json({ status: "acknowledged" });
});

app.get("/status", (req, res) => {
  let queued = globalPending.length;
  for (const q of deviceQueues.values()) queued += q.length;
  res.json({ server: "online", online_devices: onlineDevices.size, queued_commands: queued, last_result: lastPhoneReport, time: Date.now() / 1000 });
});

// =============================================================================
// 3. ADMIN MANAGEMENT API (/api/admin/*)
// =============================================================================
app.get("/api/admin/bootstrap", requireAdmin, async (req, res) => {
  const fresh = req.query.fresh === "1";
  const [keys, logs, updates, devices] = await Promise.all([
    store.listLicenses(fresh),
    store.getLogs(80, fresh),
    store.getUpdates(fresh),
    collectAllDevices(fresh),
  ]);
  const onlineCnt = devices.filter((d) => d.status === "Online").length;
  res.json({
    overview: {
      total_keys: keys.length,
      active_keys: keys.filter((k) => k.is_active && k.status !== "locked").length,
      locked_keys: keys.filter((k) => !k.is_active || k.status === "locked").length,
      online_devices: onlineCnt,
      total_alerts: (logs.security_alerts || []).length,
      google_sheets: Boolean(store.getSheetWebhookUrl()),
      server_time: store.nowStr(),
    },
    keys,
    devices,
    logs,
    updates,
  });
});

app.get("/api/admin/overview", requireAdmin, async (req, res) => {
  const [keys, logs] = await Promise.all([store.listLicenses(), store.getLogs(50)]);
  const now = Date.now() / 1000;
  let onlineCnt = 0;
  for (const info of onlineDevices.values()) {
    if (now - Number(info.last_seen || 0) < 15) onlineCnt++;
  }
  res.json({
    total_keys: keys.length,
    active_keys: keys.filter((k) => k.is_active && k.status !== "locked").length,
    locked_keys: keys.filter((k) => !k.is_active || k.status === "locked").length,
    online_devices: onlineCnt,
    total_alerts: (logs.security_alerts || []).length,
    google_sheets: Boolean(store.getSheetWebhookUrl()),
    server_time: store.nowStr(),
  });
});

app.get("/api/admin/keys", requireAdmin, async (req, res) => {
  res.json({ keys: await store.listLicenses() });
});

app.post("/api/admin/keys", requireAdmin, async (req, res) => {
  const rec = await store.createLicense(req.body || {});
  res.json({ success: true, license: rec });
});

app.patch("/api/admin/keys/:key", requireAdmin, async (req, res) => {
  const patch = { ...(req.body || {}) };
  if (patch.reset_binding) {
    patch.hwid = "";
    patch.bound_public_ip = "";
    patch.bound_local_ip = "";
    patch.device_name = "";
    patch.bound_phones = "[]";
    delete patch.reset_binding;
  }
  if (patch.renew_plan) {
    patch.plan = String(patch.renew_plan).toUpperCase();
    patch.expires_at = store.computeExpiryTs(patch.plan);
    delete patch.renew_plan;
  }
  if (typeof patch.is_active === "boolean") {
    patch.status = patch.is_active ? "active" : "locked";
  }
  const rec = await store.updateLicense(req.params.key, patch);
  if (!rec) return res.status(404).json({ success: false, error: "Key không tồn tại" });
  res.json({ success: true, license: rec });
});

app.delete("/api/admin/keys/:key", requireAdmin, async (req, res) => {
  const ok = await store.deleteLicense(req.params.key);
  res.json({ success: ok });
});

app.get("/api/admin/logs", requireAdmin, async (req, res) => {
  const limit = Number(req.query.limit || 80);
  res.json(await store.getLogs(limit));
});

// =============================================================================
// 4. AUTO-UPDATE API CHO PC TOOL & ANDROID APK (/api/updater/check + /api/admin/updates)
// =============================================================================
function isNewerVersion(remoteVer, currentVer) {
  const toNums = (v) => String(v || "").replace(/^v/i, "").split(".").map((n) => parseInt(n, 10) || 0);
  const a = toNums(remoteVer);
  const b = toNums(currentVer);
  const len = Math.max(a.length, b.length);
  for (let i = 0; i < len; i++) {
    const x = a[i] || 0;
    const y = b[i] || 0;
    if (x > y) return true;
    if (x < y) return false;
  }
  return false;
}

app.get("/api/updater/check", async (req, res) => {
  const platform = String(req.query.platform || "PC_WIN").toUpperCase();
  const currentVer = String(req.query.version || "0.0.0").trim();
  const key = String(req.query.key || "").trim().toUpperCase();

  let allowUpdate = true;
  if (key) {
    const lic = await store.getLicense(key);
    if (!lic || !lic.is_active || lic.status === "locked") {
      return res.json({ has_update: false, allow_update: false, reason: "KEY_INACTIVE" });
    }
    allowUpdate = lic.allow_update !== false;
  }

  const all = await store.getUpdates();
  const info = all.find((x) => String(x.platform).toUpperCase() === platform);
  if (!info || !allowUpdate) {
    return res.json({ has_update: false, allow_update: allowUpdate });
  }
  const hasUpdate = Boolean(info.download_url) && isNewerVersion(info.version, currentVer);
  res.json({
    has_update: hasUpdate,
    allow_update: allowUpdate,
    platform: info.platform,
    latest_version: info.version,
    download_url: info.download_url,
    changelog: info.changelog,
    force_update: Boolean(info.force_update),
  });
});

app.get("/api/admin/updates", requireAdmin, async (req, res) => {
  res.json({ updates: await store.getUpdates() });
});

app.post("/api/admin/updates", requireAdmin, async (req, res) => {
  const saved = await store.upsertUpdate(req.body || {});
  res.json({ success: true, update: saved });
});

if (require.main === module) {
  app.listen(PORT, "0.0.0.0", () => {
    console.log("==============================================================");
    console.log(`  YUNO TECH — Node.js License & Relay Server (Port ${PORT})`);
    console.log(`  Admin UI : http://127.0.0.1:${PORT}/`);
    console.log(`  DB Mode  : ${store.getSheetWebhookUrl() ? "Google Sheets Web App" : "Local JSON (server/data/db.json)"}`);
    console.log("==============================================================");
  });
}

module.exports = { app };

