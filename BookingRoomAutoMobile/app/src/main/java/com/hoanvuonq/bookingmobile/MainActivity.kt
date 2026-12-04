package com.hoanvuonq.bookingmobile

import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.widget.Button
import android.widget.EditText
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import com.hoanvuonq.bookingmobile.accessibility.MyVinpearlAccessibilityService
import com.hoanvuonq.bookingmobile.bridge.BridgePollerService
import com.hoanvuonq.bookingmobile.overlay.FloatingBubbleService
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

class MainActivity : AppCompatActivity() {

    private lateinit var edServerUrl: EditText
    private lateinit var tvStatus: TextView
    private lateinit var tvLog: TextView
    private val prefs by lazy { getSharedPreferences("booking_companion", MODE_PRIVATE) }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        edServerUrl = findViewById(R.id.edServerUrl)
        tvStatus = findViewById(R.id.tvStatus)
        tvLog = findViewById(R.id.tvLog)

        edServerUrl.setText(prefs.getString("server_url", "http://192.168.1.10:8765"))

        findViewById<Button>(R.id.btnAccessibility).setOnClickListener {
            startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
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
                refreshStatus()
            }
        }

        findViewById<Button>(R.id.btnStart).setOnClickListener {
            val url = edServerUrl.text.toString().trim()
            prefs.edit().putString("server_url", url).apply()
            val svcIntent = Intent(this, BridgePollerService::class.java).apply {
                putExtra(BridgePollerService.EXTRA_SERVER_URL, url)
            }
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                startForegroundService(svcIntent)
            } else {
                startService(svcIntent)
            }
            refreshStatus()
        }

        findViewById<Button>(R.id.btnStop).setOnClickListener {
            stopService(Intent(this, BridgePollerService::class.java))
            refreshStatus()
        }

        BridgePollerService.onLogCallback = { msg ->
            runOnUiThread {
                val ts = SimpleDateFormat("HH:mm:ss", Locale.getDefault()).format(Date())
                tvLog.append("[$ts] $msg\n")
            }
        }
    }

    override fun onResume() {
        super.onResume()
        refreshStatus()
    }

    private fun refreshStatus() {
        val accState = if (MyVinpearlAccessibilityService.isConnected) "BẬT" else "CHƯA BẬT"
        val svcState = if (BridgePollerService.isRunning) "ĐANG LẮNG NGHE PC" else "ĐÃ DỪNG"
        tvStatus.text = "Trợ năng (Accessibility): $accState  |  Bridge: $svcState"
    }
}

