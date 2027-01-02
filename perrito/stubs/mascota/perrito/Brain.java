package com.mascota.perrito;

import java.util.ArrayList;
import java.util.Random;

/* loaded from: classes.dex */
public class Brain {
    public static final double BASE = 0.34d;
    public static final int BLx = 29;
    public static final int BLy = 30;
    public static final int BRx = 31;
    public static final int BRy = 32;
    public static final int Blush = 20;
    public static final int Brow = 13;
    public static final int BrowA = 14;
    public static final int COUNT = 33;
    public static final int Dizzy = 23;
    public static final int EarL = 5;
    public static final int EarR = 6;
    public static final int FLx = 25;
    public static final int FLy = 26;
    public static final int FRx = 27;
    public static final int FRy = 28;
    public static final int Frown = 17;
    public static final int Growl = 18;
    public static final int HappyEye = 9;
    public static final int HeadRot = 4;
    public static final int HeadX = 2;
    public static final int HeadY = 3;
    public static final int Lean = 1;
    public static final int Lid = 7;
    public static final int LidTilt = 8;
    public static final int O = 16;
    public static final int PupS = 12;
    public static final int PupX = 10;
    public static final int PupY = 11;
    public static final int Smile = 15;
    public static final int Stretch = 24;
    public static final int Tail = 21;
    public static final int Tongue = 19;
    public static final int Vein = 22;
    public static final int Y = 0;
    double angV;
    public double angle;
    double curX;
    double curY;
    boolean dizzyNext;
    double earPos;
    double earVel;
    double emit;
    double fallAng;
    double fallAng1;
    double fallX;
    double fallY;
    public double feetX;
    public double feetY;
    boolean fromDrag;
    double gait;
    double hx;
    double hy;
    public double idle;
    double lastCurX;
    double lastCurY;
    double lastTurn;
    double lastVelX;
    double lastVelY;
    double lastY;
    public double left;
    double lookX;
    double lookY;
    public final double[] p;
    double petting;
    public double pos;
    public boolean quiet;
    final Random r;
    boolean raged;
    double shake;
    double speed;
    public double squash;
    public double squashV;
    public double t;
    double tilt;
    double tiltAt;
    public double time;
    public double top;
    boolean touching;
    double velX;
    double velY;
    double walkLeft;
    public double yaw;
    public double scale = 0.35d;
    public double right = 1080.0d;
    public double bottom = 2200.0d;
    public S state = S.Peek;
    public double dur = 2.0d;
    public double sink = 1.0d;
    final double[] tgt = new double[33];
    public final ArrayList<Particle> parts = new ArrayList<>();
    public double idleLimit = 300.0d;
    double dir = 1.0d;
    double blinkAt = 2.0d;
    double blink = 9.0d;
    double runSpeed = 105.0d;

    public enum PT {
        Zed,
        Tear,
        Steam,
        Star,
        Dust
    }

    public static class Particle {
        public double g;
        public double life;
        public double max;
        public double rot;
        public double size;
        public PT t;
        public double vx;
        public double vy;
        public double x;
        public double y;
    }

    public enum S {
        Idle,
        Walk,
        Happy,
        Sad,
        Angry,
        Spin,
        Pet,
        Sleep,
        Hide,
        Peek,
        Appear,
        Drag,
        Fall,
        Land,
        Dizzy
    }

    static double clamp(double d, double d2, double d3) {
        return d < d2 ? d2 : d > d3 ? d3 : d;
    }

    static double wrap(double d) {
        double d2 = d % 360.0d;
        if (d2 > 180.0d) {
            d2 -= 360.0d;
        }
        return d2 < -180.0d ? d2 + 360.0d : d2;
    }

    public Brain(Random random) {
        double[] dArr = new double[33];
        this.p = dArr;
        this.r = random;
        dArr[12] = 1.0d;
    }

    double rnd(double d, double d2) {
        return d + (this.r.nextDouble() * (d2 - d));
    }

    static double smooth(double d) {
        double clamp = clamp(d, 0.0d, 1.0d);
        return clamp * clamp * (3.0d - (clamp * 2.0d));
    }

    static double upX(double d) {
        return Math.sin(Math.toRadians(d));
    }

    static double upY(double d) {
        return -Math.cos(Math.toRadians(d));
    }

    double unit() {
        return this.scale / 0.132d;
    }

    double rad() {
        return Math.min(this.scale * 560.0d, (Math.min(this.right - this.left, this.bottom - this.top) / 2.0d) - 1.0d);
    }

    public double perimeter() {
        return (((((this.right - this.left) + this.bottom) - this.top) * 2.0d) - (rad() * 8.0d)) + (rad() * 6.283185307179586d);
    }

    public double[] pathAt(double d) {
        double rad = rad();
        double d2 = 2.0d * rad;
        double d3 = (this.right - this.left) - d2;
        double d4 = (this.bottom - this.top) - d2;
        double d5 = 1.5707963267948966d * rad;
        double perimeter = perimeter();
        double d6 = d % perimeter;
        if (d6 < 0.0d) {
            d6 += perimeter;
        }
        if (d6 < d3) {
            return new double[]{this.left + rad + d6, this.bottom, 0.0d};
        }
        double d7 = d6 - d3;
        if (d7 < d5) {
            return arc(this.right - rad, this.bottom - rad, rad, 0.0d, d7 / d5);
        }
        double d8 = d7 - d5;
        if (d8 < d4) {
            return new double[]{this.right, (this.bottom - rad) - d8, -90.0d};
        }
        double d9 = d8 - d4;
        if (d9 < d5) {
            return arc(this.right - rad, this.top + rad, rad, -90.0d, d9 / d5);
        }
        double d10 = d9 - d5;
        if (d10 < d3) {
            return new double[]{(this.right - rad) - d10, this.top, -180.0d};
        }
        double d11 = d10 - d3;
        if (d11 < d5) {
            return arc(this.left + rad, this.top + rad, rad, -180.0d, d11 / d5);
        }
        double d12 = d11 - d5;
        if (d12 < d4) {
            return new double[]{this.left, this.top + rad + d12, -270.0d};
        }
        return arc(this.left + rad, this.bottom - rad, rad, -270.0d, (d12 - d4) / d5);
    }

    static double[] arc(double d, double d2, double d3, double d4, double d5) {
        double d6 = d4 - (d5 * 90.0d);
        return new double[]{d - (upX(d6) * d3), d2 - (upY(d6) * d3), d6};
    }

    void randomPos() {
        double rad = rad();
        double d = 2.0d * rad;
        double d2 = (this.right - this.left) - d;
        double d3 = (this.bottom - this.top) - d;
        double d4 = rad * 1.5707963267948966d;
        double[] dArr = {d2, d4, d3, d4, d2, d4, d3, d4};
        int nextInt = this.r.nextInt(8);
        double d5 = 0.0d;
        for (int i = 0; i < nextInt; i++) {
            d5 += dArr[i];
        }
        this.pos = d5 + (dArr[nextInt] * (nextInt % 2 == 1 ? 0.5d : this.r.nextDouble()));
    }

    double nearest(double d, double d2) {
        double perimeter = perimeter();
        double d3 = 1.0E18d;
        double d4 = 0.0d;
        for (int i = 0; i < 600; i++) {
            double d5 = (i * perimeter) / 600.0d;
            double[] pathAt = pathAt(d5);
            double d6 = pathAt[0];
            double d7 = (d6 - d) * (d6 - d);
            double d8 = pathAt[1];
            double d9 = d7 + ((d8 - d2) * (d8 - d2));
            if (d9 < d3) {
                d4 = d5;
                d3 = d9;
            }
        }
        return d4;
    }

    void place() {
        double[] pathAt = pathAt(this.pos);
        this.feetX = pathAt[0];
        this.feetY = pathAt[1];
        this.angle = pathAt[2];
    }

    public double depthFor(double d) {
        double sin = Math.sin((this.angle * 3.141592653589793d) / 90.0d);
        return (1400.0d * d) + ((Math.max(0.0d, d - 0.34d) / 0.6599999999999999d) * 280.0d * sin * sin);
    }

    public double depth() {
        return depthFor(this.sink);
    }

    public double paws() {
        double sin = Math.sin((this.angle * 3.141592653589793d) / 90.0d);
        if (this.state == S.Spin) {
            return clamp(1.0d - (this.t * 8.0d), 0.0d, 1.0d) + clamp((this.t - 1.4d) * 5.0d, 0.0d, 1.0d);
        }
        if (this.state == S.Drag || this.state == S.Fall) {
            return 0.0d;
        }
        return clamp((0.9d - this.sink) / 0.25d, 0.0d, 1.0d) * (1.0d - (sin * sin)) * (this.state == S.Land ? clamp(this.t * 6.0d, 0.0d, 1.0d) : 1.0d);
    }

    public void area(double d, double d2, double d3, double d4, double d5) {
        double perimeter = this.pos / perimeter();
        this.left = d;
        this.top = d2;
        this.right = d3;
        this.bottom = d4;
        this.scale = d5;
        this.pos = perimeter * perimeter();
        if (this.state == S.Drag || this.state == S.Fall) {
            return;
        }
        place();
    }

    public void start() {
        randomPos();
        place();
        go(S.Peek);
    }

    public void go(S s) {
        this.state = s;
        this.t = 0.0d;
        this.emit = 0.0d;
        if (s != S.Spin) {
            this.yaw = 0.0d;
        }
        switch (AnonymousClass1.$SwitchMap$com$mascota$perrito$Brain$S[s.ordinal()]) {
            case Lean /* 1 */:
                this.dur = rnd(1.5d, 4.0d);
                break;
            case HeadX /* 2 */:
                this.dir = (this.r.nextInt(2) * 2) - 1;
                this.dur = 99.0d;
                this.walkLeft = rnd(250.0d, 1100.0d) * unit();
                this.runSpeed = this.r.nextDouble() >= 0.3d ? 105.0d : 250.0d;
                break;
            case HeadY /* 3 */:
                this.dur = 2.8d;
                break;
            case HeadRot /* 4 */:
                this.dur = 4.5d;
                break;
            case EarL /* 5 */:
                this.dur = 3.4d;
                break;
            case EarR /* 6 */:
                this.dur = 1.7d;
                break;
            case Lid /* 7 */:
                this.dur = 1.3d;
                break;
            case LidTilt /* 8 */:
                this.dur = rnd(9.0d, 18.0d);
                break;
            case HappyEye /* 9 */:
                this.dur = 0.6d;
                break;
            case PupX /* 10 */:
                this.dur = rnd(1.8d, 3.0d);
                this.sink = 1.0d;
                break;
            case PupY /* 11 */:
                this.dur = 0.55d;
                break;
            case PupS /* 12 */:
                this.dur = 0.45d;
                break;
            case Brow /* 13 */:
                this.dur = 3.0d;
                break;
            default:
                this.dur = 99.0d;
                break;
        }
    }

    /* renamed from: com.mascota.perrito.Brain$1, reason: invalid class name */
    static /* synthetic */ class AnonymousClass1 {
        static final /* synthetic */ int[] $SwitchMap$com$mascota$perrito$Brain$S;

        static {
            int[] iArr = new int[S.values().length];
            $SwitchMap$com$mascota$perrito$Brain$S = iArr;
            try {
                iArr[S.Idle.ordinal()] = 1;
            } catch (NoSuchFieldError unused) {
            }
            try {
                $SwitchMap$com$mascota$perrito$Brain$S[S.Walk.ordinal()] = 2;
            } catch (NoSuchFieldError unused2) {
            }
            try {
                $SwitchMap$com$mascota$perrito$Brain$S[S.Happy.ordinal()] = 3;
            } catch (NoSuchFieldError unused3) {
            }
            try {
                $SwitchMap$com$mascota$perrito$Brain$S[S.Sad.ordinal()] = 4;
            } catch (NoSuchFieldError unused4) {
            }
            try {
                $SwitchMap$com$mascota$perrito$Brain$S[S.Angry.ordinal()] = 5;
            } catch (NoSuchFieldError unused5) {
            }
            try {
                $SwitchMap$com$mascota$perrito$Brain$S[S.Spin.ordinal()] = 6;
            } catch (NoSuchFieldError unused6) {
            }
            try {
                $SwitchMap$com$mascota$perrito$Brain$S[S.Pet.ordinal()] = 7;
            } catch (NoSuchFieldError unused7) {
            }
            try {
                $SwitchMap$com$mascota$perrito$Brain$S[S.Sleep.ordinal()] = 8;
            } catch (NoSuchFieldError unused8) {
            }
            try {
                $SwitchMap$com$mascota$perrito$Brain$S[S.Hide.ordinal()] = 9;
            } catch (NoSuchFieldError unused9) {
            }
            try {
                $SwitchMap$com$mascota$perrito$Brain$S[S.Peek.ordinal()] = 10;
            } catch (NoSuchFieldError unused10) {
            }
            try {
                $SwitchMap$com$mascota$perrito$Brain$S[S.Appear.ordinal()] = 11;
            } catch (NoSuchFieldError unused11) {
            }
            try {
                $SwitchMap$com$mascota$perrito$Brain$S[S.Land.ordinal()] = 12;
            } catch (NoSuchFieldError unused12) {
            }
            try {
                $SwitchMap$com$mascota$perrito$Brain$S[S.Dizzy.ordinal()] = 13;
            } catch (NoSuchFieldError unused13) {
            }
            try {
                $SwitchMap$com$mascota$perrito$Brain$S[S.Drag.ordinal()] = 14;
            } catch (NoSuchFieldError unused14) {
            }
            try {
                $SwitchMap$com$mascota$perrito$Brain$S[S.Fall.ordinal()] = 15;
            } catch (NoSuchFieldError unused15) {
            }
        }
    }

    void next() {
        S s;
        int i = AnonymousClass1.$SwitchMap$com$mascota$perrito$Brain$S[this.state.ordinal()];
        double d = 0.0d;
        int i2 = 0;
        if (i != 1) {
            switch (i) {
                case HappyEye /* 9 */:
                    if (this.quiet) {
                        this.t = 0.0d;
                        this.sink = 1.0d;
                        break;
                    } else {
                        randomPos();
                        place();
                        go(S.Peek);
                        break;
                    }
                case PupX /* 10 */:
                    go(S.Appear);
                    break;
                case PupY /* 11 */:
                    go(this.r.nextDouble() < 0.35d ? S.Happy : S.Idle);
                    break;
                case PupS /* 12 */:
                    if (this.dizzyNext) {
                        this.dizzyNext = false;
                        s = S.Dizzy;
                    } else {
                        s = (!this.fromDrag || this.r.nextDouble() >= 0.5d) ? S.Idle : S.Happy;
                    }
                    go(s);
                    this.fromDrag = false;
                    break;
                default:
                    go(S.Idle);
                    this.dur = rnd(0.8d, 2.0d);
                    break;
            }
            return;
        }
        S[] sArr = {S.Walk, S.Hide, S.Happy, S.Spin, S.Sad, S.Angry, S.Sleep};
        double[] dArr = {4.2d, 3.4d, 1.1d, 0.9d, 0.6d, 0.4d, 0.6d};
        for (int i3 = 0; i3 < 7; i3++) {
            d += dArr[i3];
        }
        double nextDouble = this.r.nextDouble() * d;
        while (i2 < 6) {
            double d2 = dArr[i2];
            if (nextDouble < d2) {
                break;
            }
            nextDouble -= d2;
            i2++;
        }
        go(sArr[i2]);
    }

    public void show() {
        if (this.quiet) {
            this.quiet = false;
            randomPos();
            place();
            go(S.Peek);
            this.dur = 1.2d;
        }
    }

    /** Desaparece de inmediato, sin animación. */
    public void vanish() {
        this.quiet = true;
        this.parts.clear();
        go(S.Hide);
        this.sink = 1.0d;
    }

    public void hide() {
        this.quiet = true;
    }

    public void act(S s) {
        if (this.quiet) {
            show();
        } else {
            if (this.state == S.Drag || this.state == S.Fall) {
                return;
            }
            go(s);
        }
    }

    public void touchStart(double d, double d2) {
        this.touching = true;
        this.lastCurX = d;
        this.curX = d;
        this.lastCurY = d2;
        this.curY = d2;
        this.lastVelY = 0.0d;
        this.lastVelX = 0.0d;
        this.velY = 0.0d;
        this.velX = 0.0d;
    }

    public void touchMove(double d, double d2) {
        double hypot = Math.hypot(d - this.curX, d2 - this.curY) / unit();
        this.curX = d;
        this.curY = d2;
        if (this.state == S.Drag || this.state == S.Fall) {
            return;
        }
        this.petting = Math.min(190.0d, this.petting + Math.min(hypot, 40.0d));
    }

    public void touchEnd() {
        this.touching = false;
    }

    public void grab() {
        if (this.quiet) {
            return;
        }
        double depth = depth() * this.scale;
        double upX = (this.curX - this.feetX) + (upX(this.angle) * depth);
        double upY = (this.curY - this.feetY) + (upY(this.angle) * depth);
        double radians = Math.toRadians(-this.angle);
        this.hx = ((Math.cos(radians) * upX) - (Math.sin(radians) * upY)) / this.scale;
        this.hy = ((upX * Math.sin(radians)) + (upY * Math.cos(radians))) / this.scale;
        this.lastCurX = this.curX;
        this.lastCurY = this.curY;
        this.lastVelY = 0.0d;
        this.lastVelX = 0.0d;
        this.velY = 0.0d;
        this.velX = 0.0d;
        this.angV = 0.0d;
        this.shake = 0.0d;
        this.feetX -= upX(this.angle) * depth;
        this.feetY -= upY(this.angle) * depth;
        this.angle = wrap(this.angle);
        this.sink = 0.0d;
        this.petting = 0.0d;
        go(S.Drag);
        this.squashV -= 1.5d;
    }

    public void drop() {
        if (this.state != S.Drag) {
            return;
        }
        this.dizzyNext = this.shake > 9.0d;
        this.fromDrag = true;
        double d = this.velX * 0.16d;
        double d2 = this.velY * 0.16d;
        double hypot = Math.hypot(d, d2);
        double unit = unit() * 500.0d;
        if (hypot > unit) {
            double d3 = unit / hypot;
            d *= d3;
            d2 *= d3;
        }
        double nearest = nearest(this.feetX + (upX(this.angle) * 600.0d * this.scale) + d, this.feetY + (upY(this.angle) * 600.0d * this.scale) + d2);
        this.pos = nearest;
        double[] pathAt = pathAt(nearest);
        double hypot2 = Math.hypot(pathAt[0] - this.feetX, pathAt[1] - this.feetY) / unit();
        this.fallX = this.feetX;
        this.fallY = this.feetY;
        double d4 = this.angle;
        this.fallAng = d4;
        this.fallAng1 = d4 + wrap(pathAt[2] - d4);
        go(S.Fall);
        this.dur = clamp(Math.sqrt((hypot2 * 2.0d) / 2600.0d), 0.2d, 0.85d);
        this.sink = 0.0d;
    }

    public void click() {
        if (this.quiet || this.state == S.Fall || this.state == S.Hide) {
            return;
        }
        if (this.state != S.Happy || this.t > 1.5d) {
            go(S.Happy);
        }
    }

    void emit(PT pt, double d, double d2, double d3, double d4, double d5, double d6, double d7) {
        if (this.parts.size() > 30) {
            return;
        }
        Particle particle = new Particle();
        particle.t = pt;
        particle.x = d;
        particle.y = d2;
        particle.vx = d3;
        particle.vy = d4;
        particle.max = d5;
        particle.size = ((pt == PT.Dust || pt == PT.Tear) ? 1.25d : 1.7d) * d6;
        particle.g = d7;
        particle.rot = rnd(-18.0d, 18.0d);
        this.parts.add(particle);
    }

    boolean every(double d, double d2) {
        double d3 = this.emit + d;
        this.emit = d3;
        if (d3 < d2) {
            return false;
        }
        this.emit = d3 - d2;
        return true;
    }

    /* JADX WARN: Can't fix incorrect switch cases order, some code will duplicate */
    public void update(double d) {
        double d2;
        double d3;
        Brain brain;
        int i;
        double d4;
        double d5;
        double d6;
        double d7;
        this.time += d;
        this.t += d;
        if (this.quiet && this.state != S.Hide && this.state != S.Drag && this.state != S.Fall) {
            go(S.Hide);
        }
        if (!this.quiet && (this.state == S.Idle || this.state == S.Walk || this.state == S.Happy || this.state == S.Sad || this.state == S.Sleep || this.state == S.Angry || this.state == S.Spin)) {
            if (this.idle >= this.idleLimit) {
                this.raged = true;
                if (this.state != S.Angry) {
                    go(S.Angry);
                }
                this.dur = this.t + 1.0d;
            } else if (this.raged) {
                this.raged = false;
                go(S.Happy);
            }
        }
        if (this.state != S.Hide && this.state != S.Peek && this.state != S.Appear && this.state != S.Drag && this.state != S.Fall) {
            double d8 = this.sink;
            this.sink = d8 + ((0.34d - d8) * (1.0d - Math.exp((-12.0d) * d)));
        }
        double d9 = this.velX;
        double d10 = d * (-14.0d);
        this.velX = d9 + ((((this.curX - this.lastCurX) / d) - d9) * (1.0d - Math.exp(d10)));
        double d11 = this.velY;
        this.velY = d11 + ((((this.curY - this.lastCurY) / d) - d11) * (1.0d - Math.exp(d10)));
        this.lastCurX = this.curX;
        this.lastCurY = this.curY;
        double max = Math.max(0.0d, this.petting - (70.0d * d));
        this.petting = max;
        if (max > 95.0d && this.state != S.Pet && this.state != S.Drag && this.state != S.Fall && this.state != S.Hide && this.state != S.Peek && this.state != S.Appear && this.state != S.Spin && (this.state != S.Angry || this.t >= 1.2d)) {
            go(S.Pet);
        }
        for (int i2 = 0; i2 < 33; i2++) {
            this.tgt[i2] = 0.0d;
        }
        this.tgt[12] = 1.0d;
        double sin = Math.sin(this.time * 2.4d);
        double[] dArr = this.tgt;
        dArr[24] = 0.008d * sin;
        dArr[3] = sin * 5.0d;
        dArr[21] = Math.sin(this.time * 3.2d) * 7.0d;
        if (this.touching) {
            double depth = depth() * this.scale;
            double upX = (this.curX - this.feetX) + (upX(this.angle) * depth);
            double upY = (this.curY - this.feetY) + (upY(this.angle) * depth);
            double radians = Math.toRadians(-this.angle);
            double cos = ((Math.cos(radians) * upX) - (Math.sin(radians) * upY)) / this.scale;
            double sin2 = (((upX * Math.sin(radians)) + (upY * Math.cos(radians))) / this.scale) + 920.0d;
            double hypot = Math.hypot(cos, sin2);
            if (hypot > 1.0d) {
                double min = Math.min(1.0d, hypot / 600.0d);
                this.lookX = (cos / hypot) * min;
                this.lookY = (sin2 / hypot) * min;
            }
            d2 = cos;
        } else {
            if (this.time > this.tiltAt) {
                this.lookX = rnd(-1.0d, 1.0d);
                this.lookY = rnd(-0.6d, 0.5d);
            }
            d2 = 0.0d;
        }
        double[] dArr2 = this.tgt;
        dArr2[10] = this.lookX;
        dArr2[11] = this.lookY;
        switch (AnonymousClass1.$SwitchMap$com$mascota$perrito$Brain$S[this.state.ordinal()]) {
            case Lean /* 1 */:
                d3 = 1.0d;
                brain = this;
                i = 0;
                double d12 = brain.time;
                if (d12 > brain.tiltAt) {
                    brain.tiltAt = d12 + brain.rnd(1.2d, 3.5d);
                    brain.tilt = brain.r.nextDouble() < 0.5d ? 0.0d : brain.rnd(-9.0d, 9.0d);
                    if (brain.r.nextDouble() < 0.4d) {
                        brain.earVel += brain.rnd(-260.0d, 260.0d);
                    }
                }
                double[] dArr3 = brain.tgt;
                dArr3[4] = brain.tilt;
                dArr3[2] = brain.lookX * 14.0d;
                dArr3[3] = dArr3[3] + (brain.lookY * 8.0d);
                d4 = 9.0d;
                break;
            case HeadX /* 2 */:
                d3 = 1.0d;
                i = 0;
                walk(d);
                brain = this;
                d4 = 15.0d;
                break;
            case HeadY /* 3 */:
                d3 = 1.0d;
                i = 0;
                double abs = Math.abs(Math.sin(this.t * 7.2d));
                double[] dArr4 = this.tgt;
                dArr4[0] = 105.0d * abs;
                dArr4[24] = dArr4[24] + ((abs - 0.35d) * 0.1d);
                dArr4[4] = Math.sin(this.t * 7.2d) * 8.0d;
                double[] dArr5 = this.tgt;
                dArr5[15] = 1.0d;
                dArr5[19] = (Math.sin(this.t * 14.0d) * 0.5d) + 0.5d;
                double[] dArr6 = this.tgt;
                double d13 = this.t;
                dArr6[9] = d13 % 1.9d > 0.9d ? 1.0d : 0.0d;
                dArr6[20] = 0.9d;
                dArr6[21] = (Math.sin(d13 * 21.0d) * 42.0d) - 8.0d;
                double[] dArr7 = this.tgt;
                dArr7[6] = 10.0d;
                dArr7[5] = 10.0d;
                double d14 = 12.0d * abs;
                dArr7[28] = d14;
                dArr7[26] = d14;
                dArr7[29] = (-abs) * 14.0d;
                dArr7[31] = abs * 14.0d;
                if (every(d, 0.42d)) {
                    emit(PT.Star, rnd(-430.0d, 430.0d), rnd(-1250.0d, -900.0d), rnd(-60.0d, 60.0d), -150.0d, 0.9d, rnd(0.7d, 1.1d), 0.0d);
                }
                d4 = 26.0d;
                brain = this;
                break;
            case HeadRot /* 4 */:
                d3 = 1.0d;
                i = 0;
                double pow = Math.pow(Math.max(0.0d, Math.sin(this.t * 5.0d)), 3.0d);
                double[] dArr8 = this.tgt;
                dArr8[3] = 34.0d - (14.0d * pow);
                dArr8[4] = (Math.sin(this.t * 1.3d) * 3.0d) - 6.0d;
                double[] dArr9 = this.tgt;
                dArr9[6] = -24.0d;
                dArr9[5] = -24.0d;
                dArr9[7] = 0.24d;
                dArr9[8] = -0.75d;
                dArr9[13] = 1.0d;
                dArr9[14] = -0.85d;
                dArr9[17] = 1.0d;
                dArr9[10] = dArr9[10] * 0.3d;
                dArr9[11] = 0.75d;
                dArr9[21] = 62.0d;
                dArr9[24] = (pow * 0.02d) - 0.05d;
                if (this.t > 0.5d && every(d, 0.34d)) {
                    int nextInt = this.r.nextInt(2);
                    emit(PT.Tear, nextInt == 0 ? -250.0d : 265.0d, -825.0d, nextInt == 0 ? -75.0d : 75.0d, -40.0d, 0.95d, 0.95d, 1100.0d);
                }
                d4 = 8.0d;
                brain = this;
                break;
            case EarL /* 5 */:
                d3 = 1.0d;
                i = 0;
                double max2 = Math.max(0.0d, Math.sin(this.t * 13.0d));
                double[] dArr10 = this.tgt;
                dArr10[3] = 16.0d;
                dArr10[2] = Math.sin(this.t * 62.0d) * 9.0d;
                this.tgt[1] = Math.sin(this.t * 13.0d) * 1.6d;
                double[] dArr11 = this.tgt;
                dArr11[6] = -15.0d;
                dArr11[5] = -15.0d;
                dArr11[7] = 0.3d;
                dArr11[8] = 1.0d;
                dArr11[13] = 1.0d;
                dArr11[14] = 1.1d;
                dArr11[18] = 1.0d;
                dArr11[22] = 1.0d;
                dArr11[12] = 0.8d;
                dArr11[26] = (-max2) * 46.0d;
                dArr11[21] = (Math.sin(this.t * 9.0d) * 6.0d) - 25.0d;
                this.tgt[20] = 0.7d;
                if (every(d, 0.16d)) {
                    int side = (this.r.nextInt(2) * 2) - 1;
                    emit(PT.Steam, side * 390, -1180.0d, rnd(150.0d, 260.0d) * side, rnd(-240.0d, -120.0d), 0.7d, rnd(0.9d, 1.4d), 0.0d);
                }
                d4 = 24.0d;
                brain = this;
                break;
            case EarR /* 6 */:
                d3 = 1.0d;
                i = 0;
                double clamp = clamp((this.t - 0.18d) / 1.15d, 0.0d, 1.0d);
                if (clamp < 0.5d) {
                    d5 = 2.0d * clamp * clamp;
                } else {
                    double d15 = 1.0d - clamp;
                    d5 = 1.0d - ((2.0d * d15) * d15);
                }
                this.yaw = d5 * 720.0d;
                double d16 = clamp * 3.141592653589793d;
                this.tgt[0] = Math.sin(d16) * 130.0d;
                this.tgt[24] = this.t < 0.18d ? -0.13d : 0.05d * Math.sin(d16);
                double[] dArr12 = this.tgt;
                dArr12[15] = this.t > 0.15d ? 1.0d : 0.0d;
                dArr12[19] = 1.0d;
                double sin3 = Math.sin(d16) * 20.0d;
                dArr12[6] = sin3;
                dArr12[5] = sin3;
                this.tgt[21] = Math.sin(this.t * 20.0d) * 25.0d;
                double[] dArr13 = this.tgt;
                dArr13[20] = 0.6d;
                dArr13[9] = this.t > 1.2d ? 1.0d : 0.0d;
                d4 = 22.0d;
                brain = this;
                break;
            case Lid /* 7 */:
                d3 = 1.0d;
                i = 0;
                if (this.petting > 25.0d) {
                    this.t = Math.min(this.t, 0.4d);
                }
                double d17 = this.time * 6.0d;
                double clamp2 = clamp(d2 / 480.0d, -1.0d, 1.0d);
                double[] dArr14 = this.tgt;
                dArr14[2] = 34.0d * clamp2;
                dArr14[4] = (clamp2 * 10.0d) + (Math.sin(d17) * 3.5d);
                this.tgt[3] = (Math.sin(2.0d * d17) * 6.0d) + 12.0d;
                double[] dArr15 = this.tgt;
                dArr15[9] = 1.0d;
                dArr15[15] = 0.72d;
                dArr15[19] = 0.6d;
                dArr15[20] = 1.0d;
                dArr15[5] = (Math.sin(d17) * 5.0d) - 14.0d;
                this.tgt[6] = (-14.0d) - (Math.sin(d17) * 5.0d);
                this.tgt[21] = Math.sin(this.time * 24.0d) * 46.0d;
                this.tgt[24] = (Math.sin(2.0d * d17) * 0.018d) - 0.035d;
                d4 = 13.0d;
                brain = this;
                break;
            case LidTilt /* 8 */:
                double sin4 = Math.sin(this.t * 1.7d);
                double[] dArr16 = this.tgt;
                dArr16[7] = 1.0d;
                dArr16[3] = (sin4 * 9.0d) + 42.0d;
                dArr16[4] = (1.5d * sin4) + 9.0d;
                dArr16[6] = -18.0d;
                dArr16[5] = -18.0d;
                dArr16[24] = (sin4 * 0.022d) - 0.07d;
                dArr16[21] = 50.0d;
                double d18 = this.t;
                if (d18 > this.dur - 0.7d) {
                    dArr16[7] = 0.3d;
                    dArr16[16] = 0.9d;
                    dArr16[3] = -10.0d;
                    dArr16[4] = 0.0d;
                }
                if (d18 <= 1.0d || !every(d, 1.1d)) {
                    d3 = 1.0d;
                    i = 0;
                } else {
                    d3 = 1.0d;
                    i = 0;
                    emit(PT.Zed, 330.0d, -1180.0d, 75.0d, -130.0d, 2.0d, rnd(0.8d, 1.3d), 0.0d);
                }
                d4 = 5.0d;
                brain = this;
                break;
            case HappyEye /* 9 */:
                double clamp3 = clamp((this.t - 0.16d) / 0.38d, 0.0d, 1.0d);
                this.tgt[24] = this.t < 0.16d ? 0.06d : -0.08d;
                this.sink = Math.max(this.sink, clamp3 * clamp3);
                double[] dArr17 = this.tgt;
                dArr17[6] = 24.0d;
                dArr17[5] = 24.0d;
                dArr17[11] = -0.4d;
                d3 = 1.0d;
                brain = this;
                i = 0;
                d4 = 15.0d;
                break;
            case PupX /* 10 */:
                this.sink = (1.0d - (smooth(this.t / 0.55d) * 0.47d)) + (smooth(((this.t - this.dur) + 0.22d) / 0.22d) * 0.1d);
                double sin5 = Math.sin(this.t * 2.6d);
                double[] dArr18 = this.tgt;
                dArr18[10] = sin5;
                dArr18[11] = -0.1d;
                double d19 = 7.0d * sin5;
                dArr18[4] = d19;
                dArr18[2] = sin5 * 22.0d;
                dArr18[5] = d19 + 6.0d;
                dArr18[6] = 6.0d - d19;
                d3 = 1.0d;
                brain = this;
                i = 0;
                d4 = 15.0d;
                break;
            case PupY /* 11 */:
                double clamp4 = clamp(this.t / 0.42d, 0.0d, 1.0d);
                double d20 = clamp4 - 1.0d;
                this.sink = ((1.0d - (((((2.2d * d20) * d20) * d20) + 1.0d) + ((1.2d * d20) * d20))) * 0.29d) + 0.34d;
                double[] dArr19 = this.tgt;
                dArr19[24] = (1.0d - clamp4) * 0.1d;
                dArr19[15] = 1.0d;
                dArr19[6] = -12.0d;
                dArr19[5] = -12.0d;
                double d21 = this.t;
                if (d21 - d < 0.3d && d21 >= 0.3d) {
                    this.squashV += 1.8d;
                }
                d3 = 1.0d;
                brain = this;
                i = 0;
                d4 = 15.0d;
                break;
            case PupS /* 12 */:
                double[] dArr20 = this.tgt;
                dArr20[7] = this.t < 0.2d ? 0.8d : 0.0d;
                dArr20[6] = -14.0d;
                dArr20[5] = -14.0d;
                d6 = 24.0d;
                d4 = d6;
                d3 = 1.0d;
                brain = this;
                i = 0;
                break;
            case Brow /* 13 */:
                double[] dArr21 = this.tgt;
                double d22 = this.t;
                dArr21[23] = d22 < this.dur - 0.35d ? 1.0d : 0.0d;
                dArr21[4] = Math.sin(d22 * 4.0d) * 13.0d;
                this.tgt[2] = Math.cos(this.t * 4.0d) * 26.0d;
                this.tgt[1] = Math.sin((this.t * 4.0d) + 1.0d) * 5.0d;
                double[] dArr22 = this.tgt;
                dArr22[15] = 0.6d;
                dArr22[19] = 1.0d;
                dArr22[6] = -10.0d;
                dArr22[5] = -10.0d;
                dArr22[21] = 30.0d;
                d3 = 1.0d;
                brain = this;
                i = 0;
                d4 = 15.0d;
                break;
            case BrowA /* 14 */:
                dragging(d);
                d6 = 18.0d;
                d4 = d6;
                d3 = 1.0d;
                brain = this;
                i = 0;
                break;
            case Smile /* 15 */:
                double clamp5 = clamp(this.t / this.dur, 0.0d, 1.0d);
                double d23 = clamp5 * clamp5;
                double[] pathAt = pathAt(this.pos);
                double d24 = this.fallX;
                this.feetX = d24 + ((pathAt[0] - d24) * d23);
                double d25 = this.fallY;
                this.feetY = d25 + ((pathAt[1] - d25) * d23);
                double d26 = this.fallAng;
                this.angle = d26 + ((this.fallAng1 - d26) * smooth(1.25d * clamp5));
                this.sink = smooth((clamp5 - 0.55d) / 0.45d) * 0.34d;
                double[] dArr23 = this.tgt;
                dArr23[12] = 0.6d;
                dArr23[16] = 1.0d;
                dArr23[24] = 0.11d;
                dArr23[6] = 30.0d;
                dArr23[5] = 30.0d;
                dArr23[25] = -40.0d;
                dArr23[27] = 40.0d;
                dArr23[29] = -45.0d;
                dArr23[31] = 45.0d;
                double sin6 = Math.sin(this.time * 30.0d) * 14.0d;
                dArr23[28] = sin6;
                dArr23[26] = sin6;
                double[] dArr24 = this.tgt;
                double d27 = (-Math.sin(this.time * 30.0d)) * 14.0d;
                dArr24[32] = d27;
                dArr24[30] = d27;
                this.tgt[21] = -35.0d;
                if (clamp5 >= 1.0d) {
                    place();
                    this.squashV += (Math.min(1.0d, this.dur) * 3.0d) + 2.4d;
                    puff();
                    go(S.Land);
                }
                d3 = 1.0d;
                brain = this;
                i = 0;
                d4 = 15.0d;
                break;
            default:
                d3 = 1.0d;
                brain = this;
                i = 0;
                d4 = 15.0d;
                break;
        }
        if (brain.state != S.Walk) {
            brain.speed *= Math.exp((-10.0d) * d);
        }
        brain.blink += d;
        double d28 = brain.time;
        if (d28 > brain.blinkAt) {
            d7 = 0.0d;
            brain.blink = 0.0d;
            brain.blinkAt = d28 + (brain.r.nextDouble() < 0.2d ? 0.28d : brain.rnd(1.8d, 5.0d));
        } else {
            d7 = 0.0d;
        }
        double d29 = brain.blink;
        double sin7 = d29 < 0.17d ? Math.sin((d29 / 0.17d) * 3.141592653589793d) : d7;
        double exp = d3 - Math.exp((-d4) * d);
        for (int i3 = i; i3 < 33; i3++) {
            double[] dArr25 = brain.p;
            double d30 = dArr25[i3];
            dArr25[i3] = d30 + ((brain.tgt[i3] - d30) * exp);
        }
        if (brain.state == S.Idle || brain.state == S.Walk || brain.state == S.Peek || brain.state == S.Sad) {
            double[] dArr26 = brain.p;
            dArr26[7] = Math.max(dArr26[7], sin7);
        }
        double d31 = brain.squashV;
        double d32 = brain.squash;
        double d33 = d31 + ((((-520.0d) * d32) - (17.0d * d31)) * d);
        brain.squashV = d33;
        double clamp6 = clamp(d32 + (d33 * d), -0.22d, 0.3d);
        brain.squash = clamp6;
        double[] dArr27 = brain.p;
        double d34 = (dArr27[i] + (dArr27[24] * 900.0d)) - (clamp6 * 900.0d);
        double d35 = (d34 - brain.lastY) / d;
        brain.lastY = d34;
        double clamp7 = clamp((-d35) * 0.02d, -26.0d, 26.0d);
        double d36 = brain.earVel;
        double d37 = brain.earPos;
        double d38 = d36 + ((((clamp7 - d37) * 260.0d) - (15.0d * d36)) * d);
        brain.earVel = d38;
        brain.earPos = clamp(d37 + (d38 * d), -30.0d, 30.0d);
        for (int size = brain.parts.size() - 1; size >= 0; size--) {
            Particle particle = brain.parts.get(size);
            particle.life += d;
            if (particle.life >= particle.max) {
                brain.parts.remove(size);
            } else {
                particle.vy += particle.g * d;
                particle.x += (particle.vx * d) + (particle.t == PT.Zed ? Math.sin(particle.life * 6.0d) * 50.0d * d : d7);
                particle.y += particle.vy * d;
                if (particle.t == PT.Star) {
                    particle.rot += 120.0d * d;
                }
            }
        }
        if (brain.state == S.Drag || brain.state == S.Fall || brain.t < brain.dur) {
            return;
        }
        next();
    }

    public void finalPose(double[] dArr) {
        System.arraycopy(this.p, 0, dArr, 0, 33);
        dArr[5] = clamp(dArr[5] + this.earPos, -36.0d, 36.0d);
        dArr[6] = clamp(dArr[6] + this.earPos, -36.0d, 36.0d);
    }

    void puff() {
        Brain brain = this;
        int i = 0;
        while (i < 6) {
            double d = ((i % 2) * 2) - 1;
            emit(PT.Dust, brain.rnd(180.0d, 330.0d) * d, (-500.0d) - brain.rnd(0.0d, 50.0d), d * brain.rnd(180.0d, 420.0d), -brain.rnd(20.0d, 120.0d), 0.5d, brain.rnd(0.8d, 1.5d), 0.0d);
            i++;
            brain = this;
        }
    }

    void walk(double d) {
        double d2;
        Brain brain;
        double d3 = this.walkLeft > unit() * 60.0d ? this.runSpeed : 45.0d;
        double d4 = this.speed;
        double exp = d4 + ((d3 - d4) * (1.0d - Math.exp((-5.0d) * d)));
        this.speed = exp;
        double unit = exp * unit() * d;
        this.walkLeft -= unit;
        this.pos += this.dir * unit;
        place();
        double d5 = this.gait + ((this.speed * d) / (this.runSpeed > 200.0d ? 17.0d : 11.5d));
        this.gait = d5;
        double sin = Math.sin(d5);
        double cos = Math.cos(this.gait);
        double d6 = this.runSpeed <= 200.0d ? 0.0d : 1.0d;
        double d7 = (18.0d * d6) + 40.0d;
        double d8 = (d6 * 16.0d) + 30.0d;
        double[] dArr = this.tgt;
        double d9 = (-Math.max(0.0d, sin)) * d7;
        dArr[32] = d9;
        dArr[26] = d9;
        double[] dArr2 = this.tgt;
        double d10 = (-Math.max(0.0d, -sin)) * d7;
        dArr2[30] = d10;
        dArr2[28] = d10;
        double[] dArr3 = this.tgt;
        double d11 = this.dir;
        double d12 = (-cos) * d8 * d11;
        dArr3[31] = d12;
        dArr3[25] = d12;
        double d13 = cos * d8 * d11;
        dArr3[29] = d13;
        dArr3[27] = d13;
        dArr3[0] = Math.abs(sin) * ((30.0d * d6) + 16.0d);
        double[] dArr4 = this.tgt;
        double d14 = this.dir;
        dArr4[1] = (((5.0d * d6) + 3.0d) * d14) + (2.4d * sin);
        dArr4[2] = 20.0d * d14;
        dArr4[4] = (3.0d * d14) - (sin * 4.0d);
        dArr4[10] = d14 * 0.9d;
        dArr4[11] = 0.1d;
        dArr4[21] = Math.sin(this.time * 13.0d) * 24.0d;
        double[] dArr5 = this.tgt;
        dArr5[15] = d6 <= 0.0d ? 0.55d : 0.9d;
        dArr5[19] = (Math.sin(this.time * 11.0d) * 0.5d) + 0.5d;
        double[] dArr6 = this.tgt;
        double d15 = d6 * 14.0d;
        dArr6[5] = d15;
        dArr6[6] = d15;
        if (d6 <= 0.0d || !every(d, 0.2d)) {
            d2 = 0.0d;
            brain = this;
        } else {
            PT pt = PT.Dust;
            double d16 = this.dir;
            brain = this;
            d2 = 0.0d;
            brain.emit(pt, (-d16) * 330.0d, -510.0d, 200.0d * (-d16), -60.0d, 0.45d, rnd(0.7d, 1.1d), 0.0d);
        }
        if (brain.walkLeft <= d2) {
            brain.t = brain.dur;
        }
    }

    void dragging(double d) {
        double exp = 1.0d - Math.exp((-9.0d) * d);
        double d2 = this.hx;
        this.hx = d2 + ((0.0d - d2) * exp);
        double d3 = this.hy;
        this.hy = d3 + (((-1235.0d) - d3) * exp);
        double d4 = this.velX;
        double d5 = (d4 - this.lastVelX) / d;
        this.lastVelX = d4;
        double radians = Math.toRadians(this.angle);
        double clamp = ((clamp(d5 / (unit() * 170.0d), -260.0d, 260.0d) * 0.55d) * Math.cos(radians)) - (Math.sin(radians) * 62.0d);
        double d6 = this.angV;
        double d7 = d6 + ((clamp - (5.2d * d6)) * d);
        this.angV = d7;
        double wrap = wrap(this.angle + (((d7 * d) * 180.0d) / 3.141592653589793d));
        this.angle = wrap;
        double radians2 = Math.toRadians(wrap);
        this.feetX = this.curX - (((this.hx * Math.cos(radians2)) - (this.hy * Math.sin(radians2))) * this.scale);
        this.feetY = this.curY - (((this.hx * Math.sin(radians2)) + (this.hy * Math.cos(radians2))) * this.scale);
        if (Math.abs(this.velX) > unit() * 500.0d && Math.signum(this.velX) != this.lastTurn) {
            this.lastTurn = Math.signum(this.velX);
            this.shake += 1.0d;
        }
        this.shake = Math.max(0.0d, this.shake - (1.3d * d));
        double clamp2 = clamp(this.angV * 13.0d, -80.0d, 80.0d);
        double sin = Math.sin(this.t * 15.0d);
        double unit = this.velY / unit();
        double unit2 = this.velX / unit();
        this.tgt[24] = clamp(Math.abs(unit) / 9000.0d, 0.0d, 0.07d) + 0.07d;
        double[] dArr = this.tgt;
        dArr[25] = clamp2 - 12.0d;
        dArr[27] = clamp2 + 12.0d;
        dArr[29] = clamp2 - 8.0d;
        dArr[31] = clamp2 + 8.0d;
        double d8 = 30.0d * sin;
        dArr[26] = d8 + 62.0d;
        dArr[28] = 62.0d - d8;
        double d9 = sin * 26.0d;
        dArr[30] = 74.0d - d9;
        dArr[32] = d9 + 74.0d;
        dArr[4] = clamp((-this.angV) * 2.5d, -12.0d, 12.0d);
        double[] dArr2 = this.tgt;
        dArr2[3] = -8.0d;
        dArr2[21] = (0.4d * clamp2) + 28.0d + (Math.sin(this.t * 9.0d) * 10.0d);
        boolean z = this.t < 0.9d || Math.hypot(unit2, unit) > 900.0d;
        double[] dArr3 = this.tgt;
        dArr3[12] = z ? 0.52d : 0.92d;
        dArr3[16] = z ? 1.0d : 0.0d;
        dArr3[15] = z ? 0.0d : 0.75d;
        dArr3[19] = (Math.sin(this.t * 10.0d) * 0.5d) + 0.5d;
        double[] dArr4 = this.tgt;
        dArr4[13] = z ? 1.0d : 0.0d;
        dArr4[14] = -0.5d;
        double d10 = (unit * 0.02d) + 18.0d;
        double d11 = clamp2 * 0.3d;
        dArr4[5] = clamp(d10 + d11, -28.0d, 32.0d);
        this.tgt[6] = clamp(d10 - d11, -28.0d, 32.0d);
        this.tgt[10] = clamp(unit2 / 900.0d, -1.0d, 1.0d);
        double[] dArr5 = this.tgt;
        dArr5[11] = z ? 0.0d : -0.5d;
        if (this.shake > 9.0d) {
            dArr5[23] = 1.0d;
        }
    }
}
