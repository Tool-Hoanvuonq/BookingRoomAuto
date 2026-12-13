package com.vinpearl.pointsniper;

import android.accessibilityservice.AccessibilityService;
import android.accessibilityservice.AccessibilityServiceInfo;
import android.accessibilityservice.GestureDescription;
import android.accessibilityservice.InputMethod;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Path;
import android.graphics.Rect;
import android.media.Ringtone;
import android.media.RingtoneManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.os.Vibrator;
import android.provider.Settings;
import android.util.Base64;
import android.util.Log;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.inputmethod.EditorInfo;
import com.vinpearl.pointsniper.BookingConfirmation;
import com.vinpearl.pointsniper.BookingRules;
import com.vinpearl.pointsniper.FloatingDebugOverlay;
import com.vinpearl.pointsniper.HotelTextInput;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.Locale;
import org.json.JSONArray;
import org.json.JSONObject;

/* loaded from: classes.dex */
public class PointSniperAccessibilityService extends AccessibilityService {
    private static final String TAG = "PointSniperA11y";
    public interface LogForwarder {
        void onLog(String msg);
    }
    public interface SessionCancelListener {
        void onCancelled(String reason);
    }
    public static volatile LogForwarder externalLogForwarder = null;
    public static volatile SessionCancelListener sessionCancelListener = null;
    public static volatile boolean userCancelled = false;
    private static volatile boolean targetAppSeenInSession = false;
    private static volatile long sessionStartedAtMs = 0L;
    private static volatile long awayFromTargetSinceMs = 0L;
    protected static volatile String lastScreenTag = "";
    private static volatile long paymentSubmittedUptimeMs = 0L;
    private static volatile int missingOtpBackRetries = 0;
    private static final long MISSING_OTP_FALLBACK_MS = 18000L;
    private static final int MAX_MISSING_OTP_BACK_RETRIES = 2;
    public static final String roomCategory = "HOTEL";
    private static volatile long hotelInputSentAt = -1000;
    private static volatile String hotelInputPending = "";
    public static volatile State currentState = State.IDLE;
    public static volatile boolean isAutomationActive = false;
    public static volatile boolean isActivationOnly = false;
    public static volatile boolean isStepByStepMode = false;
    public static volatile boolean isStepTriggered = false;
    public static volatile long targetTriggerLocalEpochMs = 0;
    public static volatile long advanceOffsetMs = 150;
    public static volatile int targetAdults = 1;
    public static volatile int targetRooms = 1;
    public static volatile String preferredRoomType = "ANY";
    public static volatile boolean allowFallback = true;
    public static volatile String primaryGuestName = "HUYNH TAN THINH";
    public static volatile String primaryGuestPhone = "0908072486";
    public static volatile String targetContractCode = "VRC-28-08A";
    public static volatile String targetHotelName = "Vinpearl Resort & Golf Nam Hội An";
    public static volatile boolean stopAtPayment = false;
    private static final BookingConfirmation bookingConfirmation = new BookingConfirmation();
    public static volatile String targetCheckInDay = "13";
    public static volatile String targetCheckOutDay = "14";
    private static volatile LocalDate configuredCheckIn = LocalDate.of(2027, 1, 13);
    private static volatile LocalDate configuredCheckOut = LocalDate.of(2027, 1, 14);
    public static final List<GuestItem> configuredGuests = new ArrayList();
    public static volatile long snipingTriggeredTime = 0;
    public static volatile long paymentReachedTime = 0;
    private static final UiActionGate actionGate = new UiActionGate();
    private static volatile long lastResearchUptime = -3000;
    private static volatile long lastErrorRetryUptime = -800;
    private static volatile long occupancyConfirmUptime = -1;
    private static volatile int occupancyConfirmAttempts = 0;
    private static volatile long dateConfirmUptime = -1;
    private static volatile long contractConfirmUptime = -1;
    private static volatile boolean calendarCheckInSelected = false;
    private static volatile boolean calendarDaysSelected = false;
    private static volatile boolean contractSelectionPending = false;
    private static volatile boolean contractScrollForward = true;
    private static volatile int selectedContractYear = 0;
    private static volatile boolean viewRoomsRequested = false;
    private static volatile long lastWaitLogTime = 0;
    private static volatile boolean hasClickedCopyProfile = false;
    private static volatile boolean hasClickedTermsPolicy = false;
    public static volatile PointSniperAccessibilityService instance = null;
    private static final String[][] GUEST_PROFILES = {new String[]{"HUYNH", "TAN THINH", "0908072486"}, new String[]{"HUYNH", "SONG HUONG", "0908072486"}, new String[]{"NGUYEN", "VAN AN", "0908072487"}};
    private static final BookingRules.Tree<AccessibilityNodeInfo> LIVE_COUNT_TREE = new BookingRules.Tree<AccessibilityNodeInfo>() { // from class: com.vinpearl.pointsniper.PointSniperAccessibilityService.8
        @Override // com.vinpearl.pointsniper.BookingRules.Tree
        public String id(AccessibilityNodeInfo accessibilityNodeInfo) {
            return accessibilityNodeInfo.getViewIdResourceName();
        }

        @Override // com.vinpearl.pointsniper.BookingRules.Tree
        public String text(AccessibilityNodeInfo accessibilityNodeInfo) {
            CharSequence t = accessibilityNodeInfo.getText();
            return t != null ? t.toString() : "";
        }

        @Override // com.vinpearl.pointsniper.BookingRules.Tree
        public int childCount(AccessibilityNodeInfo accessibilityNodeInfo) {
            return accessibilityNodeInfo.getChildCount();
        }

        @Override // com.vinpearl.pointsniper.BookingRules.Tree
        public AccessibilityNodeInfo child(AccessibilityNodeInfo accessibilityNodeInfo, int i) {
            return accessibilityNodeInfo.getChild(i);
        }

        @Override // com.vinpearl.pointsniper.BookingRules.Tree
        public boolean visible(AccessibilityNodeInfo accessibilityNodeInfo) {
            return accessibilityNodeInfo.isVisibleToUser();
        }
    };
    private static final BookingRules.Tree<AccessibilityNodeInfo> CONTRACT_TREE = new BookingRules.Tree<AccessibilityNodeInfo>() { // from class: com.vinpearl.pointsniper.PointSniperAccessibilityService.9
        @Override // com.vinpearl.pointsniper.BookingRules.Tree
        public String id(AccessibilityNodeInfo accessibilityNodeInfo) {
            return accessibilityNodeInfo.getViewIdResourceName();
        }

        @Override // com.vinpearl.pointsniper.BookingRules.Tree
        public String text(AccessibilityNodeInfo accessibilityNodeInfo) {
            return accessibilityNodeInfo.getText() == null ? "" : accessibilityNodeInfo.getText().toString();
        }

        @Override // com.vinpearl.pointsniper.BookingRules.Tree
        public int childCount(AccessibilityNodeInfo accessibilityNodeInfo) {
            return accessibilityNodeInfo.getChildCount();
        }

        @Override // com.vinpearl.pointsniper.BookingRules.Tree
        public AccessibilityNodeInfo child(AccessibilityNodeInfo accessibilityNodeInfo, int i) {
            return accessibilityNodeInfo.getChild(i);
        }

        @Override // com.vinpearl.pointsniper.BookingRules.Tree
        public boolean visible(AccessibilityNodeInfo accessibilityNodeInfo) {
            return accessibilityNodeInfo.isVisibleToUser();
        }
    };
    private FloatingDebugOverlay debugOverlay = null;
    private long processingFingerprint = 0;
    private String requestedAction = "";
    private boolean actionGateCheckedInTick = false;
    private LocalDate targetCheckIn = LocalDate.of(2027, 1, 13);
    private LocalDate targetCheckOut = LocalDate.of(2027, 1, 14);
    private long lastContinueClickTime = 0;
    private long lastCampingLogTime = 0;
    private long lastLaunchCheckTime = 0;
    private final Handler tickerHandler = new Handler(Looper.getMainLooper());
    private static boolean isUserExitPackage(String pkg) {
        if (pkg == null || pkg.isEmpty()) {
            return false;
        }
        if (pkg.equals("net.cloudhms.booking.vinpearl")) {
            return false;
        }
        String low = pkg.toLowerCase(Locale.ROOT);
        // Bỏ qua bàn phím (IME), trình đọc mail/SMS khi người dùng đang xem OTP, hoặc hộp thoại cấp quyền hệ thống
        if (low.contains("inputmethod") || low.contains("keyboard") || low.contains("gboard")
            || low.contains("honeyboard") || low.contains("labankey")
            || low.contains("gmail") || low.contains("messaging") || low.contains("mms")
            || low.contains("permissioncontroller")) {
            return false;
        }
        return low.equals("com.hoanvuonq.bookingmobile")
            || low.contains("launcher")
            || low.contains("miui.home")
            || low.contains("trebuchet")
            || low.contains("nexuslauncher")
            || low.contains("systemui");
    }

    public static synchronized void cancelByUser(String reason) {
        synchronized (PointSniperAccessibilityService.class) {
            boolean wasActive = isAutomationActive;
            userCancelled = true;
            currentState = State.IDLE;
            isAutomationActive = false;
            isActivationOnly = false;
            targetTriggerLocalEpochMs = 0L;
            snipingTriggeredTime = 0L;
            targetAppSeenInSession = false;
            awayFromTargetSinceMs = 0L;
            enableStepByStepMode(false);
            clearFlowProgress();
            if (instance != null) {
                instance.tickerHandler.removeCallbacks(instance.tickerRunnable);
                instance.tickerHandler.postDelayed(instance.tickerRunnable, 1000L);
            }
            if (wasActive) {
                Log.i(TAG, "🛑 [CANCELLED t=" + SystemClock.uptimeMillis() + "ms] Dừng hẳn luồng (" + reason + ") — khóa tự mở lại app.");
                if (instance != null) {
                    instance.sendBroadcastLog("🛑 [DỪNG HẲN t=" + SystemClock.uptimeMillis() + "ms] Đã dừng theo thao tác thoát/hủy (" + reason + ") — không tự mở lại MyVinpearl.");
                }
                SessionCancelListener listener = sessionCancelListener;
                if (listener != null) {
                    try {
                        listener.onCancelled(reason);
                    } catch (Exception ignored) {
                    }
                }
            }
        }
    }

    private final Runnable tickerRunnable = new Runnable() { // from class: com.vinpearl.pointsniper.PointSniperAccessibilityService.1
        @Override // java.lang.Runnable
        public void run() {
            if (PointSniperAccessibilityService.isAutomationActive && !PointSniperAccessibilityService.userCancelled) {
                long nowMs = System.currentTimeMillis();
                AccessibilityNodeInfo rootInActiveWindow = null;
                try {
                    rootInActiveWindow = PointSniperAccessibilityService.this.getRootInActiveWindow();
                } catch (Exception ignored) {
                }
                if (rootInActiveWindow != null) {
                    CharSequence pkgCs = rootInActiveWindow.getPackageName();
                    String pkg = pkgCs != null ? pkgCs.toString() : "";
                    if ("net.cloudhms.booking.vinpearl".equals(pkg)) {
                        PointSniperAccessibilityService.targetAppSeenInSession = true;
                        PointSniperAccessibilityService.awayFromTargetSinceMs = 0L;
                        if (PointSniperAccessibilityService.currentState == State.CAMPING_WAITING_FOR_TRIGGER) {
                            PointSniperAccessibilityService.this.checkAndFireTrigger();
                        }
                        try {
                            PointSniperAccessibilityService.this.processWindow(rootInActiveWindow);
                        } catch (Exception ignored) {
                            try {
                                rootInActiveWindow.recycle();
                            } catch (Exception ignored2) {
                            }
                        }
                    } else {
                        rootInActiveWindow.recycle();
                        // Nếu MyVinpearl đã từng mở lên trong phiên này mà người dùng vuốt ra Home / Recents / quay về app điều khiển -> HỦY HẲN, KHÔNG TỰ MỞ LẠI!
                        if (PointSniperAccessibilityService.targetAppSeenInSession && PointSniperAccessibilityService.isUserExitPackage(pkg)) {
                            if (PointSniperAccessibilityService.awayFromTargetSinceMs == 0L) {
                                PointSniperAccessibilityService.awayFromTargetSinceMs = nowMs;
                            } else if (nowMs - PointSniperAccessibilityService.awayFromTargetSinceMs >= 450L) {
                                PointSniperAccessibilityService.cancelByUser("user_exited_to:" + pkg);
                            }
                        } else if (!PointSniperAccessibilityService.targetAppSeenInSession
                            && PointSniperAccessibilityService.sessionStartedAtMs > 0L
                            && nowMs - PointSniperAccessibilityService.sessionStartedAtMs > 12000L) {
                            PointSniperAccessibilityService.cancelByUser("target_app_launch_timeout");
                        }
                    }
                } else if (PointSniperAccessibilityService.currentState == State.CAMPING_WAITING_FOR_TRIGGER) {
                    PointSniperAccessibilityService.this.checkAndFireTrigger();
                }
            }
            PointSniperAccessibilityService.this.tickerHandler.postDelayed(this, (!PointSniperAccessibilityService.isAutomationActive || PointSniperAccessibilityService.userCancelled) ? 1000 : 8);
        }
    };
    private BroadcastReceiver configureReceiver = null;
    private final BookingConfirmation.Ui<AccessibilityNodeInfo> confirmationUi = new BookingConfirmation.Ui<AccessibilityNodeInfo>() { // from class: com.vinpearl.pointsniper.PointSniperAccessibilityService.7
        @Override // com.vinpearl.pointsniper.BookingRules.Tree
        public String id(AccessibilityNodeInfo accessibilityNodeInfo) {
            return accessibilityNodeInfo.getViewIdResourceName();
        }

        @Override // com.vinpearl.pointsniper.BookingRules.Tree
        public String text(AccessibilityNodeInfo accessibilityNodeInfo) {
            return accessibilityNodeInfo.getText() == null ? "" : accessibilityNodeInfo.getText().toString();
        }

        @Override // com.vinpearl.pointsniper.BookingRules.Tree
        public int childCount(AccessibilityNodeInfo accessibilityNodeInfo) {
            return accessibilityNodeInfo.getChildCount();
        }

        @Override // com.vinpearl.pointsniper.BookingRules.Tree
        public AccessibilityNodeInfo child(AccessibilityNodeInfo accessibilityNodeInfo, int i) {
            return accessibilityNodeInfo.getChild(i);
        }

        @Override // com.vinpearl.pointsniper.BookingRules.Tree
        public boolean visible(AccessibilityNodeInfo accessibilityNodeInfo) {
            return accessibilityNodeInfo.isVisibleToUser();
        }

        @Override // com.vinpearl.pointsniper.BookingConfirmation.Ui
        public boolean enabled(AccessibilityNodeInfo accessibilityNodeInfo) {
            return accessibilityNodeInfo.isEnabled();
        }

        @Override // com.vinpearl.pointsniper.BookingConfirmation.Ui
        public boolean clickable(AccessibilityNodeInfo accessibilityNodeInfo) {
            return accessibilityNodeInfo.isClickable();
        }

        @Override // com.vinpearl.pointsniper.BookingConfirmation.Ui
        public AccessibilityNodeInfo parent(AccessibilityNodeInfo accessibilityNodeInfo) {
            return accessibilityNodeInfo.getParent();
        }

        @Override // com.vinpearl.pointsniper.BookingConfirmation.Ui
        public long uptimeMs() {
            return SystemClock.uptimeMillis();
        }

        @Override // com.vinpearl.pointsniper.BookingConfirmation.Ui
        public void confirmationStalled() {
            PointSniperAccessibilityService.isAutomationActive = false;
            Log.w(PointSniperAccessibilityService.TAG, "Confirmation popup remained after three attempts; automation paused.");
            PointSniperAccessibilityService.this.sendBroadcastLog("Popup Xac nhan van con sau 3 lan bam; da tam dung. Hay kiem tra truc tiep.");
        }

        @Override // com.vinpearl.pointsniper.BookingConfirmation.Ui
        public boolean click(AccessibilityNodeInfo accessibilityNodeInfo) {
            if (!PointSniperAccessibilityService.this.shouldPerformAction("11. Popup xác nhận", "Bấm nút Xác nhận")) {
                return false;
            }
            boolean clickNode = PointSniperAccessibilityService.this.clickNode(accessibilityNodeInfo);
            if (clickNode) {
                PointSniperAccessibilityService.this.sendBroadcastLog("👉 Đã bấm Xác nhận [t=" + SystemClock.uptimeMillis() + "ms]; đang chờ kết quả đặt phòng.");
            }
            return clickNode;
        }
    };

    public enum State {
        IDLE,
        PREPARING,
        CAMPING_WAITING_FOR_TRIGGER,
        SNIPING_TRIGGERED,
        SUCCESS
    }

    public static class GuestItem {
        public String firstName;
        public String lastName;
        public String phone;

        public GuestItem(String str, String str2, String str3) {
            this.lastName = str;
            this.firstName = str2;
            this.phone = str3;
        }
    }

    public static void bringVinpearlToFront() {
        if (instance != null && isAutomationActive && !userCancelled) {
            try {
                Intent launchIntentForPackage = instance.getPackageManager().getLaunchIntentForPackage("net.cloudhms.booking.vinpearl");
                if (launchIntentForPackage != null) {
                    // Dùng REORDER_TO_FRONT để giữ nguyên màn đang đứng sẵn (nếu đã đứng ở nút Tìm kiếm / Xem phòng thì chạy tiếp ngay không bị đá về Home)
                    launchIntentForPackage.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_REORDER_TO_FRONT | Intent.FLAG_ACTIVITY_SINGLE_TOP);
                    instance.startActivity(launchIntentForPackage);
                    Log.i(TAG, "⚡ [LAUNCH t=" + SystemClock.uptimeMillis() + "ms] Brought Vinpearl to front!");
                }
            } catch (Exception e) {
                Log.e(TAG, "bringVinpearlToFront error: " + e.getMessage());
            }
        }
    }

    public static synchronized void configureSniper(String str, long j, long j2) {
        synchronized (PointSniperAccessibilityService.class) {
            try {
                JSONObject jSONObject = new JSONObject(str);
                targetTriggerLocalEpochMs = j;
                advanceOffsetMs = j2;
                targetAdults = Math.max(1, Math.min(5, jSONObject.optInt("adults", 1)));
                targetRooms = Math.max(1, Math.min(5, jSONObject.optInt("rooms", 1)));
                preferredRoomType = jSONObject.optString("roomType", "ANY");
                allowFallback = jSONObject.optBoolean("allowFallback", true);
                primaryGuestName = jSONObject.optString("guestName", "HUYNH TAN THINH");
                primaryGuestPhone = jSONObject.optString("guestPhone", "0908072486");
                targetContractCode = jSONObject.optString("contractCode", "VRC-28-08A");
                targetHotelName = jSONObject.optString("hotelName", "Vinpearl Resort & Golf Nam Hội An");
                stopAtPayment = jSONObject.optBoolean("stopAtPayment", false);
                synchronized (configuredGuests) {
                    configuredGuests.clear();
                    JSONArray optJSONArray = jSONObject.optJSONArray("guests");
                    if (optJSONArray != null && optJSONArray.length() > 0) {
                        for (int i = 0; i < optJSONArray.length(); i++) {
                            JSONObject optJSONObject = optJSONArray.optJSONObject(i);
                            if (optJSONObject != null) {
                                String trim = optJSONObject.optString("lastName", "").trim();
                                String trim2 = optJSONObject.optString("firstName", "").trim();
                                String trim3 = optJSONObject.optString("phone", "").trim();
                                if (!trim.isEmpty() || !trim2.isEmpty()) {
                                    configuredGuests.add(new GuestItem(trim, trim2, trim3));
                                }
                            }
                        }
                    }
                    if (configuredGuests.isEmpty()) {
                        configuredGuests.add(new GuestItem("HUYNH", "TAN THINH", "0908072486"));
                        configuredGuests.add(new GuestItem("NGUYEN", "VAN AN", "0908072487"));
                        configuredGuests.add(new GuestItem("TRAN", "THI MAI", "0908072488"));
                        configuredGuests.add(new GuestItem("LE", "HOANG NAM", "0908072489"));
                        configuredGuests.add(new GuestItem("PHAM", "THU HA", "0908072490"));
                    }
                }
                LocalDate parse = LocalDate.parse(jSONObject.optString("checkIn", "2027-01-13"));
                LocalDate parsedOut = BookingRules.checkOut(parse);
                String rawOut = jSONObject.optString("checkOut", "").trim();
                if (!rawOut.isEmpty()) {
                    try {
                        LocalDate candidateOut = LocalDate.parse(rawOut);
                        if (candidateOut.isAfter(parse)) {
                            parsedOut = candidateOut;
                        }
                    } catch (Exception ignored) {
                    }
                }
                targetCheckInDay = String.valueOf(parse.getDayOfMonth());
                targetCheckOutDay = String.valueOf(parsedOut.getDayOfMonth());
                if (instance != null) {
                    instance.targetCheckIn = parse;
                    instance.targetCheckOut = parsedOut;
                }
                clearFlowProgress();
                configuredCheckIn = parse;
                configuredCheckOut = parsedOut;
                userCancelled = false;
                targetAppSeenInSession = false;
                awayFromTargetSinceMs = 0L;
                sessionStartedAtMs = System.currentTimeMillis();
                currentState = State.PREPARING;
                isAutomationActive = true;
                isActivationOnly = false;
                snipingTriggeredTime = 0L;
                paymentReachedTime = 0L;
                boolean optBoolean = jSONObject.optBoolean("stepByStep", false);
                enableStepByStepMode(optBoolean);
                // FIX: jadx rendered this lambda as "PointSniperAccessibilityService.this" inside a
                // static method (won't compile). Bytecode really captures the static field
                // `instance` into val$service, so use that local instead.
                final PointSniperAccessibilityService service = instance;
                if (service != null) {
                    service.tickerHandler.post(new Runnable() { // from class: com.vinpearl.pointsniper.PointSniperAccessibilityService.2
                        @Override // java.lang.Runnable
                        public void run() {
                            service.tickerHandler.removeCallbacks(service.tickerRunnable);
                            service.tickerHandler.post(service.tickerRunnable);
                        }
                    });
                }
                // NOTE: classes PointSniperAccessibilityService$2$1 and $2$2 exist in classes.dex
                // but are dead code: nothing in the dex instantiates them, and they reference a
                // field `this$0` that $2 does not have (leftover from an earlier build). Omitted.
                bringVinpearlToFront();
                Log.i(TAG, "Configured Sniper: targetTriggerEpoch=" + j + ", advance=" + j2 + "ms, adults=" + targetAdults + ", category=HOTEL, preferredRoom=" + preferredRoomType + ", fallback=" + allowFallback + ", inDay=" + targetCheckInDay + ", outDay=" + targetCheckOutDay + ", stepByStep=" + optBoolean);
            } catch (Exception e) {
                Log.e(TAG, "Configure error: " + e.getMessage());
            }
        }
    }

    public static synchronized void resetState() {
        synchronized (PointSniperAccessibilityService.class) {
            userCancelled = true;
            currentState = State.IDLE;
            isAutomationActive = false;
            isActivationOnly = false;
            targetTriggerLocalEpochMs = 0L;
            snipingTriggeredTime = 0L;
            targetAppSeenInSession = false;
            awayFromTargetSinceMs = 0L;
            sessionStartedAtMs = 0L;
            targetAdults = 1;
            targetRooms = 1;
            allowFallback = true;
            enableStepByStepMode(false);
            clearFlowProgress();
            if (instance != null) {
                instance.tickerHandler.removeCallbacks(instance.tickerRunnable);
                instance.tickerHandler.postDelayed(instance.tickerRunnable, 1000L);
            }
        }
    }

    public void ensureOverlayInitialized() {
        if (this.debugOverlay == null) {
            this.debugOverlay = new FloatingDebugOverlay(this);
            this.debugOverlay.setActionListener(new FloatingDebugOverlay.OnOverlayActionListener() { // from class: com.vinpearl.pointsniper.PointSniperAccessibilityService.3
                @Override // com.vinpearl.pointsniper.FloatingDebugOverlay.OnOverlayActionListener
                public void onNextStepClicked() {
                    Log.i(PointSniperAccessibilityService.TAG, "👆 [OVERLAY] User tapped ▶ BƯỚC TIẾP");
                    PointSniperAccessibilityService.isAutomationActive = true;
                    PointSniperAccessibilityService.isStepTriggered = true;
                    PointSniperAccessibilityService.this.tickerHandler.removeCallbacks(PointSniperAccessibilityService.this.tickerRunnable);
                    PointSniperAccessibilityService.this.tickerHandler.post(new Runnable() { // from class: com.vinpearl.pointsniper.PointSniperAccessibilityService.3.1
                        @Override // java.lang.Runnable
                        public void run() {
                            try {
                                AccessibilityNodeInfo rootInActiveWindow = PointSniperAccessibilityService.this.getRootInActiveWindow();
                                if (rootInActiveWindow != null) {
                                    PointSniperAccessibilityService.this.processWindow(rootInActiveWindow);
                                }
                            } catch (Exception e) {
                            }
                        }
                    });
                    PointSniperAccessibilityService.this.tickerHandler.postDelayed(PointSniperAccessibilityService.this.tickerRunnable, 8L);
                }

                @Override // com.vinpearl.pointsniper.FloatingDebugOverlay.OnOverlayActionListener
                public void onAutoToggled(boolean z) {
                    Log.i(PointSniperAccessibilityService.TAG, "👆 [OVERLAY] User toggled Auto: " + z);
                    PointSniperAccessibilityService.isAutomationActive = true;
                    PointSniperAccessibilityService.isStepByStepMode = !z;
                    if (PointSniperAccessibilityService.this.debugOverlay != null) {
                        PointSniperAccessibilityService.this.debugOverlay.setAutoMode(z);
                    }
                    if (z) {
                        PointSniperAccessibilityService.this.tickerHandler.removeCallbacks(PointSniperAccessibilityService.this.tickerRunnable);
                        PointSniperAccessibilityService.this.tickerHandler.post(new Runnable() { // from class: com.vinpearl.pointsniper.PointSniperAccessibilityService.3.2
                            @Override // java.lang.Runnable
                            public void run() {
                                try {
                                    AccessibilityNodeInfo rootInActiveWindow = PointSniperAccessibilityService.this.getRootInActiveWindow();
                                    if (rootInActiveWindow != null) {
                                        PointSniperAccessibilityService.this.processWindow(rootInActiveWindow);
                                    }
                                } catch (Exception e) {
                                }
                            }
                        });
                        PointSniperAccessibilityService.this.tickerHandler.postDelayed(PointSniperAccessibilityService.this.tickerRunnable, 8L);
                    }
                }

                @Override // com.vinpearl.pointsniper.FloatingDebugOverlay.OnOverlayActionListener
                public void onCloseClicked() {
                    Log.i(PointSniperAccessibilityService.TAG, "👆 [OVERLAY] User closed overlay");
                    PointSniperAccessibilityService.isStepByStepMode = false;
                    PointSniperAccessibilityService.isStepTriggered = false;
                }
            });
        }
    }

    public static void enableStepByStepMode(final boolean z) {
        isStepByStepMode = z;
        isStepTriggered = false;
        if (instance != null) {
            instance.tickerHandler.post(new Runnable() { // from class: com.vinpearl.pointsniper.PointSniperAccessibilityService.4
                @Override // java.lang.Runnable
                public void run() {
                    if (PointSniperAccessibilityService.instance == null) {
                        return;
                    }
                    PointSniperAccessibilityService.instance.ensureOverlayInitialized();
                    if (z) {
                        PointSniperAccessibilityService.instance.debugOverlay.setAutoMode(false);
                        PointSniperAccessibilityService.instance.debugOverlay.show();
                        PointSniperAccessibilityService.instance.debugOverlay.updateLog("Khởi động", "Đang mở Vinpearl & quét màn hình...");
                    } else if (PointSniperAccessibilityService.instance.debugOverlay != null) {
                        PointSniperAccessibilityService.instance.debugOverlay.hide();
                    }
                }
            });
        }
    }

    /* JADX INFO: Access modifiers changed from: private */
    public synchronized boolean shouldPerformAction(String str, String str2) {
        this.requestedAction = str + ": " + str2;
        if (!actionGate.canAct(this.requestedAction, SystemClock.uptimeMillis())) {
            this.actionGateCheckedInTick = false;
            return false;
        }
        this.actionGateCheckedInTick = true;
        if (!isStepByStepMode) {
            return true;
        }
        ensureOverlayInitialized();
        if (this.debugOverlay != null) {
            if (!this.debugOverlay.isShowing()) {
                this.debugOverlay.show();
            }
            this.debugOverlay.updateLog(str, str2);
        }
        if (!isStepTriggered) {
            return false;
        }
        isStepTriggered = false;
        Log.i(TAG, "▶ [BƯỚC TIẾP THỰC THI] " + str + " -> " + str2);
        sendBroadcastLog("▶ [BƯỚC TIẾP] " + str + ": " + str2);
        if (this.debugOverlay != null) {
            this.debugOverlay.updateLog(str, "⚡ Đang bấm: " + str2);
        }
        return true;
    }

    @Override // android.accessibilityservice.AccessibilityService
    public void onServiceConnected() {
        super.onServiceConnected();
        instance = this;
        if (Build.VERSION.SDK_INT >= 33) {
            AccessibilityServiceInfo serviceInfo = getServiceInfo();
            serviceInfo.flags |= 32768;
            setServiceInfo(serviceInfo);
        }
        this.targetCheckIn = configuredCheckIn;
        this.targetCheckOut = configuredCheckOut;
        Log.i(TAG, "PointSniperAccessibilityService connected!");
        sendBroadcastLog("⚡ Dịch vụ tự động bắt phòng 20 điểm đã sẵn sàng!");
        this.tickerHandler.removeCallbacks(this.tickerRunnable);
        this.tickerHandler.post(this.tickerRunnable);
        try {
            this.configureReceiver = new BroadcastReceiver() { // from class: com.vinpearl.pointsniper.PointSniperAccessibilityService.5
                @Override // android.content.BroadcastReceiver
                public void onReceive(Context context, Intent intent) {
                    if (intent != null) {
                        String stringExtra = intent.getStringExtra("config");
                        String stringExtra2 = intent.getStringExtra("config_b64");
                        if (stringExtra2 != null && !stringExtra2.isEmpty()) {
                            try {
                                stringExtra = new String(Base64.decode(stringExtra2, 0), StandardCharsets.UTF_8);
                            } catch (Exception e) {
                            }
                        }
                        if (stringExtra != null && !stringExtra.isEmpty()) {
                            Log.i(PointSniperAccessibilityService.TAG, "⚡ Received broadcast CONFIGURE_SNIPER: " + stringExtra);
                            PointSniperAccessibilityService.configureSniper(stringExtra, 0L, 150L);
                        }
                    }
                }
            };
            if (Build.VERSION.SDK_INT >= 33) {
                registerReceiver(this.configureReceiver, new IntentFilter("com.vinpearl.CONFIGURE_SNIPER"), 2);
            } else {
                registerReceiver(this.configureReceiver, new IntentFilter("com.vinpearl.CONFIGURE_SNIPER"));
            }
        } catch (Exception e) {
            Log.e(TAG, "register configureReceiver error: " + e.getMessage());
        }
    }

    @Override // android.app.Service
    public void onDestroy() {
        if (instance == this) {
            instance = null;
        }
        this.tickerHandler.removeCallbacks(this.tickerRunnable);
        if (this.configureReceiver != null) {
            try {
                unregisterReceiver(this.configureReceiver);
            } catch (Exception e) {
            }
            this.configureReceiver = null;
        }
        if (this.debugOverlay != null) {
            this.debugOverlay.hide();
            this.debugOverlay = null;
        }
        super.onDestroy();
    }

    @Override // android.accessibilityservice.AccessibilityService
    public void onAccessibilityEvent(AccessibilityEvent accessibilityEvent) {
        if (isAutomationActive) {
            if (currentState == State.CAMPING_WAITING_FOR_TRIGGER) {
                checkAndFireTrigger();
            }
            try {
                AccessibilityNodeInfo rootInActiveWindow = getRootInActiveWindow();
                if (rootInActiveWindow != null) {
                    processWindow(rootInActiveWindow);
                }
            } catch (Exception e) {
            }
        }
    }

    /* JADX INFO: Access modifiers changed from: private */
    public synchronized void checkAndFireTrigger() {
        long currentTimeMillis = System.currentTimeMillis();
        if (targetTriggerLocalEpochMs > 0 && currentTimeMillis < targetTriggerLocalEpochMs) {
            if (currentTimeMillis - this.lastCampingLogTime > 3000) {
                this.lastCampingLogTime = currentTimeMillis;
                double d = targetTriggerLocalEpochMs - currentTimeMillis;
                Double.isNaN(d);
                sendBroadcastLog("🎯 [ĐANG CẮM CHỐT] Thông tin đã chuẩn bị xong. Đang canh giờ G (còn " + (d / 1000.0d) + "s)...");
            }
            return;
        }
        if (shouldPerformAction("4. Tìm khách sạn", "Đã đến giờ G! Bấm 'Tìm kiếm'")) {
            currentState = State.SNIPING_TRIGGERED;
            snipingTriggeredTime = System.currentTimeMillis();
            long fireUptime = SystemClock.uptimeMillis();
            Log.i(TAG, "⚡ [GIỜ G - ĐÓN ĐẦU -" + advanceOffsetMs + "ms] [t=" + fireUptime + "ms] BẤM TÌM KIẾM NGAY!");
            sendBroadcastLog("⚡ [GIỜ G ĐÃ TỚI] [t=" + fireUptime + "ms] Bấm Tìm kiếm ngay (đón đầu -" + advanceOffsetMs + "ms)!");
            AccessibilityNodeInfo rootInActiveWindow = getRootInActiveWindow();
            if (rootInActiveWindow != null) {
                try {
                    this.processingFingerprint = uiFingerprint(rootInActiveWindow);
                    List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId = rootInActiveWindow.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/btnSearch");
                    if (findAccessibilityNodeInfosByViewId.isEmpty() || !clickNode(findAccessibilityNodeInfosByViewId.get(0))) {
                        currentState = State.CAMPING_WAITING_FOR_TRIGGER;
                    }
                    rootInActiveWindow.recycle();
                } catch (Throwable th) {
                    rootInActiveWindow.recycle();
                    throw th;
                }
            } else {
                currentState = State.CAMPING_WAITING_FOR_TRIGGER;
            }
        }
    }

    protected boolean handleYBookingPreHook(AccessibilityNodeInfo root) {
        return false;
    }

    protected void onUserBackedFromPaymentOrOtp(String reason) {
    }

    /* JADX INFO: Access modifiers changed from: private */
    public synchronized void processWindow(AccessibilityNodeInfo accessibilityNodeInfo) {
        boolean z;
        boolean z2;
        boolean z3;
        AccessibilityNodeInfo accessibilityNodeInfo2;
        boolean z4;
        AccessibilityNodeInfo accessibilityNodeInfo3;
        boolean z5;
        AccessibilityNodeInfo accessibilityNodeInfo4;
        CharSequence text;
        AccessibilityNodeInfo accessibilityNodeInfo5;
        if (accessibilityNodeInfo == null) {
            return;
        }
        CharSequence packageName = accessibilityNodeInfo.getPackageName();
        if (packageName != null && !packageName.toString().equals("net.cloudhms.booking.vinpearl")) {
            accessibilityNodeInfo.recycle();
            return;
        }
        if (handleYBookingPreHook(accessibilityNodeInfo)) {
            accessibilityNodeInfo.recycle();
            return;
        }
        this.actionGateCheckedInTick = false;
        long currentTimeMillis = System.currentTimeMillis();
        this.processingFingerprint = uiFingerprint(accessibilityNodeInfo);
        try {
            if (!actionGate.canProcess(this.processingFingerprint, SystemClock.uptimeMillis())) {
                accessibilityNodeInfo.recycle();
                return;
            }
            try {
            } catch (Exception e) {
                Log.e(TAG, "Lỗi processWindow: " + e.getMessage(), e);
            }
            if (!stopAtPayment && bookingConfirmation.handle(accessibilityNodeInfo, this.confirmationUi)) {
                accessibilityNodeInfo.recycle();
                return;
            }
            // Không chặn toàn cục bằng isLoading(): mọi nút đều đã tự kiểm tra isVisibleToUser() && isEnabled(),
            // tránh kẹt oan 2-7s khi có ProgressBar ở banner/tháng trung gian trên lịch.
            List<AccessibilityNodeInfo> findAccessibilityNodeInfosByText = accessibilityNodeInfo.findAccessibilityNodeInfosByText("Hết thời gian giữ chỗ");
            if (findAccessibilityNodeInfosByText.isEmpty()) {
                findAccessibilityNodeInfosByText = accessibilityNodeInfo.findAccessibilityNodeInfosByText("Thời gian giữ chỗ đã hết");
            }
            if (!findAccessibilityNodeInfosByText.isEmpty()) {
                Log.w(TAG, "⚠️ Phát hiện thông báo hết thời gian giữ chỗ!");
                sendBroadcastLog("⚠️ Thời gian giữ chỗ đã hết! Đang tự động bấm xác nhận...");
                List<AccessibilityNodeInfo> findAccessibilityNodeInfosByText2 = accessibilityNodeInfo.findAccessibilityNodeInfosByText("Đồng ý");
                if (findAccessibilityNodeInfosByText2.isEmpty()) {
                    findAccessibilityNodeInfosByText2 = accessibilityNodeInfo.findAccessibilityNodeInfosByText("OK");
                }
                if (findAccessibilityNodeInfosByText2.isEmpty()) {
                    findAccessibilityNodeInfosByText2 = accessibilityNodeInfo.findAccessibilityNodeInfosByText("Nhập lại thông tin");
                }
                if (!findAccessibilityNodeInfosByText2.isEmpty()) {
                    if (!shouldPerformAction("0. Thông báo", "Bấm xác nhận: " + String.valueOf(findAccessibilityNodeInfosByText2.get(0).getText()))) {
                        accessibilityNodeInfo.recycle();
                        return;
                    } else {
                        clickNode(findAccessibilityNodeInfosByText2.get(0));
                        accessibilityNodeInfo.recycle();
                        return;
                    }
                }
            }
            List<AccessibilityNodeInfo> findAccessibilityNodeInfosByText3 = accessibilityNodeInfo.findAccessibilityNodeInfosByText("Chọn quốc tịch");
            List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/etKeyword");
            if (findAccessibilityNodeInfosByText3.isEmpty() && findAccessibilityNodeInfosByViewId.isEmpty()) {
                List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId2 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/cvHotel");
                if (!findAccessibilityNodeInfosByViewId2.isEmpty()) {
                    if (!shouldPerformAction("1. Trang chủ", "Bấm thẻ 'Khách sạn'")) {
                        accessibilityNodeInfo.recycle();
                        return;
                    }
                    Log.i(TAG, "👉 Đang ở Trang chủ, bấm thẻ 'Khách sạn'...");
                    sendBroadcastLog("👉 Đang ở Trang chủ, bấm thẻ 'Khách sạn'...");
                    clickNode(findAccessibilityNodeInfosByViewId2.get(0));
                    accessibilityNodeInfo.recycle();
                    return;
                }
                List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId3 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/search_et");
                if (!findAccessibilityNodeInfosByViewId3.isEmpty()) {
                    AccessibilityNodeInfo accessibilityNodeInfo6 = findAccessibilityNodeInfosByViewId3.get(0);
                    if (BookingRules.sameHotel(text(accessibilityNodeInfo6), targetHotelName)) {
                        AccessibilityNodeInfo findHotelResult = findHotelResult(accessibilityNodeInfo, accessibilityNodeInfo6);
                        if (findHotelResult == null) {
                            logWaiting("Chờ kết quả đúng tên khu: " + targetHotelName);
                        } else if (!shouldPerformAction("2. Chọn khách sạn", "Chọn đúng khu: " + targetHotelName)) {
                            accessibilityNodeInfo.recycle();
                            return;
                        } else if (clickNode(findHotelResult)) {
                            sendBroadcastLog("✅ Chọn khu: " + text(findHotelResult));
                        }
                        accessibilityNodeInfo.recycle();
                        return;
                    }
                    if (targetHotelName.equals(hotelInputPending) && SystemClock.uptimeMillis() - hotelInputSentAt < 350) {
                        accessibilityNodeInfo.recycle();
                        return;
                    } else {
                        if (!shouldPerformAction("2. Chọn khách sạn", "Nhập đầy đủ: " + targetHotelName)) {
                            accessibilityNodeInfo.recycle();
                            return;
                        }
                        if (typeHotelName(accessibilityNodeInfo6)) {
                            sendBroadcastLog("🔎 Đã nhập tên khu: " + targetHotelName);
                        }
                        accessibilityNodeInfo.recycle();
                        return;
                    }
                }
                List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId4 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/tvTitle");
                Iterator<AccessibilityNodeInfo> it = findAccessibilityNodeInfosByViewId4.iterator();
                while (true) {
                    if (!it.hasNext()) {
                        z = false;
                        break;
                    }
                    AccessibilityNodeInfo next = it.next();
                    if (next.getText() != null && next.getText().toString().contains("Chọn số phòng")) {
                        z = true;
                        break;
                    }
                }
                if (!z && !accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/vAdult").isEmpty()) {
                    z = true;
                }
                if (z) {
                    int readLiveCount = readLiveCount(accessibilityNodeInfo, "vRooms", "tvAdult");
                    if (readLiveCount >= 0) {
                        // Bước 1: Chỉnh Số lượng phòng (vRooms) về đúng targetRooms (1, 2, ...)
                        if (readLiveCount != targetRooms) {
                            List<AccessibilityNodeInfo> roomBtns = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/" + (readLiveCount > targetRooms ? "imgMinusRoom" : "imgPlusRoom"));
                            if (!roomBtns.isEmpty() && shouldPerformAction("3. Số phòng & Khách", "Chỉnh số phòng " + readLiveCount + " -> " + targetRooms)) {
                                if (clickNode(roomBtns.get(0))) {
                                    sendBroadcastLog("👉 Chỉnh số phòng: " + readLiveCount + " -> " + targetRooms);
                                }
                            }
                            accessibilityNodeInfo.recycle();
                            return;
                        }

                        // Bước 2: Duyệt TỪNG dòng Phòng (vAdult) — MyVinpearl tự bật Phòng 2 thành 2 NL nên phải chỉnh từng dòng về targetAdults
                        List<AccessibilityNodeInfo> adultGroups = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/vAdult");
                        boolean allAdultsMatched = !adultGroups.isEmpty();
                        int roomIdx = 0;
                        for (AccessibilityNodeInfo adultGroup : adultGroups) {
                            if (!adultGroup.isVisibleToUser()) continue;
                            roomIdx++;
                            int curAdults = BookingRules.countInGroup(adultGroup, LIVE_COUNT_TREE, "vAdult", "tvAdult");
                            if (curAdults < 0) {
                                allAdultsMatched = false;
                                continue;
                            }
                            if (curAdults < targetAdults) {
                                List<AccessibilityNodeInfo> plusBtns = adultGroup.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/imgPlusAdult");
                                if (!plusBtns.isEmpty() && plusBtns.get(0).isEnabled()) {
                                    if (shouldPerformAction("3. Số phòng & Khách", "Phòng " + roomIdx + ": tăng NL " + curAdults + " -> " + targetAdults) && clickNode(plusBtns.get(0))) {
                                        sendBroadcastLog("👉 Phòng " + roomIdx + ": tăng người lớn (" + curAdults + " -> " + targetAdults + ")...");
                                    }
                                    accessibilityNodeInfo.recycle();
                                    return;
                                }
                                allAdultsMatched = false;
                            } else if (curAdults > targetAdults) {
                                List<AccessibilityNodeInfo> minusBtns = adultGroup.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/imgMinusAdult");
                                if (!minusBtns.isEmpty() && minusBtns.get(0).isEnabled()) {
                                    if (shouldPerformAction("3. Số phòng & Khách", "Phòng " + roomIdx + ": giảm NL " + curAdults + " -> " + targetAdults) && clickNode(minusBtns.get(0))) {
                                        sendBroadcastLog("👉 Phòng " + roomIdx + ": giảm người lớn (" + curAdults + " -> " + targetAdults + ")...");
                                    }
                                    accessibilityNodeInfo.recycle();
                                    return;
                                }
                                allAdultsMatched = false;
                            }
                        }

                        // Bước 3: Đưa trẻ em & em bé của từng phòng về 0
                        for (AccessibilityNodeInfo childGroup : accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/vChildren")) {
                            if (!childGroup.isVisibleToUser()) continue;
                            int cVal = BookingRules.countInGroup(childGroup, LIVE_COUNT_TREE, "vChildren", "tvChild");
                            if (cVal > 0) {
                                List<AccessibilityNodeInfo> minusBtns = childGroup.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/imgMinusChildren");
                                if (!minusBtns.isEmpty() && shouldPerformAction("3. Số phòng & Khách", "Giảm trẻ em " + cVal + " về 0")) {
                                    clickNode(minusBtns.get(0));
                                }
                                accessibilityNodeInfo.recycle();
                                return;
                            }
                        }
                        for (AccessibilityNodeInfo infantGroup : accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/vInfant")) {
                            if (!infantGroup.isVisibleToUser()) continue;
                            int iVal = BookingRules.countInGroup(infantGroup, LIVE_COUNT_TREE, "vInfant", "tvInfant");
                            if (iVal > 0) {
                                List<AccessibilityNodeInfo> minusBtns = infantGroup.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/imgMinusInfant");
                                if (!minusBtns.isEmpty() && shouldPerformAction("3. Số phòng & Khách", "Giảm em bé " + iVal + " về 0")) {
                                    clickNode(minusBtns.get(0));
                                }
                                accessibilityNodeInfo.recycle();
                                return;
                            }
                        }

                        // Bước 4: Đủ số phòng & từng phòng đúng số người lớn -> bấm btnSearchRoom xác nhận
                        if (readLiveCount == targetRooms && allAdultsMatched) {
                            List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId10 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/btnSearchRoom");
                            if (!findAccessibilityNodeInfosByViewId10.isEmpty()) {
                                int totalGuests = targetRooms * targetAdults;
                                if (shouldPerformAction("3. Số phòng & Khách", "Áp dụng " + targetRooms + " phòng, " + totalGuests + " người lớn") && tapNodeOnce(findAccessibilityNodeInfosByViewId10.get(0))) {
                                    occupancyConfirmUptime = SystemClock.uptimeMillis();
                                    occupancyConfirmAttempts++;
                                    sendBroadcastLog("👉 Đã gửi xác nhận " + targetRooms + " phòng (" + targetAdults + " NL/phòng); chờ kiểm tra trên form tìm kiếm.");
                                }
                            }
                        }
                        accessibilityNodeInfo.recycle();
                        return;
                    }
                    logWaiting("Chờ đủ dữ liệu số phòng/người lớn/trẻ em; chưa xác nhận khi chưa đọc được.");
                    accessibilityNodeInfo.recycle();
                    return;
                }
                Iterator<AccessibilityNodeInfo> it2 = findAccessibilityNodeInfosByViewId4.iterator();
                while (true) {
                    if (!it2.hasNext()) {
                        z2 = false;
                        break;
                    }
                    AccessibilityNodeInfo next2 = it2.next();
                    if (next2.getText() != null && next2.getText().toString().contains("Chọn loại thanh toán")) {
                        z2 = true;
                        break;
                    }
                }
                if (!z2 && !accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/tvHeaderDefault").isEmpty()) {
                    z2 = true;
                }
                if (z2) {
                    if (contractSelectionPending) {
                        List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId11 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/ivClose");
                        if (!findAccessibilityNodeInfosByViewId11.isEmpty() && shouldPerformAction("4. Loại thanh toán", "Đóng danh sách hợp đồng đã chọn")) {
                            clickNode(findAccessibilityNodeInfosByViewId11.get(0));
                        }
                        accessibilityNodeInfo.recycle();
                        return;
                    }
                    AccessibilityNodeInfo accessibilityNodeInfo7 = (AccessibilityNodeInfo) BookingRules.findContract(accessibilityNodeInfo, CONTRACT_TREE, targetContractCode, this.targetCheckIn.getYear());
                    if (accessibilityNodeInfo7 != null) {
                        if (!shouldPerformAction("4. Loại thanh toán", "Chọn " + targetContractCode + " / năm " + this.targetCheckIn.getYear())) {
                            accessibilityNodeInfo.recycle();
                            return;
                        } else if (clickNode(accessibilityNodeInfo7)) {
                            selectedContractYear = this.targetCheckIn.getYear();
                            contractSelectionPending = true;
                            contractConfirmUptime = SystemClock.uptimeMillis();
                            sendBroadcastLog("👉 Đã bấm hợp đồng " + targetContractCode + " / năm " + selectedContractYear + "; chờ xác nhận trên màn hình tìm kiếm.");
                        }
                    } else if (shouldPerformAction("4. Loại thanh toán", "Cuộn tìm đúng hợp đồng " + targetContractCode + " / năm " + this.targetCheckIn.getYear())) {
                        if (!scrollContent(accessibilityNodeInfo, contractScrollForward)) {
                            contractScrollForward = contractScrollForward ? false : true;
                            scrollContent(accessibilityNodeInfo, contractScrollForward);
                        }
                        logWaiting("Chờ hợp đồng " + targetContractCode + " năm " + this.targetCheckIn.getYear() + ". Cần đăng nhập tài khoản có hợp đồng điểm.");
                    }
                    accessibilityNodeInfo.recycle();
                    return;
                }
                Iterator<AccessibilityNodeInfo> it3 = findAccessibilityNodeInfosByViewId4.iterator();
                while (true) {
                    if (!it3.hasNext()) {
                        z3 = false;
                        break;
                    }
                    AccessibilityNodeInfo next3 = it3.next();
                    if (next3.getText() != null && next3.getText().toString().contains("Chọn ngày")) {
                        z3 = true;
                        break;
                    }
                }
                if (!z3 && !accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/vCalendar").isEmpty()) {
                    z3 = true;
                }
                if (z3) {
                    LocalDate desiredOut = (this.targetCheckOut != null && this.targetCheckOut.isAfter(this.targetCheckIn))
                        ? this.targetCheckOut
                        : BookingRules.checkOut(this.targetCheckIn);
                    boolean needsExplicitCheckOut = desiredOut.isAfter(BookingRules.checkOut(this.targetCheckIn));
                    long calUptime = SystemClock.uptimeMillis();

                    // Nếu đã chọn đủ ngày -> bấm btnSave ngay lập tức khi enabled, không chờ thêm nhịp thừa
                    if (calendarDaysSelected) {
                        List<AccessibilityNodeInfo> saveBtns = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/btnSave");
                        if (!saveBtns.isEmpty() && saveBtns.get(0).isVisibleToUser() && saveBtns.get(0).isEnabled()) {
                            if (shouldPerformAction("5. Lịch đặt phòng", "Xác nhận ngày " + this.targetCheckIn + " -> " + desiredOut) && clickNode(saveBtns.get(0))) {
                                dateConfirmUptime = SystemClock.uptimeMillis();
                                sendBroadcastLog("📅 [Lịch t=" + dateConfirmUptime + "ms] Đã bấm btnSave (" + this.targetCheckIn + " → " + desiredOut + ").");
                            }
                        }
                        accessibilityNodeInfo.recycle();
                        return;
                    }

                    // Xác định ngày/tháng mục tiêu hiện tại: ngày nhận trước, nếu > 1 đêm thì tiếp ngày trả
                    LocalDate activeTargetDate = (needsExplicitCheckOut && calendarCheckInSelected) ? desiredOut : this.targetCheckIn;
                    String activeTargetDay = String.valueOf(activeTargetDate.getDayOfMonth());
                    int targetMonthIdx = ((activeTargetDate.getYear() * 12) + activeTargetDate.getMonthValue()) - 1;

                    Iterator<AccessibilityNodeInfo> it4 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/tv_month_name").iterator();
                    int currentMonthIdx = -1;
                    while (true) {
                        if (!it4.hasNext()) {
                            accessibilityNodeInfo2 = null;
                            break;
                        }
                        AccessibilityNodeInfo next4 = it4.next();
                        if (next4.isVisibleToUser()) {
                            int monthIndex = BookingRules.monthIndex(text(next4));
                            if (currentMonthIdx < 0) {
                                currentMonthIdx = monthIndex;
                            }
                            if (monthIndex == targetMonthIdx) {
                                accessibilityNodeInfo2 = next4;
                                break;
                            }
                        }
                    }
                    if (accessibilityNodeInfo2 == null) {
                        if (!calendarCheckInSelected) {
                            calendarDaysSelected = false;
                        }
                        if (currentMonthIdx < 0) {
                            logWaiting("Chờ lịch tải tháng...");
                            accessibilityNodeInfo.recycle();
                            return;
                        }
                        int deltaMonths = targetMonthIdx - currentMonthIdx;
                        String navId = deltaMonths < 0 ? "iv_previous_month" : "iv_next_month";
                        List<AccessibilityNodeInfo> navBtns = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/" + navId);
                        if (!navBtns.isEmpty()) {
                            String stepDesc = "Chuyển tháng " + activeTargetDate.getMonthValue() + "/" + activeTargetDate.getYear() + " (từ idx=" + currentMonthIdx + ", còn " + Math.abs(deltaMonths) + " tháng)";
                            if (shouldPerformAction("5. Lịch đặt phòng", stepDesc) && clickNode(navBtns.get(0))) {
                                sendBroadcastLog("📅 [Lịch t=" + calUptime + "ms] " + stepDesc);
                            }
                        }
                        accessibilityNodeInfo.recycle();
                        return;
                    }

                    AccessibilityNodeInfo parent = accessibilityNodeInfo2.getParent();
                    if (parent == null) {
                        parent = accessibilityNodeInfo;
                    }
                    try {
                        for (AccessibilityNodeInfo dayNode : parent.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/tv_day_number")) {
                            if (dayNode.isVisibleToUser() && activeTargetDay.equals(text(dayNode).trim())) {
                                boolean pickingOut = needsExplicitCheckOut && calendarCheckInSelected;
                                String pickLabel = pickingOut
                                    ? ("Chọn ngày trả " + desiredOut)
                                    : ("Chọn ngày nhận " + this.targetCheckIn + (needsExplicitCheckOut ? "" : " (1 đêm)"));
                                if (!shouldPerformAction("5. Lịch đặt phòng", pickLabel)) {
                                    accessibilityNodeInfo.recycle();
                                    return;
                                }
                                if (clickNode(dayNode)) {
                                    long pickedTs = SystemClock.uptimeMillis();
                                    if (!pickingOut) {
                                        calendarCheckInSelected = true;
                                        if (!needsExplicitCheckOut) {
                                            calendarDaysSelected = true;
                                            sendBroadcastLog("📅 [Lịch t=" + pickedTs + "ms] Đã chọn ngày nhận " + this.targetCheckIn + " (tự tính 1 đêm → " + desiredOut + ").");
                                        } else {
                                            sendBroadcastLog("📅 [Lịch t=" + pickedTs + "ms] Đã chọn ngày nhận " + this.targetCheckIn + "; tiếp tục chọn ngày trả " + desiredOut + ".");
                                        }
                                    } else {
                                        calendarDaysSelected = true;
                                        sendBroadcastLog("📅 [Lịch t=" + pickedTs + "ms] Đã chọn ngày trả " + desiredOut + " — sẵn sàng bấm btnSave.");
                                    }
                                }
                                accessibilityNodeInfo.recycle();
                                return;
                            }
                        }
                    } finally {
                        if (parent != accessibilityNodeInfo) {
                            parent.recycle();
                        }
                    }
                    logWaiting("Chờ ngày " + activeTargetDate + " hiển thị trong lịch...");
                    accessibilityNodeInfo.recycle();
                    return;
                }
                calendarCheckInSelected = false;
                calendarDaysSelected = false;
                Iterator<AccessibilityNodeInfo> it5 = findAccessibilityNodeInfosByViewId4.iterator();
                while (true) {
                    if (!it5.hasNext()) {
                        z4 = false;
                        break;
                    }
                    AccessibilityNodeInfo next5 = it5.next();
                    if (next5.getText() != null && next5.getText().toString().contains("Tìm khách sạn")) {
                        z4 = true;
                        break;
                    }
                }
                if (!z4) {
                    List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId14 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/btnSearch");
                    List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId15 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/tvPaymentType");
                    if (!findAccessibilityNodeInfosByViewId14.isEmpty() && !findAccessibilityNodeInfosByViewId15.isEmpty()) {
                        z4 = true;
                    }
                }
                if (z4) {
                    if ("HOTEL_OVERVIEW".equals(lastScreenTag) || "ROOM_LIST".equals(lastScreenTag)
                        || "GUEST_FORM".equals(lastScreenTag) || "BOOKER_SUMMARY".equals(lastScreenTag)
                        || "PAYMENT".equals(lastScreenTag) || "OTP".equals(lastScreenTag)) {
                        String prevTag = lastScreenTag;
                        viewRoomsRequested = false;
                        bookingConfirmation.reset();
                        paymentReachedTime = 0L;
                        paymentSubmittedUptimeMs = 0L;
                        actionGate.reset();
                        if (currentState == State.SNIPING_TRIGGERED) {
                            currentState = State.PREPARING;
                        }
                        if ("PAYMENT".equals(prevTag) || "OTP".equals(prevTag)) {
                            onUserBackedFromPaymentOrOtp("back_to_search_from_" + prevTag);
                        }
                        sendBroadcastLog("↩ [BACK-RECOVER t=" + SystemClock.uptimeMillis() + "ms] Lùi về Tìm kiếm từ " + prevTag + " → đồng bộ lại trạng thái.");
                    }
                    lastScreenTag = "SEARCH";
                    List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId16 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/location_name_tv");
                    if (!findAccessibilityNodeInfosByViewId16.isEmpty() && !BookingRules.sameHotel(text(findAccessibilityNodeInfosByViewId16.get(0)), targetHotelName)) {
                        if (shouldPerformAction("2. Chọn khách sạn", "Đổi sang đúng khu: " + targetHotelName)) {
                            clickNode(findAccessibilityNodeInfosByViewId16.get(0));
                        }
                        accessibilityNodeInfo.recycle();
                        return;
                    }
                    List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId17 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/tvPaymentType");
                    String curPayNorm = findAccessibilityNodeInfosByViewId17.isEmpty() ? "" : BookingRules.normalize(text(findAccessibilityNodeInfosByViewId17.get(0)));
                    boolean hasAnyPointContract = !curPayNorm.isEmpty() && !curPayNorm.contains("khong su dung") && !curPayNorm.contains("khong dung") && !curPayNorm.contains("not use");
                    boolean z6 = !findAccessibilityNodeInfosByViewId17.isEmpty()
                        && ((targetContractCode == null || targetContractCode.trim().isEmpty())
                            ? hasAnyPointContract
                            : (curPayNorm.equals(BookingRules.normalize(targetContractCode)) && selectedContractYear == this.targetCheckIn.getYear()));
                    if (UiActionGate.awaitingExpectedValue(z6, contractConfirmUptime, SystemClock.uptimeMillis())) {
                        accessibilityNodeInfo.recycle();
                        return;
                    }
                    if (z6) {
                        contractConfirmUptime = -1L;
                    }
                    if (!z6) {
                        contractSelectionPending = false;
                        if (!findAccessibilityNodeInfosByViewId17.isEmpty()) {
                            if (shouldPerformAction("4. Tìm khách sạn", "Mở chọn hợp đồng điểm " + targetContractCode)) {
                                clickNode(findAccessibilityNodeInfosByViewId17.get(0));
                                accessibilityNodeInfo.recycle();
                                return;
                            }
                        }
                        logWaiting("Chưa có hợp đồng điểm. Hãy đăng nhập Vinpearl.");
                        accessibilityNodeInfo.recycle();
                        return;
                    }
                    contractSelectionPending = false;
                    boolean z7 = dateOnSearchMatches(accessibilityNodeInfo, "check_in", this.targetCheckIn) && dateOnSearchMatches(accessibilityNodeInfo, "check_out", BookingRules.checkOut(this.targetCheckIn));
                    if (UiActionGate.awaitingExpectedValue(z7, dateConfirmUptime, SystemClock.uptimeMillis())) {
                        accessibilityNodeInfo.recycle();
                        return;
                    }
                    if (z7) {
                        dateConfirmUptime = -1L;
                    }
                    if (!z7) {
                        List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId18 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/vDates");
                        if (!findAccessibilityNodeInfosByViewId18.isEmpty()) {
                            if (shouldPerformAction("4. Tìm khách sạn", "Chọn ngày nhận " + String.valueOf(this.targetCheckIn) + " (1 đêm)")) {
                                clickNode(findAccessibilityNodeInfosByViewId18.get(0));
                            }
                        }
                        accessibilityNodeInfo.recycle();
                        return;
                    }
                    accessibilityNodeInfo3 = null;
                    int readLiveCount5 = readLiveCount(accessibilityNodeInfo, "adults_ll", null);
                    int readLiveRooms = readLiveCount(accessibilityNodeInfo, "rooms_ll", null);
                    int expectedTotalAdults = targetRooms * targetAdults;
                    boolean roomsMatched = (readLiveRooms < 0) || (readLiveRooms == targetRooms);
                    boolean z8 = (readLiveCount5 == expectedTotalAdults) && roomsMatched;
                    if (!z8) {
                        if (UiActionGate.awaitingExpectedValue(false, occupancyConfirmUptime, SystemClock.uptimeMillis())) {
                            accessibilityNodeInfo.recycle();
                            return;
                        }
                        if (readLiveCount5 < 0) {
                            logWaiting("Chờ số phòng/người lớn trên form cập nhật...");
                            accessibilityNodeInfo.recycle();
                            return;
                        } else if (occupancyConfirmAttempts >= 3) {
                            isAutomationActive = false;
                            sendBroadcastLog("⚠️ Dừng tại form: đã xác nhận 3 lần nhưng vẫn hiển thị " + readLiveRooms + "P/" + readLiveCount5 + "NL (cần " + targetRooms + "P/" + expectedTotalAdults + "NL).");
                            accessibilityNodeInfo.recycle();
                            return;
                        } else {
                            List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId19 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/vOccupany");
                            if (!findAccessibilityNodeInfosByViewId19.isEmpty()) {
                                if (shouldPerformAction("4. Tìm khách sạn", "Sửa phòng/khách -> " + targetRooms + " phòng, " + expectedTotalAdults + " NL")) {
                                    clickNode(findAccessibilityNodeInfosByViewId19.get(0));
                                }
                            }
                            accessibilityNodeInfo.recycle();
                            return;
                        }
                    }
                    if (occupancyConfirmUptime >= 0) {
                        sendBroadcastLog("✅ Đã kiểm tra trên form: " + targetRooms + " phòng, " + readLiveCount5 + " người lớn.");
                    }
                    occupancyConfirmUptime = -1L;
                    occupancyConfirmAttempts = 0;
                    if (z6 && z7 && z8) {
                        if (currentState == State.PREPARING) {
                            currentState = State.CAMPING_WAITING_FOR_TRIGGER;
                            Log.i(TAG, "🎯 [CHUẨN BỊ XONG TẤT CẢ] Hợp đồng " + targetContractCode + ", Ngày 2027, " + targetAdults + " Người lớn!");
                            sendBroadcastLog("🎯 [CHUẨN BỊ XONG] Hợp đồng " + targetContractCode + ", Ngày " + String.valueOf(this.targetCheckIn) + ", " + targetAdults + " Người lớn! Đang đứng tại nút Tìm kiếm chờ giờ G...");
                            accessibilityNodeInfo.recycle();
                            return;
                        }
                        if (currentState == State.CAMPING_WAITING_FOR_TRIGGER) {
                            checkAndFireTrigger();
                            accessibilityNodeInfo.recycle();
                            return;
                        } else if (currentState == State.SNIPING_TRIGGERED) {
                            logWaiting("Đã gửi tìm phòng, chờ máy chủ trả kết quả...");
                            accessibilityNodeInfo.recycle();
                            return;
                        }
                    }
                } else {
                    accessibilityNodeInfo3 = null;
                }
                if (currentState == State.PREPARING) {
                    List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId20 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/vBarAddress");
                    if (findAccessibilityNodeInfosByViewId20.isEmpty() || !findAccessibilityNodeInfosByViewId20.get(0).isVisibleToUser()) {
                        logWaiting("Chờ màn hình tìm khách sạn để chuẩn bị đúng cấu hình mới...");
                    } else if (shouldPerformAction("2. Chuẩn bị kế hoạch mới", "Mở lại tìm kiếm để kiểm tra khu và ngày")) {
                        clickNode(findAccessibilityNodeInfosByViewId20.get(0));
                    }
                    accessibilityNodeInfo.recycle();
                    return;
                }
                List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId21 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/btnResearch");
                if (!findAccessibilityNodeInfosByViewId21.isEmpty() && currentState == State.SNIPING_TRIGGERED) {
                    AccessibilityNodeInfo accessibilityNodeInfo9 = findAccessibilityNodeInfosByViewId21.get(0);
                    if (accessibilityNodeInfo9.isVisibleToUser() && accessibilityNodeInfo9.isEnabled()) {
                        if (SystemClock.uptimeMillis() - lastResearchUptime < 3000) {
                            accessibilityNodeInfo.recycle();
                            return;
                        }
                        if (!shouldPerformAction("5. Tổng quan khách sạn", "Bấm 'Tìm kiếm lại' (phòng chưa mở)")) {
                            accessibilityNodeInfo.recycle();
                            return;
                        }
                        Log.i(TAG, "👉 Kết quả chưa có phòng, bấm 'Tìm kiếm lại' tối đa mỗi 3 giây...");
                        sendBroadcastLog("👉 Phòng chưa mở hoặc mạng nghẽn, tự động 'Tìm kiếm lại'...");
                        if (clickNode(accessibilityNodeInfo9)) {
                            lastResearchUptime = SystemClock.uptimeMillis();
                            currentState = State.PREPARING;
                            viewRoomsRequested = false;
                        }
                        accessibilityNodeInfo.recycle();
                        return;
                    }
                }
                List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId22 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/btnNext");
                for (AccessibilityNodeInfo accessibilityNodeInfo10 : findAccessibilityNodeInfosByViewId22) {
                    CharSequence text2 = accessibilityNodeInfo10.getText();
                    if (text2 != null && text2.toString().contains("Xem phòng") && accessibilityNodeInfo10.isVisibleToUser()) {
                        // Tự phục hồi nếu user bấm Back từ Danh sách phòng / Khách / Thanh toán về Tổng quan KS
                        if ("ROOM_LIST".equals(lastScreenTag) || "GUEST_FORM".equals(lastScreenTag)
                            || "BOOKER_SUMMARY".equals(lastScreenTag) || "PAYMENT".equals(lastScreenTag)
                            || "OTP".equals(lastScreenTag)) {
                            String prevTag = lastScreenTag;
                            viewRoomsRequested = false;
                            bookingConfirmation.reset();
                            paymentReachedTime = 0L;
                            paymentSubmittedUptimeMs = 0L;
                            actionGate.reset();
                            if ("PAYMENT".equals(prevTag) || "OTP".equals(prevTag)) {
                                onUserBackedFromPaymentOrOtp("back_to_overview_from_" + prevTag);
                            }
                            sendBroadcastLog("↩ [BACK-RECOVER t=" + SystemClock.uptimeMillis() + "ms] Lùi về Tổng quan KS từ " + prevTag + " → bấm Xem phòng lại.");
                        }
                        lastScreenTag = "HOTEL_OVERVIEW";
                        if (viewRoomsRequested) {
                            logWaiting("Đã bấm Xem phòng, tiếp tục chờ tải danh sách...");
                            accessibilityNodeInfo.recycle();
                            return;
                        } else {
                            if (!shouldPerformAction("5. Tổng quan khách sạn", "Bấm 'Xem phòng' vào danh sách")) {
                                accessibilityNodeInfo.recycle();
                                return;
                            }
                            if (clickNode(accessibilityNodeInfo10)) {
                                viewRoomsRequested = true;
                                Log.i(TAG, "⚡ Bấm 'Xem phòng' vào danh sách phòng!");
                                sendBroadcastLog("⚡ [TĂNG TỐC] Nhấn 'Xem phòng'...");
                            }
                            accessibilityNodeInfo.recycle();
                            return;
                        }
                    }
                }
                Iterator<AccessibilityNodeInfo> it6 = findAccessibilityNodeInfosByViewId4.iterator();
                while (true) {
                    if (!it6.hasNext()) {
                        z5 = false;
                        break;
                    }
                    AccessibilityNodeInfo next6 = it6.next();
                    if (next6.getText() != null && next6.getText().toString().contains("Danh sách phòng")) {
                        z5 = true;
                        break;
                    }
                }
                if (!z5) {
                    List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId23 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/tvRoomLabel");
                    List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId24 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/viewPagerChooseRoom");
                    if (!findAccessibilityNodeInfosByViewId23.isEmpty() || !findAccessibilityNodeInfosByViewId24.isEmpty()) {
                        z5 = true;
                    }
                }
                if (z5) {
                    if ("BOOKER_SUMMARY".equals(lastScreenTag) || "PAYMENT".equals(lastScreenTag) || "OTP".equals(lastScreenTag)) {
                        String prevTag = lastScreenTag;
                        bookingConfirmation.reset();
                        paymentReachedTime = 0L;
                        paymentSubmittedUptimeMs = 0L;
                        actionGate.reset();
                        if ("PAYMENT".equals(prevTag) || "OTP".equals(prevTag)) {
                            onUserBackedFromPaymentOrOtp("back_to_rooms_from_" + prevTag);
                        }
                        sendBroadcastLog("↩ [BACK-RECOVER t=" + SystemClock.uptimeMillis() + "ms] Lùi về Danh sách phòng từ " + prevTag + ".");
                    }
                    lastScreenTag = "ROOM_LIST";
                    List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId25 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/rbRateName");
                    List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId26 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/btnSelect");
                    if (!(findAccessibilityNodeInfosByViewId25.isEmpty() && findAccessibilityNodeInfosByViewId26.isEmpty()) && hasCashPriceOnScreen(accessibilityNodeInfo)) {
                        Log.w(TAG, "⚠️ Phát hiện phòng tiền mặt, dừng tại màn hình hiện tại.");
                        pauseForUnexpectedCash();
                        accessibilityNodeInfo.recycle();
                        return;
                    }
                    if (!findAccessibilityNodeInfosByViewId25.isEmpty()) {
                        accessibilityNodeInfo5 = null;
                        for (AccessibilityNodeInfo accessibilityNodeInfo11 : findAccessibilityNodeInfosByViewId25) {
                            CharSequence text3 = accessibilityNodeInfo11.getText();
                            if (isHotelRate(accessibilityNodeInfo11) && text3 != null && (text3.toString().contains("Timeshare") || text3.toString().contains("BB") || text3.toString().contains("điểm") || text3.toString().contains("Điểm"))) {
                                accessibilityNodeInfo5 = accessibilityNodeInfo11;
                                break;
                            }
                        }
                        if (accessibilityNodeInfo5 != null) {
                            if (!accessibilityNodeInfo5.isChecked()) {
                                if (!shouldPerformAction("6. Danh sách phòng", "Tích chọn gói điểm: " + String.valueOf(accessibilityNodeInfo5.getText()))) {
                                    accessibilityNodeInfo.recycle();
                                    return;
                                }
                                Log.i(TAG, "⚡ Tích chọn gói điểm: " + String.valueOf(accessibilityNodeInfo5.getText()));
                                sendBroadcastLog("⚡ [TĂNG TỐC] Tích chọn gói điểm: " + String.valueOf(accessibilityNodeInfo5.getText()));
                                clickNode(accessibilityNodeInfo5);
                                accessibilityNodeInfo.recycle();
                                return;
                            }
                            for (AccessibilityNodeInfo accessibilityNodeInfo12 : findAccessibilityNodeInfosByViewId22) {
                                CharSequence text4 = accessibilityNodeInfo12.getText();
                                if (text4 != null && (text4.toString().contains("Đặt phòng") || text4.toString().contains("Đặt ngay"))) {
                                    if (!shouldPerformAction("6. Danh sách phòng", "Bấm 'Đặt phòng' gói điểm")) {
                                        accessibilityNodeInfo.recycle();
                                        return;
                                    }
                                    Log.i(TAG, "⚡ Bấm 'Đặt phòng' gói điểm!");
                                    sendBroadcastLog("⚡ [TĂNG TỐC] Bấm 'Đặt phòng' gói điểm...");
                                    clickNode(accessibilityNodeInfo12);
                                    accessibilityNodeInfo.recycle();
                                    return;
                                }
                            }
                        }
                    }
                    // MyVinpearl 6.2.4: chỉ bấm 'Đặt phòng'/'Đặt ngay' khi đã chọn ĐỦ số phòng (vd 1/1 hoặc 2/2).
                    // Nếu mới chọn 0/2 hoặc 1/2 -> tiếp tục chọn phòng kế tiếp bằng btnSelect!
                    List<AccessibilityNodeInfo> selRoomNodes = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/tvSelectedRoom");
                    boolean allRoomsSelected = true;
                    if (!selRoomNodes.isEmpty()) {
                        String selTxt = text(selRoomNodes.get(0)).trim();
                        java.util.regex.Matcher mSel = java.util.regex.Pattern.compile("(\\d+)\\s*/\\s*(\\d+)").matcher(selTxt);
                        if (mSel.find()) {
                            int curSel = Integer.parseInt(mSel.group(1));
                            int totalNeed = Integer.parseInt(mSel.group(2));
                            allRoomsSelected = (totalNeed > 0 && curSel >= totalNeed);
                        } else {
                            allRoomsSelected = !selTxt.startsWith("0/");
                        }
                    }
                    if (allRoomsSelected) {
                        for (AccessibilityNodeInfo bookBtn : findAccessibilityNodeInfosByViewId22) {
                            CharSequence bt = bookBtn.getText();
                            if (bt != null && bookBtn.isEnabled() && bookBtn.isVisibleToUser()
                                && (bt.toString().contains("Đặt phòng") || bt.toString().contains("Đặt ngay"))) {
                                if (!shouldPerformAction("6. Danh sách phòng", "Bấm '" + bt + "'")) {
                                    accessibilityNodeInfo.recycle();
                                    return;
                                }
                                Log.i(TAG, "⚡ Bấm '" + bt + "' (đủ " + targetRooms + " phòng)!");
                                sendBroadcastLog("⚡ [TĂNG TỐC] Bấm '" + bt + "' (" + targetRooms + " phòng)...");
                                clickNode(bookBtn);
                                accessibilityNodeInfo.recycle();
                                return;
                            }
                        }
                    }
                    if (!findAccessibilityNodeInfosByViewId26.isEmpty()) {
                        List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId27 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/tvRoomName");
                        ArrayList arrayList = new ArrayList();
                        for (AccessibilityNodeInfo accessibilityNodeInfo13 : findAccessibilityNodeInfosByViewId27) {
                            arrayList.add(accessibilityNodeInfo13.isVisibleToUser() ? text(accessibilityNodeInfo13) : "");
                        }
                        int selectHotelRoom = BookingRules.selectHotelRoom(arrayList, preferredRoomType, allowFallback);
                        if (selectHotelRoom >= 0) {
                            AccessibilityNodeInfo hotelSelectButton = hotelSelectButton(findAccessibilityNodeInfosByViewId27.get(selectHotelRoom));
                            if (hotelSelectButton != null) {
                                if (shouldPerformAction("6. Danh sách phòng", "Chọn phòng khách sạn: " + ((String) arrayList.get(selectHotelRoom))) && clickNode(hotelSelectButton)) {
                                    sendBroadcastLog("👉 Chọn phòng khách sạn: " + ((String) arrayList.get(selectHotelRoom)));
                                }
                            }
                            accessibilityNodeInfo.recycle();
                            return;
                        }
                    }
                    if (findAccessibilityNodeInfosByViewId25.isEmpty() && findAccessibilityNodeInfosByViewId26.isEmpty()) {
                        if (findAccessibilityNodeInfosByViewId25.isEmpty() && findAccessibilityNodeInfosByViewId26.isEmpty()) {
                            logWaiting("Danh sách phòng đang tải. Giữ nguyên màn hình, không tự quay lại.");
                        }
                        accessibilityNodeInfo.recycle();
                        return;
                    }
                    if (shouldPerformAction("6. Danh sách phòng", "Cuộn tìm phòng khách sạn được hỗ trợ")) {
                        scrollContent(accessibilityNodeInfo);
                    }
                    logWaiting("Chưa thấy phòng khách sạn phù hợp. Không chọn các hạng phòng ngoài danh sách hỗ trợ.");
                    accessibilityNodeInfo.recycle();
                    return;
                }
                List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId28 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/btnDone");
                if (!findAccessibilityNodeInfosByViewId28.isEmpty()) {
                    List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId29 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/cbAgreeCopyBookerProfileBTB");
                    if (!findAccessibilityNodeInfosByViewId29.isEmpty()) {
                        AccessibilityNodeInfo accessibilityNodeInfo14 = findAccessibilityNodeInfosByViewId29.get(0);
                        if (!hasClickedCopyProfile && !accessibilityNodeInfo14.isChecked()) {
                            if (!shouldPerformAction("7. Nhập thông tin khách", "Tích chọn 'Tôi là người đặt'")) {
                                accessibilityNodeInfo.recycle();
                                return;
                            }
                            hasClickedCopyProfile = true;
                            Log.i(TAG, "⚡ Tích chọn 'Tôi là người đặt'...");
                            sendBroadcastLog("⚡ [TĂNG TỐC] Tích chọn 'Tôi là người đặt' (tự điền hồ sơ)...");
                            clickNode(accessibilityNodeInfo14);
                            accessibilityNodeInfo.recycle();
                            return;
                        }
                    }
                    if (fillGuestFieldsIfEmpty(accessibilityNodeInfo)) {
                        accessibilityNodeInfo.recycle();
                        return;
                    }
                    if (targetAdults >= 3) {
                        List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId30 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/tietLastName");
                        if (findAccessibilityNodeInfosByViewId30.size() < targetAdults - 1) {
                            Log.i(TAG, "👉 Cuộn xuống để điền khách tiếp theo (" + findAccessibilityNodeInfosByViewId30.size() + "/" + (targetAdults - 1) + ")...");
                            swipeUpBottom();
                            accessibilityNodeInfo.recycle();
                            return;
                        }
                    }
                    if (!shouldPerformAction("7. Nhập thông tin khách", "Bấm 'Xong' hoàn tất thông tin khách")) {
                        accessibilityNodeInfo.recycle();
                        return;
                    }
                    hasClickedCopyProfile = false;
                    Log.i(TAG, "⚡ Hoàn tất thông tin " + targetAdults + " khách! Bấm 'Xong'...");
                    sendBroadcastLog("⚡ [TĂNG TỐC] Đã hoàn tất thông tin (" + targetAdults + " người lớn)! Bấm 'Xong'...");
                    clickNode(findAccessibilityNodeInfosByViewId28.get(0));
                    accessibilityNodeInfo.recycle();
                    return;
                }
                for (AccessibilityNodeInfo accessibilityNodeInfo15 : findAccessibilityNodeInfosByViewId22) {
                    CharSequence text5 = accessibilityNodeInfo15.getText();
                    if (text5 != null && text5.toString().contains("Tiếp tục")) {
                        if (hasCashPriceOnScreen(accessibilityNodeInfo)) {
                            pauseForUnexpectedCash();
                            accessibilityNodeInfo.recycle();
                            return;
                        }
                        // Hỗ trợ 1 hoặc nhiều phòng (2 phòng -> mở lần lượt Phòng 1, Phòng 2 còn thiếu khách "0/")
                        List<AccessibilityNodeInfo> roomStatusNodes = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/tvSelectedRoom");
                        int unfilledIdx = -1;
                        for (int ri = 0; ri < roomStatusNodes.size(); ri++) {
                            CharSequence rt = roomStatusNodes.get(ri).getText();
                            if (rt != null && rt.toString().contains("0/")) {
                                unfilledIdx = ri;
                                break;
                            }
                        }
                        if (unfilledIdx >= 0) {
                            List<AccessibilityNodeInfo> vItems = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/vItem");
                            AccessibilityNodeInfo targetRoomItem = null;
                            if (unfilledIdx < vItems.size() && vItems.get(unfilledIdx).isVisibleToUser()) {
                                targetRoomItem = vItems.get(unfilledIdx);
                            } else {
                                for (AccessibilityNodeInfo item : vItems) {
                                    if (item.isVisibleToUser()) {
                                        targetRoomItem = item;
                                        break;
                                    }
                                }
                            }
                            if (targetRoomItem == null) {
                                if (shouldPerformAction("8. Thông tin người đặt", "Cuộn đến phòng " + (unfilledIdx + 1) + " cần nhập khách") && !scrollContent(accessibilityNodeInfo)) {
                                    swipeUpBottom();
                                }
                                accessibilityNodeInfo.recycle();
                                return;
                            }
                            int roomNum = unfilledIdx + 1;
                            if (!shouldPerformAction("8. Thông tin người đặt", "Phòng " + roomNum + " chưa có khách, mở phòng " + roomNum)) {
                                accessibilityNodeInfo.recycle();
                                return;
                            }
                            Log.i(TAG, "⚡ Phòng " + roomNum + " chưa có thông tin khách, mở phòng " + roomNum + "...");
                            sendBroadcastLog("⚡ Mở phòng " + roomNum + " để xác nhận thông tin khách...");
                            clickNode(targetRoomItem);
                            accessibilityNodeInfo.recycle();
                            return;
                        }
                        if (accessibilityNodeInfo15.isEnabled()) {
                            if (!shouldPerformAction("8. Thông tin người đặt", "Bấm 'Tiếp tục' chuyển tổng kết")) {
                                accessibilityNodeInfo.recycle();
                                return;
                            }
                            Log.i(TAG, "⚡ Nhấn 'Tiếp tục' chuyển bước xác nhận...");
                            sendBroadcastLog("⚡ [TĂNG TỐC] Nhấn 'Tiếp tục' chuyển bước xác nhận...");
                            clickNode(accessibilityNodeInfo15);
                            this.lastContinueClickTime = currentTimeMillis;
                            accessibilityNodeInfo.recycle();
                            return;
                        }
                    }
                }
                for (AccessibilityNodeInfo accessibilityNodeInfo16 : findAccessibilityNodeInfosByViewId22) {
                    CharSequence text6 = accessibilityNodeInfo16.getText();
                    if (text6 != null && text6.toString().contains("Đặt ngay")) {
                        if (hasCashPriceOnScreen(accessibilityNodeInfo)) {
                            pauseForUnexpectedCash();
                            accessibilityNodeInfo.recycle();
                            return;
                        } else {
                            if (!shouldPerformAction("9. Tổng kết hành trình", "Bấm 'Đặt ngay' chuyển bước thanh toán")) {
                                accessibilityNodeInfo.recycle();
                                return;
                            }
                            Log.i(TAG, "⚡ Nhấn 'Đặt ngay'...");
                            sendBroadcastLog("⚡ [TĂNG TỐC] Nhấn 'Đặt ngay' chuyển bước thanh toán...");
                            clickNode(accessibilityNodeInfo16);
                            accessibilityNodeInfo.recycle();
                            return;
                        }
                    }
                }
                List<AccessibilityNodeInfo> payCandidates = new ArrayList<>(findAccessibilityNodeInfosByViewId22);
                List<AccessibilityNodeInfo> payByText = accessibilityNodeInfo.findAccessibilityNodeInfosByText("Thanh toán");
                if (payByText != null) {
                    for (AccessibilityNodeInfo pn : payByText) {
                        if (pn != null && pn.isVisibleToUser() && pn.isEnabled()
                            && (pn.isClickable() || (pn.getClassName() != null && pn.getClassName().toString().contains("Button")))) {
                            payCandidates.add(pn);
                        }
                    }
                }
                for (AccessibilityNodeInfo accessibilityNodeInfo17 : payCandidates) {
                    CharSequence text7 = accessibilityNodeInfo17.getText();
                    if (text7 != null && text7.toString().contains("Thanh toán")) {
                        // Nếu vừa bấm Back từ màn OTP quay lại màn Thanh toán -> hủy đợt OTP cũ & mở khóa bấm Thanh toán lại!
                        if ("OTP".equals(lastScreenTag)) {
                            bookingConfirmation.reset();
                            paymentReachedTime = 0L;
                            paymentSubmittedUptimeMs = 0L;
                            actionGate.reset();
                            onUserBackedFromPaymentOrOtp("back_from_otp_to_payment");
                            sendBroadcastLog("↩ [BACK-RECOVER t=" + SystemClock.uptimeMillis() + "ms] Lùi từ màn OTP về Thanh toán → tạo đợt OTP mới & bấm Thanh toán lại.");
                        }
                        lastScreenTag = "PAYMENT";
                        if (!bookingConfirmation.hasSubmittedPayment()) {
                            if (hasCashPriceOnScreen(accessibilityNodeInfo)) {
                                pauseForUnexpectedCash();
                                accessibilityNodeInfo.recycle();
                                return;
                            }
                            List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId32 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/cbTermPolicy");
                            if (!findAccessibilityNodeInfosByViewId32.isEmpty()) {
                                AccessibilityNodeInfo accessibilityNodeInfo18 = findAccessibilityNodeInfosByViewId32.get(0);
                                if (!accessibilityNodeInfo18.isChecked()) {
                                    if (!shouldPerformAction("10. Xác nhận thanh toán", "Tích chọn Điều khoản & Chính sách")) {
                                        accessibilityNodeInfo.recycle();
                                        return;
                                    }
                                    Log.i(TAG, "⚡ Tích chọn Điều khoản & Chính sách...");
                                    if (clickNode(accessibilityNodeInfo18)) {
                                        hasClickedTermsPolicy = true;
                                    }
                                    accessibilityNodeInfo.recycle();
                                    return;
                                }
                            }
                            if (paymentReachedTime == 0) {
                                paymentReachedTime = System.currentTimeMillis();
                                sendBroadcastLog("✅ Đã tới màn hình thanh toán sau " + (snipingTriggeredTime > 0 ? paymentReachedTime - snipingTriggeredTime : 0L) + "ms; chưa bấm thanh toán.");
                            }
                            if (stopAtPayment) {
                                long currentTimeMillis2 = snipingTriggeredTime > 0 ? System.currentTimeMillis() - snipingTriggeredTime : 0L;
                                Log.i(TAG, "🛑 [AN TOÀN] ĐÃ TỚI BƯỚC THANH TOÁN THÀNH CÔNG (TỔNG THỜI GIAN: " + currentTimeMillis2 + "ms)! Dừng lại an toàn theo yêu cầu (KHÔNG bấm thanh toán/KHÔNG trừ điểm).");
                                sendBroadcastLog("🎉🎉 ĐÃ TỚI BƯỚC THANH TOÁN THÀNH CÔNG (TỔNG THỜI GIAN: " + currentTimeMillis2 + "ms)! [CHẾ ĐỘ TEST AN TOÀN] ĐÃ DỪNG LẠI TẠI ĐÂY (KHÔNG bấm thanh toán / KHÔNG trừ điểm)!");
                                triggerSuccessAlert();
                                currentState = State.SUCCESS;
                                isAutomationActive = false;
                                accessibilityNodeInfo.recycle();
                                return;
                            }
                            if (!shouldPerformAction("10. Xác nhận thanh toán", "Bấm 'Thanh toán'")) {
                                accessibilityNodeInfo.recycle();
                                return;
                            }
                            if (clickNode(accessibilityNodeInfo17)) {
                                bookingConfirmation.paymentSubmitted();
                                paymentSubmittedUptimeMs = SystemClock.uptimeMillis();
                                sendBroadcastLog("👉 Đã gửi thanh toán [t=" + paymentSubmittedUptimeMs + "ms]; chờ popup Xác nhận / màn OTP.");
                            }
                            accessibilityNodeInfo.recycle();
                            return;
                        }
                        // Fallback an toàn: đã bấm Thanh toán > 18s VÀ màn hình KHÔNG còn loading (...) mà vẫn đứng nguyên màn Thanh toán -> lùi 1 bước thử lại (tối đa 2 lần)
                        long waitPayMs = paymentSubmittedUptimeMs > 0L ? (SystemClock.uptimeMillis() - paymentSubmittedUptimeMs) : 0L;
                        if (waitPayMs >= MISSING_OTP_FALLBACK_MS && !isLoading(accessibilityNodeInfo)) {
                            if (missingOtpBackRetries < MAX_MISSING_OTP_BACK_RETRIES) {
                                missingOtpBackRetries++;
                                bookingConfirmation.reset();
                                paymentReachedTime = 0L;
                                paymentSubmittedUptimeMs = 0L;
                                actionGate.reset();
                                onUserBackedFromPaymentOrOtp("missing_otp_screen_retry_" + missingOtpBackRetries);
                                sendBroadcastLog("↩ [OTP-FALLBACK t=" + SystemClock.uptimeMillis() + "ms] Không hiện màn OTP sau " + waitPayMs + "ms → Back 1 bước thử lại (" + missingOtpBackRetries + "/" + MAX_MISSING_OTP_BACK_RETRIES + ").");
                                performGlobalAction(GLOBAL_ACTION_BACK);
                                accessibilityNodeInfo.recycle();
                                return;
                            } else {
                                sendBroadcastLog("🛑 [OTP_SCREEN_MISSING t=" + SystemClock.uptimeMillis() + "ms] Quá " + MAX_MISSING_OTP_BACK_RETRIES + " lần không hiện màn OTP — dừng an toàn.");
                                isAutomationActive = false;
                                accessibilityNodeInfo.recycle();
                                return;
                            }
                        }
                        logWaiting("Đã gửi thanh toán; chờ popup Xác nhận hoặc màn OTP...");
                    }
                }
                List<AccessibilityNodeInfo> findAccessibilityNodeInfosByText4 = accessibilityNodeInfo.findAccessibilityNodeInfosByText("Giữ chỗ thành công");
                List<AccessibilityNodeInfo> findAccessibilityNodeInfosByText5 = accessibilityNodeInfo.findAccessibilityNodeInfosByText("Mã đặt chỗ");
                List<AccessibilityNodeInfo> findAccessibilityNodeInfosByText6 = accessibilityNodeInfo.findAccessibilityNodeInfosByText("Đặt phòng thành công");
                List<AccessibilityNodeInfo> findAccessibilityNodeInfosByText7 = accessibilityNodeInfo.findAccessibilityNodeInfosByText("Đặt chỗ thành công");
                if (findAccessibilityNodeInfosByText4.isEmpty() && findAccessibilityNodeInfosByText6.isEmpty() && findAccessibilityNodeInfosByText7.isEmpty() && (findAccessibilityNodeInfosByText5.isEmpty() || !findAccessibilityNodeInfosByText.isEmpty())) {
                    for (AccessibilityNodeInfo accessibilityNodeInfo19 : accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/btnBottomRetry")) {
                        if (accessibilityNodeInfo19.isVisibleToUser() && accessibilityNodeInfo19.isEnabled()) {
                            if (SystemClock.uptimeMillis() - lastErrorRetryUptime < 800) {
                                accessibilityNodeInfo.recycle();
                                return;
                            }
                            if (!shouldPerformAction("Thử lại", "Thử lại sau lỗi máy chủ")) {
                                accessibilityNodeInfo.recycle();
                                return;
                            }
                            lastErrorRetryUptime = SystemClock.uptimeMillis();
                            Log.i(TAG, "👉 Máy chủ lag, bấm 'Thử lại'...");
                            sendBroadcastLog("👉 Máy chủ phản hồi chậm do lưu lượng cao, bấm 'Thử lại'...");
                            if (clickNode(accessibilityNodeInfo19)) {
                                viewRoomsRequested = false;
                            }
                            accessibilityNodeInfo.recycle();
                            return;
                        }
                    }
                    accessibilityNodeInfo.recycle();
                    return;
                }
                sendBroadcastLog("🎉🎉 ĐÃ HOÀN TẤT ĐẶT PHÒNG THÀNH CÔNG (TỔNG THỜI GIAN: " + (snipingTriggeredTime > 0 ? System.currentTimeMillis() - snipingTriggeredTime : 0L) + "ms)! PHÒNG ĐANG KHÓA TRONG 15 PHÚT!");
                triggerSuccessAlert();
                currentState = State.SUCCESS;
                isAutomationActive = false;
                accessibilityNodeInfo.recycle();
                return;
            }
            List<AccessibilityNodeInfo> findAccessibilityNodeInfosByText8 = accessibilityNodeInfo.findAccessibilityNodeInfosByText("Vietnamese");
            if (findAccessibilityNodeInfosByText8.isEmpty()) {
                logWaiting("Chờ danh sách quốc tịch hiển thị Vietnamese...");
                accessibilityNodeInfo.recycle();
            } else {
                if (!shouldPerformAction("7. Quốc tịch", "Chọn Vietnamese")) {
                    accessibilityNodeInfo.recycle();
                    return;
                }
                AccessibilityNodeInfo accessibilityNodeInfo20 = findAccessibilityNodeInfosByText8.get(0);
                Log.i(TAG, "⚡ Chọn quốc tịch 'Vietnamese'...");
                sendBroadcastLog("⚡ Chọn quốc tịch 'Vietnamese'...");
                clickNode(accessibilityNodeInfo20);
                accessibilityNodeInfo.recycle();
            }
        } catch (Throwable th) {
            accessibilityNodeInfo.recycle();
            throw th;
        }
    }

    private AccessibilityNodeInfo hotelSelectButton(AccessibilityNodeInfo accessibilityNodeInfo) {
        Rect rect = new Rect();
        accessibilityNodeInfo.getBoundsInScreen(rect);
        if (rect.isEmpty()) {
            return null;
        }
        for (AccessibilityNodeInfo parent = accessibilityNodeInfo.getParent(); parent != null; parent = parent.getParent()) {
            List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId = parent.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/tvRoomName");
            List<AccessibilityNodeInfo> visibleNodes = visibleNodes(parent.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/btnSelect"));
            if (!visibleNodes.isEmpty()) {
                int i = getResources().getDisplayMetrics().widthPixels;
                int i2 = Integer.MAX_VALUE;
                for (AccessibilityNodeInfo accessibilityNodeInfo2 : findAccessibilityNodeInfosByViewId) {
                    Rect rect2 = new Rect();
                    accessibilityNodeInfo2.getBoundsInScreen(rect2);
                    if (!rect2.isEmpty() && rect2.left >= 0 && rect2.left < i && rect2.top >= rect.bottom) {
                        i2 = Math.min(i2, rect2.top);
                    }
                }
                ArrayList arrayList = new ArrayList();
                ArrayList arrayList2 = new ArrayList();
                for (AccessibilityNodeInfo accessibilityNodeInfo3 : visibleNodes) {
                    Rect rect3 = new Rect();
                    accessibilityNodeInfo3.getBoundsInScreen(rect3);
                    if (accessibilityNodeInfo3.isEnabled() && !rect3.isEmpty()) {
                        arrayList.add(accessibilityNodeInfo3);
                        arrayList2.add(new int[]{rect3.top, rect3.bottom});
                    }
                }
                int selectRoomAction = BookingRules.selectRoomAction(rect.bottom, i2, arrayList2);
                if (selectRoomAction >= 0) {
                    return (AccessibilityNodeInfo) arrayList.get(selectRoomAction);
                }
                return null;
            }
        }
        return null;
    }

    private boolean isHotelRate(AccessibilityNodeInfo accessibilityNodeInfo) {
        for (AccessibilityNodeInfo parent = accessibilityNodeInfo.getParent(); parent != null; parent = parent.getParent()) {
            List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId = parent.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/tvRoomName");
            if (!findAccessibilityNodeInfosByViewId.isEmpty()) {
                List<AccessibilityNodeInfo> visibleNodes = visibleNodes(findAccessibilityNodeInfosByViewId);
                if (visibleNodes.size() != 1 || !BookingRules.isHotelRoom(text(visibleNodes.get(0)))) {
                    return false;
                }
                Rect rect = new Rect();
                Rect rect2 = new Rect();
                visibleNodes.get(0).getBoundsInScreen(rect);
                accessibilityNodeInfo.getBoundsInScreen(rect2);
                return rect.bottom <= rect2.top;
            }
        }
        return false;
    }

    private List<AccessibilityNodeInfo> visibleNodes(List<AccessibilityNodeInfo> list) {
        ArrayList arrayList = new ArrayList();
        for (AccessibilityNodeInfo accessibilityNodeInfo : list) {
            if (accessibilityNodeInfo.isVisibleToUser()) {
                arrayList.add(accessibilityNodeInfo);
            }
        }
        return arrayList;
    }

    private boolean hasCashPriceOnScreen(AccessibilityNodeInfo accessibilityNodeInfo) {
        if (accessibilityNodeInfo == null) {
            return false;
        }
        if (!accessibilityNodeInfo.findAccessibilityNodeInfosByText("Không sử dụng điểm").isEmpty()) {
            return true;
        }
        if (!accessibilityNodeInfo.findAccessibilityNodeInfosByText("Tổng điểm").isEmpty() || !accessibilityNodeInfo.findAccessibilityNodeInfosByText("điểm/đêm").isEmpty() || !accessibilityNodeInfo.findAccessibilityNodeInfosByText("điểm").isEmpty() || !accessibilityNodeInfo.findAccessibilityNodeInfosByText("Điểm").isEmpty()) {
            return false;
        }
        if (!accessibilityNodeInfo.findAccessibilityNodeInfosByText("Tổng giá").isEmpty()) {
            return true;
        }
        for (AccessibilityNodeInfo accessibilityNodeInfo2 : accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/tvPriceBottom")) {
            if (accessibilityNodeInfo2.getText() != null) {
                String charSequence = accessibilityNodeInfo2.getText().toString();
                if (charSequence.toLowerCase(Locale.ROOT).contains("điểm")) {
                    return false;
                }
                if (charSequence.contains("VNĐ") || charSequence.contains("VND") || charSequence.endsWith("đ") || charSequence.contains(" đ") || charSequence.contains(".000")) {
                    return true;
                }
            }
        }
        return false;
    }

    private boolean fillGuestFieldsIfEmpty(AccessibilityNodeInfo accessibilityNodeInfo) {
        CharSequence text;
        CharSequence text2;
        String str;
        String str2;
        String str3;
        if (accessibilityNodeInfo == null) {
            return false;
        }
        List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/tietLastName");
        boolean z = false;
        for (int i = 0; i < findAccessibilityNodeInfosByViewId.size(); i++) {
            AccessibilityNodeInfo accessibilityNodeInfo2 = findAccessibilityNodeInfosByViewId.get(i);
            if (accessibilityNodeInfo2.isEnabled() && (accessibilityNodeInfo2.getText() == null || accessibilityNodeInfo2.getText().toString().trim().isEmpty())) {
                synchronized (configuredGuests) {
                    int i2 = i + 1;
                    if (i2 >= configuredGuests.size()) {
                        i2 = 0;
                    }
                    str3 = configuredGuests.get(i2).lastName;
                }
                setText(accessibilityNodeInfo2, str3);
                z = true;
            }
        }
        List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId2 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/tietFirstName");
        for (int i3 = 0; i3 < findAccessibilityNodeInfosByViewId2.size(); i3++) {
            AccessibilityNodeInfo accessibilityNodeInfo3 = findAccessibilityNodeInfosByViewId2.get(i3);
            if (accessibilityNodeInfo3.isEnabled() && (accessibilityNodeInfo3.getText() == null || accessibilityNodeInfo3.getText().toString().trim().isEmpty())) {
                synchronized (configuredGuests) {
                    int i4 = i3 + 1;
                    if (i4 >= configuredGuests.size()) {
                        i4 = 0;
                    }
                    str2 = configuredGuests.get(i4).firstName;
                }
                setText(accessibilityNodeInfo3, str2);
                z = true;
            }
        }
        List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId3 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/tietPhone");
        int i5 = 0;
        while (i5 < findAccessibilityNodeInfosByViewId3.size()) {
            AccessibilityNodeInfo accessibilityNodeInfo4 = findAccessibilityNodeInfosByViewId3.get(i5);
            if (accessibilityNodeInfo4.isEnabled() && ((text2 = accessibilityNodeInfo4.getText()) == null || text2.toString().trim().isEmpty() || text2.length() < 9)) {
                synchronized (configuredGuests) {
                    str = configuredGuests.get(i5 < configuredGuests.size() ? i5 : 0).phone;
                }
                setText(accessibilityNodeInfo4, str);
                z = true;
            }
            i5++;
        }
        List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId4 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/tietNationality");
        for (int i6 = 0; i6 < findAccessibilityNodeInfosByViewId4.size(); i6++) {
            AccessibilityNodeInfo accessibilityNodeInfo5 = findAccessibilityNodeInfosByViewId4.get(i6);
            if (accessibilityNodeInfo5.isEnabled() && ((text = accessibilityNodeInfo5.getText()) == null || text.toString().trim().isEmpty())) {
                if (!shouldPerformAction("7. Quốc tịch", "Mở chọn quốc tịch khách " + (i6 + 1))) {
                    return z;
                }
                Log.i(TAG, "👉 Bấm chọn Quốc tịch cho khách...");
                sendBroadcastLog("👉 Bấm chọn Quốc tịch cho khách...");
                clickNode(accessibilityNodeInfo5);
                return true;
            }
        }
        return z;
    }

    private boolean swipeUpBottom() {
        if (Build.VERSION.SDK_INT >= 24) {
            Path path = new Path();
            path.moveTo(540.0f, 1850.0f);
            path.lineTo(540.0f, 1000.0f);
            GestureDescription.Builder builder = new GestureDescription.Builder();
            builder.addStroke(new GestureDescription.StrokeDescription(path, 0L, 80L));
            boolean dispatchGesture = dispatchGesture(builder.build(), null, null);
            if (dispatchGesture) {
                actionGate.actionAccepted(this.processingFingerprint, SystemClock.uptimeMillis());
            }
            return dispatchGesture;
        }
        return false;
    }

    private boolean tapAt(int i, int i2) {
        if (Build.VERSION.SDK_INT >= 24) {
            Path path = new Path();
            path.moveTo(i, i2);
            GestureDescription.Builder builder = new GestureDescription.Builder();
            builder.addStroke(new GestureDescription.StrokeDescription(path, 0L, 10L));
            return dispatchGesture(builder.build(), null, null);
        }
        return false;
    }

    private boolean typeHotelName(AccessibilityNodeInfo accessibilityNodeInfo) {
        EditorInfo currentInputEditorInfo;
        if (Build.VERSION.SDK_INT < 33) {
            logWaiting("Typed hotel search requires Android 13+; enter the hotel name manually.");
            return false;
        }
        if (!accessibilityNodeInfo.isFocused()) {
            accessibilityNodeInfo.performAction(1);
            return false;
        }
        InputMethod inputMethod = getInputMethod();
        if (inputMethod == null || inputMethod.getCurrentInputConnection() == null || (currentInputEditorInfo = inputMethod.getCurrentInputEditorInfo()) == null || !"net.cloudhms.booking.vinpearl".equals(currentInputEditorInfo.packageName)) {
            return false;
        }
        final InputMethod.AccessibilityInputConnection currentInputConnection = inputMethod.getCurrentInputConnection();
        HotelTextInput.type(text(accessibilityNodeInfo), targetHotelName, new HotelTextInput.Editor() { // from class: com.vinpearl.pointsniper.PointSniperAccessibilityService.6
            @Override // com.vinpearl.pointsniper.HotelTextInput.Editor
            public void selectAll(int i) {
                currentInputConnection.setSelection(0, i);
            }

            @Override // com.vinpearl.pointsniper.HotelTextInput.Editor
            public void commit(String str) {
                currentInputConnection.commitText(str, 1, null);
            }
        });
        hotelInputPending = targetHotelName;
        hotelInputSentAt = SystemClock.uptimeMillis();
        actionGate.actionAccepted(this.processingFingerprint, hotelInputSentAt, "hotel-typing");
        return true;
    }

    private boolean setText(AccessibilityNodeInfo accessibilityNodeInfo, String str) {
        if (accessibilityNodeInfo == null) {
            return false;
        }
        String str2 = "text:" + accessibilityNodeInfo.hashCode() + ":" + str;
        if (!actionGate.canAct(str2, SystemClock.uptimeMillis())) {
            return false;
        }
        accessibilityNodeInfo.performAction(1);
        Bundle bundle = new Bundle();
        bundle.putCharSequence("ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE", str);
        boolean performAction = accessibilityNodeInfo.performAction(2097152, bundle);
        if (performAction) {
            actionGate.actionAccepted(this.processingFingerprint, SystemClock.uptimeMillis(), str2);
        }
        return performAction;
    }

    /* JADX INFO: Access modifiers changed from: private */
    public boolean clickNode(AccessibilityNodeInfo accessibilityNodeInfo) {
        long nowUptime = SystemClock.uptimeMillis();
        boolean alreadyChecked = this.actionGateCheckedInTick;
        this.actionGateCheckedInTick = false;
        if (accessibilityNodeInfo == null || !accessibilityNodeInfo.isVisibleToUser() || !accessibilityNodeInfo.isEnabled()) {
            return false;
        }
        if (!alreadyChecked && !actionGate.canAct(this.requestedAction, nowUptime)) {
            return false;
        }
        boolean clicked = false;
        AccessibilityNodeInfo cur = accessibilityNodeInfo;
        while (cur != null && !cur.isClickable()) {
            AccessibilityNodeInfo parent = cur.getParent();
            if (cur != accessibilityNodeInfo) {
                cur.recycle();
            }
            cur = parent;
        }
        if (cur != null) {
            try {
                if (cur.isEnabled() && cur.performAction(16)) {
                    clicked = true;
                }
            } finally {
                if (cur != accessibilityNodeInfo) {
                    cur.recycle();
                }
            }
        }
        if (!clicked) {
            Rect rect = new Rect();
            accessibilityNodeInfo.getBoundsInScreen(rect);
            if (!rect.isEmpty() && tapAt(rect.centerX(), rect.centerY())) {
                clicked = true;
            }
        }
        if (clicked) {
            actionGate.actionAccepted(this.processingFingerprint, nowUptime, this.requestedAction);
            Log.i(TAG, "⚡ [ACT t=" + nowUptime + "ms] " + this.requestedAction);
        }
        return clicked;
    }

    private static void clearFlowProgress() {
        bookingConfirmation.reset();
        hotelInputPending = "";
        hotelInputSentAt = -1000L;
        calendarCheckInSelected = false;
        calendarDaysSelected = false;
        contractSelectionPending = false;
        contractScrollForward = true;
        selectedContractYear = 0;
        viewRoomsRequested = false;
        hasClickedCopyProfile = false;
        hasClickedTermsPolicy = false;
        paymentReachedTime = 0L;
        actionGate.reset();
        lastResearchUptime = -3000L;
        lastErrorRetryUptime = -800L;
        occupancyConfirmUptime = -1L;
        occupancyConfirmAttempts = 0;
        dateConfirmUptime = -1L;
        contractConfirmUptime = -1L;
        lastWaitLogTime = 0L;
        lastScreenTag = "";
        paymentSubmittedUptimeMs = 0L;
        missingOtpBackRetries = 0;
    }

    private String text(AccessibilityNodeInfo accessibilityNodeInfo) {
        return (accessibilityNodeInfo == null || accessibilityNodeInfo.getText() == null) ? "" : accessibilityNodeInfo.getText().toString();
    }

    private boolean dateOnSearchMatches(AccessibilityNodeInfo accessibilityNodeInfo, String str, LocalDate localDate) {
        List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/" + str + "_date_tv");
        List<AccessibilityNodeInfo> findAccessibilityNodeInfosByViewId2 = accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/" + str + "_month_tv");
        return (findAccessibilityNodeInfosByViewId.isEmpty() || findAccessibilityNodeInfosByViewId2.isEmpty() || !BookingRules.dateMatches(text(findAccessibilityNodeInfosByViewId.get(0)), text(findAccessibilityNodeInfosByViewId2.get(0)), localDate)) ? false : true;
    }

    private AccessibilityNodeInfo findHotelResult(AccessibilityNodeInfo accessibilityNodeInfo, AccessibilityNodeInfo accessibilityNodeInfo2) {
        AccessibilityNodeInfo findHotelResult;
        String viewIdResourceName = accessibilityNodeInfo.getViewIdResourceName();
        if (accessibilityNodeInfo.equals(accessibilityNodeInfo2) || (viewIdResourceName != null && (viewIdResourceName.endsWith("/vLastSearch") || viewIdResourceName.endsWith("/search_et")))) {
            return null;
        }
        if (accessibilityNodeInfo.isVisibleToUser() && BookingRules.sameHotel(text(accessibilityNodeInfo), targetHotelName)) {
            return accessibilityNodeInfo;
        }
        for (int i = 0; i < accessibilityNodeInfo.getChildCount(); i++) {
            AccessibilityNodeInfo child = accessibilityNodeInfo.getChild(i);
            if (child != null && (findHotelResult = findHotelResult(child, accessibilityNodeInfo2)) != null) {
                return findHotelResult;
            }
        }
        return null;
    }

    private int readLiveCount(AccessibilityNodeInfo accessibilityNodeInfo, String str, String str2) {
        int countInGroup;
        for (AccessibilityNodeInfo accessibilityNodeInfo2 : accessibilityNodeInfo.findAccessibilityNodeInfosByViewId("net.cloudhms.booking.vinpearl:id/" + str)) {
            if (accessibilityNodeInfo2.isVisibleToUser() && (countInGroup = BookingRules.countInGroup(accessibilityNodeInfo2, LIVE_COUNT_TREE, str, str2)) >= 0) {
                return countInGroup;
            }
        }
        return -1;
    }

    private boolean tapNodeOnce(AccessibilityNodeInfo accessibilityNodeInfo) {
        long nowUptime = SystemClock.uptimeMillis();
        boolean alreadyChecked = this.actionGateCheckedInTick;
        this.actionGateCheckedInTick = false;
        if (accessibilityNodeInfo == null || !accessibilityNodeInfo.isVisibleToUser() || !accessibilityNodeInfo.isEnabled()) {
            return false;
        }
        if (!alreadyChecked && !actionGate.canAct(this.requestedAction, nowUptime)) {
            return false;
        }
        boolean z = false;
        Rect rect = new Rect();
        accessibilityNodeInfo.getBoundsInScreen(rect);
        if (!rect.isEmpty() && tapAt(rect.centerX(), rect.centerY())) {
            z = true;
        }
        if (z) {
            actionGate.actionAccepted(this.processingFingerprint, nowUptime, this.requestedAction);
            Log.i(TAG, "⚡ [TAP t=" + nowUptime + "ms] " + this.requestedAction);
        }
        return z;
    }

    private boolean scrollContent(AccessibilityNodeInfo accessibilityNodeInfo) {
        return scrollContent(accessibilityNodeInfo, true);
    }

    private boolean scrollContent(AccessibilityNodeInfo accessibilityNodeInfo, boolean z) {
        if (accessibilityNodeInfo.isVisibleToUser() && accessibilityNodeInfo.isScrollable()) {
            if (accessibilityNodeInfo.performAction(z ? 4096 : 8192)) {
                actionGate.actionAccepted(this.processingFingerprint, SystemClock.uptimeMillis());
                return true;
            }
        }
        for (int i = 0; i < accessibilityNodeInfo.getChildCount(); i++) {
            AccessibilityNodeInfo child = accessibilityNodeInfo.getChild(i);
            if (child != null && scrollContent(child, z)) {
                return true;
            }
        }
        return false;
    }

    private long uiFingerprint(AccessibilityNodeInfo accessibilityNodeInfo) {
        return uiFingerprintBounded(accessibilityNodeInfo, 0, new int[]{0});
    }

    private long uiFingerprintBounded(AccessibilityNodeInfo accessibilityNodeInfo, int depth, int[] visited) {
        if (accessibilityNodeInfo == null || depth > 8 || visited[0] >= 96 || !accessibilityNodeInfo.isVisibleToUser()) {
            return 0L;
        }
        visited[0]++;
        String viewIdResourceName = accessibilityNodeInfo.getViewIdResourceName();
        CharSequence contentDescription = accessibilityNodeInfo.getContentDescription();
        long hashCode = 527 + (viewIdResourceName == null ? 0 : viewIdResourceName.hashCode());
        hashCode = (hashCode * 31) + text(accessibilityNodeInfo).hashCode();
        hashCode = (hashCode * 31) + (contentDescription == null ? 0 : contentDescription.toString().hashCode());
        hashCode = (hashCode * 31) + accessibilityNodeInfo.getWindowId();
        hashCode = (hashCode * 31) + (accessibilityNodeInfo.isChecked() ? 1L : 0L);
        hashCode = (hashCode * 31) + (accessibilityNodeInfo.isSelected() ? 1L : 0L);
        hashCode = (hashCode * 31) + (accessibilityNodeInfo.isEnabled() ? 1L : 0L);
        int childCount = accessibilityNodeInfo.getChildCount();
        for (int i = 0; i < childCount && visited[0] < 96; i++) {
            AccessibilityNodeInfo child = accessibilityNodeInfo.getChild(i);
            if (child != null) {
                try {
                    hashCode = (hashCode * 31) + uiFingerprintBounded(child, depth + 1, visited);
                } finally {
                    child.recycle();
                }
            }
        }
        return hashCode;
    }

    private boolean isLoading(AccessibilityNodeInfo accessibilityNodeInfo) {
        if (accessibilityNodeInfo.isVisibleToUser()) {
            CharSequence className = accessibilityNodeInfo.getClassName();
            String normalize = BookingRules.normalize(text(accessibilityNodeInfo));
            if ((className != null && className.toString().endsWith("ProgressBar")) || normalize.equals("dang tai") || normalize.equals("dang tai du lieu") || normalize.equals("loading")) {
                return true;
            }
        }
        for (int i = 0; i < accessibilityNodeInfo.getChildCount(); i++) {
            AccessibilityNodeInfo child = accessibilityNodeInfo.getChild(i);
            if (child != null && isLoading(child)) {
                return true;
            }
        }
        return false;
    }

    private void logWaiting(String str) {
        long currentTimeMillis = System.currentTimeMillis();
        if (currentTimeMillis - lastWaitLogTime > 5000) {
            lastWaitLogTime = currentTimeMillis;
            sendBroadcastLog("⏳ " + str);
        }
    }

    private void pauseForUnexpectedCash() {
        isAutomationActive = false;
        sendBroadcastLog("⚠️ Dừng tự động: kết quả đang là giá tiền mặt. Giữ nguyên màn hình để kiểm tra hợp đồng điểm.");
    }

    private void triggerSuccessAlert() {
        try {
            Vibrator vibrator = (Vibrator) getSystemService("vibrator");
            if (vibrator != null) {
                vibrator.vibrate(new long[]{0, 1000, 300, 1000, 300, 1000}, -1);
            }
            Ringtone ringtone = RingtoneManager.getRingtone(getApplicationContext(), RingtoneManager.getDefaultUri(1));
            if (ringtone != null) {
                ringtone.play();
            }
        } catch (Exception e) {
        }
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void sendBroadcastLog(String str) {
        Log.i(TAG, str);
        LogForwarder fwd = externalLogForwarder;
        if (fwd != null) {
            try {
                fwd.onLog(str);
            } catch (Exception ignored) {
            }
        }
        Intent intent = new Intent("com.vinpearl.SNIPER_LOG");
        intent.setPackage(getPackageName());
        intent.putExtra("log", str);
        intent.putExtra("found", false);
        sendBroadcast(intent);
    }

    @Override // android.accessibilityservice.AccessibilityService
    public void onInterrupt() {
        Log.i(TAG, "PointSniperAccessibilityService interrupted");
    }
}
