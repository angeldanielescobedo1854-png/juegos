"""Mitsubishi Outlander 2026 / 2027 y Outlander PHEV 2026 (4.ª gen.).

Carrocería ajustada por mínimos cuadrados a puntos triangulados en tres vistas oficiales calibradas; los contornos
están trazados en píxeles de esas vistas (F, R, S) y proyectados sobre la superficie."""
from vehicle import *
WB, R = 2.706, .369
K = dict(
    Hc=[(-0.96, 0.926), (-0.9, 0.993), (-0.8, 1.048), (-0.7, 1.070), (-0.55, 1.104), (-0.35, 1.139), (-0.1, 1.170), (0.15, 1.190), (0.4, 1.274), (0.48, 1.348), (0.6, 1.411), (0.8, 1.510), (1, 1.602), (1.15, 1.645), (1.3, 1.665), (1.5, 1.679), (1.8, 1.689), (2.2, 1.693), (2.6, 1.683), (2.9, 1.689), (3.2, 1.677)],
    hx=[(-0.9, -0.001), (0.1, 0.012), (0.5, 0.039), (0.9, 0.015), (1.3, 0.026), (1.8, 0.029), (2.6, 0.026), (3.2, 0.018)],
    hw=[(-0.95, 0.899), (-0.5, 0.921), (0, 0.917), (0.5, 0.908), (1, 0.907), (1.6, 0.909), (2.1, 0.910), (2.7, 0.894), (3.1, 0.855), (3.6, 0.835)],
    by=[(-0.7, 0.777), (-0.2, 0.792), (0.2, 0.805), (0.5, 0.813), (1, 0.850), (1.6, 0.817), (2.1, 0.798), (2.6, 0.782), (2.9, 0.776), (3.3, 0.750), (3.6, 0.740)],
    low=[(-0.7, 0.876), (0, 0.900), (0.5, 0.910), (1.6, 0.891), (2.7, 0.920), (3.4, 0.851)],
    tum=[(0.5, 0.456), (1.1, 0.422), (1.7, 0.403), (2.5, 0.435), (3.1, 0.459)],
    f0=[(0.25, -0.924), (0.3, -0.962), (0.36, -0.981), (0.45, -0.989), (0.54, -0.982), (0.6, -0.977), (0.66, -0.958), (0.8, -0.962), (0.88, -0.951), (0.94, -0.880), (1.02, -0.810)],
    f6=[(0.25, 0.083), (0.45, 0.075), (0.6, 0.080), (0.84, 0.088), (1.02, 0.097)],
    f8=[(0.25, 0.280), (0.45, 0.255), (0.6, 0.251), (0.84, 0.271), (1.02, 0.369)],
    r0=[(0.3, 3.641), (0.4, 3.745), (0.48, 3.760), (0.53, 3.746), (0.6, 3.740), (0.68, 3.757), (0.74, 3.724), (0.82, 3.711), (0.95, 3.716), (1.05, 3.724), (1.12, 3.737), (1.18, 3.732), (1.23, 3.678), (1.3, 3.580), (1.45, 3.378), (1.55, 3.236), (1.62, 3.154)],
    r6=[(0.3, -0.008), (0.6, -0.067), (0.87, -0.100), (1.1, -0.104), (1.3, -0.089), (1.62, -0.077)],
    r8=[(0.3, -0.139), (0.6, -0.073), (0.87, -0.060), (1.1, -0.062), (1.3, -0.083), (1.62, -0.157)],
    bow=[(0.3, 0.125), (0.7, 0.116), (1.1, 0.113)],
    rc=[(0.3, 0.241), (0.7, 0.261), (1.1, 0.227), (1.3, 0.145), (1.5, 0.112)])
BELT = [(-1, 1.03), (-.3, 1.09), (.2, 1.135), (.48, 1.150), (.80, 1.150), (1.1, 1.157), (1.39, 1.166), (1.63, 1.176), (1.97, 1.190), (2.26, 1.203), (2.58, 1.222), (2.75, 1.238), (3.2, 1.240), (3.7, 1.235)]


def body(K=K):
    belt = Curve1D(BELT, .04); c1 = lambda n, s=.08: Curve1D(K[n], s); Hc = c1('Hc', .018); hx = c1('hx', .06); hw, by, low, tum = c1('hw'), c1('by'), c1('low'), c1('tum'); bow = c1('bow', .1); rc = c1('rc', .05)
    feats = [flare(0, .369, .47, .59, .016, .060), flare(WB, .369, .48, .60, .018, .062),
             crease([(.45, .650), (.527, .634), (.713, .599), (.875, .565), (.99, .553), (1.387, .558), (1.761, .562), (2.224, .569), (2.4, .572)], .026, .12, .12, .44, 2.36, .40, r=.004),
             undercut([(.30, .885), (.441, .949), (.591, 1.005), (.715, 1.033), (.965, 1.050), (1.289, 1.070), (1.602, 1.085), (2.3, 1.112), (2.614, 1.120), (3.0, 1.124), (3.25, 1.115), (3.6, 1.07)], .013, .030, .19, .40, 3.45, .42)]
    def W(x, z):
        b = belt(x); w0 = hw(x); v = np.clip((z - .80) / (b - .80), 0, 1); u = np.clip((.80 - z) / .42, 0, 1.6); w = w0 - (w0 - by(x)) * v ** 2.6 - (w0 - low(x)) * u ** 2.2
        d = z - b; p = .014 * np.logaddexp(0, d / .014); w = w - tum(x) * p - .10 * p * p
        for f in feats: w = w + f(x, z)
        return w
    W.guides = [g for f in feats for g in getattr(f, 'guides', [])] + [(belt, o, .30, 3.6) for o in BELTG]; W.arcs = [a for f in feats for a in getattr(f, 'arcs', [])]
    B = Body(W, Nose(K['f0'], K['f6'], K['f8'], .007), Nose(K['r0'], K['r6'], K['r8'], .008), lambda x, y: Hc(x - bow(x) * y * y * sstep(x, -.05, .33) * (1 - sstep(x, 1.0, 1.4))) - hx(x) * (np.abs(y) / .6) ** 2.2,
             lambda x, z: np.where(x < 1, .115, rc(z)), lambda x: .050 + .035 * sstep(x, .4, 1.1), xa=-.34, ya=.52, xb=2.76, yb=.52, top_slope=Hc.d)
    return B, belt, Hc


def build(v):
    y26, y27, ph = v == '2026', v == '2027', v == 'phev'
    paint = dict(c='#a4adbd', m=.85, r=.30) if y26 else dict(c='#292b2d', m=.75, r=.28) if y27 else dict(c='#b80716', m=.60, r=.30)
    c = Car('outlander-phev-2026' if ph else f'outlander-{v}', 'Mitsubishi Outlander ' + ('PHEV 2026' if ph else v), paint['c'], paint=paint)
    B, belt, Hc = body(); c.B = B; sB, sF = B.sB, B.sF; bright = 'chrome_dark' if y27 else 'chrome'; trim = 'gloss_black' if y27 else 'silver'; body2 = 'dark_plastic' if y27 else 'paint'
    c.cams('outlander', dict(F=('F', 1, 0, 0), A=('F', 2.4, 0, 260), B=('F', 2.4, 780, 260), G=('F', 6, 230, 505), H=('F', 6, 480, 490), P=('F', 3.277, 42, 491.5), C=('R', 2.6, 190, 290), D=('R', 2.6, 800, 290), T=('R', 5.6, 740, 485), Q=('R', 3.262, 826.8, 531.6), E=('S', 2.3, 0, 320), I=('S', 2.3, 800, 320)))
    G_ = lambda *q: [(x / 6 + 230, y / 6 + 505) for x, y in q]; H_ = lambda *q: [(x / 6 + 480, y / 6 + 490) for x, y in q]; EI = lambda e, i=(): [(x / 2.3, y / 2.3 + 320) for x, y in e] + [(x / 2.3 + 800, y / 2.3 + 320) for x, y in i]; c.zoom['S'] = ('S', 1, 0, 0)
    # --- contorno superior: capó / parabrisas / techo
    lip = G_((900, 151), (1100, 148), (1300, 144), (1500, 139), (1700, 131), (1800, 126)) + H_((400, 208), (700, 188), (1000, 170), (1300, 145), (1600, 118), (1730, 110)); a = c.px('F', lip)
    hf = ('P', np.vstack([[[sF, a[0, 1]]], a, c.px('E', [(600, 504), (690, 494), (780, 489), (820, 485), (845, 478), (870, 462), (900, 442), (925, 430), (945, 422)])])); hf = ('P', dens(hf[1], .012, True))
    # el último tramo, casi horizontal, se define en planta hasta la esquina del parabrisas: sobre el perfil la altura apenas lo determina
    q = B.liftP(hf[1]); k = next(i for i in range(len(q)) if q[i, 0] > .10); p0 = q[k, :2]; t_ = np.linspace(0, 1, 26)[1:, None]; e_ = np.array([.350, .752]); bz = (1 - t_) ** 2 * p0 + 2 * t_ * (1 - t_) * np.array([.235, .806]) + t_ ** 2 * e_; hf = ('P', np.vstack([hf[1][:k + 1], B.toP(B.liftT(bz))]))
    ye = Curve1D([(.30, .755), (.435, .730), (.75, .672), (1.057, .622), (1.4, .600), (2.4, .592), (2.9, .575), (3.1, .56)], .05); cowl = lambda y: .372 + .12 * y * y; head = lambda y: 1.010 + .11 * y * y
    xs = np.linspace(.36, 3.02, 64); edge = np.column_stack([xs, ye(xs)]); yy = np.linspace(ye(3.02), 0, 16); rear = np.column_stack([3.02 + .05 * (1 - (yy / yy[0]) ** 2), yy])
    c.set_body(B, [hf, ('t', edge), ('t', rear)], [('f', [(0, .295), (.55, .295)]), ('P', [(-1.05, .292), (-.62, .290), (0, .29), (2.60, .29)]), ('s', [(2.80, .30), (3.10, .33)]), ('r', [(.62, .35), (.45, .345), (0, .345)])])
    A1 = EI([(388, 1240), (388, 1040), (400, 930), (430, 850), (480, 785), (540, 740), (620, 714), (735, 706), (850, 716), (930, 745), (1000, 800), (1040, 865), (1062, 960), (1072, 1050), (1075, 1240)]); A2 = EI([], [(712, 1240), (715, 1060), (735, 940), (775, 850), (830, 780), (900, 735), (980, 710), (1080, 701), (1170, 708), (1250, 735), (1310, 785), (1355, 860), (1378, 950), (1387, 1050), (1390, 1240)])
    w1, w2 = (('P', c.px('S', q, 9, True)) for q in (A1, A2)); a1, a2 = c.P(w1), c.P(w2); arches = unary_union([a1, a2]); c.region = c.region.difference(arches)
    for w in (w1, w2): c.well([(a, b) for a, b in B.liftP(w[1])[:, [0, 2]]], z0=.29)
    # --- planta
    c.topside(hf, ye, (.36, 3.02), cowl, head, y0=.80, gapc=.070, frit=.045, bow=.05, roof=False); RF = c.roof_poly
    if y27: pn = RF.intersection(box(0, -1, 1.62, 1)); c.put('techo', 'gloss_black', pn.buffer(-.004), dom='T', depth=.012, hmax=.045); c.put('techo', 'paint', RF.buffer(-.004).difference(pn), dom='T', depth=.012, hmax=.045)
    else: c.put('techo', 'paint', RF.buffer(-.004), dom='T', depth=.012, hmax=.045); c.rails(1.04, 2.98, lambda x: ye(x) - .004, h=.020, w=.030, mat='silver')
    for a, b, w in ((-.52, -.10, .62), (.08, .42, .50)): c.wiper('limpiaparabrisas', (cowl(a) - .028, a), (cowl(b) + .070, b), w=w)
    # --- marco negro, moldura cromada y cristales
    S_ = lambda e, i=(), r=0.: c.tr('S', EI(e, i), r)
    dl = S_([(1840, 428), (1390, 449), (1235, 456), (1215, 468), (1120, 435), (1058, 424), (1300, 285), (1500, 165), (1590, 117), (1700, 109), (1840, 103)], [(230, 103), (670, 103), (1085, 106), (1310, 107), (1400, 170), (1560, 285), (1650, 354), (1600, 345), (1500, 285), (1345, 180), (1300, 157), (1125, 152), (1138, 300), (1138, 322), (1120, 335), (1050, 358), (940, 378), (830, 385), (270, 413), (0, 428)])
    ch = S_([(1840, 429), (1390, 450), (1240, 457), (1240, 470), (1390, 461), (1840, 441)], [(0, 441), (185, 431), (940, 391), (1080, 369), (1150, 350), (1180, 335), (1188, 318), (1184, 270), (1172, 152), (1126, 153), (1140, 300), (1138, 322), (1120, 335), (1050, 358), (940, 378), (830, 385), (270, 413), (0, 428)])
    rb = c.tr('D', [(900, 118), (300, 114), (120, 160), (30, 190), (-14, 196), (-14, 236), (15, 245), (40, 275), (130, 440), (145, 460), (178, 466), (500, 476), (900, 481)])
    pil = c.carve(S_([(1000, 452), (1000, 380), (1500, 60), (1640, 60), (1592, 118), (1500, 166), (1300, 286), (1058, 425), (1040, 432)]).difference(dl.buffer(.001))); c.put('montante', 'gloss_black', pil.buffer(-.0012), off=-.0006, depth=.014, hmax=.05)
    dl = c.carve(dl.buffer(.001)); ch = c.carve(ch); rb = c.carve(rb); c.put('moldura_cromada', 'chrome', ch, off=.003, edge=.0025, depth=.012, hmax=.04)
    g1 = c.tr('B', [(484, 238), (355, 450), (380, 562), (590, 562), (738, 551), (715, 400), (674, 243)], .014); g2 = S_([], [(290, 118), (270, 411), (825, 383), (832, 270), (785, 118)], .012); g3 = S_([], [(850, 113), (941, 373), (1050, 353), (1118, 331), (1135, 317), (1136, 300), (1125, 158), (1083, 113)], .008)
    gl = unary_union([g1, g2, g3]); blk = dl.difference(gl.buffer(.0015))
    for q in ([(236, 80), (232, 104), (185, 425)], [(828, 80), (838, 104), (945, 385)]): blk = blk.difference(LineString(c.px('I', q, 9)).buffer(.0022))
    c.put('marcos_ventanas', 'gloss_black', blk, off=-.001, depth=.010, tol=3.2, hmin=.006, hmax=.05)
    for g in (g1, g2): c.put('marcos_ventanas', 'tire', g.buffer(.0005).difference(g.buffer(-.007)), off=-.0035, edge=.001, depth=.004)
    for nm, g, m in (('cristal_delantero', g1, 'glass'), ('cristal_trasero', g2, 'glass_dark'), ('cristal_custodia', g3, 'glass_dark')): c.put(nm, m, g.buffer(.004), off=-.006, edge=0, shrink=0, rim=False, hmax=.045, tol=4)
    lg = c.tr('D', [(900, 150), (260, 150), (125, 200), (112, 265), (182, 440), (188, 460), (500, 471), (900, 476)], .01); c.put('luneta', 'gloss_black', rb.difference(lg.buffer(-.028)), depth=.010, hmax=.05); c.put('luneta', 'glass_dark', lg.buffer(-.027), off=-.003, edge=0, shrink=0, rim=False, hmax=.05, tol=4)
    for i in range(9): z = 1.300 + i * .022; c.put('luneta', 'defrost', box(sB - .56 + i * .008, z, sB + .56, z + .0016).intersection(lg.buffer(-.032)), off=-.0024, edge=0, shrink=0, rim=False)
    # --- plásticos: arcos, bajos de defensa y zócalo
    So = lambda e, i=(): c.tr('S', dens(EI(e, i), 4, True))   # contorno exterior del arco: curva continua, sin tramos rectos
    o1 = So([(345, 1240), (347, 1050), (358, 930), (385, 845), (430, 775), (490, 725), (555, 697), (640, 675), (735, 663), (840, 672), (920, 695), (990, 740), (1045, 800), (1080, 880), (1100, 960), (1110, 1050), (1118, 1240)]); o2 = So([], [(668, 1240), (672, 1020), (685, 930), (710, 860), (760, 785), (820, 730), (890, 690), (980, 663), (1075, 654), (1180, 660), (1255, 685), (1320, 730), (1370, 790), (1405, 870), (1425, 950), (1432, 1000), (1432, 1240)])
    # frente bajo: trapecio plateado, toma y faldón
    if ph:
        Tm = c.tr('P', [(1000, 704), (1440, 703), (1490, 712), (1530, 735), (1700, 875), (1735, 920), (1780, 1000), (1810, 1060), (1000, 1060)], .004); op = c.tr('P', [(1000, 742), (1440, 745), (1490, 772), (1615, 888), (1610, 893), (1000, 893)], .004)
    else:
        Tm = c.tr('A', [(700, 1074), (1160, 1075), (1198, 1085), (1240, 1110), (1383, 1213), (1435, 1300), (1460, 1370), (700, 1370)], .004); op = c.tr('A', [(700, 1101), (1150, 1104), (1186, 1116), (1236, 1165), (1236, 1212), (700, 1213)], .004)
    Tm = c.carve(Tm)
    if ph: Rm = c.tr('Q', [(960, 643), (200, 648), (140, 660), (80, 695), (20, 780), (-30, 830), (390, 830), (450, 765), (525, 765), (555, 745), (705, 745), (720, 768), (800, 768), (830, 745), (960, 745)], .003); Rb = c.tr('D', [(900, 1138), (170, 1140), (130, 1162), (65, 1240), (10, 1290), (-60, 1330), (-60, 1480), (900, 1480)])
    else: Rm = Polygon(); Rb = c.tr('D', [(900, 1135), (170, 1138), (130, 1160), (65, 1240), (10, 1290), (-60, 1330), (-60, 1480), (900, 1480)])
    Rb = c.carve(Rb); arc_ = c.carve(unary_union([o1, o2])); c.put('molduras_inferiores', 'dark_plastic' if y27 else 'black_plastic', arc_, off=.008, edge=.005, depth=.022, hmax=.06)
    if ph:
        c.put('defensa_delantera', 'silver', Tm.difference(op), off=.012, edge=.006, depth=.026, hmax=.05)
        for q in ([(1290, 950), (1510, 948), (1570, 992), (1290, 995)], [(1000, 950), (1145, 950), (1175, 992), (1000, 995)]): c.raised('defensa_delantera', 'silver', c.tr('P', q, .004), .010, .024, .007)
        c.put('defensa_trasera', 'silver', Rm, off=.012, edge=.006, depth=.026, hmax=.05); c.put('defensa_trasera', 'black_plastic', Rb.difference(Rm.buffer(.0008)), off=.0, edge=.004, depth=.02); pk = c.tr('Q', [(130, 712), (190, 682), (432, 690), (430, 712), (375, 738), (126, 743)], .003); c.put('defensa_trasera', 'gloss_black', pk, off=.0125, edge=0, shrink=0, rim=False); b = pk.bounds
        for z in np.linspace(b[1] + .008, b[3] - .008, 5): c.raised('defensa_trasera', 'grille_black', box(b[0], z - .0022, b[2], z + .0022).intersection(pk.buffer(-.003)), .010, .0165, .0015)
        c.raised('defensa_trasera', 'silver', c.tr('Q', [(125, 745), (380, 742), (440, 708), (470, 712), (400, 765), (105, 765)], .002), .010, .020, .004)
    else:
        ring_ = c.tr('A', [(700, 1074), (1160, 1075), (1198, 1085), (1240, 1110), (1383, 1213), (1312, 1224), (1285, 1240), (700, 1243)], .003).difference(op); c.put('defensa_delantera', 'black_plastic', Tm.difference(ring_.buffer(.0006)).difference(op), off=.006, edge=.004, depth=.022, hmax=.05); c.put('defensa_delantera', trim, ring_, off=.013, edge=.006, depth=.026, hmax=.05)
        if y27: c.raised('defensa_delantera', 'silver', c.tr('A', [(700, 1077), (1160, 1078), (1198, 1088), (1238, 1112), (1232, 1118), (1190, 1098), (1150, 1090), (700, 1090)], .001), .010, .0150, .002)
        c.raised('defensa_delantera', trim if y26 else 'chrome_dark', c.tr('A', [(700, 1247), (1182, 1249), (1225, 1285), (1192, 1285), (1160, 1262), (700, 1262)], .001), .004, .020, .005)
        c.put('defensa_trasera', 'gloss_black' if y27 else 'dark_plastic', Rb.intersection(c.tr('D', [(900, 1130), (100, 1130), (-60, 1300), (900, 1300)])), off=.008, edge=.005, depth=.022, hmax=.05); c.put('defensa_trasera', 'black_plastic', Rb.difference(c.tr('D', [(900, 1130), (100, 1130), (-60, 1300), (900, 1300)]).buffer(.0008)), off=.0, edge=.004, depth=.02)
        sl_ = c.tr('D', [(205, 1172), (405, 1166), (388, 1188), (355, 1202), (192, 1202)], .002); c.put('defensa_trasera', 'grille_black', sl_, off=.0085, edge=0, shrink=0, rim=False)
        c.raised('defensa_trasera', 'silver' if y26 else 'chrome_dark', c.tr('D', [(900, 1143), (192, 1149), (168, 1162), (150, 1180), (165, 1180), (190, 1166), (900, 1157)], .001), .006, .016, .003); c.raised('defensa_trasera', 'silver' if y26 else 'chrome_dark', c.tr('D', [(900, 1172), (440, 1172), (400, 1188), (355, 1205), (190, 1205), (172, 1232), (380, 1232), (455, 1187), (900, 1187)], .001), .006, .019, .004)
        c.raised('defensa_trasera', 'gloss_black', c.tr('D', [(900, 1235), (480, 1238), (400, 1290), (900, 1296)], .002), .004, .014, .004)
    c.opening('defensa_delantera', op, depth=.095, mat='black_plastic'); W_, _ = recess(B, 'P', op.buffer(-.001), .02, top=.010); c.sc.both('defensa_delantera', 'gloss_black', W_); b = op.bounds
    for t in (.25, .52, .80): z = b[1] + (b[3] - b[1]) * t; c.raised('defensa_delantera', 'grille_black', box(sF - 1, z - .004, sF + 1, z + .004).intersection(op.buffer(-.001)), -.075, -.040, .002)
    for u in (0, .12, .24, .36, .48): c.raised('defensa_delantera', 'grille_black', box(sF + u - .003, 0, sF + u + .003, 1).intersection(op.buffer(-.001)), -.075, -.046, .0015)
    # --- parrilla superior e inferior
    gr = c.carve(c.tr('F', G_((600, 160), (900, 151), (1300, 144), (1700, 131), (1800, 126)) + H_((400, 208), (690, 192), (560, 290), (420, 384), (240, 490), (175, 520), (145, 570), (130, 640), (130, 880), (145, 935), (165, 975)) + G_((1640, 895), (1580, 915), (1500, 930), (990, 940), (600, 943)), .004)); c.opening('parrilla', gr, depth=.085, mat='gloss_black')
    zz = lambda y, x=1000: c.px('G', [(x, y)])[0][1]; zb = zz(592); up = gr.buffer(-.0012).intersection(box(sF - 2, zb, sF + 2, 2)); lo = gr.buffer(-.0012).intersection(box(sF - 2, 0, sF + 2, zb - .003))
    if ph:
        c.raised('parrilla', 'gloss_black', up.buffer(-.012).symmetric_difference(up), -.07, -.012, .003)
        for r_ in range(9):
            for k in range(-1, 34): u, z = sF + .012 + k * .021 + .0105 * (r_ % 2), zb + .012 + r_ * .0165; q = Polygon([(u - .0085, z), (u - .004, z + .006), (u + .004, z + .006), (u + .0085, z), (u + .004, z - .006), (u - .004, z - .006)]); (c.raised('parrilla', 'grille_black', q, -.045, -.018, .0018) if up.buffer(-.012).contains(q) and u > sF + .01 else None)
    else: c.raised('parrilla', 'gloss_black', up, -.06, -.012, .004, hmax=.05)
    for L0, L1, e in ((((990, 251), (1400, 241), (1800, 229)), ((450, 310), (442, 318)), 1), (((985, 378), (1400, 363), (1640, 356)), ((236, 440), (226, 450)), 1), (((860, 516), (1200, 510), (1500, 503)), ((92, 591), (92, 598)), 0)):
        q = c.px('G', L0); t_ = c.px('H', L1); pts = np.vstack([q, t_[:1]]) if not e or L0[0][0] == 990 or True else q; u0 = q[0, 0] if e else sF - .002
        for dz, th in ((0, .0042), (-.0125 if not ph else -.0001, .0036)): ln = LineString(np.vstack([[[u0, pts[0, 1] + dz]], pts[1:] + [0, dz]])).buffer(th, cap_style=2); c.raised('parrilla', bright, ln.intersection(gr.buffer(-.002)), -.03, -.0035, .0015)
    P_ = c.px('G', [(1005, 640), (1130, 640), (1255, 640), (1005, 700), (1005, 766)]); pu = max(.030, (P_[2, 0] - P_[0, 0]) / 2); ph_ = (P_[3, 1] - P_[4, 1]); hx = []; b = lo.bounds
    for i in range(-1, 16):
        for k in range(12): u, z = sF + i * pu, b[1] - .01 + k * ph_ + (ph_ / 2 if i % 2 else 0); hx.append(rounded(Polygon([(u - pu * .62, z), (u - pu * .36, z + ph_ * .46), (u + pu * .36, z + ph_ * .46), (u + pu * .62, z), (u + pu * .36, z - ph_ * .46), (u - pu * .36, z - ph_ * .46)]), .0016))
    rd = box(sF - .092, b[1] + .004, sF + .092, zz(672)); c.raised('parrilla', 'grille_black', lo.difference(unary_union(hx)).difference(rd), -.065, -.030, .0028); c.raised('parrilla', 'dark_plastic' if not ph else 'gloss_black', rounded(rd.intersection(lo), .006), -.06, -.026, .003); c.raised('parrilla', 'gloss_black', box(sF - .030, zz(655), sF + .030, zz(606)), -.05, -.020, .004); c.raised('parrilla', 'grille_lip', box(sF - .032, zz(607), sF + .032, zz(597)), -.05, -.016, .002)
    c.raised('parrilla', 'grille_lip', c.tr('F', G_((600, 912), (990, 908), (1500, 900), (1640, 884), (1600, 908), (1500, 922), (990, 931), (600, 934))).intersection(gr.buffer(-.001)), -.05, .001, .002)
    ze = (zz(225, 870) + zz(435, 870)) / 2; tr3 = rounded(Polygon([(sF - .022, ze + .078), (sF + .022, ze + .078), (sF + .096, ze - .058), (sF + .090, ze - .066), (sF - .090, ze - .066), (sF - .096, ze - .058)]), .004); c.sc.add('emblema', 'gloss_black', panel(B, 'P', tr3, off=.004, edge=.004, depth=.020, hmax=.03)); c.badge('emblema', (sF, ze - .006), three_diamonds(.140), 'chrome_dark' if y27 else 'chrome', .012, base=.007, bev=.0030)
    # --- faros: óptica superior, escudo cromado, módulo de tres reflectores y antiniebla
    dr = c.carve(c.tr('F', H_((694, 205), (760, 189), (1000, 170), (1300, 146), (1600, 119), (1725, 117), (1620, 214), (1500, 231), (1300, 249), (1000, 299), (700, 349), (560, 371), (430, 379), (560, 292)), .001)); c.lamp('faro', dr, depth=.045, house='lamp_chrome', lens_kw=dict(tol=4, hmax=.03)); t = lambda *q: c.tr('F', H_(*q))
    c.raised('faro', 'lamp_dark', t((700, 212), (1000, 180), (1300, 156), (1590, 130), (1560, 180), (1300, 205), (1000, 240), (820, 262), (640, 275)).intersection(dr.buffer(-.003)), -.04, -.026, .002)
    for q in ([(585, 317), (640, 280), (830, 262), (775, 296)], [(815, 292), (850, 255), (1020, 232), (985, 266)], [(1015, 262), (1050, 230), (1210, 210), (1170, 238)], [(1200, 236), (1235, 206), (1380, 192), (1350, 216)], [(1375, 214), (1400, 190), (1520, 178), (1500, 203)], [(1550, 190), (1610, 140), (1700, 125), (1615, 206)]): c.raised('faro', 'led_white', t(*q).intersection(dr.buffer(-.002)), -.035, -.010, .002)
    br = c.carve(c.tr('F', H_((1610, 221), (1560, 250), (1480, 262), (1300, 285), (1000, 335), (700, 380), (570, 430), (480, 480), (420, 525), (396, 600), (388, 640), (395, 850), (410, 905), (425, 950), (500, 1000), (600, 1055), (670, 1075), (1200, 1066), (1326, 1060), (1325, 1078), (1250, 1180), (1180, 1235), (1130, 1253), (640, 1262), (600, 1250), (450, 1160), (380, 1110), (170, 985), (145, 935), (130, 880), (130, 640), (145, 570), (175, 520), (240, 490), (420, 385), (700, 352), (1000, 303), (1300, 254), (1500, 235)), .001)); fz = c.tr('F', H_((398, 1114), (1218, 1097), (1175, 1172), (1108, 1226), (680, 1241), (622, 1249), (452, 1156)), .001); c.put('faro', 'chrome' if not y27 else 'satin', br.difference(fz.buffer(.0005)), off=.006, edge=.005, depth=.026, hmax=.035)
    vf = t((178, 606), (384, 596), (384, 850), (400, 903), (182, 920), (172, 640)).intersection(br); b = vf.bounds; c.put('faro', 'chrome_dark', vf, off=.0085, edge=.003, depth=.004); fl = c.tr('F', H_((738, 1121), (1214, 1102), (1104, 1226), (905, 1229)), .001); c.put('faro', 'chrome_dark', fz.difference(fl.buffer(.0004)), off=-.004, edge=.002, depth=.02, hmax=.03); c.lamp('faro', fl, depth=.045, house='lamp_chrome'); q = c.px('H', [(1035, 1165)])[0]; c.raised('faro', 'lamp_dark', rounded(Polygon(rrect(.044, .036, .006) + q), .003).intersection(fl), -.04, -.018, .003); c.projector('faro', q, .0125, off=-.012)
    md = c.carve(c.tr('F', H_((920, 455), (1110, 442), (1175, 458), (1250, 505), (1310, 550), (1325, 700), (1330, 1010), (1325, 1030), (1170, 1030), (1080, 1015), (900, 960), (850, 930), (820, 890), (808, 800), (812, 600), (825, 545), (870, 495)), .003)); c.lamp('faro', md, depth=.080, house='lamp_chrome', wall='lamp_dark', lens_kw=dict(tol=4, hmax=.03)); M_ = md.buffer(-.004)
    c.raised('faro', 'lamp_chrome', M_.difference(t((880, 520), (930, 470), (1330, 470), (1330, 1015), (1180, 1010), (1050, 990), (910, 930), (868, 860), (862, 620))), -.06, -.012, .003); c.raised('faro', 'led_white', M_.buffer(-.002).difference(t((868, 520), (930, 440), (1400, 440), (1400, 1100), (1100, 1000), (900, 935), (855, 870), (850, 620))).difference(t((820, 440), (820, 560), (1400, 560), (1400, 440))), -.03, -.0095, .002)
    for q in ([(878, 667), (1200, 657), (1275, 610), (1300, 585), (1318, 600), (1318, 682), (1200, 684), (890, 690)], [(878, 842), (1200, 826), (1275, 785), (1300, 750), (1318, 760), (1318, 842), (1200, 848), (890, 866)]): c.raised('faro', 'chrome', t(*q).intersection(M_), -.06, -.010, .003)
    for y in (575, 752, 925):
        q = c.px('H', [(1110, y)])[0]; b = Polygon(rrect(.088, .042, .012) + q); c.raised('faro', 'lamp_dark', b.intersection(M_).difference(b.buffer(-.006)), -.07, -.034, .002); c.projector('faro', q, .0205, off=-.036)
        for k in range(7): c.raised('faro', 'chrome', box(q[0] + .026 + k * .0042, q[1] - .017, q[0] + .0285 + k * .0042, q[1] + .017).intersection(M_), -.065, -.040 + .001 * k, .0008)
    for x, y in ((1262, 640), (1262, 818), (1262, 975)): q = c.px('H', [(x, y)])[0]; c.projector('faro', q, .010, off=-.034)
    # --- pilotos en T
    t = lambda q, r=0.: c.tr('T', q, r); tl = c.carve(c.tr('T', [(60, 135), (130, 115), (340, 88), (470, 78), (900, 78), (1550, 90), (1562, 102), (1415, 225), (1395, 235), (1060, 242), (890, 325), (870, 342), (480, 340), (410, 330), (340, 295), (200, 215)], .001)); sp = LineString(c.px('T', [(735, 40), (738, 90), (742, 200), (740, 380)], 5)).buffer(.0028); TT = tl.difference(sp); lens_ = 'lens_red' if ph else 'lens_smoke'
    c.lamp('piloto', TT, depth=.050, house='lamp_dark', lens='lens' if not ph else 'lens_red', lens_kw=dict(tol=4, hmax=.03)); N_ = TT.buffer(-.004); c.raised('piloto', 'gloss_black', TT.buffer(-.0028).difference(TT.buffer(-.0075)), -.05, -.006, .0015)
    c.raised('piloto', 'satin' if not ph else 'tail_red', t([(130, 122), (340, 95), (470, 85), (1535, 95), (1468, 160), (765, 160), (520, 160), (450, 126), (375, 126), (330, 140), (240, 158), (110, 158)]).intersection(N_), -.045, -.018, .002)
    c.raised('piloto', 'led_red', t([(378, 130), (450, 131), (520, 172), (735, 174), (735, 193), (545, 196), (508, 206), (440, 310), (368, 288), (392, 200)], .002).intersection(N_), -.045, -.009, .004); c.raised('piloto', 'led_red', t([(765, 172), (1455, 172), (1412, 197), (765, 195)], .001).intersection(N_), -.045, -.009, .004); c.raised('piloto', 'tail_red', t([(255, 170), (335, 146), (350, 200), (332, 245), (245, 202)], .004).intersection(N_), -.04, -.016, .003)
    for q in ([(545, 215), (706, 215), (706, 232), (536, 232)], [(528, 248), (706, 248), (706, 264), (518, 264)], [(508, 280), (706, 280), (706, 298), (497, 298)], [(778, 212), (1015, 212), (985, 230), (778, 230)], [(778, 246), (955, 246), (925, 264), (778, 264)], [(778, 280), (895, 280), (868, 298), (778, 298)]): c.raised('piloto', 'led_soft' if y_ else 'lamp_chrome', t(q, .0006).intersection(N_), -.045, -.016, .003) if (y_ := q[0][1] == 215 or q[0][1] == 212) or True else None
    c.raised('piloto', 'chrome_dark', t([(520, 205), (715, 205), (715, 318), (485, 305)]).intersection(N_), -.05, -.030, .002); c.raised('piloto', 'chrome_dark', t([(765, 205), (1040, 205), (885, 318), (765, 318)]).intersection(N_), -.05, -.030, .002)
    # --- portón y defensa trasera
    q = c.tr('D', [(900, 660), (420, 658), (262, 655), (250, 664), (420, 668), (900, 672)]); c.raised('porton', 'gloss_black', q, -.008, .0015, .002)
    rf = c.tr('D', [(35, 1006), (345, 996), (328, 1024), (16, 1034)], .002); c.raised('defensa_trasera', 'gloss_black', rf.buffer(.0035).difference(rf), -.006, .0016, .001); c.raised('defensa_trasera', 'red_plastic', rf.buffer(-.0004), -.004, .004, .002)
    c.plate('matricula_trasera', (sB, c.px('D', [(620, 748)])[0][1]), off=.010, txt='OUTLANDER PHEV' if ph else 'OUTLANDER'); c.badge('emblema', (sB, c.px('D', [(740, 768 - 160)])[0][1]), three_diamonds(.092), bright, .006, bev=.0018); zt = c.px('D', [(500, 838)])[0][1]
    c.badge('emblema_modelo', (sB + .435, zt), text('OUTLANDER', .021, spacing=.003, stretch=1.2), bright, .0030, base=.0012, bev=.0005)
    if ph: c.badge('emblema_modelo', (sB - .46, zt), text('PHEV', .024, spacing=.003, stretch=1.3), bright, .0022, bev=.0004)
    c.plate('matricula_delantera', (sF, zz(1010, 900)), txt='OUTLANDER PHEV' if ph else 'OUTLANDER', off=.012)
    # --- líneas de corte
    c.cut([('P', c.px('E', [(1120, 434), (1097, 470), (1085, 530), (1080, 600), (1087, 720), (1105, 850), (1125, 970), (1145, 1070), (1160, 1140)], 9, True))], [('P', c.px('I', [(187, 425), (178, 480), (165, 560), (160, 680), (155, 830), (157, 970), (160, 1055), (163, 1130)], 9, True))], [('P', c.px('I', [(945, 386), (970, 430), (982, 460), (980, 530), (965, 600), (945, 670)], 9, True))])
    c.cut([('P', c.px('E', [(497, 565), (510, 600), (525, 640), (555, 705)], 9, True))], [('P', c.px('I', [(1575, 495), (1500, 570), (1400, 660), (1316, 728)], 9))], [('P', c.px('H', [(1255, 500), (1300, 470), (1400, 400), (1500, 330)], 9))] if False else [('P', c.px('I', [(1430, 1000), (1580, 978), (1730, 962)], 9))])
    c.cut([('P', c.px('D', [(176, 460), (180, 500), (184, 548)], 5))], [('P', c.px('D', [(184, 655), (190, 700), (194, 760), (196, 830), (206, 885), (228, 922), (270, 942), (350, 946), (500, 947), (800, 948)], 5))]); c.cut([('P', np.vstack([c.px('D', [(500, 947), (700, 948)], 5)[:1], [[sB, c.px('D', [(700, 948)])[0][1]]]]))])
    sill = c.region.intersection(unary_union([S_([(1108, 1073), (1840, 1059)], [(0, 1059), (674, 1050), (674, 1240), (0, 1240)]).union(S_([(1840, 1059), (1108, 1073), (1108, 1240), (1840, 1240)])), S_([(100, 1050), (250, 1060), (347, 1058), (347, 1240), (60, 1240)]).union(c.tr('A', [(1383, 1219), (1765, 1213), (1790, 1360), (1430, 1360)]))])); lines = []
    c.put('zocalos', body2, sill.buffer(-.0014), depth=.016, off=.001, hmax=.06); c.region = c.region.difference(sill)
    LS = lambda x, y: tuple(c.px('S', [(x, y)])[0]); LR = lambda x, y: tuple(c.px('D', [(x, y)])[0])
    for nm, a, b in (('puerta_delantera', (767, 535.5), (861.7, 535.5)), ('puerta_trasera', (1118.7, 523), (1212, 520))): p, q = c.px('S', [a, b]); c.handle2(nm, p, q, h=.044)
    if ph: fd = c.tr('C', [(1332, 582), (1410, 580), (1418, 600), (1378, 705), (1350, 726), (1290, 727), (1282, 705), (1318, 600)], .012); c.put('costado_trasero', 'under', fd.difference(fd.buffer(-.0030)), off=.0006, edge=.0002, depth=.001)
    c.finish_panels({'defensa_delantera': LS(100, 740), 'aleta_delantera': LS(330, 555), 'puerta_delantera': LS(700, 610), 'puerta_trasera': LS(1000, 610), 'costado_trasero': LS(1370, 440), 'defensa_trasera': LS(1480, 640), 'porton': LR(500, 890), 'montante': (*LS(600, 402), 'gloss_black'), 'montante_': (*LS(520, 448), 'gloss_black')}, tol=3.2, hmax=.055)
    c.underlay([arches, dl, gr, dr, md, br, tl, op, rb]); c.core(-.70, .60, .32, .90); c.core(3.20, .62, .38, 1.05)
    if not y26: c.raised('aleta_delantera', 'amber', c.tr('S', [(172, 693), (178, 695), (161, 768), (155, 768)], .0012), .006, .0125, .002)
    # --- espejos, alerón, antena, bajos y ruedas
    c.mirror2(.755, .895, 1.070, 1.146, 1.290, depth=.19, foot=(.63, 1.082), mat='gloss_black' if y27 else 'paint')
    c.spoiler('aleron', 'paint', 2.93, 3.345, .60, drop=.050, th=.056, tipk=(.05, .030), root=.12); c.fin(2.86, L=.17); c.wiper('limpialuneta', c.px('D', [(738, 445)])[0], c.px('D', [(560, 440)])[0], w=.34, front=False, off=.012)
    c.floor(-.70, 3.2, .262, .74, [(0, .43), (WB, .43)]); c.chassis(WB, R, .80, .25, [(.6, -.10, .24), (1.6, -.12, .24), (2.3, .1, .27), (3.0, .45, .30), (3.42, .50, .335)]); c.flap(-.44, .84, .245, h=.08)
    if ph: c.sc.add('bajos', 'metal_dark', rbox((1.45, 0, .235), (1.35, 1.0, .06), .02))
    c.add_wheels(WB, R, .2677, .255, 'hook5' if ph else 'blade6', .795, face='wheel_black' if y27 else 'wheel_machined', dark='wheel_black', size='255/45R20')
    interior.cards(c, [(.62, 1.50), (1.70, 2.46)], .44, belt); interior.liners(c, blk)
    interior.build(c, [(1.42, .68, 'front'), (2.24, .72, 'bench'), (2.92, .74, 'bench')], .36, .64, 1.12, .68, roof_z=1.58, leather='seat')
    c.sc.add('interior', 'headliner', panel(B, 'T', RF.buffer(-.03), off=-.040, rim=False, edge=0, tol=12)); c.sc.add('interior', 'carpet', rbox((1.65, 0, .35), (2.5, 1.44, .03), .01))
    return c, dict(largo=4.71 if ph else 4.72, ancho=1.862, alto=1.745, batalla=WB)
