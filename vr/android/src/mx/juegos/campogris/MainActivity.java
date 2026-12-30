package mx.juegos.campogris;

import android.app.Activity;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;

/** Muestra el campo VR y le entrega los sensores del celular. */
public class MainActivity extends Activity implements SensorEventListener {
    private WebView web;
    private SensorManager sensors;
    private Sensor rotation, accel, gyro, magnet;
    private final float[] gravity = new float[3], north = new float[3];   // respaldo sin giroscopio
    private final float[] m = new float[9];
    private boolean hasRotation;
    private int angle = 90;
    private StringBuilder samples = new StringBuilder();
    private int sampleCount;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if (Build.VERSION.SDK_INT >= 28) {
            WindowManager.LayoutParams lp = getWindow().getAttributes();
            lp.layoutInDisplayCutoutMode = Build.VERSION.SDK_INT >= 30
                ? WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS
                : WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            getWindow().setAttributes(lp);
        }
        sensors = (SensorManager) getSystemService(SENSOR_SERVICE);
        rotation = sensors.getDefaultSensor(Sensor.TYPE_GAME_ROTATION_VECTOR);
        if (rotation == null) rotation = sensors.getDefaultSensor(Sensor.TYPE_ROTATION_VECTOR);
        accel = sensors.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
        gyro = sensors.getDefaultSensor(Sensor.TYPE_GYROSCOPE);
        if (rotation == null) magnet = sensors.getDefaultSensor(Sensor.TYPE_MAGNETIC_FIELD);

        web = new WebView(this);
        web.setBackgroundColor(0xFF000000);
        web.getSettings().setJavaScriptEnabled(true);
        web.addJavascriptInterface(new Bridge(), "VRSensors");
        setContentView(web);
        web.loadUrl("file:///android_asset/index.html");
    }

    private class Bridge {
        /** Orientación actual y las muestras de aceleración y giroscopio desde la última lectura. */
        @JavascriptInterface public String read() {
            synchronized (m) {
                StringBuilder s = new StringBuilder();
                if (hasRotation) {
                    s.append(angle);
                    for (float x : m) s.append(' ').append(x);
                }
                s.append(samples);
                samples = new StringBuilder();
                sampleCount = 0;
                return s.toString();
            }
        }
    }

    @Override public void onSensorChanged(SensorEvent e) {
        synchronized (m) {
            int type = e.sensor.getType();
            if (type == Sensor.TYPE_ACCELEROMETER) {
                if (magnet != null) lowPass(gravity, e.values);
                if (!hasRotation) return;
                float up = m[6] * e.values[0] + m[7] * e.values[1] + m[8] * e.values[2];
                sample(e.timestamp).append(up);
            } else if (type == Sensor.TYPE_GYROSCOPE) {
                if (!hasRotation) return;
                sample(e.timestamp).append(e.values[0]).append(' ').append(e.values[1]).append(' ').append(e.values[2]);
            } else {
                if (type == Sensor.TYPE_MAGNETIC_FIELD) {
                    lowPass(north, e.values);
                    if (!SensorManager.getRotationMatrix(m, null, gravity, north)) return;
                } else {
                    SensorManager.getRotationMatrixFromVector(m, e.values);
                }
                angle = getWindowManager().getDefaultDisplay().getRotation() * 90;
                hasRotation = true;
            }
        }
    }

    private StringBuilder sample(long nanos) {
        if (sampleCount++ > 400) { samples = new StringBuilder(); sampleCount = 1; }
        return samples.append('\n').append(nanos / 1e6).append(' ');
    }

    private static void lowPass(float[] out, float[] in) {
        for (int i = 0; i < 3; i++) out[i] += (in[i] - out[i]) * 0.12f;
    }

    @Override public void onAccuracyChanged(Sensor s, int accuracy) {}

    @Override protected void onResume() {
        super.onResume();
        web.onResume();
        // 10 ms: por debajo del límite que exige permiso especial
        if (rotation != null) sensors.registerListener(this, rotation, 10000);
        if (accel != null) sensors.registerListener(this, accel, 10000);
        if (gyro != null) sensors.registerListener(this, gyro, 10000);
        if (magnet != null) sensors.registerListener(this, magnet, 10000);
        immersive();
    }

    @Override protected void onPause() {
        sensors.unregisterListener(this);
        web.onPause();
        super.onPause();
    }

    @Override protected void onDestroy() {
        web.destroy();
        super.onDestroy();
    }

    @Override public void onWindowFocusChanged(boolean focus) {
        super.onWindowFocusChanged(focus);
        if (focus) immersive();
    }

    private void immersive() {
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
            | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
            | View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
            | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
    }
}
