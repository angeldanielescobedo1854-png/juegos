package com.mascota.perrito;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.res.Configuration;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Insets;
import android.graphics.Rect;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.Icon;
import android.media.AudioManager;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;
import android.os.SystemClock;
import android.provider.Settings;
import android.util.DisplayMetrics;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.view.WindowMetrics;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import com.mascota.perrito.Brain;
import java.util.Random;

/* loaded from: classes.dex */
public class PetService extends Service {
    private static final String CHANNEL = "perrito";
    static boolean running;
    static PetService instance;
    private Art art;
    private float density;
    private long downAt;
    private float downX;
    private float downY;
    private boolean dragging;
    private long last;
    private long lastOutside;
    private long lastTap;
    private long lastUse;
    private WindowManager.LayoutParams lp;
    private View menu;
    private boolean moved;
    private int outsideTaps;
    private BroadcastReceiver screen;
    private int taps;
    private View view;
    private WindowManager wm;
    private static final String[] SIZES = {"pequeño", "mediano", "grande"};
    private static final float[] FACTORS = {0.75f, 1.0f, 1.35f};
    private final Brain brain = new Brain(new Random());
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final double[] pose = new double[33];
    private final Runnable tick = new Runnable() { // from class: com.mascota.perrito.PetService.3
        @Override // java.lang.Runnable
        public void run() {
            long j;
            long uptimeMillis = SystemClock.uptimeMillis();
            double max = Math.max(0.001d, Math.min(0.05d, (uptimeMillis - PetService.this.last) / 1000.0d));
            PetService.this.last = uptimeMillis;
            if (((AudioManager) PetService.this.getSystemService("audio")).isMusicActive()) {
                PetService.this.lastUse = uptimeMillis;
            }
            PetService.this.brain.idle = (uptimeMillis - PetService.this.lastUse) / 1000.0d;
            PetService.this.brain.update(max);
            PetService.this.window();
            PetService.this.view.invalidate();
            boolean z = PetService.this.brain.quiet && PetService.this.brain.sink > 0.98d;
            Handler handler = PetService.this.handler;
            if (z) {
                j = 150;
            } else {
                j = PetService.this.brain.state == Brain.S.Sleep ? 50L : 16L;
            }
            handler.postDelayed(this, j);
        }
    };
    private final Runnable longPress = new Runnable() { // from class: com.mascota.perrito.PetService.4
        @Override // java.lang.Runnable
        public void run() {
            if (PetService.this.moved) {
                return;
            }
            PetService.this.pickUp();
        }
    };
    private final Runnable showMenu = new Runnable() { // from class: com.mascota.perrito.PetService.5
        @Override // java.lang.Runnable
        public void run() {
            PetService.this.openMenu();
        }
    };

    private long firstTap;
    private final Runnable summon = new Runnable() {
        @Override
        public void run() {
            PetService.this.outsideTaps = 0;
            Detector detector = Detector.instance;
            if (detector == null) {
                Toast.makeText(PetService.this, "Activa Perrito en Accesibilidad (si ya está activado, apágalo y vuelve a encenderlo)", Toast.LENGTH_LONG).show();
            } else if (detector.emptySpace(PetService.this.firstTap)) {
                PetService.this.brain.show();
            }
        }
    };

    private boolean hiddenByKeyboard;
    private Chat chat;

    private void closeChat() {
        if (this.chat != null) {
            this.chat.close();
            this.chat = null;
        }
    }

    /** Se quita un momento, toma una captura y abre la ventana de preguntas. */
    private void lookAtScreen() {
        closeChat();
        final String key = getSharedPreferences("p", 0).getString("gemini", "");
        final Detector detector = Detector.instance;
        if (key.isEmpty()) {
            tell("Primero guarda tu clave de Gemini en la app Perrito");
            return;
        }
        if (detector == null) {
            tell("Activa Perrito en Accesibilidad (apágalo y enciéndelo si ya estaba)");
            return;
        }
        if (Build.VERSION.SDK_INT < 30) {
            tell("Ver la pantalla necesita Android 11 o más nuevo");
            return;
        }
        vanish();
        this.handler.postDelayed(new Runnable() {
            @Override
            public void run() {
                detector.capture(new Detector.Shot() {
                    @Override
                    public void done(Bitmap screen) {
                        PetService.this.brain.show();
                        if (screen == null) {
                            PetService.this.tell("No pude ver la pantalla. Apaga y enciende Perrito en Accesibilidad.");
                            return;
                        }
                        try {
                            PetService.this.chat = new Chat(PetService.this, PetService.this.wm, key, screen);
                            PetService.this.chat.open();
                        } catch (Exception e) {
                            PetService.this.tell("No pude abrir la ventana de preguntas");
                        }
                    }
                });
            }
        }, 400L);
    }

    private void tell(String text) {
        Toast.makeText(this, text, Toast.LENGTH_LONG).show();
    }

    /** Desaparece de inmediato, sin animación. */
    private void vanishBrain() {
        this.brain.quiet = true;
        this.brain.parts.clear();
        this.brain.go(Brain.S.Hide);
        this.brain.sink = 1.0d;
    }

    /** Se esconde mientras se escribe y vuelve si estaba afuera. */
    void keyboard(boolean open) {
        if (open) {
            if (!this.brain.quiet) {
                this.hiddenByKeyboard = true;
            }
            vanish();
        } else if (this.hiddenByKeyboard) {
            this.hiddenByKeyboard = false;
            this.brain.show();
        }
    }

    /** Lo quita de la pantalla al instante (al escribir o apagar la pantalla). */
    void vanish() {
        closeMenu();
        this.handler.removeCallbacks(this.longPress);
        this.handler.removeCallbacks(this.showMenu);
        this.handler.removeCallbacks(this.summon);
        this.outsideTaps = 0;
        this.dragging = false;
        this.brain.touchEnd();
        vanishBrain();
        if (this.view != null) {
            window();
            this.view.invalidate();
        }
    }

    @Override // android.app.Service
    public IBinder onBind(Intent intent) {
        return null;
    }

    @Override // android.app.Service
    public int onStartCommand(Intent intent, int i, int i2) {
        String action = intent == null ? null : intent.getAction();
        if ("stop".equals(action)) {
            stopSelf();
            return 2;
        }
        startForeground(1, notification());
        if (!Settings.canDrawOverlays(this)) {
            stopSelf();
            return 2;
        }
        if (this.view == null && !create()) {
            stopSelf();
            return 2;
        }
        if ("toggle".equals(action)) {
            if (this.brain.quiet) {
                this.brain.show();
            } else {
                this.brain.hide();
            }
        }
        this.lastUse = SystemClock.uptimeMillis();
        return 1;
    }

    private PendingIntent action(String str, int i) {
        return PendingIntent.getService(this, i, new Intent(this, (Class<?>) PetService.class).setAction(str), 201326592);
    }

    private Notification notification() {
        ((NotificationManager) getSystemService("notification")).createNotificationChannel(new NotificationChannel(CHANNEL, "Perrito", 2));
        return new Notification.Builder(this, CHANNEL).setSmallIcon(R.drawable.icon).setContentTitle("Tu perrito está aquí").setContentText("3 toques en un espacio vacío lo llaman").setContentIntent(PendingIntent.getActivity(this, 0, new Intent(this, (Class<?>) MainActivity.class), 67108864)).addAction(new Notification.Action.Builder((Icon) null, "Mostrar / esconder", action("toggle", 1)).build()).addAction(new Notification.Action.Builder((Icon) null, "Salir", action("stop", 2)).build()).setOngoing(true).build();
    }

    private boolean create() {
        this.wm = (WindowManager) getSystemService("window");
        this.density = getResources().getDisplayMetrics().density;
        try {
            this.art = new Art(this, scale());
            this.view = new View(this) { // from class: com.mascota.perrito.PetService.1
                private final int[] at = new int[2];

                @Override // android.view.View
                protected void onDraw(Canvas canvas) {
                    PetService.this.paint(canvas, this, this.at);
                }

                @Override // android.view.View
                public boolean onTouchEvent(MotionEvent motionEvent) {
                    PetService.this.touch(motionEvent);
                    return true;
                }
            };
            WindowManager.LayoutParams layoutParams = new WindowManager.LayoutParams(1, 1, 2038, 262952, -3);
            this.lp = layoutParams;
            layoutParams.gravity = 51;
            if (Build.VERSION.SDK_INT >= 28) {
                this.lp.layoutInDisplayCutoutMode = 1;
            }
            if (Build.VERSION.SDK_INT >= 30) {
                this.lp.setFitInsetsTypes(0);
            }
            bounds();
            this.brain.start();
            vanishBrain();
            instance = this;
            this.wm.addView(this.view, this.lp);
            this.screen = new BroadcastReceiver() { // from class: com.mascota.perrito.PetService.2
                @Override // android.content.BroadcastReceiver
                public void onReceive(Context context, Intent intent) {
                    PetService.this.handler.removeCallbacks(PetService.this.tick);
                    PetService.this.vanish();
                    PetService.this.hiddenByKeyboard = false;
                    PetService.this.closeChat();
                    if ("android.intent.action.SCREEN_ON".equals(intent.getAction())) {
                        PetService.this.last = SystemClock.uptimeMillis();
                        PetService.this.handler.post(PetService.this.tick);
                    }
                }
            };
            IntentFilter intentFilter = new IntentFilter("android.intent.action.SCREEN_ON");
            intentFilter.addAction("android.intent.action.SCREEN_OFF");
            registerReceiver(this.screen, intentFilter);
            long uptimeMillis = SystemClock.uptimeMillis();
            this.lastUse = uptimeMillis;
            this.last = uptimeMillis;
            if (((PowerManager) getSystemService("power")).isInteractive()) {
                this.handler.post(this.tick);
            }
            running = true;
            return true;
        } catch (Exception unused) {
            return false;
        }
    }

    private float scale() {
        DisplayMetrics displayMetrics = getResources().getDisplayMetrics();
        return ((Math.min(displayMetrics.widthPixels, displayMetrics.heightPixels) * 0.34f) * FACTORS[getSharedPreferences("p", 0).getInt("size", 1)]) / 1000.0f;
    }

    private void bounds() {
        int dimensionPixelSize;
        int i;
        int i2;
        int i3;
        if (Build.VERSION.SDK_INT >= 30) {
            WindowMetrics maximumWindowMetrics = this.wm.getMaximumWindowMetrics();
            Insets insetsIgnoringVisibility = maximumWindowMetrics.getWindowInsets().getInsetsIgnoringVisibility(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
            Rect bounds = maximumWindowMetrics.getBounds();
            i3 = insetsIgnoringVisibility.left;
            dimensionPixelSize = insetsIgnoringVisibility.top;
            i = bounds.width() - insetsIgnoringVisibility.right;
            i2 = bounds.height() - insetsIgnoringVisibility.bottom;
        } else {
            DisplayMetrics displayMetrics = getResources().getDisplayMetrics();
            int identifier = getResources().getIdentifier("status_bar_height", "dimen", "android");
            dimensionPixelSize = identifier > 0 ? getResources().getDimensionPixelSize(identifier) : (int) (this.density * 24.0f);
            i = displayMetrics.widthPixels;
            i2 = displayMetrics.heightPixels;
            i3 = 0;
        }
        this.brain.area(i3, dimensionPixelSize, i, i2, scale());
    }

    @Override // android.app.Service, android.content.ComponentCallbacks
    public void onConfigurationChanged(Configuration configuration) {
        super.onConfigurationChanged(configuration);
        closeMenu();
        if (this.view != null) {
            bounds();
        }
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void window() {
        int i;
        int i2;
        int i3;
        int i4;
        PetService petService = this;
        if (petService.brain.quiet && petService.brain.sink > 0.98d) {
            i2 = 0;
            i = 0;
            i3 = 1;
            i4 = 1;
        } else if (petService.brain.state == Brain.S.Drag || petService.brain.state == Brain.S.Fall) {
            i = (int) petService.brain.left;
            i2 = (int) petService.brain.top;
            i3 = (int) (petService.brain.right - petService.brain.left);
            i4 = (int) (petService.brain.bottom - petService.brain.top);
        } else {
            double radians = Math.toRadians(petService.brain.angle);
            double cos = Math.cos(radians);
            double sin = Math.sin(radians);
            double depthFor = petService.brain.depthFor(0.34d);
            double d = -1.0E9d;
            double d2 = 1.0E9d;
            double d3 = 1.0E9d;
            int i5 = 0;
            double d4 = -1.0E9d;
            while (i5 < 4) {
                double d5 = sin;
                double d6 = d4;
                double d7 = (i5 % 2 == 0 ? -660 : 660) * petService.brain.scale;
                double d8 = depthFor;
                double d9 = ((i5 < 2 ? -1680 : 0) + depthFor) * petService.brain.scale;
                double d10 = (petService.brain.feetX + (d7 * cos)) - (d9 * d5);
                double d11 = petService.brain.feetY + (d7 * d5) + (d9 * cos);
                d2 = Math.min(d2, d10);
                d = Math.max(d, d10);
                d3 = Math.min(d3, d11);
                d4 = Math.max(d6, d11);
                i5++;
                petService = this;
                sin = d5;
                depthFor = d8;
            }
            double max = Math.max(d2, petService.brain.left);
            double max2 = Math.max(d3, petService.brain.top);
            double min = Math.min(d, petService.brain.right);
            double min2 = Math.min(d4, petService.brain.bottom);
            int i6 = (int) max;
            int max3 = Math.max(1, (int) (min - max));
            i4 = Math.max(1, (int) (min2 - max2));
            i = i6;
            i3 = max3;
            i2 = (int) max2;
        }
        if (Math.abs(i - petService.lp.x) > 2 || Math.abs(i2 - petService.lp.y) > 2 || Math.abs(i3 - petService.lp.width) > 2 || Math.abs(i4 - petService.lp.height) > 2) {
            petService.lp.x = i;
            petService.lp.y = i2;
            petService.lp.width = i3;
            petService.lp.height = i4;
            petService.wm.updateViewLayout(petService.view, petService.lp);
        }
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void paint(Canvas canvas, View view, int[] iArr) {
        if (!this.brain.quiet || this.brain.sink <= 0.98d) {
            view.getLocationOnScreen(iArr);
            canvas.translate(-iArr[0], -iArr[1]);
            canvas.clipRect((float) this.brain.left, (float) this.brain.top, (float) this.brain.right, (float) this.brain.bottom);
            canvas.translate((float) this.brain.feetX, (float) this.brain.feetY);
            canvas.rotate((float) this.brain.angle);
            canvas.scale((float) this.brain.scale, (float) this.brain.scale);
            this.brain.finalPose(this.pose);
            canvas.save();
            canvas.translate(0.0f, (float) this.brain.depth());
            this.art.draw(canvas, this.brain, this.pose);
            canvas.restore();
            this.art.paws(canvas, this.pose, this.brain.paws());
        }
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void pickUp() {
        this.dragging = true;
        this.brain.grab();
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void touch(MotionEvent motionEvent) {
        int i;
        long uptimeMillis = SystemClock.uptimeMillis();
        this.lastUse = uptimeMillis;
        float rawX = motionEvent.getRawX();
        float rawY = motionEvent.getRawY();
        int actionMasked = motionEvent.getActionMasked();
        if (actionMasked == 0) {
            this.downX = rawX;
            this.downY = rawY;
            this.downAt = uptimeMillis;
            this.moved = false;
            this.dragging = false;
            this.handler.removeCallbacks(this.showMenu);
            this.brain.touchStart(rawX, rawY);
            this.handler.postDelayed(this.longPress, 350L);
            return;
        }
        if (actionMasked != 1) {
            if (actionMasked == 2) {
                double hypot = Math.hypot(rawX - this.downX, rawY - this.downY);
                if (hypot > this.density * 12.0f) {
                    this.moved = true;
                }
                this.brain.touchMove(rawX, rawY);
                if (this.dragging || hypot <= this.density * 120.0f) {
                    return;
                }
                pickUp();
                return;
            }
            if (actionMasked != 3) {
                if (actionMasked == 4 && this.brain.quiet) {
                    i = uptimeMillis - this.lastOutside < 600 ? 1 + this.outsideTaps : 1;
                    this.outsideTaps = i;
                    this.lastOutside = uptimeMillis;
                    this.handler.removeCallbacks(this.summon);
                    if (i == 1) {
                        this.firstTap = uptimeMillis;
                    }
                    if (i >= 3) {
                        // espera un momento: si el toque abrió o movió algo, no era un espacio vacío
                        this.handler.postDelayed(this.summon, 450L);
                        return;
                    }
                    return;
                }
                return;
            }
        }
        this.handler.removeCallbacks(this.longPress);
        this.brain.touchEnd();
        if (this.dragging) {
            this.brain.drop();
        } else if (!this.moved && uptimeMillis - this.downAt < 300 && motionEvent.getActionMasked() == 1) {
            i = uptimeMillis - this.lastTap < 500 ? 1 + this.taps : 1;
            this.taps = i;
            this.lastTap = uptimeMillis;
            if (i >= 3) {
                this.taps = 0;
                this.brain.hide();
            } else {
                this.brain.click();
                if (this.taps == 2) {
                    this.handler.postDelayed(this.showMenu, 400L);
                }
            }
        }
        this.dragging = false;
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void openMenu() {
        if (this.menu != null || this.view == null || this.brain.quiet) {
            return;
        }
        LinearLayout linearLayout = new LinearLayout(this);
        linearLayout.setOrientation(1);
        int i = (int) (this.density * 8.0f);
        linearLayout.setPadding(0, i, 0, i);
        row(linearLayout, "Preguntar (ver pantalla)", new Runnable() {
            @Override
            public void run() {
                PetService.this.lookAtScreen();
            }
        });
        item(linearLayout, "Feliz", Brain.S.Happy);
        item(linearLayout, "Triste", Brain.S.Sad);
        item(linearLayout, "Enojado", Brain.S.Angry);
        item(linearLayout, "Dar una vuelta", Brain.S.Spin);
        item(linearLayout, "Caminar", Brain.S.Walk);
        item(linearLayout, "Dormir", Brain.S.Sleep);
        item(linearLayout, "Ir a otro lado", Brain.S.Hide);
        final int i2 = getSharedPreferences("p", 0).getInt("size", 1);
        row(linearLayout, "Tamaño: " + SIZES[i2], new Runnable() { // from class: com.mascota.perrito.PetService.6
            @Override // java.lang.Runnable
            public void run() {
                PetService.this.resize((i2 + 1) % PetService.SIZES.length);
            }
        });
        row(linearLayout, "Esconder", new Runnable() { // from class: com.mascota.perrito.PetService.7
            @Override // java.lang.Runnable
            public void run() {
                PetService.this.brain.hide();
            }
        });
        row(linearLayout, "Salir", new Runnable() { // from class: com.mascota.perrito.PetService.8
            @Override // java.lang.Runnable
            public void run() {
                PetService.this.stopSelf();
            }
        });
        row(linearLayout, "Cerrar menú", new Runnable() { // from class: com.mascota.perrito.PetService.9
            @Override // java.lang.Runnable
            public void run() {
            }
        });
        ScrollView scrollView = new ScrollView(this) { // from class: com.mascota.perrito.PetService.10
            @Override // android.view.ViewGroup, android.view.View
            public boolean dispatchTouchEvent(MotionEvent motionEvent) {
                PetService.this.lastUse = SystemClock.uptimeMillis();
                if (motionEvent.getActionMasked() == 4) {
                    PetService.this.closeMenu();
                    return true;
                }
                return super.dispatchTouchEvent(motionEvent);
            }
        };
        GradientDrawable gradientDrawable = new GradientDrawable();
        gradientDrawable.setColor(-133652);
        gradientDrawable.setCornerRadius(this.density * 18.0f);
        gradientDrawable.setStroke((int) (this.density * 2.0f), -5674948);
        scrollView.setBackground(gradientDrawable);
        scrollView.addView(linearLayout);
        WindowManager.LayoutParams layoutParams = new WindowManager.LayoutParams((int) (this.density * 220.0f), -2, 2038, 262184, -3);
        layoutParams.gravity = 17;
        this.menu = scrollView;
        this.wm.addView(scrollView, layoutParams);
    }

    private void item(LinearLayout linearLayout, String str, final Brain.S s) {
        row(linearLayout, str, new Runnable() { // from class: com.mascota.perrito.PetService.11
            @Override // java.lang.Runnable
            public void run() {
                PetService.this.brain.act(s);
            }
        });
    }

    private void row(LinearLayout linearLayout, String str, final Runnable runnable) {
        TextView textView = new TextView(this);
        textView.setText(str);
        textView.setTextSize(17.0f);
        textView.setTextColor(-12966374);
        textView.setGravity(17);
        float f = this.density;
        textView.setPadding(0, (int) (f * 11.0f), 0, (int) (f * 11.0f));
        textView.setOnClickListener(new View.OnClickListener() { // from class: com.mascota.perrito.PetService.12
            @Override // android.view.View.OnClickListener
            public void onClick(View view) {
                PetService.this.closeMenu();
                runnable.run();
            }
        });
        linearLayout.addView(textView);
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void closeMenu() {
        View view = this.menu;
        if (view != null) {
            this.wm.removeView(view);
        }
        this.menu = null;
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void resize(int i) {
        getSharedPreferences("p", 0).edit().putInt("size", i).apply();
        try {
            this.art = new Art(this, scale());
            bounds();
        } catch (Exception unused) {
        }
    }

    @Override // android.app.Service
    public void onDestroy() {
        closeMenu();
        closeChat();
        running = false;
        instance = null;
        this.handler.removeCallbacksAndMessages(null);
        BroadcastReceiver broadcastReceiver = this.screen;
        if (broadcastReceiver != null) {
            unregisterReceiver(broadcastReceiver);
        }
        View view = this.view;
        if (view != null) {
            this.wm.removeView(view);
        }
        this.view = null;
        super.onDestroy();
    }
}
