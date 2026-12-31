// Motor: tomas en bucle a distintas RPM, mezcladas según giro y carga (con respaldo sintetizado mientras cargan). Neumáticos, viento, lluvia, impactos y túnel sintetizados.
import { clamp } from '../core/math.js';
// rpm a las que suena cada toma a velocidad normal
const LOOP = { v8: [3.56875283446712, 3.6336961451247167, 3.6193197278911566, 3.5890476190476193], tt: [3.5683673469387753, 3.6259183673469386, 3.616530612244898] };
const BANK = { v8: [936, 1610, 4734, 8566], tt: [841, 1865, 4101] }, PRE = .1;
export class Sound {
  start(vol) {
    if (this.c) { this.c.resume(); return; } const C = window.AudioContext || window.webkitAudioContext; if (!C) return; const c = this.c = new C({ latencyHint: 'interactive' }), sr = c.sampleRate; const G = (v, to) => { const g = c.createGain(); g.gain.value = v; g.connect(to); return g; };
    this.master = G(vol, c.destination); const comp = c.createDynamicsCompressor(); comp.connect(this.master); this.bus = G(1, comp); const ir = c.createBuffer(2, sr * 1.6, sr); for (let k = 0; k < 2; k++) { const d = ir.getChannelData(k); for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * Math.exp(-i / sr * 3.6); } const cv = c.createConvolver(); cv.buffer = ir; cv.connect(comp); this.rev = G(0, cv); this.bus.connect(this.rev);
    this.lp = c.createBiquadFilter(); this.lp.type = 'lowpass'; this.lp.frequency.value = 900; this.lp.Q.value = .6; this.eng = G(0, this.bus); this.lp.connect(this.eng);
    // cada capa: ciclos completos de un V8 (órdenes 0.5 …) con irregularidad por cilindro
    this.layers = [[1400, 1.15, .10], [3400, .82, .14], [6800, .60, .20]].map(([rpm, tilt, nz], L) => { const cyc = 24, len = Math.round(sr * 120 / rpm) * cyc, b = c.createBuffer(1, len, sr), d = b.getChannelData(0), per = len / cyc, ph = []; for (let o = 1; o <= 64; o++) ph.push(Math.random() * 6.283); const amp = [], jit = Array.from({ length: cyc * 8 }, () => .82 + Math.random() * .36); for (let o = 1; o <= 64; o++) { const ord = o / 2; let a = Math.pow(ord, -tilt) * (o % 8 === 0 ? 1.25 : o % 4 === 0 ? .7 : o % 2 === 0 ? .22 : .10); amp.push(a); } const cycle = new Float32Array(Math.ceil(per) + 1); for (let i = 0; i < cycle.length; i++) { let s = 0; for (let o = 1; o <= 64; o++) s += amp[o - 1] * Math.sin(6.283185 * o * i / per + ph[o - 1]); cycle[i] = s; } let n = 0, mx = 0; for (let i = 0; i < len; i++) { const q = i % per, f = i / per * 8, e = f - Math.floor(f); n = n * .6 + (Math.random() * 2 - 1) * .4; d[i] = Math.tanh((cycle[Math.floor(q)] + n * nz * 6 * Math.exp(-e * 5)) * jit[Math.floor(f) % jit.length] * .55); mx = Math.max(mx, Math.abs(d[i])); } for (let i = 0; i < 400; i++) { const k = i / 400; d[len - 400 + i] = d[len - 400 + i] * (1 - k) + d[i] * k * 0 + d[len - 400 + i] * k * .98; } const s = c.createBufferSource(); s.buffer = b; s.loop = true; const g = G(0, this.lp); s.connect(g); s.start(); return { rpm, s, g }; });
    const nb = c.createBuffer(1, sr * 3, sr), nd = nb.getChannelData(0); for (let i = 0; i < nd.length; i++) nd[i] = Math.random() * 2 - 1; const noise = (type, f, q, to = this.bus) => { const s = c.createBufferSource(); s.buffer = nb; s.loop = true; const b = c.createBiquadFilter(); b.type = type; b.frequency.value = f; b.Q.value = q; const g = G(0, to); s.connect(b); b.connect(g); s.start(0, Math.random() * 2); return { b, g, s }; };
    this.wind = noise('lowpass', 500, .3); this.roll = noise('lowpass', 180, .5); this.skid = noise('bandpass', 950, 5); this.skid2 = noise('bandpass', 1500, 9); this.rain = noise('highpass', 2600, .3); this.nb = nb;
  }
  /** Carga las tomas del motor; el archivo repite el bucle por ambos extremos, así que el corte es continuo aunque el decodificador añada silencio. */
  async load(id) {
    this.bank = id; const c = this.c, L = await Promise.all(BANK[id].map(async (rpm, i) => { const a = await (await fetch(new URL(`../../assets/audio/${id}_${i}.mp3`, import.meta.url))).arrayBuffer(); return { rpm, b: await c.decodeAudioData(a) }; }));
    if (this.bank !== id) return; for (const l of this.smp || []) { l.g.gain.setTargetAtTime(0, c.currentTime, .05); l.s.stop(c.currentTime + .4); }
    this.smp = L.map(({ rpm, b }, i) => { const s = c.createBufferSource(), g = c.createGain(); s.buffer = b; s.loop = true; s.loopStart = PRE; s.loopEnd = PRE + LOOP[id][i]; g.gain.value = 0; s.connect(g); g.connect(this.lp); s.start(0, PRE + Math.random()); return { rpm, s, g }; });
  }
  /** Ráfaga de ruido filtrado: petardeo del escape al soltar, válvula de descarga del turbo. */
  puff(f, q, v, d, type = 'bandpass') { const c = this.c, s = c.createBufferSource(), b = c.createBiquadFilter(), g = c.createGain(), t = c.currentTime; s.buffer = this.nb; b.type = type; b.frequency.value = f; b.Q.value = q; g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(.0008, t + d); s.connect(b); b.connect(g); g.connect(this.bus); s.start(t, Math.random() * 2, d); }
  engine(v, ext, t, S, rpm) {
    const id = v.sp.snd; if (this.bank !== id) this.load(id).catch(() => { }); const load = v.thr * (v.on ? 1 : 0) * (v.shiftT > 0 ? .15 : 1), L = this.smp, k = rpm / v.sp.red;
    // irregularidad natural: más en ralentí
    const jit = 1 + (Math.sin(t * 7.3) + Math.sin(t * 11.9 + 1)) * (rpm < v.sp.idle * 1.4 ? .006 : .0016);
    if (L) { for (const l of this.layers) S(l.g.gain, 0); let i = 0; while (i < L.length - 2 && rpm > L[i + 1].rpm) i++; const x = clamp(Math.log(rpm / L[i].rpm) / Math.log(L[i + 1].rpm / L[i].rpm), 0, 1), m = clamp((x - .2) / .6, 0, 1); L.forEach((l, j) => { S(l.s.playbackRate, clamp(rpm * jit / l.rpm, .2, 2.6), .02); S(l.g.gain, j === i ? Math.cos(m * 1.5708) : j === i + 1 ? Math.sin(m * 1.5708) : 0); }); }
    else { for (const l of this.layers) S(l.s.playbackRate, clamp(rpm / l.rpm, .1, 3), .025); const a = clamp((rpm - 1700) / 1900, 0, 1), b = clamp((rpm - 4200) / 2400, 0, 1); S(this.layers[0].g.gain, 1 - a); S(this.layers[1].g.gain, a * (1 - b)); S(this.layers[2].g.gain, b * .9); }
    S(this.lp.frequency, (ext ? 2600 : 1100) + load * (ext ? 9000 : 5200) + k * 2600); S(this.eng.gain, v.rpm < 120 ? 0 : (.34 + .62 * load + .34 * k) * (ext ? 1.15 : 1), load > (this.ld || 0) ? .03 : .07);
    // al soltar a altas vueltas: petardeo; en el turbo, además, la válvula de descarga
    if ((this.ld || 0) > .55 && load < .3 && k > .45) { this.pop = t + .9; if (id === 'tt') this.puff(3400, 1.2, .16, .34); } this.ld = load + ((this.ld || 0) - load) * .8;
    if (t < (this.pop || 0) && load < .2 && Math.random() < .13) this.puff(180 + Math.random() * 260, 1.1, (ext ? .8 : .45) * (.4 + Math.random() * .6), .05 + Math.random() * .06);
  }
  vol(v) { this.master?.gain.setTargetAtTime(v, this.c.currentTime, .05); }
  /** Tono de muestra al ajustar el volumen: va directo a la salida porque en los menús el resto está en silencio. */
  sample(v) { const c = this.c; if (!c || v <= 0) return; const o = c.createOscillator(), g = c.createGain(), t = c.currentTime; o.frequency.value = 660; g.gain.setValueAtTime(.35 * v, t); g.gain.exponentialRampToValueAtTime(.0008, t + .16); o.connect(g); g.connect(c.destination); o.start(t); o.stop(t + .18); }
  pause(p) { if (this.c) p ? this.c.suspend() : this.c.resume(); }
  hit(v) { const c = this.c; if (!c) return; const s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain(); s.buffer = this.nb; f.type = 'lowpass'; f.frequency.value = 260 + v * 90; const t = c.currentTime; g.gain.setValueAtTime(clamp(v / 9, .08, 1.1), t); g.gain.exponentialRampToValueAtTime(.001, t + .16 + v * .02); s.connect(f); f.connect(g); g.connect(this.bus); s.start(t, Math.random() * 2, .7); }
  tick() { const c = this.c; if (!c) return; const o = c.createOscillator(), g = c.createGain(), t = c.currentTime; o.frequency.value = 1900; g.gain.setValueAtTime(.05, t); g.gain.exponentialRampToValueAtTime(.0008, t + .03); o.connect(g); g.connect(this.bus); o.start(t); o.stop(t + .04); }
  update(v, rain, tunnel, ext) {
    const c = this.c; if (!c) return; const t = c.currentTime, S = (p, x, k = .04) => p.setTargetAtTime(x, t, k), rpm = Math.max(v.rpm, 60); this.engine(v, ext, t, S, rpm);
    const k = v.kmh / 200; S(this.wind.g.gain, Math.min(.55, k * k * .30)); S(this.wind.b.frequency, 260 + k * 900); const sf = v.wheels.reduce((m, w) => m + (w.surf === 'asfalto' || w.surf === 'acera' ? 0 : .25), 0); S(this.roll.g.gain, Math.min(.8, k * .55 + sf * Math.min(1, v.kmh / 40) * .8)); S(this.roll.b.frequency, 150 + k * 160 + sf * 500); let sl = 0; for (const w of v.wheels) if (w.contact && w.surf === 'asfalto') sl = Math.max(sl, w.slip * Math.min(1, w.load / 2500)); if (v.kmh < 4 && v.wheels[2].sr < .3) sl = 0; const q = clamp(sl * .5, 0, 1) * (1 - v.wet * .7); S(this.skid.g.gain, q * .55, .06); S(this.skid2.g.gain, q * .32, .06); S(this.skid.b.frequency, 820 + 240 * q + Math.sin(t * 13) * 30); S(this.rain.g.gain, rain * (.07 + k * .06) * (1 - tunnel)); S(this.rev.gain, tunnel * .55, .15);
  }
}
