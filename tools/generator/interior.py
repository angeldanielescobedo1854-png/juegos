"""Interior visible a través de los cristales."""
import numpy as np
from surf import cat, Mesh, dens
from prims import *


def seat(w=.50, back=.62, bench=False, n_head=1):
    """Asiento con origen en el punto H aprox. (x hacia atrás)."""
    L, D = [], []
    # cojín
    S = []
    for x, h, b in ((-.44, .05, .86), (-.42, .105, .95), (-.30, .145, 1), (-.10, .135, 1), (.06, .125, .98), (.12, .09, .93)):
        q = sellipse(w * b, h * 2, 4, 32); y, z = q[:, 0], q[:, 1]
        if not bench: z = z + np.where(z > 0, .032 * np.clip(np.abs(y) / (w / 2) - .55, 0, .4) / .4 - .012 * np.exp(-(y / .1) ** 2), 0)
        S.append(np.column_stack([np.full(len(q), x), y, z - .10]))
    L.append(loft(S, angle=50))
    # respaldo inclinado
    S = []
    for t, wd, th in ((0, .90, .10), (.06, 1, .17), (.3, 1.02, .165), (.6, 1.0, .14), (.85, .86, .12), (.96, .70, .09), (1, .5, .03)):
        q = sellipse(th, w * (wd if not bench else min(1, .97 + .03 * wd)), 3.6, 32); x, y = q[:, 0], q[:, 1]
        if not bench: x = x - np.where(x < 0, .040 * np.clip(np.abs(y) / (w / 2) - .5, 0, .45) / .45 * (1 - t * .6), 0)
        S.append(np.column_stack([x + .10 + t * back * .36, y, np.full(len(q), -.06 + t * back)]))
    L.append(loft(S, angle=50))
    for i in range(n_head):
        yy = 0 if n_head == 1 else (i - (n_head - 1) / 2) * w / n_head; xh = .10 + back * .37; zh = back + .10
        L.append(ellipsoid(np.array([xh, yy, zh]), (.055, .125, .085), 22, 12, 3.0))
        for d in (-.045, .045): D.append(tube(np.array([[xh + .0, yy + d, zh - .16], [xh, yy + d, zh - .05]]), .006, 8))
    return cat(L), cat(D)


def build(c, rows, floor, xdash, zdash, wid, leather='seat', accent='interior_mid', roof_z=None, hbase=None, tub=None, wheel_y=-.36, wheel_x=None):
    """rows: [(x, z, tipo)] con tipo 'front'|'bench'. wid: semiancho interior."""
    sc = c.sc; I = 'interior'
    for x, z, t in rows:
        if t == 'front':
            a, b = seat()
            for y in (-.36, .36): sc.add(I, leather, a.move((x, y, z))); sc.add(I, 'metal_dark', b.move((x, y, z)))
        else:
            a, b = seat(w=2 * wid - .16, back=.60, bench=True, n_head=3); sc.add(I, leather, a.move((x, 0, z))); sc.add(I, 'metal_dark', b.move((x, 0, z)))
            for y in (-.18, .18): sc.add(I, 'interior_dark', rbox((x + .01, y, z + .27), (.012, .006, .5), .002).xf(rot('y', 0)))
    # salpicadero
    xd, zd = xdash, zdash; P = [(-.34, -.02), (-.10, .035), (.06, .040), (.14, .015), (.155, -.04), (.12, -.10), (.13, -.20), (.08, -.34), (-.05, -.42), (-.34, -.42)]
    pr = dens(np.array(P + P[:1]), .02, False)[:-1]; S = []
    for y in np.linspace(-wid, wid, 25):
        k = 1 - .10 * (abs(y) / wid) ** 4; h = .022 * np.exp(-((y - wheel_y) / .17) ** 4)
        S.append(np.column_stack([xd + pr[:, 0] - .05 * (abs(y) / wid) ** 3, np.full(len(pr), y), zd + pr[:, 1] * k + np.where(pr[:, 1] > -.02, h, 0)]))
    sc.add(I, 'interior_dark', loft(S, angle=40))
    # moldura, pantallas, salidas de aire
    yy = np.linspace(-wid + .03, wid - .03, 24); sc.add(I, accent, sweep(np.column_stack([xd + .150 - .05 * (np.abs(yy) / wid) ** 3, yy, np.full(24, zd - .055)]), rrect(.045, .016, .006), up=(1, 0, .15)))
    scr = prism(Polygon(rrect(.27, .145, .012)), 0, .012, .002); M = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0.]]).T
    M = np.column_stack([[0, 1, 0], [-.18, 0, .98], [.98, 0, .18]])
    sc.add(I, 'gloss_black', scr.xf(M, (xd + .150, 0, zd + .045))); sc.add(I, 'screen', prism(Polygon(rrect(.250, .125, .006)), 0, .0125, 0, back=False).xf(M, (xd + .151, 0, zd + .045)))
    sc.add(I, 'gloss_black', prism(Polygon(rrect(.28, .11, .012)), 0, .012, .002).xf(M, (xd + .135, wheel_y, zd + .045))); sc.add(I, 'screen', prism(Polygon(rrect(.255, .085, .006)), 0, .0125, 0, back=False).xf(M, (xd + .136, wheel_y, zd + .045)))
    for y in (-wid + .10, -.10 + .0, .10, wid - .10):
        sc.add(I, 'gloss_black', prism(Polygon(rrect(.13, .05, .01)), 0, .006, .002).xf(M, (xd + .148 - (.03 if abs(y) > .3 else 0), y, zd - .085)))
        for k in (-.014, 0, .014): sc.add(I, 'metal_dark', rbox((xd + .156 - (.03 if abs(y) > .3 else 0), y, zd - .085 + k), (.004, .11, .003), .001))
    # volante
    a = np.linspace(0, 2 * np.pi, 49)[:-1]; ring_ = np.column_stack([0 * a, .185 * np.cos(a), .178 * np.sin(a)]); cxw = (wheel_x or xd + .36); T = rot('y', -24)
    pth = np.vstack([ring_, ring_[:1]]); S = []
    for i in range(48):
        r = ring_[i]; n = r / np.linalg.norm(r); b = np.linspace(0, 2 * np.pi, 10, endpoint=False); S.append(r + np.outer(np.cos(b) * .0155, n) + np.outer(np.sin(b) * .0165, [1, 0, 0]))
    w = loft(np.array(S), cap=False, closed_v=True, angle=60)
    from wheels import outward
    sc.add(I, 'interior_dark', outward(w).xf(T, (cxw, wheel_y, zd + .00)))
    hub = [ellipsoid(np.zeros(3), (.030, .075, .062), 24, 10, 2.8)] + [rbox((0, s * .115, .0), (.016, .11, .036), .007) for s in (-1, 1)] + [rbox((0, 0, -.11), (.016, .045, .11), .007)]
    sc.add(I, 'interior_mid', cat(hub).xf(T, (cxw - .012, wheel_y, zd))); sc.add(I, 'chrome', prism(three_diamonds(.05), 0, .003, .0008).xf(T @ M, (cxw + .018, wheel_y, zd + .008)))
    sc.add(I, 'interior_dark', tube(np.array([[xd + .05, wheel_y, zd - .12], [cxw - .02, wheel_y, zd - .008]]), .032, 14))
    # consola central
    x1 = rows[0][0] + .12; S = []
    for x, h, ww in ((xd - .05, zd - .16, .13), (xd + .16, zd - .24, .13), (xd + .40, floor + .38, .12), (x1 - .22, floor + .38, .12), (x1 - .18, floor + .46, .12), (x1 + .12, floor + .46, .12), (x1 + .16, floor + .40, .11)):
        q = rrect(2 * ww, h - floor, .025); S.append(np.column_stack([np.full(len(q), x), q[:, 0], q[:, 1] + (h + floor) / 2]))
    sc.add(I, 'interior_dark', loft(S, angle=40))
    sc.add(I, 'gloss_black', rbox((xd + .42, 0, floor + .385), (.24, .15, .012), .004)); sc.add(I, 'interior_dark', ellipsoid(np.array([xd + .40, 0, floor + .47]), (.022, .026, .035), 16, 8, 2.6)); sc.add(I, 'chrome', tube(np.array([[xd + .40, 0, floor + .38], [xd + .40, 0, floor + .45]]), .008, 10))
    # espejo interior
    if roof_z: sc.add(I, 'interior_dark', rbox((xd + .34, 0, roof_z - .12), (.03, .23, .065), .012)); sc.add(I, 'mirror', rbox((xd + .357, 0, roof_z - .12), (.003, .21, .05), .001))
