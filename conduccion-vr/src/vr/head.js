// Seguimiento de cabeza con los sensores del teléfono.
// Fuentes por prioridad: puente nativo de la app Android → RelativeOrientationSensor → deviceorientation.
import * as THREE from 'three';
import { S } from '../core/settings.js';
const X90 = new THREE.Quaternion(-Math.SQRT1_2, 0, 0, Math.SQRT1_2), Z = new THREE.Vector3(0, 0, 1), Y = new THREE.Vector3(0, 1, 0);
export class HeadTracker {
  constructor(el) {
    this.src = 'ninguno'; this.last = -1e9; this.raw = new THREE.Quaternion(); this.prev = new THREE.Quaternion(); this.f = new THREE.Quaternion(); this.out = new THREE.Quaternion();
    this.w = new THREE.Vector3(); this.off = new THREE.Quaternion(); this.need = true; this.look = { x: 0, y: 0 }; this.t = 0; this.fresh = false; this.settle = 0;
    this.e = new THREE.Euler(); this.q = new THREE.Quaternion(); this.a = new THREE.Vector3();
    // Sin sensores (PC): arrastrar con el ratón/dedo
    let d = null; el.addEventListener('pointerdown', e => { d = [e.clientX, e.clientY]; });
    addEventListener('pointermove', e => { if (d && !this.active) { this.look.x -= (e.clientX - d[0]) * .004; this.look.y = Math.max(-1.3, Math.min(1.3, this.look.y - (e.clientY - d[1]) * .004)); d = [e.clientX, e.clientY]; } });
    addEventListener('pointerup', () => { d = null; });
  }
  get active() { return performance.now() - this.last < 1500; }
  /** Debe llamarse desde un gesto del usuario. */
  async start() {
    if (this.started) return; this.started = true;
    if (window.AndroidVR?.quat) { this.src = 'nativo'; window.AndroidVR.start?.(); return; }
    // dentro de un artefacto de claude.ai el movimiento se pide con su propio permiso
    try { const P = await Promise.race([window.claude?.use?.('permissions'), new Promise(r => setTimeout(r, 1500))]); await P?.request?.(['motion']); } catch { /* sin permiso */ }
    const D = window.DeviceOrientationEvent; try { if (D?.requestPermission) await D.requestPermission(); } catch { /* el usuario puede negarlo */ }
    addEventListener('deviceorientation', e => { if (e.alpha == null || this.src === 'sensor') return; this.src = 'orientación';
      const r = Math.PI / 180; this.push(this.q.setFromEuler(this.e.set(e.beta * r, e.alpha * r, -e.gamma * r, 'YXZ')).multiply(X90), e.timeStamp); });
    try {
      const s = new RelativeOrientationSensor({ frequency: 60, referenceFrame: 'device' });
      s.addEventListener('reading', () => { this.src = 'sensor'; const v = s.quaternion; this.push(this.q.set(v[0], v[1], v[2], v[3]).premultiply(X90), s.timestamp); });
      s.addEventListener('error', () => { }); s.start();
    } catch { /* API no disponible: queda deviceorientation */ }
  }
  angle() { if (window.AndroidVR?.angle) return window.AndroidVR.angle() * Math.PI / 180; return ((screen.orientation?.angle ?? window.orientation) || 0) * Math.PI / 180; }
  push(q, t) {
    q.multiply(_z.setFromAxisAngle(Z, -this.angle())); const now = performance.now(), dt = Math.min(.1, Math.max(.004, ((t || now) - this.t) / 1000)); this.t = t || now;
    if (q.dot(this.raw) < 0) q.set(-q.x, -q.y, -q.z, -q.w);
    // velocidad angular local para predecir la pose y compensar la latencia de pantalla
    _d.copy(this.raw).invert().multiply(q); const s = 2 / dt; this.w.lerp(_v.set(_d.x * s, _d.y * s, _d.z * s), .5);
    if (this.active === false) { this.f.copy(q); this.w.set(0, 0, 0); this.settle = 0; }
    this.raw.copy(q); this.last = now; if (++this.settle === 8 && this.need) this.recenter();
  }
  recenter() { this.need = false; this.look.x = this.look.y = 0; const v = _v.set(0, 0, -1).applyQuaternion(this.raw); if (Math.hypot(v.x, v.z) < .2) v.set(0, 1, 0).applyQuaternion(this.raw); this.off.setFromAxisAngle(Y, -Math.atan2(-v.x, -v.z)); }
  update(dt) {
    const n = window.AndroidVR; if (this.started && n?.quat) { const s = n.quat(); if (s && s !== this.ns) { this.ns = s; const v = s.split(',').map(Number); if (v.length >= 4 && v.every(isFinite)) this.push(this.q.set(v[0], v[1], v[2], v[3]).premultiply(X90), performance.now()); } }
    if (this.active) {
      const sp = this.w.length(), pred = .028 * S.vr.headAmp; _d.identity(); if (sp > .02) _d.setFromAxisAngle(_v.copy(this.w).divideScalar(sp), Math.min(sp, 8) * pred);
      _t.copy(this.raw).multiply(_d); const ang = this.f.angleTo(_t); // filtro adaptativo: quieto = suave, rápido = inmediato
      const k = 60 * (1 - S.vr.smooth * .85) + ang * 1400; this.f.slerp(_t, 1 - Math.exp(-k * dt)); this.out.copy(this.off).multiply(this.f);
    } else this.out.setFromEuler(this.e.set(this.look.y, this.look.x, 0, 'YXZ'));
    return this.out;
  }
}
const _z = new THREE.Quaternion(), _d = new THREE.Quaternion(), _t = new THREE.Quaternion(), _v = new THREE.Vector3();
