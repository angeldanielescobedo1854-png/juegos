"""VERYON soundtrack: score + frame-locked sound design + voice. Writes audio/mix.wav (48 kHz)"""
import numpy as np, subprocess, os, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
SR = 48000; D = 35.0; N = int(SR*D); A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'audio')
rng = np.random.default_rng(7); F = lambda f: f/24.
def load(n): a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{A}/{n}', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32); return a.reshape(-1, 2).astype(float)
def tt(d): return np.arange(int(SR*d))/SR
def flt(x, lo=None, hi=None, o=2):
    if lo: x = sosfilt(butter(o, lo, 'highpass', fs=SR, output='sos'), x, axis=0)
    if hi: x = sosfilt(butter(o, hi, 'lowpass', fs=SR, output='sos'), x, axis=0)
    return x
def sweep_lp(x, f):                                       # time-varying one-pole x2
    y = np.zeros_like(x); a = 1-np.exp(-2*np.pi*np.asarray(f)/SR); s1 = s2 = 0.
    for i in range(len(x)): s1 += a[i]*(x[i]-s1); s2 += a[i]*(s1-s2); y[i] = s2
    return y
def env(n, at, rl): e = np.ones(n); a, r = int(at*SR), int(rl*SR); e[:a] = np.linspace(0, 1, a)**1.5; e[n-r:] *= np.linspace(1, 0, r)**1.5; return e
def pan(x, p): p = np.asarray(p); return np.stack([x*np.cos((p+1)*np.pi/4), x*np.sin((p+1)*np.pi/4)], -1)*1.2
bus = {k: np.zeros((N, 2)) for k in ('music', 'fx', 'low', 'vo')}
def put(b, x, t, g=1.):
    if x.ndim == 1: x = np.stack([x, x], -1)
    i = int(t*SR); s = max(0, -i); i = max(0, i); n = min(len(x)-s, N-i)
    if n > 0: bus[b][i:i+n] += g*x[s:s+n]
def ir(d, dec, lo, hi, seed): r = np.random.default_rng(seed); t = tt(d); return flt(r.normal(size=(len(t), 2))*np.exp(-t*6.9/dec)[:, None], lo, hi)
HALL = ir(4.5, 3.6, 120, 5200, 1); HALL /= np.sqrt((HALL**2).sum(0)); PLATE = ir(1.6, 1.1, 260, 7500, 2); PLATE /= np.sqrt((PLATE**2).sum(0))
def rev(x, h, w): x = np.stack([x, x], -1) if x.ndim == 1 else x; y = np.stack([fftconvolve(x[:, c], h[:, c]) for c in (0, 1)], -1); y *= w; y[:len(x)] += x; return y

# ---- instruments
def boom(d=3.5, f0=95, f1=31, drive=2.2):
    t = tt(d); f = f1+(f0-f1)*np.exp(-t*9); x = np.tanh(drive*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*1.5))
    n = flt(rng.normal(size=len(t)), 40, 900)*np.exp(-t*7)*.8; c = flt(rng.normal(size=len(t)), 1500, 9000)*np.exp(-t*60)*.35
    return x*env(len(t), .001, .6)+n+c
def braam(d, notes, g=1.):
    t = tt(d); x = 0
    for f in notes:
        for dt in (-.4, -.13, .1, .37): x = x+((f*2**(dt/12*.35)*t+rng.random()) % 1*2-1)
    x = np.tanh(x/len(notes)*.9); c = 180+2600*np.exp(-t*2.2)*np.minimum(1, t*18); return sweep_lp(x, c)*env(len(t), .015, d*.55)*g
def whoosh(d, pk, f0, f1, p0=-.8, p1=.8, res=False):
    t = tt(d); u = t/d; e = np.where(u < pk, (u/pk)**2.4, ((1-u)/(1-pk))**1.7); x = rng.normal(size=len(t)); f = f0*(f1/f0)**np.sin(np.pi*np.clip(u/pk/2, 0, 1)) if not res else f0*(f1/f0)**u
    y = sweep_lp(x, f)*3; y = flt(y, 90); return pan(y*e, np.linspace(p0, p1, len(t)))
def riser(d):
    t = tt(d); u = t/d; s = np.sin(2*np.pi*np.cumsum(110*2**(u*2.2))/SR)*.3+np.sin(2*np.pi*np.cumsum(165*2**(u*2.2))/SR)*.2
    return pan((sweep_lp(rng.normal(size=len(t)), 300*24**u)*.9+s)*u**2.6, .5*np.sin(t*9))
def ping(f, d=2.6, inh=(1, 2.76, 5.4, 8.93)):
    t = tt(d); return sum(np.sin(2*np.pi*f*k*t)*np.exp(-t*(2.2+k*1.6))/(1+i*1.3) for i, k in enumerate(inh))
def servo(d, a, b):
    t = tt(d); u = t/d; f = a+(b-a)*(3*u*u-2*u**3); p = 2*np.pi*np.cumsum(f)/SR; x = np.sin(p)+.5*np.sin(2.01*p)+.35*np.sign(np.sin(3*p))*.4; return flt(x, 200, 5000)*np.sin(np.pi*u)**.6*(.85+.15*np.sin(2*np.pi*47*t))
def tick(f=3200): t = tt(.09); return np.sin(2*np.pi*f*t)*np.exp(-t*90)+flt(rng.normal(size=len(t)), 2500)*np.exp(-t*200)*.6

# ---- 0-6 s: the machine breathes
t = tt(12.6); dr = sum(np.sin(2*np.pi*f*t+ph)*g for f, ph, g in ((36.7, 0, 1.), (36.9, 1, .7), (73.4, 2, .33), (110.1, .4, .10), (146.8, 1.4, .06))); put('low', dr*env(len(t), 1.6, 1.0)*(.75+.25*np.sin(2*np.pi*t/3-1.5)), 0, .16)
for t0, d, up in ((.05, 1.5, 1), (1.65, 1.5, 0), (3.2, 1.35, 1)):       # inhale / exhale / inhale
    tb = tt(d); u = tb/d; e = np.sin(np.pi*u)**1.6; f = (260+900*u) if up else (1100-820*u); n = sweep_lp(rng.normal(size=len(tb)), f)*4
    m = np.sin(2*np.pi*np.cumsum(58+(26 if up else -20)*u)/SR); gr = np.maximum(0, np.sin(2*np.pi*23*tb))**2; x = (flt(n, 120)*.55*(.7+.3*gr)+m*.35)*e; put('fx', rev(pan(x, .25*np.sin(tb*2)), PLATE, .25), t0, .30)
put('fx', rev(ping(1174.7), HALL, .9), F(24), .16); put('fx', rev(ping(587.3, 3.5), HALL, .9), F(24), .12); put('low', boom(3, 70, 32, 1.4), F(24), .34)
put('fx', whoosh(3.0, .6, 180, 1500, -.7, .7), F(30), .14)
put('fx', rev(servo(.95, 210, 690), PLATE, .3), F(86), .035)
for i in range(9): put('fx', rev(pan(tick(1900+170*i), (-1)**i*i/11), PLATE, .35), F(88+i*2.4), .055+.006*i)
put('low', boom(3.2, 110, 34), F(112), .50); put('fx', rev(ping(293.7, 2.4), HALL, .8), F(112), .13); put('fx', rev(flt(rng.normal(size=4800)*np.exp(-tt(.1)*60), 900, 6000), HALL, .8), F(112), .20)
put('fx', riser(1.3), 6-1.3, .26)
# ---- 6-12 s: studio pulse, D minor, 120 bpm
put('low', boom(3.5, 100, 36.7), 6.0, .62); put('fx', whoosh(1.6, .25, 500, 5000, .8, -.8), 5.75, .22)
for i in range(24):
    t0 = 6+i*.25; f = [73.4, 73.4, 73.4, 87.3, 73.4, 73.4, 65.4, 58.3][(i//3) % 8]; tb = tt(.30); s = ((f*tb) % 1*2-1)+((f*1.006*tb+.3) % 1*2-1)+1.2*np.sin(np.pi*f*2*tb); c = (240+1500*(i/24)**1.5)*np.exp(-tb*11)+90
    put('low', sweep_lp(np.tanh(s*.8), c)*env(len(tb), .003, .08), t0, (.16+.12*i/24)*(1 if i % 4 == 0 else .72))
arp = [587.3, 698.5, 880, 1174.7, 1046.5, 880, 698.5, 659.3]
for i in range(20): put('fx', rev(pan(ping(arp[i % 8]*(1 if i % 5 else 2), .9, (1, 2.0, 3.01)), .8*np.sin(i*1.9)), HALL, .75), 7+i*.25, .018+.0008*i)
put('fx', whoosh(1.5, .55, 300, 3200, -.9, .9), F(206)-.8, .20); put('low', boom(2, 85, 36), F(206), .28); put('fx', whoosh(1.4, .55, 300, 3600, .9, -.9), F(238)-.75, .20); put('low', boom(2.4, 95, 36), F(238), .42)
put('fx', riser(2.0), 10.0, .42)
# ---- 12-19 s: speed
t = tt(7.25); u = t/7; f = 330+520*np.minimum(1, u*1.05)+26*np.sin(t*2.1); p = 2*np.pi*np.cumsum(f)/SR; w = np.sin(p)*.5+np.sin(2*p+.4)*.28+np.sin(3.02*p)*.16+np.sin(5.01*p)*.07; put('fx', rev(pan(flt(w, 250, 6000)*env(len(t), .05, .3), .25*np.sin(t*1.3)), PLATE, .3), 12, .050)
r = flt(rng.normal(size=(len(t), 2)), 60, 480)*(.6+.4*u)[:, None]*env(len(t), .02, .25)[:, None]; put('fx', r, 12, .30); put('fx', flt(rng.normal(size=(len(t), 2)), 1500, 7000)*env(len(t), .3, .25)[:, None], 12, .020)
put('low', boom(3.8, 130, 32, 3.), 12, .85)
pl = np.arange(-150, 260, 34.)
for q in pl:                                              # each portal the car dives through
    fr = 288+q/2.35
    if 289 < fr < 398: put('fx', whoosh(.42, .5, 260, 2600, .7*(-1)**int(q/34), -.7*(-1)**int(q/34)), F(fr)-.21, .17)
for fr in (330, 366, 401): put('fx', whoosh(.9, .5, 260, 4200, -.9, .9), F(fr)-.45, .26); put('low', boom(1.8, 105, 38), F(fr), .40)
for i in range(18): put('fx', whoosh(.16, .5, 700, 2600, -.3, .3), F(402+i*2.98)-.08, .10)
put('low', boom(3, 105, 34), F(406), .5); put('fx', riser(2.2), F(456)-2.2, .50)
# ---- 19-27 s: air
put('low', boom(4, 90, 32), 19, .60); put('fx', rev(ping(440, 3), HALL, 1.), 19, .06); t = tt(8.2); wd = np.stack([sweep_lp(rng.normal(size=len(t)), 330+190*np.sin(t*.9+k)+90*np.sin(t*2.3+k)) for k in (0, 1.4)], -1); put('fx', wd*env(len(t), 1.2, 1.2)[:, None], 19, .30)
put('fx', whoosh(2.2, .5, 200, 1800, .8, -.8), F(520)-1.1, .17); put('low', boom(3, 90, 34), F(560), .46); put('fx', riser(2.4), 27.15-2.4, .52)
# ---- 27-35 s: the mark
put('low', boom(4, 120, 29, 2.8), 27.15, .85); put('fx', rev(ping(146.8, 4), HALL, 1.1), 27.2, .15); t = tt(2.2); mt = sum(np.sin(2*np.pi*f*t*(1+.004*np.sin(t*3)))*g for f, g in ((293.7, .5), (440.6, .4), (811, .22), (1204, .12))); put('fx', rev(pan(mt*np.sin(np.pi*t/2.2)**2, np.sin(t*2.5)), HALL, .8), 27.2, .045)
put('fx', whoosh(1.3, .7, 240, 4500, -.9, .9), F(704)-.92, .26); put('low', boom(3.5, 125, 31, 2.8), F(704), .80); put('fx', rev(braam(2.6, (36.7, 73.4, 110.)), HALL, .3), F(704), .24); put('fx', rev(ping(1174.7), HALL, 1.), F(704), .06)
put('low', boom(2.4, 95, 36), F(742), .34); put('fx', riser(1.7), 33-1.7, .42)
put('low', boom(4.5, 150, 27.5, 3.5), 33, 1.25); put('fx', rev(braam(2., (36.7, 55., 73.4, 146.8)), HALL, .7), 33, .40); put('fx', rev(flt(rng.normal(size=9600)*np.exp(-tt(.2)*30), 200, 5000), HALL, 1.2), 33, .30)

# ---- score, shifted one second so that its drop lands on the cut at 12.0 s
m = load('music.mp3'); m /= np.abs(m).max(); s = m[SR:SR+N].copy(); s = np.pad(s, ((0, N-len(s)), (0, 0)))
T = np.arange(N)/SR; g = np.interp(T, [0, 11.96, 12.0, 18.6, 19.0, 19.3, 21.0, 21.6, 26.4, 26.98, 27.12, 27.3, 29.2, 33.0, 34.6], [0, 0, .80, .84, .5, .42, .55, .74, .92, .70, .0, .72, .86, .95, .8])
lp = np.stack([sosfilt(butter(4, 420, 'lowpass', fs=SR, output='sos'), s[:, c]) for c in (0, 1)], -1); mx = np.interp(T, [18.9, 19.15, 20.2, 21.3], [0, 1, .9, 0])[:, None]; bus['music'] += (s*(1-mx)+lp*mx*1.5)*g[:, None]
# ---- voice (take B, word timings from the generator)
v = load('vo_b.mp3').mean(1); v = flt(v, 65); v /= np.abs(v).max()
LINES = [(.26, 3.45, 2.75), (4.53, 9.98, 6.45), (10.82, 15.05, 13.75), (16.02, 19.95, 21.75), (21.05, 22.45, 29.15), (22.58, 24.99, 30.45)]
def comp(x, th=.22, ra=3.5):
    e = np.sqrt(sosfilt(butter(1, 14, 'lowpass', fs=SR, output='sos'), x**2).clip(1e-9)); return x*np.minimum(1, (th/e)**(1-1/ra))
v = comp(v); v = v+.45*flt(v, None, 170)+.30*flt(v, 3200); v /= np.abs(v).max()
for a, b, t0 in LINES:
    c = v[int(a*SR):int(b*SR)].copy(); k = int(.02*SR); c[:k] *= np.linspace(0, 1, k); k = int(.06*SR); c[-k:] *= np.linspace(1, 0, k); put('vo', rev(c, PLATE, .10), t0, .80); put('vo', rev(c, HALL, .16)[:, :]-0, t0, .10)
# ---- duck, glue, limit
vo = np.sqrt(sosfilt(butter(1, 5, 'lowpass', fs=SR, output='sos'), (bus['vo']**2).mean(1)).clip(0)); dk = 1-.52*np.clip(vo/.09, 0, 1)
# the bed gives way mostly where speech lives (above 450 Hz), so the impacts keep their weight under the voice
look = int(.06*SR); vf = np.clip(np.roll(vo, -look)/.05, 0, 1); sc = (1-.80*vf)[:, None]
for k in ('music', 'fx'): lo_ = flt(bus[k], None, 450); bus[k] = lo_+(bus[k]-lo_)*sc
lo_ = flt(bus['low'], None, 300); bus['low'] = lo_+(bus['low']-lo_)*sc
mix = bus['music']*.62*dk[:, None]+bus['fx']*(.25+.75*dk)[:, None]+bus['low']*np.interp(T, [0, 5.9, 6, 11.9, 12, 35], [.24, .26, .30, .34, .42, .42])[:, None]*(.35+.65*dk)[:, None]+bus['vo']*1.22
mix = flt(mix, 24); mix *= np.interp(T, [0, .05, 34.2, 34.98], [0, 1, 1, 0])[:, None]; mix = np.tanh(mix*1.0)
sf.write(f'{A}/mix_raw.wav', mix, SR, subtype='PCM_24')
import re
L = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', subprocess.run(['ffmpeg', '-hide_banner', '-i', f'{A}/mix_raw.wav', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr)[-1])
# static gain + true-peak style limiter: keeps the quiet opening quiet
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{A}/mix_raw.wav', '-af', f'volume={-14.5-L:.2f}dB,aresample=192000,alimiter=limit=0.86:attack=3:release=80:level=0,aresample=48000,apad=whole_dur=35,atrim=0:35', '-c:a', 'pcm_s24le', f'{A}/mix.wav'])
os.remove(f'{A}/mix_raw.wav')
bnd = lambda x: np.sqrt((flt(x.mean(1), 900, 5000)**2)); vb, ob = bnd(bus['vo']*1.22), bnd(mix-bus['vo']*1.22)
for a, b, t0 in LINES: i, j = int(t0*SR), int((t0+b-a)*SR); print('voice over bed, 0.9-5 kHz: %+.1f dB' % (20*np.log10(np.sqrt((vb[i:j]**2).mean()/(ob[i:j]**2).mean()))))
for k in bus: print(k, 'rms %.3f' % np.sqrt((bus[k]**2).mean()))
print('per second dB', [round(20*np.log10(np.sqrt((mix[i*SR:(i+1)*SR]**2).mean())+1e-6)) for i in range(35)]); print('voice dB', [round(20*np.log10(np.sqrt((bus['vo'][i*SR:(i+1)*SR]**2).mean())+1e-6)) for i in range(35)])
