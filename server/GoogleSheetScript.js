/**
 * =========================================================================
 * ⚡ YUNO BOOKING AUTO — GOOGLE APPS SCRIPT DATABASE (4 SHEETS CHUẨN VERCEL)
 * =========================================================================
 * Tự động tạo & định dạng 4 bảng trên Google Sheet + làm API Database miễn phí 100% cho Vercel Node.js:
 * 1. Licenses        : Quản lý Key, 1 Key = 1 HWID + 1 IP, gói cước, khóa cứng IP.
 * 2. Security_Alerts : Cảnh báo chống crack, chia sẻ tool sang máy khác, đổi IP, tamper APK.
 * 3. Access_Logs     : Nhật ký mở tool, kích hoạt key, heartbeat.
 * 4. Relay_Logs      : Nhật ký tín hiệu PC -> Server -> Phone.
 *
 * HƯỚNG DẪN CÀI TRONG 30 GIÂY:
 * 1. Tạo 1 Google Sheet mới -> Extensions (Tiện ích mở rộng) -> Apps Script.
 * 2. Xóa hết code mẫu, dán toàn bộ file này vào -> đặt SECRET_TOKEN giống YUNO_ADMIN_TOKEN trên Vercel -> Save.
 * 3. Chạy hàm `setupAllSheets` 1 lần (cấp quyền) -> 4 Sheet sẽ tự tạo & kẻ khung đẹp ngay lập tức.
 * 4. Bấm Deploy (Triển khai) -> New deployment -> Web app:
 *    - Execute as: Me
 *    - Who has access: Anyone
 *    -> Copy URL Web App dán vào biến môi trường GOOGLE_SHEET_WEBHOOK_URL trên Vercel là XONG!
 * =========================================================================
 */

const SECRET_TOKEN = "yuno-admin-2026";

const TAB_LICENSES = "Licenses";
const TAB_ALERTS = "Security_Alerts";
const TAB_ACCESS = "Access_Logs";
const TAB_RELAY = "Relay_Logs";
const TAB_UPDATES = "App_Updates";

const LICENSE_COLS = [
  "key", "customer_name", "plan", "status", "is_active",
  "hwid", "bound_public_ip", "bound_local_ip", "device_name",
  "max_devices", "max_slots", "strict_ip_lock", "allow_update",
  "expires_at", "note", "lock_reason", "created_at", "last_seen_at"
];

const ALERT_COLS = [
  "id", "created_at", "source", "threat_type", "key", "public_ip",
  "bound_public_ip", "local_ip", "hwid", "bound_hwid",
  "device_name", "geo_location", "details"
];

const UPDATE_COLS = [
  "platform", "version", "download_url", "changelog", "force_update", "updated_at"
];

const ACCESS_COLS = [
  "id", "created_at", "key", "event", "public_ip",
  "local_ip", "hwid", "device_name", "details"
];

const RELAY_COLS = [
  "id", "created_at", "direction", "device_id", "action",
  "status", "payload_summary"
];

function onOpen() {
  try {
    SpreadsheetApp.getUi()
      .createMenu("⚡ Yuno Booking Admin")
      .addItem("🎨 Tạo & Định Dạng 4 Sheet Chuẩn", "setupAllSheets")
      .addToUi();
  } catch (e) {}
}

function getOrInitSheet(name, headers, headerBg) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(name);
  if (!sh) sh = ss.insertSheet(name);
  if (sh.getLastRow() === 0) {
    sh.appendRow(headers);
  }
  const hdrRange = sh.getRange(1, 1, 1, headers.length);
  hdrRange.setValues([headers]);
  hdrRange.setBackground(headerBg || "#18181B");
  hdrRange.setFontColor("#FAFAFA");
  hdrRange.setFontWeight("bold");
  sh.setFrozenRows(1);
  sh.autoResizeColumns(1, headers.length);
  return sh;
}

function setupAllSheets() {
  getOrInitSheet(TAB_LICENSES, LICENSE_COLS, "#18181B");
  getOrInitSheet(TAB_ALERTS, ALERT_COLS, "#7F1D1D");
  getOrInitSheet(TAB_ACCESS, ACCESS_COLS, "#0C4A6E");
  getOrInitSheet(TAB_RELAY, RELAY_COLS, "#14532D");
  const shUp = getOrInitSheet(TAB_UPDATES, UPDATE_COLS, "#7C2D12");
  if (shUp.getLastRow() < 2) {
    shUp.appendRow(["PC_WIN", "2.1.0", "", "Phiên bản chuẩn YUNO Booking Auto PC", false, ""]);
    shUp.appendRow(["ANDROID_APK", "1.0.0", "", "Phiên bản chuẩn YUNO Booking Companion APK", false, ""]);
  }
  try {
    SpreadsheetApp.getUi().alert("✅ Đã tạo & định dạng xong 5 Sheet chuẩn YUNO TECH:\n- Licenses (Key + allow_update)\n- Security_Alerts (Crack PC & Android App)\n- Access_Logs\n- Relay_Logs\n- App_Updates (Cập nhật PC & APK)");
  } catch (e) {
    Logger.log("Setup 5 sheets OK");
  }
}

function jsonOut(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function sheetToObjects(sh, cols) {
  const last = sh.getLastRow();
  if (last < 2) return [];
  const rows = sh.getRange(2, 1, last - 1, cols.length).getValues();
  return rows
    .filter((r) => r.some((v) => v !== "" && v !== null))
    .map((r) => {
      const o = {};
      cols.forEach((c, i) => {
        let v = r[i];
        if (c === "is_active" || c === "strict_ip_lock" || c === "allow_update" || c === "force_update") {
          v = v === true || String(v).toLowerCase() === "true" || v === 1;
        } else if (c === "max_devices" || c === "max_slots" || c === "expires_at") {
          v = Number(v || 0);
        }
        o[c] = v === null || v === undefined ? "" : v;
      });
      return o;
    });
}

function doGet() {
  return jsonOut({ status: "ok", app: "YUNO Booking Google Sheets DB" });
}

function doPost(e) {
  try {
    const body = JSON.parse(e.postData.contents || "{}");
    if (String(body.secret || "") !== SECRET_TOKEN) {
      return jsonOut({ success: false, error: "Unauthorized" });
    }
    const action = body.action;

    if (action === "list_licenses") {
      const sh = getOrInitSheet(TAB_LICENSES, LICENSE_COLS, "#18181B");
      return jsonOut({ success: true, licenses: sheetToObjects(sh, LICENSE_COLS).reverse() });
    }

    if (action === "upsert_license") {
      const sh = getOrInitSheet(TAB_LICENSES, LICENSE_COLS, "#18181B");
      const lic = body.license || {};
      const rowVals = LICENSE_COLS.map((c) => (lic[c] === undefined ? "" : lic[c]));
      const last = sh.getLastRow();
      if (last >= 2) {
        const keys = sh.getRange(2, 1, last - 1, 1).getValues();
        for (let i = 0; i < keys.length; i++) {
          if (String(keys[i][0]).toUpperCase() === String(lic.key || "").toUpperCase()) {
            sh.getRange(i + 2, 1, 1, LICENSE_COLS.length).setValues([rowVals]);
            return jsonOut({ success: true, updated: true });
          }
        }
      }
      sh.appendRow(rowVals);
      return jsonOut({ success: true, inserted: true });
    }

    if (action === "delete_license") {
      const sh = getOrInitSheet(TAB_LICENSES, LICENSE_COLS, "#18181B");
      const target = String(body.key || "").toUpperCase();
      const last = sh.getLastRow();
      if (last >= 2) {
        const keys = sh.getRange(2, 1, last - 1, 1).getValues();
        for (let i = keys.length - 1; i >= 0; i--) {
          if (String(keys[i][0]).toUpperCase() === target) {
            sh.deleteRow(i + 2);
            return jsonOut({ success: true });
          }
        }
      }
      return jsonOut({ success: false });
    }

    if (action === "append_alert") {
      const sh = getOrInitSheet(TAB_ALERTS, ALERT_COLS, "#7F1D1D");
      const a = body.alert || {};
      sh.appendRow(ALERT_COLS.map((c) => (a[c] === undefined ? "" : a[c])));
      return jsonOut({ success: true });
    }

    if (action === "append_access_log") {
      const sh = getOrInitSheet(TAB_ACCESS, ACCESS_COLS, "#0C4A6E");
      const l = body.log || {};
      sh.appendRow(ACCESS_COLS.map((c) => (l[c] === undefined ? "" : l[c])));
      return jsonOut({ success: true });
    }

    if (action === "append_relay_log") {
      const sh = getOrInitSheet(TAB_RELAY, RELAY_COLS, "#14532D");
      const r = body.log || {};
      sh.appendRow(RELAY_COLS.map((c) => (r[c] === undefined ? "" : r[c])));
      return jsonOut({ success: true });
    }

    if (action === "get_logs") {
      const lim = Number(body.limit || 80);
      const alerts = sheetToObjects(getOrInitSheet(TAB_ALERTS, ALERT_COLS, "#7F1D1D"), ALERT_COLS).reverse().slice(0, lim);
      const access = sheetToObjects(getOrInitSheet(TAB_ACCESS, ACCESS_COLS, "#0C4A6E"), ACCESS_COLS).reverse().slice(0, lim);
      const relay = sheetToObjects(getOrInitSheet(TAB_RELAY, RELAY_COLS, "#14532D"), RELAY_COLS).reverse().slice(0, lim);
      return jsonOut({ success: true, security_alerts: alerts, access_logs: access, relay_logs: relay });
    }

    if (action === "get_updates") {
      const sh = getOrInitSheet(TAB_UPDATES, UPDATE_COLS, "#7C2D12");
      return jsonOut({ success: true, updates: sheetToObjects(sh, UPDATE_COLS) });
    }

    if (action === "upsert_update") {
      const sh = getOrInitSheet(TAB_UPDATES, UPDATE_COLS, "#7C2D12");
      const u = body.update || {};
      const rowVals = UPDATE_COLS.map((c) => (u[c] === undefined ? "" : u[c]));
      const last = sh.getLastRow();
      if (last >= 2) {
        const plats = sh.getRange(2, 1, last - 1, 1).getValues();
        for (let i = 0; i < plats.length; i++) {
          if (String(plats[i][0]).toUpperCase() === String(u.platform || "").toUpperCase()) {
            sh.getRange(i + 2, 1, 1, UPDATE_COLS.length).setValues([rowVals]);
            return jsonOut({ success: true, updated: true });
          }
        }
      }
      sh.appendRow(rowVals);
      return jsonOut({ success: true, inserted: true });
    }

    return jsonOut({ success: false, error: "Unknown action" });
  } catch (err) {
    return jsonOut({ success: false, error: String(err) });
  }
}

