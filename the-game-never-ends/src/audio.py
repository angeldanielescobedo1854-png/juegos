"""Original score + sound design, synthesised from scratch. 120 BPM: a beat is exactly 12 frames."""
import numpy as np, sys, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
SR = 48000; N = SR * 30; rng = np.random.default_rng(1)
bus = {k: np.zeros((N + SR * 4, 2)) for k in ('mus', 'drm', 'bas', 'fx', 'rev')}
F = lambda m: 440 * 2 ** ((m - 69) / 12)
def filt(x, f, kind='low', o=2): return sosfilt(butter(o, np.clip(f, 20, SR * .47) if np.isscalar(f) else f, kind, fs=SR, output='sos'), x, axis=0)
def sweep(x, f0, f1, kind='low', n=48, q=2):
    """time-varying filter by crossfaded blocks"""
    L = len(x); out = np.zeros(L); hop = L // n + 1; w = 2 * hop
    for i in range(-1, n):
        a = i * hop; b = min(a + w, L); a0 = max(a, 0)
        if a0 >= L: break
        f = f0 * (f1 / f0) ** (max(0, i + .5) / n); pre = max(0, a0 - 2000); y = filt(x[pre:b], min(f, 20000), kind, q)[a0 - pre:]
        win = np.sin(np.pi * (np.arange(a, a + w) - a) / w) ** 2; out[a0:b] += y * win[a0 - a:a0 - a + b - a0]
    return out
def put(b, x, t, g=1., pan=0., rev=0.):
    if x.ndim == 1: x = np.stack([x * np.cos((pan + 1) * np.pi / 4), x * np.sin((pan + 1) * np.pi / 4)], 1) * 1.2
    i = int(round(t * SR)); n = min(len(x), len(bus[b]) - i); bus[b][i:i + n] += x[:n] * g
    if rev: bus['rev'][i:i + n] += x[:n] * g * rev
T = lambda d: np.arange(int(d * SR)) / SR
def env(d, a=.004, r=.05, c=0.): t = T(d); e = np.minimum(1, t / a) * np.minimum(1, (d - t) / r); return e * np.exp(-t * c)
def pulse(f, d, w=.5): p = (T(d) * f) % 1; dt = f / SR; s = np.where(p < w, 1., -1.); return filt(s, 14000)
def saw(f, d, ph=0): p = (T(d) * f + ph) % 1; dt = f / SR; s = 2 * p - 1; m = p < dt; s[m] -= (2 * p[m] / dt - (p[m] / dt) ** 2 - 1); m = p > 1 - dt; q = (p[m] - 1) / dt; s[m] -= q * q + 2 * q + 1; return s
def sup(notes, d, cut=(3000, 3000), det=.012, a=.01, r=.1, v=7):
    L = np.zeros((int(d * SR), 2))
    for m in notes:
        for k in range(v): f = F(m) * (1 + det * (k - v // 2) / (v // 2)); s = saw(f, d, rng.random()); p = (k / (v - 1) * 2 - 1) * .85; L[:, 0] += s * (1 - p) ** .5; L[:, 1] += s * (1 + p) ** .5
    for c in (0, 1): L[:, c] = sweep(L[:, c], *cut, n=24)
    return L * env(d, a, r)[:, None] / (len(notes) * v) ** .5 * .3
def noise(d): return rng.normal(size=int(d * SR)) * .3
def crush(x, bits=4, hold=8): y = np.repeat(x[::hold], hold)[:len(x)]; return np.round(y * 2 ** bits) / 2 ** bits
def kick(g=1., d=.42): t = T(d); return np.tanh(np.sin(2 * np.pi * (46 * t + 150 / 34 * (1 - np.exp(-34 * t)))) * np.exp(-t * 7.5) * 1.9) * g + filt(noise(d), 3000, 'high') * np.exp(-t * 260) * .5
def snare(d=.3): t = T(d); return (np.sin(2 * np.pi * (185 * t + 3 * (1 - np.exp(-30 * t)))) * np.exp(-t * 22) * .6 + filt(noise(d), [900, 9000], 'band') * np.exp(-t * 15) * 2.0)
def hat(d=.06): t = T(d); return filt(noise(d), 7500, 'high') * np.exp(-t * (3 / d)) * 1.2
def impact(size=1.): 
    d = 3.2; t = T(d); s = np.sin(2 * np.pi * (30 * t + 95 / 6 * (1 - np.exp(-6 * t)))) * np.exp(-t * 1.7); n = sweep(noise(d), 9000, 120) * np.exp(-t * 3.2) * 1.5; c = filt(noise(d), 2500, 'high') * np.exp(-t * 26) * 1.2
    return np.tanh((s * 1.5 + n + c) * size)
def riser(d, f0=250, f1=9000): t = T(d); u = t / d; ph = np.cumsum(90 * (8 ** u)) / SR; return (sweep(noise(d), f0, f1, 'band' if False else 'low') * 1.1 + .22 * filt(np.sign(np.sin(2 * np.pi * ph)), 5000)) * u ** 2.2
def whoosh(d, up=.6): t = T(d); u = t / d; e = np.where(u < up, (u / up) ** 2, np.exp(-(u - up) * 7)); x = noise(d); a = int(up * len(x)); return np.concatenate([sweep(x[:a], 200, 6000), sweep(x[a:], 6000, 300)]) * e * 2.2
def blip(m, d=.07, w=.25): return pulse(F(m), d, w) * env(d, .001, .02, 14) * .5
def zap(m0, m1, d=.12): t = T(d); f = F(m0) * (F(m1) / F(m0)) ** (t / d); return np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * env(d, .001, .03) * .35
def sub(m, d, drive=1.6, c=0.): t = T(d); return np.tanh((np.sin(2 * np.pi * F(m) * t) + .22 * filt(saw(F(m), d), 500)) * drive) * env(d, .006, .05, c)

DM, BB, FF, CC = [50, 57, 62, 65, 69], [46, 53, 58, 62, 65], [41, 53, 57, 60, 65], [48, 55, 60, 64, 67]; R = dict(D=38, B=34, F=29, C=36)
CH = [(DM, 38), (BB, 34), (FF, 41), (CC, 36)]
MOT = [74, 81, 77, 76, 74, 72, 74, 69]      # own motif, answered at the end
# ---- 0-2 one pixel
put('fx', blip(74, .12), .625, .8, rev=.6)
for i, t in enumerate([1.0, 1.17, 1.32, 1.45, 1.56, 1.65, 1.72, 1.78, 1.83, 1.87, 1.905, 1.935, 1.96]): put('fx', blip(74 + i, .05), t, .55, (-1) ** i * min(1, i / 9), .3)
put('fx', riser(1.0, 300, 7000), 1.0, .5)
# ---- 2-5 retro synth
put('fx', impact(1.1), 2.0, .95, rev=.35); put('mus', sup([38, 45, 50, 57], 3.0, (300, 2200), a=.4, r=.2), 2., 1.1, rev=.4)
for i in range(11):
    m = MOT[i % 8]; put('mus', filt(pulse(F(m), .23, .25), 3800) * env(.23, .002, .06, 5), 2.25 + i * .25, .20, (-1) ** i * .4, .5); put('mus', filt(pulse(F(m), .2, .25), 2200) * env(.2, .002, .06, 5), 2.25 + i * .25 + .1875, .07, -(-1) ** i * .8, .5)
for i in range(6): put('bas', sub(38, .22, c=3), 2 + i * .5, .42)
put('fx', whoosh(1.1, .85), 4.05, .75, rev=.2); put('fx', zap(50, 98, .45), 4.55, .3, rev=.3)
# ---- 5-10 chip section, drums join, glitch
put('fx', impact(.8), 5.0, .7, rev=.3); put('fx', blip(86, .2), 5.0, .5, rev=.6)
for s in range(int(4.75 / .125)):
    t = 5 + s * .125; ch, rt = CH[int((t - 5) // 1.25) % 4]; m = ch[1 + (s * 2 + s // 4) % 4] + 12 + 12 * (s % 3 == 2)
    if t < 6 and s % 2: continue
    x = pulse(F(m), .115, [.125, .25, .5][s % 3]) * env(.115, .001, .03, 7); put('mus', crush(x, 4, 4) if t < 9 else crush(x, 2, int(4 + (t - 9) * 40)), t, .16 + .05 * (t > 7), np.sin(s * 1.7) * .6, .15)
    put('bas', filt(pulse(F(rt), .11, .5), 700 + 900 * (t > 7)) * env(.11, .002, .03, 5), t, .30)
for b in range(10):
    t = 5 + b * .5; put('drm', kick(.9 if t >= 6 else .6), t, .75); 
    if t >= 7 and b % 2: put('drm', crush(snare(.2), 4, 3), t, .5, rev=.1)
    for k in (0, .125, .25, .375): (t >= 7) and put('drm', hat(.04 + .05 * (k == .25)), t + k, .22, .3)
for b, m in enumerate([62, 65, 69, 74, 77, 81, 86, 89]): put('fx', blip(m + 12, .05), 6.15 + b * .1, .35, b / 4 - 1, .4)   # car assembles
put('fx', impact(.6), 7.5, .5, rev=.2)
for t, a_, b_ in ((7.3, 70, 94), (7.9, 96, 60), (8.4, 62, 90), (8.75, 98, 70), (9.1, 60, 100)): put('fx', zap(a_, b_, .14), t, .4, rng.uniform(-1, 1), .3)
put('fx', riser(1.7, 300, 12000), 8.1, .62)
for i in range(16): put('drm', crush(snare(.12), 5, 2), 8.75 + i * .0625, .12 + .025 * i)
g = np.random.default_rng(4)
for i in range(16): t = 9 + i * .05; put('fx', crush(pulse(F(38 + 12 * g.integers(1, 5) + g.integers(0, 7)), .04, .5), 1, int(g.integers(4, 40))) * .5, t, .35, g.uniform(-1, 1))
# ---- 10 the big bang, then resolution climbs
put('fx', impact(1.6), 10, 1.25, rev=.5); put('drm', kick(1.2, .6), 10, 1.1); put('bas', sub(26, 1.9, 2.4, .9), 10, .8)
for i in range(46): put('fx', blip(int(g.integers(70, 104)), .03), 10.02 + 1.1 * (i / 46) ** 1.6, .20 * (1 - i / 60), g.uniform(-1, 1), .4)
for k, (t, h, cut) in enumerate(((10.5, 24, 900), (10.75, 12, 1600), (11.0, 7, 2600), (11.25, 4, 4200), (11.5, 2, 7000), (11.75, 1, 12000))):   # same chord, 6 qualities: 8-bit -> hi-fi
    c = sup(DM[1:], .24, (cut, cut), r=.03); c = np.stack([crush(c[:, i], [2, 3, 4, 6, 9, 14][k], h) for i in (0, 1)], 1); put('mus', c, t, .9 + .1 * k, rev=.1 + .06 * k); put('fx', zap(50 + 6 * k, 74 + 6 * k, .1), t, .25, (-1) ** k * .6, .3); put('drm', kick(.8), t, .6)
put('fx', riser(.95, 400, 14000), 11.05, .6); 
# ---- 12-17 modern drop
put('fx', impact(1.35), 12, 1.05, rev=.4)
def drop(t0, bars, lead=True, dens=1):
    for b in range(int(bars * 4)):
        t = t0 + b * .5; ch, rt = CH[(b // 2) % 4 if bars > 3 else (b // 2) % 4]
        put('drm', kick(1.15), t, 1.0); b % 2 and put('drm', snare(), t, .85, rev=.18)
        for k in range(4): put('drm', hat(.05 + .09 * (k == 2)), t + k * .125, .30 if k == 2 else .17, .25 * (-1) ** k)
        put('mus', sup([n + 12 for n in ch[1:]], .47, (6500, 3500), r=.05), t, 1.15, rev=.12)
        for k, g_ in ((.0, .9), (.1875, .75), (.375, .85)): put('bas', filt(np.tanh((saw(F(rt), .16) + saw(F(rt) * 1.007, .16)) * 1.4), 900 + 500 * (k > 0)) * env(.16, .003, .03, 4), t + k, .42 * g_)
        put('bas', sub(rt - (0 if rt < 40 else 12), .46), t, .62)
        if lead: put('mus', filt(saw(F(MOT[b % 8]), .24) + pulse(F(MOT[b % 8]) * 1.003, .24, .3), 5200) * env(.24, .003, .06, 4), t, .13, .2, .5); put('mus', filt(saw(F(MOT[(b + 3) % 8] + 12), .12), 6000) * env(.12, .002, .04, 8), t + .25, .10, -.5, .5)
drop(12, 2.5)
for t in (12.35, 12.85, 13.3): put('fx', whoosh(.8, .5), t - .35, .55, rng.uniform(-.8, .8), .2)
put('fx', whoosh(1.0, .8), 13.2, .8, rev=.2); put('fx', impact(1.2), 14, .95, rev=.5); put('fx', whoosh(2.2, .25), 14.0, .5, .4, .4); put('fx', impact(.8), 14.75, .55, rev=.4); put('fx', riser(1.2, 300, 12000), 15.8, .55); put('fx', whoosh(.9, .75), 16.4, .7, -.3, .2)
# ---- 17-23 half-time, product
put('fx', impact(1.2), 17, .9, rev=.5)
for b in range(3): ch, rt = CH[[0, 1, 3][b]]; put('mus', sup([n for n in ch], 2.05, (500 + 200 * b, 1700 + 900 * b), a=.05, r=.2), 17 + 2 * b, 1.05, rev=.4); put('bas', sub(rt - 12 if rt > 33 else rt, 1.9, 2.2, .6), 17 + 2 * b, .85)
for b in range(12):
    t = 17 + b * .5
    if b % 4 == 0: put('drm', kick(1.2, .5), t, 1.0)
    if b % 4 == 2: put('drm', snare(.4), t, .8, rev=.4)
    if b % 4 == 3: put('drm', kick(.9), t + .25, .7)
    for k in range(4 if b < 8 else 8): put('drm', hat(.035), t + k * (.125 if b < 8 else .0625), .16 + .08 * (k % 2), .4 * (-1) ** k)
    for k in (0, .1875, .375): put('mus', filt(pulse(F(MOT[(b + int(k * 8)) % 8] + 12), .1, .25), 3500) * env(.1, .001, .04, 12), t + k, .10, .7 * (-1) ** b, .6)
put('fx', impact(.9), 18, .6, rev=.35); put('fx', whoosh(1.0, .6), 18.7, .5, .7, .3); put('drm', kick(.8), 20.25, .6); put('fx', zap(98, 74, .06), 20.25, .25, .4, .4); put('fx', impact(1.0), 20.5, .8, rev=.4); put('fx', riser(1.8, 250, 11000), 21.2, .6)
# ---- 23-26 every world at once
put('fx', impact(1.2), 23, .9, rev=.4); drop(23, 1.25, True)
for s in range(44): t = 23 + s * .0625; ch = CH[min(3, int((t - 23) // .7))][0]; put('mus', filt(pulse(F(ch[s % 5] + 24), .055, .25), 7000) * env(.055, .001, .02, 6), t, .10, np.sin(s) * .8, .35)
for i in range(24): t = 24.5 + 1.25 * (i / 24) ** .8; put('drm', snare(.12), t, .10 + .016 * i)
put('fx', riser(1.7, 200, 16000), 24.05, .85); put('fx', whoosh(1.6, .95), 24.25, .7, rev=.2)
for i in range(60): put('fx', blip(int(74 + 24 * i / 60 + g.integers(-3, 4)), .025), 24.5 + 1.28 * (i / 60) ** .7, .16, g.uniform(-1, 1), .4)
# ---- 26-30 mark
put('fx', impact(1.8), 26, 1.35, rev=.6); put('drm', kick(1.3, .6), 26, 1.1); put('bas', sub(26, 3.6, 2.4, .75), 26, .9); put('mus', sup([38, 50, 57, 62, 65, 69, 74], 3.9, (9000, 900), a=.004, r=1.4), 26, 1.7, rev=.5)
put('fx', impact(1.0), 27.5, .7, rev=.5); put('mus', sup([46, 58, 62, 65, 70], 2.4, (6000, 700), a=.004, r=1.3), 27.5, .9, rev=.5)
for i, m in enumerate(MOT[:4]): put('fx', blip(m, .14), 27.5 + i * .25, .32, (-1) ** i * .3, .7)
put('fx', blip(74, .16), 28.75, .5, rev=.9)
# ---- mix
t = np.arange(N + SR * 4) / SR; duck = np.ones_like(t)
for a, b, st in ((5, 9.7, .5), (12, 17, .5), (23, 25.4, .5)):
    for k in np.arange(a, b, st): m = (t >= k) & (t < k + st); duck[m] = np.minimum(duck[m], .28 + .72 * np.minimum(1, (t[m] - k) / .22) ** 1.4)
bus['mus'] *= duck[:, None]; bus['bas'] *= (.35 + .65 * duck)[:, None]
L = int(2.4 * SR); ir = rng.normal(size=(L, 2)) * np.exp(-np.arange(L) / SR * 2.9)[:, None]; ir = filt(filt(ir, 7000), 250, 'high'); ir /= np.sqrt((ir ** 2).sum(0)); rv = np.stack([fftconvolve(bus['rev'][:, c], ir[:, c])[:len(t)] for c in (0, 1)], 1)
mix = bus['mus'] * .95 + bus['drm'] * .72 + filt(bus['bas'], 28, 'high') * .56 + bus['fx'] * .72 + rv * .34
gate = np.ones_like(t); gate *= 1 - (.96 * ((t > 9.8) & (t < 9.995))) - (.96 * ((t > 25.8) & (t < 25.995))) * 1.; mix *= np.convolve(gate, np.ones(200) / 200, 'same')[:, None]
mix = mix[:N]; mix = filt(mix, 25, 'high'); mix = mix + .55 * filt(mix, 2200, 'high', 1); mix = np.tanh(mix / np.abs(mix).max() * 1.9); fade = np.minimum(1, (30 - t[:N]) / .8); mix *= fade[:, None]
sf.write(sys.argv[1], mix / np.abs(mix).max() * .89, SR, subtype='PCM_24')
r = [np.sqrt((mix[int(a * SR):int((a + 1) * SR)] ** 2).mean()) for a in range(30)]; print(' '.join(f'{20*np.log10(x+1e-6):.0f}' for x in r))
