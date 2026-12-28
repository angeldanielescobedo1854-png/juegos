"""Ruedas: neumático con tacos reales, llanta por diseño, disco, pinza y tuercas.
Plano de la rueda (a,b) = (derecha, arriba) vista desde fuera; exterior = +y."""
import numpy as np
from shapely.geometry import Polygon, Point, LineString, box
from shapely.affinity import rotate, translate, scale
from shapely.ops import unary_union
from surf import Mesh, cat, rounded
from prims import lathe, prism, facet, ellipsoid, three_diamonds, tube, rrect

TOY = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)  # (a,b,h) -> x=-a, z=b, y=h: se lee igual desde fuera en ambos lados


def pol(*p): return Polygon([(r * np.cos(np.radians(a)), r * np.sin(np.radians(a))) for r, a in p])
def arc(r, a0, a1, n=14): return [(r, a) for a in np.linspace(a0, a1, n)]
def spin(p, n, a0=0): return unary_union([rotate(p, a0 + 360 * k / n, origin=(0, 0)) for k in range(n)])
def ann(a, b): return Point(0, 0).buffer(b, 64).difference(Point(0, 0).buffer(a, 64))
def bar(p, q, w0, w1):
    p, q = np.array(p, float), np.array(q, float); d = q - p; n = np.array([-d[1], d[0]]) / np.linalg.norm(d)
    return Polygon([p + n * w0 / 2, q + n * w1 / 2, q - n * w1 / 2, p - n * w0 / 2])


def design(k):
    """-> (base oscura, cara mecanizada) en unidades de radio de llanta."""
    hub = Point(0, 0).buffer(.25, 32); lip = ann(.93, 1.0); disc = Point(0, 0).buffer(.99, 64)
    if k == 'swirl5':        # Outlander Sport 18"
        m = Polygon([(.15, -.215), (.225, -.27), (.15, -.965), (-.235, -.94)])
        d = Polygon([(-.05, -.18), (.3, -.15), (.46, -.42), (.34, -.93), (-.27, -.96)])
        s = Polygon([(.30, -.30), (.42, -.48), (.36, -.78), (.24, -.70)])
        return unary_union([hub, lip, spin(d, 5).difference(spin(s, 5))]), rounded(spin(m, 5), .008).intersection(disc)
    if k == 'y6':            # L200 2027, acero plateado
        w1 = rounded(Polygon([(.45, -.085), (.45, .085), (.60, .135), (.86, .135), (.86, -.135), (.60, -.135)]), .03)
        w2 = rounded(Polygon([(.60, 0), (.87, .115), (.87, -.115)]).buffer(.012), .02)
        b = Point(0, 0).buffer(1, 64).difference(unary_union([spin(w1, 6), spin(w2, 6, 30)])); return b, None
    if k == 'm12':           # L200 2026 / GSR 18"
        w = rounded(Polygon([(.40, -.03), (.40, .03), (.88, .115), (.88, -.115)]), .02)
        n = rounded(Polygon([(.66, -.012), (.66, .012), (.86, .03), (.86, -.03)]), .008)
        b = Point(0, 0).buffer(1, 64).difference(spin(w, 12)); m = ann(.36, .955).difference(spin(w.buffer(.018), 12)).difference(spin(n, 6, 15)); return b, m
    if k == 'blade5':        # Outlander 20"
        m = rounded(Polygon([(.24, -.085), (.24, .085), (.955, .135), (.965, -.10)]), .012)
        w = rounded(pol((.36, 33), (.36, 39), (.90, 50), (.90, 23)), .015)
        f0 = rounded(pol((.30, 30), (.30, 42), (.80, 54), (.95, 49), (.95, 24), (.80, 19)), .012); f = f0.difference(rounded(f0.buffer(-.045), .01))
        d = unary_union([hub, lip, spin(m.buffer(.03), 5), spin(f0.difference(f0.buffer(-.07)), 5)])
        return rotate(d, 12, origin=(0, 0)), rotate(unary_union([spin(m, 5), spin(f.buffer(-.006), 5)]), 12, origin=(0, 0))
    if k == 'hook5':         # PHEV
        m = rounded(Polygon([(-.10, -.165), (-.07, -.235), (-.93, -.225)] + [(.965 * np.cos(np.radians(a)), .965 * np.sin(np.radians(a))) for a in np.linspace(192, 146, 16)] +
                    [(.86, 146)][:0] + [(.84 * np.cos(np.radians(a)), .84 * np.sin(np.radians(a))) for a in (147, 152, 160, 168, 180)] + [(-.80, -.14)]), .008)
        d1 = bar((-.12, 0), (-.93, .17), .12, .10); d2 = bar((-.45, .03), (-.80, .50), .08, .08)
        return unary_union([hub, lip, spin(m.buffer(.025), 5), spin(d1, 5, -22), spin(d2, 5, -22)]).intersection(disc), spin(m, 5)
    if k == 'tri5':          # Xpander Cross 17"
        a = bar((.05, .12), (-.02, .96), .13, .20); b = bar((.03, .50), (.44, .86), .15, .17); c = bar((.0, .60), (-.30, .90), .07, .10)
        m = unary_union([spin(a, 5), spin(b, 5), spin(c, 5)]); base = unary_union([hub, lip, m.buffer(.02)])
        return base.intersection(Point(0, 0).buffer(1, 64)), rounded(unary_union([m, ann(.90, .965)]).intersection(ann(.2, .965)), .01)
    if k == 'turb5':         # Xpander
        t = lambda r, a: (r, a); p = [(.20, 60), (.45, 72), (.70, 78), (.95, 78)] + arc(.95, 78, 118, 8) + [(.78, 112), (.55, 104), (.20, 110)]
        w = rounded(pol((.52, 86), (.80, 92), (.84, 107), (.60, 99)), .01)
        return unary_union([hub, lip, rounded(spin(pol(*p), 6).difference(spin(w, 6)), .012)]), None
    if k == 'multi8':        # Mirage G4 15"
        b1 = bar((.18, .055), (.96, .075), .055, .07); b2 = bar((.18, -.055), (.96, -.075), .055, .07)
        return unary_union([Point(0, 0).buffer(.30, 32), ann(.91, 1), spin(b1, 8), spin(b2, 8), spin(bar((.62, .05), (.95, .20), .035, .05), 8), spin(bar((.62, -.05), (.95, -.20), .035, .05), 8)]), None
    raise KeyError(k)


def tyre(R, rr, w, kind='road'):
    """Perfil torneado + tacos independientes."""
    h = w / 2; g = .008 if kind == 'road' else .011; s = R - rr
    P = [(rr - .004, -h * .80), (rr + .006, -h * .88), (rr + .014, -h * .90), (rr + s * .22, -h * .97), (rr + s * .45, -h * 1.0), (rr + s * .62, -h * .985), (rr + s * .64, -h * .995), (rr + s * .67, -h * .975),
         (rr + s * .82, -h * .925), (R - s * .10 - .002, -h * .86), (R - g - .003, -h * .78), (R - g, -h * .60)]
    P = P + [(R - g, -h * .2), (R - g, h * .2)] + [(r, -y) for r, y in P[::-1]]
    base = lathe(P, 96, 40)
    n = 60 if kind == 'road' else 42; V, F = [], []; k = 0
    ribs = [(-.80, -.50, .35), (-.44, -.17, -.3), (-.11, .11, 0), (.17, .44, .3), (.50, .80, -.35)] if kind == 'road' else [(-.86, -.46, .25), (-.38, -.05, -.35), (.05, .38, .35), (.46, .86, -.25)]
    gap = .16 if kind == 'road' else .26
    for ia, (y0, y1, sk) in enumerate(ribs):
        for i in range(n):
            c = i + (.5 if ia % 2 else 0) * 1.0
            for (u0, u1) in [(c + gap / 2, c + 1 - gap / 2)]:
                ys = np.array([y0, (y0 + y1) / 2, y1]) * h; q = []
                for lev, dr, ins in ((0, -g * 1.3, 0), (1, -.0006, .0), (2, .0006, .012)):
                    for j, y in enumerate(ys):
                        t = (y / h - (y0 + y1) / 2) * sk * 2.2; drop = .010 * max(0, abs(y / h) - .55) / .3
                        for m, u in enumerate((u0 + ins, (u0 + u1) / 2, u1 - ins)):
                            a = 2 * np.pi * (u + t) / n; r = R + dr - drop; q.append((r * np.cos(a), y * (1 - ins * .6), r * np.sin(a)))
                V += q
                T = lambda l, j, m: k + l * 9 + j * 3 + m
                for j in range(2):
                    for m in range(2): a, b, c2, d = T(2, j, m), T(2, j, m + 1), T(2, j + 1, m), T(2, j + 1, m + 1); F += [(a, b, c2), (b, d, c2)]
                lp = [(0, 0), (0, 1), (0, 2), (1, 2), (2, 2), (2, 1), (2, 0), (1, 0)]
                for e in range(8):
                    (j0, m0), (j1, m1) = lp[e], lp[(e + 1) % 8]
                    for l in (0, 1): a, b, c2, d = T(l, j0, m0), T(l, j1, m1), T(l + 1, j0, m0), T(l + 1, j1, m1); F += [(a, b, c2), (b, d, c2)]
                k += 27
    V = np.array(V); F = np.array(F); ce = V.reshape(-1, 27, 3).mean(1).repeat(np.bincount(np.array(F)[:, 0] // 27), 0)
    g_ = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); bad = np.einsum('ij,ij->i', g_, V[F].mean(1) - ce * np.array([.97, .97, .97])) < 0; F[bad] = F[bad][:, ::-1]
    return cat([base if _out(base) else flip(base), facet(V, F, 40)])


def _out(m):
    a, b, c = (m.v[m.f[:, i]] for i in range(3)); return np.sum(np.einsum('ij,ij->i', a, np.cross(b, c))) > 0
def flip(m): return Mesh(m.v, -m.n, m.f[:, ::-1], m.uv)


def outward(m): return m if _out(m) else flip(m)


def build(scene, comp, R, rim, width, kind, tread='road', face='wheel_silver', dark='wheel_dark', lugs=5, dish=.022, cap='wheel_dark'):
    """rim = radio visible de llanta. Añade todas las piezas a `comp` (origen en el buje)."""
    scene.add(comp, 'tire', tyre(R, rim + .004, width, tread))
    y1 = width / 2 * .80      # plano exterior de la llanta
    # aro: labio + canal interior
    lip = [(rim * .945, y1 - .020), (rim * .955, y1 - .004), (rim * .975, y1 + .001), (rim + .004, y1 + .002), (rim + .009, y1 - .002), (rim + .009, y1 - .012), (rim, y1 - .016)]
    scene.add(comp, face if kind in ('y6', 'multi8', 'turb5') else 'wheel_lip' if face != 'wheel_black' else 'wheel_black', outward(lathe(lip + [(rim * .93, y1 - .016)], 96, 40)))
    inn = [(rim * .945, y1 - .012), (rim * .93, y1 - .05), (rim * .90, y1 - .075), (rim * .90, -y1 + .03), (rim + .005, -y1), (rim + .005, -y1 + .02)]
    b = lathe(inn, 72, 40); b = b if np.sum(np.einsum('ij,ij->i', b.n, -b.v * [1, 0, 1])) > 0 else flip(b); scene.add(comp, dark, b)
    base, mach = design(kind); base = scale(base, rim * .965, rim * .965, origin=(0, 0)); 
    zf = lambda a, b_: -dish * (1 - np.clip((a * a + b_ * b_) / rim ** 2, 0, 1)) ** 1.0 + .010 * np.exp(-(a * a + b_ * b_) / (rim * .22) ** 2)
    solid = kind in ('y6', 'multi8', 'turb5')
    m = prism(base, -.034, 0, .0035, step=.012, zf=zf, back='follow', hmax=.035); scene.add(comp, face if solid else dark, m.xf(TOY, (0, y1 - .010, 0)))
    if mach is not None:
        mach = scale(mach, rim * .965, rim * .965, origin=(0, 0)); m = prism(mach, -.004, 0, .0012, step=.010, zf=zf, back=False, hmax=.03); scene.add(comp, face, m.xf(TOY, (0, y1 - .0085, 0)))
    yc = y1 - .010 - dish + .010
    # buje, tapa y emblema
    scene.add(comp, cap, outward(lathe([(0.0005, yc + .008), (.022, yc + .008), (.027, yc + .005), (.029, yc - .004)], 32, 30)))
    scene.add(comp, 'chrome', prism(three_diamonds(.038), 0, .0015, .0004).xf(TOY, (0, yc + .0078, 0)))
    pcd = .057 if lugs == 5 else .070
    for i in range(lugs):
        a = np.pi / 2 + 2 * np.pi * i / lugs; c = np.array([pcd * np.cos(a), 0, pcd * np.sin(a)])
        scene.add(comp, 'wheel_black', outward(lathe([(.0135, yc - .004 - .010), (.0135, yc - .0035), (.0115, yc - .0025)], 14, 30)).move(c))
        hx = Polygon([(.0092 * np.cos(t), .0092 * np.sin(t)) for t in np.arange(6) * np.pi / 3]); scene.add(comp, 'chrome', prism(hx, -.012, .006, .0015).xf(TOY, c + [0, yc - .004, 0]))
    # freno
    rd = min(rim * .74, .165); yb = y1 - .085
    scene.add(comp, 'brake_disc', outward(lathe([(.062, yb + .004), (rd - .004, yb + .004), (rd, yb + .002), (rd, yb - .018), (.062, yb - .018)], 72, 30)))
    scene.add(comp, 'under', outward(lathe([(.0005, yb + .038), (.050, yb + .038), (.060, yb + .030), (.070, yb - .02), (.0005, yb - .02)], 40, 30)))
    t = [(rd * 1.03, a) for a in np.linspace(150, 208, 10)] + [(rd * .62, a) for a in np.linspace(205, 153, 8)]
    scene.add(comp, 'caliper', prism(rounded(pol(*t), .008), -.045, .024, .006).xf(TOY, (0, yb, 0)))
    # válvula
    va = np.radians(-70); scene.add(comp, 'tire', tube(np.array([[rim * .9 * np.cos(va), y1 - .03, rim * .9 * np.sin(va)], [rim * .87 * np.cos(va), y1 - .006, rim * .87 * np.sin(va)]]), .004, 8))
