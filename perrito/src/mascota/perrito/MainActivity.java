package com.mascota.perrito;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.view.View;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.CompoundButton;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

/* loaded from: classes.dex */
public class MainActivity extends Activity {
    @Override // android.app.Activity
    protected void onCreate(Bundle bundle) {
        super.onCreate(bundle);
        LinearLayout linearLayout = new LinearLayout(this);
        linearLayout.setOrientation(1);
        int i = (int) (getResources().getDisplayMetrics().density * 24.0f);
        linearLayout.setPadding(i, i, i, i);
        TextView textView = new TextView(this);
        textView.setTextSize(17.0f);
        textView.setText("Tu perrito está escondido hasta que lo llames.\n\n• Tócalo para alegrarlo.\n• Acarícialo moviendo el dedo sobre él.\n• Tócalo 2 veces para abrir el menú.\n• Mantén el dedo encima para levantarlo y moverlo.\n• 3 toques en un espacio vacío de la pantalla de inicio lo llaman; 3 toques sobre él lo esconden.\n• Se esconde cuando abres el teclado.\n• Si no usas el celular por 5 minutos, se enoja.\n\nLa primera vez, permite \"Mostrar sobre otras apps\" y activa Perrito en Accesibilidad. Solo se usa para saber si estás en el inicio y si el teclado está abierto; no lee ni guarda lo que escribes.");
        linearLayout.addView(textView);
        Button button = new Button(this);
        button.setText("Sacar al perrito");
        button.setOnClickListener(new View.OnClickListener() { // from class: com.mascota.perrito.MainActivity.1
            @Override // android.view.View.OnClickListener
            public void onClick(View view) {
                MainActivity.this.start();
            }
        });
        linearLayout.addView(button);
        Button button2 = new Button(this);
        button2.setText("Guardar al perrito");
        button2.setOnClickListener(new View.OnClickListener() { // from class: com.mascota.perrito.MainActivity.2
            @Override // android.view.View.OnClickListener
            public void onClick(View view) {
                MainActivity.this.stopService(new Intent(MainActivity.this, (Class<?>) PetService.class));
            }
        });
        linearLayout.addView(button2);
        Button access = new Button(this);
        access.setText("Activar en Accesibilidad");
        access.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                MainActivity.this.startActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS));
            }
        });
        linearLayout.addView(access);
        CheckBox checkBox = new CheckBox(this);
        checkBox.setText("Sacarlo al encender el celular");
        checkBox.setChecked(getSharedPreferences("p", 0).getBoolean("boot", false));
        checkBox.setOnCheckedChangeListener(new CompoundButton.OnCheckedChangeListener() { // from class: com.mascota.perrito.MainActivity.3
            @Override // android.widget.CompoundButton.OnCheckedChangeListener
            public void onCheckedChanged(CompoundButton compoundButton, boolean z) {
                MainActivity.this.getSharedPreferences("p", 0).edit().putBoolean("boot", z).apply();
            }
        });
        linearLayout.addView(checkBox);
        ScrollView scrollView = new ScrollView(this);
        scrollView.setFitsSystemWindows(true);
        scrollView.addView(linearLayout);
        setContentView(scrollView);
        if (Build.VERSION.SDK_INT < 33 || checkSelfPermission("android.permission.POST_NOTIFICATIONS") == 0) {
            return;
        }
        requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 1);
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void start() {
        if (!Settings.canDrawOverlays(this)) {
            Toast.makeText(this, "Activa el permiso para Perrito y vuelve a tocar el botón", 1).show();
            startActivity(new Intent("android.settings.action.MANAGE_OVERLAY_PERMISSION", Uri.parse("package:" + getPackageName())));
            return;
        }
        startForegroundService(new Intent(this, (Class<?>) PetService.class));
        Toast.makeText(this, "Ve al inicio y toca 3 veces un espacio vacío", 1).show();
    }
}
