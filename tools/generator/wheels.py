"""Ruedas: neumático esculpido (flanco con inscripciones, hombros, surcos y laminillas) y llanta con
radios en relieve a varios niveles, garganta, disco ventilado, pinza y tuercas.
Plano de la rueda (a,b) = (derecha, arriba) vista desde fuera; exterior = +y."""
import numpy as np, triangle as tr
from scipy.spatial import cKDTree
from shapely.geometry import Polygon, Point, LineString, box
from shapely.affinity import rotate, translate, scale
from shapely.ops import unary_union
from surf import Mesh, cat, rounded, ring, polys
from prims import lathe, prism, facet, ellipsoid, three_diamonds, tube, rrect, text

TOY = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)  # (a,b,h) -> x=-a, z=b, y=h: se lee igual desde fuera en ambos lados


def pol(*p): return Polygon([(r * np.cos(np.radians(a)), r * np.sin(np.radians(a))) for r, a in p])
def arc(r, a0, a1, n=14): return [(r, a) for a in np.linspace(a0, a1, n)]
def spin(p, n, a0=0): return unary_union([rotate(p, a0 + 360 * k / n, origin=(0, 0)) for k in range(n)])
def ann(a, b): return Point(0, 0).buffer(b, 96).difference(Point(0, 0).buffer(a, 96))
def bar(p, q, w0, w1):
    p, q = np.array(p, float), np.array(q, float); d = q - p; n = np.array([-d[1], d[0]]) / np.linalg.norm(d)
    return Polygon([p + n * w0 / 2, q + n * w1 / 2, q - n * w1 / 2, p - n * w0 / 2])


def relief(geom, prof, zf, wall, step=.006, hmax=.016, angle=28):
    """Pieza en relieve: prof = [(distancia al canto, caída)] desde el canto hacia dentro; wall = profundidad del costado."""
    out = []; pf = np.array(prof, float)
    for pg in polys(geom):
        rs = [ring(pg.exterior, step)] + [ring(h, step) for h in pg.interiors]; rs = [r for r in rs if len(r) >= 3]; nb = len(rs)
        for d in pf[1:, 0]:
            for ip in polys(pg.buffer(-d, join_style=2, mitre_limit=2)):
                rs += [r for r in [ring(ip.exterior, step)] + [ring(h, step) for h in ip.interiors] if len(r) >= 3]
        V = np.concatenate(rs); seg = []; k = 0
        for r in rs: n = len(r); seg += [[k + i, k + (i + 1) % n] for i in range(n)]; k += n
        dc = dict(vertices=V, segments=np.array(seg)); hs = [Polygon(h).representative_point().coords[0] for h in pg.interiors if Polygon(h).area > 1e-9]
        if hs: dc['holes'] = np.array(hs)
        T = tr.triangulate(dc, 'pq18a%.8fYY' % (hmax ** 2 * .43)); q, f = T['vertices'], T['triangles']
        bd = np.concatenate([np.array([pg.exterior.interpolate(t).coords[0] for t in np.arange(0, pg.exterior.length, step / 4)])] + [np.array([h.interpolate(t).coords[0] for t in np.arange(0, h.length, step / 4)]) for h in pg.interiors])
        dd = cKDTree(bd).query(q)[0]; dd[dd < step / 7] = 0; z = zf(q[:, 0], q[:, 1]) - np.interp(dd, pf[:, 0], pf[:, 1])
        a_, b_ = q[f[:, 1]] - q[f[:, 0]], q[f[:, 2]] - q[f[:, 0]]; f = np.where((a_[:, 0] * b_[:, 1] - a_[:, 1] * b_[:, 0] < 0)[:, None], f[:, ::-1], f)
        out.append(facet(np.column_stack([q, z]), f, angle)); k = 0
        for r in rs[:nb]:
            n = len(r); zz = z[k:k + n]; k += n; j = np.arange(n); jj = (j + 1) % n; t = np.roll(r, -1, 0) - np.roll(r, 1, 0); nn = np.stack([t[:, 1], -t[:, 0]], 1); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
            v = np.vstack([np.column_stack([r, zz]), np.column_stack([r + nn * wall * .10, zz - wall])]); F = np.vstack([np.stack([j, j + n, jj], 1), np.stack([jj, j + n, jj + n], 1)])
            g = np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]]); F = F if np.sum(g[:, :2] * nn[F[:, 0] % n]) > 0 else F[:, ::-1]; w = facet(v, F, 40)
            out.append(w)
    return cat(out)


def design(k):
    """-> capas [(nivel, material, polígono, tipo de canto)] en unidades de radio de llanta. nivel: metros bajo el plano exterior."""
    hub = Point(0, 0).buffer(.255, 48); lip = ann(.925, 1.0); disc = Point(0, 0).buffer(.99, 96); R = lambda p, r=.012: rounded(p, r)
    if k == 'swirl5':        # Outlander Sport 18": hoja mecanizada que se abre hacia el aro + faceta gris + fondo negro
        rt = lambda q, a: [(x * np.cos(np.radians(a)) - y * np.sin(np.radians(a)), x * np.sin(np.radians(a)) + y * np.cos(np.radians(a))) for x, y in q]; ar = lambda r, a, b, n=12: [(r * np.cos(np.radians(x)), r * np.sin(np.radians(x))) for x in np.linspace(a, b, n)]
        ven = Polygon([(-.243, .06), (-.243, .814), (-.036, .966)] + ar(.968, 91.5, 58.5) + [(.500, .722), (-.040, .372), (-.150, .115)])                    # hueco entre hojas
        op = R(Polygon([(-.085, .335), (-.048, .545), (.030, .700), (.115, .775), (.300, .765), (.420, .700), (.47, .69), (-.02, .372)]), .012).intersection(ven)     # calado
        core = unary_union([Point(0, 0).buffer(.215, 48), spin(Point(-.147, .192).buffer(.085, 24), 5)]); face = Point(0, 0).buffer(.988, 128).difference(spin(ven, 5)).difference(core.buffer(.004)); cr = Point(0, 0).buffer(.845, 96)
        lean = lambda s0, s1: (lambda a, b: s0 * np.clip(((np.degrees(np.arctan2(b, a)) - 107) % 72) / 40 - .5, -.6, .6) + s1 * np.clip(np.hypot(a, b) / .2348 - .845, 0, 1))
        return [(.020, 'd', unary_union([core, spin(ven.buffer(.03).difference(op), 5)]).intersection(Point(0, 0).buffer(.975, 96)), 's'), (.010, 'd', spin(ven.difference(ven.intersection(Polygon([(-.17, 0), (-.17, .775), (.0, .895), (.6, .85), (.6, 0)]))).buffer(-.004), 5), 'b'),
                (.012, 'd', core.buffer(-.004), 'r'), (0, 'f', face.intersection(cr.buffer(-.0012)), 'b', lean(.0075, 0)), (0, 'f', face.difference(cr.buffer(.0012)), 'b', lean(.0045, -.050))]
    if k == 'y6':            # L200 2027 16": seis radios en Y, seis ventanas grandes, seis pequeñas y alojamientos hexagonales de tuerca (vista lateral)
        w1 = R(Polygon([(-.095, .455), (-.135, .60), (-.165, .845), (.165, .845), (.135, .60), (.095, .455), (.05, .425), (-.05, .425)]), .022); w2 = R(Polygon([(-.060, .625), (-.128, .895), (.128, .895), (.060, .625)]), .014)
        pk = R(Polygon([(.112 * np.cos(t), .342 + .112 * np.sin(t)) for t in np.arange(6) * np.pi / 3]), .012); sl = lambda a, b: -.020 * np.clip(.50 - np.hypot(a, b) / .2186, 0, .22)
        return [(.013, 'f', Point(0, 0).buffer(.50, 64).difference(spin(w1, 6, 30)), 's'), (0, 'f', Point(0, 0).buffer(1, 96).difference(unary_union([spin(w1, 6, 30), spin(w2, 6), spin(pk, 6)])), 'r', sl)]
    if k == 'duo6':          # L200 2026 / GSR 18": seis pares de radios con placa exterior plana y ranura central (vista lateral)
        v = R(Polygon([(-.026, .335), (-.075, .43), (-.146, .655), (-.156, .985), (.156, .985), (.146, .655), (.075, .43), (.026, .335)]), .008); t1 = Polygon([(-.095, .985), (-.090, .70), (-.046, .655), (-.046, .40), (.046, .40), (.046, .655), (.090, .70), (.095, .985)])
        cr = Point(0, 0).buffer(.632, 96); g = Point(0, 0).buffer(.986, 128).difference(spin(v, 6, 30)); core = Point(0, 0).buffer(.225, 48); sl = lambda a, b: -.012 * np.clip(np.hypot(a, b) / .2459 - .66, 0, 1); d = lambda a, b: -.004 * np.clip((.632 - np.hypot(a, b) / .2459) / .3, 0, 1)
        lg = spin(Point(0, .2835).buffer(.060, 32), 6)
        return [(.030, 'd', g.intersection(ann(.36, .93)).intersection(spin(t1.buffer(.02), 6)), 's'), (.006, 'd', g.intersection(cr.buffer(.012)).difference(spin(t1, 6)).difference(lg), 'r', d), (.012, 'd', core.union(lg.buffer(.01)), 's'), (0, 'f', g.difference(cr).difference(spin(t1.buffer(.004), 6)).buffer(-.003), 'b', sl), (.012, 'd', g.difference(cr.buffer(-.004)).difference(spin(t1, 6)).buffer(-.014), 's', sl), (.016, 'd', ann(.935, .986), 's')]
    ar = lambda r, a, b, n=12: [(r * np.cos(np.radians(x)), r * np.sin(np.radians(x))) for x in np.linspace(a, b, n)]; rim_ = Point(0, 0).buffer(.988, 128)
    if k == 'blade6':        # Outlander 20": 6 hojas anchas con chaflán y 6 marcos finos (medido en la vista lateral)
        m = R(Polygon([(-.02, .335), (.045, .80)] + ar(.985, 86, 70, 8) + [(.316, .79), (.22, .395), (.065, .234)]), .006); fr = LineString([(-.420, .60), (-.480, .835), (-.226, .935), (-.082, .335)]); th = fr.buffer(.017, join_style=2, cap_style=2)
        cr = Point(0, 0).buffer(.835, 96); core = Point(0, 0).buffer(.225, 48); sl = lambda a, b: -.045 * np.clip(np.hypot(a, b) / .2677 - .835, 0, 1); dk = unary_union([core, spin(m.buffer(.020), 6), spin(fr.buffer(.036, join_style=2), 6), ann(.90, .985)]).intersection(rim_)
        return [(.012, 'd', dk, 's'), (.004, 'd', core.buffer(-.01), 'r'), (.0045, 'f', spin(th, 6).intersection(rim_), 'b'), (0, 'f', spin(m, 6).intersection(cr.buffer(-.001)), 'b'), (0, 'f', spin(m, 6).difference(cr.buffer(.001)), 'b', sl)]
    if k == 'hook5':         # PHEV 20": 5 garfios mecanizados y radios finos oscuros
        m = R(Polygon([(-.287, .10), (-.467, .654), (-.528, .826)] + ar(.982, 122.6, 68.4, 26) + [(.214, .776), (.172, .936), (-.147, .936), (-.369, .686), (-.209, .027)]), .004); core = Point(0, 0).buffer(.225, 48); q = Polygon([(-.9, .56), (-.467, .654), (-.369, .686), (0, .80), (.5, .80), (.5, 1.1), (-.9, 1.1)])
        d1 = bar((.02, .20), (.255, .80), .060, .040); d2 = bar((.02, .20), (-.125, .93), .055, .040); sl = lambda a, b: -.040 * np.clip(np.hypot(a, b) / .2677 - .80, 0, 1)
        return [(.012, 'd', unary_union([core, spin(m.buffer(.022), 5), spin(d1, 5), spin(d2, 5), ann(.93, .985)]).intersection(rim_), 's'), (.004, 'd', core.buffer(-.01), 'r'), (0, 'f', spin(m.difference(q.buffer(.001)), 5), 'b'), (0, 'f', spin(m.intersection(q.buffer(-.001)), 5), 'b', sl)]
    if k == 'fork5':         # Xpander Cross 17" (referencia): cinco horquillas plateadas, un brazo esbelto que nace del buje y otro ancho que se abre de él
        a = Polygon([(-.20, .20), (-.02, .20), (-.055, .55), (.005, .97), (-.185, .97), (-.175, .55)]); b_ = Polygon([(-.10, .30), (-.10, .56), (-.60, .86), (-.76, .62), (-.20, .37)]); arms = spin(unary_union([a, b_]), 5)
        g = unary_union([Point(0, 0).buffer(.33, 64), arms, ann(.925, .986)]).intersection(rim_).buffer(.018).buffer(-.036).buffer(.018).intersection(rim_)
        return [(.003, 'f', g, 'r', lambda x, y: -.010 * np.clip((.62 - np.hypot(x, y) / .2285) / .45, 0, 1))]
    if k == 'cross9':        # Xpander Cross 17": tres grupos de brazos en L y tres rectos, mecanizados sobre negro
        L = Polygon([(-.515, .855), (-.33, .938), (-.195, .665), (-.085, .660), (-.085, .585), (-.326, .585)]); LL = unary_union([L, scale(L, -1, 1, origin=(0, 0))]); s1 = Polygon([(-.058, -.62), (.058, -.62), (.058, -.985), (-.058, -.985)])
        core = unary_union([Point(0, 0).buffer(.34, 48), spin(Polygon([(-.35, .60), (.35, .60), (.24, .18), (-.24, .18)]), 3), spin(Polygon([(-.20, -.25), (.20, -.25), (.075, -.62), (-.075, -.62)]), 3)]); dk = unary_union([core, spin(LL.buffer(.022, join_style=2), 3), spin(s1.buffer(.022, join_style=2), 3), ann(.93, .985)]).intersection(rim_)
        return [(.016, 'd', dk, 's'), (.004, 'd', core.buffer(-.012, join_style=2).difference(spin(box(-.055, .42, .055, .58), 3)), 'r'), (0, 'f', spin(LL, 3).intersection(rim_), 'b'), (0, 'f', spin(s1, 3).intersection(rim_), 'b')]
    if k == 'blade9':        # Xpander 17": 9 hojas mecanizadas con contrahoja gris
        m = Polygon([(-.03, -.985), (.12, -.985), (.135, -.56), (.055, -.27), (-.01, -.56)]); g = Polygon([(-.03, -.985), (-.20, -.965), (-.115, -.55), (.02, -.24), (.055, -.27), (-.01, -.56)]); core = Point(0, 0).buffer(.30, 48)
        return [(.014, 'd', unary_union([core, spin(unary_union([m, g]).buffer(.012), 9), ann(.94, .985)]).intersection(rim_), 's'), (.004, 'd', core.buffer(-.01), 'r'), (.003, 'd', spin(g.buffer(-.004), 9).intersection(rim_), 'b'), (0, 'f', spin(m, 9).intersection(rim_), 'b')]
    if k == 'tri5':          # Xpander Cross 17"
        a = bar((.05, .12), (-.02, .96), .13, .20); b = bar((.03, .50), (.44, .86), .15, .17); c = bar((.0, .60), (-.30, .90), .07, .10); m = unary_union([spin(a, 5), spin(b, 5), spin(c, 5)])
        return [(.007, 'd', unary_union([hub, lip, m.buffer(.022)]).intersection(Point(0, 0).buffer(1, 96)), 's'), (0, 'f', R(unary_union([m, ann(.90, .965)]).intersection(ann(.2, .965)), .01), 'r')]
    if k == 'turb5':         # Xpander
        p = [(.20, 60), (.45, 72), (.70, 78), (.95, 78)] + arc(.95, 78, 118, 8) + [(.78, 112), (.55, 104), (.20, 110)]; w = R(pol((.52, 86), (.80, 92), (.84, 107), (.60, 99)), .01)
        return [(0, 'f', unary_union([hub, lip, R(spin(pol(*p), 6).difference(spin(w, 6)), .012)]), 'r')]
    if k == 'prop5':         # Xpander (referencia): cinco brazos grafito que se abren hacia el aro con ligera torsión
        r = np.linspace(.16, .97, 24); w = np.interp(r, [.16, .30, .62, .85, .97], [.15, .105, .135, .205, .270]); sh = .060 * np.clip((r - .30) / .65, 0, 1) ** 2; b = Polygon(np.vstack([np.column_stack([sh - w, r]), np.column_stack([sh + w, r])[::-1]]))
        g = unary_union([Point(0, 0).buffer(.36, 64), spin(rotate(b, -45, origin=(0, 0)), 5), ann(.925, .986)]).intersection(rim_).buffer(-.03).buffer(.06).buffer(-.03).intersection(rim_)
        tw = lambda a, b_: -.004 * np.clip(np.hypot(a, b_) / .2285 - .3, 0, 1); return [(.004, 'f', g, 'r', tw)]
    if k == 'multi8':        # Mirage G4 15": 4 radios dobles en cruz y 4 diagonales partidos, punta mecanizada (medido en la vista lateral)
        c_ = Polygon([(-.205, .28), (-.205, .97), (.205, .97), (.205, .28)]).difference(Polygon([(-.030, .955), (.030, .955), (.030, .90), (.082, .80), (.082, .36), (-.082, .36), (-.082, .80), (-.030, .90)]))
        d_ = rotate(Polygon([(-.085, .32), (-.175, .97), (.175, .97), (.085, .32)]).difference(Polygon([(-.078, .945), (.078, .945), (.040, .66), (.011, .60), (.011, .36), (-.011, .36), (-.011, .60), (-.040, .66)])), 45, origin=(0, 0))
        g = R(unary_union([Point(0, 0).buffer(.345, 48), spin(c_, 4), spin(d_, 4), ann(.950, .985)]).intersection(rim_).buffer(.010).buffer(-.010), .003); cr = Point(0, 0).buffer(.71, 96); lg = spin(Point(.243, 0).buffer(.088, 32), 4)
        return [(.003, 'd', g.intersection(cr).difference(lg), 'r'), (0, 'f', g.difference(cr.buffer(.0015)), 'b')]
    raise KeyError(k)


EDGE = dict(s=[(0, .0022), (.0010, .0007), (.0022, 0)], b=[(0, .0011), (.0006, .0002), (.0012, 0)], r=[(0, .0070), (.0012, .0040), (.0030, .0018), (.0060, .0005), (.0100, 0)])


def tyre(R, rr, w, kind='road', size='225/50R18'):
    """Carcasa torneada + tacos de hombro + bandas con laminillas + inscripciones en relieve."""
    h = w / 2; g = .0075 if kind == 'road' else .010; s = R - rr; rb = R - g
    side = [(rr - .004, -h * .78), (rr + .003, -h * .865), (rr + .010, -h * .895), (rr + .0135, -h * .900), (rr + .0145, -h * .915), (rr + .018, -h * .945), (rr + .022, -h * .948), (rr + .025, -h * .935),
            (rr + s * .30, -h * .972), (rr + s * .42, -h * .994), (rr + s * .52, -h * 1.0), (rr + s * .60, -h * .994), (rr + s * .61, -h * 1.003), (rr + s * .625, -h * 1.003), (rr + s * .635, -h * .986), (rr + s * .74, -h * .955), (rr + s * .80, -h * .930)]
    P = side + [(R - s * .13 - .002, -h * .885), (rb - .007, -h * .83), (rb - .0015, -h * .74), (rb, -h * .55), (rb, 0)]; P = P + [(r, -y) for r, y in P[-2::-1]]
    out = [outward(lathe(P, 128, 32))]
    # bandas de rodadura: (y0, y1, inclinación, tacos, ancho de surco transversal)
    road = kind == 'road'; n = 68 if road else 40
    ribs = [(-.985, -.545, .55, 1), (-.475, -.185, -.55, 1), (-.115, .115, .0, 1), (.185, .475, .55, 1), (.545, .985, -.55, 1)] if road else [(-1.0, -.50, .30, 1), (-.42, -.05, -.45, 1), (.05, .42, .45, 1), (.50, 1.0, -.30, 1)]
    gap = .13 if road else .24; V, F = [], []; k = 0; side_y = np.array(side); 
    def surf(yh):   # radio de la banda en función de |y|/h: corona suave y caída en el hombro
        a = np.abs(yh); return R - .0035 * (a / .8) ** 2 - .055 * np.clip((a - .72) / .28, 0, None) ** 2.2 * (s / .115)
    for ia, (y0, y1, sk, _) in enumerate(ribs):
        ny = 7 if ia in (0, len(ribs) - 1) else 3; ys = np.linspace(y0, y1, ny); of = .5 * (ia % 2)
        for i in range(n):
            nsub = 2 if (road or i % 2) else 2   # cada taco lleva una laminilla fina
            c0, c1 = i + of + gap / 2, i + of + 1 - gap / 2; mid = (c0 + c1) / 2; sp = .018
            for u0, u1 in ((c0, mid - sp), (mid + sp, c1)):
                q = []; lev = [(-g * 1.25, 0.0), (-.0011, .0), (.0, .022)]
                for dr, ins in lev:
                    for j, yh in enumerate(ys):
                        yy = np.clip(yh, y0 + ins * .9, y1 - ins * .9); t = (yh - (y0 + y1) / 2) * sk * 1.6
                        r = surf(yh) + (dr if abs(yh) < .9 else dr * .5)
                        for u in (u0 + ins, u1 - ins): a = 2 * np.pi * (u + t) / n; yv = yy * h * (.93 if abs(yh) > .97 else 1) * .97; q.append((r * np.cos(a), yv, r * np.sin(a)))
                V += q; T = lambda l, j, m: k + l * ny * 2 + j * 2 + m
                for j in range(ny - 1): a, b, c2, d = T(2, j, 0), T(2, j, 1), T(2, j + 1, 0), T(2, j + 1, 1); F += [(a, b, c2), (b, d, c2)]
                lp = [(j, 0) for j in range(ny)] + [(j, 1) for j in range(ny - 1, -1, -1)]
                for e in range(len(lp)):
                    (j0, m0), (j1, m1) = lp[e], lp[(e + 1) % len(lp)]
                    for l in (0, 1): a, b, c2, d = T(l, j0, m0), T(l, j1, m1), T(l + 1, j0, m0), T(l + 1, j1, m1); F += [(a, c2, b), (b, c2, d)]
                k += ny * 6
    V = np.array(V); F = np.array(F); m = facet(V, F, 38); c = m.v[m.f]; g_ = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]); cen = c.mean(1)
    rad = cen * [1, 0, 1]; topf = np.abs(np.einsum('ij,ij->i', g_, rad)) > .75 * np.linalg.norm(g_, axis=1) * np.linalg.norm(rad, axis=1)
    if np.sum(np.einsum('ij,ij->i', g_[topf], rad[topf])) < 0: m = flip(m)
    out.append(m)
    # inscripciones y estrías en ambos flancos (geometría en relieve)
    r_at = lambda r: np.interp(r, [a for a, _ in side], [-b for _, b in side])
    def wrap(geom, r0, a0, up=1, dh=.0013):
        t = prism(geom, -.0006, dh, .00015, step=.0035); v = t.v; rad = r0 + v[:, 1] * up; an = np.radians(a0) - up * v[:, 0] / r0
        return facet(np.column_stack([-rad * np.cos(an), r_at(rad) + v[:, 2], rad * np.sin(an)]), t.f, 30)
    L = []; hl = min(.0135, s * .125); r1 = rr + s * .40
    for a0, tx in ((90, size), (270, size), (0, 'RADIAL TUBELESS'), (180, 'STEEL BELTED')): L.append(wrap(text(tx, hl if tx == size else hl * .55, spacing=.0016), r1 + (0 if tx == size else -.0), a0, 1))
    for a0 in (45, 135, 225, 315):
        for d in np.arange(-13, 13.1, .85): L.append(wrap(box(-.0004, -hl * .45, .0004, hl * .45), r1, a0 + d, 1, .0005))
    t = cat(L); t = t if _facing(t) else flip(t); out += [t, t.xf(np.diag([-1., -1, 1]))]
    return cat(out)


def _facing(m): c = m.v[m.f]; g = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]); return g[:, 1].sum() > 0
def _out(m):
    a, b, c = (m.v[m.f[:, i]] for i in range(3)); return np.sum(np.einsum('ij,ij->i', a, np.cross(b, c))) > 0
def flip(m): return Mesh(m.v, -m.n, m.f[:, ::-1], m.uv)
def outward(m): return m if _out(m) else flip(m)


def build(scene, comp, R, rim, width, kind, tread='road', face='wheel_silver', dark='wheel_dark', lugs=5, dish=.030, cap='wheel_dark', mid='wheel_mid', size='225/50R18'):
    """rim = radio visible de llanta. Añade todas las piezas a `comp` (origen en el buje)."""
    scene.add(comp, 'tire', tyre(R, rim + .004, width, tread, size)); y1 = width / 2 * .80; solid = kind in ('y6', 'turb5', 'prop5', 'fork5')
    # aro: pestaña redondeada, asiento y garganta
    lipm = face if solid else 'wheel_lip' if face != 'wheel_black' else 'wheel_black'
    flush = kind in ('swirl5', 'blade6', 'hook5', 'cross9', 'blade9', 'multi8', 'duo6', 'prop5', 'fork5')   # la cara mecanizada llega hasta el canto del aro
    lip = [(rim * .925, y1 - .024), (rim * .935, y1 - .012), (rim * .952, y1 - .005), (rim * .970, y1 - .0005), (rim * .985, y1 + .0015), (rim + .001, y1 + .0025), (rim + .006, y1 + .0018), (rim + .0085, y1 - .001), (rim + .009, y1 - .012), (rim - .002, y1 - .018)]
    if flush: lip = [(rim * .955, y1 - .040), (rim * .968, y1 - .012), (rim * .980, y1 - .0045), (rim * .988, y1 - .0010), *lip[5:]]; lipm = face
    scene.add(comp, lipm, outward(lathe(lip, 128, 40)))
    inn = [(rim * .930, y1 - .016), (rim * .915, y1 - .040), (rim * .885, y1 - .070), (rim * .875, y1 - .10), (rim * .885, -y1 + .05), (rim * .94, -y1 + .02), (rim + .005, -y1), (rim + .005, -y1 + .02)]
    b = lathe(inn, 96, 40); b = b if np.sum(np.einsum('ij,ij->i', b.n, -b.v * [1, 0, 1])) > 0 else flip(b); scene.add(comp, 'wheel_barrel', b)
    k = rim * (.988 if flush else .965)
    def zf(a, b_): r2 = (a * a + b_ * b_) / rim ** 2; return -dish * np.clip(1 - r2, 0, 1) ** .8 + (.014 * np.exp(-r2 / .040) if not flush else .006 * np.exp(-(r2 / .06) ** 2))
    for lev, mt, g, ed, *tw in design(kind):
        mt = {'f': face, 'd': dark, 'g': mid}[mt]; wall = .042 if lev >= .010 or solid else .040 if ed == 'r' and lev == 0 and not any(x[1] == 'd' for x in design(kind)) else .012
        zz = zf
        if tw and callable(tw[0]): ex = tw[0]; zz = lambda a, b_: zf(a, b_) + ex(a, b_)
        elif tw: n_, a0, am = tw; zz = lambda a, b_: zf(a, b_) + am * np.clip(((np.degrees(np.arctan2(b_, a)) - a0 + 180 / n_) % (360 / n_) - 180 / n_) / (90 / n_), -1.3, 1.3) * np.clip(np.hypot(a, b_) / rim, .3, 1)
        m = relief(scale(g, k, k, origin=(0, 0)), EDGE[ed], zz, wall)
        scene.add(comp, mt, m.xf(TOY, (0, y1 - .006 - lev, 0)))
    yc = y1 - .006 - dish + .014 + (.0 if solid else -.002)
    scene.add(comp, cap, outward(lathe([(0.0005, yc + .0105), (.018, yc + .0100), (.0245, yc + .0085), (.0275, yc + .0055), (.0285, yc + .001), (.0295, yc - .006)], 48, 30)))
    scene.add(comp, 'chrome', prism(three_diamonds(.036), 0, .0014, .0004).xf(TOY, (0, yc + .0098, 0)))
    pcd = .0572 if lugs == 5 else .0697 if lugs == 6 else .050
    for i in range(lugs):
        a = np.pi / 2 + 2 * np.pi * i / lugs; c = np.array([pcd * np.cos(a), 0, pcd * np.sin(a)]); y0 = y1 - .006 + zf(pcd, 0) - (0 if solid else .0095 if flush else .010)
        scene.add(comp, 'wheel_black', outward(lathe([(.0155, y0 + .0005), (.0135, y0 + .0008), (.0125, y0 - .001), (.0120, y0 - .012)], 20, 30)).move(c))
        hx = Polygon([(.0098 * np.cos(t), .0098 * np.sin(t)) for t in np.arange(6) * np.pi / 3]); scene.add(comp, 'chrome', prism(hx, -.014, .0045, .0016).xf(TOY, c + [0, y0, 0])); scene.add(comp, 'chrome', outward(lathe([(.0125, y0 - .006), (.0112, y0 - .0035), (.0098, y0 - .003)], 20, 30)).move(c))
    # freno: disco ventilado con campana, pinza con puente y pastillas
    rd = min(rim * .72, .163); yb = y1 - .088
    for y in (yb, yb - .017): scene.add(comp, 'brake_disc', outward(lathe([(.078, y + .0035), (rd - .002, y + .0035), (rd, y + .002), (rd, y - .002), (rd - .002, y - .0035), (.078, y - .0035)], 96, 30)))
    for a in np.arange(0, 360, 10): scene.add(comp, 'metal_dark', rbox_(.085, rd - .004, yb - .0085, .010, .004, a))
    scene.add(comp, 'metal_dark', outward(lathe([(.0005, yb + .040), (.046, yb + .040), (.066, yb + .034), (.074, yb + .026), (.077, yb + .003), (.082, yb + .0036)], 56, 30)))
    t = [(rd * 1.08, a) for a in np.linspace(152, 206, 12)] + [(rd * .66, a) for a in np.linspace(203, 155, 10)]
    scene.add(comp, 'caliper', prism(rounded(pol(*t), .010), -.050, .026, .006, hmax=.02).xf(TOY, (0, yb, 0)))
    for a in (165, 193): c = np.array([rd * .87 * np.cos(np.radians(a)), rd * .87 * np.sin(np.radians(a))]); scene.add(comp, 'caliper', prism(Point(*c).buffer(.017), .020, .031, .003).xf(TOY, (0, yb, 0)))
    va = np.radians(-70); scene.add(comp, 'tire', tube(np.array([[rim * .9 * np.cos(va), y1 - .03, rim * .9 * np.sin(va)], [rim * .865 * np.cos(va), y1 - .006, rim * .865 * np.sin(va)]]), .004, 10))


def rbox_(r0, r1, y, h, w, a):
    from prims import rbox
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); return rbox(((r0 + r1) / 2, 0, 0), (r1 - r0, h, w), .0008, 1).xf(np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]), (0, y, 0))
