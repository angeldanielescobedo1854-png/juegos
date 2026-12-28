"""Mitsubishi Xpander 2026 y Xpander Cross 2026."""
from vehicle import *


def build(v):
    X = v == 'cross'; pcol = dict(c='#454748', m=.65, r=.30) if X else dict(c='#424446', m=.65, r=.30)
    c = Car('xpander-cross-2026' if X else 'xpander-2026', 'Mitsubishi Xpander ' + ('Cross 2026' if X else '2026'), pcol['c'], paint=pcol)
    pc = persp(1.060, 1.39, .86); WB, R = 2.775, .335
    top = pc([(-.82, .86), (-.735, .885), (-.69, .935), (-.62, .992), (-.52, 1.050), (-.32, 1.112), (0, 1.156), (.22, 1.196)])
    ws = pc([(.29, 1.225), (.45, 1.295), (.65, 1.390), (.85, 1.482), (1.02, 1.555), (1.20, 1.612), (1.40, 1.648), (1.65, 1.664), (2.1, 1.666), (2.6, 1.655), (3.0, 1.632), (3.2, 1.612)])
    Hc = Curve1D(top + ws, .014); hx = Curve1D([(-1, .045), (0, .05), (.25, .06), (.55, .115), (.9, .12), (1.25, .06), (1.8, .045), (3.3, .055)], .05)
    fr = pc([(x + .014, z) for x, z in [(-.72, .29), (-.765, .345), (-.785, .42), (-.785, .60), (-.770, .665), (-.735, .72), (-.728, .85), (-.70, .92), (-.62, .99)]]); Fz = Curve1D([(z, x) for x, z in fr], .012)
    rr = pc([(x - .016 * (z < 1.1), z) for x, z in [(3.30, .34), (3.50, .42), (3.555, .48), (3.562, .62), (3.545, .70), (3.548, .79), (3.500, .855), (3.498, .95), (3.505, 1.03), (3.488, 1.10), (3.478, 1.17), (3.43, 1.225), (3.32, 1.350), (3.21, 1.475), (3.13, 1.56)]]); Rz = Curve1D([(z, x) for x, z in rr], .013)
    w = .012 if X else 0
    hw = Curve1D([(-1.0, .775), (-.5, .830), (0, .850), (.7, .846), (1.6, .852), (2.7, .853), (3.2, .832), (3.7, .775)], .10)
    belt = Curve1D([(-1, .98), (0, 1.05), (.6, 1.08), (1.5, 1.14), (2.3, 1.20), (2.8, 1.23), (3.6, 1.235)], .08)
    feats = [flare(0, .335, .44, .59, .024 + w, .070), flare(WB, .335, .45, .61, .030 + w, .080),
             undercut([(.60, .835), (.72, .888), (.86, .935), (1.2, .982), (1.5, 1.008), (2.3, 1.092), (2.8, 1.120), (3.5, 1.128)], .022, .016, .13, .58, 3.55, .2),
             crease([(.5, .842), (.66, .852), (1.5, .892), (2.4, .918)], .013, .03, .20, .55, 2.45, .2, r=.004),
             crease([(.5, .488), (1.0, .492), (1.6, .512), (1.95, .545), (2.25, .592)], .020, .09, .10, .45, 2.30, .3, r=.005),
             crease([(3.0, .965), (3.25, .985), (3.6, 1.045)], .012, .03, .14, 3.02, 3.8, .15, r=.004), crease([(3.15, .735), (3.35, .785), (3.7, .860)], .018, .05, .08, 3.12, 3.9, .12, r=.004),
             dent(1.37, 1.012, .085, .034, .016), dent(2.45, 1.108, .085, .034, .016)]
    W = bodyside(hw, belt, feats, zm=.70, low=.045, zl=.31, sh=.020, tum=.33, tum2=.11, ledge=.008); swp = Curve1D([(.2, .16), (.5, .13), (.9, .16), (1.1, .22)], .03)
    B = Body(W, lambda y, z: Fz(z) + swp(z) * (y / .80) ** 2.6, lambda y, z: Rz(z) - .10 * (y / .80) ** 2.4,
             lambda x, y: Hc(np.where(x > .1, x - .14 * y * y * (1 - sstep(x, .8, 1.3)), x)) - hx(x) * (y / .58) ** 2.0 * .55,
             lambda x, z: np.where(x < 1, .11, .085 + .03 * sstep(z, 1.15, 1.4)), lambda x: .05 + .03 * sstep(x, .3, 1.0), xa=-.32, ya=.48, xb=2.74, yb=.48, top_slope=Hc.d); c.B = B
    sF, sB = B.sF, B.sB
    hf = B.sp(('P', sF, .925), ('P', sF + .30, .928), ('f', .58, .934), ('s', -.58, .965), ('s', -.44, 1.008), ('s', -.30, 1.040), ('s', -.17, 1.062), ('s', -.04, 1.082), ('s', .06, 1.120), ('s', .17, 1.170), ('s', .24, 1.198))
    ye = Curve1D([(.25, .715), (.55, .665), (.95, .600), (1.35, .570), (2.4, .565), (3.1, .530)], .04)
    c.topside(hf, ye, (.285, 3.06), lambda y: .255 + .12 * y * y, lambda y: 1.02 + .10 * y * y, roof_mat='paint', bow=.05)
    c.set_body(B, [hf, *c.roofline()], [('f', [(0, .315), (.50, .315)]), ('s', [(-.56, .305), (-.38, .285), (0, .285), (2.6, .285), (3.12, .300)]), ('r', [(.58, .395), (0, .415)])])
    if X: A1, A2 = c.arch(0, .388, .455, .335, 2.4), c.arch(WB, .398, .455, .335, 2.4)
    else: A1, A2 = c.arch(0, .372, .432, .335, 2.1), c.arch(WB, .378, .430, .335, 2.1)
    a1, a2 = c.P(('s', A1)), c.P(('s', A2)); arches = unary_union([a1, a2]); c.region = c.region.difference(arches); c.well(A1, z0=.275); c.well(A2, z0=.275)
    for a, b in ((.16, -.48), (-.40, -.15)): c.wiper('limpiaparabrisas', (.245 + .12 * a * a, a), (.56, b), w=.60)
    win = lambda p, r=.02: rounded(Polygon(p), r)
    # --- ventanas
    up = c.P(('s', [(.33, 1.146), (.50, 1.222), (.70, 1.318), (.90, 1.415), (1.06, 1.485), (1.22, 1.548), (1.42, 1.578), (2.0, 1.584), (2.7, 1.566), (3.04, 1.545), (3.10, 1.500), (3.045, 1.432), (2.93, 1.372), (2.82, 1.312), (2.70, 1.272), (2.52, 1.248), (2.0, 1.202), (1.5, 1.160), (.80, 1.100), (.62, 1.086), (.26, 1.080), (.25, 1.102)])); dl = c.carve(up)
    ch = c.carve(c.P(('s', [(.76, 1.080), (1.5, 1.142), (2.0, 1.184), (2.52, 1.230), (2.71, 1.254), (2.835, 1.295), (2.94, 1.357), (3.055, 1.424), (3.045, 1.434), (2.93, 1.374), (2.82, 1.314), (2.70, 1.274), (2.52, 1.250), (2.0, 1.204), (1.5, 1.162), (.76, 1.098)])))
    g0 = win([(.36, 1.105), (.475, 1.105), (.475, 1.185), (.46, 1.182)], .008); g1 = win([(.775, 1.122), (.765, 1.235), (.90, 1.335), (1.08, 1.425), (1.25, 1.490), (1.455, 1.505), (1.448, 1.180)]); g2 = win([(1.622, 1.194), (1.655, 1.508), (2.335, 1.504), (2.385, 1.39), (2.425, 1.262)]); g3 = win([(2.560, 1.275), (2.485, 1.498), (2.80, 1.490), (3.02, 1.462), (2.90, 1.380), (2.80, 1.325), (2.69, 1.292)], .012)
    gl = unary_union([g0, g1, g2, g3]); blk = dl.difference(gl.buffer(.0015))
    for q in ([(1.508, 1.10), (1.560, 1.60)], [(2.505, 1.2), (2.395, 1.6)], [(.505, 1.05), (.515, 1.24)]): blk = blk.difference(LineString(q).buffer(.002))
    c.put('marcos_ventanas', 'gloss_black', blk, off=-.001, depth=.010, tol=3.2, hmin=.006, hmax=.05); c.put('moldura_ventanas', 'chrome' if X else 'gloss_black', ch, off=.003, edge=.002, depth=.010)
    if X: c.raised('moldura_ventanas', 'chrome', c.P(('s', [(.34, 1.083), (.56, 1.080), (.56, 1.094), (.35, 1.096)])), 0, .003, .002)
    for nm, g, m in (('cristal_delantero', g0, 'glass'), ('cristal_delantero', g1, 'glass'), ('cristal_trasero', g2, 'glass'), ('cristal_custodia', g3, 'glass_dark')): c.put(nm, m, g.buffer(.007), off=-.006, edge=0, shrink=0, rim=False)
    rg = c.P(('r', [(0, 1.205), (.50, 1.205), (.555, 1.225), (.520, 1.475), (.50, 1.490), (0, 1.505)]), ('P', [(sB, 1.40)])); rz = c.carve(rg.buffer(.012)); c.put('luneta', 'gloss_black', rz.difference(rg.buffer(-.030)), depth=.010); c.put('luneta', 'glass_dark', rg.buffer(-.026), off=-.004, edge=0, shrink=0, rim=False)
    c.wiper('limpialuneta', (c.B.sB - .02, 1.235), (c.B.sB - .33, 1.275), w=.34, front=False)
    # --- plásticos
    li = c.carve(c.P(('f', [(0, .405), (.44, .405), (.52, .440), (.50, .548), (.44, .565), (0, .565)]))); c.opening('defensa_delantera', li, depth=.07)
    for z in (.430, .465, .500, .535): c.raised('defensa_delantera', 'grille_black', box(sF - 1, z, sF + 1, z + .012).intersection(li.buffer(-.003)), -.06, -.022, .003)
    if X:
        ar = unary_union([c.P(('s', c.arch(0, .438, .528, .335, 2.6))), c.P(('s', c.arch(WB, .450, .530, .335, 2.6)))])
        clad = c.carve(unary_union([ar, c.P(('f', [(0, .28), (.60, .28)]), ('s', [(-.58, .26), (-.38, .26), (-.38, .400), (-.60, .400)]), ('f', [(.62, .395), (0, .395)])), c.P(('s', [(.38, .26), (.38, .375), (.42, .50), (2.33, .50), (2.40, .375), (2.40, .26)])), c.P(('s', [(3.02, .26), (3.02, .60), (3.24, .598), (3.44, .635), (3.52, .72)]), ('r', [(.68, .715), (.60, .640), (0, .635)]), ('P', [(sB, .26)]))]))
        vent = c.carve(rounded(c.P(('f', [(.56, .425), (.70, .425)]), ('s', [(-.70, .425), (-.590, .435), (-.560, .545)]), ('s', [(-.70, .556)]), ('f', [(.70, .556), (.58, .550)])), .006)); c.opening('defensa_delantera', vent, depth=.05)
        b = vent.bounds; c.raised('faro', 'lamp_chrome', rounded(box(b[0] + .07, .475, b[2] - .09, .535), .015), -.05, -.022, .004); c.projector('faro', ((b[0] + b[2]) / 2 - .01, .505), .024, off=-.012); c.raised('defensa_delantera', 'silver', box(b[0] + .03, .440, b[2] - .03, .456), -.05, .003, .003)
        c.raised('molduras_laterales', 'silver', c.P(('s', [(.505, .478), (.60, .395), (.72, .382), (2.285, .400), (2.315, .488), (1.5, .478)])), .004, .022, .006); c.raised('defensa_delantera', 'silver', c.P(('f', [(0, .320), (.44, .320), (.53, .400), (.485, .400), (.41, .365), (0, .365)])), .004, .018, .005)
        c.raised('defensa_trasera', 'silver', c.P(('r', [(0, .425), (.46, .425), (.54, .475), (.50, .505), (.42, .478), (0, .478)])), .004, .018, .005)
    else:
        vent = Polygon(); clad = c.carve(unary_union([c.P(('f', [(0, .28), (.46, .28), (.50, .345), (0, .350)])), c.P(('r', [(0, .36), (.46, .36), (.50, .505), (0, .505)]))])); c.raised('defensa_delantera', 'gloss_black', c.P(('f', [(.54, .36), (.70, .375)]), ('s', [(-.70, .375), (-.665, .39), (-.70, .50)]), ('f', [(.70, .505), (.62, .47)])), 0, .003, .003)
        c.raised('defensa_trasera', 'black_plastic', c.P(('r', [(.70, .505), (.735, .50)]), ('s', [(3.545, .49), (3.525, .49), (3.525, .625), (3.548, .632)]), ('r', [(.735, .632), (.70, .625)])), -.003, .004, .003)
        c.cut([('s', [(.44, .40), (.53, .365), (.70, .355), (2.2, .378), (2.30, .395), (2.36, .43)], True)])
    c.put('molduras_inferiores', 'black_plastic', clad, off=.006 if X else .004, edge=.004, depth=.018)
    # --- faros
    dr = c.carve(c.P(('f', [(.34, .884), (.60, .896)]), ('s', [(-.64, .918), (-.48, .955), (-.33, 1.000), (-.195, 1.036), (-.15, 1.054), (-.26, 1.040), (-.42, 1.008), (-.58, .960)]), ('f', [(.58, .930), (.34, .912)]))); c.lamp('faro', dr, depth=.04, house='lamp_chrome'); c.raised('faro', 'led_white', dr.buffer(-.006).intersection(dr.buffer(-.001).difference(translate(dr, 0, .012))), -.034, -.010, .002)
    for q in (.42, .50, .58): c.raised('faro', 'lens', box(B.sF + q, .895, B.sF + q + .05, .925).intersection(dr.buffer(-.004)), -.035, -.012, .003)
    hl = c.carve(rounded(c.P(('f', [(.52, .860), (.66, .866)]), ('s', [(-.66, .868), (-.455, .872), (-.500, .790), (-.515, .665), (-.66, .665)]), ('f', [(.66, .665), (.575, .668), (.565, .785), (.52, .800)])), .006)); c.lamp('faro', hl, depth=.075, house='lamp_dark'); b = hl.bounds; H = hl.buffer(-.004); xm = b[0] + (b[2] - b[0]) * .56
    c.raised('faro', 'lamp_chrome', H.intersection(box(b[0], .795, b[2], .862)), -.07, -.028, .004); c.raised('faro', 'led_white', H.intersection(box(b[0], .783, b[2], .794)), -.06, -.014, .003); c.raised('faro', 'led_white', H.intersection(box(xm - .015, .675, xm + .013, .785)), -.06, -.014, .003)
    for d in (-.15, -.07, .02, .10): c.projector('faro', (xm + d - .02, .828), .023, off=-.02)
    c.raised('faro', 'lamp_chrome', H.intersection(box(b[0], .675, xm - .035, .775)), -.07, -.045, .004); c.raised('faro', 'lamp_chrome', H.intersection(box(xm + .035, .690, b[2], .770)), -.07, -.045, .004)
    # --- parrilla y escudo
    gr = c.carve(c.P(('f', [(0, .610), (.46, .610), (.535, .665), (.535, .790), (.49, .868), (0, .868)]))); c.opening('parrilla', gr, depth=.07); G = gr.buffer(-.002)
    for z in np.arange(.632, .86, .038): c.raised('parrilla', 'grille_black', box(sF - 1, z, sF + 1, z + .015).intersection(G), -.05, -.010, .004)
    for u in np.arange(-.48, .5, .08): c.raised('parrilla', 'grille_black', box(sF + u, .60, sF + u + .012, .87).intersection(G), -.055, -.024, .002)
    if X: c.raised('parrilla', 'dark_plastic', box(sF - 1, .720, sF + 1, .758).intersection(G), -.05, .002, .006)
    c.raised('parrilla', 'gloss_black', rounded(Polygon(rrect(.20, .150, .03) + [sF, .795]), .01).intersection(gr), -.05, .001, .005); c.badge('emblema', (sF, .775), three_diamonds(.135), 'silver', .012, base=.001, bev=.002)
    if X: sh = c.P(('f', [(.540, .790), (.558, .665), (.70, .655)]), ('s', [(-.66, .655), (-.525, .660), (-.530, .632), (-.66, .626)]), ('f', [(.70, .624), (.535, .624), (.44, .585), (0, .585), (0, .606), (.43, .606), (.520, .660), (.525, .790)]))
    else: sh = c.P(('f', [(.505, .872), (.556, .800), (.556, .600), (.72, .590)]), ('s', [(-.68, .586), (-.470, .590), (-.500, .552), (-.68, .542)]), ('f', [(.72, .542), (.50, .548), (.42, .580), (0, .580), (0, .606), (.43, .606), (.515, .660), (.520, .790), (.480, .870)]))
    c.raised('parrilla', 'chrome', sh, -.006, .012, .004); c.plate('matricula_delantera', (sF, .500), txt='XPANDER', off=.012, h=.12)
    # --- pilotos
    tl = c.carve(rounded(c.P(('s', [(3.225, 1.135), (3.325, 1.245)]), ('r', [(.690, 1.300), (.640, 1.405), (.600, 1.440), (.575, 1.425), (.600, 1.250), (.560, 1.190), (.33, 1.175), (.33, 1.135), (.66, 1.112)]), ('s', [(3.46, 1.110), (3.34, 1.118)])), .003)); c.lamp('piloto', tl, depth=.045, house='lamp_dark', lens='lens_red'); T_ = tl.buffer(-.006)
    c.raised('piloto', 'led_red', T_.difference(translate(T_, .016, 0)).intersection(box(sB - 2, 1.18, sB, 1.45)), -.035, -.008, .002); c.raised('piloto', 'led_red', T_.intersection(box(sB - .75, 1.146, sB, 1.160)), -.035, -.008, .002); c.raised('piloto', 'tail_red', T_.intersection(box(sB - .72, 1.115, sB - .56, 1.140)), -.035, -.014, .002)
    # --- trasera
    c.badge('emblema', (sB, 1.160), three_diamonds(.080), 'chrome', .006); pr = c.carve(c.P(('r', [(0, .860), (.29, .860), (.32, .89), (.30, 1.040), (0, 1.040)]))); c.opening('porton', pr, depth=.020, mat='paint', floor='paint'); c.plate('matricula_trasera', (sB, .950), off=-.012, txt='XPANDER')
    c.raised('porton', 'gloss_black' if not X else 'chrome', c.P(('r', [(0, 1.052), (.36, 1.052), (.36, 1.074), (0, 1.074)])), 0, .012, .004); c.badge('emblema', (sB - .43, 1.000), text('XPANDER', .028), 'chrome', .004)
    if X: c.badge('emblema', (sB - .43, .955), text('CROSS', .024), 'chrome', .004)
    c.raised('defensa_trasera', 'red_plastic', c.P(('r', [(.58, .585), (.70, .590), (.70, .615), (.58, .610)])), .006, .012, .002)
    # --- cortes
    c.cut([('s', [(.515, 1.085), (.478, 1.03), (.462, .90), (.462, .70), (.490, .48), (.520, .36), (.525, .29)], True)], [('s', [(1.505, 1.155), (1.502, .90), (1.500, .29)], True)], [('s', [(2.540, 1.24), (2.560, 1.14), (2.535, 1.03), (2.48, .93), *([(2.42, .80), (2.41, .68)] if X else [(2.435, .82), (2.46, .74), (2.52, .655)])], True)])
    c.cut([('s', [(-.36, 1.0), (-.385, .93), (-.44, .872)], True)], [('s', [(-.49, .80), (-.43, .74), (-.35, .665), (-.25, .60)], True)], [('s', [(.90, 1.41), (.93, 1.56)])], [('r', [(.46, 1.48), (.43, 1.60)])], [('r', [(.54, 1.215), (.60, 1.16)])], [('r', [(.625, 1.13), (.640, .93), (.63, .835), (.58, .800), (0, .800)])], [('s', [(3.42, 1.118), (3.42, .90), (3.36, .80), (3.18, .71), (3.04, .635)], True)])
    lab = {'defensa_delantera': (-.60, .60), 'aleta_delantera': (.10, .97), 'puerta_delantera': (1.0, .75), 'puerta_trasera': (1.95, .75), 'costado_trasero': tuple(c.B.toP(c.B.side([[2.95, 1.20]]))[0]), 'defensa_trasera': (sB - .3, .72), 'porton': (sB - .5, .90), 'montante': (.75, 1.40)}
    c.finish_panels(lab, tol=5.5); c.underlay([arches, dl, rg, gr, li, dr, hl, tl, pr] + ([vent] if X else [])); c.core(-.50, .56, .33, .88); c.core(3.10, .56, .42, 1.05)
    hm = 'chrome' if X else 'gloss_black'; c.handle('puerta_delantera', 1.37, 1.012, ang=4, mat=hm); c.handle('puerta_trasera', 2.45, 1.108, ang=4, mat=hm)
    c.mirror(.640, 1.180, w=.195, h=.140, d=.15, y=.845, mat=hm, foot=(-.01, -.085)); c.badge('emblema', (.27, 1.015), text('XPANDER', .001), 'chrome', .001) if False else None
    c.spoiler('aleron', 'paint', 2.98, 3.30, .555, drop=.028, th=.036, tipk=(.10, .03)); c.fin(2.80, L=.16)
    if X: c.rails(1.22, 2.92, lambda x: ye(x) - .020, h=.040, w=.030, mat='black_plastic'); c.rails(1.50, 2.70, lambda x: ye(x) - .020, h=.046, w=.026, mat='silver')
    c.floor(-.50, 3.05, .262, .70, [(0, .40), (WB, .40)]); c.chassis(WB, R, .75, .25, [(.6, -.10, .24), (1.6, -.12, .24), (2.3, .1, .27), (3.0, .45, .30), (3.30, .48, .335)]); c.flap(-.375, .79, .24, h=.06); c.flap(3.155, .79, .26, h=.08)
    c.add_wheels(WB, R, .240 if X else .222, .205, 'tri5' if X else 'turb5', .765 if X else .755, face='wheel_machined' if X else 'wheel_dark_face')
    interior.build(c, [(1.28, .66, 'front'), (2.12, .70, 'bench'), (2.86, .72, 'bench')], .44, .46, 1.06, .63, roof_z=1.62)
    c.sc.add('interior', 'headliner', panel(B, 'T', c.roof_poly.buffer(-.03), off=-.035, rim=False, edge=0, tol=12)); c.sc.add('interior', 'carpet', rbox((1.55, 0, .33), (2.4, 1.32, .03), .01))
    return c, dict(largo=4.595, ancho=1.79 if X else 1.75, alto=1.80 if X else 1.75, batalla=WB)
