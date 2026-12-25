"""Scene 3b (14.0-17.x s): the car folds its wheels and flies through a megastructure world."""
from car import *
rng = np.random.default_rng(21); V = 95.
Y = lambda t: V * (t - 14)

def metal_lines(name, base, period_z, glowcol, gs, dens=.35, cell=6., matte=0., rough=.35, metal=.85):
    """Dark plated metal with seams and sparse light slots, driven by world position."""
    m = bpy.data.materials.new(name); m.use_nodes = True; g = NT(m); geo = g.n('ShaderNodeNewGeometry'); pos = g.n('ShaderNodeTexCoord').outputs['Object']
    x, y, z = g.n('ShaderNodeSeparateXYZ', {0: pos}).outputs; nx, _, nz = g.n('ShaderNodeSeparateXYZ', {0: geo.outputs['True Normal']}).outputs
    sx = g.m('GREATER_THAN', g.m('ABSOLUTE', nx), .6); u = g.m('ADD', g.m('MULTIPLY', y, sx), g.m('MULTIPLY', x, g.m('SUBTRACT', 1., sx))); wall = g.m('LESS_THAN', g.m('ABSOLUTE', nz), .6)
    cu, cz = g.m('DIVIDE', u, cell), g.m('DIVIDE', z, period_z); r = g.n('ShaderNodeTexWhiteNoise', {'Vector': g.n('ShaderNodeCombineXYZ', {0: g.m('FLOOR', cu), 1: g.m('FLOOR', cz), 2: sx}).outputs[0]})
    on = g.m('LESS_THAN', r.outputs[0], dens); fu = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', cu), .5)); fz = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', cz), .5))
    slot = g.m('MULTIPLY', g.m('MULTIPLY', g.m('LESS_THAN', fu, .36), g.m('LESS_THAN', fz, .07)), g.m('MULTIPLY', on, wall)); seam = g.m('MAXIMUM', g.m('GREATER_THAN', fu, .485), g.m('GREATER_THAN', fz, .47))
    col = g.mixc(g.m('MULTIPLY', seam, .8), g.mixc(r.outputs[1], base, tuple(c * 1.9 for c in base)), (.002, .002, .002))
    b = g.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Metallic': metal, 'Roughness': g.m('MULTIPLY_ADD', r.outputs[1], .22, rough - .1), 'Emission Color': g.mixc(r.outputs[1], glowcol, (1, .62, .3)), 'Emission Strength': g.m('MULTIPLY', slot, gs)}).outputs[0]
    g.out(b, matte); m.cycles.emission_sampling = 'NONE'; return m

def main():
    a = args(); s = reset(a.w, a.spp); s.cycles.transparent_max_bounces = 8
    s.world.mist_settings.start = 60; s.world.mist_settings.depth = 3000; s.world.mist_settings.falloff = 'LINEAR'
    # sky: warm nebula, stars
    g = NT(s.world); d = g.n('ShaderNodeTexCoord').outputs['Generated']; z = g.n('ShaderNodeSeparateXYZ', {0: d}).outputs[2]
    rp = g.n('ShaderNodeValToRGB', {0: g.m('MULTIPLY_ADD', z, .5, .5)}); e = rp.color_ramp.elements; e[0].position = .40; e[0].color = (.10, .012, .004, 1); e[1].position = .85; e[1].color = (.004, .003, .006, 1); e.new(.50).color = (1.15, .20, .035, 1); e.new(.56).color = (.40, .045, .014, 1); e.new(.66).color = (.055, .010, .012, 1)
    nb = g.n('ShaderNodeTexNoise', {'Vector': d, 'Scale': 2.2, 'Detail': 8., 'Distortion': .7}).outputs[0]; nb = g.n('ShaderNodeMapRange', {0: nb, 1: .48, 2: .75, 3: 0., 4: 1.}).outputs[0]
    st = g.n('ShaderNodeTexVoronoi', {'Vector': d, 'Scale': 190.}).outputs[0]; st = g.m('MULTIPLY', g.m('LESS_THAN', st, .075), g.m('GREATER_THAN', z, .08))
    c = g.n('ShaderNodeMix', {0: nb, 6: rp.outputs[0], 7: (.55, .07, .02, 1)}, data_type='RGBA', blend_type='ADD').outputs[2]; c = g.n('ShaderNodeMix', {0: st, 6: c, 7: (3, 2.6, 2.1, 1)}, data_type='RGBA', blend_type='ADD').outputs[2]
    g.n('ShaderNodeOutputWorld', {0: g.n('ShaderNodeBackground', {0: c, 1: .8}).outputs[0]})
    # terrain of columns with a canyon along the flight path
    B, T = [], []; cs = 13.
    from mathutils import noise
    for i in range(-46, 47):
        for j in range(-6, 130):
            x, y = i * cs, j * cs; n = noise.noise(Vector((i * .16, j * .16, 3.))) * .6 + noise.noise(Vector((i * .5, j * .5, 9.))) * .4; side = smooth(20, 190, abs(x)); h = -46 + round(float(n * 20 * (1 + side) + 74 * side * (.6 + n)) / 3.) * 3.
            B.append((x, y, h / 2 - 60, cs * .965, cs * .965, h + 120))
            if rng.random() < .10: q = rng.choice([.12, .3, .6]); T.append((x, y, h + .12, cs * q, cs * rng.choice([.12, .3, .8]), .2))
    from world_race import boxes_mesh
    boxes_mesh('terr', B, metal_lines('tm', (.022, .019, .018), 3., ORANGE, 5., .085, 13., rough=.36)); tp = emi('tp', (1, .30, .05), 5, 0.); tp.cycles.emission_sampling = 'NONE'; boxes_mesh('pads', T, tp)
    # monoliths
    mono = metal_lines('mono', (.03, .027, .025), 9., (1, .32, .06), 4., .15, 7., rough=.4); lit = emi('slit', (1, .38, .08), 8, 0.); lit.cycles.emission_sampling = 'NONE'; M, SL = [], []
    for x, y, w, h in ((-150, 330, 46, 330), (170, 420, 60, 430), (-270, 640, 80, 560), (300, 760, 90, 640), (-120, 860, 40, 380), (135, 1010, 46, 470), (-420, 420, 90, 420), (450, 480, 100, 500), (-90, 1300, 60, 520), (240, 1350, 90, 620)):
        for k, (f, hh) in enumerate(((1, .62), (.74, .86), (.46, 1.))): M.append((x, y, h * hh / 2 - 50, w * f, w * f * .8, h * hh))
        SL.append((x, y - w * .4 - .3, h * .30, w * .035, .5, h * .52)); SL.append((x, y - w * .74 * .4 - .3, h * .66, w * .035, .5, h * .2))
        M.append((x + w * .62, y, h * .2, w * .16, w * .3, h * .5)); M.append((x - w * .62, y, h * .14, w * .16, w * .3, h * .4))
    boxes_mesh('mono', M, mono); boxes_mesh('slit', SL, lit)
    # colossal rings straddling the canyon
    hull = metal_lines('hull', (.045, .038, .034), 7., (1, .4, .1), 5., .2, 8., rough=.32); warm = emi('warm', (1, .36, .07), 10, 0.); warm.cycles.emission_sampling = 'NONE'; RG = []
    for y, r, w, dp, zc, tilt in ((250, 92, 13, 26, 8, .0), (560, 150, 20, 40, 25, .12), (1000, 230, 30, 60, 40, -.16)):
        K = empty('ring'); K.location = (0, y, zc); K.rotation_euler = (0, 0, tilt); RG.append(K); n = 72
        for i in range(n):
            if i % 9 == 8: continue
            Q = empty('q', K); Q.rotation_euler = (0, 2 * math.pi * i / n, 0); hh = w * (1.25 if i % 9 in (0, 7) else 1); box(2 * math.pi * r / n * 1.01, dp, hh, (0, 0, r + w / 2), hull, Q, .5, seg=1)
        for yy in (-dp * .5 - .3, dp * .5 + .3): tube([((r + 1.6) * math.cos(i * math.pi / 64), yy, (r + 1.6) * math.sin(i * math.pi / 64)) for i in range(128)], .5, warm, K, True, res=1)
        for i in range(n): 
            if i % 3 == 0: Q = empty('q', K); Q.rotation_euler = (0, 2 * math.pi * i / n, 0); box(1.0, dp * .8, .3, (0, 0, r - .2), warm, Q)
    # planet with a pixel-segmented ring system, low sun behind it
    pm = bpy.data.materials.new('planet'); pm.use_nodes = True; g = NT(pm); o = g.n('ShaderNodeTexCoord').outputs['Object']; x, y, z = g.n('ShaderNodeSeparateXYZ', {0: o}).outputs
    nz = g.n('ShaderNodeTexNoise', {'Vector': g.n('ShaderNodeVectorMath', {0: o, 1: (1.2, 1.2, 7.)}, operation='MULTIPLY').outputs[0], 'Scale': 1.6, 'Detail': 9., 'Distortion': .5}).outputs[0]
    rp = g.n('ShaderNodeValToRGB', {0: nz}); e = rp.color_ramp.elements; e[0].position = .32; e[0].color = (.10, .010, .004, 1); e[1].position = .68; e[1].color = (1., .55, .22, 1); e.new(.5).color = (.65, .12, .02, 1)
    lw = g.n('ShaderNodeLayerWeight', {0: .25}).outputs[1]; atm = g.n('ShaderNodeEmission', {0: (1, .35, .1), 1: g.m('MULTIPLY', g.m('POWER', lw, 3.), .8)}).outputs[0]
    g.out(g.n('ShaderNodeAddShader', {0: g.n('ShaderNodeBsdfDiffuse', {0: rp.outputs[0]}).outputs[0], 1: atm}).outputs[0], 0.)
    PL = empty('pl'); PL.location = (430, 3900, 1080); PL.rotation_euler = (.42, .30, 0)
    n = 96; pr = [(math.sin(math.pi * i / n) + 1e-5, -math.cos(math.pi * i / n)) for i in range(n + 1)]; ball = lathe(pr, pm, PL, n=128); ball.scale = (760,) * 3; ball.modifiers.clear()
    rm = bpy.data.materials.new('prng'); rm.use_nodes = True; g = NT(rm); o = g.n('ShaderNodeTexCoord').outputs['Object']; r = g.n('ShaderNodeVectorMath', {0: o}, operation='LENGTH').outputs['Value']
    bn = g.n('ShaderNodeTexWhiteNoise', {'W': g.m('FLOOR', g.m('MULTIPLY', r, 46.))}, noise_dimensions='1D').outputs[0]; g.out(g.n('ShaderNodeMixShader', {0: g.m('MULTIPLY', bn, .85), 1: g.n('ShaderNodeBsdfTransparent').outputs[0], 2: g.n('ShaderNodeEmission', {0: (1, .50, .20), 1: g.m('MULTIPLY', bn, .9)}).outputs[0]}).outputs[0], 0.)
    N = 160; v = [(q * math.cos(2 * math.pi * i / N), q * math.sin(2 * math.pi * i / N), 0) for q in (1.25, 2.05) for i in range(N)]; ro = mesh('prng', v, [(i, (i + 1) % N, N + (i + 1) % N, N + i) for i in range(N)], rm, PL); ro.scale = (760,) * 3
    sl = bpy.data.lights.new('sun', 'SUN'); sl.energy = 3.2; sl.color = (1, .52, .24); sl.angle = .02; so = link(bpy.data.objects.new('sun', sl)); so.rotation_euler = Vector((.75, -.55, -.30)).to_track_quat('-Z', 'Y').to_euler()
    f2 = bpy.data.lights.new('sun2', 'SUN'); f2.energy = .35; f2.color = (1, .2, .1); f2.angle = .3; so = link(bpy.data.objects.new('s2', f2)); so.rotation_euler = Vector((-.6, .8, -.35)).to_track_quat('-Z', 'Y').to_euler()
    # traffic: small original skiffs with light trails
    hullm = pbr('sk', (.2, .06, .02), .6, .3, matte=0.); eng = emi('eng', (1, .42, .1), 22, 0.); eng.cycles.emission_sampling = 'NONE'; SK = []
    for i in range(34):
        K = empty('sk'); sc = rng.uniform(1.2, 4); mesh('h', [(0, 3, 0), (-1.3, -1.6, 0), (1.3, -1.6, 0), (0, -1.6, .8), (0, -1.6, -.4), (0, .5, .5)], [(0, 1, 5), (0, 5, 2), (1, 3, 5), (2, 5, 3), (0, 4, 1), (0, 2, 4), (1, 4, 3), (2, 3, 4)], hullm, K); box(.5, 1.0 + rng.uniform(8, 22), .14, (0, -8 - 1.6, .1), eng, K); K.scale = (sc,) * 3
        dirn = rng.choice([-1, 1]); K.rotation_euler = (0, 0, 0 if dirn > 0 else math.pi); SK.append((K, np.array([rng.choice([-1, 1]) * rng.uniform(26, 150), rng.uniform(60, 900), rng.uniform(4, 120)]), dirn * rng.uniform(50, 190)))
    # hero in flight mode
    R, W = build_car(); thr = emi('thr', (1, .50, .16), 26); 
    for K, r in W: lathe([(r * .62, .0), (r * .62, .03)], thr, K.parent, (0, 0, -.18), n=40)
    fl = [box(.12, 2.6, .12, (s_ * .30, -3.9, .42), emi('fl%d' % s_, (1, .45, .12), 18), R) for s_ in (-1, 1)]
    rig = [area((-4, -7, 5), (0, 0, .5), 4, 420, (1, .72, .5), 1, R), area((6, -1, 2), (0, 0, .5), 4, 260, (1, .4, .15), .7, R)]
    lc = bpy.data.collections.new('cars'); [lc.objects.link(o) for o in R.children_recursive if o.type != 'LIGHT']
    for l in rig: l.light_linking.receiver_collection = lc
    cam = camera(22); rel = Spline([(13.8, 0, -7.4, 1.9, 0, 9, 2.0, 22, 0), (14.0, 0, -7.4, 1.9, 0, 9, 2.0, 22, 0), (14.5, -2.4, -9.5, 2.6, .5, 12, 2.6, 22, .05), (15.2, -6.5, -11.5, 4.2, 4, 24, 4.0, 21, .10), (15.9, -5, -13.5, 5.6, 3, 30, 8.0, 21, .02), (16.45, 4.0, -13, 2.2, 1, 14, 6.0, 21, -.10), (17.0, 1.0, -7.5, 1.6, 0, 20, 6.0, 22, 0), (18.6, -3, -10, 2.2, 0, 20, 6.0, 22, .05)])
    roll = lambda t: float(.55 * smooth(14.4, 15.1, t) * (1 - smooth(15.5, 16.1, t)) - .45 * smooth(15.9, 16.4, t) * (1 - smooth(16.6, 17.2, t)))
    cz = lambda t: 1.6 * float(smooth(14.1, 15, t)) + .35 * math.sin(t * 3.1); cx = lambda t: 5 * float(smooth(14.4, 15.4, t)) - 7 * float(smooth(15.8, 16.8, t))
    def cp(t):
        k = rel(t); y = Y(t); sh = shake(t, .012); return (k[0] + cx(t) * .8 + sh[0], k[1] + y, k[2] + cz(t) * .6 + sh[2]), (k[3] + cx(t), k[4] + y, k[5] + cz(t)), float(k[7]), float(k[6])
    bake_cam(cam, cp, 334, 450)
    for f in range(333, 452):
        t = f / FPS; R.location = (cx(t), Y(t), cz(t)); R.rotation_euler = (.05 * float(smooth(14.1, 14.6, t)) * (1 - float(smooth(14.8, 15.4, t))) * 3, roll(t), -roll(t) * .12); R.keyframe_insert('location', frame=f); R.keyframe_insert('rotation_euler', frame=f)
        u = float(ease_io((t - 14.05) / .55)); 
        for i, (K, r) in enumerate(W):
            H = K.parent; sg = 1 if H.location.x > 0 else -1; H.rotation_euler = (0, sg * u * math.pi / 2, 0); H.keyframe_insert('rotation_euler', frame=f)
        for K, p, v_ in SK: K.location = (p[0], p[1] + v_ * (t - 14) + 0, p[2]); K.keyframe_insert('location', frame=f)
        for K in RG: K.rotation_euler[1] = .06 * (t - 14); K.keyframe_insert('rotation_euler', frame=f)
    render(a)
if __name__ == '__main__': main()
