/*
 * MyVinpearl 6.2.3 — mint Play Integrity + reCAPTCHA token từ trong process app thật
 *
 * Chạy:
 *   frida -U -f net.cloudhms.booking.vinpearl -l frida_myvinpearl.js
 *   (hoặc gắn vào app đang chạy:  frida -U -n MyVinpearl -l frida_myvinpearl.js)
 *
 * Python:
 *   script.exports_sync.config()
 *   script.exports_sync.mint_integrity("create_booking_" + str(int(time.time()*1000)))
 *   script.exports_sync.mint_recaptcha("create_booking_btb")
 *   script.exports_sync.both("create_booking_" + str(int(time.time()*1000)))
 *
 * Ghi chú: PHẢI dùng app bản Play thật (không mod, không đổi cert).
 * Token mang package + cert của app; app khác sinh token là vô nghĩa.
 */

var PlayIntegrityHelper = null;
var AppConfig = null;
var PrepBuilder = null;
var TokBuilder = null;
var Tasks = null;
var TimeUnit = null;
var LongCls = null;
var Recaptcha = null;
var RecaptchaAction = null;
var ActivityThread = null;

var cachedProvider = null;

function log(s) {
    console.log("[vp] " + s);
}

Java.perform(function () {
    PlayIntegrityHelper = Java.use('net.cloudhms.hmsbase.helper.PlayIntegrityHelper');
    AppConfig = Java.use('net.cloudhms.booking.base.AppConfig');
    PrepBuilder = Java.use('com.google.android.play.core.integrity.StandardIntegrityManager$PrepareIntegrityTokenRequest$Builder');
    TokBuilder = Java.use('com.google.android.play.core.integrity.StandardIntegrityManager$StandardIntegrityTokenRequest$Builder');
    Tasks = Java.use('com.google.android.gms.tasks.Tasks');
    TimeUnit = Java.use('java.util.concurrent.TimeUnit');
    LongCls = Java.use('java.lang.Long');
    Recaptcha = Java.use('com.google.android.recaptcha.Recaptcha');
    RecaptchaAction = Java.use('com.google.android.recaptcha.RecaptchaAction');
    ActivityThread = Java.use('android.app.ActivityThread');
    log("classes ready");
});

function getCpn() {
    var v = PlayIntegrityHelper.CLOUD_PROJECT_NUMBER.value;
    return v === null ? "" : String(v);
}

function getSiteKey() {
    try {
        return String(AppConfig.INSTANCE.value.getGoogleCapcha());
    } catch (e) {
        return "";
    }
}

function getProvider() {
    if (cachedProvider !== null) return cachedProvider;
    var mgr = PlayIntegrityHelper.standardIntegrityManager.value;
    if (mgr === null) throw new Error("standardIntegrityManager == null (app chưa init xong)");
    var cpn = getCpn();
    if (!cpn) throw new Error("CLOUD_PROJECT_NUMBER rỗng (Remote Config chưa load)");
    var req = PrepBuilder.builder()
        .setCloudProjectNumber(LongCls.parseLong(cpn))
        .build();
    cachedProvider = Tasks.await(mgr.prepareIntegrityToken(req), 15, TimeUnit.SECONDS.value);
    log("provider ready (cpn=" + cpn + ")");
    return cachedProvider;
}

function mintIntegrity(action) {
    var helper = PlayIntegrityHelper.INSTANCE.value;
    var hash = String(helper.createActionHash(action));
    var provider = getProvider();
    var req = TokBuilder.builder().setRequestHash(hash).build();
    var tokObj = Tasks.await(provider.request(req), 15, TimeUnit.SECONDS.value);
    var token = String(tokObj.token());
    log("integrity ok (" + token.length + " chars, hash=" + hash + ")");
    return { request_hash: hash, token: token, action: action };
}

function mintRecaptcha(action) {
    var app = ActivityThread.currentApplication();
    var siteKey = getSiteKey();
    if (!siteKey) throw new Error("GOOGLE_CAPCHA rỗng (Remote Config chưa load)");
    var client = Tasks.await(Recaptcha.getTasksClient(app, siteKey), 20, TimeUnit.SECONDS.value);
    var act = RecaptchaAction.Companion.value.custom(action);
    var token = String(Tasks.await(client.executeTask(act), 20, TimeUnit.SECONDS.value));
    log("recaptcha ok (" + token.length + " chars)");
    return token;
}

rpc.exports = {
    config: function () {
        return {
            package: "net.cloudhms.booking.vinpearl",
            cloud_project_number: getCpn(),
            recaptcha_site_key: getSiteKey(),
            endpoint: "mobile-vinpearl/booking/create",
            header: "X-Integrity-Token"
        };
    },
    mint_integrity: function (action) {
        return mintIntegrity(action);
    },
    mint_recaptcha: function (action) {
        return mintRecaptcha(action);
    },
    both: function (action) {
        return {
            integrity: mintIntegrity(action),
            recaptcha: mintRecaptcha("create_booking_btb")
        };
    },
    reset_provider: function () {
        cachedProvider = null;
        return true;
    }
};
