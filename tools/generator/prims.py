"""Primitivas de modelado: lofts, tubos, tornos, prismas biselados, texto."""
import numpy as np, triangle as tr
from surf import Mesh, cat, ring, polys, dens, fix
from shapely.geometry import Polygon
from shapely.ops import unary_union


def facet(v, f, angle=35, uv=None):
    """Normales suaves con aristas vivas por encima de `angle` grados."""
    v = np.asarray(v, float); f = np.asarray(f, int)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; g = np.cross(b - a, c - a); L = np.linalg.norm(g, axis=1); k = L > 1e-14; f, g, L = f[k], g[k], L[k]
    fn = g / L[:, None]; ca = np.cos(np.radians(angle))
    key = np.unique(np.round(v, 6), axis=0, return_inverse=True)[1].ravel()
    cv = key[f].ravel(); cf = np.repeat(np.arange(len(f)), 3); o = np.argsort(cv, kind='stable'); st = np.flatnonzero(np.r_[True, np.diff(cv[o]) > 0, True])
    # peso por ángulo de esquina
    p = v[f]; w = []
    for i in range(3):
        e1 = p[:, (i + 1) % 3] - p[:, i]; e2 = p[:, (i + 2) % 3] - p[:, i]
        w.append(np.arccos(np.clip(np.einsum('ij,ij->i', e1, e2) / np.maximum(np.linalg.norm(e1, axis=1) * np.linalg.norm(e2, axis=1), 1e-15), -1, 1)))
    w = np.stack(w, 1).ravel(); N = np.zeros((len(cv), 3))
    for s, e in zip(st[:-1], st[1:]):
        i = o[s:e]; n = fn[cf[i]]; m = (n @ n.T >= ca) * w[i][None]; N[i] = m @ n
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-15)
    U = np.hstack([v[f.ravel()], N] + ([np.asarray(uv)[f.ravel()]] if uv is not None else []))
    q, idx, inv = np.unique(np.round(U, 5), axis=0, return_index=True, return_inverse=True)
    return Mesh(U[idx, :3], N[idx], inv.ravel().reshape(-1, 3), U[idx, 6:] if uv is not None else None)


def orient(m, c=None):
    """Asegura caras hacia fuera en un sólido cerrado."""
    a, b, d = (m.v[m.f[:, i]] for i in range(3))
    return m if np.sum(np.einsum('ij,ij->i', a, np.cross(b, d))) >= 0 else Mesh(m.v, -m.n, m.f[:, ::-1], m.uv)


def loft(secs, cap=True, angle=35, closed=True, closed_v=False):
    S = np.asarray(secs, float); m, k = S.shape[:2]; v = S.reshape(-1, 3); F = []
    for i in range(m if closed_v else m - 1):
        i2 = (i + 1) % m
        j = np.arange(k if closed else k - 1); jj = (j + 1) % k
        a, b, c, d = i * k + j, i * k + jj, i2 * k + j, i2 * k + jj
        F += [np.stack([a, b, c], 1), np.stack([b, d, c], 1)]
    if cap and closed and not closed_v:
        v = np.vstack([v, S[0].mean(0), S[-1].mean(0)]); j = np.arange(k); jj = (j + 1) % k
        F += [np.stack([jj, j, 0 * j + m * k], 1), np.stack([(m - 1) * k + j, (m - 1) * k + jj, 0 * j + m * k + 1], 1)]
    r = facet(v, np.vstack(F), angle); return orient(r) if closed and cap else r


def frames(path):
    p = np.asarray(path, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    u = np.cross(t[0], [0, 0, 1.]);
    if np.linalg.norm(u) < .1: u = np.cross(t[0], [0, 1., 0])
    u /= np.linalg.norm(u); U = []
    for i in range(len(p)):
        u = u - t[i] * (u @ t[i]); u /= np.linalg.norm(u); U.append(u.copy())
    U = np.array(U); return p, t, U, np.cross(t, U)


def spath(p, n=24):
    from scipy.interpolate import CubicSpline
    p = np.asarray(p, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1) ** .6)]
    return CubicSpline(d, p, bc_type='natural')(np.linspace(0, d[-1], n))


def tube(path, r, k=12, r2=None, cap=True, angle=50, closed=False):
    p, t, U, V = frames(path); a = np.linspace(0, 2 * np.pi, k, endpoint=False); r = np.broadcast_to(r, len(p)); r2 = r if r2 is None else np.broadcast_to(r2, len(p))
    S = p[:, None] + U[:, None] * (np.cos(a)[None, :, None] * r[:, None, None]) + V[:, None] * (np.sin(a)[None, :, None] * r2[:, None, None])
    return loft(S, cap=cap and not closed, angle=angle, closed_v=closed)


def sweep(path, prof, up=None, cap=True, angle=30):
    """Barre un perfil 2D (a: lateral, b: 'arriba') a lo largo de path, con vector 'arriba' por punto."""
    p = np.asarray(path, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    up = np.broadcast_to(np.asarray(up, float), p.shape); a = np.cross(t, up); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(a, t)
    prof = np.asarray(prof, float); pf = np.broadcast_to(prof, (len(p),) + prof.shape[-2:])
    S = p[:, None] + a[:, None] * pf[:, :, :1] + b[:, None] * pf[:, :, 1:2]; return loft(S, cap=cap, angle=angle)


def lathe(prof, n=64, angle=30, axis='y', a0=0, a1=2 * np.pi):
    """prof: (r, y). Eje de rueda = y."""
    p = np.asarray(prof, float); full = abs(a1 - a0 - 2 * np.pi) < 1e-9
    a = np.linspace(a0, a1, n, endpoint=not full)
    S = np.stack([np.stack([p[:, 0] * np.cos(t), p[:, 1], p[:, 0] * np.sin(t)], 1) for t in a])
    return loft(S, cap=False, angle=angle, closed=False, closed_v=full)


def rrect(w, h, r, n=5):
    r = min(r, w / 2 - 1e-6, h / 2 - 1e-6); o = []
    for cx, cy, a in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        t = np.radians(np.linspace(a, a + 90, n)); o.append(np.stack([cx + r * np.cos(t), cy + r * np.sin(t)], 1))
    return np.concatenate(o)


def sellipse(w, h, p=3.0, n=28):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False); c, s = np.cos(t), np.sin(t)
    return np.stack([w / 2 * np.sign(c) * np.abs(c) ** (2 / p), h / 2 * np.sign(s) * np.abs(s) ** (2 / p)], 1)


def rbox(c, size, r=0.01, n=3):
    """Caja redondeada (loft por z)."""
    sx, sy, sz = size; r = min(r, sx / 2.01, sy / 2.01, sz / 2.01); S = []
    a = np.linspace(0, np.pi / 2, n + 1)
    for z, i in [(-sz / 2 + r - r * np.cos(t), r - r * np.sin(t)) for t in a] + [(sz / 2 - r + r * np.sin(t), r - r * np.cos(t)) for t in a]:
        q = rrect(sx - 2 * i, sy - 2 * i, max(r - i, 1e-4) if r - i > 1e-4 else 1e-4, 4); S.append(np.column_stack([q, np.full(len(q), z)]) + c)
    return loft(S, angle=45)


def prism(geom, z0, z1, bevel=0.0, step=0.01, zf=None, back=True, hmax=0.05, split=False, angle=32):
    """Extruye polígono xy entre z0 y z1 (cara superior en z1, opcionalmente z1+zf(x,y)). split -> (cara, lados)."""
    top, side = [], []
    for pg in polys(geom):
        inn = polys(pg.buffer(-bevel, join_style=2)) if bevel else [pg]
        for ip in inn:
            rs = [ring(ip.exterior, step)] + [ring(h, step) for h in ip.interiors]; rs = [r for r in rs if len(r) >= 3]
            V = np.concatenate(rs); seg = []; k = 0
            for r in rs: n = len(r); seg += [[k + i, k + (i + 1) % n] for i in range(n)]; k += n
            d = dict(vertices=V, segments=np.array(seg)); hs = [Polygon(h).representative_point().coords[0] for h in ip.interiors]
            if hs: d['holes'] = np.array(hs)
            T = tr.triangulate(d, ('pq20a%.7fYY' % (hmax ** 2 * .43)) if zf is not None else 'pYY')
            if 'triangles' not in T: continue
            q, f = T['vertices'], T['triangles']; a_, b_ = q[f[:, 1]] - q[f[:, 0]], q[f[:, 2]] - q[f[:, 0]]; g = a_[:, 0] * b_[:, 1] - a_[:, 1] * b_[:, 0]; f = np.where((g < 0)[:, None], f[:, ::-1], f)
            h = (zf(q[:, 0], q[:, 1]) if zf is not None else 0 * q[:, 0])
            top.append((np.column_stack([q, z1 + h]), f))
            if back: side.append((np.column_stack([q, 0 * h + z0 + (h if zf is not None and back == 'follow' else 0)]), f[:, ::-1]))
            k = 0
            for r in rs:
                n = len(r); t = np.roll(r, -1, 0) - np.roll(r, 1, 0); nn = np.stack([t[:, 1], -t[:, 0]], 1); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
                hh = h[k:k + n]; k += n
                R0 = np.column_stack([r, z1 + hh]); L = [R0]
                if bevel: L.append(np.column_stack([r + nn * bevel, z1 + hh - bevel]))
                L.append(np.column_stack([r + nn * bevel, 0 * hh + z0 + (hh if back == 'follow' else 0)]))
                if back and bevel: L.append(np.column_stack([r, L[-1][:, 2]]))
                j = np.arange(n); jj = (j + 1) % n; F = []
                for u in range(len(L) - 1): F += [np.stack([j + u * n, j + (u + 1) * n, jj + u * n], 1), np.stack([jj + u * n, j + (u + 1) * n, jj + (u + 1) * n], 1)]
                side.append((np.vstack(L), np.vstack(F)))
    def mk(L):
        if not L: return Mesh()
        off = np.cumsum([0] + [len(a) for a, _ in L]); return facet(np.vstack([a for a, _ in L]), np.vstack([b + o for (_, b), o in zip(L, off)]), angle)
    return (mk(top), mk(side)) if split else mk(top + side)


def ellipsoid(c, r, nu=24, nv=14, p=2.0):
    S = []
    for t in np.linspace(-np.pi / 2 + 0.02, np.pi / 2 - 0.02, nv):
        q = sellipse(2 * r[0] * np.cos(t) ** (2 / p), 2 * r[1] * np.cos(t) ** (2 / p), p, nu); S.append(np.column_stack([q, np.full(nu, r[2] * np.sign(np.sin(t)) * abs(np.sin(t)) ** (2 / p))]) + c)
    return loft(S, angle=60)


def rot(axis, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis], float)


_F = None
def text(s, h, bold=True, spacing=0.0, stretch=1.0):
    """Texto como polígonos centrados en el origen; h = altura de mayúscula."""
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    fp = FontProperties(family='DejaVu Sans', weight='bold' if bold else 'normal'); out = []; x = 0
    for ch in s:
        if ch == ' ': x += h * .4; continue
        tp = TextPath((0, 0), ch, size=h * 1.37, prop=fp); g = None
        for r in tp.to_polygons(closed_only=True):
            if len(r) < 4: continue
            q = fix(Polygon(r)); g = q if g is None else g.symmetric_difference(q)
        if g is None: continue
        b = g.bounds
        from shapely.affinity import translate, scale
        out.append(translate(scale(translate(g, -b[0]), stretch, 1, origin=(0, 0)), x)); x += (b[2] - b[0]) * stretch + h * .16 + spacing
    g = unary_union(out); b = g.bounds
    from shapely.affinity import translate
    return translate(g, -(b[0] + b[2]) / 2, -h / 2)


def three_diamonds(size):
    """Emblema de tres rombos; size = anchura total."""
    s = size / 4 * 1.0; q3 = np.sqrt(3); D = []
    dia = np.array([[0, 0], [-.5, q3 / 2], [0, q3], [.5, q3 / 2]]) * (size / 2 / 1.0) * .56
    for a in (0, 120, 240): D.append(Polygon(dia @ rot('z', a)[:2, :2].T).buffer(-size * .008))
    return unary_union(D)
