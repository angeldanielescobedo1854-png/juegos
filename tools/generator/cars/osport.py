"""Mitsubishi Outlander Sport 2026/2027 (Xforce).

Carrocería ajustada por mínimos cuadrados a puntos triangulados en tres vistas oficiales calibradas; los contornos
de faros, parrilla, defensas, cristales y molduras están trazados en píxeles de esas vistas (F, R, S)."""
from vehicle import *
WB, R = 2.65, .341
K = dict(
    Hc=[(-.86, .850), (-.80, .940), (-.70, 1.015), (-.60, 1.060), (-.45, 1.101), (-.30, 1.127), (-.10, 1.146), (.10, 1.159), (.24, 1.166), (.34, 1.228), (.50, 1.331), (.70, 1.446), (.90, 1.545), (1.05, 1.596), (1.20, 1.625), (1.40, 1.640), (1.70, 1.648), (2.0, 1.649), (2.3, 1.643), (2.6, 1.623), (2.85, 1.586), (3.1, 1.540)],
    hx=[(-.8, .040), (.1, .022), (.4, .016), (.8, .030), (1.2, .030), (1.8, .032), (2.6, .046), (3.1, .070)],
    hw=[(-.9, .838), (-.5, .873), (0, .884), (.5, .896), (1, .899), (1.5, .899), (2.1, .898), (2.65, .894), (3, .872), (3.4, .819)],
    by=[(-.6, .754), (-.2, .772), (.2, .775), (.55, .789), (1, .816), (1.57, .828), (2.1, .814), (2.45, .770), (2.8, .721), (3.2, .650)],
    low=[(-.6, .855), (0, .863), (.5, .865), (1.5, .869), (2.65, .863), (3.2, .780)], tum=[(.5, .486), (1.1, .447), (1.6, .416), (2.4, .437), (3, .500)],
    f0=[(.22, -.782), (.32, -.846), (.42, -.890), (.50, -.908), (.545, -.897), (.585, -.846), (.62, -.846), (.72, -.854), (.84, -.859), (.92, -.838), (1.02, -.744)],
    f6=[(.22, .097), (.45, .094), (.60, .102), (.84, .096), (1.02, .099)], f8=[(.22, .317), (.45, .284), (.60, .258), (.84, .265), (1.02, .311)],
    r0=[(.25, 3.268), (.37, 3.390), (.48, 3.470), (.60, 3.505), (.70, 3.508), (.80, 3.478), (.95, 3.466), (1.03, 3.480), (1.08, 3.474), (1.12, 3.435), (1.17, 3.384), (1.26, 3.273), (1.42, 3.090), (1.56, 2.922)],
    r6=[(.25, -.067), (.60, -.082), (.87, -.112), (1.05, -.111), (1.26, -.113), (1.56, -.109)], r8=[(.25, -.191), (.60, -.145), (.87, -.180), (1.05, -.212), (1.26, -.285), (1.56, -.257)])
BELT = [(-1, 1.05), (-.3, 1.09), (.2, 1.125), (.55, 1.140), (1.0, 1.150), (1.56, 1.164), (2.0, 1.180), (2.25, 1.218), (2.45, 1.258), (2.7, 1.272), (3.2, 1.262), (3.5, 1.25)]


def body(K=K):
    belt = Curve1D(BELT, .03); c1 = lambda n, s=.08: Curve1D(K[n], s); Hc = c1('Hc', .018); hx = c1('hx', .06); hw, by, low, tum = c1('hw'), c1('by'), c1('low'), c1('tum')
    ff = flare(0, .335, .512, .572, .021, .050); f0_ = lambda x, z: ff(x, z) * sstep(x, -.60, -.40); f0_.arcs = ff.arcs
    feats = [f0_, crease([(-1.2, .545), (-.2, .545)], .022, .050, .26, -1.6, -.36, .16, r=.006), flare(WB, .335, .520, .600, .023, .052), crease([(.4, .552), (.75, .562), (1.3, .586), (1.80, .598), (2.02, .53), (2.2, .46)], .038, .105, .09, .50, 2.14, .34, r=.005),
             crease([(1.90, .985), (1.979, 1.024), (2.05, 1.068), (2.135, 1.112), (2.247, 1.143), (2.386, 1.157), (2.66, 1.165), (3.06, 1.171)], .013, .055, .17, 1.93, 3.25, .20, r=.010)]
    yc = Curve1D([(-.80, .385), (-.747, .415), (-.69, .449), (-.60, .492), (-.53, .535), (-.44, .590), (-.33, .630), (-.14, .652), (.2, .67)], .02)
    def W(x, z):
        b = belt(x); w0 = hw(x); v = np.clip((z - .80) / (b - .80), 0, 1); u = np.clip((.80 - z) / .38, 0, 1.6); w = w0 - (w0 - by(x)) * v ** (2 + 2.2 * sstep(x, 2.0, 2.95) + 3 * (1 - sstep(x, -.5, .3))) - (w0 - low(x)) * u ** 2.2
        d = z - b; p = .014 * np.logaddexp(0, d / .014); w = w - tum(x) * p - .10 * p * p
        for f in feats: w = w + f(x, z)
        return w
    W.guides = [g for f in feats for g in getattr(f, 'guides', [])] + [(belt, o, .30, 3.3) for o in BELTG]; W.arcs = [a for f in feats for a in getattr(f, 'arcs', [])]
    Xr = Nose(K['r0'], K['r6'], K['r8'], .008); sink = stamp(Polygon([(-.5, .855), (.52, .855), (.655, .885), (.52, 1.018), (.44, 1.030), (-.5, 1.030)]), -.016, .035)
    B = Body(W, Nose(K['f0'], K['f6'], K['f8'], .006), lambda y, z: Xr(y, z) + sink(y, z), lambda x, y: Hc(x - .13 * y * y * sstep(x, .02, .30) * (1 - sstep(x, .9, 1.3))) - hx(x) * (np.abs(y) / .6) ** 2.2 - .011 * sstep(np.abs(y) - yc(x), -.012, .030) * (1 - sstep(x, -.10, .22)),
             lambda x, z: np.where(x < 1, .055 + .035 * (1 - sstep(z, .56, .66)), .09 + .05 * sstep(z, 1.1, 1.4)), lambda x: .045 + .035 * sstep(x, .3, 1.0), xa=-.32, ya=.50, xb=2.66, yb=.50, top_slope=Hc.d)
    return B, belt, Hc


def build(year):
    silver = year == 2027
    c = Car(f'outlander-sport-{year}', f'Mitsubishi Outlander Sport {year}', '#a3a4b1' if silver else '#eca400', **({} if silver else dict(paint=dict(c='#f2ae00', m=.72, r=.32))))
    B, belt, Hc = body(); c.B = B; sB, sF = B.sB, B.sF
    c.cams('osport', dict(F=('F', 2.4, 150, 280), f=('F', 1, 0, 0), R=('R', 2.4, 800, 290), r=('R', 1, 0, 0), S=('S', 1, 0, 0)))
    # --- contorno superior: capó / parabrisas / techo
    hf = ('P', np.vstack([[[sF, .927]], c.px('F', [(620, 688), (700, 687), (800, 686), (885, 685), (945, 681), (1080, 664), (1190, 651), (1235, 643), (1270, 624), (1300, 607), (1340, 598), (1400, 592), (1470, 587)]), c.px('S', [(262, 545.5), (300, 543), (340, 540.5), (368, 538.5), (384, 535), (400, 528.5), (420, 518), (436, 509), (444, 504)])]))
    hf = ('P', dens(hf[1], .012, True)); ye = Curve1D([(.20, .735), (.45, .705), (.70, .650), (1.0, .605), (1.3, .592), (2.0, .590), (2.6, .575), (3.0, .56)], .05)
    cowl = lambda y: .305 + .13 * y * y; head = lambda y: 1.055 + .09 * y * y
    xs = np.linspace(.26, 2.94, 60); edge = np.column_stack([xs, ye(xs)]); yy = np.linspace(ye(2.94), 0, 16); rear = np.column_stack([2.94 + .05 * (1 - (yy / yy[0]) ** 2), yy])
    bottom = [('f', [(0, .245), (.55, .245)]), ('P', [(-1.02, .25), (-.62, .262), (0, .30), (2.60, .30)]), ('s', [(2.75, .30), (3.02, .33)]), ('r', [(.62, .355), (.45, .352), (0, .352)])]
    c.set_body(B, [hf, ('t', edge), ('t', rear)], bottom)
    A1 = [(180, 900), (190, 800), (197, 765), (203, 735), (212, 707), (226, 685), (246, 669), (275, 657), (305, 651), (340, 649), (375, 650), (402, 655), (425, 665), (445, 680), (460, 700), (471, 726), (479, 756), (482, 800), (484, 900)]
    A2 = [(1150, 900), (1156, 800), (1160, 760), (1168, 725), (1181, 696), (1200, 671), (1225, 652), (1260, 639), (1300, 635), (1340, 637), (1372, 647), (1397, 663), (1414, 686), (1426, 716), (1433, 750), (1437, 800), (1440, 900)]
    arc_ = lambda q: ('P', c.px('S', q, 9, True)); w1, w2 = arc_(A1), arc_(A2); a1, a2 = c.P(w1), c.P(w2); arches = unary_union([a1, a2]); c.region = c.region.difference(arches)
    for w in (w1, w2): c.well([(a, b) for a, b in B.liftP(w[1])[:, [0, 2]]], z0=.29)
    # --- planta
    c.topside(hf, ye, (.26, 2.94), cowl, head, y0=.80, gapc=.075, frit=.045, bow=.05, roof=False)
    RF = c.roof_poly
    if silver: c.put('techo', 'paint', RF.buffer(-.004), dom='T', depth=.012, hmax=.045)
    else:
        pn = rounded(RF.buffer(-.075).union(RF.buffer(-.004).intersection(box(0, -.52, 1.25, .52))).intersection(box(0, -1, 1.72, 1)), .02)
        c.put('techo', 'gloss_black', pn.buffer(-.0025), dom='T', depth=.012, hmax=.045); c.put('techo', 'paint', RF.buffer(-.004).difference(pn.buffer(.0005)), dom='T', depth=.012, hmax=.045)
        c.rails(1.10, 2.74, lambda x: ye(x) + .004, h=.008, w=.024)
    for a, b, w in ((-.52, -.16, .60), (.06, .36, .46)): c.wiper('limpiaparabrisas', (cowl(a) - .030, a), (cowl(b) + .075, b), w=w)
    # --- cristales laterales: marco negro, vidrio y custodia
    dl = c.tr('S', [(476, 507.5), (500, 508.5), (560, 507), (640, 503.5), (750, 499.5), (900, 494), (1000, 491), (1080, 486), (1150, 473), (1220, 458), (1300, 455.5), (1440, 456.5), (1452, 452), (1404, 437), (1327, 435.5), (1250, 393), (1174, 363.5), (1150, 360), (1100, 358), (1000, 357), (900, 357.5), (800, 358.5), (755, 359.5), (742, 356), (715, 360), (690, 374), (650, 394), (600, 424), (550, 456), (500, 490)])
    rb = c.tr('r', [(1106, 350), (985, 352), (900, 358), (838, 374), (816, 392), (815, 441.5), (769, 442.5), (740, 452), (769, 463), (849, 466.5), (880, 473), (917, 479), (1000, 482.5), (1106, 484)])
    dl = c.carve(dl.buffer(.001)); rb = c.carve(rb); W_ = lambda q, r=.012: c.tr('S', q, r)
    g1 = W_([(647, 500.5), (636, 470), (614, 447), (650, 425), (700, 395.5), (748, 375.5), (770, 370), (790, 368), (893, 367.5), (880, 440), (869, 491.5)], .014); g0 = W_([(546, 503.5), (566, 482), (596, 458), (612, 477), (622, 502)], .006)
    g2 = W_([(944, 487.5), (950, 367.5), (1100, 368.5), (1146, 371), (1160, 390), (1172, 425), (1177, 462), (1100, 480)], .014); g3 = W_([(1186, 374), (1250, 401), (1322, 442), (1296, 449), (1230, 451)], .008)
    gl = unary_union([g1, g2, g3]); blk = dl.difference(gl.buffer(.0015))
    for q in ([(917, 350), (906, 500)], [(1172, 350), (1222, 465)], [(690, 368), (640, 400), (600, 427), (562, 457), (541, 484), (529, 512)]): blk = blk.difference(LineString(c.px('S', q, 9)).buffer(.0022))
    c.put('marcos_ventanas', 'gloss_black', blk, off=-.001, depth=.010, tol=3.2, hmin=.006, hmax=.05)
    for g in (g1, g2): c.put('marcos_ventanas', 'tire', g.buffer(.0005).difference(g.buffer(-.007)), off=-.0035, edge=.001, depth=.004)   # juntas de goma
    for nm, g, m in (('cristal_delantero', g1, 'glass'), ('cristal_trasero', g2, 'glass'), ('cristal_custodia', g3, 'glass_dark')): c.put(nm, m, g.buffer(.004), off=-.006, edge=0, shrink=0, rim=False, hmax=.045, tol=4)
    # --- luneta envolvente
    lg = c.tr('R', [(790, 170), (480, 190), (240, 196), (142, 250), (106, 330), (122, 418), (285, 446), (480, 458), (790, 462)], .01); c.put('luneta', 'gloss_black', rb.difference(lg.buffer(-.030)), depth=.010, hmax=.05)
    c.put('luneta', 'glass_dark', lg.buffer(-.029), off=-.003, edge=0, shrink=0, rim=False, hmax=.05, tol=4)
    for i in range(9): z = 1.300 + i * .022; c.put('luneta', 'defrost', box(sB - .47 + i * .008, z, sB + .47, z + .0016).intersection(lg.buffer(-.034)), off=-.0024, edge=0, shrink=0, rim=False)
    # --- faro: tira LED, módulo de proyectores, aletas verticales y trapecio satinado
    f6 = lambda q, r=0.: c.tr('f', q, r, 4)
    full = f6([(523.5, 579.5), (541, 565), (600, 558.5), (661, 551), (668, 548), (686, 538), (702, 530), (720, 527), (738, 526.5), (748, 526), (728, 548), (717, 560), (712, 570), (711, 590), (713, 620), (715, 650), (717, 682), (713, 686), (620, 689.5), (612, 688), (605, 680)]); full = c.carve(full)
    q0 = c.px('f', [(560, 640), (640, 650), (700, 680), (660, 610), (705, 600)]); lens = full.difference(f6([(515, 599.3), (660, 594.5), (672, 620), (690, 655), (740, 662), (740, 720), (500, 720)])); low = full.difference(lens.buffer(.0004))
    c.lamp('faro', lens, depth=.070, house='lamp_dark', wall='lamp_dark', lens_kw=dict(tol=4, hmax=.03)); Wl, Fl = recess(B, 'P', low.buffer(-.0012), .040); c.sc.both('faro', 'gloss_black', Wl); c.sc.both('faro', 'gloss_black', Fl)
    up = f6([(537, 576), (547, 569), (600, 564.5), (665, 559), (675, 556), (690, 547), (706, 539), (722, 536), (741, 533.5), (724, 548), (707, 566.5), (700, 568.5), (640, 570.5)], .0008).intersection(lens.buffer(-.004))
    c.raised('faro', 'led_white', up, -.060, -.010, .0025); c.raised('faro', 'lamp_chrome', lens.intersection(f6([(520, 575), (545, 562), (661, 548), (700, 525), (760, 520), (700, 568), (640, 571), (537, 577)])).difference(up.buffer(.0025)).buffer(-.0008), -.060, -.022, .002)
    band = f6([(530, 583), (537, 578.5), (640, 573.5), (661, 573), (659, 589), (640, 590.5), (541, 593.5)], .0008); c.raised('faro', 'chrome_dark', band, -.066, -.046, .002)
    b = band.bounds; uu = lambda t: b[0] + (b[2] - b[0]) * t; zc = lambda t: np.mean([p[1] for p in np.array(band.intersection(box(uu(t) - .001, 0, uu(t) + .001, 2)).exterior.coords)])
    for t in (.30, .55, .80): c.projector('faro', (uu(t), zc(t)), .0135, off=-.030, ring='chrome')
    for t in (.17, .425, .675, .92): p = Point(uu(t), zc(t)); c.raised('faro', 'lamp_dark', box(uu(t) - .0022, 0, uu(t) + .0022, 2).intersection(band.buffer(-.001)), -.050, -.020, .001)
    fin = [((670, 580), (703, 579.5), (705, 587.5), (665, 588.5)), ((675, 595), (704, 594.5), (705, 602.5), (670.5, 603.5)), ((680, 610), (705, 609.5), (706, 617), (676, 618)), ((688, 625.5), (706, 625), (707, 631.5), (682, 632.5)), ((693, 640), (707, 639.5), (708, 645.5), (688, 646.5))]
    for q in fin: g = f6(q).intersection(lens.buffer(-.003)); zz = g.bounds; c.put('faro', 'led_soft', g, off=tilt((zz[0], zz[1], -.012), (zz[2], zz[1], -.012), (zz[0], zz[3], -.034)), edge=.0012, depth=.024); c.raised('faro', 'chrome_dark', g.buffer(.0035).difference(g.buffer(.0008)), -.060, -.036, .001)
    c.raised('faro', 'lamp_chrome', f6([(703.5, 571), (711, 569), (709.5, 600), (711, 650), (706.5, 650), (706, 600)]).intersection(lens.buffer(-.002)), -.060, -.016, .0015)
    ln = f6([(537.5, 597.5), (657, 593.6), (660, 595.6), (659, 597.6), (541, 601)]); c.raised('faro', 'chrome', ln.difference(lens.buffer(.0006)), -.03, .0015, .0012)
    black = f6([(545, 601.5), (662, 598), (672, 620), (690, 656), (718, 662), (718, 671), (684, 666.5), (676, 662), (645, 612.5)]).intersection(low); c.raised('faro', 'gloss_black', black.buffer(-.0012), -.038, -.012, .0025)
    tz = f6([(543, 603.5), (644, 613.5), (675, 663), (682, 667.5), (622, 685.5), (613, 684.5), (607, 679)]).intersection(low.buffer(-.0012)); z0 = tz.bounds
    c.put('faro', 'satin', tz, off=tilt((q0[0][0], q0[0][1], -.012), (q0[1][0], q0[1][1], -.024), (q0[2][0], q0[2][1], -.022)), edge=.002, depth=.018)
    lt = f6([(622, 686), (682, 668), (690, 669.5), (715, 671.5), (715.5, 684)]).intersection(low.buffer(-.0012)); b = lt.bounds; c.put('faro', 'satin', lt, off=tilt((b[0], b[1], -.002), (b[2], b[1], -.002), (b[0], b[3], -.030)), edge=.002, depth=.018)
    c.raised('faro', 'chrome', low.buffer(-.0010).difference(low.buffer(-.0042)).difference(f6([(660, 560), (760, 560), (760, 668), (684, 664), (655, 610)])).difference(ln.buffer(.001)), -.03, .0008, .0012)
    # --- parrilla Dynamic Shield: piezas en cuña sobre panal
    gr = c.tr('F', [(440, 783), (700, 780.5), (868, 779), (893, 788), (912, 808), (1056, 984), (440, 988)], .006); gr = c.carve(gr); c.opening('parrilla', gr, depth=.095, mat='gloss_black')
    rows = [c.px('f', [(476, y)])[0][1] for y in (621.5, 648.5, 674.5)]; rows = [rows[0] + (rows[0] - rows[2]) / 2, *rows, rows[2] - (rows[0] - rows[2]) / 2]; pt = .142; hexs = []; near = gr.buffer(-.004)
    for i, z in enumerate(rows):
        o_ = 0 if i % 2 else pt / 2
        for k in range(-1, 7):
            u = sF + o_ + k * pt
            if near.buffer(-.012).contains(Point(u, z)) and u >= sF - 1e-6: c.brick('parrilla', (u, z), .078, .034, .060, top=-.006 - .008 * min(1, (u - sF) / .5))
            h = pt / 2 + u; hexs.append(rounded(Polygon([(h - .052, z), (h - .034, z + .026), (h + .034, z + .026), (h + .052, z), (h + .034, z - .026), (h - .034, z - .026)]), .003))
    c.raised('parrilla', 'grille_black', gr.buffer(-.001).difference(unary_union(hexs)), -.088, -.052, .003); c.raised('parrilla', 'gloss_black', gr.buffer(-.0008).difference(gr.buffer(-.008)), -.09, -.010, .003)
    c.raised('parrilla', 'grille_lip', c.tr('F', [(440, 976), (1040, 972), (1052, 984), (440, 988)]).intersection(gr.buffer(-.001)), -.05, -.004, .002)
    pq = c.px('f', [(374, 584), (384.5, 584), (403.5, 624), (400.5, 631.5), (361, 631.5), (357, 626)])[:, 1]; T3 = rounded(Polygon([(sF - .014, pq[0]), (sF + .014, pq[0]), (sF + .066, pq[2] + .004), (sF + .060, pq[3]), (sF - .060, pq[3]), (sF - .066, pq[2] + .004)]), .005)
    c.sc.add('emblema', 'chrome_dark', panel(B, 'P', T3, off=.012, edge=.003, depth=.032, hmax=.03)); c.sc.add('emblema', 'gloss_black', panel(B, 'P', T3.buffer(-.005), off=.0135, edge=.0015, depth=.004, hmax=.03)); zc_ = (pq[0] + pq[3]) / 2 - .003; c.badge('emblema', (sF, zc_ - .012), three_diamonds(.098), 'chrome', .0060, base=.0135, bev=.0022)
    # --- defensa delantera: masa negra, U de color y toma inferior
    bl = unary_union([c.tr('F', [(440, 988), (1058, 984), (1064, 990), (1088, 1047), (1176, 1154), (1260, 1158), (1260, 1400), (440, 1400)]), c.tr('S', [(60, 900), (60, 778), (78, 756), (90, 772), (104, 776), (178, 777.5), (182, 900)])])
    U = c.tr('F', [(440, 1172), (800, 1171), (816, 1164), (826, 1150), (834, 1062), (846, 1040), (856, 1034), (984, 1030), (1002, 1039), (1112, 1160), (1148, 1236), (1151, 1266), (1142, 1269), (940, 1270), (905, 1261), (440, 1262)], .004)
    toma = c.tr('F', [(440, 1090), (826, 1078), (818, 1150), (800, 1164), (440, 1165)], .003).difference(U.buffer(.0015)); fog = c.tr('F', [(845, 1187), (1024, 1187), (1034, 1196), (1058, 1238), (906, 1240), (892, 1234)], .003)
    # --- arcos y zócalo (plástico granulado)
    o1 = c.tr('S', [(174, 900), (175, 778), (178, 750), (184, 722), (193, 694), (206, 669), (226, 650), (254, 635), (290, 626), (330, 622), (370, 622.5), (405, 628), (435, 640), (459, 659), (477, 686), (490, 716), (498, 745), (503, 777), (506, 900)], smooth=True); o2 = c.tr('S', [(1130, 900), (1133, 763), (1139, 731), (1149, 699), (1165, 668), (1188, 643), (1220, 624), (1258, 611), (1300, 606.5), (1340, 608.5), (1378, 618), (1408, 635), (1430, 660), (1445, 690), (1454, 720), (1459, 742), (1470, 900)], smooth=True)
    zo = c.tr('S', [(498, 900), (498, 777), (545, 775.5), (563, 768), (590, 755), (625, 744.5), (700, 741.5), (890, 734.5), (985, 729), (1000, 731), (1064, 763), (1140, 763), (1140, 900)])
    rr = unary_union([c.tr('R', [(790, 896), (163, 893), (100, 899), (60, 935), (10, 1040), (-20, 1080), (-140, 1090), (-140, 1400), (790, 1400)]), c.tr('S', [(1450, 742), (1501, 731), (1540, 690), (1560, 700), (1560, 900), (1440, 900)])])
    clad = c.carve(unary_union([bl, o1, o2, zo, rr])); hol = unary_union([U, toma]); V_ = c.tr('R', [(790, 1092), (482, 1092), (468, 1088), (456, 1078), (420, 962), (410, 948), (398, 944), (210, 942), (166, 946), (152, 958), (102, 1018), (58, 1078), (60, 1130), (74, 1194), (356, 1198), (396, 1180), (790, 1180)], .004)
    gro = [LineString(c.px('S', q, 9)).buffer(.0022) for q in ([(476, 806), (525, 801), (800, 796), (1133, 787), (1160, 787)], [(507, 700), (520, 782), (525, 801)], [(887, 728), (884, 770), (889, 790)], [(1132, 760), (1131, 790)])]
    c.put('molduras_inferiores', 'black_plastic', clad.difference(unary_union([*gro, U.buffer(.0008), toma, V_.buffer(.0008)])), off=.006, edge=.0040, depth=.020, hmax=.07)
    ins = unary_union([c.tr('S', q, .004) for q in ([(556, 778), (596, 762), (640, 749.5), (700, 746.5), (882, 740), (879, 775)], [(891, 739.5), (985, 734), (1002, 737), (945, 773), (885, 775)])]); c.raised('molduras_inferiores', 'dark_plastic', ins, .004, .0115, .003, hmax=.03)
    b = ins.bounds; st = [];   # textura de rombos del inserto
    for i in range(int((b[2] - b[0]) / .036) + 1):
        for j in range(5): x, z = b[0] + (i + .5 * (j % 2)) * .036, b[1] + .010 + j * .017; st.append(Polygon([(x - .015, z), (x, z + .0068), (x + .015, z), (x, z - .0068)]))
    c.put('molduras_inferiores', 'dark_plastic', unary_union(st).intersection(ins.buffer(-.006)), off=.0136, edge=.0018, depth=.002, hmax=.03)
    c.put('defensa_delantera', 'paint', U.difference(fog), off=.020, edge=.006, depth=.030, hmax=.05); cp = c.tr('F', [(846, 1048), (936, 1048), (938, 1072), (846, 1074)], .003); c.put('defensa_delantera', 'under', cp.difference(cp.buffer(-.0012)), off=.0203, edge=0, shrink=0, rim=False)
    c.opening('defensa_delantera', fog, depth=.045, mat='gloss_black', floor='gloss_black'); c.opening('defensa_delantera', toma, depth=.080, mat='black_plastic')
    Wf, _ = recess(B, 'P', fog, .02, top=.016); c.sc.both('defensa_delantera', 'gloss_black', Wf); q = c.px('F', [(1000, 1212), (1028, 1216), (930, 1213)])
    for p, r in ((q[0], .013), (q[1], .009)): c.projector('antiniebla', p, r, off=-.012, ring='chrome_dark')
    c.raised('antiniebla', 'chrome_dark', box(q[2][0] - .035, q[2][1] - .010, q[2][0] + .030, q[2][1] + .010).intersection(fog.buffer(-.006)), -.04, -.026, .002)
    for y in (1118,): z = c.px('F', [(700, y)])[0][1]; c.raised('defensa_delantera', 'grille_black', box(sF - 1, z - .004, sF + 1, z + .004).intersection(toma.buffer(-.001)), -.07, -.030, .002)
    for u in (0, .115, .23, .345): c.raised('defensa_delantera', 'grille_black', box(sF + u - .003, 0, sF + u + .003, 1).intersection(toma.buffer(-.001)), -.07, -.034, .0015)
    for q in ([(790, 995), (560, 995), (560, 1075), (790, 1072)],): pass
    c.plate('matricula_delantera', (sF, c.px('F', [(552, 1077)])[0][1]), txt='OUTLANDER SPORT', off=.024)
    lipf = c.tr('F', [(440, 1268), (925, 1276), (1148, 1276), (1160, 1240), (1170, 1292), (440, 1292)]); c.raised('defensa_delantera', 'black_plastic', lipf, .0, .022, .005)
    # --- pilotos en T: marco, elementos LED independientes, cristal ahumado
    t = lambda q, r=0.: c.tr('r', q, r, 4)
    T1 = t([(777, 501.5), (790, 497.5), (815, 496.8), (837, 499.5), (846, 505), (856, 510.5), (858, 520), (861, 536), (836, 602.5), (810, 603.5), (787, 607), (795, 545), (795.5, 531), (793, 524)]); T2 = t([(857, 510.8), (930, 512.8), (975, 516), (981, 519), (994, 533.8), (930, 535), (862, 537)]); T1 = c.carve(T1); T2 = c.carve(T2)
    for g in (T1, T2): c.lamp('piloto', g, depth=.050, house='lamp_dark', lens='lens_smoke', lens_kw=dict(tol=4, hmax=.03)); c.raised('piloto', 'gloss_black', g.buffer(-.0030).difference(g.buffer(-.0085)), -.05, -.006, .0015)
    red = t([(797, 503), (826, 503), (848, 519), (859, 521), (858, 527), (849, 527.5), (824, 590), (800, 590), (807, 528)], .001).intersection(T1.buffer(-.007)); c.raised('piloto', 'tail_red', red, -.048, -.026, .002)
    c.raised('piloto', 'led_red', t([(808, 505), (826, 505), (846, 519.5), (857, 521), (857, 526.5), (818, 526.5)], .001).intersection(T1.buffer(-.007)), -.03, -.012, .003); c.raised('piloto', 'led_red', t([(863, 521), (977, 522.8), (982, 527), (863, 527)], .0008), -.05, -.012, .003)
    for x0, x1, x2, x3, y0, y1 in ((816, 836.5, 839, 816, 533, 539.5), (814.5, 833, 834.5, 813.5, 543, 550.5), (812.5, 830, 830.5, 812, 554, 560), (811, 826, 827, 810.5, 564.5, 570.5), (809.5, 821, 823.5, 809, 575, 580.5)): c.raised('piloto', 'led_red', t([(x0, y0), (x1, y0), (x2, y1), (x3, y1)]), -.03, -.014, .002)
    for q in ([(850, 532), (854, 531), (847, 547.5), (843.5, 548)], [(841.5, 553), (845, 552), (838.5, 569), (835, 569.5)], [(834, 574), (838, 573.5), (831.5, 588.5), (828, 588.5)]): c.raised('piloto', 'led_soft', t(q).intersection(T1.buffer(-.004)), -.04, -.012, .0015)
    c.raised('piloto', 'lamp_chrome', t([(808, 594), (829.5, 593.5), (828, 598.5), (807.5, 599.5)]).intersection(T1.buffer(-.004)), -.04, -.014, .0015); c.raised('piloto', 'lamp_chrome', t([(832, 502), (838, 502), (853, 512.5), (975, 517.5), (978, 519.5), (860, 516.5), (850, 516)]).intersection(unary_union([T1, T2]).buffer(-.005)), -.04, -.012, .001)
    # --- defensa trasera
    rx = c.tr('R', [(151, 1070), (404, 1068), (414, 1104), (376, 1148), (160, 1152), (151, 1144)], .003); c.put('defensa_trasera', 'paint', V_.difference(rx), off=.018, edge=.006, depth=.028, hmax=.05); c.put('defensa_trasera', 'black_plastic', rx.buffer(-.001), off=.006, edge=.003, depth=.02)
    c.raised('defensa_trasera', 'red_plastic', c.tr('R', [(162, 1118), (338, 1115), (339, 1144), (166, 1146)], .002), .004, .012, .002)
    pz = c.tr('R', [(790, 930), (600, 930), (600, 1082), (790, 1082)]); c.plate('matricula_trasera', (sB, (pz.bounds[1] + pz.bounds[3]) / 2), off=.014, txt='OUTLANDER SPORT')
    c.badge('emblema', (sB, c.px('R', [(721, 552)])[0][1]), three_diamonds(.092), 'chrome', .006, bev=.0018); q = c.px('R', [(262, 822), (264, 836)])
    for p, tx, dz in zip(q, ('OUTLANDER', 'SPORT'), (.0025, -.0025)): c.badge('emblema_modelo', (2 * sB - p[0], p[1] + dz), text(tx, .0145, spacing=.003, stretch=1.35), 'chrome', .0030, base=.0012, bev=.0005)
    # --- líneas de corte
    c.cut(('P', c.px('S', [(530, 503), (524, 520), (514, 540), (505, 560), (500, 585), (498.5, 610), (500, 640), (504, 680), (509, 720), (516, 760), (521, 795)], 9, True)) and [('P', c.px('S', [(531, 503), (524, 520), (514, 540), (505, 560), (500, 585), (498.5, 610), (500, 640), (504, 680), (509, 720), (516, 760)], 9, True))])
    c.cut([('P', c.px('S', [(906, 490), (902, 505), (896, 530), (892.5, 560), (891, 600), (891, 660), (889, 690), (887.5, 728), (886, 745)], 9, True))]); c.cut([('P', c.px('S', [(1218, 455), (1228, 474), (1240, 497), (1242.5, 520), (1241, 550), (1237, 585), (1231, 618), (1226, 632)], 9, True))])
    c.cut([('P', c.px('S', [(196, 560), (210, 580), (228, 606), (250, 637)], 9, True))], [('P', c.px('S', [(1400, 628), (1420, 616), (1443, 606), (1490, 600), (1500, 599)], 9, True))])
    c.cut([('P', c.px('r', [(850, 464), (847, 480), (842, 490), (835, 500)], 4))], [('P', c.px('r', [(834, 600), (849, 624), (863, 646), (869, 664)], 4))])
    LS = lambda *q: tuple(c.px('S', [q])[0]); LR = lambda *q: tuple(c.px('r', [q])[0])
    for nm, a, b in (('puerta_delantera', (787, 545), (884, 543)), ('puerta_trasera', (1132, 533.5), (1227, 529))): p, q = c.px('S', [a, b]); c.handle2(nm, p, q, h=.046)
    c.finish_panels({'defensa_delantera': LS(155, 640), 'aleta_delantera': LS(330, 580), 'puerta_delantera': LS(700, 600), 'puerta_trasera': LS(1000, 600), 'costado_trasero': LS(1330, 520), 'defensa_trasera': LS(1500, 660), 'porton': LR(1000, 570), 'montante': (*LS(610, 414), 'gloss_black'), 'montante_': (*LS(520, 474), 'gloss_black')}, tol=3.2, hmax=.055)
    c.core(-.62, .56, .30, .90); c.core(3.05, .60, .36, 1.1); c.underlay([arches, dl, gr, full, T1, T2, toma, fog, rb])
    fc = c.px('S', [(1383, 532)])[0]; ring_ = Point(*fc).buffer(.079, 40); c.sc.add('costado_trasero_L', 'under', panel(B, 'P', ring_.difference(ring_.buffer(-.0032)), off=.0006, edge=.0003, depth=.001).mirror())
    # --- tiradores, espejos, alerón, antena
    c.mirror2(.745, .855, 1.090, 1.128, 1.292, depth=.165, foot=(.665, 1.150))
    c.spoiler('aleron', 'paint', 2.80, 3.255, .60, drop=.050, th=.026, tipk=(.20, .052), root=.12); c.fin(2.62)
    c.wiper('limpialuneta', c.px('R', [(735, 455)])[0], c.px('R', [(640, 428)])[0], w=.30, front=False, off=.012)
    # --- bajos, ruedas, interior
    c.floor(-.62, 3.1, .25, .74, [(0, .42), (WB, .43)]); c.chassis(WB, R, .785, .25, [(.6, -.10, .23), (1.6, -.12, .22), (2.3, .1, .25), (2.9, .42, .29), (3.20, .47, .31)]); c.flap(-.41, .80, .25)
    c.add_wheels(WB, R, .243, .225, 'swirl5', .795, face='wheel_machined', dark='wheel_black', size='225/50R18')
    interior.cards(c, [(.62, 1.46), (1.62, 2.30)], .40, belt); interior.liners(c, blk)
    interior.build(c, [(1.42, .66, 'front'), (2.28, .70, 'bench')], .34, .62, 1.10, .66, roof_z=1.56)
    c.sc.add('interior', 'headliner', panel(B, 'T', RF.buffer(-.03), off=-.040, rim=False, edge=0, tol=12)); c.sc.add('interior', 'carpet', rbox((1.55, 0, .33), (2.2, 1.40, .03), .01)); c.sc.add('interior', 'interior_dark', rbox((2.88, 0, .72), (.5, 1.15, .03), .01))
    return c, dict(largo=4.39, ancho=1.81, alto=1.66, batalla=WB)
