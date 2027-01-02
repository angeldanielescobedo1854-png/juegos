package com.mascota.perrito;

import android.accessibilityservice.AccessibilityService;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.os.SystemClock;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.accessibility.AccessibilityWindowInfo;

/** Solo mira si el teclado está abierto y si estás en el inicio. No lee texto. */
public class Detector extends AccessibilityService {
    static Detector instance;
    private long lastAction;

    @Override
    protected void onServiceConnected() {
        instance = this;
    }

    @Override
    public void onAccessibilityEvent(AccessibilityEvent event) {
        int type = event.getEventType();
        if (type == AccessibilityEvent.TYPE_VIEW_CLICKED
                || type == AccessibilityEvent.TYPE_VIEW_LONG_CLICKED
                || type == AccessibilityEvent.TYPE_VIEW_SCROLLED) {
            if (!getPackageName().contentEquals(String.valueOf(event.getPackageName()))) {
                lastAction = SystemClock.uptimeMillis();
            }
        }
        PetService pet = PetService.instance;
        if (pet != null && keyboardOpen()) {
            pet.vanish();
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

    /** Inicio a la vista, sin teclado y sin que los toques desde "since" activaran nada. */
    boolean emptyHome(long since) {
        if (keyboardOpen() || lastAction >= since) {
            return false;
        }
        ResolveInfo home = getPackageManager().resolveActivity(
                new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME),
                PackageManager.MATCH_DEFAULT_ONLY);
        AccessibilityNodeInfo root = getRootInActiveWindow();
        return home != null && root != null
                && home.activityInfo.packageName.contentEquals(String.valueOf(root.getPackageName()));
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
