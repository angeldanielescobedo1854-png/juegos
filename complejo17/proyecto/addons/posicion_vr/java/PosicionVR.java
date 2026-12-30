package com.complejo17.posicion;

import android.Manifest;
import android.app.Activity;
import android.content.pm.PackageManager;
import android.opengl.EGL14;
import android.opengl.EGLConfig;
import android.opengl.EGLContext;
import android.opengl.EGLDisplay;
import android.opengl.EGLSurface;
import android.opengl.GLES20;
import android.util.Log;
import com.google.ar.core.ArCoreApk;
import com.google.ar.core.Camera;
import com.google.ar.core.Config;
import com.google.ar.core.Frame;
import com.google.ar.core.Pose;
import com.google.ar.core.Session;
import com.google.ar.core.TrackingFailureReason;
import com.google.ar.core.TrackingState;
import com.google.ar.core.exceptions.UnavailableUserDeclinedInstallationException;
import org.godotengine.godot.Godot;
import org.godotengine.godot.plugin.GodotPlugin;
import org.godotengine.godot.plugin.UsedByGodot;

/**
 * Posicion real del movil en el espacio, en metros, seguida con la camara trasera (ARCore).
 * Va en su propio hilo y con su propio contexto grafico: no toca nada del dibujo del juego. Las imagenes no se guardan ni salen de aqui.
 */
public class PosicionVR extends GodotPlugin {
	static final int APAGADA = 0, PREPARANDO = 1, BUSCANDO = 2, SIGUIENDO = 3, TAPADA = 4;
	static final int SIN_PERMISO = -1, NO_COMPATIBLE = -2, SIN_INSTALAR = -3, FALLO = -4;
	private static final int PERMISO = 1717;
	private volatile int estado = APAGADA;
	private volatile boolean quiere = false, enPausa = false;
	private boolean pregunta = false, instalando = false; // solo en el hilo de la interfaz
	private Hilo hilo;
	private final Object cerrojo = new Object();
	private final float[] datos = new float[9]; // estado, numero de medida, x, y, z y giro (x, y, z, w) movil -> mundo
	private int medidas = 0;

	public PosicionVR(Godot g) { super(g); }
	@Override public String getPluginName() { return "PosicionVR"; }

	/** insiste: puede mostrar la peticion de permiso y la de instalar los servicios de RA de Google. */
	@UsedByGodot public void empieza(boolean insiste) {
		runOnUiThread(() -> { if (quiere) return; quiere = true; pregunta = insiste; instalando = false; estado = PREPARANDO; permiso(); });
	}
	@UsedByGodot public void para() {
		runOnUiThread(() -> { quiere = false; estado = APAGADA; cierra(); });
	}
	@UsedByGodot public float[] lee() {
		synchronized (cerrojo) { datos[0] = estado; return datos.clone(); }
	}

	private void permiso() {
		Activity a = getActivity(); if (a == null) { estado = FALLO; return; }
		if (a.checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) comprueba();
		else if (pregunta) a.requestPermissions(new String[] { Manifest.permission.CAMERA }, PERMISO);
		else estado = SIN_PERMISO;
	}
	@Override public void onMainRequestPermissionsResult(int codigo, String[] p, int[] r) {
		if (codigo != PERMISO) return;
		runOnUiThread(() -> {
			if (!quiere || estado != PREPARANDO) return;
			if (r.length > 0 && r[0] == PackageManager.PERMISSION_GRANTED) comprueba(); else estado = SIN_PERMISO;
		});
	}
	private void comprueba() {
		ArCoreApk.getInstance().checkAvailabilityAsync(getActivity(), d -> runOnUiThread(() -> {
			if (!quiere || estado != PREPARANDO) return;
			if (d == ArCoreApk.Availability.SUPPORTED_INSTALLED) arranca();
			else if (d == ArCoreApk.Availability.UNSUPPORTED_DEVICE_NOT_CAPABLE) estado = NO_COMPATIBLE;
			else if (!pregunta) estado = SIN_INSTALAR;
			else instala(true);
		}));
	}
	private void instala(boolean pide) {
		try {
			if (ArCoreApk.getInstance().requestInstall(getActivity(), pide) == ArCoreApk.InstallStatus.INSTALLED) { instalando = false; arranca(); }
			else instalando = true; // se abre la tienda; al volver sigue en onMainResume
		} catch (UnavailableUserDeclinedInstallationException e) { instalando = false; estado = SIN_INSTALAR; }
		catch (Exception e) { instalando = false; estado = NO_COMPATIBLE; }
	}
	private void arranca() { cierra(); estado = BUSCANDO; hilo = new Hilo(); hilo.start(); }
	private void cierra() { if (hilo != null) { hilo.sigue = false; hilo = null; } }

	@Override public void onMainPause() { enPausa = true; }
	@Override public void onMainResume() {
		enPausa = false;
		if (quiere && instalando) runOnUiThread(() -> { if (quiere && instalando) instala(false); });
	}
	@Override public void onMainDestroy() { quiere = false; cierra(); }

	private class Hilo extends Thread {
		volatile boolean sigue = true;
		Hilo() { super("PosicionVR"); }

		private void pon(int e) { if (sigue) estado = e; }

		@Override public void run() {
			EGLDisplay d = EGL14.EGL_NO_DISPLAY; EGLContext c = EGL14.EGL_NO_CONTEXT; EGLSurface s = EGL14.EGL_NO_SURFACE; Session sesion = null;
			try {
				d = EGL14.eglGetDisplay(EGL14.EGL_DEFAULT_DISPLAY); int[] v = new int[2]; EGL14.eglInitialize(d, v, 0, v, 1);
				EGLConfig[] cs = new EGLConfig[1]; int[] n = new int[1];
				EGL14.eglChooseConfig(d, new int[] { EGL14.EGL_RENDERABLE_TYPE, EGL14.EGL_OPENGL_ES2_BIT, EGL14.EGL_SURFACE_TYPE, EGL14.EGL_PBUFFER_BIT, EGL14.EGL_NONE }, 0, cs, 0, 1, n, 0);
				c = EGL14.eglCreateContext(d, cs[0], EGL14.EGL_NO_CONTEXT, new int[] { EGL14.EGL_CONTEXT_CLIENT_VERSION, 2, EGL14.EGL_NONE }, 0);
				s = EGL14.eglCreatePbufferSurface(d, cs[0], new int[] { EGL14.EGL_WIDTH, 1, EGL14.EGL_HEIGHT, 1, EGL14.EGL_NONE }, 0);
				if (!EGL14.eglMakeCurrent(d, s, s, c)) throw new IllegalStateException("EGL " + EGL14.eglGetError());
				int[] t = new int[1]; GLES20.glGenTextures(1, t, 0);
				sesion = new Session(getActivity()); Config cf = new Config(sesion);
				cf.setPlaneFindingMode(Config.PlaneFindingMode.DISABLED); cf.setLightEstimationMode(Config.LightEstimationMode.DISABLED); cf.setUpdateMode(Config.UpdateMode.BLOCKING);
				sesion.configure(cf); sesion.setCameraTextureName(t[0]);
				boolean marcha = false; long ultima = 0; int fallos = 0;
				while (sigue) {
					if (enPausa) { if (marcha) { sesion.pause(); marcha = false; pon(BUSCANDO); } Thread.sleep(50); continue; }
					try {
						if (!marcha) { sesion.resume(); marcha = true; }
						Frame f = sesion.update(); fallos = 0;
						if (f.getTimestamp() == ultima) { Thread.sleep(4); continue; }
						ultima = f.getTimestamp(); Camera cam = f.getCamera();
						if (cam.getTrackingState() == TrackingState.TRACKING) {
							Pose p = f.getAndroidSensorPose(); // ejes de los sensores de Android
							synchronized (cerrojo) { medidas = (medidas + 1) % 1000000; datos[1] = medidas; p.getTranslation(datos, 2); p.getRotationQuaternion(datos, 5); }
							pon(SIGUIENDO);
						} else {
							TrackingFailureReason r = cam.getTrackingFailureReason();
							pon(r == TrackingFailureReason.INSUFFICIENT_LIGHT || r == TrackingFailureReason.INSUFFICIENT_FEATURES ? TAPADA : BUSCANDO);
						}
					} catch (InterruptedException e) { throw e; }
					catch (Exception e) { // la camara puede tardar en quedar libre al volver a la aplicacion
						Log.w("PosicionVR", e); pon(BUSCANDO); if (++fallos > 20) throw e; Thread.sleep(250);
					}
				}
			} catch (Throwable e) { Log.e("PosicionVR", "sin posicion", e); pon(FALLO); }
			finally {
				if (sesion != null) { try { sesion.pause(); } catch (Throwable ignorada) { } sesion.close(); }
				if (d != EGL14.EGL_NO_DISPLAY) {
					EGL14.eglMakeCurrent(d, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_CONTEXT);
					if (s != EGL14.EGL_NO_SURFACE) EGL14.eglDestroySurface(d, s);
					if (c != EGL14.EGL_NO_CONTEXT) EGL14.eglDestroyContext(d, c);
				}
			}
		}
	}
}
