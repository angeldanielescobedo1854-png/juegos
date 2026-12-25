"""Native 3840x2160 finishing: fog, bloom, grade, CRT mosaic, glitches, lightning, typography, grain."""
import sys, os, cv2, math, numpy as np, argparse
from multiprocessing import Pool
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
from view import load
cv2.setNumThreads(1)
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 24
W, H = 3840, 2160
OR, RD, YE, WH = [np.array(c, np.float32) for c in ((1., .36, .03), (.93, .09, .04), (1., .74, .10), (1., .97, .93))]
def sm(a, b, x): t = min(1., max(0., (x - a) / (b - a))); return t * t * (3 - 2 * t)
def eo(t, p=3): t = min(1., max(0., t)); return 1 - (1 - t) ** p

# ---------- typography ----------
@lru_cache(8)
def font(size, wd=125, wt=900):
    f = ImageFont.truetype(f'{HERE}/../fonts/Archivo.ttf', size); ax = f.get_variation_axes(); f.set_variation_by_axes([wt if b'eight' in a['name'] or a['maximum'] == 900 else wd for a in ax]); return f
@lru_cache(16)
def layout(text, width, wd=125, wt=900, track=-.012):
    """letters fitted to `width` px: [(char image alpha, x, y)], cap height"""
    f = font(400, wd, wt); adv = [f.getlength(c) + 400 * track for c in text]; w0 = sum(adv) - 400 * track; size = int(400 * width / w0); f = font(size, wd, wt); x = 0; L = []; cap = -f.getbbox('H', anchor='ls')[1]
    for i, c in enumerate(text):
        if c != ' ':
            b = f.getbbox(c, anchor='ls'); pad = 6; im = Image.new('L', (b[2] - b[0] + 2 * pad, b[3] - b[1] + 2 * pad)); ImageDraw.Draw(im).text((pad - b[0], pad - b[1]), c, 255, f, anchor='ls'); L.append((np.asarray(im, np.float32) / 255, x + b[0] - pad, b[1] - pad, i))
        x += f.getlength(text[i:i + 2]) - (f.getlength(text[i + 1]) if i + 1 < len(text) else 0) + size * track
    return L, cap, x - size * track
def warp_in(dst, im, cx, cy, sx, sy, a):
    """paste scaled letter centred at cx,cy with max-blend"""
    if a <= 0: return
    h, w = im.shape; M = np.float32([[sx, 0, cx - sx * w / 2], [0, sy, cy - sy * h / 2]]); x0, y0 = int(max(0, cx - sx * w / 2 - 2)), int(max(0, cy - sy * h / 2 - 2)); x1, y1 = int(min(W, cx + sx * w / 2 + 3)), int(min(H, cy + sy * h / 2 + 3))
    if x1 <= x0 or y1 <= y0: return
    M[0, 2] -= x0; M[1, 2] -= y0; o = cv2.warpAffine(im, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR if sx > .7 else cv2.INTER_AREA); np.maximum(dst[y0:y1, x0:x1], o * a, out=dst[y0:y1, x0:x1])
def text_alpha(lines, t, t0, t1, seed=0, step=1 / 48, drift=.035, hold=False):
    """lines=[(text,width,baseline_y,cx)]. Letters slam in one by one, resolve from big pixels, drift, then break up."""
    A = np.zeros((H, W), np.float32); k = 0; g = 1 + drift * (t - t0) / (t1 - t0); n = sum(len(l[0].replace(' ', '')) for l in lines)
    for tx, w, by, cx in lines:
        L, cap, tw = layout(tx, w)
        for im, x, y, i in L:
            u = (t - t0 - k * step) / .16; k += 1
            if u <= 0: continue
            e = eo(u, 4); s = g * (1 + 1.1 * (1 - e)); px = cx + ((x + im.shape[1] / 2) - tw / 2) * g * (1 + .25 * (1 - e)); py = by + (y + im.shape[0] / 2 + cap / 2) * g - cap / 2; warp_in(A, im, px, py, s, s, min(1, u * 3))
    m = 1 - eo((t - t0) / .34, 2)
    if not hold: m = max(m, sm(t1 - .22, t1, t))
    for th, p in ((.62, 72), (.36, 40), (.14, 20)):
        if m > th: q = cv2.resize(cv2.resize(A, (W // p, H // p), interpolation=cv2.INTER_AREA), (W, H), interpolation=cv2.INTER_NEAREST); A = np.clip(q * 2.2 - .55, 0, 1) if p > 20 else np.clip(q * 1.8 - .4, 0, 1); break
    if not hold and t > t1 - .17:
        r = np.random.default_rng(int(t * 24) + seed); y = 0
        while y < H: h = int(r.integers(30, 170)); A[y:y + h] = np.roll(A[y:y + h], int(r.normal() * 260 * (t - t1 + .17) / .17), 1) * (r.random() > .5 * (t - t1 + .17) / .17); y += h
    return A

TXT = [  # t0,t1,lines,style
    (2.25, 4.42, [("IT ALL", 1500, 470, 1920), ("STARTED HERE.", 3300, 890, 1920)], 'white', True),
    (5.50, 7.05, [("ONE PIXEL.", 2900, 830, 1920)], 'white', False),
    (7.50, 9.42, [("INFINITE", 2350, 990, 1920), ("POSSIBILITIES.", 3400, 1440, 1920)], 'white', False),
    (14.75, 16.80, [("EVOLVE", 2350, 960, 1920), ("THE GAME.", 3120, 1500, 1920)], 'white', False),
    (18.00, 20.38, [("BUILT ON LEGACY.", 3420, 520, 1920)], 'white', None),  # None = in front, light scrim
    (20.50, 22.90, [("MADE FOR THE FUTURE.", 3460, 480, 1920)], 'white', False)]

def upscale(x): return np.maximum(cv2.resize(x, (W, H), interpolation=cv2.INTER_CUBIC), 0)
def tone(x):
    x = x * .92; y = (x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14); return np.clip(y, 0, 1) ** (1 / 2.2)
def bloom(x, amt):
    s = cv2.resize(x, (960, 540), interpolation=cv2.INTER_AREA); b = np.maximum(s - .75, 0); b = b / (1 + b * .12); o = 0
    for sg, w in ((3, .45), (10, .30), (32, .20), (90, .12)): o = o + cv2.GaussianBlur(b, (0, 0), sg) * w
    st = cv2.GaussianBlur(np.maximum(s - 3, 0), (0, 0), sigmaX=70, sigmaY=.9) * np.array([1, .5, .2], np.float32) * .30  # anamorphic streak
    return cv2.resize(o + st, (W, H), interpolation=cv2.INTER_CUBIC) * amt
@lru_cache(1)
def vig(): y, x = np.mgrid[0:H, 0:W].astype(np.float32); r = np.hypot((x - W / 2) / W, (y - H / 2) / W * 1.25); return (1 - .85 * np.clip(r - .22, 0, 1) ** 1.6 * 1.9)[..., None]
@lru_cache(4)
def flare(cy): y, x = np.mgrid[0:H, 0:W].astype(np.float32); return np.exp(-(((x - W / 2) / (W * .36)) ** 2 + ((y - H * cy) / (W * .24)) ** 2))[..., None]
def mosaic(x, p, gap=.0):
    y = cv2.resize(cv2.resize(x, (W // p, H // p), interpolation=cv2.INTER_AREA), (W, H), interpolation=cv2.INTER_NEAREST)
    if gap: g = max(2, int(p * gap)); m = np.ones((H, W), np.float32); m[np.arange(H) % (H / (H // p)) < g] = .25; m[:, np.arange(W) % (W / (W // p)) < g] *= .35; y = y * m[..., None]
    return y
def glitch(im, amt, seed):
    r = np.random.default_rng(seed); o = im.copy(); s = int(70 * amt); o[..., 0] = np.roll(im[..., 0], s, 1); o[..., 2] = np.roll(im[..., 2], -s, 1)
    for _ in range(int(34 * amt)): h = int(r.integers(12, 200)); y = int(r.integers(0, H - h)); o[y:y + h] = np.roll(o[y:y + h], int(r.normal() * 420 * amt), 1)
    for _ in range(int(26 * amt)):   # datamosh blocks on a pixel lattice
        q = 60; w, h = int(r.integers(2, 16)) * q, int(r.integers(1, 5)) * q; x, y = int(r.integers(0, (W - w) // q)) * q, int(r.integers(0, (H - h) // q)) * q; sx, sy = int(r.integers(0, W - w)), int(r.integers(0, H - h)); b = o[sy:sy + h, sx:sx + w].copy(); m = r.random()
        o[y:y + h, x:x + w] = mosaic_small(b, 30) if m < .6 else b.mean((0, 1)) * .3 + [OR, RD, YE][int(r.integers(3))] * .7 * (m < .85)
    return o
def mosaic_small(b, p): h, w = b.shape[:2]; return cv2.resize(cv2.resize(b, (max(1, w // p), max(1, h // p)), interpolation=cv2.INTER_AREA), (w, h), interpolation=cv2.INTER_NEAREST)
def bolts(seed, n, amt, center=None):
    """lightning arcs: core + glow, linear light"""
    r = np.random.default_rng(seed); s = 2; C = np.zeros((H // s, W // s), np.float32)
    for _ in range(n):
        an = r.uniform(0, 2 * np.pi); a = np.array(center or (W / 2, H / 2)) / s + r.normal(size=2) * 60; b = a + np.array([np.cos(an), np.sin(an) * .7]) * r.uniform(900, 1500) * 2 / s; P = [a, b]; dv = r.uniform(120, 220)
        for _ in range(7):
            Q = [P[0]]
            for p, q in zip(P[:-1], P[1:]): m = (p + q) / 2; d = q - p; nrm = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-6); Q += [m + nrm * r.normal() * dv, q]
            P = Q; dv *= .52
        cv2.polylines(C, [np.int32(np.array(P) * 16)], False, float(r.uniform(.6, 1)), int(r.integers(2, 6)), cv2.LINE_AA, 4)
        if r.random() < .7: k = int(r.integers(20, 90)); d = r.normal(size=2) * 14; B = [P[k] + d * j + r.normal(size=2) * 9 for j in range(26)]; cv2.polylines(C, [np.int32(np.array(B) * 16)], False, .5, 2, cv2.LINE_AA, 4)
    q = cv2.resize(C, (960, 540), interpolation=cv2.INTER_AREA); g = cv2.resize(cv2.GaussianBlur(q, (0, 0), 5) * 2.4 + cv2.GaussianBlur(q, (0, 0), 22) * 3, (W, H)); C = cv2.resize(C, (W, H)); return (C[..., None] * np.float32([6, 5, 3.6]) + g[..., None] * np.float32([1.8, .55, .08])) * amt

# ---------- shots ----------
A = None
def exr(f):
    d = 's1' if f < 120 else 'race' if f < 336 else 'sci' if f < 408 else 'studio'; p = f'{A.src}/{d}/{f:04d}.exr'; rgb, k = load(p); g = lambda s: next((v for n, v in k.items() if s in n), None); return rgb, g('Mist.Z').astype(np.float32), g('matte.X').astype(np.float32)
def opening(t):
    """0-2 s: one pixel, multiplying into a line"""
    x = np.zeros((H, W, 3), np.float32); q = 36; cy = H // 2
    def cell(i, j, c, v=1.): a, b = W // 2 - q // 2 + i * q, cy - q // 2 + j * q; x[max(0, b + 2):b + q - 2, max(0, a + 2):max(0, a + q - 2)] = c * v
    if t >= .625: cell(0, 0, WH, 4. * (1 if t > .9 else (.35 + .65 * (int((t - .625) * 24) % 4 != 3))))
    if t >= 1.0:
        T = [1.0, 1.17, 1.32, 1.45, 1.56, 1.65, 1.72, 1.78, 1.83, 1.87, 1.905, 1.935, 1.96]; n = sum(t >= a for a in T); r = np.random.default_rng(int(t * 24)); reach = [0, 1, 2, 4, 6, 9, 13, 18, 25, 33, 42, 50, 56, 60][n]
        for i in range(-reach, reach + 1): f = abs(i) / 56; c = WH if abs(i) < 6 else YE if f < .3 else OR if f < .7 else RD; cell(i, 0, c, 4. - 2 * f)
        for _ in range(reach): i = int(r.integers(-reach, reach + 1)); j = int(np.round(r.normal() * 2.2)); j and cell(i, j, [OR, RD, YE][int(r.integers(3))], 1.6 / abs(j))
    return x
def frame(f):
    out = f'{A.out}/{f:04d}.png'
    if os.path.exists(out) and not A.force: return
    t = f / FPS; r = np.random.default_rng(f); mat = None
    if f < 48: x = opening(t)
    else:
        rgb, mist, mt = exr(f); sc = rgb
        if 266 <= f < 336: fog = np.clip(mist, 0, 1) ** 1.1 * sm(11.3, 12.6, t); sc = sc * (1 - .72 * fog[..., None]) + np.float32([.62, .13, .03]) * fog[..., None] * .55
        elif 336 <= f < 408: fog = np.clip(mist, 0, 1) ** .75; fog = np.where(mist > .97, .10, fog); sc = sc * (1 - .62 * fog[..., None]) + np.float32([.75, .14, .03]) * fog[..., None] * .30
        x = upscale(sc); mat = np.clip(cv2.resize(mt, (W, H), interpolation=cv2.INTER_LINEAR), 0, 1)
        if f < 408 and f >= 120: x *= 1.08
        if 48 <= f < 53:   # the line opens like a tube switching on
            k = [.03, .16, .42, .76, .94][f - 48]; yy = np.abs(np.arange(H) - H / 2) / (H / 2); m = np.clip((k - yy) * 40, 0, 1)[:, None, None]; e = np.exp(-((yy - k) / .02) ** 2)[:, None, None]; x = x * m * (1 + 2 * (1 - k)) + e * np.float32([5, 2.6, .9]) * (1 - .6 * k)
    # camera kick + lens breathing on the hits
    kick = sum(a * math.exp(-(t - b) * 9) for b, a in ((2, .02), (7.5, .02), (10, .07), (12, .045), (14, .05), (17, .02), (20.5, .012), (23, .03), (26, .05), (27.5, .012)) if t >= b)
    if kick > .002 and f >= 53 and t < 26.9 or 10 <= t < 10.6: s_ = 1 + kick; M = np.float32([[s_, 0, W / 2 * (1 - s_)], [0, s_, H / 2 * (1 - s_)]]); x = cv2.warpAffine(x, M, (W, H), flags=cv2.INTER_LINEAR); mat = cv2.warpAffine(mat, M, (W, H)) if mat is not None else None
    # inside the tube: resolution steps up on the beat
    if 120 <= f < 168:
        p = [90, 60, 40, 24][min(3, int((t - 5) / .5))]; x = mosaic(x, p, .07) * 1.25
    if 9 <= t < 10: am = (t - 9) ** 1.5; p = [0, 24, 40, 60][min(3, int((t - 9) * 4))]; x = mosaic(x, p) if p and r.random() < .55 else x
    if 10.45 <= t < 11.25: x = x * .82 + mosaic(x, 20 if t < 10.85 else 12, .0) * .18
    x = x + bloom(x, .85 if f < 408 else .62)
    # electricity on the transitions
    for b, n, d in ((2.0, 5, .25), (9.55, 4, .45), (10.0, 9, .42), (11.25, 3, .8), (13.72, 7, .30), (14.0, 8, .30), (17.0, 4, .25), (24.6, 4, .3), (25.3, 6, .7), (26.0, 10, .42)):
        if b <= t < b + d and r.random() < .85: x = x + bolts(f * 7, n, 1.1 * (1 - .8 * (t - b) / d), None if b != 11.25 else (W * .5, H * .62)); 
    # flashes
    for b, a, k, c in ((2, .5, 16, (1, .34, .07)), (5, 3.5, 14, (1, .97, .92)), (10, 1.7, 13, (1, .27, .04)), (12, .35, 12, (1, .30, .05)), (14, 3.0, 13, (1, .38, .09)), (17, .22, 10, (1, .3, .05)), (23, .5, 11, (1, .25, .04)), (26, 2.6, 4.2, (1, .17, .008))):
        if t >= b - 1e-6 and a * math.exp(-(t - b) * k) > .004: v = a * math.exp(-(t - b) * k); x = x * (1 + .5 * min(v, 1)) + np.float32(c) * v * (1. if b == 5 else flare(.36 if b == 26 else .5))
    if 13.6 < t < 14: x = x * (1 + 2.2 * sm(13.6, 14, t)) + np.float32([1, .5, .15]) * 1.2 * sm(13.8, 14, t)
    if 25.55 < t < 26: g_ = np.exp(-(np.hypot(np.arange(W)[None] - W / 2, (np.arange(H)[:, None] - H * .33) * 1.2) / (300 + 900 * sm(25.55, 26, t))) ** 2).astype(np.float32); x = x + g_[..., None] * np.float32([2.4, .62, .08]) * sm(25.55, 26, t)
    # copy
    for t0, t1, lines, style, behind in TXT:
        if t0 <= t < t1:
            a = text_alpha(lines, t, t0, t1, int(t0 * 10)); hero = (1 - mat * (0 if not behind else 1))
            top = min(l[2] for l in lines) - 420; bot = max(l[2] for l in lines) + 60; yy = np.arange(H, dtype=np.float32); scr = np.clip(1 - np.maximum(np.maximum(top - yy, yy - bot), 0) / 420, 0, 1); scr = scr * scr * (3 - 2 * scr); vis = min(1, (t - t0) / .2) * min(1, (t1 - t) / .2)
            if behind is False: x = x * (1 - (.74 if t0 != 5.5 else .0) * vis * scr)[:, None, None]
            else: x = x * (1 - .35 * vis * scr[:, None] * hero)[..., None]
            q = cv2.resize(a, (960, 540), interpolation=cv2.INTER_AREA); halo = cv2.resize(cv2.GaussianBlur(q, (0, 0), 14) * .5 + cv2.GaussianBlur(q, (0, 0), 45) * .5, (W, H))
            u = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]
            if style == 'fire': yv = np.clip((yy - top) / (bot - top), 0, 1)[:, None, None]; c = np.where(yv < .55, YE + (OR - YE) * (yv / .55), OR + (RD - OR) * ((yv - .55) / .45)) ** 1.5; col = c * 2.6
            else: col = WH * 2.4
            sh = np.exp(-(((np.arange(W)[None] + (np.arange(H)[:, None] - H / 2) * .35) / W - (-.3 + 1.7 * (t - t0 - .3) / 1.1)) / .035) ** 2).astype(np.float32)[..., None]   # light sweep
            x = x + halo[..., None] * np.float32([.9, .26, .03]) * .65 * hero[..., None]; ah = (a * hero)[..., None]; x = x * (1 - ah) + col * (1 + 1.5 * sh) * ah
    if t >= 26:
        a = text_alpha([("ATARI.", 2360, 1690, 1920)], t, 26.0, 31, 3, 1 / 24, .03, True); q = cv2.resize(a, (960, 540), interpolation=cv2.INTER_AREA); halo = cv2.resize(cv2.GaussianBlur(q, (0, 0), 18) * .6 + cv2.GaussianBlur(q, (0, 0), 60) * .5, (W, H))
        yy = np.arange(H, dtype=np.float32); x = x * (1 - .55 * np.clip((yy - 1080) / 200, 0, 1) * sm(26, 26.4, t))[:, None, None]
        sh = sum(np.exp(-(((np.arange(W)[None] + (np.arange(H)[:, None] - H / 2) * .35) / W - (-.2 + 1.6 * (t - s0) / 1.0)) / .03) ** 2) for s0 in (26.6, 28.7)).astype(np.float32)[..., None]
        x = x + halo[..., None] * np.float32([1, .28, .03]) * .8; x = x * (1 - a[..., None]) + WH * 2.4 * (1 + .9 * sh) * a[..., None]
        if t >= 27.5: a = text_alpha([("THE GAME NEVER ENDS.", 2330, 1905, 1920)], t, 27.5, 32, 5, 1 / 60, .02, True); x = x * (1 - a[..., None]) + np.float32([1.9, .52, .035]) * a[..., None]
        if t >= 26.7:
            L, cap, tw = small("INDEPENDENT ADVERTISING CONCEPT  ·  NOT AN OFFICIAL OR AUTHORIZED ATARI CAMPAIGN"); a = np.zeros((H, W), np.float32)
            for im, lx, ly, i in L: y0, x0 = int(2055 + ly), int(1920 - tw / 2 + lx); a[y0:y0 + im.shape[0], x0:x0 + im.shape[1]] = np.maximum(a[y0:y0 + im.shape[0], x0:x0 + im.shape[1]], im)
            a *= .62 * sm(26.7, 27.1, t); x = x * (1 - a[..., None]) + WH * 1.1 * a[..., None]
    y = tone(x * vig())
    # display-space effects
    if 9 <= t < 10: y = glitch(y, .12 + .95 * (t - 9) ** 1.5, f)
    elif (t >= 2 and t < 2.12) or (10 <= t < 10.17) or (17 <= t < 17.12) or (20.38 <= t < 20.55) or (26 <= t < 26.12): y = glitch(y, .35, f)
    else:   # faint lens fringing
        s_ = 1.0009; M = np.float32([[s_, 0, W / 2 * (1 - s_)], [0, s_, H / 2 * (1 - s_)]]); y[..., 0] = cv2.warpAffine(y[..., 0].copy(), M, (W, H), borderMode=cv2.BORDER_REPLICATE)
    if 120 <= f < 168: y *= (1 - .16 * (np.arange(H) % 8 < 3) * (1 - sm(6.6, 7, t)))[:, None, None]
    g = cv2.resize(r.normal(size=(H // 2, W // 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR); lum = y.mean(2); y = y + (g * (.010 + .030 * np.sqrt(np.clip(lum, 0, 1)) * (1 - lum)) * (lum > .002))[..., None]
    if t > 29.6 : y = y * 1.
    cv2.imwrite(out, (np.clip(y, 0, 1)[..., ::-1] * 255 + r.random((H, W, 1)) - .5).round().clip(0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])
@lru_cache(1)
def small(s): return layout(s, 2760, 110, 600, .04)

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--src', required=True); p.add_argument('--out', required=True); p.add_argument('--frames', default='0-719'); p.add_argument('--force', action='store_true'); p.add_argument('-j', type=int, default=4); A = p.parse_args(); os.makedirs(A.out, exist_ok=True)
    fr = []
    for s in A.frames.split(','): a, *b = s.split('-'); fr += range(int(a), int(b[0]) + 1) if b else [int(a)]
    with Pool(A.j) as po:
        for i, _ in enumerate(po.imap_unordered(frame, fr)): (i % 40 == 0) and print(i, flush=True)
