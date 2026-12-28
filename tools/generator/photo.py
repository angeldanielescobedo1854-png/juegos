"""Fotogrametría de una sola imagen: resuelve la cámara de una foto a partir de las ruedas y proyecta contornos
trazados en píxeles sobre la superficie maestra. Solo guarda números de cámara y contornos, nunca la imagen."""
import numpy as np
from scipy.optimize import least_squares


def rotm(r):
    a = np.linalg.norm(r); k = r / max(a, 1e-12); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


class Camera:
    """p = [f, cx, cy, posición(3), rvec(3)]; ejes de cámara: derecha, abajo, adelante."""
    def __init__(s, p): s.p = np.array(p, float); s.R = rotm(s.p[6:9])
    def project(s, X): q = (np.asarray(X, float) - s.p[3:6]) @ s.R.T; return np.column_stack([s.p[1] + s.p[0] * q[:, 0] / q[:, 2], s.p[2] + s.p[0] * q[:, 1] / q[:, 2]])
    def rays(s, px): px = np.asarray(px, float); d = np.column_stack([(px[:, 0] - s.p[1]) / s.p[0], (px[:, 1] - s.p[2]) / s.p[0], np.ones(len(px))]) @ s.R; return d / np.linalg.norm(d, axis=1, keepdims=True)
    def hit(s, B, px, near=None, n=260):
        """Primera intersección de cada rayo con la carrocería; si no la toca, el punto más cercano."""
        d = s.rays(px); o = s.p[3:6]; c = np.array([1.3, 0, .8]); m = np.linalg.norm(o - c); t = np.linspace(m - 3.2, m + 3.2, n); P = o + d[:, None] * t[None, :, None]; f = B.phi(P.reshape(-1, 3)).reshape(len(d), n)
        i = np.argmax(f < 0, 1); ok = f[np.arange(len(d)), i] < 0; k = np.where(ok, i, np.argmin(f, 1)); lo, hi = t[np.maximum(k - 1, 0)], t[k]
        for _ in range(26): mid = (lo + hi) / 2; g = B.phi(o + d * mid[:, None]) < 0; hi = np.where(g & ok, mid, hi); lo = np.where(g | ~ok, lo, mid)
        X = o + d * np.where(ok, hi, t[k])[:, None]; s.miss = ~ok; return X
    def plane(s, px, axis, v): d = s.rays(px); o = s.p[3:6]; return o + d * ((v - o[axis]) / d[:, axis])[:, None]


def look(o, t, f, W, H):
    """Vector de cámara que mira de `o` a `t` con el horizonte nivelado."""
    o, t = np.array(o, float), np.array(t, float); d = t - o; d /= np.linalg.norm(d); r = np.cross(d, [0, 0, 1.]); r /= np.linalg.norm(r); M = np.array([r, np.cross(d, r), d]); th = np.arccos(np.clip((np.trace(M) - 1) / 2, -1, 1))
    return np.r_[f, W / 2, H / 2, o, np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]]) / (2 * np.sin(th)) * th]


def solve(wheels, extra, wb, R, side=-1, front=True, y=.87, rim=.25, track=.785, size=(1600, 1200), D=9., azs=(25, 40, 55), f0=2600.):
    """wheels: {'f'|'r': (cubo, arriba, abajo, izquierda, derecha)} en px; extra: [(X, px, peso)]."""
    W, H = size; X, U, w = [], [], []
    for k, x in (('f', 0.), ('r', wb)):
        if k not in wheels: continue
        for nm, p in zip('ctbLR', wheels[k]):
            if p is None: continue
            X.append((nm, x)); U.append(p); w.append(1. if nm != 'c' else .8)
    def pts(q):
        yr, r, yc = q[9], q[10], q[11]; out = []; C = Camera(q[:9])
        for nm, x in X:
            c = np.array([x, side * yr, R])
            if nm == 'c': out.append(C.project([[x, side * yc, R]])[0]); continue
            a = np.linspace(0, 2 * np.pi, 121); e = C.project(np.column_stack([x + r * np.cos(a), np.full(121, side * yr), R + r * np.sin(a)])); i = {'t': e[:, 1].argmin(), 'b': e[:, 1].argmax(), 'L': e[:, 0].argmin(), 'R': e[:, 0].argmax()}[nm]; out.append(e[i])
        return np.array(out)
    def res(q):
        r = ((pts(q) - np.array(U)) * np.array(w)[:, None]); r[[i for i, (n, _) in enumerate(X) if n in 'tb'], 0] *= .25; r[[i for i, (n, _) in enumerate(X) if n in 'LR'], 1] *= .25
        e = [(Camera(q[:9]).project([a])[0] - b) * c for a, b, c in extra]; pr = [(q[9] - y) * 200, (q[10] - rim) * 300, (q[11] - y + .02) * 150, (q[1] - W / 2) * .03, (q[2] - H / 2) * .03]
        return np.concatenate([r.ravel(), np.ravel(e), pr])
    best = None; c = np.array([wb / 2, 0, .75])
    for az in azs:
        for h in (1.0, 1.6):
            a = np.radians(az); o = c + np.array([(-1 if front else 1) * np.cos(a) * D, side * np.sin(a) * D, h - .75]); f = c - o; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.]); r /= np.linalg.norm(r); M = np.array([r, np.cross(f, r), f])
            th = np.arccos(np.clip((np.trace(M) - 1) / 2, -1, 1)); rv = np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]]) / (2 * np.sin(th)) * th
            s = least_squares(res, np.r_[f0, W / 2, H / 2, o, rv, y, rim, y - .02], x_scale=np.r_[500, 50, 50, 1, 1, .3, .1, .1, .1, .02, .01, .02], loss='soft_l1', f_scale=2., max_nfev=400)
            if best is None or s.cost < best.cost: best = s
    e = pts(best.x) - np.array(U); return best.x, np.round(e, 1), best.cost


def bundle(views, wb, R, width=.88, prior=(), rim=None, free_rim=.245, seed=None, verbose=True):
    """Ajuste conjunto. views: {id: dict(front, wheels, obs={punto: (px_cercano|None, px_lejano|None)}, f0, D, azs, ground=[(x, ±1, px)])}
    Los puntos son simétricos (cerca y<0, lejos y>0); los que empiezan por '0' están en el plano central. prior: [(punto, eje, valor, sigma)]."""
    ids = list(views); cams = {}
    for k in ids:
        v = views[k]
        if 'init' in v: cams[k] = np.array(v['init'], float); continue
        ex = [((x, s * .785, 0), p, .5) for x, s, p in v.get('ground', [])]
        cams[k] = solve(v['wheels'], ex, wb, R, front=v.get('front', True), azs=v.get('azs', (25, 40, 55)), f0=v.get('f0', 4000), D=v.get('D', 12.), y=width - .01, rim=free_rim, size=v.get('size', (1600, 1200)))[0]
    names = sorted({n for v in views.values() for n in v['obs']}); X0 = []
    for n in names: X0.append([(seed or {}).get(n, (wb / 2 + (-1.9 if any(n in views[k]['obs'] and views[k].get('front') for k in ids) else 1.9), .5, .8))][0])
    nc = len(ids); a = np.linspace(0, 2 * np.pi, 121); ix = {n: i for i, n in enumerate(names)}
    def split(q): return q[:9 * nc].reshape(nc, 9), q[9 * nc], q[9 * nc + 1], q[9 * nc + 2], q[9 * nc + 3:].reshape(-1, 3)
    def res(q):
        cs, yr, r, yc, X = split(q); e = []
        for k, p in zip(ids, cs):
            C = Camera(p); v = views[k]
            for w, x in (('f', 0.), ('r', wb)):
                if w not in v.get('wheels', {}): continue
                E = C.project(np.column_stack([x + r * np.cos(a), np.full(121, -yr), R + r * np.sin(a)])); W = v['wheels'][w]
                if W[0] is not None: e += list((C.project([[x, -yc, R]])[0] - W[0]) * .4)
                for (i, ax), pt in zip(((E[:, 1].argmin(), 1), (E[:, 1].argmax(), 1), (E[:, 0].argmin(), 0), (E[:, 0].argmax(), 0)), W[1:]):
                    if pt is not None: e.append(E[i, ax] - pt[ax])
            for x, s, px in v.get('ground', []): e += list((C.project([[x, s * .785, 0]])[0] - px) * .25)
            for n, (pn, pf) in v['obs'].items():
                Y = X[ix[n]] * [1, 0 if n[0] == '0' else 1, 1]
                for px, s in ((pn, -1), (pf, 1)):
                    if px is not None: e += list((C.project([Y * [1, s, 1]])[0] - px) * .7)
            W_, H_ = v.get('size', (1600, 1200)); e += [(p[1] - W_ / 2) * .02, (p[2] - H_ / 2) * .02]
        e += [(yr - width + .01) * 150, (r - free_rim) * 300, (yc - yr + .02) * 150]
        e += [(X[ix[n]][i] - v) / s for n, i, v, s in prior] + list(((X - np.array(X0)) * .02).ravel()); return np.array(e, float)
    q0 = np.r_[np.concatenate([cams[k][:9] for k in ids]), width - .01, free_rim, width - .03, np.ravel(X0)]
    s = least_squares(res, q0, x_scale='jac', loss='soft_l1', f_scale=2., max_nfev=600); cs, yr, r, yc, X = split(s.x)
    if verbose:
        for k, p in zip(ids, cs):
            C = Camera(p); print(k, 'f', round(p[0]), 'pos', np.round(p[3:6], 2).tolist()); o = []
            for n, (pn, pf) in views[k]['obs'].items():
                Y = X[ix[n]] * [1, 0 if n[0] == '0' else 1, 1]; o += [f'{n}{"-+"[s > 0]}{np.abs(C.project([Y * [1, s, 1]])[0] - px).max():.0f}' for px, s in ((pn, -1), (pf, 1)) if px is not None]
            print('  err', ' '.join(o))
        print('llanta y', round(yr, 3), 'r', round(r, 4)); print(' '.join(f'{n}({x[0]:.3f},{0 if n[0] == "0" else x[1]:.3f},{x[2]:.3f})' for n, x in zip(names, X)))
    return {k: p.copy() for k, p in zip(ids, cs)}, dict(zip(names, X)), r
