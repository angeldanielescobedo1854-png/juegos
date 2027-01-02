package com.mascota.perrito;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.LinearGradient;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.Rect;
import android.graphics.RectF;
import android.graphics.Shader;
import com.mascota.perrito.Brain;
import java.io.IOException;
import java.io.InputStream;
import java.nio.IntBuffer;
import java.util.Iterator;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/* loaded from: classes.dex */
class Art {
    static final int BROWN = -5674948;
    static final int CREAM = -133652;
    static final float CX = 637.0f;
    static final int DARK = -14936559;
    static final float FY = 1480.0f;
    static final int TAN = -799589;
    static final int TAND = -1854852;
    private final Bitmap body;
    private final Bitmap bodyBack;
    final Path eye;
    final Path eyeBig;
    final Path growlG;
    final Path happyG;
    private final Bitmap headBack;
    private final Bitmap headNow;
    private final int[] headPx;
    final Path spiral;
    final Path starG;
    final Path tearG;
    final Path teethG;
    private final float tex;
    private final int th;
    private final int tw;
    final Path veinG;
    private final int[] warp;
    private final Path work;
    private final Path work2;
    final Path zedG;
    static final RectF HR = new RectF(145.0f, 140.0f, 1150.0f, 980.0f);
    static final RectF BR = new RectF(280.0f, 750.0f, 1000.0f, 1420.0f);
    private double lastL = 999.0d;
    private double lastR = 999.0d;
    private final Paint img = new Paint(3);
    private final RectF tmp = new RectF();
    final Paint brown = fill(BROWN);
    final Paint cream = fill(CREAM);
    final Paint tan = fill(TAN);
    final Paint tanD = fill(TAND);
    final Paint dark = fill(DARK);
    final Paint olive = fill(-10593217);
    final Paint white = fill(-1);
    final Paint patch = fill(-1186593);
    final Paint mouthB = fill(-9755600);
    final Paint tongue = fill(-1013101);
    final Paint blush = fill(-685434);
    final Paint tear = fill(-8600334);
    final Paint star = fill(-12470);
    final Paint steam = fill(-855310);
    final Paint dust = fill(-2306112);
    final Paint skin = fill(-1);
    final Paint soft = fill(-1);
    final Paint line = pen(BROWN, 8.0f);
    final Paint eyeP = pen(DARK, 12.0f);
    final Paint lidP = pen(-12966374, 11.0f);
    final Paint arcP = pen(-14017516, 17.0f);
    final Paint toeP = pen(-3564948, 6.0f);
    final Paint browP = pen(-8631768, 19.0f);
    final Paint veinP = pen(-2080710, 15.0f);
    final Paint mouthP = pen(-13294038, 9.0f);
    final Paint spiralP = pen(-11914198, 12.0f);
    final Paint legO = pen(BROWN, 128.0f);
    final Paint legC = pen(CREAM, 112.0f);
    final Paint legT = pen(TAN, 112.0f);
    final Paint legTD = pen(TAND, 112.0f);
    final Paint tailO = pen(BROWN, 82.0f);
    final Paint tailF = pen(TAN, 66.0f);
    final Paint tailTip = pen(CREAM, 66.0f);
    final Paint starP = pen(-2517462, 7.0f);
    final Paint zedP = pen(-9468215, 15.0f);
    final Paint zedW = pen(-1, 30.0f);
    final Paint steamP = pen(-4605511, 7.0f);
    final Paint shineP = pen(-5225389, 6.0f);
    final Paint tearP = pen(-1, 6.0f);
    final Paint toothP = pen(-13294038, 5.0f);
    final Paint frownP = pen(-13294038, 13.0f);

    static Paint fill(int i) {
        Paint paint = new Paint(1);
        paint.setColor(i);
        return paint;
    }

    static Paint pen(int i, float f) {
        Paint fill = fill(i);
        fill.setStyle(Paint.Style.STROKE);
        fill.setStrokeWidth(f);
        fill.setStrokeCap(Paint.Cap.ROUND);
        fill.setStrokeJoin(Paint.Join.ROUND);
        return fill;
    }

    static Path path(String str) {
        Path path = new Path();
        Matcher matcher = Pattern.compile("[MLQCZ]|-?[0-9]+(\\.[0-9]+)?").matcher(str);
        float[] fArr = new float[6];
        char c = 'M';
        while (true) {
            int i = 0;
            while (matcher.find()) {
                String group = matcher.group();
                if (Character.isLetter(group.charAt(0))) {
                    c = group.charAt(0);
                    if (c == 'Z') {
                        path.close();
                    }
                } else {
                    int i2 = i + 1;
                    fArr[i] = Float.parseFloat(group);
                    if (i2 < (c == 'C' ? 6 : c == 'Q' ? 4 : 2)) {
                        i = i2;
                    } else if (c == 'M') {
                        path.moveTo(fArr[0], fArr[1]);
                    } else if (c == 'L') {
                        path.lineTo(fArr[0], fArr[1]);
                    } else if (c == 'Q') {
                        path.quadTo(fArr[0], fArr[1], fArr[2], fArr[3]);
                    } else {
                        path.cubicTo(fArr[0], fArr[1], fArr[2], fArr[3], fArr[4], fArr[5]);
                    }
                }
            }
            return path;
        }
    }

    Art(Context context, float f) throws IOException {
        Path path = path("M342,568 C338,510 380,470 433,470 C490,470 527,530 523,612 C500,638 470,648 433,648 C385,648 345,615 342,568 Z");
        this.eye = path;
        Path path2 = new Path();
        this.eyeBig = path2;
        Path path3 = new Path();
        this.spiral = path3;
        this.starG = path("M0,-40 L11,-14 L39,-12 L17,6 L25,34 L0,18 L-25,34 L-17,6 L-39,-12 L-11,-14 Z");
        this.tearG = path("M0,-34 C10,-10 20,0 20,14 C20,26 11,34 0,34 C-11,34 -20,26 -20,14 C-20,0 -10,-10 0,-34 Z");
        this.happyG = path("M362,592 Q436,490 510,592");
        this.growlG = path("M560,934 C575,890 700,890 715,934 C700,952 575,952 560,934 Z");
        this.teethG = path("M575,924 L605,926 L637,924 L669,926 L700,924 M605,905 L605,946 M637,902 L637,948 M669,905 L669,946");
        this.veinG = path("M-42,-14 Q-14,-14 -14,-42 M42,-14 Q14,-14 14,-42 M-42,14 Q-14,14 -14,42 M42,14 Q14,14 14,42");
        this.zedG = path("M-26,-30 L26,-30 L-26,30 L26,30");
        this.work = new Path();
        this.work2 = new Path();
        this.tex = Math.min(0.7f, Math.max(0.2f, f * 1.6f));
        RectF rectF = BR;
        this.body = load(context, "body.png", rectF);
        RectF rectF2 = HR;
        this.headBack = load(context, "headback.png", rectF2);
        this.bodyBack = load(context, "bodyback.png", rectF);
        Bitmap load = load(context, "head.png", rectF2);
        int width = load.getWidth();
        this.tw = width;
        int height = load.getHeight();
        this.th = height;
        int[] iArr = new int[width * height];
        this.headPx = iArr;
        this.warp = new int[width * height];
        load.copyPixelsToBuffer(IntBuffer.wrap(iArr));
        this.headNow = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888);
        Path path4 = new Path();
        pen(0, 12.0f).getFillPath(path, path4);
        path2.set(path);
        path2.op(path4, Path.Op.UNION);
        path3.moveTo(0.0f, 0.0f);
        for (int i = 1; i < 60; i++) {
            double d = i;
            double d2 = 0.27d * d;
            double d3 = d * 1.2d;
            this.spiral.lineTo((float) (Math.cos(d2) * d3), (float) (Math.sin(d2) * d3));
        }
        this.skin.setShader(new LinearGradient(0.0f, 458.0f, 0.0f, 660.0f, -1918840, -599628, Shader.TileMode.CLAMP));
        this.soft.setShader(new RadialGradient(0.0f, 0.0f, 1.0f, new int[]{-3160638, -3160638, 13616578}, new float[]{0.0f, 0.72f, 1.0f}, Shader.TileMode.CLAMP));
    }

    private Bitmap load(Context context, String str, RectF rectF) throws IOException {
        InputStream open = context.getAssets().open(str);
        try {
            return Bitmap.createScaledBitmap(Bitmap.createBitmap(BitmapFactory.decodeStream(open), (int) rectF.left, (int) rectF.top, (int) rectF.width(), (int) rectF.height()), Math.round(rectF.width() * this.tex), Math.round(rectF.height() * this.tex), true);
        } finally {
            open.close();
        }
    }

    private void warpEars(double d, double d2) {
        if (Math.abs(d - this.lastL) >= 0.5d || Math.abs(d2 - this.lastR) >= 0.5d) {
            this.lastL = d;
            this.lastR = d2;
            int[] iArr = this.headPx;
            int[] iArr2 = this.warp;
            System.arraycopy(iArr, 0, iArr2, 0, iArr2.length);
            ear(442.0d, 255.0d, 255.0d, 510.0d, 352.0d, 375.0d, 0.0d, 452.0d, d, -1);
            ear(835.0d, 240.0d, 1035.0d, 512.0d, 935.0d, 370.0d, 826.0d, 1247.0d, -d2, 1);
            this.headNow.copyPixelsFromBuffer(IntBuffer.wrap(this.warp));
        }
    }

    private void ear(double d, double d2, double d3, double d4, double d5, double d6, double d7, double d8, double d9, int i) {
        double d10;
        double d11;
        double d12 = d3 - d;
        double d13 = d4 - d2;
        double hypot = Math.hypot(d12, d13);
        double d14 = (-d13) / hypot;
        double d15 = d12 / hypot;
        long j = 0;
        if (i * d14 < 0.0d) {
            d14 = -d14;
            d15 = -d15;
        }
        RectF rectF = HR;
        int max = Math.max(0, (int) ((d7 - rectF.left) * this.tex));
        int min = Math.min(this.tw, (int) ((d8 - rectF.left) * this.tex));
        int min2 = Math.min(this.th, (int) ((640.0f - rectF.top) * this.tex));
        double d16 = ((-d9) * 3.141592653589793d) / 180.0d;
        for (int i2 = 0; i2 < min2; i2++) {
            double d17 = (i2 / this.tex) + HR.top;
            int i3 = max;
            while (i3 < min) {
                int i4 = min2;
                int i5 = max;
                double d18 = (i3 / this.tex) + HR.left;
                double d19 = ((d18 - d) * d14) + ((d17 - d2) * d15);
                if (d19 <= 0.0d) {
                    d10 = d15;
                    d11 = d14;
                } else {
                    d10 = d15;
                    double d20 = d19 / 130.0d;
                    d11 = d14;
                    double min3 = Math.min(1.0d, d20);
                    double d21 = min3 * min3 * (3.0d - (min3 * 2.0d)) * d16;
                    double cos = Math.cos(d21);
                    double sin = Math.sin(d21);
                    double d22 = d18 - d5;
                    double d23 = d17 - d6;
                    this.warp[(this.tw * i2) + i3] = sample(this.tex * (((d5 + (d22 * cos)) - (d23 * sin)) - HR.left), (((d6 + (d22 * sin)) + (d23 * cos)) - HR.top) * this.tex);
                }
                i3++;
                d15 = d10;
                min2 = i4;
                max = i5;
                d14 = d11;
                j = 0;
            }
        }
    }

    private int sample(double d, double d2) {
        int floor = (int) Math.floor(d);
        int floor2 = (int) Math.floor(d2);
        if (floor >= 0 && floor2 >= 0) {
            int i = this.tw;
            if (floor < i - 1 && floor2 < this.th - 1) {
                int i2 = (int) ((d - floor) * 256.0d);
                int i3 = (int) ((d2 - floor2) * 256.0d);
                int i4 = (floor2 * i) + floor;
                int[] iArr = this.headPx;
                int i5 = iArr[i4];
                int i6 = iArr[i4 + 1];
                int i7 = iArr[i4 + i];
                int i8 = iArr[i4 + i + 1];
                if (i5 == i6 && i5 == i7 && i5 == i8) {
                    return i5;
                }
                int i9 = 0;
                for (int i10 = 0; i10 < 32; i10 += 8) {
                    int i11 = 256 - i2;
                    i9 |= (((((((i5 >>> i10) & 255) * i11) + (((i6 >>> i10) & 255) * i2)) * (256 - i3)) + (((((i7 >>> i10) & 255) * i11) + (((i8 >>> i10) & 255) * i2)) * i3)) >>> 16) << i10;
                }
                return i9;
            }
        }
        return 0;
    }

    private void oval(Canvas canvas, double d, double d2, double d3, double d4, Paint paint) {
        this.tmp.set((float) (d - d3), (float) (d2 - d4), (float) (d + d3), (float) (d2 + d4));
        canvas.drawOval(this.tmp, paint);
    }

    private static void seg(Canvas canvas, double d, double d2, double d3, double d4, Paint paint) {
        canvas.drawLine((float) d, (float) d2, (float) d3, (float) d4, paint);
    }

    private static void layer(Canvas canvas, double d) {
        canvas.saveLayerAlpha(null, (int) (Math.max(0.0d, Math.min(1.0d, d)) * 255.0d));
    }

    void draw(Canvas canvas, Brain brain, double[] dArr) {
        double[] dArr2;
        Brain brain2;
        Art art = this;
        double cos = Math.cos(Math.toRadians(brain.yaw));
        boolean z = cos < 0.0d;
        double sqrt = Math.sqrt((cos * cos * 0.95d) + 0.05d);
        double d = brain.squash - dArr[24];
        art.warpEars(dArr[5], dArr[6]);
        canvas.save();
        canvas.translate(0.0f, (float) (-dArr[0]));
        canvas.rotate((float) dArr[1]);
        canvas.scale((float) (sqrt * (z ? -1 : 1) * ((0.75d * d) + 1.0d)), (float) (1.0d - d));
        canvas.translate(-637.0f, -1480.0f);
        if (z) {
            leg(canvas, 530.0d, 1330.0d, dArr[25] + 525.0d, dArr[26] + 1430.0d, art.legC, art.cream, false);
            leg(canvas, 745.0d, 1330.0d, dArr[27] + 750.0d, dArr[28] + 1430.0d, art.legC, art.cream, false);
            canvas.drawBitmap(art.bodyBack, (Rect) null, BR, art.img);
            leg(canvas, 430.0d, 1320.0d, dArr[29] + 425.0d, dArr[30] + 1432.0d, art.legT, art.tan, false);
            leg(canvas, 845.0d, 1320.0d, dArr[31] + 850.0d, dArr[32] + 1432.0d, art.legT, art.tan, false);
            art.pushHead(canvas, dArr);
            canvas.drawBitmap(art.headBack, (Rect) null, HR, art.img);
            canvas.restore();
            tail(canvas, 637.0d, 1290.0d, dArr[21] - 45.0d);
            dArr2 = dArr;
            brain2 = brain;
        } else {
            tail(canvas, 925.0d, 1300.0d, dArr[21]);
            leg(canvas, 400.0d, 1320.0d, dArr[29] + 388.0d, dArr[30] + 1422.0d, art.legTD, art.tanD, true);
            leg(canvas, 875.0d, 1320.0d, dArr[31] + 890.0d, dArr[32] + 1422.0d, art.legTD, art.tanD, true);
            canvas.drawBitmap(art.body, (Rect) null, BR, art.img);
            leg(canvas, 535.0d, 1335.0d, dArr[25] + 530.0d, dArr[26] + 1432.0d, art.legC, art.cream, true);
            leg(canvas, 742.0d, 1335.0d, dArr[27] + 748.0d, dArr[28] + 1432.0d, art.legC, art.cream, true);
            art.pushHead(canvas, dArr);
            canvas.drawBitmap(art.headNow, (Rect) null, HR, art.img);
            dArr2 = dArr;
            brain2 = brain;
            art.face(canvas, dArr2, brain2.time);
            canvas.restore();
        }
        canvas.restore();
        if (dArr2[23] > 0.05d) {
            int i = 0;
            while (i < 4) {
                double d2 = (brain2.time * 4.0d) + ((i * 3.141592653589793d) / 2.0d);
                shape(canvas, art.starG, art.star, art.starP, Math.cos(d2) * 400.0d, ((Math.sin(d2) * 85.0d) - 1290.0d) - dArr2[0], 1.25d * ((Math.sin(d2) * 0.2d) + 0.85d), 120.0d * brain2.time, dArr2[23]);
                i++;
                dArr2 = dArr;
                brain2 = brain2;
                art = this;
            }
        }
        Iterator<Brain.Particle> it = brain2.parts.iterator();
        while (it.hasNext()) {
            particle(canvas, it.next());
        }
    }

    private void pushHead(Canvas canvas, double[] dArr) {
        canvas.save();
        canvas.translate((float) dArr[2], (float) dArr[3]);
        canvas.rotate((float) dArr[4], CX, 900.0f);
    }

    private void leg(Canvas canvas, double d, double d2, double d3, double d4, Paint paint, Paint paint2, boolean z) {
        double d5 = d4 - 18.0d;
        seg(canvas, d, d2, d3, d5, this.legO);
        double d6 = d4 + 4.0d;
        oval(canvas, d3, d6, 76.0d, 46.0d, this.brown);
        seg(canvas, d, d2 - 9.0d, d3, d5, paint);
        oval(canvas, d3, d6, 68.0d, 38.0d, paint2);
        if (z) {
            double d7 = d4 + 14.0d;
            double d8 = d4 + 34.0d;
            seg(canvas, d3 - 21.0d, d7, d3 - 22.0d, d8, this.toeP);
            seg(canvas, d3 + 21.0d, d7, d3 + 22.0d, d8, this.toeP);
        }
    }

    void paws(Canvas canvas, double[] dArr, double d) {
        double d2;
        double d3;
        if (d < 0.02d) {
            return;
        }
        int i = 0;
        while (i < 2) {
            if (i == 0) {
                d2 = dArr[25];
                d3 = -335.0d;
            } else {
                d2 = dArr[27];
                d3 = 335.0d;
            }
            double d4 = d2 + d3;
            double d5 = (((1.0d - d) * 140.0d) - 12.0d) + ((i == 0 ? dArr[26] : dArr[28]) * 0.9d);
            oval(canvas, d4, d5, 72.0d, 62.0d, this.cream);
            oval(canvas, d4, d5, 72.0d, 62.0d, this.line);
            double d6 = d5 - 26.0d;
            double d7 = d5 + 4.0d;
            seg(canvas, d4 - 22.0d, d6, d4 - 24.0d, d7, this.toeP);
            seg(canvas, d4 + 22.0d, d6, d4 + 24.0d, d7, this.toeP);
            i++;
        }
    }

    private void tail(Canvas canvas, double d, double d2, double d3) {
        double radians = Math.toRadians(d3);
        double cos = Math.cos(radians);
        double sin = Math.sin(radians);
        double d4 = ((cos * 135.0d) + d) - (sin * 15.0d);
        double d5 = (135.0d * sin) + d2 + (15.0d * cos);
        double d6 = cos * 165.0d;
        double d7 = sin * 165.0d;
        double d8 = d + d6 + d7;
        double d9 = (d7 + d2) - d6;
        this.work.rewind();
        this.work.moveTo((float) d, (float) d2);
        this.work.quadTo((float) d4, (float) d5, (float) d8, (float) d9);
        canvas.drawPath(this.work, this.tailO);
        canvas.drawPath(this.work, this.tailF);
        double d10 = (d * 0.09d) + (d4 * 0.42d) + (d8 * 0.49d);
        double d11 = (0.09d * d2) + (0.42d * d5) + (0.49d * d9);
        seg(canvas, ((d8 - d10) * 0.55d) + d10, ((d9 - d11) * 0.55d) + d11, d8, d9, this.tailTip);
    }

    private void face(Canvas canvas, double[] dArr, double d) {
        double d2 = dArr[20];
        if (d2 > 0.02d) {
            this.blush.setAlpha((int) (Math.min(1.0d, d2) * 140.0d));
            oval(canvas, 372.0d, 712.0d, 58.0d, 34.0d, this.blush);
            oval(canvas, 912.0d, 712.0d, 58.0d, 34.0d, this.blush);
        }
        eye(canvas, dArr, 1, d);
        canvas.save();
        canvas.translate(1285.0f, 2.0f);
        canvas.scale(-1.0f, 1.0f);
        eye(canvas, dArr, -1, d);
        canvas.restore();
        double d3 = dArr[13];
        if (d3 > 0.03d) {
            this.browP.setAlpha((int) (Math.min(1.0d, d3) * 255.0d));
            double d4 = dArr[14];
            double d5 = d4 * 26.0d;
            double d6 = d4 * 30.0d;
            seg(canvas, 385.0d, 432.0d - d5, 492.0d, d6 + 432.0d, this.browP);
            seg(canvas, 900.0d, 434.0d - d5, 793.0d, d6 + 434.0d, this.browP);
        }
        mouth(canvas, dArr, d);
        double d7 = dArr[22];
        if (d7 > 0.05d) {
            float sin = (float) (d7 * ((Math.sin(14.0d * d) * 0.12d) + 1.0d));
            canvas.save();
            canvas.translate(560.0f, 300.0f);
            canvas.scale(sin, sin);
            canvas.drawPath(this.veinG, this.veinP);
            canvas.restore();
        }
    }

    private void eye(Canvas canvas, double[] dArr, int i, double d) {
        double d2;
        double min = Math.min(1.0d, dArr[9] * 1.4d);
        double min2 = Math.min(1.0d, dArr[23] * 1.4d);
        double d3 = dArr[10] * i;
        double d4 = dArr[11];
        double d5 = dArr[12];
        canvas.drawPath(this.eye, this.dark);
        canvas.save();
        canvas.clipPath(this.eye);
        oval(canvas, 436.0d + (9.0d * d3), 561.0d + (7.0d * d4), 80.0d, 79.0d, this.olive);
        oval(canvas, 440.0d + (21.0d * d3), 558.0d + (17.0d * d4), d5 * 68.0d, d5 * 70.0d, this.dark);
        double d6 = d3 * 14.0d;
        double d7 = d4 * 11.0d;
        oval(canvas, (i * 17) + 440 + d6, d7 + 530.0d, 21.0d, 21.0d, this.white);
        oval(canvas, (440 - (i * 24)) + d6, d7 + 596.0d, 9.0d, 9.0d, this.white);
        canvas.restore();
        canvas.drawPath(this.eye, this.eyeP);
        double max = Math.max(0.0d, Math.min(1.0d, dArr[7]));
        double d8 = dArr[8];
        if (max > 0.03d) {
            d2 = min;
            if (d2 < 1.0d) {
                float f = (float) (((130.0d * max) + 455.0d) - (42.0d * d8));
                float f2 = (float) ((155.0d * max) + 455.0d + (d8 * 52.0d));
                float f3 = (float) ((max * 255.0d) + 435.0d);
                this.work.rewind();
                this.work.moveTo(320.0f, 440.0f);
                this.work.lineTo(320.0f, f);
                this.work.quadTo(433.0f, f3, 540.0f, f2);
                this.work.lineTo(540.0f, 440.0f);
                this.work.close();
                this.work2.rewind();
                this.work2.moveTo(320.0f, f);
                this.work2.quadTo(433.0f, f3, 540.0f, f2);
                canvas.save();
                canvas.clipPath(this.eyeBig);
                canvas.drawPath(this.work, this.skin);
                canvas.drawPath(this.work2, this.lidP);
                canvas.restore();
            }
        } else {
            d2 = min;
        }
        if (d2 > 0.02d) {
            layer(canvas, d2);
            canvas.drawPath(this.eyeBig, this.skin);
            canvas.drawPath(this.happyG, this.arcP);
            canvas.restore();
        }
        if (min2 > 0.02d) {
            layer(canvas, min2);
            canvas.drawPath(this.eye, this.cream);
            canvas.drawPath(this.eye, this.eyeP);
            canvas.translate(434.0f, 560.0f);
            canvas.rotate((float) (300.0d * d));
            canvas.drawPath(this.spiral, this.spiralP);
            canvas.restore();
        }
    }

    private void mouth(Canvas canvas, double[] dArr, double d) {
        double d2 = dArr[15];
        if (d2 <= 0.06d) {
            if (dArr[16] > 0.06d) {
                oval(canvas, 637.0d, 916.0d, 98.0d, 34.0d, this.patch);
                double d3 = dArr[16];
                oval(canvas, 637.0d, 920.0d, (d3 * 6.0d) + 30.0d, d3 * 36.0d, this.mouthB);
                double d4 = dArr[16];
                oval(canvas, 637.0d, 920.0d, (6.0d * d4) + 30.0d, d4 * 36.0d, this.mouthP);
                return;
            }
            double d5 = dArr[18];
            if (d5 > 0.06d) {
                layer(canvas, d5);
                oval(canvas, 637.0d, 918.0d, 108.0d, 38.0d, this.patch);
                canvas.drawPath(this.growlG, this.white);
                canvas.drawPath(this.growlG, this.mouthP);
                canvas.drawPath(this.teethG, this.toothP);
                canvas.restore();
                return;
            }
            double d6 = dArr[17];
            if (d6 > 0.06d) {
                layer(canvas, d6);
                oval(canvas, 637.0d, 918.0d, 104.0d, 36.0d, this.patch);
                float sin = (float) (Math.sin(17.0d * d) * 4.0d);
                this.work.rewind();
                this.work.moveTo(578.0f, 940.0f);
                this.work.cubicTo(606.0f, sin + 893.0f, 668.0f, 893.0f - sin, 696.0f, 940.0f);
                canvas.drawPath(this.work, this.frownP);
                canvas.restore();
                return;
            }
            return;
        }
        float f = (float) (d2 * 105.0d);
        double d7 = dArr[19];
        this.work.rewind();
        this.work.moveTo(540.0f, 894.0f);
        this.work.quadTo(592.0f, 932.0f, CX, 894.0f);
        this.work.quadTo(684.0f, 932.0f, 735.0f, 894.0f);
        float f2 = (0.72f * f) + 894.0f;
        float f3 = f + 894.0f;
        this.work.cubicTo(738.0f, f2, 690.0f, f3, CX, f3);
        this.work.cubicTo(584.0f, f3, 536.0f, f2, 540.0f, 894.0f);
        this.work.close();
        double d8 = f;
        double d9 = (0.42d * d8) + 905.0d;
        double d10 = d8 * 0.72d;
        oval(canvas, 637.0d, d9, 108.0d, Math.max(40.0d, d10), this.cream);
        oval(canvas, 637.0d, d9, 108.0d, Math.max(40.0d, d10), this.line);
        canvas.save();
        canvas.translate(CX, 900.0f);
        canvas.scale(112.0f, 27.0f);
        canvas.drawCircle(0.0f, 0.0f, 1.0f, this.soft);
        canvas.restore();
        canvas.drawPath(this.work, this.mouthB);
        canvas.drawPath(this.work, this.mouthP);
        canvas.save();
        canvas.clipPath(this.work);
        oval(canvas, 637.0d, (d8 * (1.02d - (d7 * 0.16d))) + 894.0d, 62.0d, d8 * 0.45d, this.tongue);
        seg(canvas, 637.0d, d10 + 894.0d, 637.0d, (d8 * 1.1d) + 894.0d, this.shineP);
        canvas.restore();
        seg(canvas, 540.0d, 894.0d, 520.0d, 874.0d, this.mouthP);
        seg(canvas, 735.0d, 894.0d, 755.0d, 874.0d, this.mouthP);
    }

    private void shape(Canvas canvas, Path path, Paint paint, Paint paint2, double d, double d2, double d3, double d4, double d5) {
        layer(canvas, d5);
        canvas.translate((float) d, (float) d2);
        canvas.rotate((float) d4);
        float f = (float) d3;
        canvas.scale(f, f);
        if (paint != null) {
            canvas.drawPath(path, paint);
        }
        canvas.drawPath(path, paint2);
        canvas.restore();
    }

    private void particle(Canvas canvas, Brain.Particle particle) {
        double d = particle.life / particle.max;
        double min = Math.min(1.0d, (1.0d - d) * 2.2d);
        double min2 = particle.size * ((Math.min(1.0d, 7.0d * d) * 0.7d) + 0.3d);
        int i = AnonymousClass1.$SwitchMap$com$mascota$perrito$Brain$PT[particle.t.ordinal()];
        if (i == 1) {
            shape(canvas, this.starG, this.star, this.starP, particle.x, particle.y, min2, particle.rot, min);
            return;
        }
        if (i == 2) {
            shape(canvas, this.tearG, this.tear, this.tearP, particle.x, particle.y, min2, 0.0d, min);
            return;
        }
        if (i == 3) {
            shape(canvas, this.zedG, null, this.zedW, particle.x, particle.y, min2, particle.rot, min);
            shape(canvas, this.zedG, null, this.zedP, particle.x, particle.y, min2, particle.rot, min);
            return;
        }
        boolean z = particle.t == Brain.PT.Dust;
        layer(canvas, 0.9d * min);
        double d2 = particle.size * 30.0d * (d + 0.5d);
        oval(canvas, particle.x, particle.y, d2, d2, z ? this.dust : this.steam);
        if (!z) {
            oval(canvas, particle.x, particle.y, d2, d2, this.steamP);
        }
        canvas.restore();
    }

    /* renamed from: com.mascota.perrito.Art$1, reason: invalid class name */
    static /* synthetic */ class AnonymousClass1 {
        static final /* synthetic */ int[] $SwitchMap$com$mascota$perrito$Brain$PT;

        static {
            int[] iArr = new int[Brain.PT.values().length];
            $SwitchMap$com$mascota$perrito$Brain$PT = iArr;
            try {
                iArr[Brain.PT.Star.ordinal()] = 1;
            } catch (NoSuchFieldError unused) {
            }
            try {
                $SwitchMap$com$mascota$perrito$Brain$PT[Brain.PT.Tear.ordinal()] = 2;
            } catch (NoSuchFieldError unused2) {
            }
            try {
                $SwitchMap$com$mascota$perrito$Brain$PT[Brain.PT.Zed.ordinal()] = 3;
            } catch (NoSuchFieldError unused3) {
            }
        }
    }
}
