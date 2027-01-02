package com.mascota.perrito;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.text.InputType;
import android.view.View;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.CompoundButton;
import android.widget.EditText;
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
        textView.setText("Tu perrito está escondido hasta que lo llames.\n\n• Tócalo para alegrarlo.\n• Acarícialo moviendo el dedo sobre él.\n• Tócalo 2 veces para abrir el menú.\n• Mantén el dedo encima para levantarlo y moverlo.\n• 3 toques en un espacio vacío, en el inicio o dentro de una app, lo llaman; 3 toques sobre él lo esconden.\n• Se esconde cuando abres el teclado.\n• Si no usas el celular por 5 minutos, se enoja.\n\nLa primera vez, permite \"Mostrar sobre otras apps\" y activa Perrito en Accesibilidad. Solo se usa para saber si el teclado está abierto, si tocaste un botón y para ver tu pantalla cuando eliges \"Preguntar\" en el menú del perrito. Esa captura y tu pregunta se envían a Google (Gemini).");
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
        TextView label = new TextView(this);
        label.setText("Clave API de Gemini (se guarda solo en este celular):");
        linearLayout.addView(label);
        final EditText key = new EditText(this);
        key.setSingleLine(true);
        key.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        key.setHint(getSharedPreferences("p", 0).getString("gemini", "").isEmpty()
                ? "Pega aquí tu clave" : "Clave guardada (pega otra para cambiarla)");
        linearLayout.addView(key);
        Button save = new Button(this);
        save.setText("Guardar clave");
        save.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View view) {
                String value = key.getText().toString().trim();
                MainActivity.this.getSharedPreferences("p", 0).edit().putString("gemini", value).apply();
                key.setText("");
                key.setHint(value.isEmpty() ? "Pega aquí tu clave" : "Clave guardada (pega otra para cambiarla)");
                Toast.makeText(MainActivity.this, value.isEmpty() ? "Clave borrada" : "Clave guardada", 0).show();
            }
        });
        linearLayout.addView(save);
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
        Toast.makeText(this, "Toca 3 veces un espacio vacío", 1).show();
    }
}
