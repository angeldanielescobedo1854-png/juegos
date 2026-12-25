"""Finishing at native 3840x2160: aerial fog, sun, bloom, grade, titles, transitions, grain.
comp.py EXRDIR OUT.png FRAME            -> still
comp.py EXRDIR OUT.mp4 f0 f1 [scale]    -> lossless-ish segment"""
import sys, os, json, glob, math, subprocess, numpy as np, cv2, OpenEXR
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); FONTS = HERE+'/../fonts/'
W, H = 3840, 2160; ORG = np.array([1., .235, .02], np.float32)
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def lerp(a, b, t): return a+(b-a)*t
def eo(x, p=4): x = np.clip(x, 0, 1); return 1-(1-x)**p
def load(p):
    with OpenEXR.File(p) as f: c = {k: np.array(v.pixels) for q in f.parts for k, v in q.channels.items()}
    rgb = next(v for k, v in c.items() if 'Combined' in k)[..., :3].astype(np.float32); car = next((v for k, v in c.items() if '.car' in k), None); pos = next((v for k, v in c.items() if '.cov' in k), None)
    return rgb, None if car is None else np.asarray(car, np.float32).reshape(rgb.shape[:2]), None if pos is None else np.asarray(pos, np.float32).reshape(rgb.shape[:2])
SH = {'1a': (20, 83), '1b': (84, 143), '2a': (144, 205), '2b': (206, 237), '2c': (238, 287), '3a': (288, 329), '3b': (330, 365), '3c': (366, 400), '3d': (401, 455), '4a': (456, 519), '4b': (520, 651), '5': (652, 839)}
def shot(f): return next((k for k, (a, b) in SH.items() if a <= f <= b), None)

# ---------------------------------------------------------------- scene 4 atmosphere
CAMS = {}
SUN = np.array([math.cos(math.radians(-10))*math.cos(math.radians(8.5)), math.sin(math.radians(-10))*math.cos(math.radians(8.5)), math.sin(math.radians(8.5))])
def sun(rgb, cov, f, d, car):
    sh = shot(f); sky = 1-np.clip(cov, 0, 1); out = rgb; warm = np.array([1.75, .92, .46])
    if sh not in CAMS: CAMS[sh] = json.load(open(f'{d}/cam_{sh}.json'))
    c = CAMS[sh][str(f)]; M = np.array(c['m']); h, w = rgb.shape[:2]; k = 36./c['lens']
    # sun: disc, halo and shafts, hidden by whatever stands in front of it
    s = M[:3, :3].T@SUN
    if s[2] < 0:
        sx, sy = (s[0]/-s[2]/k+.5)*w, (.5-(s[1]/-s[2])/k*w/h)*h; Yp, Xp = np.mgrid[0:h, 0:w]; r = np.hypot(Xp-sx, Yp-sy)/w; ang = np.arctan2(Yp-sy, Xp-sx)
        vis = 1.
        if 0 <= sx < w and 0 <= sy < h: x0, y0 = int(sx), int(sy); q = sky[max(0, y0-6):y0+7, max(0, x0-6):x0+7]; vis = .35+.65*float(q.mean())
        disc = np.exp(-(r/.011)**2)*sky; ray = .75+.25*np.sin(ang*9+1.3)*np.sin(ang*23+f*.01); out = out*.90+vis*(np.array([9., 5.6, 2.9])*disc[..., None]+(warm*(np.exp(-r/.055)*1.1+np.exp(-r/.22)*.20*ray)[..., None]))*(1-.8*np.clip(car, 0, 1))[..., None]
    return out.astype(np.float32)

# ---------------------------------------------------------------- picture finish
def bloom(x, amt, streak):
    s = cv2.resize(np.minimum(x, 40), (W//4, H//4), interpolation=cv2.INTER_AREA); b = np.maximum(s-.85, 0); out = 0
    for sg, a in ((3, .34), (9, .26), (28, .20), (80, .13)):
        q = max(1, sg//6); z = cv2.resize(b, (W//4//q, H//4//q), interpolation=cv2.INTER_AREA) if q > 1 else b; out = out+a*cv2.resize(cv2.GaussianBlur(z, (0, 0), sg/q), (W//4, H//4), interpolation=cv2.INTER_LINEAR)
    if streak: h = np.maximum(s-3.2, 0); z = cv2.resize(h, (W//32, H//8), interpolation=cv2.INTER_AREA); z = cv2.GaussianBlur(z, (0, 0), sigmaX=26, sigmaY=.8); out = out+streak*cv2.resize(z, (W//4, H//4))*np.array([.75, .85, 1.1], np.float32)
    return x+amt*cv2.resize(out.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
def tone(x):
    """filmic curve, half per channel and half on the maximum so that the electric orange stays orange"""
    x = np.maximum(x, 0); f = lambda v: np.clip((v*(2.51*v+.03))/(v*(2.43*v+.59)+.14), 0, 1)
    pc = f(x*.82); m = x.max(-1, keepdims=True); hp = x/np.maximum(m, 1e-6)*f(m*.82); return (pc*.42+hp*.58)**(1/2.2)
GRADE = {'1': (1.45, (1, 1, 1.02), (.0, .0, .0)), '2': (1.12, (.99, 1, 1.03), (.0, .001, .002)), '3': (1.30, (.96, 1., 1.06), (.001, .003, .007)), '4': (1.0, (1.03, 1, .97), (.004, .005, .010)), '5': (1.18, (1, 1, 1.01), (0, 0, 0))}
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); VIG = (1-.36*np.clip((((xx/W-.5)*1.05)**2+((yy/H-.5)*.92)**2)*2.1, 0, 1)**1.3)[..., None]; del yy, xx

# ---------------------------------------------------------------- type
FC = {}
def font(n, s):
    if (n, s) not in FC: FC[n, s] = ImageFont.truetype(FONTS+f'Archivo-{n}.ttf', s)
    return FC[n, s]
def glyphs(txt, fnt, trk):
    x = 0; out = []
    for i, ch in enumerate(txt): k = (fnt.getlength(txt[i:i+2])-fnt.getlength(txt[i+1:i+2])) if i+1 < len(txt) else fnt.getlength(ch); out.append((ch, x)); x += k+trk
    return out, x-trk
def fit(txt, name, width, trk):
    lo, hi = 20, 1400
    while hi-lo > 1:
        m = (lo+hi)//2
        if glyphs(txt, font(name, m), trk*m)[1] <= width: lo = m
        else: hi = m
    return lo
LC = {}
def letter(ch, name, s):
    if (ch, name, s) not in LC:
        f = font(name, s); im = Image.new('L', (int(f.getlength(ch))+s//2, int(s*1.7)), 0); ImageDraw.Draw(im).text((s//4, int(s*1.25)), ch, font=f, fill=255, anchor='ls'); LC[ch, name, s] = np.asarray(im, np.float32)/255
    return LC[ch, name, s]
def stamp(a, g, x, y, op=1.):
    """sub-pixel additive placement, x,y = baseline origin"""
    ix, iy = math.floor(x), math.floor(y); M = np.float32([[1, 0, x-ix], [0, 1, y-iy]]); h, w = g.shape; g = cv2.warpAffine(g, M, (w+1, h+1), flags=cv2.INTER_LINEAR); h, w = g.shape; x0, y0 = max(0, ix), max(0, iy); x1, y1 = min(a.shape[1], ix+w), min(a.shape[0], iy+h)
    if x1 > x0 and y1 > y0: a[y0:y1, x0:x1] = np.maximum(a[y0:y1, x0:x1], g[y0-iy:y1-iy, x0-ix:x1-ix]*op)
def line(txt, name, size, trk, cx, base, t, tout, stag=.028, rise=.95, align='c'):
    """letters rise out of a mask, with real motion blur; returns coverage"""
    a = np.zeros((H, W), np.float32); f = font(name, size); gl, w = glyphs(txt, f, trk*size); x0 = cx-w/2 if align == 'c' else cx; cap = size*.70; n = len(txt); NS = 5
    for i, (ch, gx) in enumerate(gl):
        if ch == ' ': continue
        g = letter(ch, name, size)
        def off(tt): e = eo((tt-i*stag)/.55, 4); o = ss(0, .38, tt-tout-i*stag*.5) if tout else 0; return (1-e)*rise*cap*1.35-o**2*cap*1.5
        o0, o1 = off(t), off(t-.5/24)
        if o0 >= cap*1.28 or o0 <= -cap*1.49: continue
        acc = np.zeros((H, g.shape[1]+2), np.float32) if False else None
        if abs(o0-o1) < 1.: stamp(a, g, x0+gx-size/4, base+o0-int(size*1.25))
        else:
            lay = np.zeros((int(size*3.6), g.shape[1]+2), np.float32); oy = int(size*1.7)
            for q in range(NS): z = np.zeros_like(lay); stamp(z, g, 0, oy+lerp(o1, o0, (q+.5)/NS)-int(size*1.25)+size*.6); lay += z/NS
            stamp(a, lay, x0+gx-size/4, base-oy-size*.6)
    top, bot = int(base-cap*1.42), int(base+cap*.10); a[:max(0, top)] = 0; a[max(0, bot):] = 0; return a, (x0, x0+w)
T_ = lambda f: f/24.
def block(f):
    if 79 <= f < 144: return [('EL FUTURO', 2900, 650), ('NO ESPERA.', 2900, 1030)], 82, 138, .55
    if 238 <= f < 288: return [('DISEÑADO PARA', 2960, 590), ('SER DIFERENTE.', 2960, 955)], 242, 283, .11
    if 366 <= f < 401: return [('POTENCIA', 1700, 1580), ('SILENCIOSA.', 1700, 1880)], 368, 396, .62
    if 401 <= f < 446: return [('PRESENCIA', 2900, 640), ('SIN LÍMITES.', 2900, 1080)], 404, 438, .09
    if 556 <= f < 650: return [('NO HAY', 2350, 560), ('LÍMITES.', 2350, 1060)], 560, 637, .50
def house_lights(x, f, car):
    """the set dims behind a title, the car does not"""
    B = block(f)
    if not B: return x
    _, f0, f1, dim = B; d = 1-(1-dim)*ss(0, .45, T_(f-f0))*(1-ss(0, .4, T_(f-f1))); m = 0 if car is None else np.clip(car, 0, 1)[..., None]; return (x*(d+(1-d)*m)).astype(np.float32)
def titles(img, f, car):
    B = block(f)
    if B:
        L, f0, f1, dim = B; t = T_(f-f0); m = None if car is None else np.clip(car, 0, 1)
        cov = np.zeros((H, W), np.float32); z = 1+.018*max(0, t)
        for i, (tx, w, y) in enumerate(L):
            s = fit(tx, 'ExpandedBlack', w, -.012); left = tx in ('POTENCIA', 'SILENCIOSA.'); a, _ = line(tx, 'ExpandedBlack', s, -.012, 2020 if left else W/2, y, t-.10*i, T_(f1-f0), align='l' if left else 'c')
            cov = np.maximum(cov, a)
        cov = cv2.warpAffine(cov, np.float32([[z, 0, (1-z)*W/2], [0, z, (1-z)*(L[0][2]-100)]]), (W, H), flags=cv2.INTER_LINEAR)
        sh = cv2.resize(cv2.GaussianBlur(cv2.resize(cov, (W//8, H//8), interpolation=cv2.INTER_AREA), (0, 0), 14), (W, H)); bg = img*(1-.58*sh[..., None]*(1 if m is None else (1-m[..., None])))
        if m is not None: cov = cov*(1-m)
        # a sheen crosses the letters once
        g = np.exp(-((np.arange(W)-lerp(-900, W+1500, np.clip((t-.45)/1.1, 0, 1)))/210.)**2); col = np.array([.985, .985, .99])[None, None]*(.93+.07*g[None, :, None]); return bg*(1-cov[..., None])+col*cov[..., None]
    if f >= 700:
        # the wordmark: tracking settles as the mark locks, the accent is the only colour
        t = T_(f-703); out = ss(0, .9, T_(f-816)); s = 440; f_ = font('ExpandedBlack', s); trk = .30-.17*eo(t/1.5, 4); gl, w = glyphs('VERYON', f_, trk*s); z = 1+.010*max(0, t); x0 = W/2-w/2; base = 1700; cov = np.zeros((H, W), np.float32); acc = np.zeros((H, W), np.float32)
        for i, (ch, gx) in enumerate(gl):
            o = eo((t-i*.045)/.55, 3)
            if o <= 0: continue
            stamp(cov, letter(ch, 'ExpandedBlack', s), x0+gx-s/4, base-int(s*1.25)+(1-o)*46, float(o))
            if ch == 'E':
                e = eo((t-.42)/.4, 3)
                if e > 0:
                    cx, cy, k = x0+gx+s*.375, base-s*.795+(1-o)*46, s*.10; P = np.array([[cx-k*.55, cy+k*.42], [cx+k*.75, cy+k*.42], [cx+k*1.75, cy-k*1.0], [cx+k*.45, cy-k*1.0]])
                    P = P+np.array([0, -(1-e)*60]); q = np.zeros((H, W), np.uint8); cv2.fillPoly(q, [np.round(P*16).astype(np.int32)], 255, cv2.LINE_AA, 4); acc = q.astype(np.float32)/255*float(e)
        ZM = np.float32([[z, 0, (1-z)*W/2], [0, z, (1-z)*H/2]]); cov = cv2.warpAffine(cov, ZM, (W, H)); acc = cv2.warpAffine(acc, ZM, (W, H))
        g = np.exp(-((np.arange(W)-lerp(200, W, np.clip((t-.2)/1.3, 0, 1)))/260.)**2)+.9*np.exp(-((np.arange(W)-lerp(200, W, np.clip((T_(f-790))/.9, 0, 1)))/300.)**2)*(f >= 790); yg = np.linspace(1.06, .98, H)[:, None, None]
        col = np.array([.90, .905, .92])[None, None]*np.clip(.80+.24*g[None, :, None], 0, 1.09)*yg; tg = np.zeros((H, W), np.float32)
        if f >= 740:
            u = T_(f-742); s2 = fit('MÁS ALLÁ DE LOS LÍMITES.', 'ExpandedBold', 2760, .10); a, _ = line('MÁS ALLÁ DE LOS LÍMITES.', 'ExpandedBold', s2, .10, W/2+s2*.05, 1992, u, 0, stag=.022); tg = a
        k = 1-out; gl_ = cv2.resize(cv2.GaussianBlur(cv2.resize(acc, (W//8, H//8), interpolation=cv2.INTER_AREA), (0, 0), 9), (W, H)); hit = 1+1.6*math.exp(-max(0, f-792)/7.)*(f >= 792)
        img = img*k; img = img*(1-cov[..., None]*k)+col*cov[..., None]*k; img = img*(1-acc[..., None]*k)+np.array([1., .43, .06])*acc[..., None]*k+np.array([1., .36, .05])*gl_[..., None]*.55*k*hit
        return img*(1-tg[..., None]*k)+np.array([.86, .87, .89])*tg[..., None]*k
    return img

def flash(x, f):
    """light-driven transitions between scenes, applied in linear light"""
    A = lambda v: np.array(v, np.float32)
    if 137 <= f < 144: x = x+A([1., .97, .93])*5.*((f-136)/7.)**3
    if 144 <= f < 158: x = x+A([1., .97, .93])*5.*(1-(f-143)/15.)**5
    if 288 <= f < 293: x = x+A([1., .62, .32])*1.6*(1-(f-288)/5.)**2
    for c in (206, 238, 330, 366, 401): x = x+A([.9, .95, 1.])*.32*max(0, 1-(f-c)/3.)**2*(f >= c)
    if 440 <= f < 456: x = x+A([1., .86, .70])*8.*((f-439)/16.)**4.5
    if 456 <= f < 474: x = x+A([1., .86, .70])*8.*(1-(f-455)/19.)**3.6
    if 632 <= f < 652: e = ((f-631)/20.); x = x*(1-e)**1.5+A([1., .45, .12])*.45*math.sin(math.pi*min(1, e*1.05))**2*(1-e)
    if f >= 792: x = x*(1+.9*math.exp(-(f-792)/5.))
    return x
def frame(d, f):
    sh = shot(f); r = np.random.default_rng(f)
    if sh is None or f < 23: img = np.zeros((H, W, 3), np.float32)
    else:
        rgb, car, pos = load(f'{d}/{f:04d}.exr'); s = sh[0]
        if pos is not None: rgb = sun(rgb, pos, f, d, car)
        rgb = house_lights(rgb, f, car)
        ev, tint, lift = GRADE[s]; x = np.log1p(np.maximum(rgb, 0)*8).astype(np.float32); x = cv2.resize(x, (W, H), interpolation=cv2.INTER_CUBIC if s == '5' else cv2.INTER_LANCZOS4)
        sm = cv2.GaussianBlur(x, (0, 0), 2.6); x = x+.55*np.clip(x-sm, -.16, .16); x = np.maximum(np.expm1(x)/8, 0)   # detail recovery in log space
        if s == '1' and f >= 84: x = x*(1-.0*f)
        x = bloom(x, {'1': .48, '2': .50, '3': .62, '4': .22, '5': .75}[s], {'1': .22, '2': .05, '3': .12, '4': 0, '5': .10}[s]); x = flash(x*ev*np.array(tint, np.float32), f)*VIG+np.array(lift, np.float32); img = tone(x).astype(np.float32)
        k = 1.16 if s == '4' else 1.; img = np.clip((img-.52)*k+.50, 0, 1) if k > 1 else img; l = img.mean(-1, keepdims=True); img = l+(img-l)*1.08
        car4 = None if car is None else cv2.resize(car, (W, H), interpolation=cv2.INTER_LINEAR); img = titles(img, f, car4)
    fade = 1-ss(822, 838, f); img = img*fade
    n = cv2.resize(r.normal(size=(H//2, W//2)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR); lum = np.clip(img.mean(-1), 0, 1); img = img+(n*(.006+.014*np.sqrt(lum)*(1-lum)))[..., None]*(1 if 20 < f < 836 else .25)
    return (np.clip(img, 0, 1)*65535+.5).astype(np.uint16)
if __name__ == '__main__':
    cv2.setNumThreads(2); d, out = sys.argv[1:3]
    if out.endswith('.png'):
        for f in map(int, sys.argv[3:]): im = frame(d, f); cv2.imwrite(out.replace('.png', f'_{f:04d}.png'), cv2.resize((im[..., ::-1]/257).astype(np.uint8), (W//2, H//2), interpolation=cv2.INTER_AREA))
    else:
        a, b = int(sys.argv[3]), int(sys.argv[4]); p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{W}x{H}', '-r', '24', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv422p10le', '-c:v', 'prores_ks', '-profile:v', '3', '-vendor', 'apl0', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', out], stdin=subprocess.PIPE)
        for f in range(a, b+1): p.stdin.write(frame(d, f).tobytes())
        p.stdin.close(); sys.exit(p.wait())
