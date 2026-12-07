package com.hoanvuonq.bookingmobile

import android.app.AlertDialog
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.AdapterView
import android.widget.BaseAdapter
import android.widget.Button
import android.widget.EditText
import android.widget.ImageView
import android.widget.Spinner
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.appcompat.app.AppCompatDelegate
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import com.hoanvuonq.bookingmobile.accessibility.MyVinpearlAccessibilityService
import com.hoanvuonq.bookingmobile.bridge.BridgePollerService
import com.hoanvuonq.bookingmobile.overlay.FloatingBubbleService
import com.hoanvuonq.bookingmobile.profile.InstalledAppOption
import com.hoanvuonq.bookingmobile.profile.ShizukuCloneHelper
import com.hoanvuonq.bookingmobile.profile.WorkProfileManager
import com.hoanvuonq.bookingmobile.window.MultiWindowLauncher
import com.hoanvuonq.bookingmobile.window.SplitMode
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

class MainActivity : AppCompatActivity() {

    companion object {
        @Volatile var foregroundActivity: MainActivity? = null
    }

    private lateinit var spTargetApp: Spinner
    private lateinit var edDeviceId: EditText
    private lateinit var tvServerConnStatus: TextView
    private lateinit var tvBadgeShizuku: TextView
    private lateinit var tvBadgeAcc: TextView
    private lateinit var tvBadgeBridge: TextView
    private lateinit var slotChips: List<TextView>
    private lateinit var tvLog: TextView
    private var appOptions: List<InstalledAppOption> = emptyList()
    private var selectedPackage: String = WorkProfileManager.PKG_MYVINPEARL
    private var hiddenServerUrl: String = "http://192.168.100.27:8765"
    private val prefs by lazy { getSharedPreferences("booking_companion", MODE_PRIVATE) }

    override fun onCreate(savedInstanceState: Bundle?) {
        AppCompatDelegate.setDefaultNightMode(AppCompatDelegate.MODE_NIGHT_YES)
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        // Tự động chừa tai thỏ / thanh trạng thái / thanh điều hướng trên mọi máy Android 8 -> 15
        val rootContent = findViewById<View>(R.id.rootContent)
        val basePadH = (16 * resources.displayMetrics.density).toInt()
        val basePadV = (14 * resources.displayMetrics.density).toInt()
        ViewCompat.setOnApplyWindowInsetsListener(rootContent) { v, insets ->
            val sys = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            v.setPadding(basePadH + sys.left, basePadV + sys.top, basePadH + sys.right, basePadV + sys.bottom)
            insets
        }

        spTargetApp = findViewById(R.id.spTargetApp)
        edDeviceId = findViewById(R.id.edDeviceId)
        tvServerConnStatus = findViewById(R.id.tvServerConnStatus)
        tvBadgeShizuku = findViewById(R.id.tvBadgeShizuku)
        tvBadgeAcc = findViewById(R.id.tvBadgeAcc)
        tvBadgeBridge = findViewById(R.id.tvBadgeBridge)
        slotChips = listOf(
            findViewById(R.id.tvSlot1),
            findViewById(R.id.tvSlot2),
            findViewById(R.id.tvSlot3),
            findViewById(R.id.tvSlot4)
        )
        tvLog = findViewById(R.id.tvLog)

        edDeviceId.setText(prefs.getString("device_id", "SamsungNo1"))
        hiddenServerUrl = prefs.getString("server_url", "http://192.168.100.27:8765")
            ?.takeIf { it.isNotBlank() } ?: "http://192.168.100.27:8765"
        selectedPackage = prefs.getString("target_package", WorkProfileManager.PKG_MYVINPEARL)
            ?: WorkProfileManager.PKG_MYVINPEARL

        // Nhấn giữ badge "v1.0 PRO" để mở cấu hình Server nội bộ (ẩn hoàn toàn khỏi khách)
        findViewById<TextView>(R.id.tvVersionBadge).setOnLongClickListener {
            showHiddenServerDialog()
            true
        }

        // Copy Log & Gửi Log về Server để Admin hỗ trợ fix bug
        findViewById<TextView>(R.id.btnCopyLog).setOnClickListener {
            val cm = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
            cm.setPrimaryClip(ClipData.newPlainText("YUNO_LOG", tvLog.text.toString()))
            Toast.makeText(this, "Đã copy toàn bộ log!", Toast.LENGTH_SHORT).show()
        }

        findViewById<TextView>(R.id.btnSendLog).setOnClickListener {
            val devId = edDeviceId.text.toString().trim().ifEmpty { "SamsungNo1" }
            BridgePollerService.sendDebugLogToServer(hiddenServerUrl, devId, tvLog.text.toString()) { ok ->
                runOnUiThread {
                    Toast.makeText(
                        this,
                        if (ok) "Đã gửi log lỗi về Server hỗ trợ!" else "Chưa gửi được — kiểm tra kết nối Server.",
                        Toast.LENGTH_SHORT
                    ).show()
                }
            }
        }

        loadAppPicker()

        // --- Khối 1: Chọn App có Icon & Nhân bản ---
        findViewById<Button>(R.id.btnClone4Shizuku).setOnClickListener {
            if (!ShizukuCloneHelper.isBinderAlive()) {
                val msg = "Chưa bật Shizuku — hãy mở Shizuku rồi thử lại!"
                Toast.makeText(this, msg, Toast.LENGTH_LONG).show()
                appendLog("⚠ $msg")
                return@setOnClickListener
            }
            ShizukuCloneHelper.cloneAppToFourProfiles(selectedPackage) { logMsg ->
                appendLog(logMsg)
                runOnUiThread {
                    refreshProfiles()
                    BridgePollerService.triggerHeartbeatNow()
                }
            }
        }

        findViewById<Button>(R.id.btnCreateWorkProfile).setOnClickListener {
            val (_, msg) = WorkProfileManager.requestCreateWorkProfile(this)
            Toast.makeText(this, msg, Toast.LENGTH_SHORT).show()
            appendLog(msg)
        }

        findViewById<TextView>(R.id.btnRefreshProfiles).setOnClickListener {
            loadAppPicker()
            refreshProfiles()
            Toast.makeText(this, "Đã quét lại danh sách app", Toast.LENGTH_SHORT).show()
        }

        // --- Khối 2: Chia màn & Đóng tất cả App ---
        findViewById<Button>(R.id.btnSplitGrid).setOnClickListener {
            MultiWindowLauncher.launchAllInSplitWindows(this, selectedPackage, SplitMode.GRID_FREEFORM) { logMsg ->
                appendLog(logMsg)
            }
        }

        findViewById<Button>(R.id.btnSplit2).setOnClickListener {
            MultiWindowLauncher.launchAllInSplitWindows(this, selectedPackage, SplitMode.SPLIT_2_VERTICAL) { logMsg ->
                appendLog(logMsg)
            }
        }

        findViewById<Button>(R.id.btnCloseAllApps).setOnClickListener {
            val ok = ShizukuCloneHelper.closeAllInstances(selectedPackage) { logMsg ->
                appendLog(logMsg)
            }
            val msg = if (ok) "Đang đóng toàn bộ bản $selectedPackage..." else "Cần bật Shizuku để ép đóng tất cả bản — bấm nút Đóng trên Bong bóng để thu gọn."
            Toast.makeText(this, msg, Toast.LENGTH_SHORT).show()
            appendLog(msg)
        }

        findViewById<Button>(R.id.btnBubble).setOnClickListener {
            if (!Settings.canDrawOverlays(this)) {
                val intent = Intent(
                    Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                    Uri.parse("package:$packageName")
                )
                startActivity(intent)
            } else {
                val bIntent = Intent(this, FloatingBubbleService::class.java)
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    startForegroundService(bIntent)
                } else {
                    startService(bIntent)
                }
                Toast.makeText(this, "Đã bật Bong bóng điều khiển!", Toast.LENGTH_SHORT).show()
                appendLog("◉ Đã bật Bong bóng nổi.")
            }
        }

        // --- Khối 3: Quyền & Kết nối Server PC ---
        findViewById<Button>(R.id.btnAccessibility).setOnClickListener {
            startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
        }

        findViewById<Button>(R.id.btnStart).setOnClickListener {
            val devId = edDeviceId.text.toString().trim().ifEmpty { "SamsungNo1" }
            prefs.edit()
                .putString("device_id", devId)
                .putString("server_url", hiddenServerUrl)
                .apply()

            val svcIntent = Intent(this, BridgePollerService::class.java).apply {
                putExtra(BridgePollerService.EXTRA_SERVER_URL, hiddenServerUrl)
                putExtra(BridgePollerService.EXTRA_DEVICE_ID, devId)
            }
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                startForegroundService(svcIntent)
            } else {
                startService(svcIntent)
            }
            appendLog("▶ Đang kết nối & kiểm tra Server cho [$devId]...")
            refreshStatus()
        }

        findViewById<Button>(R.id.btnStop).setOnClickListener {
            stopService(Intent(this, BridgePollerService::class.java))
            appendLog("■ Đã ngắt kết nối Server.")
            refreshStatus()
        }

        BridgePollerService.onLogCallback = { msg -> appendLog(msg) }
        BridgePollerService.onConnectionChanged = { _ -> runOnUiThread { refreshStatus() } }
    }

    private fun loadAppPicker() {
        appOptions = WorkProfileManager.listSelectableApps(this)
        spTargetApp.adapter = AppPickerAdapter(appOptions)

        val savedIdx = appOptions.indexOfFirst { it.packageName == selectedPackage }
        if (savedIdx >= 0) {
            spTargetApp.setSelection(savedIdx)
            prefs.edit().putString("target_app_name", appOptions[savedIdx].appName).apply()
        } else if (appOptions.isNotEmpty()) {
            selectedPackage = appOptions[0].packageName
            spTargetApp.setSelection(0)
            prefs.edit()
                .putString("target_package", selectedPackage)
                .putString("target_app_name", appOptions[0].appName)
                .apply()
        }

        spTargetApp.onItemSelectedListener = object : AdapterView.OnItemSelectedListener {
            override fun onItemSelected(parent: AdapterView<*>?, view: View?, position: Int, id: Long) {
                val chosen = appOptions.getOrNull(position) ?: return
                selectedPackage = chosen.packageName
                prefs.edit()
                    .putString("target_package", selectedPackage)
                    .putString("target_app_name", chosen.appName)
                    .apply()
                refreshProfiles()
                BridgePollerService.triggerHeartbeatNow()
            }
            override fun onNothingSelected(parent: AdapterView<*>?) {}
        }
    }

    override fun onResume() {
        super.onResume()
        foregroundActivity = this
        refreshStatus()
        refreshProfiles()
    }

    override fun onPause() {
        if (foregroundActivity === this) foregroundActivity = null
        super.onPause()
    }

    private fun showHiddenServerDialog() {
        val input = EditText(this).apply {
            setText(hiddenServerUrl)
            setSingleLine(true)
        }
        AlertDialog.Builder(this)
            .setTitle("Cấu hình Server (Admin)")
            .setView(input)
            .setPositiveButton("Lưu") { _, _ ->
                val v = input.text.toString().trim().trimEnd('/')
                if (v.isNotEmpty()) {
                    hiddenServerUrl = v
                    prefs.edit().putString("server_url", hiddenServerUrl).apply()
                    appendLog("✓ Đã cập nhật cấu hình Server.")
                }
            }
            .setNegativeButton("Hủy", null)
            .show()
    }

    private fun appendLog(msg: String) {
        runOnUiThread {
            val ts = SimpleDateFormat("HH:mm:ss", Locale.getDefault()).format(Date())
            if (tvLog.text.startsWith("[Sẵn sàng]")) tvLog.text = ""
            tvLog.append("[$ts] $msg\n")
        }
    }

    private fun refreshStatus() {
        val shzOk = ShizukuCloneHelper.isBinderAlive()
        val accOk = MyVinpearlAccessibilityService.isConnected
        val brRun = BridgePollerService.isRunning
        val brConn = BridgePollerService.isConnectedToPc

        tvBadgeShizuku.setTextColor(Color.parseColor(if (shzOk) "#34D399" else "#94A3B8"))
        tvBadgeAcc.setTextColor(Color.parseColor(if (accOk) "#34D399" else "#94A3B8"))
        when {
            brRun && brConn -> {
                tvBadgeBridge.text = "● Bridge: OK"
                tvBadgeBridge.setTextColor(Color.parseColor("#34D399"))
                tvServerConnStatus.text = "● Đã kết nối với Server — sẵn sàng nhận lệnh"
                tvServerConnStatus.setTextColor(Color.parseColor("#34D399"))
            }
            brRun -> {
                tvBadgeBridge.text = "● Đang nối"
                tvBadgeBridge.setTextColor(Color.parseColor("#FBBF24"))
                tvServerConnStatus.text = "● Đang kiểm tra kết nối tới Server..."
                tvServerConnStatus.setTextColor(Color.parseColor("#FBBF24"))
            }
            else -> {
                tvBadgeBridge.text = "● Server"
                tvBadgeBridge.setTextColor(Color.parseColor("#94A3B8"))
                tvServerConnStatus.text = "● Chưa kết nối Server — bấm Kết nối & Kiểm tra"
                tvServerConnStatus.setTextColor(Color.parseColor("#94A3B8"))
            }
        }
    }

    private fun refreshProfiles() {
        val slots = WorkProfileManager.scanAppSlots(this, selectedPackage)
        slotChips.forEachIndexed { idx, chip ->
            val sl = slots.getOrNull(idx)
            if (sl != null && sl.installed) {
                chip.text = "App ${idx + 1} ✓"
                chip.setTextColor(Color.parseColor("#34D399"))
            } else if (sl != null) {
                chip.text = "App ${idx + 1} ○"
                chip.setTextColor(Color.parseColor("#FBBF24"))
            } else {
                chip.text = "App ${idx + 1} —"
                chip.setTextColor(Color.parseColor("#475569"))
            }
        }
    }

    private inner class AppPickerAdapter(private val items: List<InstalledAppOption>) : BaseAdapter() {
        override fun getCount(): Int = items.size
        override fun getItem(position: Int): InstalledAppOption = items[position]
        override fun getItemId(position: Int): Long = position.toLong()

        override fun getView(position: Int, convertView: View?, parent: ViewGroup): View {
            return bindView(position, convertView, parent)
        }

        override fun getDropDownView(position: Int, convertView: View?, parent: ViewGroup): View {
            return bindView(position, convertView, parent)
        }

        private fun bindView(position: Int, convertView: View?, parent: ViewGroup): View {
            val view = convertView ?: LayoutInflater.from(this@MainActivity)
                .inflate(R.layout.item_app_picker, parent, false)
            val item = items[position]
            val iv = view.findViewById<ImageView>(R.id.ivAppIcon)
            val tvName = view.findViewById<TextView>(R.id.tvAppName)
            val tvPkg = view.findViewById<TextView>(R.id.tvAppPkg)
            if (item.icon != null) {
                iv.setImageDrawable(item.icon)
            } else {
                iv.setImageResource(android.R.drawable.sym_def_app_icon)
            }
            tvName.text = item.appName
            tvPkg.text = item.packageName
            return view
        }
    }
}
