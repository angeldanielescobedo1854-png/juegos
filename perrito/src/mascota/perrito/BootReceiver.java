package com.mascota.perrito;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.provider.Settings;

/* loaded from: classes.dex */
public class BootReceiver extends BroadcastReceiver {
    @Override // android.content.BroadcastReceiver
    public void onReceive(Context context, Intent intent) {
        if ("android.intent.action.BOOT_COMPLETED".equals(intent.getAction()) && context.getSharedPreferences("p", 0).getBoolean("boot", false) && Settings.canDrawOverlays(context)) {
            context.startForegroundService(new Intent(context, (Class<?>) PetService.class));
        }
    }
}
