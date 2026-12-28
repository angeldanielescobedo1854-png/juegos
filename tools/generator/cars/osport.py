"""Mitsubishi Outlander Sport 2026/2027 (Xforce)."""
from vehicle import *


def build(year):
    silver = year == 2027
    c = Car(f'outlander-sport-{year}', f'Mitsubishi Outlander Sport {year}', '#8f90a0' if silver else '#e08a00', **({} if silver else dict(paint=dict(c='#e58c00', m=.35, r=.34))))
    pc = persp(1.053, 1.30, .90); WB, R = 2.65, .341
    # --- siluetas (medidas sobre la foto lateral)
    top = pc([(-.80, .90), (-.70, .955), (-.60, 1.005), (-.45, 1.055), (-.30, 1.095), (-.10, 1.125), (.10, 1.143), (.24, 1.155)])
    ws = pc([(.34, 1.175), (.50, 1.262), (.70, 1.378), (.90, 1.488), (1.02, 1.548), (1.15, 1.582), (1.35, 1.602), (1.65, 1.610), (2.0, 1.603), (2.3, 1.590), (2.6, 1.566), (2.75, 1.548), (2.9, 1.525)])
    Hc = Curve1D(top + ws, .014); base_x = ws[0][0]
    hx = Curve1D([(-1, .05), (.1, .055), (.36, .06), (.62, .13), (.9, .135), (1.15, .07), (1.6, .055), (3, .06)], .05)         # caída transversal (bombeo) en y=.6
    fr = pc([(-.765, .30), (-.795, .42), (-.800, .52), (-.765, .60), (-.745, .72), (-.735, .84), (-.715, .92), (-.67, 1.0), (-.6, 1.1)])
    Fz = Curve1D([(z, x) for x, z in fr], .012)
    rr = pc([(3.18, .28), (3.30, .38), (3.365, .50), (3.375, .60), (3.350, .68), (3.330, .78), (3.300, .88), (3.315, 1.0), (3.300, 1.10), (3.235, 1.20), (3.13, 1.28), (3.02, 1.37), (2.92, 1.46), (2.84, 1.54)])
    Rz = Curve1D([(z, x) for x, z in rr], .016)
    hw = Curve1D([(-1.0, .80), (-.55, .862), (0, .878), (.7, .872), (1.5, .876), (2.65, .880), (3.05, .862), (3.5, .815)], .10)
    belt = Curve1D([(-1, 1.02), (0, 1.12), (.6, 1.165), (1.5, 1.185), (2.0, 1.21), (2.4, 1.26), (3.0, 1.27), (3.5, 1.24)], .08)
    feats = [flare(0, .335, .455, .475, .026, .075), flare(WB, .335, .470, .500, .030, .085),
             crease([(.4, .555), (.9, .600), (1.5, .640), (1.85, .655), (2.2, .54)], .026, .15, .10, .50, 2.12, .25, r=.008),
             crease([(1.6, 1.00), (2.0, 1.06), (2.3, 1.12), (3.3, 1.13)], .012, .12, .22, 1.75, 3.3, .35, r=.02),
             dent(1.37, 1.045, .080, .036, .024), dent(2.31, 1.075, .080, .036, .024)]
    W = bodyside(hw, belt, feats, zm=.74, low=.055, zl=.33, sh=.022, tum=.40, tum2=.12, ledge=.012)
    sweepF = Curve1D([(.2, .16), (.5, .13), (.9, .15), (1.1, .22)], .03)
    B = Body(W, lambda y, z: Fz(z) + sweepF(z) * (y / .8) ** 2.6, lambda y, z: Rz(z) - .10 * (y / .8) ** 2.4,
             lambda x, y: Hc(np.where(x > .2, x - .13 * y * y * (1 - sstep(x, .9, 1.3)), x)) - hx(x) * (y / .6) ** 2.0 * .55,
             lambda x, z: np.where(x < 1, .13, .10 + .05 * sstep(z, 1.1, 1.4)), lambda x: .055 + .03 * sstep(x, .3, 1.0), xa=-.32, ya=.50, xb=2.66, yb=.50, top_slope=Hc.d)
    c.B = B
    # --- borde superior: capó / parabrisas / techo
    hf = B.sp(('P', B.sF, .978), ('P', B.sF + .30, .977), ('f', .60, .976), ('s', -.60, .985), ('s', -.45, 1.030), ('s', -.30, 1.056), ('s', -.10, 1.066), ('s', .09, 1.080), ('s', .20, 1.112), ('s', .29, 1.160))
    ye = Curve1D([(.30, .725), (.60, .675), (.95, .610), (1.3, .590), (2.0, .588), (2.6, .560), (2.9, .54)], .04)
    xs = np.linspace(.36, 2.80, 60); edge = np.column_stack([xs, ye(xs)])
    xR = lambda y: 2.80 - .06 * (y / .55) ** 2
    yy = np.linspace(ye(2.8), 0, 16); rear = np.column_stack([xR(yy) + (2.80 - xR(ye(2.8))) * 0, yy]); edge = edge[edge[:, 0] < rear[0, 0] - .01]
    bottom = [('f', [(0, .30), (.55, .30)]), ('P', [(-1.02, .30), (-.62, .295), (.0, .31), (2.60, .31)]), ('s', [(2.75, .31), (3.10, .33)]), ('r', [(.45, .36), (0, .36)])]
    c.set_body(B, [hf, ('t', edge), ('t', rear)], bottom)
    A1 = c.arch(0, .410, .425, .34, 2.25); A2 = c.arch(WB, .425, .440, .34, 2.25)
    a1, a2 = c.P(('s', A1)), c.P(('s', A2)); arches = unary_union([a1, a2]); c.region = c.region.difference(arches)
    c.well(A1, z0=.29); c.well(A2, z0=.29)
    # --- planta: capó, vierteaguas, parabrisas, techo
    hs = B.liftP(hf[1])[:, :2]; hs[0, 1] = 0
    cowl = lambda y, d=0: .335 + .115 * y * y + d
    H = Polygon(np.vstack([hs, [[cowl(y, -.055), y] for y in np.linspace(.70, 0, 20)]])); H = fix(H); sy = lambda g: unary_union([g.buffer(1e-5), scale(g, 1, -1, origin=(0, 0)).buffer(1e-5)]).buffer(-1e-5)
    c.put('capo', 'paint', sy(H).buffer(-GAP / 2), dom='T', depth=.02, tol=4.5, hmin=.006)
    Y = np.linspace(0, .76, 20); cw = Polygon(np.vstack([[[cowl(y, -.055), y] for y in Y], [[cowl(y, .03), y] for y in Y[::-1]]])); clipE = Polygon(np.vstack([[[.1, 0]], [[.1, .70]], hs[-1:], edge, rear, [[2.8, 0]]]))
    c.put('vierteaguas', 'black_plastic', sy(fix(cw.intersection(clipE.buffer(.004)))), dom='T', off=-.012)
    hd = lambda y, d=0: 1.10 + .10 * y * y + d
    WS = Polygon(np.vstack([[[cowl(y, .012), y] for y in np.linspace(0, .9, 20)], [[hd(y), y] for y in np.linspace(.9, 0, 20)]])).intersection(clipE); WS = sy(WS)
    c.put('parabrisas', 'glass_front', WS.buffer(-.045), dom='T', off=-.004, edge=0, shrink=0, rim=False); c.put('parabrisas', 'gloss_black', WS.buffer(-.003).difference(WS.buffer(-.047)), dom='T', off=-.0035, depth=.010)
    c.sc.add('parabrisas', 'interior_dark', rbox((1.03, 0, Hc(1.03) - .055), (.10, .10, .035), .01))
    RF = sy(fix(clipE.intersection(Polygon(np.vstack([[[hd(y), y] for y in np.linspace(0, .9, 20)], [[3.2, .9], [3.2, 0]]]))))); c.put('techo', 'paint', RF.buffer(-.004), dom='T', depth=.012)
    for a, b in ((-.16, .50), (.42, .18)): c.wiper('limpiaparabrisas', (cowl(a, -.01), a), (.62 if b > .3 else .60, b), w=.62)
    # barras de techo
    rl = [(x, ye(x) - .015) for x in np.linspace(1.22, 2.62, 30)]; X = B.liftT(rl); N = B.normal(X); e = np.minimum(1, np.minimum(np.linspace(0, 8, 30), np.linspace(8, 0, 30))); rp = X + N * (.004 + .022 * e ** .5)[:, None]
    c.sc.both('barras_techo', 'gloss_black', sweep(rp, np.array([rrect(.024, .016 + .010 * q, .006) for q in e]), up=N))
    # --- línea de cristales (DLO)
    dlo = [(.36, 1.165), (.62, 1.166), (1.52, 1.180), (1.95, 1.195), (2.30, 1.252), (2.50, 1.268), (3.10, 1.272)]
    up = c.P(('s', [(.40, 1.215), (.62, 1.332), (.82, 1.440), (.98, 1.512), (1.08, 1.540), (1.30, 1.553), (1.80, 1.553), (2.20, 1.545), (2.33, 1.522), (2.72, 1.335), (2.95, 1.335), (3.06, 1.325), (3.16, 1.272), (2.50, 1.262), (2.30, 1.247), (1.95, 1.190), (1.52, 1.175), (.62, 1.162), (.33, 1.160)]))
    up = unary_union([up, c.P(('s', [(2.92, 1.268), (2.92, 1.335), (3.03, 1.335)]), ('r', [(.60, 1.325), (.615, 1.262)]))]).buffer(1e-4); dl = c.carve(up)
    def win(p, r=.02): return rounded(Polygon(p), r)
    g1 = win([(.70, 1.185), (.70, 1.315), (.86, 1.405), (1.0, 1.485), (1.12, 1.520), (1.46, 1.526), (1.415, 1.192)]); g2 = win([(1.665, 1.198), (1.70, 1.526), (2.12, 1.520), (2.255, 1.27), (1.98, 1.212)]); g3 = win([(2.36, 1.275), (2.225, 1.500), (2.32, 1.488), (2.62, 1.350), (2.66, 1.285)], .012)
    g0 = win([(.50, 1.178), (.655, 1.180), (.655, 1.285)], .008)
    gl = unary_union([g1, g2, g3, g0]); blk = dl.difference(gl.buffer(.0015))
    for q in ([(1.505, 1.10), (1.555, 1.60)], [(2.325, 1.2), (2.20, 1.6)]): blk = blk.difference(LineString(q).buffer(.002))
    c.put('marcos_ventanas', 'gloss_black', blk, off=-.001, depth=.010, tol=3.2, hmin=.006, hmax=.05)
    for nm, g, m in (('cristal_delantero', g1, 'glass'), ('cristal_delantero', g0, 'glass'), ('cristal_trasero', g2, 'glass'), ('cristal_custodia', g3, 'glass_dark')): c.put(nm, m, g.buffer(.007), off=-.006, edge=0, shrink=0, rim=False)
    # --- luneta y portón
    glass = c.P(('r', [(0, 1.255), (.52, 1.250), (.60, 1.262), (.505, 1.500), (.49, 1.515), (0, 1.530)])); glass = fix(Polygon(np.vstack([np.array(glass.exterior.coords), [[B.sB, 1.255]]])).buffer(0)); rg = c.P(('r', [(0, 1.255), (.56, 1.250), (.605, 1.262), (.52, 1.50), (.50, 1.512), (0, 1.525)]), ('P', [(B.sB, 1.525), (B.sB, 1.255)]))
    rz = c.carve(rg.buffer(.012)); c.put('luneta', 'gloss_black', rz.difference(rg.buffer(-.030)), depth=.010); c.put('luneta', 'glass_dark', rg.buffer(-.029), off=-.003, edge=0, shrink=0, rim=False)
    # --- plásticos inferiores
    u0 = B.sF
    lo = c.P(('f', [(0, .300), (.50, .300), (.62, .345), (.56, .455), (.44, .455), (0, .455)])); lo = c.carve(lo); inn = c.P(('f', [(0, .345), (.40, .345), (.47, .375), (.43, .430), (0, .430)]))
    c.put('defensa_delantera', 'paint', lo.difference(inn), off=.010, edge=.004, depth=.03); c.opening('defensa_delantera', lo.intersection(inn), depth=.06)
    for z in (.365, .395): c.raised('defensa_delantera', 'grille_black', box(u0 - .5, z, u0 + .5, z + .010).intersection(inn.buffer(-.002)), -.05, -.012, .002)
    ar1 = c.P(('s', c.arch(0, .478, .505, .34, 2.25))); ar2 = c.P(('s', c.arch(WB, .492, .520, .34, 2.25)))
    cl_side = c.P(('P', [(.38, .27), (.38, .43), (.52, .425), (.62, .43), (.86, .492), (1.50, .512), (1.82, .515), (2.02, .435), (2.30, .43), (2.30, .27)]))
    cl_fr = c.P(('P', [(-1.10, .27), (-1.10, .40), (-.86, .425), (-.62, .425), (-.38, .43), (-.30, .27)])); cl_rr = c.P(('s', [(2.9, .30), (3.0, .49), (3.20, .52), (3.30, .62)]), ('r', [(.62, .66), (0, .66)]), ('P', [(B.sB + .1, .66), (B.sB + .1, .25), (3.0, .25)]))
    clad = c.carve(unary_union([ar1, ar2, cl_side, cl_fr, cl_rr])); lines = unary_union([LineString([(1.50, .2), (1.515, .6)]).buffer(.002), LineString([(.505, .2), (.500, .6)]).buffer(.002)])
    c.put('molduras_inferiores', 'black_plastic', clad.difference(lines), off=.007, edge=.004, depth=.020)
    rib = rounded(Polygon([(.80, .425), (.88, .478), (1.485, .497), (1.485, .425)]), .008); rib2 = rounded(Polygon([(1.535, .425), (1.535, .497), (1.79, .500), (1.95, .435)]), .008); c.raised('molduras_inferiores', 'dark_plastic', unary_union([rib, rib2]), .006, .013, .003)
    for i in range(14): x = 1.05 + i * .062; c.raised('molduras_inferiores', 'black_plastic', Polygon([(x, .440), (x + .030, .440), (x + .052, .484), (x + .022, .484)]).intersection(unary_union([rib, rib2]).buffer(-.006)), .012, .0155, .001)
    # --- faros delanteros: firma LED superior + módulo vertical
    drl = c.P(('f', [(.42, .935), (.66, .938)]), ('s', [(-.60, .925), (-.50, .945), (-.40, .990), (-.27, 1.044), (-.30, 1.050), (-.45, 1.024), (-.60, .979)]), ('f', [(.60, .970), (.42, .969)])); drl = c.carve(drl)
    c.lamp('faro', drl, depth=.045, house='lamp_dark'); core = drl.buffer(-.010); lw = core.intersection(box(-3, 0, B.toP(B.side([(-.40, 1.0)]))[0, 0], 1.03)); c.raised('faro', 'led_white', lw.difference(drl.buffer(-.021)).buffer(-.0005), -.034, -.016, .002); c.raised('faro', 'lamp_chrome', drl.buffer(-.022), -.040, -.026, .002)
    mod = c.P(('f', [(.60, .915), (.70, .915)]), ('s', [(-.62, .905), (-.535, .905), (-.520, .860), (-.522, .690), (-.545, .630), (-.64, .615)]), ('f', [(.70, .612), (.62, .620)])); mod = c.carve(mod)
    c.lamp('faro', mod, depth=.085, house='lamp_dark', lens='lens_smoke'); b = mod.bounds; um = (b[0] + b[2]) / 2
    for z in (.855, .775, .695): c.projector('faro', (b[0] + .085, z), .029, off=-.040)
    for i in range(7): z = .665 + i * .034; c.raised('faro', 'led_white', box(b[2] - .062, z, b[2] - .012, z + .016).intersection(mod.buffer(-.008)), -.020, -.006, .002)
    c.raised('faro', 'chrome_dark', mod.buffer(-.006).difference(mod.buffer(-.012)), -.030, -.004, .0015)
    # --- parrilla Dynamic Shield
    gr = c.P(('f', [(0, .470), (.44, .470), (.54, .520), (.60, .615), (.60, .925), (.40, .930), (0, .930)])); gr = c.carve(gr); c.opening('parrilla', gr, depth=.075)
    GF = unary_union([gr, c.mirF(gr)]).buffer(1e-4); u0 = B.sF
    for i, z in enumerate(np.arange(.655, .925, .040)):
        c.raised('parrilla', 'grille_black', box(u0 - .7, z, u0 + .7, z + .017).intersection(gr.buffer(-.002)), -.050, -.010 - .002 * i, .003)
    for u in np.arange(.0, .62, .058): c.raised('parrilla', 'grille_black', Polygon([(u0 + u - .004, .655), (u0 + u + .004, .655), (u0 + u + .012, .925), (u0 + u + .004, .925)]).intersection(gr), -.052, -.024, .002)
    c.raised('parrilla', 'gloss_black', c.P(('f', [(0, .895), (.62, .895), (.62, .93), (0, .93)])).intersection(gr), -.05, -.002, .003)
    c.raised('parrilla', 'black_plastic', c.P(('f', [(0, .600), (.62, .610), (.62, .655), (0, .650)])).intersection(gr), -.05, -.004, .004)
    for z in (.500, .540, .575): c.raised('parrilla', 'grille_black', box(u0 - .5, z, u0 + .5, z + .012).intersection(gr.buffer(-.003)), -.060, -.030, .003)
    c.badge('emblema', (u0, .765), three_diamonds(.150), 'chrome', .012, base=-.006, bev=.002); c.raised('parrilla', 'gloss_black', Point(u0, .775).buffer(.088, 32), -.05, -.008, .003)
    c.plate('matricula_delantera', (u0, .545), txt='OUTLANDER SPORT', off=.012)
    # escudo inferior (color carrocería / plata) y toma
    # --- pilotos en T
    tl = c.P(('s', [(3.03, 1.165), (3.17, 1.165), (3.24, 1.150)]), ('r', [(.70, 1.140), (.42, 1.115), (.42, 1.065), (.66, 1.060), (.69, .885)]), ('s', [(3.245, .885), (3.185, .880), (3.185, 1.030), (3.14, 1.090)])); tl = c.carve(rounded(tl, .004))
    c.lamp('piloto', tl, depth=.05, house='lamp_dark', lens='lens_smoke'); ub = tl.bounds
    v1 = c.P(('s', [(3.215, 1.120), (3.26, 1.105)]), ('r', [(.665, 1.105), (.665, .905)]), ('s', [(3.258, .905), (3.212, .905)])).intersection(tl.buffer(-.008)); c.raised('piloto', 'tail_red', v1.buffer(-.009), -.040, -.018, .003); c.raised('piloto', 'led_red', v1.difference(v1.buffer(-.0075)), -.040, -.010, .002)
    c.raised('piloto', 'led_red', c.P(('r', [(.665, 1.105), (.44, 1.098), (.44, 1.082), (.665, 1.082)])).intersection(tl.buffer(-.006)), -.040, -.012, .003); c.raised('piloto', 'lamp_chrome', c.P(('s', [(3.10, 1.150), (3.20, 1.150), (3.20, 1.135), (3.12, 1.135)])).intersection(tl.buffer(-.006)), -.04, -.02, .002)
    # --- trasera inferior
    sk = c.P(('r', [(0, .40), (.52, .40), (.64, .44), (.70, .56), (.72, .63), (.62, .64), (.55, .52), (0, .52)])).intersection(c.full); c.raised('defensa_trasera', 'paint', sk, .004, .020, .005)
    c.raised('defensa_trasera', 'red_plastic', c.P(('r', [(.50, .575), (.62, .580), (.62, .610), (.50, .605)])), .004, .012, .002)
    pr = c.P(('r', [(0, .775), (.27, .775), (.30, .80), (.27, .965), (0, .965)])); pr = c.carve(pr); c.opening('porton', pr, depth=.022, mat='paint', floor='paint'); c.plate('matricula_trasera', (B.sB, .865), off=-.004, txt='OUTLANDER SPORT')
    c.raised('porton', 'gloss_black', c.P(('r', [(0, .985), (.30, .985), (.30, 1.005), (0, 1.005)])), .0, .010, .003); c.badge('emblema', (B.sB, 1.150), three_diamonds(.115), 'chrome', .008, bev=.0015)
    c.badge('emblema', (B.sB - .0, 1.055), text('MITSUBISHI', .030, spacing=.010), 'chrome', .003); c.badge('emblema', (B.sB - .42, .985), text('OUTLANDER SPORT', .018), 'chrome', .0025) if False else None
    # --- líneas de corte
    c.cut([('s', [(.62, 1.168), (.545, 1.140), (.475, 1.06), (.452, .95), (.455, .80), (.480, .60), (.500, .42), (.505, .30)], True)])
    c.cut([('s', [(1.553, 1.19), (1.535, 1.05), (1.515, .85), (1.508, .60), (1.512, .30)], True)])
    c.cut([('s', [(2.43, 1.27), (2.485, 1.17), (2.495, 1.05), (2.485, .93), (2.45, .80)], True)])
    c.cut([('s', [(-.39, 1.066), (-.37, 1.0), (-.335, .94), (-.345, .84), (-.345, .75)], True)], [('s', [(3.185, .88), (3.12, .885), (3.06, .86), (3.02, .79), (2.98, .74)], True)])
    c.cut([('r', [(.47, 1.50), (.44, 1.60)])]); c.cut([('s', [(1.03, 1.50), (1.055, 1.62)])])
    c.cut([('r', [(.665, 1.262), (.735, 1.17), (.74, 1.14)])], [('r', [(.665, .89), (.655, .72), (.60, .695), (0, .695)])])
    sF, sB = B.sF, B.sB
    c.finish_panels({'defensa_delantera': (-.62, .55), 'aleta_delantera': (.20, 1.0), 'puerta_delantera': (1.0, .90), 'puerta_trasera': (1.85, .90), 'costado_trasero': (2.75, 1.05), 'defensa_trasera': (3.30, .74), 'porton': (sB - .4, .74), 'montante': (.8, 1.475, 'gloss_black')}, tol=5.5)
    c.core(-.52, .60, .30, .93); c.core(3.0, .60, .36, 1.1)
    c.underlay([arches, dl, rg, gr, mod, drl, lo, tl, pr])
    # tapa de combustible (lado izquierdo)
    ring_ = Point(2.89, 1.065).buffer(.082, 40); c.sc.add('costado_trasero_L', 'black_plastic', panel(B, 'P', ring_.difference(ring_.buffer(-.0032)), off=.0006, edge=.0003, depth=.001).mirror())
    # --- detalles
    c.handle('puerta_delantera', 1.37, 1.045, ang=1); c.handle('puerta_trasera', 2.31, 1.075, ang=3); c.mirror(.745, 1.262, w=.20, h=.155, d=.15, y=.86, foot=(-.01, -.075))
    # alerón
    c.spoiler('aleron', 'paint', 2.70, 3.09, .555, drop=.055, th=.032, tipk=(.10, .03)); c.fin(2.58)
    # --- bajos, ruedas, interior
    c.floor(-.55, 3.0, .27, .72, [(0, .42), (WB, .43)]); c.chassis(WB, R, .775, .25, [(.6, -.10, .23), (1.6, -.12, .22), (2.3, .1, .25), (2.9, .45, .30), (3.24, .48, .33)])
    c.flap(-.395, .80, .235); c.flap(3.075, .80, .25)
    c.add_wheels(WB, R, .255, .225, 'swirl5', .785, face='wheel_machined')
    interior.build(c, [(1.42, .66, 'front'), (2.28, .70, 'bench')], .34, .62, 1.10, .66, roof_z=1.56)
    c.sc.add('interior', 'headliner', panel(B, 'T', RF.buffer(-.03), off=-.035, rim=False, edge=0, tol=12)); c.sc.add('interior', 'carpet', rbox((1.55, 0, .33), (2.2, 1.40, .03), .01)); c.sc.add('interior', 'interior_dark', rbox((2.88, 0, .72), (.5, 1.15, .03), .01))
    return c, dict(largo=4.39, ancho=1.81, alto=1.66, batalla=WB)
