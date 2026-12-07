# YUNO TECH — R8 / ProGuard Obfuscation Rules (Chống dịch ngược tối đa cho bản Release)
-optimizationpasses 5
-allowaccessmodification
-repackageclasses 'o'
-overloadaggressively
-renamesourcefileattribute SourceFile
-keepattributes Signature,*Annotation*

# Xóa toàn bộ Log debug trong bản release
-assumenosideeffects class android.util.Log {
    public static boolean isLoggable(java.lang.String, int);
    public static int v(...);
    public static int d(...);
    public static int i(...);
}

# Giữ đúng các Android Entry Points trong Manifest
-keep public class com.hoanvuonq.bookingmobile.MainActivity { *; }
-keep public class com.hoanvuonq.bookingmobile.bridge.BridgePollerService { *; }
-keep public class com.hoanvuonq.bookingmobile.accessibility.MyVinpearlAccessibilityService { *; }
-keep public class com.hoanvuonq.bookingmobile.overlay.FloatingBubbleService { *; }
-keep public class com.hoanvuonq.bookingmobile.profile.WorkProfileReceiver { *; }

# Giữ Gson serialization & Shizuku reflection
-keep class com.hoanvuonq.bookingmobile.api.** { *; }
-keep class rikka.shizuku.** { *; }
-dontwarn rikka.shizuku.**
-dontwarn okhttp3.**
-dontwarn okio.**

