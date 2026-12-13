package com.vinpearl.pointsniper;

import com.vinpearl.pointsniper.BookingRules;

/* loaded from: classes.dex */
final class BookingConfirmation {
    static final long RETRY_INTERVAL_MS = 250L;
    private int confirmationAttempts;
    private long lastAttemptAt;
    private boolean paymentSubmitted;
    private boolean stalled;

    interface Ui<N> extends BookingRules.Tree<N> {
        boolean click(N n);

        boolean clickable(N n);

        void confirmationStalled();

        boolean enabled(N n);

        N parent(N n);

        long uptimeMs();
    }

    BookingConfirmation() {
    }

    synchronized void paymentSubmitted() {
        this.paymentSubmitted = true;
    }

    synchronized boolean hasSubmittedPayment() {
        return this.paymentSubmitted;
    }

    synchronized void reset() {
        this.paymentSubmitted = false;
        this.confirmationAttempts = 0;
        this.lastAttemptAt = 0L;
        this.stalled = false;
    }

    /* JADX WARN: Multi-variable type inference failed */
    synchronized <N> boolean handle(N n, Ui<N> ui) {
        if (!this.paymentSubmitted) {
            return false;
        }
        N findButton = findButton(n, ui);
        if (findButton == null) {
            return false;
        }
        long uptimeMs = ui.uptimeMs();
        if (this.confirmationAttempts > 0 && uptimeMs - this.lastAttemptAt < RETRY_INTERVAL_MS) {
            return true;
        }
        if (this.confirmationAttempts >= 3) {
            if (!this.stalled) {
                this.stalled = true;
                ui.confirmationStalled();
            }
            return true;
        }
        if (ui.click(findButton)) {
            this.confirmationAttempts++;
            this.lastAttemptAt = uptimeMs;
        }
        return true;
    }

    private <N> N findButton(N n, Ui<N> ui) {
        if (n == null || !ui.visible(n) || !ui.enabled(n)) {
            return null;
        }
        if (BookingRules.normalize(ui.text(n)).equals("xac nhan")) {
            if (ui.clickable(n)) {
                return n;
            }
            N parent = ui.parent(n);
            if (parent != null && ui.visible(parent) && ui.enabled(parent) && ui.clickable(parent) && ui.childCount(parent) <= 2) {
                return parent;
            }
        }
        for (int i = 0; i < ui.childCount(n); i++) {
            N n2 = (N) findButton(ui.child(n, i), ui);
            if (n2 != null) {
                return n2;
            }
        }
        return null;
    }
}
