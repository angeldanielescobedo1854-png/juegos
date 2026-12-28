"""Mitsubishi Mirage G4 2026 (sedán)."""
from vehicle import *


def build(v):
    c = Car('mirage-g4-2026', 'Mitsubishi Mirage G4 2026', '#c4070f', paint=dict(c='#c4070f', m=.30, r=.34))
    pc = persp(1.072, 1.32, .75); WB, R = 2.55, .292
    top = pc([(-.68, .62), (-.612, .640), (-.585, .700), (-.545, .765), (-.49, .820), (-.40, .878), (-.28, .925), (-.10, .974), (.10, 1.012), (.28, 1.052)])
    rf = pc([(.34, 1.078), (.50, 1.168), (.70, 1.280), (.88, 1.360), (1.05, 1.405), (1.25, 1.428), (1.55, 1.438), (1.85, 1.430), (2.08, 1.408), (2.28, 1.362), (2.50, 1.280), (2.70, 1.192), (2.83, 1.137), (2.95, 1.104), (3.08, 1.082), (3.25, 1.064)])
    Hc = Curve1D(top + rf, .014); hx = Curve1D([(-1, .06), (0, .055), (.30, .06), (.58, .11), (.85, .115), (1.10, .055), (2.0, .045), (2.35, .07), (2.7, .08), (2.95, .05), (3.4, .05)], .05)
    fr = pc([(-.55, .20), (-.600, .255), (-.622, .310), (-.602, .345), (-.598, .40), (-.612, .50), (-.618, .585), (-.606, .625), (-.594, .665), (-.57, .72)]); Fz = Curve1D([(z, x) for x, z in fr], .010)
    rr = pc([(3.16, .30), (3.29, .365), (3.338, .405), (3.342, .50), (3.340, .625), (3.325, .690), (3.268, .755), (3.245, .80), (3.228, .90), (3.200, .98), (3.196, 1.03), (3.205, 1.09)]); Rz = Curve1D([(z, x) for x, z in rr], .012)
    hw = Curve1D([(-1.0, .73), (-.45, .795), (0, .812), (.7, .815), (1.6, .822), (2.55, .820), (3.0, .795), (3.5, .73)], .10)
    belt = Curve1D([(-1, .86), (0, .93), (.6, .955), (1.4, 1.015), (2.2, 1.055), (2.6, 1.060), (3.6, 1.050)], .08)
    feats = [flare(0, .292, .375, .405, .022, .055), flare(WB, .292, .375, .405, .026, .060),
             undercut([(.0, .735), (.25, .752), (.9, .815), (1.4, .868), (2.0, .932), (2.45, .962), (3.1, .972)], .013, .010, .16, .12, 3.05, .25),
             crease([(.3, .650), (.5, .690), (1.0, .730), (2.0, .772), (2.3, .770)], .012, .03, .14, .36, 2.28, .15, r=.004),
             crease([(.6, .395), (.82, .410), (1.5, .465), (2.13, .522), (2.3, .535)], .016, .07, .10, .60, 2.25, .2, r=.004),
             crease([(2.8, .575), (2.9, .592), (3.2, .625), (3.5, .640)], .012, .03, .08, 2.82, 3.6, .1, r=.004), dent(1.285, .782, .085, .036, .018), dent(2.255, .860, .085, .036, .018)]
    W = bodyside(hw, belt, feats, zm=.60, low=.045, zl=.27, sh=.018, tum=.40, tum2=.12, ledge=.008); swp = Curve1D([(.2, .15), (.45, .16), (.65, .20), (.9, .28)], .03)
    B = Body(W, lambda y, z: Fz(z) + swp(z) * (np.abs(y) / .77) ** 2.5, lambda y, z: Rz(z) - .11 * (np.abs(y) / .77) ** 2.4,
             lambda x, y: Hc(np.where(x > .1, x - .15 * y * y * (1 - sstep(x, .8, 1.25)) + .10 * y * y * sstep(x, 1.9, 2.4), x)) - hx(x) * (y / .55) ** 2.0 * .55,
             lambda x, z: np.where(x < 1, .10, .075), lambda x: .05 + .025 * sstep(x, .3, 1.0) - .040 * sstep(x, 2.5, 2.95), xa=-.24, ya=.46, xb=2.66, yb=.50, top_slope=Hc.d); c.B = B
    sF, sB = B.sF, B.sB
    hf = B.sp(('P', sF, .742), ('P', sF + .28, .748), ('f', .54, .790), ('s', -.42, .862), ('s', -.30, .888), ('s', -.17, .896), ('s', -.02, .912), ('s', .09, .955), ('s', .17, 1.000), ('s', .24, 1.030))
    ye = Curve1D([(.31, .690), (.55, .630), (.85, .570), (1.2, .540), (1.8, .538), (2.15, .550), (2.5, .600), (2.8, .660), (3.12, .665)], .05)
    c.topside(hf, ye, (.315, 3.135), lambda y: .300 + .13 * y * y, lambda y: .890 + .11 * y * y, roof=False, bow=.05)
    c.set_body(B, [hf, *c.roofline()], [('f', [(0, .262), (.50, .262)]), ('s', [(-.46, .255), (-.32, .238), (0, .245), (2.5, .245), (2.86, .265)]), ('r', [(.52, .335), (0, .350)])])
    # techo, luneta y tapa del maletero (dominio en planta)
    sy = lambda g: unary_union([g, scale(g, 1, -1, origin=(0, 0))]).buffer(1e-5).buffer(-1e-5); Y = np.linspace(0, .95, 24)
    bx0, bx1 = lambda y: 2.265 - .10 * y * y, lambda y: 2.845 - .16 * y * y; rp = c.roof_poly
    BL = sy(Polygon([(bx0(y), y) for y in Y] + [(bx1(y), y) for y in Y[::-1]])).intersection(rp.buffer(-.030)); BL = rounded(BL, .03)
    dk = sy(Polygon([(bx1(y) + .030, y) for y in Y] + [(9, .95), (9, 0)])).intersection(rp); rest = rp.difference(dk).difference(BL)
    c.put('techo', 'paint', rest.buffer(-.003), dom='T', depth=.012, tol=5, hmax=.045); c.put('luneta', 'gloss_black', BL.buffer(-.003).difference(BL.buffer(-.035)), dom='T', off=-.003, depth=.010); c.put('luneta', 'glass', BL.buffer(-.031), dom='T', off=-.005, edge=0, shrink=0, rim=False)
    dk2 = dk.buffer(-.003); c.put('maletero', 'paint', dk2, dom='T', depth=.012, tol=4)
    A1, A2 = c.arch(0, .332, .345, .292, 2.1), c.arch(WB, .332, .342, .292, 2.1); a1, a2 = c.P(('s', A1)), c.P(('s', A2)); arches = unary_union([a1, a2]); c.region = c.region.difference(arches); c.well(A1, z0=.235); c.well(A2, z0=.235)
    for a, b in ((.14, -.46), (-.38, -.14)): c.wiper('limpiaparabrisas', (.292 + .13 * a * a, a), (.55, b), w=.56)
    win = lambda p, r=.02: rounded(Polygon(p), r)
    up = c.P(('s', [(.40, 1.000), (.50, 1.062), (.70, 1.185), (.88, 1.278), (1.05, 1.342), (1.22, 1.370), (1.6, 1.378), (1.85, 1.370), (2.05, 1.348), (2.22, 1.306), (2.36, 1.240), (2.425, 1.182), (2.385, 1.122), (2.29, 1.082), (2.0, 1.058), (1.4, 1.014), (.80, .958), (.60, .940), (.31, .925), (.30, .940)])); dl = c.carve(up)
    g0 = win([(.44, .955), (.555, .960), (.555, 1.060), (.545, 1.058)], .008); g1 = win([(.625, .975), (.625, 1.095), (.80, 1.205), (.98, 1.285), (1.18, 1.332), (1.420, 1.340), (1.395, 1.036)]); g2 = win([(1.555, 1.048), (1.585, 1.342), (1.85, 1.335), (2.03, 1.312), (2.120, 1.284), (2.118, 1.090)]); g3 = win([(2.180, 1.096), (2.180, 1.262), (2.30, 1.215), (2.365, 1.175), (2.325, 1.130), (2.265, 1.103)], .012)
    gl = unary_union([g0, g1, g2, g3]); blk = dl.difference(gl.buffer(.0015))
    for q in ([(1.482, 1.0), (1.508, 1.40)], [(.592, .92), (.590, 1.13)]): blk = blk.difference(LineString(q).buffer(.002))
    c.put('marcos_ventanas', 'gloss_black', blk, off=-.001, depth=.010, tol=3.2, hmin=.006, hmax=.05)
    for nm, g, m in (('cristal_delantero', g0, 'glass'), ('cristal_delantero', g1, 'glass'), ('cristal_trasero', g2, 'glass'), ('cristal_custodia', g3, 'glass_dark')): c.put(nm, m, g.buffer(.007), off=-.006, edge=0, shrink=0, rim=False)
    # --- frontal
    hl = c.carve(rounded(c.P(('f', [(.47, .668), (.60, .655)]), ('s', [(-.50, .690), (-.38, .728), (-.25, .806), (-.175, .872), (-.19, .884), (-.31, .876), (-.44, .848)]), ('f', [(.56, .778), (.49, .726)])), .003)); c.lamp('faro', hl, depth=.075, house='lamp_dark'); b = hl.bounds; H = hl.buffer(-.004); xm = b[0] + (b[2] - b[0]) * .45
    c.raised('faro', 'lamp_chrome', H.difference(H.buffer(-.014)), -.05, -.008, .004); c.projector('faro', (b[0] + .175, .735), .036, off=-.02); c.raised('faro', 'lamp_chrome', H.buffer(-.02).intersection(box(b[0] + .235, .60, xm + .12, .9)), -.07, -.040, .006)
    c.raised('faro', 'amber', H.buffer(-.018).intersection(c.P(('s', [(-.43, .70), (-.37, .86), (-.15, .90), (-.15, .70)]))), -.06, -.020, .005); c.raised('faro', 'led_white', H.intersection(translate(H, 0, -.012)).difference(translate(H, 0, -.018)).intersection(box(b[0], .6, xm + .1, .9)), -.05, -.012, .002)
    gr = c.carve(c.P(('f', [(0, .640), (.42, .640), (.455, .672), (.475, .722), (0, .728)]))); c.opening('parrilla', gr, depth=.06); G = gr.buffer(-.002)
    for z in (.655, .682, .709): c.raised('parrilla', 'gloss_black', box(sF - 1, z, sF + 1, z + .010).intersection(G), -.05, -.012, .003)
    lo = c.carve(rounded(c.P(('f', [(0, .378), (.36, .378), (.47, .425), (.445, .560), (.40, .592), (0, .592)])), .004)); c.opening('parrilla', lo, depth=.075); G2 = lo.buffer(-.002)
    for z in np.arange(.395, .59, .033): c.raised('parrilla', 'grille_black', box(sF - 1, z, sF + 1, z + .013).intersection(G2), -.055, -.014, .003)
    for u in np.arange(-.44, .46, .08): c.raised('parrilla', 'grille_black', box(sF + u, .37, sF + u + .010, .60).intersection(G2), -.055, -.028, .002)
    c.badge('emblema', (sF, .665), three_diamonds(.125), 'silver', .012, base=.000, bev=.002)
    c.raised('parrilla', 'chrome', c.P(('f', [(.10, .632), (.43, .630), (.505, .560), (.505, .430), (.60, .362), (.60, .340), (.47, .400), (.482, .545), (.420, .612), (.10, .614)])), -.004, .012, .004)
    vt = c.carve(rounded(c.P(('f', [(.575, .560), (.70, .556)]), ('s', [(-.515, .545), (-.495, .470), (-.505, .392), (-.54, .372)]), ('f', [(.66, .374), (.58, .430)])), .004)); c.opening('defensa_delantera', vt, depth=.045); b = vt.bounds; c.projector('faro', ((b[0] + b[2]) / 2, .490), .028, off=-.012); c.raised('defensa_delantera', 'chrome', c.P(('f', [(.60, .338), (.70, .336)]), ('s', [(-.53, .338), (-.49, .352), (-.50, .368), (-.53, .360)]), ('f', [(.70, .358), (.60, .360)])), -.002, .008, .003)
    c.raised('defensa_delantera', 'paint', c.P(('f', [(0, .268), (.60, .270)]), ('s', [(-.50, .278), (-.44, .300), (-.50, .318)]), ('f', [(.62, .318), (0, .312)])), -.004, .020, .008); c.plate('matricula_delantera', (sF, .455), txt='MIRAGE G4', off=.014, h=.115)
    # --- trasera
    tl = c.carve(rounded(c.P(('s', [(3.02, .938), (3.10, .986)]), ('r', [(.66, .992), (.455, .985), (.435, .900), (.50, .845), (.68, .782)]), ('s', [(3.20, .792), (3.12, .862)])), .004)); c.lamp('piloto', tl, depth=.05, house='lamp_dark', lens='lens_red'); T_ = tl.buffer(-.006); b = tl.bounds
    c.raised('piloto', 'lamp_chrome', T_.difference(T_.buffer(-.016)), -.04, -.016, .003); c.raised('piloto', 'tail_red', T_.buffer(-.022).intersection(box(b[0], .865, b[2], 1.0)), -.045, -.020, .004); c.raised('piloto', 'led_red', T_.buffer(-.022).intersection(box(b[0], .905, b[2], .918)), -.03, -.012, .002); c.raised('piloto', 'lamp_chrome', T_.buffer(-.022).intersection(box(b[0], .78, b[2], .858)), -.045, -.024, .004)
    pr = c.carve(c.P(('r', [(0, .790), (.29, .790), (.32, .815), (.30, .950), (0, .950)]))); c.opening('maletero', pr, depth=.018, mat='paint', floor='paint'); c.plate('matricula_trasera', (sB, .872), off=-.010, txt='MIRAGE G4')
    c.raised('maletero', 'chrome', c.P(('r', [(0, .957), (.34, .957), (.34, .978), (0, .978)])), 0, .012, .004); c.badge('emblema', (sB, 1.018), three_diamonds(.070), 'chrome', .006); c.badge('emblema', (sB - .395, .800), text('MIRAGE G4', .022), 'chrome', .003)
    c.raised('defensa_trasera', 'black_plastic', c.P(('r', [(0, .335), (.48, .328), (.54, .395), (.50, .430), (0, .435)])), -.002, .006, .004); c.raised('defensa_trasera', 'red_plastic', c.P(('r', [(.56, .520), (.68, .524), (.68, .546), (.56, .542)])), 0, .006, .002)
    # --- cortes
    c.cut([('s', [(.405, .930), (.388, .82), (.385, .68), (.402, .50), (.430, .33), (.435, .24)], True)], [('s', [(1.480, 1.02), (1.462, .80), (1.452, .55), (1.448, .24)], True)], [('s', [(2.425, 1.180), (2.440, 1.05), (2.425, .92), (2.365, .75), (2.31, .64), (2.31, .50)], True)])
    c.cut([('s', [(-.185, .87), (-.178, .91)])])
    c.cut([('s', [(-.32, .77), (-.255, .69), (-.22, .56)], True)], [('s', [(.80, 1.23), (.83, 1.42)])], [('r', [(.62, 1.10), (.63, .98)])], [('r', [(.56, .82), (.555, .775), (.53, .752), (0, .748)])], [('s', [(3.185, .80), (3.10, .69), (2.94, .60), (2.82, .54)], True)])
    lab = {'defensa_delantera': (-.50, .62), 'aleta_delantera': (.05, .80), 'puerta_delantera': (1.0, .60), 'puerta_trasera': (1.95, .60), 'costado_trasero': tuple(B.toP(B.side([[2.90, .90]]))[0]), 'defensa_trasera': (sB - .3, .60), 'maletero': (sB - .2, 1.03)}
    c.finish_panels(lab, tol=5); c.underlay([arches, dl, gr, lo, hl, vt, tl, pr]); c.core(-.38, .50, .27, .68); c.core(2.95, .56, .32, .98)
    c.sc.add('estructura', 'under', rbox((2.62, 0, .98), (.56, 1.10, .02), .006))
    ff = Polygon(rrect(.185, .145, .022)); c.sc.add('costado_trasero_L', 'black_plastic', panel(B, 'P', translate(ff.difference(ff.buffer(-.003)), *B.toP(B.side([[2.60, .862]]))[0]), off=.0006, edge=.0003, depth=.001).mirror())
    c.handle('puerta_delantera', 1.285, .790, w=.19, ang=3); c.handle('puerta_trasera', 2.255, .868, w=.19, ang=3)
    c.mirror(.590, 1.035, w=.175, h=.115, d=.14, y=.815, mat='paint', foot=(-.02, -.075))
    # alerón del maletero y antena
    yy = np.linspace(-.60, .60, 31); S = []
    for y in yy:
        k = abs(y) / .60; x1 = 3.262 - .075 * k ** 2.4; z0 = B.liftT([[x1 - .16, y]])[0, 2]; z1 = B.liftT([[x1 - .07, y]])[0, 2]; h = .030 * (1 - k ** 5)
        S.append(np.array([(x1 - .16, y, z0 - .004), (x1 - .11, y, (z0 + z1) / 2 + h * .30), (x1 - .05, y, z1 + h * .75), (x1, y, z1 + h), (x1 + .004, y, z1 + h - .008), (x1 - .012, y, z1 + h - .022), (x1 - .05, y, z1 - .022), (x1 - .13, y, z0 - .022)]))
    c.sc.add('aleron', 'paint', loft(np.array(S), angle=30)); o = B.liftT([[2.10, 0]])[0]; c.sc.add('antena', 'black_plastic', ellipsoid((o[0], 0, o[2] + .004), (.030, .018, .014))); q = np.linspace(0, 1, 8)[:, None]; c.sc.add('antena', 'black_plastic', tube(o + np.array([0, 0, .008]) + q * np.array([.155, 0, .105]), .0035, 8))
    c.floor(-.38, 2.85, .225, .68, [(0, .345), (WB, .345)]); c.chassis(WB, R, .72, .215, [(.5, -.10, .205), (1.5, -.12, .205), (2.2, .1, .23), (2.8, .42, .26), (3.10, .44, .30)]); c.flap(-.335, .74, .20, h=.05)
    c.add_wheels(WB, R, .205, .178, 'multi8', .735, face='wheel_silver')
    interior.build(c, [(1.12, .52, 'front'), (1.98, .55, 'bench')], .33, .42, .92, .60, roof_z=1.40)
    c.sc.add('interior', 'headliner', panel(B, 'T', rest.buffer(-.03).intersection(box(0, -1, 2.3, 1)), off=-.032, rim=False, edge=0, tol=12)); c.sc.add('interior', 'carpet', rbox((1.2, 0, .27), (1.9, 1.28, .03), .01))
    return c, dict(largo=4.305, ancho=1.67, alto=1.505, batalla=WB)
