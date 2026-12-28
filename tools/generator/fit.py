"""Ajusta los nudos de una carrocería a puntos 3D triangulados y a siluetas vistas desde cámaras calibradas."""
import numpy as np
from scipy.optimize import least_squares


def flat(K):
    """dict de listas de (abscisa, valor) o {fila: lista} -> vector de valores + reconstrucción."""
    ref = []
    for n, v in K.items():
        if isinstance(v, dict): ref += [(n, r, i) for r in v for i in range(len(v[r]))]
        else: ref += [(n, None, i) for i in range(len(v))]
    get = lambda K, a: (K[a[0]][a[1]] if a[1] is not None else K[a[0]])[a[2]][1]
    def build(q):
        N = {n: ({r: [list(p) for p in v[r]] for r in v} if isinstance(v, dict) else [list(p) for p in v]) for n, v in K.items()}
        for a, x in zip(ref, q): (N[a[0]][a[1]] if a[1] is not None else N[a[0]])[a[2]][1] = float(x)
        return N
    return np.array([get(K, a) for a in ref]), build, ref


def silhouette(B, cam, px, c=(1.3, 0, .8), R=3., n=150):
    """Distancia con signo mínima de cada rayo a la carrocería (0 = el rayo roza la superficie)."""
    d = cam.rays(px); o = cam.p[3:6]; m = np.linalg.norm(o - np.array(c)); t = np.linspace(m - R, m + R, n); P = o + d[:, None] * t[None, :, None]
    f = B.phi(P.reshape(-1, 3)).reshape(len(d), n); i = np.clip(np.argmin(f, 1), 1, n - 2); r = np.arange(len(d)); a, b, e = f[r, i - 1], f[r, i], f[r, i + 1]; q = np.maximum(a - 2 * b + e, 1e-9); return b - np.clip((a - e) ** 2 / (8 * q), 0, .02)


def fit(make, K, pts, sil, reg=.02, smooth=.06, it=12, verbose=True):
    """pts: [(xyz, offset, peso)]; sil: [(cam, px, offset, peso)]. offset = cuánto sobresale lo medido respecto a la chapa."""
    q0, build, ref = flat(K); X = np.array([p[0] for p in pts], float); of = np.array([p[1] for p in pts]); w = np.array([p[2] for p in pts])
    nb = [(i, i + 1, i + 2) for i in range(len(ref) - 2) if ref[i][:2] == ref[i + 2][:2]]
    def res(q):
        B = make(build(q)); e = [(B.phi(X) - of) * w / .003] + [(silhouette(B, c, np.array(p, float)) - o) * k / .003 for c, p, o, k in sil]; d = q - q0
        e.append(d / reg); e.append(np.array([d[a] - 2 * d[b] + d[c] for a, b, c in nb]) / smooth); return np.concatenate(e)
    s = least_squares(res, q0, diff_step=2e-4, x_scale=.05, loss='soft_l1', f_scale=2., max_nfev=it); K2 = build(s.x); B = make(K2)
    if verbose:
        e = B.phi(X) - of; print('puntos rms mm', round(float(np.sqrt((e ** 2).mean()) * 1e3), 1), 'peor', [(int(i), round(e[i] * 1e3)) for i in np.argsort(-abs(e))[:6]])
        for j, (c, p, o, k) in enumerate(sil): e = silhouette(B, c, np.array(p, float)) - o; print('silueta', j, 'mm', np.round(e * 1e3).astype(int).tolist())
    return K2


def dump(K):
    o = []
    for n, v in K.items():
        if isinstance(v, dict): o.append(f"    {n}={{" + ',\n        '.join(f"{r}: [" + ', '.join(f'({a:g}, {b:.3f})' for a, b in v[r]) + ']' for r in v) + '},')
        else: o.append(f"    {n}=[" + ', '.join(f'({a:g}, {b:.3f})' for a, b in v) + '],')
    return '\n'.join(o)
