// Entradas reales de mando Bluetooth (Gamepad API) + teclado de respaldo en PC.
import { S } from '../core/settings.js';
import { clamp, damp } from '../core/math.js';
const STD = { throttle: { b: 7 }, brake: { b: 6 }, steer: { a: 0 } };
export const BTN = { A: 0, B: 1, X: 2, Y: 3, LB: 4, RB: 5, SELECT: 8, START: 9, R3: 11, UP: 12, DOWN: 13, LEFT: 14, RIGHT: 15 };
export class Input {
  constructor() {
    this.throttle = this.brake = this.steer = this.rawSteer = 0; this.name = null; this.std = true; this.down = {}; this.hit = {}; this.keys = {}; this.navT = 0; this.nav = { x: 0, y: 0 }; this.lookX = this.lookY = 0; this.kb = { t: 0, b: 0, s: 0 };
    addEventListener('gamepadconnected', e => { this.idx = e.gamepad.index; this.rest = null; }); addEventListener('gamepaddisconnected', e => { if (e.gamepad.index === this.idx) { this.idx = null; this.name = null; } });
    addEventListener('keydown', e => { if (!e.repeat) this.keys[e.code] = 1; if (/Arrow|Space/.test(e.code)) e.preventDefault(); }); addEventListener('keyup', e => { delete this.keys[e.code]; }); addEventListener('blur', () => { this.keys = {}; });
  }
  /** En la app Android el mando llega por el puente nativo, ya en disposición estándar. */
  native() { const s = window.AndroidVR.pad(); if (!s) return null; const v = s.split(','), n = v.slice(0, 21).map(Number); return { id: v[21] || 'Mando', index: 0, connected: true, mapping: 'standard', axes: n.slice(0, 4), buttons: n.slice(4).map(x => ({ value: x, pressed: x > .5 })) }; }
  pad() { if (window.AndroidVR?.pad) return this.native(); let l = []; try { l = navigator.getGamepads?.() || []; } catch { return null; } const c = l[this.idx]; if (c?.connected) return c; for (const p of l) if (p?.connected && p.axes.length >= 2) { this.idx = p.index; this.rest = null; return p; } return null; }
  /** Lee un control asignado: {b:índice} botón analógico o {a:índice,inv,rest} eje. Devuelve 0..1 en gatillos. */
  read(p, m, trig) {
    if (m.b != null) { const b = p.buttons[m.b]; return b ? Math.max(b.value, b.pressed && b.value === 0 ? 1 : 0) : 0; }
    let v = p.axes[m.a] ?? 0; if (!trig) return m.inv ? -v : v; const r = m.rest ?? 0, e = m.end ?? 1; return clamp((v - r) / ((e - r) || 1), 0, 1);
  }
  /** Giro del mando como volante (sensor de movimiento, vía app Android): -1..1, o null si el mando no lo tiene.
   *  Solo usa la gravedad sobre el eje izquierda-derecha: vale con el mando plano o de frente. */
  tilt(dt) {
    const s = S.pad.tilt && window.AndroidVR?.tilt?.(); if (!s) { this.roll = null; return null; } const v = s.split(',').map(Number), n = Math.hypot(v[0], v[1], v[2]); if (!(n > 1)) return this.roll == null ? null : this.tiltOut;
    const a = Math.asin(clamp(-v[0] / n, -1, 1)) * 57.2958; this.roll = this.roll == null ? a : damp(this.roll, a, 9 + Math.min(30, Math.abs(a - this.roll) * 1.6), dt);
    const d = (this.roll - S.pad.tiltZero) * (S.pad.tiltInv ? -1 : 1), z = 1.5, k = clamp((Math.abs(d) - z) / (S.pad.tiltMax - z), 0, 1); return this.tiltOut = Math.sign(d) * Math.pow(k, 1.25);
  }
  /** Por qué no hay giro del mando, en palabras para la persona. */
  tiltWhy() {
    if (this.hasTilt) return 'Funciona'; if (!this.name) return 'Conecta el mando'; const n = window.AndroidVR; if (!n?.tilt) return 'Solo en la app'; const w = n.tiltInfo?.() || 'sin sensor';
    return w.startsWith('android') ? `Requiere Android 12 (tienes ${w.slice(8)})` : w === 'sin sensor' ? 'El mando no da su giro' : w === 'sin datos' ? 'Sensor sin datos' : w === 'error' ? 'Error del sensor' : 'Buscando sensor';
  }
  map() { return { ...STD, ...(S.pad.map || {}) }; }
  update(dt) {
    const p = this.pad(), k = this.keys, now = {}; this.hit = {}; let t = 0, b = 0, s = 0, nx = 0, ny = 0; this.lookX = this.lookY = 0;
    this.p = p; this.name = p ? p.id.replace(/\s*\(.*?(vendor|standard).*$/i, '').trim() || 'Mando' : null;
    if (p) {
      this.std = p.mapping === 'standard'; const m = this.map(); if (!this.rest) this.rest = { a: [...p.axes], b: p.buttons.map(x => x.value) };
      t = this.read(p, m.throttle, true); b = this.read(p, m.brake, true); s = this.read(p, m.steer);
      if (!this.std && !S.pad.map && p.buttons.length < 8) { t = Math.max(t, clamp((p.axes[5] ?? -1) * .5 + .5, 0, 1)); b = Math.max(b, clamp((p.axes[4] ?? -1) * .5 + .5, 0, 1)); }
      if (S.pad.swapTriggers) [t, b] = [b, t];
      p.buttons.forEach((x, i) => { if (x.pressed || x.value > .6) now[i] = 1; });
      nx = Math.abs(s) > .55 ? Math.sign(s) : 0; const y = p.axes[1] || 0; ny = Math.abs(y) > .55 ? Math.sign(y) : 0; if (now[14]) nx = -1; if (now[15]) nx = 1; if (now[12]) ny = -1; if (now[13]) ny = 1;
      const dz = v => Math.abs(v) < .15 ? 0 : v; this.lookX = dz(p.axes[2] || 0); this.lookY = dz(p.axes[3] || 0);
    }
    const dz = S.pad.deadzone, a = Math.abs(s); this.rawSteer = a < dz ? 0 : Math.sign(s) * Math.pow((a - dz) / (1 - dz), S.pad.linearity) * S.pad.steerGain;
    const g = p ? this.tilt(dt) : null; this.hasTilt = g != null; if (g != null && a < Math.max(dz, .15)) this.rawSteer = g; // el stick manda si se usa
    // teclado (pruebas en PC)
    const K = this.kb; K.t = damp(K.t, k.KeyW || k.ArrowUp ? 1 : 0, 6, dt); K.b = damp(K.b, k.KeyS || k.ArrowDown ? 1 : 0, 8, dt); K.s = damp(K.s, (k.KeyD || k.ArrowRight ? 1 : 0) - (k.KeyA || k.ArrowLeft ? 1 : 0), 5, dt);
    this.throttle = clamp(Math.max(t < .02 ? 0 : t, K.t > .02 ? K.t : 0), 0, 1); this.brake = clamp(Math.max(b < .02 ? 0 : b, K.b > .02 ? K.b : 0), 0, 1); this.rawSteer = clamp(this.rawSteer + (Math.abs(K.s) > .01 ? K.s : 0), -1, 1);
    const kk = { Space: 0, Enter: 0, KeyB: 1, KeyX: 2, KeyY: 3, KeyQ: 4, KeyE: 5, KeyC: 8, Escape: 9 }; for (const c in kk) if (k[c]) now[kk[c]] = 1;
    if (k.ArrowUp) ny = -1; if (k.ArrowDown) ny = 1; if (k.ArrowLeft) nx = -1; if (k.ArrowRight) nx = 1;
    for (const i in now) if (!this.down[i]) this.hit[i] = 1; this.down = now;
    // navegación con repetición
    this.nav.x = this.nav.y = 0; if (nx || ny) { if (this.navT <= 0) { this.nav.x = nx; this.nav.y = nx ? 0 : ny; this.navT = this.navHeld ? .13 : .38; this.navHeld = true; } this.navT -= dt; } else { this.navT = 0; this.navHeld = false; }
  }
  /** Asignación: detecta qué botón o eje se mueve respecto al reposo. */
  detect(kind) {
    const p = this.p; if (!p || !this.cap) return null; let best = null, m = .55; p.axes.forEach((v, i) => { const d = Math.abs(v - this.cap.a[i]); if (d > m) { m = d; best = kind === 'steer' ? { a: i, inv: v < this.cap.a[i] } : { a: i, rest: this.cap.a[i], end: Math.sign(v - this.cap.a[i]) }; } });
    if (kind !== 'steer') p.buttons.forEach((b, i) => { if (Math.abs(b.value - this.cap.b[i]) > m) { m = b.value; best = { b: i }; } }); return best;
  }
  beginCapture() { const p = this.p; this.cap = p ? { a: [...p.axes], b: p.buttons.map(x => x.value) } : null; return !!p; }
  rumble(strong, weak, ms) { if (!S.pad.vibration) return; const t = performance.now(); if (t < (this.rt || 0)) return; this.rt = t + ms * .7; if (window.AndroidVR?.rumble) { window.AndroidVR.rumble(clamp(Math.max(strong, weak), 0, 1), ms | 0); return; } const v = this.p?.vibrationActuator; try { if (v?.playEffect) v.playEffect('dual-rumble', { duration: ms, strongMagnitude: clamp(strong, 0, 1), weakMagnitude: clamp(weak, 0, 1) })?.catch?.(() => { }); } catch { /* mando sin vibración */ } }
}
