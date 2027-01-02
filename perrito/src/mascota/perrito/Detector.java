package com.mascota.perrito;

import android.accessibilityservice.AccessibilityService;
import android.annotation.TargetApi;
import android.content.Intent;
import android.graphics.Bitmap;
import android.hardware.HardwareBuffer;
import android.view.Display;
import android.os.SystemClock;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.accessibility.AccessibilityWindowInfo;

/** Mira si el teclado está abierto y, al tocar "Preguntar", toma una captura. */
public class Detector extends AccessibilityService {
    static Detector instance;
    private long lastAction;

    interface Shot {
        void done(Bitmap screen);
    }

    /** Una sola captura, solo cuando se toca "Preguntar". */
    @TargetApi(30)
    void capture(final Shot shot) {
        takeScreenshot(Display.DEFAULT_DISPLAY, getMainExecutor(), new TakeScreenshotCallback() {
            @Override
            public void onSuccess(ScreenshotResult result) {
                Bitmap screen = null;
                try (HardwareBuffer buffer = result.getHardwareBuffer()) {
                    Bitmap hardware = Bitmap.wrapHardwareBuffer(buffer, result.getColorSpace());
                    if (hardware != null) {
                        screen = hardware.copy(Bitmap.Config.ARGB_8888, false);
                    }
                }
                shot.done(screen);
            }

            @Override
            public void onFailure(int errorCode) {
                shot.done(null);
            }
        });
    }

    @Override
    protected void onServiceConnected() {
        instance = this;
    }

    @Override
    public void onAccessibilityEvent(AccessibilityEvent event) {
        int type = event.getEventType();
        // Solo cuentan los toques de la app que está a la vista.
        if (type == AccessibilityEvent.TYPE_VIEW_CLICKED
                || type == AccessibilityEvent.TYPE_VIEW_LONG_CLICKED) {
            AccessibilityNodeInfo root = getRootInActiveWindow();
            if (root != null && String.valueOf(root.getPackageName())
                    .equals(String.valueOf(event.getPackageName()))) {
                lastAction = SystemClock.uptimeMillis();
            }
        }
        PetService pet = PetService.instance;
        if (pet != null) {
            pet.keyboard(keyboardOpen());
        }
    }

    private boolean keyboardOpen() {
        for (AccessibilityWindowInfo window : getWindows()) {
            if (window.getType() == AccessibilityWindowInfo.TYPE_INPUT_METHOD) {
                return true;
            }
        }
        return false;
    }

    /** Sin teclado y sin que los toques desde "since" activaran un botón o ícono. */
    boolean emptySpace(long since) {
        return !keyboardOpen() && lastAction < since;
    }

    @Override
    public void onInterrupt() {
    }

    @Override
    public boolean onUnbind(Intent intent) {
        instance = null;
        return super.onUnbind(intent);
    }
}
