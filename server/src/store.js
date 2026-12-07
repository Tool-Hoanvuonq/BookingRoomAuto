const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const DATA_DIR = path.join(__dirname, "..", "data");
const DB_FILE = path.join(DATA_DIR, "db.json");

function nowStr() {
  const d = new Date(Date.now() + 7 * 3600 * 1000);
  return d.toISOString().replace("T", " ").slice(0, 19);
}

const DEFAULT_SHEET_WEBHOOK_URL =
  "https://script.google.com/macros/s/AKfycbyGaiFJ5RLLUBtEZwJ8ZDXyinKSygACA0927BHOFbeqZF6JwIS9hzW0uYFq8X2EvWkSkg/exec";

function getSheetWebhookUrl() {
  return (process.env.GOOGLE_SHEET_WEBHOOK_URL || DEFAULT_SHEET_WEBHOOK_URL).trim();
}

function getSheetSecret() {
  return (process.env.GOOGLE_SHEET_SECRET || process.env.YUNO_ADMIN_TOKEN || "yuno-admin-2026").trim();
}

function ensureLocalDb() {
  try {
    if (!fs.existsSync(DATA_DIR)) fs.mkdirSync(DATA_DIR, { recursive: true });
    if (!fs.existsSync(DB_FILE)) {
      fs.writeFileSync(
        DB_FILE,
        JSON.stringify({
          licenses: [],
          security_alerts: [],
          access_logs: [],
          relay_logs: [],
          updates: [
            { platform: "PC_WIN", version: "2.1.0", download_url: "", changelog: "Bản chuẩn YUNO Booking Auto PC", force_update: false, updated_at: nowStr() },
            { platform: "ANDROID_APK", version: "1.0.0", download_url: "", changelog: "Bản chuẩn YUNO Booking Companion APK", force_update: false, updated_at: nowStr() }
          ]
        }, null, 2),
        "utf-8"
      );
    }
  } catch (_) {}
}

let _memFallback = { licenses: [], security_alerts: [], access_logs: [], relay_logs: [] };

// In-memory TTL cache (20s) để tránh gọi trùng Google Apps Script liên tục (tăng tốc 5-10x)
const CACHE_TTL_MS = 20000;
const _cache = {
  licenses: { data: null, ts: 0 },
  logs: { data: null, ts: 0 },
  updates: { data: null, ts: 0 },
  devices: { data: null, ts: 0 },
};

function invalidateCache(which = "all") {
  if (which === "all" || which === "licenses") _cache.licenses.ts = 0;
  if (which === "all" || which === "logs") _cache.logs.ts = 0;
  if (which === "all" || which === "updates") _cache.updates.ts = 0;
  if (which === "all" || which === "devices") _cache.devices.ts = 0;
}

function readLocalDb() {
  try {
    ensureLocalDb();
    return JSON.parse(fs.readFileSync(DB_FILE, "utf-8"));
  } catch (_) {
    return _memFallback;
  }
}

function writeLocalDb(db) {
  _memFallback = db;
  try {
    ensureLocalDb();
    fs.writeFileSync(DB_FILE, JSON.stringify(db, null, 2), "utf-8");
  } catch (_) {}
}

async function callSheetApi(action, payload = {}) {
  const url = getSheetWebhookUrl();
  if (!url) return null;
  try {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ secret: getSheetSecret(), action, ...payload }),
      redirect: "follow",
    });
    if (!res.ok) return null;
    const text = await res.text();
    return JSON.parse(text);
  } catch (err) {
    console.error("[SheetStore] Error:", err.message);
    return null;
  }
}

function sendTelegramAsync(htmlText) {
  const token = (process.env.YUNO_ALERT_BOT_TOKEN || "").trim();
  const chatId = (process.env.YUNO_ALERT_CHAT_ID || "").trim();
  if (!token || !chatId) return;
  fetch(`https://api.telegram.org/bot${token}/sendMessage`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ chat_id: chatId, text: htmlText, parse_mode: "HTML" }),
  }).catch(() => {});
}

function generateKeyCode(prefix = "YUNO") {
  const hex = () => crypto.randomBytes(2).toString("hex").toUpperCase();
  return `${prefix}-${hex()}-${hex()}-${hex()}`;
}

function computeExpiryTs(plan) {
  const now = Math.floor(Date.now() / 1000);
  const p = String(plan || "30_DAYS").toUpperCase();
  if (p === "LIFETIME") return 0;
  if (p === "24_HOURS") return now + 86400;
  if (p === "7_DAYS") return now + 7 * 86400;
  if (p === "90_DAYS") return now + 90 * 86400;
  return now + 30 * 86400;
}

async function listLicenses(forceFresh = false) {
  if (!forceFresh && _cache.licenses.data && Date.now() - _cache.licenses.ts < CACHE_TTL_MS) {
    return _cache.licenses.data;
  }
  const remote = await callSheetApi("list_licenses");
  if (remote && Array.isArray(remote.licenses)) {
    _cache.licenses = { data: remote.licenses, ts: Date.now() };
    return remote.licenses;
  }
  return readLocalDb().licenses;
}

async function getLicense(key) {
  const clean = String(key || "").trim().toUpperCase();
  if (!clean) return null;
  const list = await listLicenses();
  return list.find((x) => String(x.key || "").toUpperCase() === clean) || null;
}

async function createLicense(input = {}) {
  const key = String(input.custom_key || "").trim().toUpperCase() || generateKeyCode();
  const plan = String(input.plan || "30_DAYS").toUpperCase();
  const rec = {
    key,
    customer_name: String(input.customer_name || "").trim(),
    plan,
    status: "active",
    is_active: true,
    hwid: "",
    bound_public_ip: "",
    bound_local_ip: "",
    device_name: "",
    max_devices: Number(input.max_devices || 4),
    max_slots: Number(input.max_slots || 4),
    strict_ip_lock: Boolean(input.strict_ip_lock),
    allow_update: input.allow_update !== undefined ? Boolean(input.allow_update) : true,
    expires_at: computeExpiryTs(plan),
    note: String(input.note || "").trim(),
    lock_reason: "",
    created_at: nowStr(),
    last_seen_at: "",
    bound_phones: "[]",
  };

  const remote = await callSheetApi("upsert_license", { license: rec });
  if (remote && remote.success) {
    if (Array.isArray(_cache.licenses.data)) {
      _cache.licenses.data = [rec, ..._cache.licenses.data.filter((x) => x.key !== key)];
      _cache.licenses.ts = Date.now();
    } else {
      invalidateCache("licenses");
    }
    return rec;
  }

  const db = readLocalDb();
  db.licenses = db.licenses.filter((x) => x.key !== key);
  db.licenses.unshift(rec);
  writeLocalDb(db);
  return rec;
}

async function updateLicense(key, patch = {}) {
  const existing = await getLicense(key);
  if (!existing) return null;
  const updated = { ...existing, ...patch, key: existing.key };

  const remote = await callSheetApi("upsert_license", { license: updated });
  if (remote && remote.success) {
    if (Array.isArray(_cache.licenses.data)) {
      _cache.licenses.data = _cache.licenses.data.map((x) => (x.key === existing.key ? updated : x));
      _cache.licenses.ts = Date.now();
    } else {
      invalidateCache("licenses");
    }
    return updated;
  }

  const db = readLocalDb();
  const idx = db.licenses.findIndex((x) => x.key === existing.key);
  if (idx >= 0) db.licenses[idx] = updated;
  else db.licenses.unshift(updated);
  writeLocalDb(db);
  return updated;
}

async function deleteLicense(key) {
  const clean = String(key || "").trim().toUpperCase();
  const remote = await callSheetApi("delete_license", { key: clean });
  if (remote && remote.success) {
    if (Array.isArray(_cache.licenses.data)) {
      _cache.licenses.data = _cache.licenses.data.filter((x) => String(x.key || "").toUpperCase() !== clean);
      _cache.licenses.ts = Date.now();
    } else {
      invalidateCache("licenses");
    }
    return true;
  }

  const db = readLocalDb();
  const before = db.licenses.length;
  db.licenses = db.licenses.filter((x) => String(x.key || "").toUpperCase() !== clean);
  writeLocalDb(db);
  return db.licenses.length < before;
}

async function addSecurityAlert(alertData) {
  const entry = {
    id: Date.now(),
    source: String(alertData.source || "PC_TOOL").toUpperCase(),
    key: String(alertData.key || ""),
    threat_type: String(alertData.threat_type || "TAMPER_DETECTED"),
    details: String(alertData.details || ""),
    hwid: String(alertData.hwid || ""),
    bound_hwid: String(alertData.bound_hwid || ""),
    public_ip: String(alertData.public_ip || ""),
    bound_public_ip: String(alertData.bound_public_ip || ""),
    local_ip: String(alertData.local_ip || ""),
    device_name: String(alertData.device_name || ""),
    geo_location: String(alertData.geo_location || ""),
    created_at: nowStr(),
  };

  sendTelegramAsync(
    `🚨 <b>YUNO [${entry.source}] ALERT — ${entry.threat_type}</b>\n` +
      `• Key: <code>${entry.key || "-"}</code>\n` +
      `• Chi tiết: ${entry.details}\n` +
      `• IP: <code>${entry.public_ip}</code> (Gốc: <code>${entry.bound_public_ip || "-"}</code>) · LAN: <code>${entry.local_ip}</code>\n` +
      `• HWID: <code>${entry.hwid}</code> · Máy: <code>${entry.device_name}</code>\n` +
      `• Thời gian: ${entry.created_at}`
  );

  const remote = await callSheetApi("append_alert", { alert: entry });
  if (remote && remote.success) return entry;

  const db = readLocalDb();
  db.security_alerts.unshift(entry);
  db.security_alerts = db.security_alerts.slice(0, 200);
  writeLocalDb(db);
  return entry;
}

async function addAccessLog(logData) {
  const entry = {
    id: Date.now(),
    key: String(logData.key || ""),
    event: String(logData.event || "ACCESS"),
    hwid: String(logData.hwid || ""),
    public_ip: String(logData.public_ip || ""),
    local_ip: String(logData.local_ip || ""),
    device_name: String(logData.device_name || ""),
    details: String(logData.details || "").slice(0, 300),
    created_at: nowStr(),
  };
  const remote = await callSheetApi("append_access_log", { log: entry });
  if (remote && remote.success) return entry;

  const db = readLocalDb();
  db.access_logs.unshift(entry);
  db.access_logs = db.access_logs.slice(0, 200);
  writeLocalDb(db);
  return entry;
}

async function addRelayLog(logData) {
  const entry = {
    id: Date.now(),
    direction: String(logData.direction || ""),
    device_id: String(logData.device_id || ""),
    action: String(logData.action || ""),
    status: String(logData.status || ""),
    payload_summary: String(logData.payload_summary || "").slice(0, 400),
    created_at: nowStr(),
  };
  const remote = await callSheetApi("append_relay_log", { log: entry });
  if (remote && remote.success) return entry;

  const db = readLocalDb();
  db.relay_logs.unshift(entry);
  db.relay_logs = db.relay_logs.slice(0, 200);
  writeLocalDb(db);
  return entry;
}

async function getLogs(limit = 80, forceFresh = false) {
  if (!forceFresh && _cache.logs.data && Date.now() - _cache.logs.ts < CACHE_TTL_MS) {
    return _cache.logs.data;
  }
  const remote = await callSheetApi("get_logs", { limit });
  if (remote && remote.success) {
    const out = {
      security_alerts: remote.security_alerts || [],
      access_logs: remote.access_logs || [],
      relay_logs: remote.relay_logs || [],
    };
    _cache.logs = { data: out, ts: Date.now() };
    return out;
  }
  const db = readLocalDb();
  return {
    security_alerts: (db.security_alerts || []).slice(0, limit),
    access_logs: (db.access_logs || []).slice(0, limit),
    relay_logs: (db.relay_logs || []).slice(0, limit),
  };
}

async function getUpdates(forceFresh = false) {
  if (!forceFresh && _cache.updates.data && Date.now() - _cache.updates.ts < CACHE_TTL_MS) {
    return _cache.updates.data;
  }
  const remote = await callSheetApi("get_updates");
  if (remote && Array.isArray(remote.updates)) {
    _cache.updates = { data: remote.updates, ts: Date.now() };
    return remote.updates;
  }
  const db = readLocalDb();
  return db.updates || [
    { platform: "PC_WIN", version: "2.1.0", download_url: "", changelog: "Bản chuẩn PC", force_update: false, updated_at: "" },
    { platform: "ANDROID_APK", version: "1.0.0", download_url: "", changelog: "Bản chuẩn APK", force_update: false, updated_at: "" },
  ];
}

async function upsertUpdate(u) {
  const entry = {
    platform: String(u.platform || "PC_WIN").toUpperCase(),
    version: String(u.version || "1.0.0").trim(),
    download_url: String(u.download_url || "").trim(),
    changelog: String(u.changelog || "").trim(),
    force_update: Boolean(u.force_update),
    updated_at: nowStr(),
  };
  const remote = await callSheetApi("upsert_update", { update: entry });
  if (remote && remote.success) {
    invalidateCache("updates");
    return entry;
  }

  const db = readLocalDb();
  if (!Array.isArray(db.updates)) db.updates = [];
  const idx = db.updates.findIndex((x) => String(x.platform).toUpperCase() === entry.platform);
  if (idx >= 0) db.updates[idx] = entry;
  else db.updates.push(entry);
  writeLocalDb(db);
  return entry;
}

async function upsertDeviceCloud(device) {
  invalidateCache("devices");
  const remote = await callSheetApi("upsert_device", { device });
  return Boolean(remote && remote.success);
}

async function listDevicesCloud(forceFresh = false) {
  if (!forceFresh && _cache.devices.data && Date.now() - _cache.devices.ts < 8000) {
    return _cache.devices.data;
  }
  const remote = await callSheetApi("list_devices");
  if (remote && Array.isArray(remote.devices)) {
    _cache.devices = { data: remote.devices, ts: Date.now() };
    return remote.devices;
  }
  return null;
}

async function queueDeviceCommandCloud(deviceId, command) {
  const remote = await callSheetApi("queue_device_cmd", { device_id: deviceId || "*", command });
  return Boolean(remote && remote.success);
}

async function popDeviceCommandCloud(deviceId) {
  const remote = await callSheetApi("pop_device_cmd", { device_id: deviceId });
  if (remote && remote.success && remote.has_command && remote.command) {
    return remote.command;
  }
  return null;
}

module.exports = {
  nowStr,
  getSheetWebhookUrl,
  computeExpiryTs,
  listLicenses,
  getLicense,
  createLicense,
  updateLicense,
  deleteLicense,
  addSecurityAlert,
  addAccessLog,
  addRelayLog,
  getLogs,
  getUpdates,
  upsertUpdate,
  upsertDeviceCloud,
  listDevicesCloud,
  queueDeviceCommandCloud,
  popDeviceCommandCloud,
};

