package com.vinpearl.pointsniper;

/* loaded from: classes.dex */
final class UiActionGate {
    static final long FAST_GATE_MS = 180L;
    static final long SLOW_GATE_MS = 650L;
    static final long EXPECTED_VALUE_WAIT_MS = 350L;

    private String acceptedAction;
    private long acceptedAt;
    private long acceptedFingerprint;
    private boolean awaitingChange;

    UiActionGate() {
    }

    static boolean awaitingExpectedValue(boolean z, long j, long j2) {
        return !z && j >= 0 && j2 - j < EXPECTED_VALUE_WAIT_MS;
    }

    private static long cooldownForAction(String action) {
        if (action == null) {
            return FAST_GATE_MS;
        }
        String low = action.toLowerCase();
        if (low.contains("cuộn") || low.contains("cuon") || low.contains("thử lại") || low.contains("tìm kiếm lại") || low.equals("hotel-typing")) {
            return SLOW_GATE_MS;
        }
        return FAST_GATE_MS;
    }

    synchronized boolean canProcess(long j, long j2) {
        boolean z = true;
        if (this.awaitingChange && j == this.acceptedFingerprint) {
            z = j2 - this.acceptedAt >= cooldownForAction(this.acceptedAction);
        }
        return z;
    }

    synchronized void actionAccepted(long j, long j2) {
        actionAccepted(j, j2, null);
    }

    synchronized boolean canAct(String str, long j) {
        boolean z = true;
        if (str != null && str.equals(this.acceptedAction)) {
            z = j - this.acceptedAt >= cooldownForAction(str);
        }
        return z;
    }

    synchronized void actionAccepted(long j, long j2, String str) {
        this.awaitingChange = true;
        this.acceptedFingerprint = j;
        this.acceptedAt = j2;
        this.acceptedAction = str;
    }

    synchronized void reset() {
        this.awaitingChange = false;
        this.acceptedAction = null;
    }
}
