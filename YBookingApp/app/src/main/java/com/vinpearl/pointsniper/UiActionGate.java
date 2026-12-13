package com.vinpearl.pointsniper;

/* loaded from: classes.dex */
final class UiActionGate {
    private String acceptedAction;
    private long acceptedAt;
    private long acceptedFingerprint;
    private boolean awaitingChange;

    UiActionGate() {
    }

    static boolean awaitingExpectedValue(boolean z, long j, long j2) {
        return !z && j >= 0 && j2 - j < 1000;
    }

    synchronized boolean canProcess(long j, long j2) {
        // FIX: jadx dropped the default. Smali returns true unless we're awaiting a change
        // on the same fingerprint and less than 1000 ms have passed.
        boolean z = true;
        if (this.awaitingChange && j == this.acceptedFingerprint) {
            z = j2 - this.acceptedAt >= 1000;
        }
        return z;
    }

    synchronized void actionAccepted(long j, long j2) {
        actionAccepted(j, j2, null);
    }

    synchronized boolean canAct(String str, long j) {
        // FIX: same as canProcess — default true; only throttle repeats of the same action
        // inside 1000 ms.
        boolean z = true;
        if (str != null) {
            if (str.equals(this.acceptedAction)) {
                z = j - this.acceptedAt >= 1000;
            }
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
