// Menú en el espacio 3D: navegación con mando, mirada + toque, o toque directo.
import * as THREE from 'three';
const W = 1024, H = 1024, TOP = 214, ROW = 92, PAD = 64; const F = (w, s) => `${w} ${s}px Saira,sans-serif`;
export class Menu {
  constructor(pages) {
    const c = this.c = document.createElement('canvas'); c.width = W; c.height = H; this.g = c.getContext('2d'); this.t = new THREE.CanvasTexture(c); this.t.colorSpace = THREE.SRGBColorSpace; this.t.anisotropy = 8;
    this.mesh = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 1.5), new THREE.MeshBasicMaterial({ map: this.t, transparent: true, toneMapped: false, depthTest: false, depthWrite: false })); this.mesh.renderOrder = 90; this.mesh.frustumCulled = false;
    this.pages = pages; this.stack = []; this.i = 0; this.ray = new THREE.Raycaster(); this.dirty = true; this.sig = '';
    this.dot = new THREE.Mesh(new THREE.RingGeometry(.007, .013, 24), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: .9, depthTest: false, depthWrite: false, toneMapped: false })); this.dot.renderOrder = 95; this.dot.frustumCulled = false; this.dot.position.z = -1.6;
  }
  get open() { return this.stack.length > 0; }
  show(p) { this.stack = [[p, 0]]; this.i = 0; this.scroll = 0; this.dirty = true; this.skip(1, true); }
  close() { this.stack = []; }
  push(p) { this.stack[this.stack.length - 1][1] = this.i; this.stack.push([p, 0]); this.i = 0; this.dirty = true; this.skip(1, true); }
  back() { if (this.stack.length > 1) { this.stack.pop(); this.i = this.stack[this.stack.length - 1][1]; this.dirty = true; return true; } return false; }
  page() { const p = this.stack[this.stack.length - 1]; return p && this.pages[p[0]](); }
  skip(d, stay) { const l = this.page().items; if (!stay) this.i = (this.i + d + l.length) % l.length; for (let n = 0; n < l.length && l[this.i]?.info; n++) this.i = (this.i + d + l.length) % l.length; }
  change(it, d) { if (it.opts) { const n = it.opts.length, i = Math.max(0, it.opts.findIndex(o => o[0] === it.get())); it.set(it.opts[(i + d + n) % n][0]); } else if (it.step) it.set(Math.round(Math.min(it.max, Math.max(it.min, it.get() + d * it.step)) * 1000) / 1000); else return; this.dirty = true; }
  /** Sin dirección (botón A), al llegar al máximo vuelve al mínimo: así todo ajuste se puede bajar */
  activate(it, x = 0) { if (!it || it.info) return; if (it.go) this.push(it.go); else if (it.act) it.act(); else if (!x && it.step && it.get() >= it.max - 1e-6) it.set(it.min); else this.change(it, x || 1); this.dirty = true; }
  update(input, cam, dt) {
    if (!this.open) return; const P = this.page(), l = P.items; if (this.i >= l.length) this.i = 0;
    if (input.nav.y) { this.skip(input.nav.y); this.dirty = true; } if (input.nav.x) this.change(l[this.i], input.nav.x); if (input.hit[4]) this.change(l[this.i], -1); if (input.hit[5]) this.change(l[this.i], 1); if (input.hit[0]) this.activate(l[this.i], this.side(l[this.i], this.gz === this.i ? this.gx : 0)); if (input.hit[1] && !this.back()) P.onBack?.(); if (!this.open) return;
    // mirada: sólo toma el foco cuando se desplaza de una fila a otra
    this.ray.ray.origin.setFromMatrixPosition(cam); this.ray.ray.direction.set(0, 0, -1).transformDirection(cam); const h = this.hitRow(this.ray), k = h ? h.i : -1; this.gx = h ? h.x : 0; if (k !== this.gz) { this.gz = k; if (k >= 0 && l[k] && !l[k].info) { this.i = k; this.dirty = true; } }
    if (!this.open) return; const s = this.page().items.map(i => (i.val ? i.val() : '') + '|' + (i.info ? i.label : '')).join(); if (s !== this.sig) { this.sig = s; this.dirty = true; } if (this.dirty) { this.dirty = false; this.draw(this.page()); }
  }
  hitRow(ray) { this.mesh.updateWorldMatrix(true, false); const h = ray.intersectObject(this.mesh)[0]; if (!h) return null; const x = h.uv.x * W, y = (1 - h.uv.y) * H, i = Math.floor((y - TOP) / this.row()) + this.first(); const n = this.page().items.length; return y < TOP || i >= n || i < 0 ? null : { i, x }; }
  /** Lado de la fila al que se apunta: ‹ baja, › sube, el resto no fija dirección */
  side(it, x) { return !it || !(it.opts || it.step) || x < W * .5 ? 0 : x < W * .75 ? -1 : 1; }
  /** Toque: rayo directo si apunta a una fila; si no, activa la fila que se está mirando. */
  tap(ray) { if (!this.open) return; const h = ray && this.hitRow(ray), l = this.page().items; if (h && !l[h.i].info) { this.i = h.i; this.activate(l[h.i], this.side(l[h.i], h.x)); } else if (!h && this.gz >= 0) this.activate(l[this.gz], this.side(l[this.gz], this.gx)); }
  row() { return ROW; } vis() { return Math.floor((H - TOP - 60) / ROW); } first() { const n = this.page().items.length, v = this.vis(); return n <= v ? 0 : Math.min(Math.max(0, this.i - v + 2), n - v); }
  draw(P) {
    const g = this.g; g.clearRect(0, 0, W, H); g.fillStyle = 'rgba(9,11,14,.86)'; g.beginPath(); g.roundRect(0, 0, W, H, 28); g.fill(); g.textBaseline = 'middle'; g.textAlign = 'left'; g.fillStyle = '#fff'; g.font = F(600, 72); g.fillText(P.title, PAD, 92, W - PAD * 2); g.font = F(400, 32); g.fillStyle = '#a9b2ba'; g.fillText(P.sub || '', PAD, 156, W - PAD * 2);
    const f = this.first(), v = this.vis(); P.items.slice(f, f + v).forEach((it, q) => {
      const i = q + f, y = TOP + q * ROW, on = i === this.i && !it.info; if (on) { g.fillStyle = '#e3231b'; g.beginPath(); g.roundRect(PAD - 24, y + 5, W - PAD * 2 + 48, ROW - 10, 12); g.fill(); }
      g.textAlign = 'left'; g.font = F(it.info ? 400 : 600, it.info ? 32 : 40); g.fillStyle = it.info ? '#a9b2ba' : '#fff'; const val = it.opts ? (it.opts.find(o => o[0] === it.get()) || ['', '—'])[1] : it.step ? (it.fmt ? it.fmt(it.get()) : String(it.get())) : it.val ? it.val() : ''; g.fillText(it.label, PAD, y + ROW / 2, val ? 470 : W - PAD * 2); if (val) { const adj = it.opts || it.step; g.textAlign = 'center'; g.font = F(400, 38); g.fillStyle = on ? '#fff' : '#d5dadf'; if (adj) { g.fillText(val, 768, y + ROW / 2, 290); g.fillText('‹', 584, y + ROW / 2 - 3); g.fillText('›', 952, y + ROW / 2 - 3); } else { g.textAlign = 'right'; g.fillText(val, W - PAD, y + ROW / 2, 460); } }
    }); if (P.items.length > v) { const h = v * ROW; g.fillStyle = 'rgba(255,255,255,.15)'; g.fillRect(W - 18, TOP, 6, h); g.fillStyle = '#fff'; g.fillRect(W - 18, TOP + h * f / P.items.length, 6, h * v / P.items.length); }
    g.textAlign = 'left'; g.font = F(400, 28); g.fillStyle = '#8e979f'; g.fillText(P.foot || 'A elegir   B volver   ◄ ► o LB RB cambiar', PAD, H - 34, W - PAD * 2); this.t.needsUpdate = true;
  }
}
