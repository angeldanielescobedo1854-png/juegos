"""Superficie maestra de carrocería.

La carrocería se define como una superficie implícita suave phi(x,y,z)=0 (costado, frente,
trasera y techo unidos con radios de acuerdo). Los paneles se recortan como polígonos 2D en un
dominio (perímetro o planta), se triangulan y se proyectan sobre phi, de modo que los reflejos
salen de normales analíticas y no de caras planas.

Ejes de construcción: x hacia atrás (0 = eje delantero), y lateral, z arriba (0 = suelo). Metros.
"""
import numpy as np, triangle as tr
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, box
from shapely.ops import unary_union
from shapely.geometry.polygon import orient

H = 0.0015


class Curve1D:
    """Función 1D suave tabulada a partir de puntos (interpolación monótona + suavizado)."""
    def __init__(s, pts, sigma=0.0, linear=False, pad=0.8):
        p = np.array(sorted(pts), float)
        s.x0 = p[0, 0] - pad
        n = int((p[-1, 0] - p[0, 0] + 2 * pad) / H) + 2
        x = s.x0 + np.arange(n) * H
        if len(p) > 2 and not linear:
            f = PchipInterpolator(p[:, 0], p[:, 1]); y = f(np.clip(x, p[0, 0], p[-1, 0]))
            d0, d1 = f(p[0, 0], 1), f(p[-1, 0], 1)
        else:
            y = np.interp(x, p[:, 0], p[:, 1])
            d0 = (p[1, 1] - p[0, 1]) / (p[1, 0] - p[0, 0]); d1 = (p[-1, 1] - p[-2, 1]) / (p[-1, 0] - p[-2, 0])
        y = y + np.where(x < p[0, 0], (x - p[0, 0]) * d0, 0) + np.where(x > p[-1, 0], (x - p[-1, 0]) * d1, 0)
        if sigma: y = gaussian_filter1d(y, sigma / H, mode='nearest')
        s.y = y; s.n = n; s.dy = np.gradient(y, H)

    def _l(s, t, x):
        u = np.clip((np.asarray(x, float) - s.x0) / H, 0, s.n - 1.001); i = u.astype(int); f = u - i
        return t[i] * (1 - f) + t[i + 1] * f

    def __call__(s, x): return s._l(s.y, x)
    def d(s, x): return s._l(s.dy, x)


def smax(a, b, r, p=2.4):
    r = np.maximum(r, 1e-6)
    u = np.maximum(a + r, 0); v = np.maximum(b + r, 0)
    return np.minimum(np.maximum(a, b), -r) + np.power(np.power(u, p) + np.power(v, p) + 1e-30, 1 / p)


def sstep(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * t * (t * (6 * t - 15) + 10)


class Body:
    """phi = costado ∩ (frente ∪ trasera) ∩ techo, con acuerdos."""
    def __init__(s, W, Xf, Xr, Ht, r_corner, r_top, xa, ya, xb, yb=None, R=0.4, top_slope=None):
        s.W, s.Xf, s.Xr, s.Ht, s.rc, s.rt = W, Xf, Xr, Ht, r_corner, r_top
        s.xa, s.ya, s.xb, s.yb, s.R = xa, ya, xb, yb or ya, R
        s.ts = top_slope or (lambda x: 0 * x)
        s.sF = xa - R * np.pi / 2 - ya; s.sB = xb + R * np.pi / 2 + s.yb

    def phi(s, P):
        x, y, z = P[:, 0], np.abs(P[:, 1]), P[:, 2]
        a = y - s.W(x, z)
        fr = np.maximum(s.Xf(y, z) - x, x - s.Xr(y, z))
        t = (z - s.Ht(x, y)) / np.sqrt(1 + s.ts(x) ** 2)
        return smax(smax(a, fr, s.rc(x, z)), t, s.rt(x))

    def normal(s, P, e=0.002):
        g = np.stack([s.phi(P + d) - s.phi(P - d) for d in np.eye(3) * e], 1)
        return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12)

    def ray(s, O, D, t0, t1):
        lo = np.full(len(O), float(t0)); hi = np.full(len(O), float(t1))
        for _ in range(23):
            m = (lo + hi) / 2; i = s.phi(O + D * m[:, None]) < 0
            lo = np.where(i, m, lo); hi = np.where(i, hi, m)
        return O + D * ((lo + hi) / 2)[:, None]

    # dominio P (perímetro): s = x en el costado; envuelve las esquinas; t = z ----------------
    def liftP(s, q):
        q = np.asarray(q, float); u = q[:, 0].copy(); z = q[:, 1]; sg = np.ones(len(u))
        m = u < s.sF; u[m] = 2 * s.sF - u[m]; sg[m] = -1
        m = u > s.sB; u[m] = 2 * s.sB - u[m]; sg[m] = -1
        O = np.zeros((len(u), 3)); D = np.zeros((len(u), 3)); O[:, 2] = z
        hp = s.R * np.pi / 2
        a = u < s.xa - hp; b = (u >= s.xa - hp) & (u < s.xa); d = (u > s.xb) & (u <= s.xb + hp); e = u > s.xb + hp
        c = ~(a | b | d | e)
        O[c, 0] = u[c]; D[c, 1] = 1
        O[a, 0] = s.xa; O[a, 1] = s.ya - (s.xa - hp - u[a]); D[a, 0] = -1
        th = (s.xa - u[b]) / s.R; O[b, 0] = s.xa; O[b, 1] = s.ya; D[b, 0] = -np.sin(th); D[b, 1] = np.cos(th)
        O[e, 0] = s.xb; O[e, 1] = s.yb - (u[e] - s.xb - hp); D[e, 0] = 1
        th = (u[d] - s.xb) / s.R; O[d, 0] = s.xb; O[d, 1] = s.yb; D[d, 0] = np.sin(th); D[d, 1] = np.cos(th)
        P = s.ray(O, D, 0, 2.2); P[:, 1] *= sg
        return P

    def toP(s, P):
        x, y = P[:, 0], np.abs(P[:, 1]); hp = s.R * np.pi / 2
        u = x.copy()
        f = x < s.xa; th = np.arctan2(s.xa - x, np.maximum(y - s.ya, 1e-9)); u = np.where(f, s.xa - s.R * th, u)
        u = np.where(f & (y <= s.ya), s.xa - hp - (s.ya - y), u)
        r = x > s.xb; th = np.arctan2(x - s.xb, np.maximum(y - s.yb, 1e-9)); u = np.where(r, s.xb + s.R * th, u)
        u = np.where(r & (y <= s.yb), s.xb + hp + (s.yb - y), u)
        return np.stack([u, P[:, 2]], 1)

    # proyecciones auxiliares -------------------------------------------------------------------
    def side(s, q):
        q = np.asarray(q, float); O = np.stack([q[:, 0], 0 * q[:, 0], q[:, 1]], 1)
        return s.ray(O, np.tile([0., 1, 0], (len(q), 1)), 0, 1.4)

    def front(s, q, x0=0.2):
        q = np.asarray(q, float); O = np.stack([0 * q[:, 0] + x0, q[:, 0], q[:, 1]], 1)
        return s.ray(O, np.tile([-1., 0, 0], (len(q), 1)), 0, 2)

    def rear(s, q, x0=None):
        q = np.asarray(q, float); O = np.stack([0 * q[:, 0] + (s.xb if x0 is None else x0), q[:, 0], q[:, 1]], 1)
        return s.ray(O, np.tile([1., 0, 0], (len(q), 1)), 0, 2)

    def liftT(s, q, z0=0.45):
        q = np.asarray(q, float); O = np.stack([q[:, 0], q[:, 1], 0 * q[:, 0] + z0], 1)
        return s.ray(O, np.tile([0., 0, 1], (len(q), 1)), 0, 1.9)

    def lift(s, dom, q): return s.liftP(q) if dom == 'P' else s.liftT(q)

    # curvas: ('s'|'f'|'r'|'t'|'P', puntos, suave) -> polilínea en el dominio P -------------------
    def pathP(s, *segs, step=0.012):
        out = []
        for g in segs:
            k, p = g[0], dens(g[1], step, len(g) > 2 and g[2])
            out.append(p if k == 'P' else s.toP({'s': s.side, 'f': s.front, 'r': s.rear, 't': s.liftT}[k](p)))
        return np.concatenate(out)

    def sp(s, *pts, n=60):
        """Curva suave por puntos etiquetados ('f'|'s'|'r'|'P', a, b) -> ('P', polilínea)."""
        q = np.array([s.pathP((k, [(a, b)]))[0] if k != 'P' else (a, b) for k, a, b in pts]); return ('P', dens(q, .012, True))

    def polyP(s, *segs, **k): return fix(Polygon(s.pathP(*segs, **k)))


def fix(p): return p if p.is_valid else p.buffer(0)


def dens(p, step=0.012, smooth=False):
    p = np.asarray(p, float)
    if smooth and len(p) > 2:
        d = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.diff(p, axis=0), axis=1)))]
        from scipy.interpolate import CubicSpline
        t = np.linspace(0, d[-1], 40 * len(p)); p = CubicSpline(d, p, bc_type='natural')(t)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    if smooth or len(p) == 1:
        n = max(2, int(np.ceil(L[-1] / step)) + 1); t = np.linspace(0, L[-1], n)
        return np.stack([np.interp(t, L, p[:, 0]), np.interp(t, L, p[:, 1])], 1)
    o = [p[:1]]
    for i in range(len(p) - 1):
        n = max(1, int(np.ceil((L[i + 1] - L[i]) / step)))
        o.append(p[i] + (p[i + 1] - p[i]) * (np.arange(1, n + 1) / n)[:, None])
    return np.concatenate(o)


def ring(poly_ring, step):
    p = np.array(poly_ring.simplify(0.00025).coords)[:-1]
    k = np.linalg.norm(p - np.roll(p, 1, 0), axis=1) > 1e-5; p = p[k]
    return dens(np.vstack([p, p[:1]]), step)[:-1]


def polys(g):
    if g.is_empty: return []
    gs = getattr(g, 'geoms', [g]); return [orient(q, 1.0) for x in gs for q in (polys(x) if hasattr(x, 'geoms') else [x]) if isinstance(q, Polygon) and q.area > 2e-6]


def rounded(p, r): return p.buffer(-r).buffer(2 * r).buffer(-r)


class Mesh:
    def __init__(s, v=None, n=None, f=None, uv=None):
        s.v = np.zeros((0, 3)) if v is None else np.asarray(v, float); s.f = np.zeros((0, 3), int) if f is None else np.asarray(f, int)
        s.n = np.zeros((0, 3)) if n is None else np.asarray(n, float); s.uv = np.zeros((len(s.v), 2)) if uv is None else np.asarray(uv, float)

    def __add__(a, b):
        return Mesh(np.vstack([a.v, b.v]), np.vstack([a.n, b.n]), np.vstack([a.f, b.f + len(a.v)]), np.vstack([a.uv, b.uv]))

    def mirror(s): m = np.array([1, -1, 1.]); return Mesh(s.v * m, s.n * m, s.f[:, ::-1], s.uv)
    def move(s, d): return Mesh(s.v + np.asarray(d, float), s.n, s.f, s.uv)
    def xf(s, M, t=(0, 0, 0)):
        M = np.asarray(M, float); N = np.linalg.inv(M).T; n = s.n @ N.T; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        return Mesh(s.v @ M.T + np.asarray(t, float), n, s.f if np.linalg.det(M) > 0 else s.f[:, ::-1], s.uv)


def cat(ms):
    o = Mesh(); ms = [m for m in ms if m is not None and len(m.f)]
    if not ms: return o
    off = np.cumsum([0] + [len(m.v) for m in ms])
    return Mesh(np.vstack([m.v for m in ms]), np.vstack([m.n for m in ms]), np.vstack([m.f + k for m, k in zip(ms, off)]), np.vstack([m.uv for m in ms]))


def panel(B, dom, geom, off=0.0, edge=0.0014, depth=0.012, step=0.022, tol=7.0, hmax=0.10, hmin=0.010, crown=0.0, crown_w=0.02, shrink=None, rim=True, its=6):
    """Convierte un polígono del dominio en una pieza real: cara curvada + canto redondeado + retorno."""
    out = []; shrink = edge if shrink is None else shrink; pull = 0.0
    if rim and shrink and edge <= .0030 and not crown and not callable(off) and off < .001: pull, shrink = shrink, 0.0   # retranqueo medido en 3D
    for pg in polys(geom.buffer(-shrink, join_style=2) if shrink else geom):
        rings = [ring(pg.exterior, step)] + [ring(h, step) for h in pg.interiors]
        rings = [r for r in rings if len(r) >= 3]
        if not rings or len(ring(pg.exterior, step)) < 3: continue
        V = np.concatenate(rings); seg = []; k = 0
        for r in rings: n = len(r); seg += [[k + i, k + (i + 1) % n] for i in range(n)]; k += n
        gd = getattr(B, 'guides' if dom == 'P' else 'guidesT', None) if rim and pg.area > 4e-3 else None
        if gd is not None:
            for ln in getattr(gd.intersection(pg.buffer(-.0045)), 'geoms', [gd.intersection(pg.buffer(-.0045))]):
                if ln.geom_type != 'LineString' or ln.length < .03: continue
                m = max(int(ln.length / .020), 1); w = [ln.interpolate(i / m, normalized=True).coords[0] for i in range(m + 1)]; k0 = len(V)
                V = np.vstack([V, w]); seg += [[k0 + i, k0 + i + 1] for i in range(m)]
            _, ix, iv = np.unique(np.round(V, 6), axis=0, return_index=True, return_inverse=True)
            if len(ix) < len(V):   # une los puntos compartidos sin tocar el contorno
                first = ix[iv.ravel()]; keep = np.unique(first); re = np.full(len(V), -1); re[keep] = np.arange(len(keep)); V = V[keep]; seg = [[re[first[a]], re[first[b]]] for a, b in seg]; seg = [q for q in seg if q[0] != q[1]]
        d = dict(vertices=V, segments=np.array(seg))
        hs = [np.array(Polygon(h).representative_point().coords[0]) for h in pg.interiors if Polygon(h).area > 0]
        if hs: d['holes'] = np.array(hs)
        fl = 'pq25a%.7fYY' % (hmax ** 2 * .43); T = {}
        try: T = tr.triangulate(d, fl)
        except Exception:   # guías casi tangentes entre sí: repite solo con el contorno
            print('AVISO: guías descartadas', np.round(pg.bounds, 2))
            d['vertices'] = V[:k]; d['segments'] = np.array([q for q in seg if max(q) < k])
        try: T = T or tr.triangulate(d, fl)
        except Exception as e: print('AVISO: polígono sin triangular', e, pg.bounds); continue
        if 'triangles' not in T: print('AVISO: sin triángulos', pg.bounds); continue
        for it in range(its):
            q = T['vertices']; f = T['triangles']; P = B.lift(dom, q); N = B.normal(P); nn = N[f]
            e1 = q[f[:, 1]] - q[f[:, 0]]; e2 = q[f[:, 2]] - q[f[:, 0]]; ar = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2
            big = np.flatnonzero(ar > hmin ** 2 * .43)
            if it == its - 1 or not len(big): break
            c = np.min([np.einsum('ij,ij->i', nn[big, i], nn[big, (i + 1) % 3]) for i in range(3)], axis=0); bad = c < np.cos(np.radians(tol * 2.6))
            m = nn[big].mean(1); m /= np.linalg.norm(m, axis=1, keepdims=True); bad |= np.einsum('ij,ij->i', B.normal(B.lift(dom, q[f[big]].mean(1))), m) < np.cos(np.radians(tol * .34))
            if not bad.any(): break
            am = np.full(len(f), -1.0); am[big[bad]] = ar[big[bad]] * .28
            T2 = dict(vertices=q, triangles=f, segments=T['segments'], triangle_max_area=am[:, None])
            if hs: T2['holes'] = np.array(hs)
            T = tr.triangulate(T2, 'prq22aYY')
        q = T['vertices']; f = T['triangles']; P = B.lift(dom, q); N = B.normal(P)
        # orientación
        g = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]]); s = np.sign(np.sum(np.einsum('ij,ij->i', g, N[f[:, 0]])))
        if s < 0: f = f[:, ::-1]
        o = off if not callable(off) else 0.0
        if callable(off):   # faceta inclinada: retranqueo variable y normales de la propia malla
            Q = P + N * off(q)[:, None]; g = np.cross(Q[f[:, 1]] - Q[f[:, 0]], Q[f[:, 2]] - Q[f[:, 0]]); M = np.zeros_like(Q)
            for i in range(3): np.add.at(M, f[:, i], g)
            N2 = M / np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-15)
        elif crown:
            from scipy.spatial import cKDTree
            dd = cKDTree(V).query(q)[0]; o = off + crown * (1 - np.exp(-dd / crown_w)); Q = P + N * o[:, None]
            g = np.cross(Q[f[:, 1]] - Q[f[:, 0]], Q[f[:, 2]] - Q[f[:, 0]]); M = np.zeros_like(Q)
            for i in range(3): np.add.at(M, f[:, i], g)
            N2 = M / np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-15)
        else: Q = P + N * o; N2 = N
        if pull:
            k = 0
            for r in rings:
                i = np.arange(k, k + len(r)); k += len(r); b = np.cross(np.roll(Q[i], -1, 0) - np.roll(Q[i], 1, 0), N[i]) * s; Q[i] -= b / np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-12) * pull
        out.append(Mesh(Q, N2, f, q))
        if not rim: continue
        k = 0
        for r in rings:
            n = len(r); i = np.arange(k, k + n); k += n
            A, NA = Q[i], N[i]; t = np.roll(A, -1, 0) - np.roll(A, 1, 0)
            a2 = r if s > 0 else r
            b = np.cross(t, NA) * s; b /= np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-12)
            R1 = A + b * edge - NA * edge * .8; R2 = R1 - NA * depth
            nv = np.vstack([A, R1, R2]); nn = np.vstack([N2[i] if not crown else NA, b, b])
            j = np.arange(n); jj = (j + 1) % n; F = []
            for u in (0, 1): F += [np.stack([j + u * n, j + (u + 1) * n, jj + u * n], 1), np.stack([jj + u * n, j + (u + 1) * n, jj + (u + 1) * n], 1)]
            F = np.vstack(F)
            g = np.cross(nv[F[:, 1]] - nv[F[:, 0]], nv[F[:, 2]] - nv[F[:, 0]])
            if np.einsum('ij,ij->', g, nn[F[:, 0]]) < 0: F = F[:, ::-1]
            uv = np.vstack([r, r, r + 0.01]); out.append(Mesh(nv, nn, F, uv))
    return cat(out)


def recess(B, dom, geom, depth, top=-0.001, draft=0.0, step=0.025, hmax=0.06):
    """Cavidad: paredes hacia dentro + fondo. Devuelve (paredes, fondo)."""
    W, Fl = [], []
    for pg in polys(geom):
        for r, sgn in [(ring(pg.exterior, step), 1)] + [(ring(h, step), 1) for h in pg.interiors]:
            P = B.lift(dom, r); N = B.normal(P); t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
            s = -1 if dom == 'P' else 1
            b = -np.cross(t, N) * s; b /= np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-12)
            A = P + N * top; C = P - N * depth + b * draft; n = len(r); j = np.arange(n); jj = (j + 1) % n
            F = np.vstack([np.stack([j, jj, j + n], 1), np.stack([jj, jj + n, j + n], 1)])
            g = np.cross(A[jj] - A[j], C[j] - A[j])
            if np.sum(g * b) < 0: F = F[:, ::-1]
            W.append(Mesh(np.vstack([A, C]), np.vstack([b, b]), F, np.vstack([r, r])))
        Fl.append(panel(B, dom, pg, off=-depth, edge=0, shrink=0, rim=False, hmax=hmax, tol=9))
    return cat(W), cat(Fl)



class Nose:
    """Frente o zaga x = f(|y|, z): cada sección es un polinomio par por y=0, .6 y .8 (suave por construcción).
    rows = [(z, x0, dx6, dx8)]: x en el centro y retranqueo en y=.6 y y=.8."""
    def __init__(s, x0, d6, d8, s0=.007, s1=.03, q=6):
        s.c = Curve1D(x0, s0); s.a = Curve1D(d6, s1); s.b = Curve1D(d8, s1); s.q = q; s.M = np.linalg.inv(np.array([[.36, .6 ** q], [.64, .8 ** q]]))

    def __call__(s, y, z):
        y = np.minimum(np.abs(y), .98); a, b = s.a(z), s.b(z); return s.c(z) + (s.M[0, 0] * a + s.M[0, 1] * b) * y ** 2 + (s.M[1, 0] * a + s.M[1, 1] * b) * y ** s.q


def tilt(*k):
    """Retranqueo lineal: tilt((u, z, d), (u, z, d), (u, z, d)) -> d(u, z)."""
    A = np.array([[a, b, 1] for a, b, _ in k], float); c = np.linalg.solve(A, [d for *_, d in k]); return lambda q: q[:, 0] * c[0] + q[:, 1] * c[1] + c[2]


def stamp(poly, amp, blur, h=.004, **k):
    """Relieve suave con planta poligonal en (|y|, z): amp dentro, rampa de ancho `blur`."""
    from scipy.interpolate import RectBivariateSpline
    import shapely
    b = poly.bounds; Y = np.arange(-.02, b[2] + blur + .06, h); Z = np.arange(b[1] - blur - .06, b[3] + blur + .06, h); y, z = np.meshgrid(Y, Z, indexing='ij'); p = shapely.points(np.abs(y).ravel(), z.ravel())
    d = np.where(shapely.contains(poly, p), 1, -1) * shapely.distance(poly.exterior, p); v = amp * sstep(d.reshape(y.shape), -blur / 2, blur / 2); f = RectBivariateSpline(Y, Z, gaussian_filter1d(gaussian_filter1d(v, 1.0, axis=0), 1.0, axis=1))
    return lambda y, z: np.where((np.abs(y) < Y[-1]) & (z > Z[0]) & (z < Z[-1]), f.ev(np.clip(np.abs(y), Y[0], Y[-1]).ravel(), np.clip(np.broadcast_to(z, np.shape(y)), Z[0], Z[-1]).ravel()).reshape(np.shape(y)), 0.0)
