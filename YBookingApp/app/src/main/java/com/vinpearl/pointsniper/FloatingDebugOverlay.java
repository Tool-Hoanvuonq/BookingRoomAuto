package com.vinpearl.pointsniper;

import android.content.Context;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.util.TypedValue;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

/* loaded from: classes.dex */
public class FloatingDebugOverlay {
    private static final String TAG = "FloatingDebugOverlay";
    private OnOverlayActionListener actionListener;
    private Button btnAutoToggle;
    private Button btnNextStep;
    private FrameLayout bubbleView;
    private final Context context;
    private WindowManager.LayoutParams layoutParams;
    private LinearLayout panelView;
    private FrameLayout rootContainer;
    private TextView tvScreenTitle;
    private TextView tvStepLog;
    private final WindowManager windowManager;
    private boolean isShowing = false;
    private boolean isExpanded = true;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    public interface OnOverlayActionListener {
        void onAutoToggled(boolean z);

        void onCloseClicked();

        void onNextStepClicked();
    }

    public FloatingDebugOverlay(Context context) {
        this.context = context;
        this.windowManager = (WindowManager) context.getSystemService("window");
        initViews();
    }

    public void setActionListener(OnOverlayActionListener onOverlayActionListener) {
        this.actionListener = onOverlayActionListener;
    }

    /* JADX INFO: Access modifiers changed from: private */
    public int dp(float f) {
        return (int) TypedValue.applyDimension(1, f, this.context.getResources().getDisplayMetrics());
    }

    private void initViews() {
        this.layoutParams = new WindowManager.LayoutParams(-2, -2, Build.VERSION.SDK_INT >= 26 ? 2032 : 2002, 264, -3);
        this.layoutParams.gravity = 8388659;
        this.layoutParams.x = dp(16.0f);
        this.layoutParams.y = dp(70.0f);
        this.rootContainer = new FrameLayout(this.context);
        this.bubbleView = new FrameLayout(this.context);
        int dp = dp(52.0f);
        this.bubbleView.setLayoutParams(new FrameLayout.LayoutParams(dp, dp));
        GradientDrawable gradientDrawable = new GradientDrawable();
        gradientDrawable.setShape(1);
        gradientDrawable.setColor(Color.parseColor("#E60D1322"));
        gradientDrawable.setStroke(dp(2.0f), Color.parseColor("#F59E0B"));
        this.bubbleView.setBackground(gradientDrawable);
        TextView textView = new TextView(this.context);
        textView.setText("🎯");
        textView.setTextSize(2, 22.0f);
        textView.setGravity(17);
        this.bubbleView.addView(textView, new FrameLayout.LayoutParams(-1, -1));
        this.bubbleView.setVisibility(8);
        this.bubbleView.setOnTouchListener(new View.OnTouchListener() { // from class: com.vinpearl.pointsniper.FloatingDebugOverlay.1
            private float initialTouchX;
            private float initialTouchY;
            private int initialX;
            private int initialY;
            private boolean isDrag = false;

            @Override // android.view.View.OnTouchListener
            public boolean onTouch(View view, MotionEvent motionEvent) {
                switch (motionEvent.getAction()) {
                    case 0:
                        this.initialX = FloatingDebugOverlay.this.layoutParams.x;
                        this.initialY = FloatingDebugOverlay.this.layoutParams.y;
                        this.initialTouchX = motionEvent.getRawX();
                        this.initialTouchY = motionEvent.getRawY();
                        this.isDrag = false;
                        return true;
                    case 1:
                        if (!this.isDrag) {
                            FloatingDebugOverlay.this.expandPanel();
                        }
                        return true;
                    case 2:
                        int rawX = (int) (motionEvent.getRawX() - this.initialTouchX);
                        int rawY = (int) (motionEvent.getRawY() - this.initialTouchY);
                        if (Math.abs(rawX) > 10 || Math.abs(rawY) > 10) {
                            this.isDrag = true;
                            FloatingDebugOverlay.this.layoutParams.x = this.initialX + rawX;
                            FloatingDebugOverlay.this.layoutParams.y = this.initialY + rawY;
                            try {
                                if (FloatingDebugOverlay.this.isShowing && FloatingDebugOverlay.this.rootContainer.isAttachedToWindow()) {
                                    FloatingDebugOverlay.this.windowManager.updateViewLayout(FloatingDebugOverlay.this.rootContainer, FloatingDebugOverlay.this.layoutParams);
                                }
                            } catch (Exception e) {
                            }
                        }
                        return true;
                    default:
                        return false;
                }
            }
        });
        this.panelView = new LinearLayout(this.context);
        this.panelView.setOrientation(1);
        this.panelView.setLayoutParams(new LinearLayout.LayoutParams(dp(320.0f), -2));
        this.panelView.setPadding(dp(12.0f), dp(10.0f), dp(12.0f), dp(12.0f));
        GradientDrawable gradientDrawable2 = new GradientDrawable();
        gradientDrawable2.setColor(Color.parseColor("#F20A0E17"));
        gradientDrawable2.setCornerRadius(dp(14.0f));
        gradientDrawable2.setStroke(dp(1.5f), Color.parseColor("#F59E0B"));
        this.panelView.setBackground(gradientDrawable2);
        LinearLayout linearLayout = new LinearLayout(this.context);
        linearLayout.setOrientation(0);
        linearLayout.setGravity(16);
        linearLayout.setPadding(0, 0, 0, dp(6.0f));
        TextView textView2 = new TextView(this.context);
        textView2.setText("👑 TEST TỪNG BƯỚC");
        textView2.setTextColor(Color.parseColor("#F59E0B"));
        textView2.setTextSize(2, 13.0f);
        textView2.setTypeface(Typeface.DEFAULT_BOLD);
        linearLayout.addView(textView2, new LinearLayout.LayoutParams(0, -2, 1.0f));
        TextView textView3 = new TextView(this.context);
        textView3.setText(" ➖ ");
        textView3.setTextColor(Color.parseColor("#94A3B8"));
        textView3.setTextSize(2, 15.0f);
        textView3.setPadding(dp(10.0f), dp(6.0f), dp(10.0f), dp(6.0f));
        textView3.setClickable(true);
        textView3.setOnClickListener(new View.OnClickListener() { // from class: com.vinpearl.pointsniper.FloatingDebugOverlay.2
            @Override // android.view.View.OnClickListener
            public void onClick(View view) {
                Log.i(FloatingDebugOverlay.TAG, "➖ Minimize button clicked!");
                FloatingDebugOverlay.this.collapseToBubble();
            }
        });
        linearLayout.addView(textView3);
        TextView textView4 = new TextView(this.context);
        textView4.setText(" ✖ ");
        textView4.setTextColor(Color.parseColor("#EF4444"));
        textView4.setTextSize(2, 15.0f);
        textView4.setPadding(dp(10.0f), dp(6.0f), dp(10.0f), dp(6.0f));
        textView4.setClickable(true);
        textView4.setOnClickListener(new View.OnClickListener() { // from class: com.vinpearl.pointsniper.FloatingDebugOverlay.3
            @Override // android.view.View.OnClickListener
            public void onClick(View view) {
                Log.i(FloatingDebugOverlay.TAG, "✖ Close button clicked!");
                FloatingDebugOverlay.this.hide();
                if (FloatingDebugOverlay.this.actionListener != null) {
                    FloatingDebugOverlay.this.actionListener.onCloseClicked();
                }
            }
        });
        linearLayout.addView(textView4);
        this.panelView.addView(linearLayout);
        textView2.setOnTouchListener(new View.OnTouchListener() { // from class: com.vinpearl.pointsniper.FloatingDebugOverlay.4
            private float initialTouchX;
            private float initialTouchY;
            private int initialX;
            private int initialY;

            @Override // android.view.View.OnTouchListener
            public boolean onTouch(View view, MotionEvent motionEvent) {
                switch (motionEvent.getAction()) {
                    case 0:
                        this.initialX = FloatingDebugOverlay.this.layoutParams.x;
                        this.initialY = FloatingDebugOverlay.this.layoutParams.y;
                        this.initialTouchX = motionEvent.getRawX();
                        this.initialTouchY = motionEvent.getRawY();
                        break;
                    case 2:
                        FloatingDebugOverlay.this.layoutParams.x = this.initialX + ((int) (motionEvent.getRawX() - this.initialTouchX));
                        FloatingDebugOverlay.this.layoutParams.y = this.initialY + ((int) (motionEvent.getRawY() - this.initialTouchY));
                        try {
                            if (FloatingDebugOverlay.this.isShowing && FloatingDebugOverlay.this.rootContainer.isAttachedToWindow()) {
                                FloatingDebugOverlay.this.windowManager.updateViewLayout(FloatingDebugOverlay.this.rootContainer, FloatingDebugOverlay.this.layoutParams);
                                break;
                            }
                        } catch (Exception e) {
                            break;
                        }
                        break;
                }
                return true;
            }
        });
        this.tvScreenTitle = new TextView(this.context);
        this.tvScreenTitle.setText("📍 Màn hình: Đang quét...");
        this.tvScreenTitle.setTextColor(Color.parseColor("#38BDF8"));
        this.tvScreenTitle.setTextSize(2, 11.0f);
        this.tvScreenTitle.setTypeface(Typeface.DEFAULT_BOLD);
        this.tvScreenTitle.setPadding(0, dp(2.0f), 0, dp(4.0f));
        this.panelView.addView(this.tvScreenTitle);
        FrameLayout frameLayout = new FrameLayout(this.context);
        GradientDrawable gradientDrawable3 = new GradientDrawable();
        gradientDrawable3.setColor(Color.parseColor("#1A2234"));
        gradientDrawable3.setCornerRadius(dp(8.0f));
        gradientDrawable3.setStroke(dp(1.0f), Color.parseColor("#2A364F"));
        frameLayout.setBackground(gradientDrawable3);
        frameLayout.setPadding(dp(8.0f), dp(6.0f), dp(8.0f), dp(6.0f));
        this.tvStepLog = new TextView(this.context);
        this.tvStepLog.setText("Chờ bot nhận diện màn hình tiếp theo...");
        this.tvStepLog.setTextColor(Color.parseColor("#F8FAFC"));
        this.tvStepLog.setTextSize(2, 12.0f);
        this.tvStepLog.setLineSpacing(dp(2.0f), 1.0f);
        frameLayout.addView(this.tvStepLog);
        this.panelView.addView(frameLayout);
        LinearLayout linearLayout2 = new LinearLayout(this.context);
        linearLayout2.setOrientation(0);
        linearLayout2.setPadding(0, dp(8.0f), 0, 0);
        this.btnNextStep = new Button(this.context);
        this.btnNextStep.setText("▶ BƯỚC TIẾP");
        this.btnNextStep.setTextColor(-1);
        this.btnNextStep.setTextSize(2, 13.0f);
        this.btnNextStep.setTypeface(Typeface.DEFAULT_BOLD);
        GradientDrawable gradientDrawable4 = new GradientDrawable();
        gradientDrawable4.setColor(Color.parseColor("#10B981"));
        gradientDrawable4.setCornerRadius(dp(8.0f));
        this.btnNextStep.setBackground(gradientDrawable4);
        LinearLayout.LayoutParams layoutParams = new LinearLayout.LayoutParams(0, dp(38.0f), 1.4f);
        layoutParams.setMargins(0, 0, dp(6.0f), 0);
        this.btnNextStep.setLayoutParams(layoutParams);
        this.btnNextStep.setOnClickListener(new View.OnClickListener() { // from class: com.vinpearl.pointsniper.FloatingDebugOverlay.5
            @Override // android.view.View.OnClickListener
            public void onClick(View view) {
                if (FloatingDebugOverlay.this.actionListener != null) {
                    FloatingDebugOverlay.this.actionListener.onNextStepClicked();
                }
            }
        });
        linearLayout2.addView(this.btnNextStep);
        this.btnAutoToggle = new Button(this.context);
        this.btnAutoToggle.setText("⚡ AUTO");
        this.btnAutoToggle.setTextColor(-16777216);
        this.btnAutoToggle.setTextSize(2, 12.0f);
        this.btnAutoToggle.setTypeface(Typeface.DEFAULT_BOLD);
        GradientDrawable gradientDrawable5 = new GradientDrawable();
        gradientDrawable5.setColor(Color.parseColor("#F59E0B"));
        gradientDrawable5.setCornerRadius(dp(8.0f));
        this.btnAutoToggle.setBackground(gradientDrawable5);
        this.btnAutoToggle.setLayoutParams(new LinearLayout.LayoutParams(0, dp(38.0f), 1.0f));
        this.btnAutoToggle.setOnClickListener(new View.OnClickListener() { // from class: com.vinpearl.pointsniper.FloatingDebugOverlay.6
            @Override // android.view.View.OnClickListener
            public void onClick(View view) {
                if (FloatingDebugOverlay.this.actionListener != null) {
                    FloatingDebugOverlay.this.actionListener.onAutoToggled(FloatingDebugOverlay.this.btnAutoToggle.getText().toString().contains("AUTO"));
                }
            }
        });
        linearLayout2.addView(this.btnAutoToggle);
        this.panelView.addView(linearLayout2);
        this.rootContainer.addView(this.panelView);
        this.rootContainer.addView(this.bubbleView);
    }

    public void collapseToBubble() {
        this.mainHandler.post(new Runnable() { // from class: com.vinpearl.pointsniper.FloatingDebugOverlay.7
            @Override // java.lang.Runnable
            public void run() {
                FloatingDebugOverlay.this.isExpanded = false;
                FloatingDebugOverlay.this.panelView.setVisibility(8);
                FloatingDebugOverlay.this.bubbleView.setVisibility(0);
                try {
                    if (FloatingDebugOverlay.this.isShowing && FloatingDebugOverlay.this.rootContainer.isAttachedToWindow()) {
                        FloatingDebugOverlay.this.windowManager.updateViewLayout(FloatingDebugOverlay.this.rootContainer, FloatingDebugOverlay.this.layoutParams);
                    }
                } catch (Exception e) {
                }
            }
        });
    }

    public void expandPanel() {
        this.mainHandler.post(new Runnable() { // from class: com.vinpearl.pointsniper.FloatingDebugOverlay.8
            @Override // java.lang.Runnable
            public void run() {
                FloatingDebugOverlay.this.isExpanded = true;
                FloatingDebugOverlay.this.bubbleView.setVisibility(8);
                FloatingDebugOverlay.this.panelView.setVisibility(0);
                try {
                    if (FloatingDebugOverlay.this.isShowing && FloatingDebugOverlay.this.rootContainer.isAttachedToWindow()) {
                        FloatingDebugOverlay.this.windowManager.updateViewLayout(FloatingDebugOverlay.this.rootContainer, FloatingDebugOverlay.this.layoutParams);
                    }
                } catch (Exception e) {
                }
            }
        });
    }

    public void updateLog(final String str, final String str2) {
        this.mainHandler.post(new Runnable() { // from class: com.vinpearl.pointsniper.FloatingDebugOverlay.9
            @Override // java.lang.Runnable
            public void run() {
                if (FloatingDebugOverlay.this.tvScreenTitle != null && str != null) {
                    FloatingDebugOverlay.this.tvScreenTitle.setText("📍 " + str);
                }
                if (FloatingDebugOverlay.this.tvStepLog != null && str2 != null) {
                    FloatingDebugOverlay.this.tvStepLog.setText(str2);
                }
            }
        });
    }

    public void setAutoMode(final boolean z) {
        this.mainHandler.post(new Runnable() { // from class: com.vinpearl.pointsniper.FloatingDebugOverlay.10
            @Override // java.lang.Runnable
            public void run() {
                if (FloatingDebugOverlay.this.btnAutoToggle != null) {
                    if (z) {
                        FloatingDebugOverlay.this.btnAutoToggle.setText("⏸ PAUSE");
                        FloatingDebugOverlay.this.btnAutoToggle.setTextColor(-1);
                        GradientDrawable gradientDrawable = new GradientDrawable();
                        gradientDrawable.setColor(Color.parseColor("#EF4444"));
                        gradientDrawable.setCornerRadius(FloatingDebugOverlay.this.dp(8.0f));
                        FloatingDebugOverlay.this.btnAutoToggle.setBackground(gradientDrawable);
                        FloatingDebugOverlay.this.btnNextStep.setEnabled(false);
                        FloatingDebugOverlay.this.btnNextStep.setAlpha(0.5f);
                        return;
                    }
                    FloatingDebugOverlay.this.btnAutoToggle.setText("⚡ AUTO");
                    FloatingDebugOverlay.this.btnAutoToggle.setTextColor(-16777216);
                    GradientDrawable gradientDrawable2 = new GradientDrawable();
                    gradientDrawable2.setColor(Color.parseColor("#F59E0B"));
                    gradientDrawable2.setCornerRadius(FloatingDebugOverlay.this.dp(8.0f));
                    FloatingDebugOverlay.this.btnAutoToggle.setBackground(gradientDrawable2);
                    FloatingDebugOverlay.this.btnNextStep.setEnabled(true);
                    FloatingDebugOverlay.this.btnNextStep.setAlpha(1.0f);
                }
            }
        });
    }

    public void show() {
        this.mainHandler.post(new Runnable() { // from class: com.vinpearl.pointsniper.FloatingDebugOverlay.11
            @Override // java.lang.Runnable
            public void run() {
                if (FloatingDebugOverlay.this.isShowing) {
                    return;
                }
                try {
                    FloatingDebugOverlay.this.windowManager.addView(FloatingDebugOverlay.this.rootContainer, FloatingDebugOverlay.this.layoutParams);
                    FloatingDebugOverlay.this.isShowing = true;
                    Log.i(FloatingDebugOverlay.TAG, "Floating Debug Overlay shown successfully!");
                } catch (Exception e) {
                    Log.e(FloatingDebugOverlay.TAG, "Error showing Floating Debug Overlay: " + e.getMessage());
                }
            }
        });
    }

    public void hide() {
        this.mainHandler.post(new Runnable() { // from class: com.vinpearl.pointsniper.FloatingDebugOverlay.12
            @Override // java.lang.Runnable
            public void run() {
                if (FloatingDebugOverlay.this.isShowing) {
                    try {
                        FloatingDebugOverlay.this.windowManager.removeView(FloatingDebugOverlay.this.rootContainer);
                        FloatingDebugOverlay.this.isShowing = false;
                        Log.i(FloatingDebugOverlay.TAG, "Floating Debug Overlay hidden.");
                    } catch (Exception e) {
                        Log.e(FloatingDebugOverlay.TAG, "Error hiding Floating Debug Overlay: " + e.getMessage());
                    }
                }
            }
        });
    }

    public boolean isShowing() {
        return this.isShowing;
    }
}
