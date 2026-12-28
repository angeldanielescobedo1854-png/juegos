"""Interior modelado: asientos con pétalos, insertos y costuras; salpicadero por capas; volante; consola; puertas; cinturones."""
import numpy as np
from shapely.geometry import Polygon, box, LineString, Point
from shapely.ops import unary_union
from surf import cat, Mesh, dens, panel, rounded
from prims import *

I = 'interior'
M_ = np.column_stack([[0, 1, 0], [-.18, 0, .98], [.98, 0, .18]])      # plano de pantalla inclinado hacia los ocupantes


def _flip(m): return Mesh(m.v, -m.n, m.f[:, ::-1], m.uv)


def shell(w, prof, n=41, side=.045, bol=0.0, p=5.0):
    """Cojín tapizado: prof(t)->(x, z, grosor, ancho relativo, pétalo); devuelve rejilla exterior y costuras."""
    S = []; T = np.linspace(0, 1, 22)
    for t in T:
        x, z, th, k, b = prof(t); nx, nz = prof.n(t); u = np.linspace(-1, 1, n); W = w / 2 * k
        edge = (1 - np.abs(u) ** p) ** (1 / p); bl = b * np.exp(-((np.abs(u) - .80) / .17) ** 2) - .35 * b * np.exp(-(u / .5) ** 4)
        f = th / 2 * edge + bl * edge; r = -th / 2 * edge
        up = np.column_stack([x + nx * f, u * W, z + nz * f]); dn = np.column_stack([x + nx * r, u * W, z + nz * r])[1:-1][::-1]; S.append(np.vstack([up, dn]))
    return np.array(S)


class Prof:
    def __init__(s, P):   # P: (x, z, grosor, ancho, pétalo) a lo largo del asiento
        from scipy.interpolate import PchipInterpolator
        P = np.array(P, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]; s.f = PchipInterpolator(d / d[-1], P)
    def __call__(s, t): return s.f(t)
    def n(s, t):
        a, b = s.f(max(t - .01, 0)), s.f(min(t + .01, 1)); d = (b - a)[:2]; d /= np.linalg.norm(d); return d[1] * -1 if False else -d[1], d[0]


def seat(w=.52, back=.64, bench=False, heads=(0,), bol=.045):
    """-> {material: malla}. Origen en el punto H; x hacia atrás."""
    b = 0.012 if bench else bol; O = {}
    def add(k, m): O.setdefault(k, []).append(m)
    c = Prof([(-.47, -.055, .05, .90, 0), (-.485, -.005, .09, .95, b * .3), (-.44, .030, .13, .99, b * .8), (-.28, .030, .15, 1, b), (-.08, .010, .15, 1, b), (.08, -.005, .14, .98, b * .7), (.13, -.010, .10, .95, 0)])
    k = back; r = Prof([(.10, -.02, .10, .93, 0), (.115, .05, .16, .99, b * .8), (.135, .18, .17, 1.02, b * 1.15), (.175, .36, .15, 1.04 if not bench else 1, b * 1.15), (.225, .52, .125, .93 if not bench else 1, b * .8), (.262, k, .095, .74 if not bench else .98, b * .2), (.275, k + .035, .035, .62 if not bench else .96, 0)])
    for q in (c, r):
        S = shell(w, q); n = 41; L = loft(S, angle=55); f = L.f; ctr = L.v[f].mean(1); add('seat', L)
        # inserto perforado y costuras, 1 mm por encima
        rows = S[3:-3] if q is c else S[3:-4]; cols = [(-.60, .60)] if not bench else [(-.93, -.42), (-.36, .36), (.42, .93)]
        for u0, u1 in cols:
            j = np.where((np.linspace(-1, 1, n) >= u0) & (np.linspace(-1, 1, n) <= u1))[0]; G = rows[:, j]; du = np.gradient(G, axis=0); dv = np.gradient(G, axis=1); N = np.cross(du, dv); N /= np.linalg.norm(N, axis=2, keepdims=True)
            s = 1 if (N[..., 0].mean() < 0 if q is r else N[..., 2].mean() > 0) else -1; N *= s; e = np.minimum.outer(np.minimum(np.arange(len(G)), np.arange(len(G))[::-1]), np.full(len(j), 9)); e = np.minimum(e, np.minimum(np.arange(len(j)), np.arange(len(j))[::-1])[None]); G2 = G + N * (-.002 + .007 * np.clip(e, 0, 1.6) / 1.6)[..., None]
            v = G2.reshape(-1, 3); m, h = G2.shape[:2]; a = (np.arange(m - 1)[:, None] * h + np.arange(h - 1)[None]).ravel(); F = np.vstack([np.column_stack([a, a + h, a + 1]), np.column_stack([a + 1, a + h, a + h + 1])]); F = F if s > 0 else F[:, ::-1]
            add('seat_insert', facet(v, F, 70, uv=np.column_stack([v[:, 1], v[:, 0] + v[:, 2]])))
            for jj in (0, -1): add('stitch', tube(G2[1:-1, jj] + N[1:-1, jj] * .0055, .0013, 5))
            for ii in ((len(G) // 3, 2 * len(G) // 3) if q is c else (len(G) // 4, len(G) // 2, 3 * len(G) // 4)): add('seam', tube(G2[ii, 1:-1] + N[ii, 1:-1] * .0002, .0026, 5))
    for y in heads:
        zc = k + .155; S = []
        for t in np.linspace(0, 1, 13):
            kk = (1 - (2 * t - 1) ** 6) ** (1 / 3.2) if 0 < t < 1 else .25; q = sellipse(.085 * (.55 + .45 * kk) + .012 * np.sin(np.pi * t), .27 * (.72 + .28 * kk) * (1 - .10 * t), 3.0, 36); q[:, 0] += .018 * (np.abs(q[:, 1]) / .13) ** 2 * -1
            S.append(np.column_stack([q[:, 0] + .268 + .018 * t, y + q[:, 1], np.full(36, zc - .095 + .19 * t)]))
        add('seat', loft(np.array(S), angle=55))
        for d in (-.055, .055): add('metal_dark', tube(np.array([[.262, y + d, k - .02], [.270, y + d, zc - .07]]), .0062, 10))
    if not bench:
        for s in (-1, 1): add('interior_dark', rbox((-.16, s * (w / 2 + .012), -.055), (.46, .035, .085), .014)); add('metal_dark', rbox((-.12, s * .19, -.16), (.62, .035, .035), .006))
        add('interior_dark', rbox((-.02, 0, -.10), (.70, w * .84, .09), .02)); add('interior_dark', loft([np.column_stack([np.full(24, .19 + .115 * t) + .058, sellipse(w * .84, .02, 4, 24)[:, 0], .06 + t * back * .86 + sellipse(w, .02, 4, 24)[:, 1]]) for t in (0, 1)], angle=40))
    else: add('interior_dark', rbox((-.17, 0, -.14), (.56, w * .97, .15), .02))
    return {k: cat(v) for k, v in O.items()}


def cards(c, doors, zlo, belt, off=.085):
    """Paneles de puerta: base, franja superior acolchada, inserto, apoyabrazos, tirador, altavoz, portaobjetos y mandos."""
    B = c.B; sc = c.sc
    def put(mat, g, h, bev=.004, dep=.02, crown=0.0, **k):
        m = _flip(panel(B, 'P', g, off=-off - h, edge=0, shrink=0, rim=False, tol=9, hmax=.09)); r = []
        for q in polys(g):   # canto redondeado hacia la chapa
            P = B.liftP(ring(q.exterior, .015)); N = B.normal(P); a = P - N * (off + h); b_ = P - N * max(off + h - dep, .012); r.append(loft(np.array([a, b_]), cap=False, angle=40))
        for rr in r:
            g_ = np.cross(rr.v[rr.f[:, 1]] - rr.v[rr.f[:, 0]], rr.v[rr.f[:, 2]] - rr.v[rr.f[:, 0]]); ctr = rr.v.mean(0); s = np.sum(np.einsum('ij,ij->i', g_, rr.v[rr.f].mean(1) - ctr)); sc.both(I, mat, rr if s > 0 else _flip(rr))
        sc.both(I, mat, m)
    for x0, x1 in doors:
        xs = np.linspace(x0, x1, 14); L = x1 - x0; up = [(x, belt(x) - .008) for x in xs]; Pg = lambda lo, hi: rounded(Polygon(lo + hi[::-1]), .02)
        put('interior_dark', Pg([(x, zlo + .02) for x in xs], up), 0); put('seat', Pg([(x, belt(x) - .115) for x in xs[1:-1]], [(x, belt(x) - .020) for x in xs[1:-1]]), .014)
        z = belt(xs[7]); put('seat_insert', Pg([(x, z - .255) for x in xs[1:-3]], [(x, z - .130) for x in xs[1:-2]]), .010)
        put('interior_mid', Pg([(x, z - .128) for x in xs[1:-1]], [(x, z - .118) for x in xs[1:-1]]).buffer(.004), .016, dep=.008)
        ar = Polygon([(x0 + .14 * L, z - .315), (x1 - .12 * L, z - .285), (x1 - .10 * L, z - .245), (x0 + .20 * L, z - .262)]).buffer(.012); put('interior_dark', ar, .055, dep=.055)
        put('gloss_black', box(x0 + .26 * L, z - .268, x0 + .26 * L + .16, z - .252).buffer(.006), .060, dep=.01)
        for i in range(2): put('interior_mid', box(x0 + .28 * L + i * .055, z - .266, x0 + .28 * L + .035 + i * .055, z - .254), .064, dep=.005)
        put('chrome', rounded(Polygon([(x0 + .20 * L, z - .185), (x0 + .20 * L + .10, z - .182), (x0 + .20 * L + .10, z - .160), (x0 + .20 * L, z - .162)]), .009), .018, dep=.008)
        sp = Point(x0 + .20 * L, zlo + .16).buffer(.085, 24); put('interior_mid', sp.difference(sp.buffer(-.007)), .010, dep=.01); put('screen_mesh', sp.buffer(-.007), .006, dep=.01)
        put('interior_dark', rounded(Polygon([(x0 + .36 * L, zlo + .04), (x1 - .10 * L, zlo + .04), (x1 - .08 * L, zlo + .20), (x0 + .34 * L, zlo + .18)]), .02), .030, dep=.03)


def liners(c, blk, off=.030):
    """Revestimiento interior de pilares y marcos."""
    for q, ctr in c.sym(blk.buffer(-.004)):
        m = _flip(panel(c.B, 'P', q, off=-off, edge=0, shrink=0, rim=False, tol=10, hmax=.08)); c.sc.add(I, 'pillar', m) if ctr else c.sc.both(I, 'pillar', m)


def build(c, rows, floor, xdash, zdash, wid, leather='seat', accent='interior_mid', roof_z=None, hbase=None, tub=None, wheel_y=-.36, wheel_x=None, seat_w=.52):
    """rows: [(x, z, tipo)] con tipo 'front'|'bench'. wid: semiancho interior."""
    sc = c.sc; xd, zd = xdash, zdash; from wheels import outward
    for x, z, t in rows:
        if t == 'front':
            S = seat(seat_w)
            for y in (-.365, .365):
                for k, m in S.items(): sc.add(I, k, m.move((x, y, z)))
                s = np.sign(y); sc.add(I, 'interior_dark', rbox((x + .02, y - s * .29, z - .03), (.05, .022, .15), .008)); sc.add(I, 'red_plastic', rbox((x + .02, y - s * .29, z + .046), (.022, .014, .006), .002))
                p = spath([(x + .22, y + s * (wid - .365 - .02), z + .72), (x + .13, y + s * .16, z + .60), (x + .25, y + s * .22, z + .30), (x + .16, y + s * .27, z - .05)], 26) if False else np.array([(x + .30, s * (wid - .015), a) for a in np.linspace(z + .80, z - .05, 20)])
                sc.add(I, 'belt', sweep(p, rrect(.046, .0016, .0006), up=(0, -s, 0)))
        else:
            w = 2 * wid - .16; S = seat(w, back=.60, bench=True, heads=(-.36, 0, .36))
            for k, m in S.items(): sc.add(I, k, m.move((x, 0, z)))
    # salpicadero: volumen superior acolchado, hombro, franja decorativa y zona inferior
    yy = np.linspace(-wid, wid, 41); k = np.abs(yy) / wid; bx = -.055 * k ** 3
    P = [(-.38, -.03), (-.20, .018), (-.04, .040), (.06, .042), (.112, .030), (.140, .004), (.146, -.020), (.138, -.036), (.118, -.046), (.120, -.110), (.142, -.122), (.146, -.150), (.128, -.215), (.085, -.330), (-.02, -.42), (-.38, -.42)]
    pr = dens(np.array(P + P[:1]), .018, False)[:-1]; S = []
    for y, b, kk in zip(yy, bx, k):
        h = .030 * np.exp(-((y - wheel_y) / .19) ** 6); q = pr[:, 1] * (1 - .06 * kk ** 4); S.append(np.column_stack([xd + pr[:, 0] + b, np.full(len(pr), y), zd + q + np.where(pr[:, 1] > -.01, h * np.clip((pr[:, 0] + .2) / .2, 0, 1), 0)]))
    sc.add(I, 'interior_dark', loft(S, angle=38))
    strip = lambda h, w, mat, dx, dz, lo=-1., hi=1.: sc.add(I, mat, sweep(np.column_stack([xd + dx + bx, yy, np.full(41, zd + dz)])[(yy > lo * wid) & (yy < hi * wid)], rrect(h, w, min(h, w) * .35), up=(1, 0, .12)))
    strip(.052, .010, 'dash_trim', .121, -.078, -.985, .985); strip(.005, .012, 'chrome_dark', .124, -.050, -.985, .985); strip(.0022, .003, 'stitch', .118, .031, -.97, .97)
    for y, w in ((-wid + .105, .15), (-.115, .105), (.115, .105), (wid - .105, .15)):   # aireadores con lamas
        b = -.055 * (abs(y) / wid) ** 3; o = (xd + .128 + b, y, zd - .078); q = Polygon(rrect(w, .058, .010)); sc.add(I, 'interior_mid', prism(q.difference(q.buffer(-.005)), 0, .012, .002).xf(M_, o)); sc.add(I, 'gloss_black', prism(q.buffer(-.004), 0, .002, 0, back=False).xf(M_, o))
        for d in (-.0165, -.0055, .0055, .0165): sc.add(I, 'interior_dark', rbox((o[0] + .006, y, o[2] + d), (.009, w - .012, .0028), .001).xf(np.eye(3)))
        sc.add(I, 'chrome', rbox((o[0] + .012, y, o[2]), (.006, .018, .008), .002))
    def screen(y, w, h, mat, dx, dz): o = (xd + dx, y, zd + dz); sc.add(I, 'gloss_black', prism(Polygon(rrect(w + .020, h + .020, .010)), -.012, .006, .003).xf(M_, o)); m = prism(Polygon(rrect(w, h, .004)), 0, .0064, 0, back=False); m.uv = np.column_stack([m.v[:, 0] / w + .5, .5 - m.v[:, 1] / h]); sc.add(I, mat, m.xf(M_, o))
    screen(0, .275, .118, 'screen_nav', .100, .088); screen(wheel_y, .262, .098, 'screen_dash', .058, .078)
    q = Polygon(rrect(.24, .034, .006)); sc.add(I, 'gloss_black', prism(q, 0, .008, .002).xf(M_, (xd + .132, 0, zd - .138)))   # climatización
    for y in (-.095, .095): sc.add(I, 'chrome_dark', outward(lathe([(.0005, .020), (.013, .020), (.0145, .017), (.0150, 0)], 28, 30)).xf(np.column_stack([[0, 1, 0], [.98, 0, .18], [-.18, 0, .98]]), (xd + .136, y, zd - .138)))
    for y in np.arange(-.06, .061, .024): sc.add(I, 'interior_mid', rbox((xd + .142, y, zd - .138), (.005, .018, .014), .002))
    # volante
    cxw = wheel_x or xd + .40; T = rot('y', -25); a = np.linspace(0, 2 * np.pi, 65)[:-1]; flat = np.where(np.sin(a) < -.86, .985, 1); R = np.column_stack([0 * a, .186 * np.cos(a), .182 * np.sin(a) * flat]); S = []; b = np.linspace(0, 2 * np.pi, 14, endpoint=False)
    for i in range(64): n = R[i] / np.linalg.norm(R[i]); g = 1 + .14 * np.exp(-((abs(np.degrees(a[i]) % 180 - 25) if a[i] < np.pi else 99) / 14) ** 2) if False else 1; S.append(R[i] + np.outer(np.cos(b) * .0150 * g, n) + np.outer(np.sin(b) * .0175 * g, [1, 0, 0]))
    sc.add(I, 'seat', outward(loft(np.array(S), cap=False, closed_v=True, angle=60)).xf(T, (cxw, wheel_y, zd)))
    pad = loft([np.column_stack([np.full(40, h), sellipse(w_, h_, 3.2, 40)[:, 0], sellipse(w_, h_, 3.2, 40)[:, 1] - .006]) for h, w_, h_ in ((-.030, .150, .130), (.006, .160, .142), (.020, .148, .130), (.026, .110, .095))], angle=50); arms = []
    for s in (-1, 1):
        arms.append(loft([np.column_stack([rrect(.020, hh, .007)[:, 0] - .002, np.full(20, s * y), rrect(.020, hh, .007)[:, 1] + .004]) for y, hh in ((.05, .062), (.10, .052), (.150, .044), (.180, .040))], angle=45)); sc.add(I, 'gloss_black', rbox((.012, s * .118, .006), (.008, .052, .034), .006).xf(T, (cxw - .002, wheel_y, zd)))
        for u, v in ((-.014, 0), (.014, 0), (0, .009), (0, -.009)): sc.add(I, 'interior_mid', rbox((.018, s * .118 + u, .006 + v), (.004, .009, .007), .0015).xf(T, (cxw - .002, wheel_y, zd)))
    arms.append(loft([np.column_stack([rrect(.018, ww, .006)[:, 0], rrect(.018, ww, .006)[:, 1], np.full(20, z)]) for z, ww in ((-.05, .075), (-.10, .056), (-.176, .050))], angle=45)); sc.add(I, 'interior_dark', cat([pad]).xf(T, (cxw - .010, wheel_y, zd))); sc.add(I, 'interior_mid', cat(arms).xf(T, (cxw - .010, wheel_y, zd)))
    sc.add(I, 'chrome', prism(three_diamonds(.046), 0, .003, .0008).xf(T @ np.column_stack([[0, 1, 0], [0, 0, 1], [1, 0, 0]]), (cxw + .014, wheel_y, zd + .010))); sc.add(I, 'interior_dark', loft([np.column_stack([np.full(24, 0.) + x, sellipse(w_, h_, 3, 24)[:, 0], sellipse(w_, h_, 3, 24)[:, 1]]) for x, w_, h_ in ((-.30, .13, .12), (-.10, .11, .10), (-.03, .085, .080))], angle=50).xf(T, (cxw, wheel_y, zd)))
    for s in (-1, 1): sc.add(I, 'interior_dark', sweep(spath([(-.065, s * .04, .005), (-.060, s * .11, .012), (-.050, s * .175, .022)], 8), rrect(.016, .011, .004), up=(1, 0, 0)).xf(T, (cxw, wheel_y, zd)))
    # consola central: flancos, tapa negra brillante, selector, portavasos y apoyabrazos
    x1 = rows[0][0] + .12; top = floor + .37; S = []
    for x, h, ww in ((xd + .02, zd - .20, .125), (xd + .18, zd - .25, .125), (xd + .34, top + .01, .118), (x1 - .24, top, .118), (x1 + .20, top - .01, .112), (x1 + .24, top - .07, .108)): q = rrect(2 * ww, h - floor, .022); S.append(np.column_stack([np.full(len(q), x), q[:, 0], q[:, 1] + (h + floor) / 2]))
    sc.add(I, 'interior_dark', loft(S, angle=40)); L0, L1 = xd + .32, x1 - .20; pl = Polygon(rrect(L1 - L0, .165, .02)); cc = np.array([(L0 + L1) / 2, 0, top + .002]); cup = [Point((L1 - L0) * .28 - .02, s * .041).buffer(.036, 24) for s in (-1, 1)]
    sc.add(I, 'gloss_black', prism(pl.difference(unary_union(cup)), 0, .006, .002).move(cc)); sc.add(I, 'chrome_dark', prism(pl.buffer(.004).difference(pl), -.002, .0065, .0015).move(cc))
    for q in cup: x, y = q.centroid.coords[0]; m = lathe([(.036, .006), (.036, -.05), (.0005, -.05)], 28, 30); sc.add(I, 'carpet', m.xf(np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0.]]), cc + [x, y, 0])); r = Point(x, y).buffer(.0385, 24); sc.add(I, 'chrome_dark', prism(r.difference(r.buffer(-.0035)), .004, .0085, .001).move(cc))
    g = cc + [-(L1 - L0) * .22, 0, 0]; sc.add(I, 'interior_dark', loft([np.column_stack([sellipse(a_, b_, 3, 24) + [d, 0], np.full(24, z)]) + g for z, a_, b_, d in ((.004, .075, .060, 0), (.025, .040, .034, .002), (.052, .036, .036, .010), (.078, .050, .044, .014), (.092, .046, .040, .014), (.097, .030, .026, .014))], angle=50)); sc.add(I, 'chrome', loft([np.column_stack([sellipse(.0375, .0365, 3, 24) + [d, 0], np.full(24, z)]) + g for z, d in ((.044, .008), (.054, .010))], angle=40))
    sc.add(I, 'seat', loft([np.column_stack([rrect(.34 - i, .205 - i, .03 - i * .3), np.full(20, z)]) + [x1 + .02, 0, top + .025] for z, i in ((0, .006), (.008, 0), (.045, 0), (.058, .012), (.062, .035))], angle=50))
    # pedales, espejo y viseras
    for y, w in ((wheel_y - .02, .085), (wheel_y + .115, .045)): sc.add(I, 'metal_dark', rbox((xd + .06, y, floor + .17), (.02, w, .075), .006)); sc.add(I, 'interior_dark', tube(np.array([[xd + .02, y, floor + .40], [xd + .05, y, floor + .18]]), .009, 8))
    if roof_z:
        o = np.array([xd + .36, 0, roof_z - .115]); S = [np.column_stack([np.full(32, h), rrect(w, hh, .022, 8)[:, 0], rrect(w, hh, .022, 8)[:, 1]]) + o for h, w, hh in ((-.030, .13, .035), (-.012, .225, .062), (.004, .236, .068), (.010, .232, .064))]; sc.add(I, 'interior_dark', loft(S, angle=45)); m = prism(Polygon(rrect(.224, .056, .018, 8)), 0, .0108, 0, back=False); sc.add(I, 'mirror', m.xf(np.column_stack([[0, 1, 0], [0, 0, 1], [1, 0, 0]]).astype(float), o)); sc.add(I, 'interior_dark', tube(np.array([o + [-.02, 0, .01], o + [-.06, 0, .075]]), .009, 10))
