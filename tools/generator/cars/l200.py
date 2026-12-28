"""Mitsubishi L200 2026 / 2027 y L200 GSR 2026 (Triton 6.ª gen., doble cabina)."""
from vehicle import *


def build(v):
    y27, y26, gsr = v == '2027', v == '2026', v == 'gsr'
    col_ = '#b30f1c' if y27 else '#3d4246' if y26 else '#c96a10'
    paint = dict(c='#a80a16', m=.25, r=.34) if y27 else dict(c='#3b3d3f', m=.7, r=.33) if y26 else dict(c='#c76208', m=.45, r=.33)
    c = Car('l200-gsr-2026' if gsr else f'l200-{v}', 'Mitsubishi L200 ' + ('GSR 2026' if gsr else v), col_, paint=paint)
    pc = persp(1.035, 1.79, .90); WB, R = 3.13, .384
    top = pc([(-.80, 1.00), (-.70, 1.075), (-.62, 1.140), (-.50, 1.198), (-.35, 1.235), (0, 1.272), (.30, 1.302), (.48, 1.316)])
    ws = pc([(.55, 1.335), (.75, 1.460), (.95, 1.583), (1.12, 1.678), (1.24, 1.722), (1.40, 1.744), (1.80, 1.756), (2.20, 1.756), (2.45, 1.748), (2.62, 1.728), (2.8, 1.70)])
    Hc = Curve1D(top + ws, .014)
    hx = Curve1D([(-1, .045), (.2, .05), (.52, .06), (.80, .13), (1.05, .135), (1.32, .06), (1.8, .045), (3, .05)], .05)
    fr = pc([(-.60, .36), (-.715, .46), (-.770, .53), (-.785, .67), (-.755, .715), (-.752, .85), (-.748, 1.0), (-.70, 1.09), (-.6, 1.2)])
    Fz = Curve1D([(z, x) for x, z in fr], .012)
    hw = Curve1D([(-1.0, .82), (-.5, .872), (0, .890), (.7, .888), (1.6, .892), (2.6, .892), (3.13, .892), (3.8, .888), (4.4, .872)], .10)
    belt = Curve1D([(-1, 1.10), (0, 1.22), (.6, 1.285), (1.5, 1.290), (2.1, 1.300), (2.5, 1.32), (4.4, 1.32)], .08)
    dA = .02 if not y27 else 0
    feats = [flare(0, .384, .50, .60, .024 + dA, .055, 2.9), flare(WB, .384, .52, .645, .024 + dA, .055, 2.9),
             crease([(.3, .62), (.6, .655), (1.2, .665), (2.1, .668), (2.6, .655)], .026, .095, .16, .30, 2.75, .55, r=.006),
             crease([(3.4, .66), (3.75, .70), (4.4, .79)], .020, .10, .16, 3.45, 4.8, .40, r=.006),
             crease([(-.2, 1.13), (.5, 1.155), (1.0, 1.175), (2.0, 1.190), (3.0, 1.205), (4.4, 1.215)], .020, .11, .30, .15, 5.5, .5, r=.006),
             dent(1.50, 1.125, .085, .036, .022), dent(2.39, 1.150, .085, .036, .022)]
    W = bodyside(hw, belt, feats, zm=.80, low=.050, zl=.42, sh=.030, tum=.40, tum2=.10, ledge=.008)
    swp = Curve1D([(.3, .20), (.6, .15), (.9, .14), (1.2, .22)], .03)
    Ht = lambda x, y: Hc(np.where(x > .4, x - .12 * y * y * (1 - sstep(x, 1.1, 1.5)), x)) - hx(x) * (y / .65) ** 2.0 * .60
    cabr = Curve1D(sorted((z, x) for x, z in pc([(2.60, .40), (2.70, 1.0), (2.715, 1.30), (2.675, 1.55), (2.645, 1.68), (2.60, 1.78)], .5)), .02)
    B = Body(W, lambda y, z: Fz(z) + swp(z) * (y / .85) ** 2.8, lambda y, z: cabr(z) - .02 * (y / .8) ** 2, Ht, lambda x, z: np.where(x < 1, .12, .045), lambda x: .05 + .025 * sstep(x, .5, 1.1), xa=-.34, ya=.52, xb=2.40, yb=.55, R=.4, top_slope=Hc.d); c.B = B
    hf = B.sp(('P', B.sF, 1.075), ('P', B.sF + .30, 1.074), ('f', .62, 1.076), ('s', -.60, 1.094), ('s', -.48, 1.116), ('s', -.36, 1.138), ('s', -.15, 1.142), ('s', .12, 1.152), ('s', .30, 1.205), ('s', .49, 1.300))
    ye = Curve1D([(.50, .770), (.80, .725), (1.15, .672), (1.5, .655), (2.2, .655), (2.6, .640)], .04)
    c.topside(hf, ye, (.555, 2.58), lambda y: .525 + .10 * y * y, lambda y: 1.24 + .09 * y * y, roof_mat='gloss_black' if gsr else 'paint', bow=.02)
    c.set_body(B, [hf, *c.roofline()], [('P', [(B.sF, .46)]), ('f', [(.40, .46), (.60, .44)]), ('s', [(-.60, .405), (-.46, .40), (0, .42), (2.40, .42), (2.58, .43)]), ('r', [(.6, .43), (0, .43)])])
    A1 = c.arch(0, .445 if y27 else .435, .518 if y27 else .505, .384, 2.9); A2 = c.arch(WB, .465 if y27 else .455, .565 if y27 else .55, .384, 2.9)
    a1 = c.P(('s', A1)); c.region = c.region.difference(a1); c.well(A1, z0=.41)
    for a, b in ((.18, .52), (-.44, .10)): c.wiper('limpiaparabrisas', (.52 + .1 * a * a, -a), (.80, -b), w=.60)
    # cristales
    win = lambda p, r=.03: rounded(Polygon(p), r)
    g1 = win([(.905, 1.285), (.865, 1.425), (1.0, 1.535), (1.16, 1.625), (1.30, 1.668), (1.45, 1.686), (1.638, 1.690), (1.605, 1.300)]); g2 = win([(1.785, 1.305), (1.778, 1.692), (2.40, 1.692), (2.395, 1.378), (2.25, 1.338), (2.05, 1.306)]); sail = win([(2.405, 1.386), (2.405, 1.692), (2.455, 1.690), (2.482, 1.66), (2.492, 1.45), (2.47, 1.408)], .012); tri = win([(.70, 1.292), (.888, 1.288), (.852, 1.41)], .008)
    gl = unary_union([g1, g2, sail, tri]); dl = c.carve(gl.buffer(.012)); c.put('marcos_ventanas', 'gloss_black' if gsr else 'black_plastic', dl.difference(unary_union([g1, g2]).buffer(-.004)), off=-.002, edge=.002, depth=.014)
    for nm, g in (('cristal_delantero', g1), ('cristal_trasero', g2)): c.put(nm, 'glass_dark' if y26 else 'glass', g.buffer(.004), off=-.008, edge=0, shrink=0, rim=False)
    if gsr: bp = c.carve(Polygon([(1.625, 1.295), (1.655, 1.700), (1.765, 1.700), (1.772, 1.295)])); c.put('marcos_ventanas', 'gloss_black', bp.difference(LineString([(1.68, 1.25), (1.712, 1.75)]).buffer(.002)))
    rg = rounded(c.P(('r', [(0, 1.335), (.56, 1.335), (.60, 1.36), (.555, 1.63), (.52, 1.655), (0, 1.665)]), ('P', [(B.sB, 1.5)])), .0); rz = c.carve(rg.buffer(.010)); c.put('luneta', 'gloss_black', rz.difference(rg.buffer(-.02)), depth=.01); c.put('luneta', 'glass_dark', rg.buffer(-.016), off=-.004, edge=0, shrink=0, rim=False)
    # --- frente
    u0 = B.sF
    drl = c.P(('f', [(.50, 1.030), (.66, 1.034)]), ('s', [(-.655, 1.045), (-.56, 1.074), (-.41, 1.098), (-.365, 1.128), (-.50, 1.107), (-.62, 1.084)]), ('f', [(.62, 1.066), (.50, 1.064)])); drl = c.carve(drl); c.lamp('faro', drl, depth=.045)
    c.raised('faro', 'led_white', drl.buffer(-.008).difference(drl.buffer(-.016)), -.034, -.012, .002); c.raised('faro', 'lamp_chrome', drl.buffer(-.018), -.04, -.026, .002)
    dr2 = c.P(('f', [(.56, .985), (.68, .986)]), ('s', [(-.655, .990), (-.60, 1.008), (-.525, 1.050), (-.60, 1.040), (-.67, 1.022)]), ('f', [(.68, 1.018), (.56, 1.016)])); dr2 = c.carve(dr2); c.lamp('faro', dr2, depth=.045); c.raised('faro', 'led_white', dr2.buffer(-.006).difference(dr2.buffer(-.013)), -.034, -.012, .002)
    mod = c.P(('f', [(.56, .885), (.70, .885)]), ('s', [(-.64, .892), (-.622, .905), (-.618, .985)]), ('f', [(.68, .980), (.56, .979)])); mod = c.carve(mod); c.lamp('faro', mod, depth=.085, lens='lens'); b = mod.bounds
    for i, k in enumerate((.065, .135)): c.projector('faro', (b[0] + k, .932), .030, off=-.045)
    c.raised('faro', 'led_white', box(b[2] - .055, .895, b[2] - .030, .978).intersection(mod.buffer(-.006)), -.03, -.006, .002); c.raised('faro', 'lamp_chrome', mod.buffer(-.006).difference(mod.buffer(-.011)), -.04, -.008, .001)
    gr = c.carve(c.P(('f', [(0, .660), (.50, .660), (.555, .720), (.555, 1.030), (0, 1.045)]))); c.opening('parrilla', gr, depth=.08); G = gr.buffer(-.002); gm = 'gloss_black' if gsr else 'grille_black' if y27 else 'chrome_dark'
    for z, h in ((.735, .040), (.815, .040), (.895, .040), (.975, .036)):
        c.raised('parrilla', gm, box(u0 - 1, z, u0 + 1, z + h).intersection(G), -.05, -.012, .006)
        c.raised('parrilla', 'chrome' if y26 else gm, box(u0 - 1, z + h - .010, u0 + 1, z + h).intersection(G), -.012, -.006, .002)
    for u in np.arange(.045, .6, .075): c.raised('parrilla', 'grille_black', Polygon([(u0 + u, .665), (u0 + u + .010, .665), (u0 + u + .010, 1.04), (u0 + u, 1.04)]).intersection(G), -.06, -.045, .002)
    c.raised('parrilla', 'gloss_black', Polygon([(u0 - .105, .80), (u0 + .105, .80), (u0 + .125, .905), (u0 + .085, 1.00), (u0 - .085, 1.00), (u0 - .125, .905)]), -.05, .002, .006); c.badge('emblema', (u0, .885), three_diamonds(.165), 'chrome', .012, base=.002, bev=.002)
    # bloque inferior / antiniebla
    fg = c.carve(rounded(c.P(('f', [(.60, .700), (.72, .700)]), ('s', [(-.64, .700), (-.578, .705), (-.575, .822), (-.64, .828)]), ('f', [(.72, .826), (.60, .826)])), .006)); c.opening('defensa_delantera', fg, depth=.045); b = fg.bounds
    for z in np.arange(.712, .82, .022): c.raised('defensa_delantera', 'black_plastic' if not y26 else 'chrome', box(b[0], z, b[2], z + .012).intersection(fg.buffer(-.003)), -.03, -.004, .002)
    li = c.carve(c.P(('f', [(0, .500), (.44, .500), (.52, .545), (.52, .615), (0, .615)]))); c.opening('defensa_delantera', li, depth=.07)
    for z in (.525, .555, .585): c.raised('defensa_delantera', 'grille_black', box(u0 - 1, z, u0 + 1, z + .012).intersection(li.buffer(-.003)), -.06, -.02, .003)
    skm = 'silver' if y26 else 'black_plastic' if gsr else 'dark_plastic'
    c.raised('defensa_delantera', skm, c.P(('f', [(0, .462), (.46, .462), (.60, .520), (.64, .600), (.575, .605), (.53, .535), (.45, .492), (0, .492)])), -.002, .012, .004); c.plate('matricula_delantera', (u0, .640), txt='L200', off=.014, w=.30, h=.10)
    if y26: c.raised('defensa_delantera', 'chrome', c.P(('f', [(.60, .840), (.72, .838)]), ('s', [(-.66, .838), (-.66, .868)]), ('f', [(.72, .872), (.60, .872)])), .0, .012, .004)
    # --- líneas de puerta
    dcab = [(.68, 1.300), (.615, 1.245), (.580, 1.12), (.575, .90), (.585, .62), (.605, .52), (.66, .498), (2.40, .498), (2.49, .525), (2.535, .66), (2.56, 1.0), (2.585, 1.25), (2.575, 1.50), (2.535, 1.700)]
    c.cut([('s', dcab, True)]); c.cut([('s', [(.44, .505), (.606, .505)])]); c.cut([('s', [(1.712, 1.74), (1.690, 1.45), (1.675, 1.25), (1.672, .498)], True)]); c.cut([('s', [(1.0, 1.612), (1.18, 1.698), (1.36, 1.722), (2.45, 1.722), (2.54, 1.70)], True)], [('s', [(1.0, 1.612), (.82, 1.478), (.68, 1.300)], True)])
    c.cut([('s', [(-.46, 1.11), (-.445, 1.04), (-.42, .95), (-.36, .80)], True)], [('s', [(.485, 1.35), (.56, 1.305), (.70, 1.295)], True)])
    sB = B.sB
    # aletines
    if not y27:
        o1 = fix(Polygon(c.arch(0, .515, .640, .384, 3.0, zlow=.384))); o2 = fix(Polygon(c.arch(WB, .53, .675, .384, 3.0, zlow=.384))); cl = lambda o, z: o.intersection(box(-5, z, 9, 3)); m = 'gloss_black' if gsr else 'paint'
        f1 = c.carve(c.P(('s', np.array(o1.intersection(box(-.62, .40, .60, 2)).exterior.coords)))); c.put('aletines', m, f1, off=.026, edge=.007, depth=.034)
        if y26:
            for x, z in ((-.34, .955), (-.03, 1.0), (.29, .965), (.45, .72)): c.raised('aletines', 'black_plastic', c.P(('s', np.array(Point(x, z).buffer(.014).exterior.coords))), .026, .031, .002)
    c.finish_panels({'defensa_delantera': (u0 + .3, .64), 'aleta_delantera': (.35, 1.05), 'puerta_delantera': (1.0, .9), 'puerta_trasera': (2.1, .9), 'cabina': (.75, 1.39), 'cabina_trasera': (sB - .1, 1.0)}, tol=5.5)
    c.underlay([a1, dl, rg, gr, mod, drl, dr2, fg, li] + ([bp] if gsr else [])); c.core(-.50, .60, .47, 1.03)
    hm = 'black_plastic' if y27 else 'chrome' if y26 else 'gloss_black'; c.handle('puerta_delantera', 1.50, 1.125, mat=hm); c.handle('puerta_trasera', 2.39, 1.150, mat=hm)
    c.mirror(.83, 1.385, w=.225, h=.200, d=.15, y=.885, mat=hm, foot=(-.02, -.075), shape=3.6, turn=not y27)
    p0 = B.liftT([[1.20, -.52]])[0]; c.sc.add('antena', 'black_plastic', tube(np.array([p0, p0 + [.155, 0, .125]]), [.005, .0025], 8)); c.sc.add('antena', 'black_plastic', ellipsoid(p0, (.02, .014, .010), 12, 8))
    # tapicería de techo cabina
    c.sc.add('interior', 'headliner', panel(B, 'T', c.roof_poly.buffer(-.03), off=-.035, rim=False, edge=0, tol=12))
    if gsr: c.rails(1.32, 2.50, lambda x: .60, h=.030, w=.034)

    # =============== CAJA ===============
    k0 = 2.725; tail = Curve1D([(.44, 4.20), (.70, 4.300), (.84, 4.325), (1.0, 4.350), (1.15, 4.345), (1.30, 4.300), (1.40, 4.27)], .015); ZR = 1.330
    bfx = Curve1D([(.44, 2.618), (.72, 2.660), (1.0, 2.705), (1.35, 2.725)], .02)
    B2 = Body(W, lambda y, z: bfx(z) + 0 * y, lambda y, z: tail(z) - .055 * (y / .9) ** 3.0, lambda x, y: ZR + 0 * x, lambda x, z: np.where(x < 3.2, .012, .075), lambda x: .020 + 0 * x, xa=2.92, ya=.70, xb=3.95, yb=.62, R=.3)
    p2 = lambda *s_: B2.polyP(*s_); cab_parts = c.B; ztop = ZR - .010
    c.cuts = []; c.set_body(B2, [('P', [(B2.sF, ztop), (B2.sB, ztop)])], [('P', [(B2.sF, .47)]), ('s', [(2.64, .45), (3.60, .465), (4.05, .525)]), ('r', [(.75, .56), (0, .56)])])
    a2 = c.P(('s', A2)); c.region = c.region.difference(a2); c.well(A2, z0=.46)
    if not y27:
        f2 = c.carve(c.P(('s', np.array(o2.intersection(box(2.640, .465, 3.75, 2)).exterior.coords)))); c.put('aletines', m, f2, off=.026, edge=.007, depth=.034)
        if y26:
            for x, z in ((2.76, .93), (3.14, 1.035), (3.44, 1.0), (3.60, .74)): c.raised('aletines', 'black_plastic', c.P(('s', np.array(Point(x, z).buffer(.014).exterior.coords))), .026, .031, .002)
    tl = c.carve(rounded(c.P(('s', [(4.120, 1.245), (4.20, 1.250)]), ('r', [(.80, 1.250), (.715, 1.245), (.715, .850)]), ('s', [(4.20, .846), (4.065, .846), (4.125, .925)])), .004)); c.lamp('piloto', tl, depth=.05, house='lamp_dark', lens='lens_smoke' if y27 else 'lens_red')
    core = tl.buffer(-.012); b = core.bounds; c.raised('piloto', 'tail_red', core, -.04, -.022, .003); c.raised('piloto', 'led_red', core.intersection(unary_union([box(b[0], 1.10, b[2], 1.118), box(b[0], .985, b[2], 1.003), box(b[0], .89, b[2], .905)])).buffer(-.002), -.03, -.012, .002); c.raised('piloto', 'led_red', core.difference(core.buffer(-.010)), -.03, -.012, .002)
    c.raised('piloto', 'lamp_chrome', core.intersection(box(b[0], 1.205, b[2], 1.232)), -.03, -.014, .002)
    s2 = B2.sB; hr = c.carve(c.P(('r', [(0, 1.135), (.135, 1.135), (.155, 1.165), (.140, 1.235), (0, 1.235)]))); c.opening('porton', hr, depth=.03, mat='black_plastic', floor='black_plastic'); c.raised('porton', 'chrome' if y26 else 'black_plastic', c.P(('r', [(0, 1.180), (.125, 1.180), (.120, 1.225), (0, 1.225)])).intersection(hr), -.03, .004, .005)
    c.badge('porton', (s2, 1.025), text('MITSUBISHI', .058, spacing=.022), 'paint', .004, bev=.0015); c.badge('emblema', (s2, 1.275), three_diamonds(.055), 'chrome', .004); c.badge('emblema', (s2 + .47, .90), text('L200', .050), 'chrome', .004); 
    if gsr: c.badge('emblema', (s2 - .50, .90), text('GSR', .045), 'chrome', .004)
    c.cut([('r', [(.700, 1.34), (.700, .845)])], [('r', [(.700, .845), (.690, .800), (0, .800)])], [('s', [(4.0, .846), (4.3, .846)])], [('r', [(.705, .85), (.705, .55)])]); c.cut([('P', [(2.93, .44), (2.93, .5)])])
    c.finish_panels({'costado_caja': (3.6, 1.1), 'porton': (s2 - .3, .95), 'defensa_trasera': (s2 - .3, .70)}, tol=5.5); c.underlay([a2, tl, hr])
    ff = Polygon(rrect(.325, .175, .022)); c.sc.add('costado_caja_L', 'black_plastic', panel(B2, 'P', translate(ff.difference(ff.buffer(-.0032)), 2.93, 1.135), off=.0006, edge=.0003, depth=.001).mirror())
    # interior de la caja y remates
    xi0, xi1, yi = 2.80, 4.245, .735; rail = lambda a, b_: None
    q = B2.liftP([(x, 1.22) for x in np.linspace(2.75, 4.0, 20)]); T1 = Polygon([(k0 + .01, -.86), (4.235, -.86), (4.235, .86), (k0 + .01, .86)]).difference(Polygon([(xi0, -yi), (4.5, -yi), (4.5, yi), (xi0, yi)])); c.sc.add('caja', 'black_plastic', prism(T1, ZR - .025, ZR + .006, .006))
    c.sc.add('caja', 'black_plastic', prism(Polygon([(4.255, -.70), (4.325, -.70), (4.325, .70), (4.255, .70)]), ZR - .03, ZR + .008, .006))
    liner = 'dark_plastic'; c.sc.add('caja', liner, rbox(((xi0 + xi1) / 2, 0, .845), (xi1 - xi0 + .05, 2 * yi + .06, .03), .008)); c.sc.add('caja', liner, rbox((xi0 - .012, 0, 1.08), (.03, 2 * yi, .48), .008)); c.sc.add('caja', liner, rbox((xi1 + .018, 0, 1.08), (.03, 2 * yi - .05, .46), .008))
    for sg in (1, -1): c.sc.add('caja', liner, rbox(((xi0 + xi1) / 2, sg * (yi + .008), 1.085), (xi1 - xi0, .025, .48), .008)); c.sc.add('caja', liner, prism(Polygon([(x, z) for x, z in c.arch(WB, .43, .27, .85, 2.6, zlow=.85)]), 0, .20, .01).xf(np.array([[1, 0, 0], [0, 0, -sg], [0, 1, 0.]]) if sg > 0 else np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0.]]), (0, sg * yi, 0)))
    for y in np.linspace(-.6, .6, 9): c.sc.add('caja', liner, rbox(((xi0 + xi1) / 2, y, .863), (xi1 - xi0 - .06, .05, .012), .004))
    if gsr:   # cubierta rígida + barra deportiva
        for i in range(17): x = 2.80 + i * .0855; c.sc.add('cubierta_caja', 'black_plastic', rbox((x + .04, 0, ZR + .028), (.083, 1.50, .022), .005))
        T2 = Polygon([(k0 + .01, -.845), (4.25, -.845), (4.25, .845), (k0 + .01, .845)]).difference(Polygon([(2.78, -.74), (4.26, -.74), (4.26, .74), (2.78, .74)])); c.sc.add('cubierta_caja', 'gloss_black', prism(T2, ZR + .004, ZR + .052, .010)); c.sc.add('cubierta_caja', 'black_plastic', rbox((4.262, 0, ZR + .026), (.03, 1.68, .044), .01))
        out = Polygon([(2.735, 1.375), (2.735, 1.690), (2.87, 1.682), (2.965, 1.625), (3.20, 1.375)]); hole = rounded(Polygon([(2.80, 1.625), (2.925, 1.612), (3.065, 1.485), (2.835, 1.470)]), .008)
        for sg in (1, -1):
            for g, mt, a, b_ in ((rounded(out, .01).difference(hole), 'gloss_black', 0, .055), (Polygon([(2.84, 1.462), (3.075, 1.476), (3.13, 1.42), (2.85, 1.40)]), 'silver', .05, .060)):
                pm = prism(g, a, b_, .006); v_ = pm.v; y = .70 - (v_[:, 1] - 1.375) * .30 + v_[:, 2]; m2 = facet(np.column_stack([v_[:, 0], y, v_[:, 1]]), pm.f[:, ::-1]); m2 = orient(m2); c.sc.add('barra_deportiva', mt, m2 if sg > 0 else m2.mirror())
        c.sc.add('barra_deportiva', 'gloss_black', rbox((2.80, 0, 1.655), (.12, 1.24, .06), .015))
    if y26:   # arco deportivo tubular
        t = .036
        for sg in (1, -1):
            c.sc.add('barra_deportiva', 'gloss_black', tube(spath([(3.52, sg * .775, ZR), (3.40, sg * .735, 1.50), (3.30, sg * .715, 1.545), (2.96, sg * .635, 1.700), (2.84, sg * .60, 1.745), (2.80, sg * .52, 1.755), (2.80, sg * .30, 1.755), (2.80, 0, 1.755)], 44), t, 16)); c.sc.add('barra_deportiva', 'gloss_black', tube(np.array([(2.785, sg * .775, ZR), (2.785, sg * .69, 1.50), (2.80, sg * .59, 1.735)]), t, 16)); c.sc.add('barra_deportiva', 'gloss_black', tube(np.array([(2.79, sg * .755, 1.40), (3.44, sg * .755, 1.40)]), .022, 12))
            pl = Polygon([(2.80, 1.42), (2.82, 1.715), (2.95, 1.665), (3.36, 1.495), (3.41, 1.42)]); pm = prism(pl, 0, .012, .003); v_ = pm.v; m2 = orient(facet(np.column_stack([v_[:, 0], .755 - (v_[:, 1] - 1.375) * .42 + v_[:, 2], v_[:, 1]]), pm.f)); c.sc.add('barra_deportiva', 'dark_plastic', m2 if sg > 0 else m2.mirror())
            for x in (2.79, 3.50): c.sc.add('barra_deportiva', 'black_plastic', rbox((x, sg * .775, ZR + .012), (.13, .085, .02), .006))
    # defensa trasera escalón
    B3 = Body(lambda x, z: .905 + 0 * x, lambda y, z: 3.6 + 0 * y, lambda y, z: 4.475 - .11 * np.clip((.62 - z) / .12, 0, 1) ** 2 * .4 - .085 * (y / .9) ** 3, lambda x, y: .775 + 0 * x, lambda x, z: .07 + 0 * x, lambda x: .018 + 0 * x, xa=3.8, ya=.6, xb=4.10, yb=.62, R=.3); sv = c.B; c.B = B3
    bm = 'chrome' if y26 else 'gloss_black' if gsr else 'dark_plastic'; g = B3.polyP(('s', [(4.055, .515), (4.205, .765)]), ('P', [(B3.sB, .765), (B3.sB, .53)]), ('r', [(.6, .53)])); c.put('defensa_trasera', bm, g.difference(B3.polyP(('r', [(0, .60), (.27, .60), (.27, .78), (0, .78)]))), edge=.006, depth=.04)
    tp = Polygon([(4.21, -.84), (4.44, -.80), (4.455, 0), (4.44, .80), (4.21, .84)]); c.sc.add('defensa_trasera', 'black_plastic', prism(tp, .70, .772, .01)); c.sc.add('defensa_trasera', 'under', rbox((4.25, 0, .62), (.30, 1.60, .12), .02)); c.plate('matricula_trasera', (B3.sB, .675), off=-.02, txt='L200', w=.30, h=.13)
    for sg in (1, -1): c.sc.add('defensa_trasera', 'red_plastic', rbox((4.452 - .04, sg * .62, .575), (.03, .11, .03), .005))
    c.B = sv
    # estribos, faldillas, chasis
    P = np.array([(.52, .80), (.60, .925), (.75, .945), (2.36, .945), (2.52, .925), (2.60, .80)])
    c.sc.both('estribos', 'dark_plastic', prism(rounded(Polygon(np.vstack([P, [(2.60, .74), (.52, .74)]])), .02), .375, .435, .014))
    if not y27: c.sc.both('estribos', 'silver', prism(Polygon([(.74, .930), (.76, .952), (2.35, .952), (2.37, .930)]), .374, .402, .006))
    for i in range(24): x = .78 + i * .068; c.sc.both('estribos', 'black_plastic', rbox((x, .875, .437), (.045, .10, .010), .003))
    c.flap(-.475, .87, .33, h=.20); c.flap(3.585, .87, .35, h=.24)
    c.floor(-.50, 2.60, .40, .74, [(0, .47)], t=.05); 
    for sg in (1, -1): c.sc.add('bajos', 'under', rbox((1.9, sg * .40, .47), (4.1, .09, .12), .02)); c.sc.add('bajos', 'metal_dark', rbox((3.13, sg * .56, .405), (1.15, .07, .03), .008))
    c.chassis(WB, R, .79, .35, [(.7, .25, .36), (1.8, .28, .36), (2.6, .28, .44), (3.3, .45, .56), (4.05, .55, .46)]); c.sc.add('bajos', 'metal_dark', ellipsoid(np.array([3.13, .0, .40]), (.15, .17, .15), 20, 12, 2.4))
    if gsr: c.badge('emblema', (.36, 1.105), text('GSR', .028), 'chrome', .003, both=True)
    c.add_wheels(WB, R, .222 if y27 else .252, .255, 'y6' if y27 else 'm12', .795, tread='at', face='wheel_silver' if y27 else 'wheel_silver' if y26 else 'wheel_black', lugs=6, dish=.018, cap='wheel_silver' if y27 else 'wheel_dark')
    interior.build(c, [(1.52, .82, 'front'), (2.28, .84, 'bench')], .56, .78, 1.24, .72, roof_z=1.70); c.sc.add('interior', 'carpet', rbox((1.55, 0, .47), (2.05, 1.46, .03), .01)); c.sc.add('interior', 'interior_dark', rbox((2.60, 0, .95), (.04, 1.45, .75), .01))
    return c, dict(largo=5.36 if gsr else 5.32, ancho=1.93 if gsr else 1.865, alto=1.815 if gsr else 1.795, batalla=WB)
