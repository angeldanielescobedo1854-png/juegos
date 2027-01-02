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
        // Solo cuentan los toques del inicio; los avisos de otras apps no.
        if ((type == AccessibilityEvent.TYPE_VIEW_CLICKED
                || type == AccessibilityEvent.TYPE_VIEW_LONG_CLICKED)
                && String.valueOf(event.getPackageName()).equals(homePackage())) {
            lastAction = SystemClock.uptimeMillis();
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

    private String homePackage() {
        ResolveInfo home = getPackageManager().resolveActivity(
                new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME),
                PackageManager.MATCH_DEFAULT_ONLY);
        return home == null ? null : home.activityInfo.packageName;
    }

    /** null si se puede llamar al perrito; si no, el motivo. */
    String whyNot(long since) {
        if (keyboardOpen()) {
            return "el teclado está abierto";
        }
        if (lastAction >= since) {
            return "tocaste un ícono o botón, no un espacio vacío";
        }
        AccessibilityNodeInfo root = getRootInActiveWindow();
        String front = root == null ? null : String.valueOf(root.getPackageName());
        String home = homePackage();
        if (home == null || !home.equals(front)) {
            return "no detecto el inicio (inicio: " + home + ", pantalla: " + front + ")";
        }
        return null;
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
