package com.juegos.conduccionvr;

import android.app.Activity;
import android.content.Context;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.view.InputDevice;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import java.io.IOException;

/** Contenedor del juego: sirve los archivos locales, lee el sensor de rotación y el mando sin pasar por el navegador. */
public class Principal extends Activity implements SensorEventListener {
  private static final String HOST = "juego.local";
  private WebView web;
  private SensorManager sensores;
  private Sensor giro;
  private final float[] q = new float[4];
  private volatile String pose = null;
  // mando en la disposición "standard" de la Gamepad API
  private final float[] ejes = new float[4];
  private final float[] botones = new float[17];
  private volatile int mando = -1;
  private int nGiro;
  // lectura del mando en caché: el juego pregunta en cada cuadro
  private volatile boolean cambio = true;
  private String estado = "";
  private long revisar;
  private volatile int angulo = 90;
  // giro del mando (Android 12+): gravedad medida por el acelerómetro del propio mando
  private volatile float[] inclinacion = null;
  private volatile boolean activo;
  private SensorManager sensoresMando;
  private int idGiro = -1;
  private SensorEventListener oyente;

  private volatile long ultimoGiro;
  private volatile String motivoGiro = "buscando";

  private static Sensor acelerometro(SensorManager m) {
    if (m == null) return null;
    for (Sensor x : m.getSensorList(Sensor.TYPE_ALL)) if (x.getType() == Sensor.TYPE_ACCELEROMETER) return x; // sin filtrar por "wake-up", que getDefaultSensor sí hace
    return null;
  }
  /** Conecta el sensor de movimiento del mando en uso (o el de otro dispositivo suyo). Si lleva 3 s sin datos, lo reconecta o prueba el siguiente. */
  private synchronized void giroMando(int id) {
    if (Build.VERSION.SDK_INT < 31) { motivoGiro = "android " + Build.VERSION.RELEASE; return; }
    long t = android.os.SystemClock.uptimeMillis(); boolean mudo = idGiro >= 0 && t - ultimoGiro > 3000;
    int hallado = -1; Sensor acel = null; SensorManager sm = null;
    if (activo && id >= 0) {
      int[] todos = InputDevice.getDeviceIds(); java.util.ArrayList<Integer> orden = new java.util.ArrayList<>(); orden.add(id); for (int i : todos) if (i != id) orden.add(i);
      if (mudo && orden.contains(idGiro)) java.util.Collections.rotate(orden, -(orden.indexOf(idGiro) + 1));
      for (int i : orden) {
        InputDevice d = InputDevice.getDevice(i); if (d == null || d.isVirtual() || !d.isExternal() && i != id) continue;
        SensorManager m = d.getSensorManager(); Sensor a = acelerometro(m);
        if (a != null) { hallado = i; acel = a; sm = m; break; }
      }
    }
    if (hallado == idGiro && !mudo) { if (hallado < 0) motivoGiro = id < 0 ? "buscando" : "sin sensor"; return; }
    if (sensoresMando != null) { sensoresMando.unregisterListener(oyente); sensoresMando = null; }
    inclinacion = null; idGiro = -1; if (acel == null) { motivoGiro = id < 0 ? "buscando" : "sin sensor"; return; }
    oyente = new OyenteMando(); ultimoGiro = t; motivoGiro = "sin datos";
    if (sm.registerListener(oyente, acel, SensorManager.SENSOR_DELAY_GAME, new Handler(Looper.getMainLooper()))) { sensoresMando = sm; idGiro = hallado; }
  }
  private class OyenteMando implements SensorEventListener {
    @Override public void onSensorChanged(SensorEvent e) { if (this != oyente) return; inclinacion = new float[] { e.values[0], e.values[1], e.values[2] }; ultimoGiro = android.os.SystemClock.uptimeMillis(); motivoGiro = "ok"; }
    @Override public void onAccuracyChanged(Sensor s, int a) { }
  }

  @Override protected void onCreate(Bundle b) {
    super.onCreate(b);
    getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    // 60 Hz estables: en pantallas de 90/120 Hz el ritmo irregular se percibe como tirones
    WindowManager.LayoutParams lp = getWindow().getAttributes(); lp.preferredRefreshRate = 60f; getWindow().setAttributes(lp);
    sensores = (SensorManager) getSystemService(Context.SENSOR_SERVICE);
    giro = sensores.getDefaultSensor(Sensor.TYPE_GAME_ROTATION_VECTOR);
    if (giro == null) giro = sensores.getDefaultSensor(Sensor.TYPE_ROTATION_VECTOR);
    web = new WebView(this);
    web.setBackgroundColor(0xff000000);
    WebSettings s = web.getSettings();
    s.setJavaScriptEnabled(true); s.setDomStorageEnabled(true); s.setMediaPlaybackRequiresUserGesture(false);
    s.setAllowFileAccess(false); s.setAllowContentAccess(false);
    web.addJavascriptInterface(new Puente(), "AndroidVR");
    web.setWebViewClient(new Cliente());
    setContentView(web); web.requestFocus();
    web.loadUrl("https://" + HOST + "/index.html");
  }

  private static class Cliente extends WebViewClient {
  @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
    if (!HOST.equals(r.getUrl().getHost())) return new WebResourceResponse("text/plain", "utf-8", 403, "Forbidden", null, null);
    String p = r.getUrl().getPath(); if (p == null || p.equals("/")) p = "/index.html";
    try { return new WebResourceResponse(tipo(p), p.matches(".*\\.(html|js|json)$") ? "utf-8" : null, v.getContext().getAssets().open("web" + p)); }
    catch (IOException e) { return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", null, null); }
  }
  @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) { return !HOST.equals(r.getUrl().getHost()); }
  }

  private static String tipo(String p) {
    if (p.endsWith(".html")) return "text/html"; if (p.endsWith(".js")) return "text/javascript"; if (p.endsWith(".json")) return "application/json";
    if (p.endsWith(".webp")) return "image/webp"; if (p.endsWith(".jpg")) return "image/jpeg"; if (p.endsWith(".woff2")) return "font/woff2"; if (p.endsWith(".glb")) return "model/gltf-binary"; if (p.endsWith(".mp3")) return "audio/mpeg";
    return "application/octet-stream";
  }

  @Override protected void onResume() { super.onResume(); activo = true; revisar = 0; web.onResume(); inmersivo(); if (giro != null) sensores.registerListener(this, giro, 5000); }
  @Override protected void onPause() { activo = false; giroMando(-1); sensores.unregisterListener(this); web.onPause(); super.onPause(); }
  @Override protected void onDestroy() { web.destroy(); super.onDestroy(); }
  @Override public void onWindowFocusChanged(boolean f) { super.onWindowFocusChanged(f); if (f) inmersivo(); }
  @SuppressWarnings("deprecation")
  private void inmersivo() { web.setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION); }

  @SuppressWarnings("deprecation")
  @Override public void onSensorChanged(SensorEvent e) { SensorManager.getQuaternionFromVector(q, e.values); if (++nGiro % 60 == 1) angulo = getWindowManager().getDefaultDisplay().getRotation() * 90; pose = q[1] + "," + q[2] + "," + q[3] + "," + q[0]; }
  @Override public void onAccuracyChanged(Sensor s, int a) { }

  private static boolean esMando(int f) { return (f & InputDevice.SOURCE_GAMEPAD) == InputDevice.SOURCE_GAMEPAD || (f & InputDevice.SOURCE_JOYSTICK) == InputDevice.SOURCE_JOYSTICK; }
  private static boolean tiene(InputDevice d, int eje) { return d != null && d.getMotionRange(eje) != null; }

  @Override public boolean dispatchGenericMotionEvent(MotionEvent e) {
    if (!e.isFromSource(InputDevice.SOURCE_JOYSTICK) || e.getActionMasked() != MotionEvent.ACTION_MOVE) return super.dispatchGenericMotionEvent(e);
    InputDevice d = e.getDevice(); if (mando != e.getDeviceId()) { mando = e.getDeviceId(); revisar = 0; }
    synchronized (botones) {
      ejes[0] = e.getAxisValue(MotionEvent.AXIS_X); ejes[1] = e.getAxisValue(MotionEvent.AXIS_Y);
      boolean lt = tiene(d, MotionEvent.AXIS_LTRIGGER), freno = tiene(d, MotionEvent.AXIS_BRAKE), z = tiene(d, MotionEvent.AXIS_Z);
      // mandos sin LTRIGGER ni BRAKE: los gatillos llegan en RX/RY o en Z/RZ
      boolean gatRx = !lt && !freno && z && tiene(d, MotionEvent.AXIS_RX) && tiene(d, MotionEvent.AXIS_RY);
      ejes[2] = e.getAxisValue(MotionEvent.AXIS_Z); ejes[3] = e.getAxisValue(MotionEvent.AXIS_RZ);
      if (lt || freno) {
        botones[6] = Math.max(e.getAxisValue(MotionEvent.AXIS_LTRIGGER), e.getAxisValue(MotionEvent.AXIS_BRAKE));
        botones[7] = Math.max(e.getAxisValue(MotionEvent.AXIS_RTRIGGER), e.getAxisValue(MotionEvent.AXIS_GAS));
      } else if (gatRx) { botones[6] = gatillo(d, e, MotionEvent.AXIS_RX); botones[7] = gatillo(d, e, MotionEvent.AXIS_RY); }
      if (tiene(d, MotionEvent.AXIS_HAT_X)) { float hx = e.getAxisValue(MotionEvent.AXIS_HAT_X), hy = e.getAxisValue(MotionEvent.AXIS_HAT_Y); botones[12] = hy < -.5f ? 1 : 0; botones[13] = hy > .5f ? 1 : 0; botones[14] = hx < -.5f ? 1 : 0; botones[15] = hx > .5f ? 1 : 0; }
    }
    cambio = true; return true;
  }
  private static float gatillo(InputDevice d, MotionEvent e, int eje) { InputDevice.MotionRange r = d.getMotionRange(eje); return (e.getAxisValue(eje) - r.getMin()) / Math.max(r.getRange(), .001f); }

  private static int boton(int k) {
    switch (k) {
      case KeyEvent.KEYCODE_BUTTON_A: return 0; case KeyEvent.KEYCODE_BUTTON_B: return 1; case KeyEvent.KEYCODE_BUTTON_X: return 2; case KeyEvent.KEYCODE_BUTTON_Y: return 3;
      case KeyEvent.KEYCODE_BUTTON_L1: return 4; case KeyEvent.KEYCODE_BUTTON_R1: return 5; case KeyEvent.KEYCODE_BUTTON_L2: return 6; case KeyEvent.KEYCODE_BUTTON_R2: return 7;
      case KeyEvent.KEYCODE_BUTTON_SELECT: return 8; case KeyEvent.KEYCODE_BUTTON_START: return 9; case KeyEvent.KEYCODE_BUTTON_THUMBL: return 10; case KeyEvent.KEYCODE_BUTTON_THUMBR: return 11;
      case KeyEvent.KEYCODE_DPAD_UP: return 12; case KeyEvent.KEYCODE_DPAD_DOWN: return 13; case KeyEvent.KEYCODE_DPAD_LEFT: return 14; case KeyEvent.KEYCODE_DPAD_RIGHT: return 15; case KeyEvent.KEYCODE_BUTTON_MODE: return 16;
      default: return -1;
    }
  }
  @Override public boolean dispatchKeyEvent(KeyEvent e) {
    InputDevice d = e.getDevice(); int k = e.getKeyCode();
    if (d != null && esMando(d.getSources())) {
      int i = boton(k); boolean abajo = e.getAction() == KeyEvent.ACTION_DOWN;
      if (i >= 0) { if (mando != e.getDeviceId()) { mando = e.getDeviceId(); revisar = 0; } boolean analogico = (i == 6 || i == 7) && (tiene(d, MotionEvent.AXIS_LTRIGGER) || tiene(d, MotionEvent.AXIS_BRAKE) || tiene(d, MotionEvent.AXIS_RX)); if (!analogico) synchronized (botones) { botones[i] = abajo ? 1 : 0; } cambio = true; return true; }
      if (k == KeyEvent.KEYCODE_BACK) return true; // algunos mandos envían ATRÁS junto con B
    }
    if (k == KeyEvent.KEYCODE_BACK) { if (e.getAction() == KeyEvent.ACTION_UP) web.evaluateJavascript("window.__game&&__game.back()", null); return true; }
    return super.dispatchKeyEvent(e);
  }

  private class Puente {
    @JavascriptInterface public String quat() { return pose; }
    @JavascriptInterface public int angle() { return angulo; }
    @JavascriptInterface public String pad() {
      long t = android.os.SystemClock.uptimeMillis();
      if (t > revisar) { // conexión y desconexión: una vez por segundo
        revisar = t + 1000; InputDevice d = mando < 0 ? null : InputDevice.getDevice(mando);
        if (d == null) { mando = -1; synchronized (botones) { java.util.Arrays.fill(botones, 0); java.util.Arrays.fill(ejes, 0); } for (int id : InputDevice.getDeviceIds()) { InputDevice x = InputDevice.getDevice(id); if (x != null && !x.isVirtual() && (x.getSources() & InputDevice.SOURCE_JOYSTICK) == InputDevice.SOURCE_JOYSTICK) { mando = id; d = x; break; } } }
        String n = d == null ? "" : d.getName().replace(',', ' '); if (!n.equals(nombre)) nombre = n; cambio = true; try { giroMando(mando); } catch (RuntimeException e) { motivoGiro = "error"; }
      }
      if (mando < 0) return "";
      if (cambio) { cambio = false; StringBuilder s = new StringBuilder(160); synchronized (botones) { for (float v : ejes) s.append(Math.round(v * 10000) / 10000f).append(','); for (float v : botones) s.append(Math.round(v * 1000) / 1000f).append(','); } estado = s.append(nombre).toString(); }
      return estado;
    }
    private String nombre = "";
    /** Estado del giro: ok, buscando, sin sensor, sin datos o "android N" si el sistema es anterior a 12. */
    @JavascriptInterface public String tiltInfo() { return motivoGiro; }
    /** Aceleración del mando "x,y,z" en m/s²; vacío si el mando no tiene sensor o Android es anterior a 12. */
    @JavascriptInterface public String tilt() { float[] v = inclinacion; return v == null ? "" : v[0] + "," + v[1] + "," + v[2]; }
    @JavascriptInterface public void rumble(double fuerza, int ms) {
      InputDevice d = mando < 0 ? null : InputDevice.getDevice(mando); if (d == null) return; Vibrator v = d.getVibrator(); int a = (int) Math.round(Math.max(0, Math.min(1, fuerza)) * 255);
      if (v != null && v.hasVibrator() && a > 0) v.vibrate(VibrationEffect.createOneShot(Math.max(1, Math.min(ms, 1000)), v.hasAmplitudeControl() ? a : VibrationEffect.DEFAULT_AMPLITUDE));
    }
    @JavascriptInterface public void exit() { runOnUiThread(Principal.this::finish); }
  }
}
