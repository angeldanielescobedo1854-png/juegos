"""Mitsubishi Outlander 2026 / 2027 y Outlander PHEV 2026 (4.ª gen.)."""
from vehicle import *


def build(v):
    y26, y27, ph = v == '2026', v == '2027', v == 'phev'
    paint = dict(c='#8393b4', m=.6, r=.32) if y26 else dict(c='#2b2c2f', m=.7, r=.30) if y27 else dict(c='#bb0a1c', m=.45, r=.32)
    c = Car('outlander-phev-2026' if ph else f'outlander-{v}', 'Mitsubishi Outlander ' + ('PHEV 2026' if ph else v), paint['c'], paint=paint)
    pc = persp(1.068, 1.39, .90); WB, R = 2.706, .369
    top = pc([(-.84, .88), (-.735, .905), (-.69, .957), (-.62, 1.022), (-.55, 1.072), (-.45, 1.103), (-.20, 1.134), (.10, 1.160), (.40, 1.182)])
    ws = pc([(.46, 1.208), (.63, 1.305), (.83, 1.418), (1.03, 1.528), (1.14, 1.578), (1.28, 1.612), (1.60, 1.632), (2.0, 1.630), (2.4, 1.627), (2.75, 1.613), (3.0, 1.592), (3.2, 1.565)])
    Hc = Curve1D(top + ws, .014)
    hx = Curve1D([(-1, .045), (.1, .05), (.40, .06), (.70, .125), (1.0, .13), (1.25, .06), (1.8, .045), (3.3, .055)], .05)
    fr = pc([(x + .028, z) for x, z in [(-.755, .30), (-.800, .345), (-.815, .42), (-.808, .60), (-.795, .66), (-.788, .86), (-.74, .93), (-.66, 1.0)]])
    Fz = Curve1D([(z, x) for x, z in fr], .012)
    rr = pc([(x - .032 * (z < 1.12), z) for x, z in [(3.40, .32), (3.56, .39), (3.600, .44), (3.605, .50), (3.592, .54), (3.595, .66), (3.585, .71), (3.540, .755), (3.552, .85), (3.552, .95), (3.540, 1.02), (3.548, 1.08), (3.530, 1.15), (3.515, 1.205), (3.42, 1.285), (3.30, 1.380), (3.17, 1.485), (3.08, 1.555)]])
    Rz = Curve1D([(z, x) for x, z in rr], .013)
    hw = Curve1D([(-1.0, .835), (-.5, .888), (0, .904), (.7, .898), (1.6, .902), (2.7, .905), (3.2, .885), (3.7, .835)], .10)
    belt = Curve1D([(-1, 1.02), (0, 1.12), (.6, 1.155), (1.5, 1.175), (2.3, 1.195), (2.8, 1.215), (3.6, 1.215)], .08)
    feats = [flare(0, .369, .47, .52, .024, .075), flare(WB, .369, .48, .53, .028, .085),
             crease([(.4, .60), (.62, .60), (.90, .552), (1.6, .556), (2.2, .568), (2.4, .572)], .024, .11, .13, .40, 2.40, .45, r=.005),
             undercut([(.40, .935), (.60, 1.000), (.80, 1.034), (1.2, 1.060), (2.0, 1.096), (2.6, 1.118), (3.2, 1.116), (3.7, 1.05)], .017, .014, .16, .35, 3.55, .3),
             dent(1.42, 1.075, .085, .034, .018), dent(2.45, 1.110, .085, .034, .018)]
    W = bodyside(hw, belt, feats, zm=.76, low=.050, zl=.33, sh=.022, tum=.38, tum2=.10, ledge=.010)
    swp = Curve1D([(.2, .15), (.5, .13), (.9, .15), (1.1, .22)], .03)
    B = Body(W, lambda y, z: Fz(z) + swp(z) * (y / .85) ** 2.6, lambda y, z: Rz(z) - .11 * (y / .85) ** 2.4,
             lambda x, y: Hc(np.where(x > .25, x - .13 * y * y * (1 - sstep(x, 1.0, 1.4)), x)) - hx(x) * (y / .62) ** 2.0 * .55,
             lambda x, z: np.where(x < 1, .12, .10 + .04 * sstep(z, 1.15, 1.4)), lambda x: .055 + .03 * sstep(x, .4, 1.1), xa=-.34, ya=.52, xb=2.76, yb=.52, top_slope=Hc.d); c.B = B
    hf = B.sp(('P', B.sF, .945), ('P', B.sF + .30, .948), ('f', .62, .958), ('s', -.62, .990), ('s', -.48, 1.040), ('s', -.34, 1.068), ('s', -.20, 1.080), ('s', -.03, 1.088), ('s', .10, 1.098), ('s', .20, 1.135), ('s', .40, 1.178))
    ye = Curve1D([(.42, .765), (.75, .700), (1.10, .640), (1.5, .618), (2.4, .614), (3.1, .575)], .04)
    c.topside(hf, ye, (.475, 3.06), lambda y: .445 + .11 * y * y, lambda y: 1.17 + .10 * y * y, roof_mat='gloss_black' if y27 else 'paint', bow=.05)
    c.set_body(B, [hf, *c.roofline()], [('f', [(0, .325), (.55, .325)]), ('s', [(-.60, .315), (-.40, .30), (0, .30), (2.6, .30), (3.15, .315)]), ('r', [(.60, .375), (0, .385)])])
    A1 = c.arch(0, .415, .455, .369, 2.2); A2 = c.arch(WB, .425, .460, .369, 2.2); a1, a2 = c.P(('s', A1)), c.P(('s', A2)); arches = unary_union([a1, a2]); c.region = c.region.difference(arches); c.well(A1, z0=.29); c.well(A2, z0=.29)
    for a, b in ((.16, -.50), (-.42, -.16)): c.wiper('limpiaparabrisas', (.435 + .11 * a * a, a), (.72, b), w=.62)
    win = lambda p, r=.02: rounded(Polygon(p), r)
    # --- marco negro y cristales
    up = c.P(('s', [(.49, 1.198), (.64, 1.282), (.84, 1.392), (1.02, 1.490), (1.13, 1.548), (1.26, 1.562), (2.0, 1.566), (2.7, 1.564), (3.06, 1.560), (3.10, 1.508), (2.815, 1.508), (2.810, 1.300), (2.58, 1.222), (2.0, 1.207), (1.5, 1.190), (.80, 1.172), (.43, 1.168)])); dl = c.carve(up)
    ch = c.carve(c.P(('s', [(.78, 1.152), (1.5, 1.172), (2.0, 1.188), (2.58, 1.203), (2.84, 1.278), (2.873, 1.305), (2.872, 1.42), (2.850, 1.510), (2.812, 1.512), (2.812, 1.300), (2.58, 1.225), (2.0, 1.209), (1.5, 1.192), (.78, 1.173)])))
    g1 = win([(.835, 1.190), (.815, 1.262), (1.0, 1.388), (1.14, 1.490), (1.27, 1.535), (1.575, 1.540), (1.515, 1.206)]); g2 = win([(1.722, 1.212), (1.765, 1.540), (2.392, 1.540), (2.455, 1.36), (2.485, 1.232), (2.0, 1.222)]); g3 = win([(2.490, 1.540), (2.755, 1.538), (2.792, 1.50), (2.795, 1.312), (2.585, 1.240)], .012); g0 = win([(.56, 1.184), (.735, 1.184), (.735, 1.285)], .008)
    gl = unary_union([g1, g2, g3, g0]); blk = dl.difference(gl.buffer(.0015))
    for q in ([(1.645, 1.10), (1.690, 1.60)], [(2.545, 1.2), (2.435, 1.6)]): blk = blk.difference(LineString(q).buffer(.002))
    c.put('marcos_ventanas', 'gloss_black', blk, off=-.001, depth=.010, tol=3.2, hmin=.006, hmax=.05); c.put('moldura_cromada', 'gloss_black' if False else 'chrome', ch, off=.003, edge=.002, depth=.010)
    for nm, g, m in (('cristal_delantero', g1, 'glass'), ('cristal_delantero', g0, 'glass'), ('cristal_trasero', g2, 'glass_dark'), ('cristal_custodia', g3, 'glass_dark')): c.put(nm, m, g.buffer(.007), off=-.006, edge=0, shrink=0, rim=False)
    rg = c.P(('r', [(0, 1.235), (.60, 1.232), (.665, 1.245), (.565, 1.475), (.54, 1.488), (0, 1.500)]), ('P', [(B.sB, 1.40)])); rz = c.carve(rg.buffer(.012)); c.put('luneta', 'gloss_black', rz.difference(rg.buffer(-.030)), depth=.010); c.put('luneta', 'glass_dark', rg.buffer(-.026), off=-.004, edge=0, shrink=0, rim=False)
    c.wiper('limpialuneta', (c.B.sB - .02, 1.262), (c.B.sB - .33, 1.3), w=.34, front=False)
    # --- plásticos
    u0, sB = B.sF, B.sB
    ar = unary_union([c.P(('s', c.arch(0, .462, .503, .369, 2.2))), c.P(('s', c.arch(WB, .472, .508, .369, 2.2)))])
    # escudo inferior delantero
    li = c.carve(c.P(('f', [(0, .425), (.50, .425), (.58, .47), (.56, .575), (.50, .600), (0, .600)]))); c.opening('defensa_delantera', li, depth=.07)
    for z in (.450, .490, .530, .565): c.raised('defensa_delantera', 'grille_black', box(u0 - 1, z, u0 + 1, z + .014).intersection(li.buffer(-.003)), -.06, -.022, .003)
    low = c.P(('f', [(0, .30), (.62, .30)]), ('s', [(-.60, .28), (-.40, .28), (-.40, .388), (-.66, .392)]), ('f', [(.66, .398), (0, .400)])); side = c.P(('s', [(.40, .27), (.40, .382), (2.35, .382), (2.35, .27)])); rl = c.P(('s', [(3.0, .27), (3.10, .415), (3.45, .450)]), ('r', [(.72, .505), (0, .505)]), ('P', [(sB, .27)]))
    if ph: clad = c.carve(ar); side_m = Polygon()
    else: clad = c.carve(unary_union([ar, low, side, rl]))
    c.put('molduras_inferiores', 'black_plastic', clad, off=.005, edge=.004, depth=.018)
    if ph: rl2 = c.carve(c.P(('r', [(0, .37), (.62, .37), (.66, .45), (.60, .505), (0, .505)]))); c.put('defensa_trasera', 'black_plastic', rl2, off=.003, edge=.003, depth=.02)
    c.raised('defensa_delantera', 'silver' if not y27 else 'gloss_black', c.P(('f', [(0, .332), (.50, .332), (.62, .368), (.66, .47), (.625, .475), (.575, .410), (.48, .380), (0, .380)])), .004, .018, .005)
    if not ph: vent = c.carve(c.P(('f', [(.66, .430), (.74, .428)]), ('s', [(-.68, .428), (-.655, .440), (-.665, .550), (-.70, .555)]), ('f', [(.74, .552), (.68, .545)]))); c.opening('defensa_delantera', vent, depth=.04)
    # --- faros
    drl = c.carve(c.P(('f', [(.46, .912), (.66, .926)]), ('s', [(-.66, .955), (-.46, .994), (-.32, 1.036), (-.205, 1.068), (-.30, 1.064), (-.46, 1.040), (-.62, .984)]), ('f', [(.62, .952), (.46, .938)]))); c.lamp('faro', drl, depth=.045); c.raised('faro', 'led_white', drl.buffer(-.007).difference(drl.buffer(-.016)), -.034, -.012, .002); c.raised('faro', 'lamp_chrome', drl.buffer(-.018), -.04, -.026, .002)
    cap_ = lambda x0, x1, z0, z1, d=0: rounded(c.P(('s', [(x0 + d, z0 + d), (x1 - d, z0 + .02 + d), (x1 + .004 - d, (z0 + z1) / 2), (x1 - d, z1 - .02 - d), (x0 + d, z1 - d)]), ('f', [(.655 + d, z1 - d - .004), (.655 + d, z0 + d)])), .010)
    mod = c.carve(cap_(-.64, -.565, .655, .905)); c.lamp('faro', mod, depth=.085, house='lamp_chrome'); b = mod.bounds; um = (b[0] + b[2]) / 2
    for z in (.845, .780, .715): c.projector('faro', (b[0] + (b[2] - b[0]) * .36, z), .0255, off=-.040)
    c.raised('faro', 'chrome', mod.buffer(.006).difference(mod.buffer(-.012)), -.02, .006, .004); c.raised('faro', 'led_white', mod.intersection(box(b[2] - .055, .675, b[2] - .028, .885)), -.03, -.010, .003)
    fg = c.carve(rounded(c.P(('f', [(.60, .620), (.72, .622)]), ('s', [(-.70, .622), (-.625, .640), (-.655, .588), (-.70, .572)]), ('f', [(.72, .570), (.64, .572)])), .004)); c.lamp('faro', fg, depth=.05, house='lamp_chrome'); b = fg.bounds; c.projector('faro', (b[0] + .09, .598), .018, off=-.025)
    # --- parrilla y soportes cromados
    gr = c.carve(c.P(('f', [(0, .662), (.56, .662), (.60, .70), (.60, .870), (.56, .893), (0, .888)]))); c.opening('parrilla', gr, depth=.075); G = gr.buffer(-.002); gb = 'grille_black' if not y26 else 'gloss_black'
    if ph:
        for z in np.arange(.690, .88, .036): c.raised('parrilla', gb, box(u0 - 1, z, u0 + 1, z + .016).intersection(G), -.05, -.010, .004)
    else:
        for i, z in enumerate(np.arange(.680, .88, .033)):
            for u in np.arange(-.05, .62, .066):
                o = .033 * (i % 2); c.raised('parrilla', gb if y27 else 'chrome_dark', Polygon([(u0 + u + o, z), (u0 + u + o + .048, z), (u0 + u + o + .056, z + .014), (u0 + u + o + .008, z + .014)]).intersection(G), -.05, -.012, .002)
        for z in np.arange(.697, .88, .033): c.raised('parrilla', 'grille_black', box(u0 - 1, z, u0 + 1, z + .006).intersection(G), -.055, -.026, .002)
    c.raised('parrilla', 'chrome' if not y27 else 'chrome_dark', c.P(('f', [(0, .872), (.55, .877), (.60, .860), (.60, .893), (0, .889)])).intersection(gr.buffer(.004)), -.02, .004, .003)
    c.raised('parrilla', 'gloss_black', rounded(Polygon(rrect(.235, .165, .03) + [u0, .772]), .01), -.05, .001, .005); c.badge('emblema', (u0, .757), three_diamonds(.145), 'silver', .012, base=.001, bev=.002)
    c.raised('parrilla', 'chrome' if not y27 else 'chrome_dark', c.P(('f', [(.605, .895), (.640, .895), (.640, .655), (.735, .640)]), ('s', [(-.72, .640), (-.645, .652), (-.63, .642), (-.72, .620)]), ('f', [(.735, .620), (.600, .620), (.52, .612), (.52, .640), (.60, .655)])), -.006, .010, .004)
    c.plate('matricula_delantera', (u0, .600), txt='OUTLANDER', off=.012, h=.12)
    # --- pilotos
    tl = c.carve(rounded(c.P(('s', [(3.14, 1.150), (3.42, 1.172)]), ('r', [(.72, 1.170), (.36, 1.150), (.36, 1.118), (.66, 1.105), (.70, 1.050)]), ('s', [(3.50, 1.050), (3.44, 1.058), (3.34, 1.102)])), .003)); c.lamp('piloto', tl, depth=.05, house='lamp_dark', lens='lens_red' if ph else 'lens_smoke'); T_ = tl.buffer(-.007)
    c.raised('piloto', 'tail_red', T_.difference(T_.buffer(-.012)), -.04, -.018, .002); c.raised('piloto', 'led_red', T_.intersection(c.P(('s', [(3.20, 1.136), (3.44, 1.142)]), ('r', [(.72, 1.142), (.36, 1.138), (.36, 1.129), (.72, 1.128)]), ('s', [(3.44, 1.126), (3.20, 1.128)]))), -.04, -.008, .002)
    c.raised('piloto', 'led_red', T_.intersection(c.P(('r', [(.70, 1.13), (.728, 1.13), (.728, 1.055), (.70, 1.055)]))), -.04, -.008, .002)
    # --- portón y defensa trasera
    c.badge('emblema', (sB, 1.190), three_diamonds(.085), 'chrome', .006); c.badge('emblema', (sB, 1.085), text('OUTLANDER', .032, spacing=.022), 'chrome', .004)
    if ph: c.badge('emblema', (sB - .36, .945), text('PLUG-IN HYBRID EV', .017), 'chrome', .003)
    pr = c.P(('r', [(0, .800), (.29, .800), (.32, .83), (.30, .985), (0, .985)])); pr = c.carve(pr); c.opening('porton', pr, depth=.020, mat='paint', floor='paint'); c.plate('matricula_trasera', (sB, .890), off=-.012, txt='OUTLANDER')
    c.raised('porton', 'gloss_black', c.P(('r', [(0, 1.000), (.30, 1.000), (.30, 1.018), (0, 1.018)])), 0, .010, .003)
    c.raised('defensa_trasera', 'red_plastic', c.P(('s', [(3.49, .655), (3.56, .665)]), ('r', [(.64, .668), (.52, .668), (.52, .698), (.64, .698)]), ('s', [(3.56, .692), (3.50, .684)])), .002, .009, .002)
    c.raised('defensa_trasera', 'silver' if not y27 else 'gloss_black', c.P(('r', [(0, .392), (.50, .392), (.60, .43), (.62, .500), (.56, .500), (.48, .450), (0, .450)])), .003, .020, .005)
    # --- cortes
    c.cut([('s', [(.555, 1.170), (.485, 1.135), (.455, 1.07), (.448, .93), (.455, .70), (.475, .50), (.485, .30)], True)], [('s', [(1.632, 1.185), (1.608, 1.0), (1.598, .70), (1.590, .30)], True)], [('s', [(2.575, 1.21), (2.615, 1.13), (2.615, 1.03), (2.595, .94), (2.57, .84)], True)])
    c.cut([('s', [(-.212, 1.05), (-.205, 1.095)])])
    c.cut([('s', [(-.40, 1.035), (-.41, .97), (-.43, .88), (-.40, .70)], True)], [('s', [(1.045, 1.49), (1.07, 1.62)])], [('r', [(.51, 1.47), (.48, 1.58)])])
    c.cut([('r', [(.655, 1.245), (.70, 1.20), (.725, 1.155)])], [('r', [(.690, 1.06), (.690, .80), (.66, .765), (0, .765)])], [('s', [(3.52, 1.06), (3.45, .90), (3.30, .80), (3.14, .72), (3.03, .64)], True)])
    if ph: c.cut([('s', [(.44, .382), (2.33, .382)])])
    lab = {'defensa_delantera': (-.62, .48), 'aleta_delantera': (.20, 1.0), 'puerta_delantera': (1.0, .85), 'puerta_trasera': (1.95, .85), 'costado_trasero': (2.95, 1.35) if 2.95 < B.xb else tuple(c.B.toP(B.side([[2.95, 1.35]]))[0]), 'defensa_trasera': (sB - .4, .72), 'porton': (sB - .4, .85), 'montante': (.75, 1.40, 'gloss_black')}
    c.finish_panels(lab, tol=5.5); c.underlay([arches, dl, rg, gr, li, drl, mod, fg, tl, pr] + ([] if ph else [vent])); c.core(-.52, .60, .34, .90); c.core(3.15, .62, .40, 1.05)
    if not y26: c.raised('aleta_delantera', 'amber', c.P(('s', [(-.462, .435), (-.440, .430), (-.392, .625), (-.418, .635)])), 0, .008, .002)
    c.handle('puerta_delantera', 1.42, 1.075, ang=1.5); c.handle('puerta_trasera', 2.45, 1.110, ang=1.5)
    c.mirror(.735, 1.250, w=.205, h=.150, d=.16, y=.885, mat='gloss_black' if y27 else 'paint', foot=(-.02, -.095))
    if ph:
        c.badge('emblema', (.775, .960), text('PLUG-IN HYBRID', .020), 'chrome', .003, both=True); c.badge('emblema', (.70, .925), text('EV', .024), 'chrome', .003, both=True)
    ff = Polygon(rrect(.205, .165, .025)); c.sc.add('costado_trasero_L', 'black_plastic', panel(B, 'P', translate(ff.difference(ff.buffer(-.0032)), *B.toP(B.side([[2.94, 1.04]]))[0]), off=.0006, edge=.0003, depth=.001).mirror())
    c.spoiler('aleron', 'paint', 2.98, 3.315, .600, drop=.040, th=.034, tipk=(.10, .03)); c.fin(2.74 if y27 else 2.80, L=.17)
    if not y27: c.rails(1.32, 2.86, lambda x: ye(x) - .020, h=.026, w=.026, mat='silver')
    c.floor(-.55, 3.1, .262, .74, [(0, .43), (WB, .43)]); c.chassis(WB, R, .80, .25, [(.6, -.10, .24), (1.6, -.12, .24), (2.3, .1, .27), (3.0, .45, .30), (3.35, .50, .335)]); c.flap(-.415, .84, .235, h=.07); c.flap(3.125, .84, .25, h=.07)
    if ph: c.sc.add('bajos', 'metal_dark', rbox((1.45, 0, .235), (1.35, 1.0, .06), .02))
    c.add_wheels(WB, R, .272, .245, 'hook5' if ph else 'blade5', .805, face='wheel_black' if y27 else 'wheel_machined')
    interior.build(c, [(1.42, .68, 'front'), (2.24, .72, 'bench'), (2.92, .74, 'bench')], .46, .64, 1.10, .68, roof_z=1.58, leather='seat_light' if ph else 'seat')
    c.sc.add('interior', 'headliner', panel(B, 'T', c.roof_poly.buffer(-.03), off=-.035, rim=False, edge=0, tol=12)); c.sc.add('interior', 'carpet', rbox((1.65, 0, .34), (2.4, 1.44, .03), .01))
    return c, dict(largo=4.71, ancho=1.862, alto=1.745, batalla=WB)
