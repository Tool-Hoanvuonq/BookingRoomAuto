const DEFAULT_SERVER = "https://server-my-vinpearl.vercel.app";

const chkEnabled = document.getElementById("chkEnabled");
const inpKey = document.getElementById("inpKey");
const inpEmail = document.getElementById("inpEmail");
const inpServer = document.getElementById("inpServer");
const btnSave = document.getElementById("btnSave");
const btnTest = document.getElementById("btnTest");
const statusBox = document.getElementById("statusBox");
const logBox = document.getElementById("logBox");

function renderLogs(logs) {
  logBox.innerHTML = "";
  if (!Array.isArray(logs) || logs.length === 0) {
    logBox.innerHTML = '<div class="log-item">Chưa có sự kiện OTP nào.</div>';
    return;
  }
  for (const item of logs.slice(0, 15)) {
    const div = document.createElement("div");
    div.className = `log-item log-${item.level || "info"}`;
    div.textContent = `[${item.ts || ""}] ${item.msg || ""}`;
    logBox.appendChild(div);
  }
}

async function loadState() {
  const cfg = await chrome.storage.local.get({
    serverUrl: DEFAULT_SERVER,
    licenseKey: "",
    boundEmail: "",
    enabled: true,
    lastLogs: [],
  });
  chkEnabled.checked = Boolean(cfg.enabled);
  inpKey.value = cfg.licenseKey || "";
  inpEmail.value = cfg.boundEmail || "";
  inpServer.value = cfg.serverUrl || DEFAULT_SERVER;
  renderLogs(cfg.lastLogs);
}

btnSave.addEventListener("click", async () => {
  const key = inpKey.value.trim().toUpperCase();
  const serverUrl = (inpServer.value.trim() || DEFAULT_SERVER).replace(/\/+$/, "");
  const boundEmail = inpEmail.value.trim().toLowerCase();
  const enabled = chkEnabled.checked;

  await chrome.storage.local.set({
    licenseKey: key,
    serverUrl,
    boundEmail,
    enabled,
  });

  statusBox.textContent = key
    ? `✓ Đã lưu Key ${key}. Đang đồng bộ Server...`
    : "⚠ Đã lưu, nhưng bạn chưa nhập License Key!";

  chrome.runtime.sendMessage({ type: "MANUAL_POLL_NOW" }, () => {
    setTimeout(loadState, 600);
  });
});

btnTest.addEventListener("click", () => {
  statusBox.textContent = "Đang quét thử tab Gmail / Yahoo đang mở...";
  chrome.runtime.sendMessage({ type: "TEST_READ_ACTIVE_TAB" }, (res) => {
    if (!res || !res.ok) {
      statusBox.textContent = `✖ ${(res && res.error) || "Không đọc được tab hiện tại."}`;
      return;
    }
    const otpTxt = res.otp ? `OTP thấy gần nhất: ${res.otp} (${res.source})` : "chưa thấy OTP Vinpearl mới";
    statusBox.textContent = `✓ Email: ${res.email} | Thư Vinpearl: ${res.rowsFound} | ${otpTxt}`;
  });
});

loadState();

