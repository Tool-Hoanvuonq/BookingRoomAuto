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
const TAB_DEVICES = "Devices";

const LICENSE_COLS = [
  "key", "customer_name", "plan", "status", "is_active",
  "hwid", "bound_public_ip", "bound_local_ip", "device_name",
  "max_devices", "max_slots", "strict_ip_lock", "allow_update",
  "expires_at", "note", "lock_reason", "created_at", "last_seen_at",
  "bound_phones"
];

const DEVICE_COLS = [
  "device_id", "license_key", "android_id", "device_name", "os_type",
  "cloned_app_name", "installed_slots", "total_slots", "accessibility_ok",
  "shizuku_ok", "battery_pct", "screen_state", "proxy_ip", "last_seen", "pending_cmd"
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

const COL_WIDTHS = {
  key: 195, customer_name: 170, plan: 105, status: 95, is_active: 90,
  hwid: 210, bound_public_ip: 145, bound_local_ip: 135, device_name: 175,
  max_devices: 105, max_slots: 95, strict_ip_lock: 115, allow_update: 110,
  expires_at: 120, note: 185, lock_reason: 195, created_at: 165, last_seen_at: 165,
  id: 130, source: 125, threat_type: 195, bound_hwid: 205, geo_location: 160,
  details: 340, event: 145, direction: 145, device_id: 140, action: 175,
  payload_summary: 340, platform: 135, version: 105, download_url: 300,
  changelog: 280, force_update: 110, updated_at: 165, bound_phones: 280,
  license_key: 185, android_id: 165, os_type: 120, cloned_app_name: 150,
  installed_slots: 100, total_slots: 90, accessibility_ok: 110, shizuku_ok: 100,
  battery_pct: 90, screen_state: 130, proxy_ip: 140, last_seen: 120, pending_cmd: 240
};

const CENTER_COLS = new Set([
  "plan", "status", "is_active", "max_devices", "max_slots",
  "strict_ip_lock", "allow_update", "source", "force_update", "platform", "version"
]);

function onOpen() {
  try {
    SpreadsheetApp.getUi()
      .createMenu("⚡ Yuno Booking Admin")
      .addItem("🎨 Định Dạng Đẹp 5 Sheet Chuẩn", "setupAllSheets")
      .addToUi();
  } catch (e) {}
}

function getOrInitSheet(name, headers, headerBg, applyFullStyle) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(name);
  if (!sh) sh = ss.insertSheet(name);
  if (sh.getLastRow() === 0) {
    sh.appendRow(headers);
    applyFullStyle = true;
  }
  if (applyFullStyle) {
    formatSheetPro(sh, headers, headerBg);
  }
  return sh;
}

function formatSheetPro(sh, headers, headerBg) {
  const numCols = headers.length;
  const maxRows = Math.max(sh.getMaxRows(), 50);

  // 1. Header row đẹp: nền mượt, chữ trắng đậm, căn giữa, cao 36px
  const hdrRange = sh.getRange(1, 1, 1, numCols);
  hdrRange.setValues([headers]);
  hdrRange.setBackground(headerBg || "#1E293B");
  hdrRange.setFontColor("#F8FAFC");
  hdrRange.setFontFamily("Inter");
  hdrRange.setFontSize(10);
  hdrRange.setFontWeight("bold");
  hdrRange.setHorizontalAlignment("center");
  hdrRange.setVerticalAlignment("middle");
  hdrRange.setWrapStrategy(SpreadsheetApp.WrapStrategy.CLIP);
  sh.setRowHeight(1, 36);
  sh.setFrozenRows(1);

  // 2. Độ rộng từng cột chuẩn, không bao giờ bị dính chữ
  headers.forEach((colName, idx) => {
    sh.setColumnWidth(idx + 1, COL_WIDTHS[colName] || 140);
  });

  // 3. Định dạng vùng dữ liệu (dòng 2 -> 50+): font sạch, cao 28px, viền mảnh, căn lề chuẩn
  const dataRange = sh.getRange(2, 1, maxRows - 1, numCols);
  dataRange.setFontFamily("Inter");
  dataRange.setFontSize(10);
  dataRange.setFontColor("#0F172A");
  dataRange.setVerticalAlignment("middle");
  dataRange.setWrapStrategy(SpreadsheetApp.WrapStrategy.CLIP);
  dataRange.setBorder(true, true, true, true, true, true, "#E2E8F0", SpreadsheetApp.BorderStyle.SOLID);
  sh.setRowHeights(2, Math.min(maxRows - 1, 80), 28);

  headers.forEach((colName, idx) => {
    const colRange = sh.getRange(2, idx + 1, maxRows - 1, 1);
    colRange.setHorizontalAlignment(CENTER_COLS.has(colName) ? "center" : "left");
    if (colName === "key" || colName === "hwid" || colName === "bound_public_ip" || colName === "bound_local_ip") {
      colRange.setFontFamily("Roboto Mono");
    }
    if (colName === "details" || colName === "note" || colName === "payload_summary") {
      colRange.setWrapStrategy(SpreadsheetApp.WrapStrategy.WRAP);
    }
  });

  // 4. Zebra striping nhẹ (trắng / xám xanh rất nhạt)
  sh.getBandings().forEach((b) => b.remove());
  sh.getRange(1, 1, maxRows, numCols)
    .applyRowBanding(SpreadsheetApp.BandingTheme.LIGHT_GREY, true, false)
    .setHeaderRowColor(headerBg || "#1E293B")
    .setFirstRowColor("#FFFFFF")
    .setSecondRowColor("#F8FAFC");

  // 5. Tô màu tự động trạng thái active / locked / TRUE / FALSE / ANDROID_APP
  const rules = [
    SpreadsheetApp.newConditionalFormatRule()
      .whenTextEqualTo("active").setBackground("#DCFCE7").setFontColor("#166534").setBold(true)
      .setRanges([dataRange]).build(),
    SpreadsheetApp.newConditionalFormatRule()
      .whenTextEqualTo("locked").setBackground("#FEE2E2").setFontColor("#991B1B").setBold(true)
      .setRanges([dataRange]).build(),
    SpreadsheetApp.newConditionalFormatRule()
      .whenTextEqualTo("TRUE").setBackground("#DCFCE7").setFontColor("#166534").setBold(true)
      .setRanges([dataRange]).build(),
    SpreadsheetApp.newConditionalFormatRule()
      .whenTextEqualTo("FALSE").setBackground("#F1F5F9").setFontColor("#64748B")
      .setRanges([dataRange]).build(),
    SpreadsheetApp.newConditionalFormatRule()
      .whenTextEqualTo("ANDROID_APP").setBackground("#FEF3C7").setFontColor("#92400E").setBold(true)
      .setRanges([dataRange]).build(),
  ];
  sh.setConditionalFormatRules(rules);

  // Xóa cột thừa bên phải cho bảng gọn gàng
  if (sh.getMaxColumns() > numCols) {
    sh.deleteColumns(numCols + 1, sh.getMaxColumns() - numCols);
  }
}

function setupAllSheets() {
  getOrInitSheet(TAB_LICENSES, LICENSE_COLS, "#1E293B", true);
  getOrInitSheet(TAB_ALERTS, ALERT_COLS, "#991B1B", true);
  getOrInitSheet(TAB_ACCESS, ACCESS_COLS, "#0F4C81", true);
  getOrInitSheet(TAB_RELAY, RELAY_COLS, "#166534", true);
  const shUp = getOrInitSheet(TAB_UPDATES, UPDATE_COLS, "#C2410C", true);
  if (shUp.getLastRow() < 2) {
    shUp.appendRow(["PC_WIN", "'2.1.0", "", "Phiên bản chuẩn YUNO Booking Auto PC", false, ""]);
    shUp.appendRow(["ANDROID_APK", "'1.0.0", "", "Phiên bản chuẩn YUNO Booking Companion APK", false, ""]);
  }
  getOrInitSheet(TAB_DEVICES, DEVICE_COLS, "#0369A1", true);
  try {
    SpreadsheetApp.getUi().alert("✅ Đã định dạng đẹp cả 6 Sheet chuẩn YUNO TECH:\n- Licenses\n- Security_Alerts\n- Access_Logs\n- Relay_Logs\n- App_Updates\n- Devices");
  } catch (e) {
    Logger.log("Setup 6 sheets OK");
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
        if (c === "is_active" || c === "strict_ip_lock" || c === "allow_update" || c === "force_update" || c === "accessibility_ok" || c === "shizuku_ok") {
          v = v === true || String(v).toLowerCase() === "true" || v === 1;
        } else if (c === "max_devices" || c === "max_slots" || c === "expires_at" || c === "installed_slots" || c === "total_slots" || c === "battery_pct" || c === "last_seen") {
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

    if (action === "upsert_device") {
      const sh = getOrInitSheet(TAB_DEVICES, DEVICE_COLS, "#0369A1");
      const d = body.device || {};
      const devId = String(d.device_id || "").trim();
      if (!devId) return jsonOut({ success: false, error: "missing device_id" });
      const last = sh.getLastRow();
      if (last >= 2) {
        const ids = sh.getRange(2, 1, last - 1, 1).getValues();
        for (let i = 0; i < ids.length; i++) {
          if (String(ids[i][0]).trim() === devId) {
            const existingCmd = sh.getRange(i + 2, DEVICE_COLS.length).getValue();
            const rowVals = DEVICE_COLS.map((c) => (c === "pending_cmd" ? (existingCmd || "") : (d[c] === undefined ? "" : d[c])));
            sh.getRange(i + 2, 1, 1, DEVICE_COLS.length).setValues([rowVals]);
            return jsonOut({ success: true, updated: true });
          }
        }
      }
      const rowVals = DEVICE_COLS.map((c) => (c === "pending_cmd" ? "" : (d[c] === undefined ? "" : d[c])));
      sh.appendRow(rowVals);
      return jsonOut({ success: true, inserted: true });
    }

    if (action === "list_devices") {
      const sh = getOrInitSheet(TAB_DEVICES, DEVICE_COLS, "#0369A1");
      return jsonOut({ success: true, devices: sheetToObjects(sh, DEVICE_COLS) });
    }

    if (action === "queue_device_cmd") {
      const sh = getOrInitSheet(TAB_DEVICES, DEVICE_COLS, "#0369A1");
      const targetId = String(body.device_id || "").trim();
      const cmdJson = JSON.stringify(body.command || {});
      const last = sh.getLastRow();
      let matched = 0;
      if (last >= 2) {
        const ids = sh.getRange(2, 1, last - 1, 1).getValues();
        for (let i = 0; i < ids.length; i++) {
          const curId = String(ids[i][0]).trim();
          if (!targetId || targetId === "*" || curId === targetId) {
            sh.getRange(i + 2, DEVICE_COLS.length).setValue(cmdJson);
            matched++;
          }
        }
      }
      if (matched === 0 && targetId && targetId !== "*") {
        const rowVals = DEVICE_COLS.map((c) => {
          if (c === "device_id") return targetId;
          if (c === "pending_cmd") return cmdJson;
          return "";
        });
        sh.appendRow(rowVals);
        matched = 1;
      }
      return jsonOut({ success: true, matched });
    }

    if (action === "pop_device_cmd") {
      const sh = getOrInitSheet(TAB_DEVICES, DEVICE_COLS, "#0369A1");
      const devId = String(body.device_id || "").trim();
      const last = sh.getLastRow();
      if (last >= 2 && devId) {
        const rows = sh.getRange(2, 1, last - 1, DEVICE_COLS.length).getValues();
        for (let i = 0; i < rows.length; i++) {
          if (String(rows[i][0]).trim() === devId) {
            const rawCmd = String(rows[i][DEVICE_COLS.length - 1] || "").trim();
            sh.getRange(i + 2, DEVICE_COLS.indexOf("last_seen") + 1).setValue(Math.floor(Date.now() / 1000));
            if (rawCmd) {
              sh.getRange(i + 2, DEVICE_COLS.length).setValue("");
              try {
                return jsonOut({ success: true, has_command: true, command: JSON.parse(rawCmd) });
              } catch (e) {
                return jsonOut({ success: true, has_command: false });
              }
            }
            return jsonOut({ success: true, has_command: false });
          }
        }
      }
      return jsonOut({ success: true, has_command: false });
    }

    return jsonOut({ success: false, error: "Unknown action" });
  } catch (err) {
    return jsonOut({ success: false, error: String(err) });
  }
}

