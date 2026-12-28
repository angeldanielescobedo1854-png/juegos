"""Ensamblador de vehículos: recorta la superficie maestra en paneles y añade componentes."""
import numpy as np
from shapely.geometry import Polygon, LineString, Point, box, MultiPolygon
from shapely.affinity import scale, translate, rotate
from shapely.ops import unary_union
from surf import *
from prims import *
import wheels, interior
from gltf import Scene
from materials import lib
from textures import make
TEX = make()
GAP = 0.0056


from scipy.ndimage import gaussian_filter1d

class Car:
    def __init__(s, key, title, color, **mats):
        s.key, s.title = key, title; s.sc = Scene(lib(color, **mats), TEX, key); s.todo = []; s.cuts = []; s.panels = []

    # ---- trazado sobre fotografías oficiales calibradas (solo números de cámara)
    def cams(s, name, zooms):
        import json, os, photo
        d = json.load(open(os.path.join(os.path.dirname(__file__), 'cars', 'data', name + '.json'))); s.cam = {k: photo.Camera(v) for k, v in d.items()}; s.zoom = zooms

    def px(s, view, pts, step=None, smooth=False):
        """Puntos de una foto -> dominio P. La mitad cercana se dobla sobre y>0; lo que cruza el centro queda fuera de [sF, sB]."""
        cam, k, x0, y0 = s.zoom[view]; p = np.asarray(pts, float); p = dens(p, step * k, smooth) if step else p; X = s.cam[cam].hit(s.B, p / k + [x0, y0]); q = s.B.toP(X); far = X[:, 1] > 1e-4
        q[:, 0] = np.where(far, np.where(X[:, 0] < 1.2, 2 * s.B.sF - q[:, 0], 2 * s.B.sB - q[:, 0]), q[:, 0]); return q

    def tr(s, view, pts, r=0.0, step=9, smooth=False):
        """Polígono trazado en la foto, proyectado en la carrocería y recortado al semidominio."""
        q = s.px(view, list(pts) + [pts[0]], step, smooth)
        for c0, sg in ((s.B.sF, 1), (s.B.sB, -1)):   # simetría exacta: tangente horizontal al cruzar el plano central
            d = (q[:, 0] - c0) * sg; near = d < .07
            if d.min() < 0 and near.any() and not near.all():
                ok = np.flatnonzero(~near); n = len(q)
                for i in np.flatnonzero(near): e = np.minimum(abs(ok - i), n - abs(ok - i)); q[i, 1] = q[ok[np.argmin(e)], 1]
        g = fix(Polygon(q)); g = (rounded(g, r) if r else g).intersection(box(s.B.sF, 0, s.B.sB, 2)); return s.whole(max(polys(g), key=lambda a: a.area))

    def whole(s, g):
        """Si la pieza llega al plano central, la completa con su mitad simétrica (así los retranqueos no dejan costura)."""
        out = [unary_union([p.buffer(1e-5), m(p).buffer(1e-5)]).buffer(-1e-5) if t else p for p in polys(g) for t, m in [((p.bounds[0] < s.B.sF + 2e-3) or (p.bounds[2] > s.B.sB - 2e-3), s.mirF if p.bounds[0] < s.B.sF + 2e-3 else s.mirB)]]; return unary_union(out)

    def brick(s, comp, q, w, h, d, mat='grille_black', lip='grille_lip', top=-.010, flat=.0):
        """Pieza de parrilla en cuña: base ancha al fondo, frente estrecho con labio satinado."""
        o, M = s.at('P', q); r = lambda a, z0, z1, n: [(-a, z0, n), (a, z0, n), (a, z1, n), (-a, z1, n)]
        m = loft([r(w * .80, -h * .45, h * 1.05, -d), r(w * .64, -h * .30, h * .78, -d * .50), r(w * .50, -h * .20, h * .20, top - .002), r(w * .485, -h * .17, h * .15, top)], angle=20); s.sc.add(comp, mat, m.xf(M, o)); u = 2 * s.B.sF - q[0] if q[0] < s.B.xa else 2 * s.B.sB - q[0]
        l = loft([r(w * .485, -h * .17, h * .15, top - .001), r(w * .480, -h * .16, h * .14, top + .0012), r(w * .468, -h * .13, h * .11, top + .0018)], angle=25); s.sc.add(comp, lip, l.xf(M, o))
        if abs(u - q[0]) > 1e-3: s.sc.add(comp, mat, m.xf(M, o).mirror()); s.sc.add(comp, lip, l.xf(M, o).mirror())

    # ---- geometría del dominio
    def set_body(s, B, top_curves, bottom):
        """top_curves: lista de segmentos ('t'|'s'|'f'|'r'|'P', pts[, suave]) del borde superior (frente->trasera); bottom idem."""
        s.B = B; up = B.pathP(*top_curves); lo = B.pathP(*bottom)
        up[:, 0] = np.clip(up[:, 0], B.sF, B.sB); lo[:, 0] = np.clip(lo[:, 0], B.sF, B.sB)
        s.region = fix(Polygon(np.vstack([[[B.sF, lo[0, 1]]], lo, [[B.sB, lo[-1, 1]], [B.sB, up[-1, 1]]], up[::-1], [[B.sF, up[0, 1]]]])))
        s.full = s.region; s.window_area = Polygon(); G = []
        for c, o, a, b in getattr(B.W, 'guides', []):
            x = np.arange(a, b, .018); q = B.side(np.column_stack([x, c(x) + o])); u = B.toP(q); ok = (np.abs(q[:, 1]) > B.yb + .04) & (np.gradient(u[:, 0]) > 0)
            for r in np.split(np.flatnonzero(ok), np.flatnonzero(np.diff(np.flatnonzero(ok)) > 1) + 1):
                if len(r) > 2: G.append(LineString(u[r]))
        for a in getattr(B.W, 'arcs', []): G.append(LineString(B.toP(B.side(a))))
        zz = np.arange(.36, 1.62, .035)
        for lo_, hi_ in ((B.sF + .25, getattr(B, 'iso', (B.xa + .30,))[0]), (getattr(B, 'iso', (0, B.xb - .10))[1], B.sB - .20)):   # esquinas: isolíneas del giro de la normal
            u = np.arange(lo_, hi_, .004); N = B.normal(B.liftP(np.array([(a, z) for z in zz for a in u]))).reshape(len(zz), len(u), 3); an = np.degrees(np.arctan2(np.abs(N[..., 0]), np.abs(N[..., 1])))
            for th in (22, 34, 46, 58, 70):
                q = [];
                for i, z in enumerate(zz):
                    c = np.flatnonzero((an[i, :-1] - th) * (an[i, 1:] - th) < 0)
                    q.append((u[c[len(c) // 2]], z) if len(c) else None)
                run = []
                for a in q + [None]:
                    if a is not None and (not run or abs(a[0] - run[-1][0]) < .03): run.append(a); continue
                    if len(run) > 3: G.append(LineString(run))
                    run = [a] if a is not None else []
        zz = np.arange(.36, 1.62, .004)
        for u0, u1 in ((B.sF, B.sF + .70), (B.sB - .70, B.sB)):   # frente y trasera: isolíneas de inclinación
            N = B.normal(B.liftP(np.column_stack([np.full(len(zz), (u0 + u1) / 2), zz]))); an = np.degrees(np.arcsin(np.clip(N[:, 2], -1, 1))); last = an[0]
            for z, a in zip(zz, an):
                if abs(a - last) > 9: last = a; G.append(LineString([(u0, z), (u1, z)]))
        if len(top_curves) > 1:
            e = B.pathP(*top_curves[1:]); e = e[(e[:, 0] > B.sF) & (e[:, 0] < B.sB)]
            for d in (.009, .022, .040, .062): G.append(LineString(e - [0, d]).simplify(.0004))
        G = unary_union(G) if G else None; B.guides = G and unary_union([G, s.mirF(G), s.mirB(G)])

    # ---- planta: capó, vierteaguas, parabrisas y techo a partir del mismo borde 3D
    def topside(s, hf, ye, xe, cowl, head, y0=.76, roof_mat='paint', gapc=.055, frit=.045, bow=.06, hood_mat='paint', roof=True):
        """hf: borde capó/aleta (dominio P); ye(x): borde lateral parabrisas/techo; xe: (inicio, fin); cowl/head: líneas x(y)."""
        B = s.B; GT = []; yy = np.linspace(0, .72, 25); xx = np.arange(B.Xf(np.zeros(1), np.array([.7]))[0] + .03, B.xb + .3, .006)
        PT = B.liftT(np.array([(x, y) for y in yy for x in xx])); N = B.normal(PT); an = np.degrees(np.arctan2(-N[:, 0], N[:, 2])).reshape(len(yy), len(xx))
        for th in np.arange(-8, 80, 5.5):
            for sg in (1, -1):
                run = []
                for i in range(len(yy) + 1):
                    c = np.flatnonzero((an[i, :-1] - th) * sg > 0) if i < len(yy) else []; c = [k for k in c if (an[i, k + 1] - th) * sg <= 0]
                    k = c[0] if len(c) else None
                    if k is not None and (not run or abs(xx[k] - run[-1][0]) < .05): t = (an[i, k] - th) / (an[i, k] - an[i, k + 1]); run.append((xx[k] + t * .006, yy[i])); continue
                    if len(run) > 4: GT.append(LineString(run))
                    run = [(xx[k], yy[i])] if k is not None else []
        # pliegues longitudinales del capó: aristas alineadas con la línea de carácter para que el reflejo no salga dentado
        yf = np.arange(.12, .84, .002); xf = np.arange(xx[0], cowl(.6) - gapc, .02); Nf = B.normal(B.liftT(np.array([(x, y) for x in xf for y in yf]))); ay = np.unwrap(np.arctan2(Nf[:, 1], Nf[:, 2]).reshape(len(xf), len(yf)), axis=1); ku = gaussian_filter1d(np.abs(np.gradient(ay, .002, axis=1)), 1.0, axis=1); runs = []
        for i, x in enumerate(xf):
            pk = [j for j in range(2, len(yf) - 2) if ku[i, j] > 9 and ku[i, j] == ku[i, max(j - 6, 0):j + 7].max()]
            for j in pk:
                r = next((r for r in runs if r[-1][0] == i - 1 and abs(r[-1][1] - yf[j]) < .010), None)
                if r is None: runs.append([(i, yf[j])])
                else: r.append((i, yf[j]))
        s.creases = [np.column_stack([xf[[i for i, _ in r]], gaussian_filter1d([y for _, y in r], 1.5)]) for r in runs if len(r) > 7]
        GT += [LineString(q + [0, d]) for q in s.creases for d in (-.005, 0, .005)]
        GT = unary_union(GT); B.guidesT = unary_union([GT, scale(GT, 1, -1, origin=(0, 0))])
        hs = B.liftP(hf[1])[:, :2]; hs[0, 1] = 0; sy = lambda g: unary_union([g.buffer(1e-5), scale(g, 1, -1, origin=(0, 0)).buffer(1e-5)]).buffer(-1e-5)
        xs = np.linspace(xe[0], xe[1], 70); edge = np.column_stack([xs, ye(xs)]); yy = np.linspace(ye(xe[1]), 0, 16); rear = np.column_stack([xe[1] + bow * (1 - (yy / yy[0]) ** 2), yy]); s.edge, s.rear_edge = edge, rear
        ym = hs[-1, 1]; H = fix(Polygon(np.vstack([hs, [[cowl(y) - gapc, y] for y in np.linspace(ym - .01, 0, 20)]]))); s.put('capo', hood_mat, sy(H).buffer(-GAP / 2), dom='T', depth=.02, tol=4.5, hmin=.006, hmax=.045)
        Y = np.linspace(0, y0, 20); cw = Polygon(np.vstack([[[cowl(y) - gapc, y] for y in Y], [[cowl(y) + .03, y] for y in Y[::-1]]])); E = Polygon(np.vstack([[[xe[0] - .25, 0]], [[xe[0] - .25, ym - .02]], hs[-1:], edge, rear, [[xe[1], 0]]]))
        s.put('vierteaguas', 'black_plastic', sy(fix(cw.intersection(E.buffer(.004)))), dom='T', off=-.012); Y = np.linspace(0, .95, 24)
        WS = sy(fix(Polygon(np.vstack([[[cowl(y) + .012, y] for y in Y], [[head(y), y] for y in Y[::-1]]])).intersection(E))); s.put('parabrisas', 'glass_front', WS.buffer(-frit + .004), dom='T', off=-.005, edge=0, shrink=0, rim=False, hmin=.006, tol=2.6, hmax=.035); s.put('parabrisas', 'gloss_black', WS.buffer(-.003).difference(WS.buffer(-frit)), dom='T', off=-.0035, depth=.010)
        s.roof_poly = sy(fix(E.intersection(Polygon(np.vstack([[[head(y), y] for y in Y], [[9, .95], [9, 0]]])))))
        if roof: s.put('techo', roof_mat, s.roof_poly.buffer(-.004), dom='T', depth=.012, hmax=.045)
        X = B.liftT([[head(0) - .06, 0]])[0]; s.sc.add('parabrisas', 'interior_dark', rbox((X[0] - .03, 0, X[2] - .085), (.09, .10, .035), .01))

    def roofline(s): return [('t', s.edge), ('t', s.rear_edge)]

    def rails(s, x0, x1, y, h=.022, w=.024, mat='gloss_black', feet=False, n=34):
        q = [(x, y(x)) for x in np.linspace(x0, x1, n)]; X = s.B.liftT(q); N = s.B.normal(X); e = np.clip(np.minimum(np.linspace(0, n / 5, n), np.linspace(n / 5, 0, n)), 0, 1)
        s.sc.both('barras_techo', mat, sweep(X + N * (.003 + h * e ** .5)[:, None], np.array([rrect(w, .014 + .012 * q, .006) for q in e]), up=N))

    def roofprep(s, B): s.B = B

    def mirF(s, g): return scale(g, -1, 1, origin=(s.B.sF, 0))
    def mirB(s, g): return scale(g, -1, 1, origin=(s.B.sB, 0))

    def sym(s, g):
        """(geom, central?) — une con su espejo si toca el plano central delantero o trasero."""
        out = []
        for p in polys(g):
            b = p.bounds
            if b[0] < s.B.sF - 1e-3 or b[2] > s.B.sB + 1e-3: p = unary_union(polys(p.intersection(box(s.B.sF, 0, s.B.sB, 2)))); b = p.bounds
            if b[0] < s.B.sF + 2e-3: out.append((unary_union([p.buffer(1e-5), s.mirF(p).buffer(1e-5)]).buffer(-1e-5), True))
            elif b[2] > s.B.sB - 2e-3: out.append((unary_union([p.buffer(1e-5), s.mirB(p).buffer(1e-5)]).buffer(-1e-5), True))
            else: out.append((p, False))
        return out

    def put(s, comp, mat, g, dom='P', **k):
        """Panel sobre la superficie (con espejo automático)."""
        if mat in ('paint', 'gloss_black') and g.area > .01: k['tol'] = min(k.get('tol', 7.), 7.) * .55; k['hmin'] = .0045; k['hmax'] = min(k.get('hmax', .05), .04); k['its'] = 8   # chapa brillante: malla fina donde hay curvatura
        if dom == 'T':
            s.sc.add(comp, mat, panel(s.B, 'T', g, **k)); return
        for p, c in s.sym(g):
            m = panel(s.B, 'P', p, **k)
            if c: s.sc.add(comp, mat, m)
            else: s.sc.both(comp, mat, m)

    def raised(s, comp, mat, g, base, top, bevel=.002, **k): s.put(comp, mat, g, off=top, edge=bevel, depth=max(top - base - bevel * .8, .0005), **k)

    def carve(s, g):
        """Reserva una zona: la quita de la chapa y devuelve la intersección."""
        r = s.region.intersection(g); s.region = s.region.difference(g); return s.whole(r)

    def cut(s, *segs, smooth=False, w=GAP):
        for q in segs: s.cuts.append((LineString(s.B.pathP(*q) if isinstance(q[0], (list, tuple)) and isinstance(q[0][0], str) else dens(q, .012, smooth)), w))

    def close_cuts(s, reach=.16):
        """Prolonga cada corte por su tangente hasta el borde o el corte vecino para que las piezas queden separadas."""
        out = []
        for i, (ln, w) in enumerate(s.cuts):
            ob = unary_union([s.region.boundary] + [l for j, (l, _) in enumerate(s.cuts) if j != i]); c = np.array(ln.coords)
            for end in (0, 1):
                q = c[::-1] if end else c; e = q[0]; d = e - q[min(3, len(q) - 1)]; d = d / max(np.linalg.norm(d), 1e-9)
                if not s.region.buffer(1e-4).contains(Point(e)): continue
                hit = LineString([e - d * .001, e + d * reach]).intersection(ob); L = .006
                if not hit.is_empty and ob.distance(Point(e)) > .001: L = Point(e).distance(hit) + .006
                q = np.vstack([e + d * L, q]); c = q[::-1] if end else q
            out.append(LineString(c).buffer(w / 2, cap_style=2))
        return out

    def P(s, *segs): return s.B.polyP(*segs)

    def finish_panels(s, labels, mat='paint', **k):
        """Divide la chapa restante por las líneas de corte y nombra cada panel."""
        g = s.region.difference(unary_union(s.close_cuts())) if s.cuts else s.region
        for p in polys(g):
            if p.area < 4e-5: continue
            nm, mt = 'carroceria', mat
            for n, v in labels.items():
                if p.buffer(.003).contains(Point(v[0], v[1])): nm = n; mt = v[2] if len(v) > 2 else mat; break
            s.put(nm, mt, p, depth=.016, **k)

    def underlay(s, holes, off=-.024):
        g = s.full.difference(unary_union(holes).buffer(-.0032)) if holes else s.full
        for p, c in s.sym(g.buffer(-.0008)):
            m = panel(s.B, 'P', p, off=off, edge=0, shrink=0, rim=False, tol=9, hmax=.06, step=.03, hmin=.015)
            s.sc.add('estructura', 'under', m)
            if not c: s.sc.add('estructura', 'under', m.mirror())

    # ---- faros / huecos
    def lamp(s, comp, g, depth=.055, house='lamp_dark', lens='lens', wall=None, lens_off=-.0015, lens_kw=None):
        for p, c in s.sym(g):
            q = p.buffer(-.0025); W, F = recess(s.B, 'P', q, depth); L = panel(s.B, 'P', q, off=lens_off, edge=.002, depth=.004, **(lens_kw or {}))
            for mt, m in ((wall or house, W), (house, F), (lens, L)):
                if mt is None: continue
                s.sc.add(comp, mt, m) if c else s.sc.both(comp, mt, m)

    def opening(s, comp, g, depth=.05, mat='grille_black', floor=None):
        for p, c in s.sym(g):
            W, F = recess(s.B, 'P', p.buffer(-.0024), depth, hmax=.013 if floor == 'paint' else .06)
            for mt, m in ((mat, W), (floor or 'under', F)): s.sc.add(comp, mt, m) if c else s.sc.both(comp, mt, m)

    def at(s, dom, q, off=0.0):
        """Punto y marco local (tangente s, tangente t, normal) sobre la superficie."""
        q = np.asarray(q, float); e = 2e-3; Q = np.array([q, q + [e, 0], q + [0, e]]); X = s.B.lift(dom, Q); n = s.B.normal(X)[0]
        a = (X[0] - X[1]) if dom == 'P' else X[1] - X[0]; a -= n * (a @ n); a /= np.linalg.norm(a); b = np.cross(n, a); return X[0] + n * off, np.column_stack([a, b, n])

    def projector(s, comp, q, r, off=-.028, ring='chrome', both=True):
        o, M = s.at('P', q, off); add = s.sc.both if both else s.sc.add
        ax = np.array([-1., 0, 0]) if q[0] < s.B.xa else np.array([1., 0, 0]); n = ax * .75 + M[:, 2] * .25; n /= np.linalg.norm(n); a = np.cross([0, 0, 1.], n); a /= np.linalg.norm(a); M = np.column_stack([a, np.cross(n, a), n])
        from wheels import outward
        T = np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]], float)  # y->n
        rg = outward(lathe([(r * .98, -.012), (r * 1.22, -.012), (r * 1.22, .004), (r * 1.12, .008), (r * .98, .004)], 32, 30)); add(comp, ring, rg.xf(M @ T, o))
        dm = [(r * np.sin(t), r * .42 * np.cos(t)) for t in np.linspace(1.5, 0.02, 9)]; add(comp, 'lamp_glass', outward(lathe(dm, 32, 60)).xf(M @ T, o))

    def badge(s, comp, q, geom, mat='chrome', h=.004, ang=0, both=False, base=0.0, bev=.0008):
        """Emblema/letras apoyados en la superficie del dominio P (se lee desde fuera)."""
        g0 = rotate(geom, ang, origin=(0, 0)); from shapely.ops import transform
        us = q[0] + np.linspace(-.45, .45, 181); L_ = s.B.liftP(np.column_stack([us, np.full(181, q[1])])); al = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L_, axis=0), axis=1))]; al -= al[90]   # longitud real sobre la chapa: las letras no se deforman en las esquinas
        warp = lambda g: transform(lambda x, y: (np.interp(np.asarray(x), al, us), np.asarray(y) + q[1]), g)
        def mk(f): return panel(s.B, 'P', warp(scale(g0, f, 1, origin=(0, 0))), off=base + h, edge=bev, depth=h, step=.004, hmax=.03, tol=12)
        if both: s.sc.add(comp + '_R', mat, mk(-1)); s.sc.add(comp + '_L', mat, mk(1).mirror())   # visto desde fuera, s crece hacia la izquierda en y>0
        else: s.sc.add(comp, mat, mk(-1))

    # ---- arcos y pasos de rueda
    def arch(s, cx, rx, rz, zc, n=2.3, x0=-90, x1=90, zlow=None):
        """Polígono de paso de rueda (superelipse) en coordenadas laterales."""
        t = np.radians(np.linspace(0, 180, 49)); c, si = np.cos(t), np.sin(t)
        p = np.column_stack([cx + rx * np.sign(c) * np.abs(c) ** (2 / n), zc + rz * si ** (2 / n)]); lo = zlow if zlow is not None else 0.0
        return np.vstack([[p[0, 0], lo], p, [p[-1, 0], lo]])

    def spoiler(s, comp, mat, x0, tip, ys, n=33, th=.030, drop=.05, tipk=(.05, .02), back=.10, lamp=True, root=.13, ang=28, xw=None):
        """Alerón de techo: nace de la superficie en x0 y termina en tip; ys = semiancho."""
        Y = np.linspace(-ys, ys, n); k = np.abs(Y) / ys; X0 = np.full(n, x0); P0 = s.B.liftT(np.column_stack([X0, Y])); P1 = s.B.liftT(np.column_stack([X0 + .03, Y])); S = []
        for i in range(n):
            z0 = P0[i, 2]; sl = np.clip((P1[i, 2] - z0) / .03, -.6, .1); xt = tip - tipk[0] * k[i] ** 3; zt = z0 - drop - tipk[1] * k[i] ** 3.2; L = xt - x0
            f = lambda u: z0 + sl * u * L * (1 - u) ** 2 + (zt - z0) * u ** 1.4
            up = [(x0 + u * L, f(u) + .0015) for u in (0, .15, .35, .6, .85, .97)]; lo = [(xt, zt - .006), (xt - .003, zt - th * .7), (xt - .02, zt - th), (xt - back, zt - th * .75), (x0 + .06, min(z0, zt) - .03 - th * .2), (x0, z0 - .03)]
            S.append(np.array([(a, Y[i], b) for a, b in up + lo]))
        S = np.array(S); s.sc.add(comp, mat, loft(S, angle=ang))
        if lamp: zc = S[n // 2, 6, 2]; s.sc.add(comp, 'led_red', loft([np.array([(tip - tipk[0] * (abs(y) / ys) ** 3 + dx, y, zc + dz) for dx, dz in ((.002, -.003), (.002, -.012), (-.008, -.012), (-.008, -.003))]) for y in np.linspace(-.16, .16, 9)], angle=20))
        return S

    def fin(s, x, y=0, L=.16, w=.055, h=.055, mat='paint'):
        """Antena de aleta de tiburón."""
        o = s.B.liftT([[x, y]])[0]; s.sc.add('antena', mat, loft([np.column_stack([o[0] + sellipse(L * k, w * k ** 1.3, 2.4, 20)[:, 0] + (1 - k) * L * .30, y + sellipse(L * k, w * k ** 1.3, 2.4, 20)[:, 1], np.full(20, o[2] - .008 + t * h)]) for k, t in ((1, 0), (.93, .25), (.74, .58), (.5, .84), (.25, 1))], angle=60))

    def core(s, x, w, z0, z1): s.sc.add('estructura', 'under', rbox((x, 0, (z0 + z1) / 2), (.06, 2 * w, z1 - z0), .01))

    def flap(s, x, y, z, w=.20, h=.11): s.sc.both('bajos', 'black_plastic', rbox((x, y - w / 2 + .03, z + .02), (.008, w, h), .003))

    def well(s, pts, y_in=.48, inset=.012, z0=.25):
        """Interior del paso de rueda: túnel + tapa interior."""
        p = dens([(a, max(b, z0)) for a, b in pts], .03); X = s.B.side(p); n = len(p); ctr = np.array([p[:, 0].mean(), p[:, 1].max() - .3])
        A = X.copy(); A[:, 1] -= inset; C = np.column_stack([p[:, 0], np.full(n, y_in), p[:, 1]]); d = p - ctr; d /= np.linalg.norm(d, axis=1, keepdims=True)
        for Q in (A, C): Q[:, 0] += d[:, 0] * .010; Q[:, 2] += d[:, 1] * .010
        m = loft(np.array([A, C]), cap=False, closed=False); s.sc.both('estructura', 'under', m)
        cen = np.array([[ctr[0], y_in, ctr[1]]]); V = np.vstack([C, cen]); j = np.arange(n - 1); s.sc.both('estructura', 'under', facet(V, np.column_stack([j, j + 1, 0 * j + n])))

    # ---- piezas repetidas
    def handle(s, comp, x, z, w=.205, h=.030, mat='paint', ang=0, inner='paint', both=True, off=.030):
        """Tirador con hueco: barra curvada separada de la puerta."""
        n = 26; t = np.linspace(-1, 1, n); c, sn = np.cos(np.radians(ang)), np.sin(np.radians(ang)); q = np.column_stack([x + t * w / 2 * c, z + t * w / 2 * sn]); X = s.B.liftP(q); N = s.B.normal(X); S = []
        for i in range(n):
            e = abs(t[i]); lift_ = off * (1 - np.clip((e - .62) / .38, 0, 1) ** 2.2); hh = h * (1 - .35 * max(0, e - .8) / .2) * (.92 + .08 * (1 - e)); th = .012 + .010 * np.clip((e - .7) / .3, 0, 1)
            a = np.array([-sn, 0, c]); nn = N[i]; a = np.array([-sn * 1.0, 0, c]); a -= nn * (a @ nn); a /= np.linalg.norm(a); r = rrect(hh, th, .0055, 4)
            S.append(X[i] + nn * lift_ + np.outer(r[:, 0], a) + np.outer(r[:, 1], nn))
        s.sc.both(comp, mat, loft(np.array(S), angle=45))

    def handle2(s, comp, p, q, h=.046, mat='paint', off=.026, key=True):
        """Tirador de asa: base oval hundida, asa facetada separada de la chapa y remate con cerradura."""
        p, q = np.array(p), np.array(q); d = q - p; L = np.linalg.norm(d); d /= L; m = np.array([-d[1], d[0]]); W = lambda a, b: p + d * a + m * b
        el = Polygon([W(L * (.46 + .30 * np.cos(t)), h * (.05 + (.80 if np.sin(t) > 0 else .68) * np.sin(t))) for t in np.linspace(0, 2 * np.pi, 40, endpoint=False)])
        el = el.intersection(s.region) if s.region.intersects(el) else el; s.region = s.region.difference(el.buffer(-.0004)); s.sc.both(comp, mat, panel(s.B, 'P', el, off=lambda g: .0004 - .024 * np.clip(1 - (((g - W(L * .46, h * .05)) @ d / (L * .30)) ** 2 + ((g - W(L * .46, h * .05)) @ m / (h * .74)) ** 2), 0, 1) ** .7, edge=.0012, depth=.002, hmax=.010, tol=20))
        n = 36; t = np.linspace(0, 1, n); X = s.B.liftP(p + d * (t * L)[:, None]); N = s.B.normal(X); a = np.gradient(X, axis=0); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(N, a); b *= np.sign(b[0] @ [0, 0, 1]); S = []
        for i in range(n):
            e = min(t[i] / .16, (1 - t[i]) / .10, 1); e = e ** .55 if e > 0 else 0; hh = h * (.30 + .24 * e) * (1 + .12 * t[i]); lift_ = off * (.12 + .88 * e); th = .011 + .006 * (1 - e); u = np.array([-.5, -.36, .30, .5, .5, .34, -.34, -.5]) * hh; w = np.array([-.15, .42, .5, .10, -.35, -.5, -.5, -.35]) * th
            S.append(X[i] + N[i] * lift_ + np.outer(u, b[i]) + np.outer(w, N[i]))
        s.sc.both(comp, mat, loft(np.array(S), angle=32))
        if key and comp.endswith('delantera'):
            for k_, r_, mt in ((.755, .0065, 'gloss_black'), (.89, .0070, 'chrome_dark')): j = int(k_ * n); o = X[j] + N[j] * (off + .0050); s.sc.both(comp, mt, prism(Point(0, 0).buffer(r_, 16), -.004, .0012, .0008).xf(np.column_stack([a[j], np.cross(N[j], a[j]), N[j]]), o))

    def mirror2(s, x0, y0, y1, z0, z1, depth=.165, foot=(.66, 1.15), mat='paint', low='gloss_black', split=.40, n=28):
        """Retrovisor: casco aerodinámico (cara trasera plana con cristal), franja negra inferior, intermitente y pie."""
        cy, cz, w, h = (y0 + y1) / 2, (z0 + z1) / 2, y1 - y0, z1 - z0; xb = x0 + depth / 2; S = []
        for t in np.r_[.02, 1 - np.cos(np.linspace(.22, np.pi / 2, 18))]:
            k = (1 - (1 - t) ** 2.1) ** (1 / 2.1); a = np.linspace(0, 2 * np.pi, 64, endpoint=False); ca, sa = np.cos(a), np.sin(a); yy = np.sign(ca) * np.abs(ca) ** .72; zz = np.sign(sa) * np.abs(sa) ** .80
            z = cz + zz * h / 2 * (.10 + .90 * k) * (1 - .16 * yy * k) + (1 - k) * h * .02; y = cy + yy * w / 2 * (.08 + .92 * k) - (1 - k) * w * .10; S.append(np.column_stack([np.full(64, xb - depth * (1 - t)) + .045 * (y - cy) / w * 1.0, y, z]))
        S = np.array(S); o = np.array([x0, cy, cz]); m = orient(loft(np.concatenate([S[:1].mean(1, keepdims=True) + (S[:1] - S[:1].mean(1, keepdims=True)) * .02, S]) - o, angle=50, cap=False)).move(o); f = m.f; c3 = m.v[f].mean(1); zs = z0 + h * split - .10 * (c3[:, 1] - cy)
        up = c3[:, 2] >= zs; s.sc.both('retrovisor', mat, Mesh(m.v, m.n, f[up])); lo_ = Mesh(m.v, m.n, f[~up]); s.sc.both('retrovisor', low, Mesh(lo_.v - lo_.n * .0015, lo_.n, lo_.f))
        q = S[-1]; k2 = lambda k, d: o * [0, 1, 1] + (q - o * [0, 1, 1]) * [1, k, k] + [d, 0, 0]; s.sc.both('retrovisor', 'black_plastic', loft(np.array([q, k2(.985, .005), k2(.93, .005), k2(.90, -.010)]), cap=False, angle=35))
        g = k2(.905, -.008); s.sc.both('retrovisor', 'mirror', facet(np.vstack([g, g.mean(0)]), np.array([[i, (i + 1) % 64, 64] for i in range(64)]) if True else None, 40))
        zl = lambda y: z0 + h * split - .10 * (y - cy); ys = np.linspace(cy + w * .02, cy + w * .485, 26); P = []
        A = m.v
        for y in ys: d = (A[:, 1] - y) ** 2 + (A[:, 2] - zl(y)) ** 2; j = np.argsort(d + (A[:, 0] - A[:, 0].min()) * .0)[:3]; P.append(A[j].mean(0) * [1, 0, 0] + [0, y, zl(y)])
        P = np.array(P); from scipy.ndimage import gaussian_filter1d as gf; P[:, 0] = gf(P[:, 0], 2, mode='nearest'); s.sc.both('retrovisor', 'led_soft', tube(P + [-.0002, .0002, 0], np.r_[.002, np.full(24, .0042), .002], 10))
        yb = s.B.side([[foot[0], foot[1]]])[0, 1]; b0 = np.array([foot[0], yb - .015, foot[1]]); p = spath([b0, [foot[0] + .02, yb + .02, foot[1] - .006], [x0 - .005, y0 + w * .18, z0 + h * .16], [x0 + .01, y0 + w * .36, z0 + h * .20]], 14); s.sc.both('retrovisor', 'black_plastic', tube(p, np.linspace(.055, .040, 14), 20, r2=np.linspace(.018, .022, 14)))

    def mirror(s, x, z, w=.215, h=.150, d=.13, mat='paint', low='black_plastic', y=None, arm=.012, tilt=8, turn=True, shape=3.0, foot=(0, -.05)):
        """Retrovisor: carcasa, base negra, cristal e intermitente."""
        yb = s.B.side([[x + .02, z - .05]])[0, 1] if y is None else y; cy = yb + arm + w / 2; S, L = [], []
        for t in 1 - np.cos(np.linspace(0.06, np.pi / 2, 16)):
            k = (1 - (1 - t) ** 2.4) ** (1 / 2.4) if t < 1 else 1; q = sellipse(w * (.04 + .96 * k), h * (.04 + .96 * k), shape, 40)
            S.append(np.column_stack([np.full(40, x - d / 2 + d * t), cy + q[:, 0] - (1 - k) * .03, z + q[:, 1] * (1 - .10 * q[:, 0] / w) + (1 - k) * -.01]))
        S = np.array(S); m0 = np.array([x, cy, z]); m = orient(loft(np.concatenate([S[:1].mean(1, keepdims=True) + (S[:1] - S[:1].mean(1, keepdims=True)) * .02, S]) - m0, angle=50, cap=False)).move(m0); f = m.f; zc = m.v[f][:, :, 2].mean(1); yy = m.v[f][:, :, 1].mean(1); cutz = z - h * .22
        up = Mesh(m.v, m.n, f[zc >= cutz], None); dn = Mesh(m.v, m.n, f[zc < cutz], None); R = rot('z', tilt); c0 = np.array([x, cy, z])
        T = lambda q: q.move(-c0).xf(R).move(c0); s.sc.both('retrovisor', mat, T(up)); s.sc.both('retrovisor', low, T(dn))
        q = S[-1]; rim_ = np.array([q, c0 + (q - c0) * [1, .93, .92] + [.004, 0, 0], c0 + (q - c0) * [1, .90, .88] - [.012, 0, 0]]); s.sc.both('retrovisor', low, T(loft(rim_, cap=False, angle=40)))
        g = Polygon((q[:, 1:] - c0[1:]) * [.905, .885]); M = np.column_stack([[0, 1, 0], [0, 0, 1], [1, 0, 0]]).astype(float); s.sc.both('retrovisor', 'mirror', T(prism(g, -.004, 0, .001).xf(M, c0 + [d / 2 - .010, 0, 0])))
        if turn:
            a = np.linspace(.15, 1.15, 14); k = .5; pts = [];
            ys = np.linspace(cy - .02, cy + w * .43, 14); zz = z - h * .17
            fr = S[:, :, :]; P = []
            for yv in ys:
                best = None
                for a_ in range(15):
                    for b_ in range(40): 
                        v = fr[a_, b_]; e = (v[1] - yv) ** 2 + (v[2] - zz) ** 2
                        if v[2] < z + h * .3 and (best is None or e + v[0] * .002 < best[0]): best = (e + v[0] * .002, v)
                P.append(best[1])
            P = np.array(P); from scipy.ndimage import gaussian_filter1d as gf; P = gf(P, 1.5, axis=0, mode='nearest'); s.sc.both('retrovisor', 'led_soft', T(tube(P - [.0015, 0, 0], .0042, 8)))
        # brazo
        b0 = np.array([x + foot[0], yb - .012, z + foot[1] - .02]); p = spath([b0, b0 + [0, .05, .006], [x + .005, cy - w * .28, z - h * .42]], 10); s.sc.both('retrovisor', low, tube(p, np.linspace(.040, .034, 10), 16, r2=np.linspace(.020, .018, 10)))

    def wiper(s, comp, pivot, tip, w=.55, B=None, front=True, off=.016):
        """Limpiaparabrisas apoyado sobre la superficie. pivot, tip: puntos en dominio T (o P trasero)."""
        dom = 'T' if front else 'P'; a, b = np.array(pivot, float), np.array(tip, float); q = np.linspace(a, b, 14); X = s.B.lift(dom, q); N = s.B.normal(X)
        arm = X + N * np.linspace(.024, off + .010, 14)[:, None]; s.sc.add(comp, 'black_plastic', sweep(arm, rrect(.013, .008, .003), up=N)); d = (b - a) / np.linalg.norm(b - a)
        q = b + d * np.linspace(-w * .62, w * .38, 18)[:, None]; X = s.B.lift(dom, q); N = s.B.normal(X); s.sc.add(comp, 'black_plastic', sweep(X + N * off, rrect(.016, .011, .004), up=N)); s.sc.add(comp, 'tire', sweep(X + N * (off - .010), rrect(.005, .012, .001), up=N))
        s.sc.add(comp, 'black_plastic', ellipsoid(arm[0], (.018, .018, .012), 14, 8))

    def floor(s, x0, x1, z, w, wells, t=.06):
        g = box(x0, -w, x1, w)
        for cx, r in wells:
            for sg in (1, -1): g = g.difference(box(cx - r, sg * .46 if sg > 0 else -w - .1, cx + r, w + .1 if sg > 0 else -.46))
        s.sc.add('bajos', 'under', prism(g, z, z + t, .01, step=.2)); 

    def chassis(s, wb, R, tr_, z, exhaust=None):
        """Ejes, brazos, amortiguadores y escape."""
        for x in (0, wb):
            s.sc.add('bajos', 'metal_dark', tube(np.array([[x, -tr_ + .08, R - .01], [x, tr_ - .08, R - .01]]), .028, 12)); s.sc.add('bajos', 'metal_dark', rbox((x, 0, R - .02), (.30, .42, .17), .05))
            for sg in (1, -1):
                s.sc.add('bajos', 'metal_dark', tube(np.array([[x - .22, sg * .34, R - .08], [x, sg * (tr_ - .1), R - .10], [x + .22, sg * .34, R - .08]]), .022, 8)); s.sc.add('bajos', 'metal_dark', tube(np.array([[x + .05, sg * (tr_ - .14), R - .02], [x + .06, sg * (tr_ - .20), R + .34]]), .024, 10))
                h = np.linspace(0, 1, 90); s.sc.add('bajos', 'metal_dark', tube(np.column_stack([x + .055 + .055 * np.cos(h * 12 * np.pi), sg * (tr_ - .18) + .055 * np.sin(h * 12 * np.pi), R + .08 + h * .22]), .0065, 6))
        if exhaust is not None:
            p = spath(exhaust, 40); s.sc.add('bajos', 'metal_dark', tube(p, .028, 12)); e = np.array(exhaust[-1]); q = np.array([e - [.10, 0, 0], e]); 
            from wheels import outward
            m = outward(lathe([(.027, -.10), (.036, -.10), (.036, 0), (.031, .002), (.031, -.09)], 24, 30)); s.sc.add('bajos', 'exhaust', m.xf(np.array([[0, 1, 0], [1, 0, 0], [0, 0, 1.]]), e))

    def add_wheels(s, wb, R, rim, width, kind, track, **k):
        s.sc.parts['_rueda'] = {}; wheels.build(s.sc, '_rueda', R, rim, width, kind, **k); T = np.eye(3); T2 = np.diag([-1., -1, 1])
        for nm, x in (('delantera', 0), ('trasera', wb)): s.sc.instance(f'rueda_{nm}_R', '_rueda', T, (x, track, R)); s.sc.instance(f'rueda_{nm}_L', '_rueda', T2, (x, -track, R))

    def plate(s, comp, q, w=.30, h=.15, off=.012, txt=None, tilt=0):
        o, M = s.at('P', q, off); fr = prism(Polygon(rrect(w + .016, h + .016, .008)), -.010, .002, .002); s.sc.add(comp, 'black_plastic', fr.xf(M, o)); s.sc.add(comp, 'plate', prism(Polygon(rrect(w, h, .006)), 0, .004, .001).xf(M, o))
        if txt: s.sc.add(comp, 'plate_text', prism(_fit(text(txt, h * .24, spacing=.004), w * .86), .003, .0052, .0004).xf(M, o))


def _fit(g, w): b = g.bounds; k = min(1, w / (b[2] - b[0])); return scale(g, k, k, origin=(0, 0))


BELTG = tuple(np.arange(-.034, .044, .0075))   # filas de malla que siguen el quiebre de la cintura


def bodyside(hw, belt, feats, zm=.72, low=.050, zl=.35, sh=.035, tum=.36, tum2=.10, ledge=.0, gw=None, soft=.018):
    """Semiancho W(x,z): planta × sección × relieves."""
    def W(x, z):
        b = belt(x); w = hw(x); u = np.clip((zm - z) / (zm - zl), 0, 2); w = w - low * u ** 2.2; v = np.clip((z - zm) / (b - zm), 0, None); vv = np.minimum(v, 1.0)
        w = w - sh * (vv ** 2.2 + np.maximum(v - 1, 0) * 2.2 * 0)
        d = z - b; p = soft * np.logaddexp(0, d / soft); w = w - tum * p - tum2 * p * p - ledge * sstep(d, -.012, .012)
        if gw is not None: w = w - gw(x) * np.clip(p / .3, 0, 2)
        for f in feats: w = w + f(x, z)
        return w
    W.guides = [g for f in feats for g in getattr(f, 'guides', [])] + [(belt, o, .30, 3.6) for o in BELTG]; W.arcs = [a for f in feats for a in getattr(f, 'arcs', [])]
    return W


def crease(pts, amp, up, dn, x0, x1, fade=.18, r=.004, sm=.02, pu=2.0, pd=2.0):
    """Nervio: arista en z=pts(x), con caída `up` por encima y `dn` por debajo."""
    c = Curve1D(pts, sm)
    def f(x, z):
        d = z - c(x); a = np.sqrt(d * d + r * r) - r; g = np.where(d > 0, np.clip(1 - a / up, 0, 1) ** pu, np.clip(1 - a / dn, 0, 1) ** pd)
        return amp * g * sstep(x, x0, x0 + fade) * (1 - sstep(x, x1 - fade, x1))
    f.guides = [(c, o, x0 + fade * .3, x1 - fade * .3) for o in (-.022, -.013, -.007, -.0025, .0025, .007, .013, .022)]
    return f


def flare(cx, zc, rx, rz, amp, w, n=2.3, edge=.012, zlo=.30):
    """Abombamiento de aleta: meseta dentro de la superelipse y caída suave de ancho w."""
    def f(x, z):
        zz = np.maximum(z - zc, 0); rho = (np.abs((x - cx) / rx) ** n + (zz / rz) ** n) ** (1 / n); d = (rho - 1) * (rx + rz) / 2
        return amp * (1 - sstep(d, 0, w))
    t = np.linspace(.12, np.pi - .12, 46); k = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / n), np.sin(t) ** (2 / n)
    f.arcs = [np.column_stack([cx + k[0] * (rx + o * w), zc + k[1] * (rz + o * w)]) for o in (.0, .25, .5, .75, 1.0)]
    return f


def dent(cx, cz, rx, rz, amp):
    def f(x, z): return -amp * np.exp(-(((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2) ** 2)
    return f


def persp(k, xc, zh):
    """Corrige la perspectiva de la foto: puntos del plano central -> metros reales."""
    return lambda pts, f=1.0: [(xc + (x - xc) * (1 + (k - 1) * f), zh + (z - zh) * (1 + (k - 1) * f)) for x, z in pts]


def undercut(pts, amp, step, w, x0, x1, fade=.25, sm=.02, p=2.0):
    """Línea de tensión con sombra: escalón hacia dentro justo bajo z=pts(x) y recuperación suave en w."""
    c = Curve1D(pts, sm)
    def f(x, z):
        d = c(x) - z; return -amp * sstep(d, 0, step) * np.clip(1 - (d - step) / w, 0, 1) ** p * np.where(d > 0, 1, 0) * sstep(x, x0, x0 + fade) * (1 - sstep(x, x1 - fade, x1))
    f.guides = [(c, o, x0 + fade * .3, x1 - fade * .3) for o in (.006, 0, *(-step * np.arange(.14, 1, .14)), -step - .003, -step - .010, -step - w * .12, -step - w * .28)]
    return f
