"""Scenes 2-3a (5.0-14.0 s): one continuous drive. White pixel -> voxel car -> explosion -> three resolution steps -> real car and city."""
from car import *
rng = np.random.default_rng(7)
Y = lambda t: 40 * (min(t, 10) - 5) + 60 * max(0, t - 10) if t > 5 else 40 * (t - 5)
GATE = 433.

# --- original sprites ---
SPR = {
 'rocket': (["....W....", "...WWW...", "...WYW...", "..WWWWW..", "..WWWWW..", ".OWWWWWO.", "OOWWWWWOO", "O..R.R..O", "...Y.Y..."]),
 'bolt': ["...YYYY", "..YYYY.", ".YYYY..", "YYYYYYY", "...YYY.", "..YYY..", ".YY....", "Y......"],
 'star': ["....Y....", "....Y....", "...YYY...", "YYYYYYYYY", ".YYYYYYY.", "..YYYYY..", "..YYYYY..", ".YYY.YYY.", ".Y.....Y."],
 'cart': ["OOOOOOOOO", "OWWWWWWWO", "OWRRRRRWO", "OWRYYYRWO", "OWWWWWWWO", "OOOOOOOOO", "O.O.O.O.O", "O.O.O.O.O"],
 'gem': ["..RRRRR..", ".ROOOOOR.", "ROOYYYOOR", ".ROOYOOR.", "..ROOOR..", "...ROR...", "....R...."],
 'key': [".YYY.......", "Y...Y......", "Y...YYYYYYY", "Y...Y...Y.Y", ".YYY....Y.."],
 'crown': ["Y...Y...Y", "YY.YYY.YY", "YYYYYYYYY", "YYRYYYRYY", "YYYYYYYYY", "OOOOOOOOO"],
 'flask': ["..WWWW..", "...WW...", "...WW...", "..W..W..", ".W....W.", "WRRROORW", "WRROORRW", ".WWWWWW."],
}
CC = dict(W=(1, .95, .9), Y=YELLOW, O=ORANGE, R=(.95, .03, .015))
def sprite_cloud():
    P, C, B, V, PH = [], [], [], [], []; names = list(SPR)
    for i in range(92):
        g = SPR[names[i % len(names)]]; h, w = len(g), max(map(len, g)); sc = rng.choice([.3, .42, .6]); side = rng.choice([-1, 1])
        x0 = side * rng.uniform(9, 34); y0 = rng.uniform(75, 330); z0 = rng.uniform(1.5, 17)
        if i % 9 == 0: x0 = rng.uniform(-5, 5); z0 = rng.uniform(8, 14)
        vel = (-side * rng.uniform(0, 5), -rng.uniform(4, 22), 0); ph = rng.uniform(0, 6)
        for r in range(h):
            for c in range(len(g[r])):
                if g[r][c] in CC: P.append(((c - w / 2) * sc, 0, (h / 2 - r) * sc)); C.append(CC[g[r][c]]); B.append((x0, y0, z0, sc)); V.append(vel); PH.append(ph)
    return [np.array(q, np.float32) for q in (P, C, B, V, PH)]

# --- shared wave (world y of the evolution front) ---
def wave_group():
    ng = bpy.data.node_groups.new('WAVE', 'ShaderNodeTree'); ng.interface.new_socket('y', in_out='OUTPUT', socket_type='NodeSocketFloat')
    v = ng.nodes.new('ShaderNodeValue'); o = ng.nodes.new('NodeGroupOutput'); ng.links.new(v.outputs[0], o.inputs[0]); return ng, v
def wave_mask(g, ng, pos, cell=1.6, jitter=10., edge=7.):
    """-> (mask 1=real, glow at the front), quantised to pixels."""
    wy = g.n('ShaderNodeGroup', node_tree=ng).outputs[0]
    q = g.n('ShaderNodeVectorMath', {0: pos, 1: (cell,) * 3}, operation='SNAP').outputs[0]
    nz = g.n('ShaderNodeTexWhiteNoise', {'Vector': q}).outputs[0]; y = g.n('ShaderNodeSeparateXYZ', {0: q}).outputs[1]
    d = g.m('SUBTRACT', wy, g.m('MULTIPLY_ADD', nz, jitter, y)); mask = g.m('GREATER_THAN', d, 0.)
    gl = g.m('MAXIMUM', g.m('SUBTRACT', 1., g.m('DIVIDE', g.m('ABSOLUTE', d), edge)), 0.); return mask, g.m('POWER', gl, 2.)

def grid_line(g, c, period, half): return g.m('GREATER_THAN', g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('DIVIDE', c, period)), .5)), .5 - half / period)

def ground_mat(ng):
    m = bpy.data.materials.new('ground'); m.use_nodes = True; g = NT(m); pos = g.n('ShaderNodeNewGeometry').outputs['Position']
    x, y, _ = g.n('ShaderNodeSeparateXYZ', {0: pos}).outputs; ax = g.m('ABSOLUTE', x)
    onroad = g.m('LESS_THAN', ax, 7.)
    # retro: orange grid outside, chunky dashes and kerbs on the road
    lines = g.m('MAXIMUM', grid_line(g, x, 7., .09), grid_line(g, y, 8., .09)); lines = g.m('MULTIPLY', lines, g.m('SUBTRACT', 1., onroad))
    dash = g.m('MULTIPLY', g.m('LESS_THAN', ax, .28), g.m('LESS_THAN', g.m('FRACT', g.m('DIVIDE', y, 9.)), .4))
    kerb = g.m('MULTIPLY', g.m('COMPARE', ax, 6.7, .3), 1.); alt = g.m('LESS_THAN', g.m('FRACT', g.m('DIVIDE', y, 6.)), .5)
    c = g.mixc(lines, (.0015, .001, .001), ORANGE); c = g.mixc(g.m('MULTIPLY', kerb, alt), c, (.9, .03, .015)); c = g.mixc(g.m('MULTIPLY', kerb, g.m('SUBTRACT', 1., alt)), c, WHITE); c = g.mixc(dash, c, YELLOW)
    retro = g.n('ShaderNodeEmission', {0: c, 1: 1.}).outputs[0]
    # real: wet asphalt, painted lines, puddles
    n1 = g.n('ShaderNodeTexNoise', {'Vector': pos, 'Scale': .22, 'Detail': 5.}).outputs[0]; n2 = g.n('ShaderNodeTexNoise', {'Vector': pos, 'Scale': 14., 'Detail': 3.}).outputs[0]
    wet = g.n('ShaderNodeMapRange', {0: n1, 1: .42, 2: .60, 3: .30, 4: .035}).outputs[0]
    paint = g.m('MAXIMUM', g.m('MULTIPLY', g.m('LESS_THAN', ax, .09), g.m('LESS_THAN', g.m('FRACT', g.m('DIVIDE', y, 9.)), .4)), g.m('COMPARE', ax, 6.35, .08))
    bc = g.mixc(paint, (.016, .015, .015), (.75, .7, .62))
    real = g.n('ShaderNodeBsdfPrincipled', {'Base Color': bc, 'Roughness': wet, 'Normal': g.n('ShaderNodeBump', {'Height': n2, 'Strength': .10, 'Distance': .02}).outputs[0]}).outputs[0]
    mk, gl = wave_mask(g, ng, pos, 1.0, 12., 9.)
    e = g.n('ShaderNodeEmission', {0: (1, .42, .08), 1: g.m('MULTIPLY', gl, .7)}).outputs[0]
    g.out(g.n('ShaderNodeAddShader', {0: g.n('ShaderNodeMixShader', {0: mk, 1: retro, 2: real}).outputs[0], 1: e}).outputs[0], 0.); m.cycles.emission_sampling = 'NONE'; return m

def tower_mat(ng):
    m = bpy.data.materials.new('tower'); m.use_nodes = True; g = NT(m); geo = g.n('ShaderNodeNewGeometry'); pos = geo.outputs['Position']
    x, y, z = g.n('ShaderNodeSeparateXYZ', {0: pos}).outputs; nx, ny, nz = g.n('ShaderNodeSeparateXYZ', {0: geo.outputs['True Normal']}).outputs
    sidex = g.m('GREATER_THAN', g.m('ABSOLUTE', nx), .5); u = g.m('ADD', g.m('MULTIPLY', y, sidex), g.m('MULTIPLY', x, g.m('SUBTRACT', 1., sidex))); wall = g.m('LESS_THAN', g.m('ABSOLUTE', nz), .5)
    def windows(w, h, fw, fh, dens, sd):
        cu, cz = g.m('DIVIDE', u, w), g.m('DIVIDE', z, h); cell = g.n('ShaderNodeCombineXYZ', {0: g.m('FLOOR', cu), 1: g.m('FLOOR', cz), 2: g.m('MULTIPLY_ADD', sidex, 7., sd)}).outputs[0]
        r = g.n('ShaderNodeTexWhiteNoise', {'Vector': cell}); on = g.m('LESS_THAN', r.outputs[0], dens)
        ins = g.m('MULTIPLY', g.m('LESS_THAN', g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', cu), .5)), fw / 2), g.m('LESS_THAN', g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', cz), .5)), fh / 2))
        return g.m('MULTIPLY', ins, wall), on, r.outputs[1]
    # retro: huge square pixels
    i, on, rc = windows(4., 4., .62, .62, .40, 1.); ramp = g.n('ShaderNodeValToRGB', {0: rc}); e = ramp.color_ramp.elements; e[0].color = (.9, .03, .015, 1); e[1].color = (*YELLOW, 1); e.new(.4).color = (*ORANGE, 1); ramp.color_ramp.interpolation = 'CONSTANT'
    edge = g.m('MULTIPLY', grid_line(g, z, 16., .16), wall); rc2 = g.mixc(g.m('MULTIPLY', i, on), (.003, .0015, .001), ramp.outputs[0]); rc2 = g.mixc(edge, rc2, (.55, .08, .01)); retro = g.n('ShaderNodeEmission', {0: rc2, 1: .75}).outputs[0]
    # real: glass, mullions, warm interiors
    i, on, rc = windows(1.1, 1.5, .80, .46, .30, 2.); lum = g.m('MULTIPLY', g.m('MULTIPLY', i, on), g.m('MULTIPLY_ADD', g.m('POWER', rc, 3.) if False else rc, 1.0, .15))
    warm = g.mixc(rc, (1, .30, .06), (1, .60, .28)); band = g.m('MULTIPLY', grid_line(g, z, 22., .10), wall)
    real = g.n('ShaderNodeBsdfPrincipled', {'Base Color': g.mixc(i, (.035, .03, .028), (.006, .006, .008)), 'Metallic': .1, 'Roughness': g.m('MULTIPLY_ADD', i, -.38, .48), 'Emission Color': g.mixc(band, warm, (1, .16, .02)), 'Emission Strength': g.m('MAXIMUM', g.m('MULTIPLY', lum, 1.1), g.m('MULTIPLY', band, 5.))}).outputs[0]
    mk, gl = wave_mask(g, ng, pos, 2.0, 26., 16.); em = g.n('ShaderNodeEmission', {0: (1, .36, .06), 1: g.m('MULTIPLY', gl, 3.5)}).outputs[0]
    g.out(g.n('ShaderNodeAddShader', {0: g.n('ShaderNodeMixShader', {0: mk, 1: retro, 2: real}).outputs[0], 1: em}).outputs[0], 0.); m.cycles.emission_sampling = 'NONE'; return m

def boxes_mesh(name, B, mat):
    """B = rows of cx,cy,cz,sx,sy,sz"""
    B = np.array(B, np.float32); v = (CUBE[None] * B[:, None, 3:6] + B[:, None, :3]).reshape(-1, 3); f = (QUADS[None] + np.arange(len(B))[:, None, None] * 8).reshape(-1, 4)
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], f.tolist()); o = link(bpy.data.objects.new(name, me)); me.materials.append(mat); return o

def reveal_mat(name, ng, col, strength, retro=0.):
    """Emitter that only exists behind the wave front."""
    m = bpy.data.materials.new(name); m.use_nodes = True; g = NT(m); mk, gl = wave_mask(g, ng, g.n('ShaderNodeNewGeometry').outputs['Position'], 1., 8.)
    g.out(g.n('ShaderNodeMixShader', {0: mk, 1: g.n('ShaderNodeBsdfTransparent').outputs[0], 2: g.n('ShaderNodeEmission', {0: col, 1: strength}).outputs[0]}).outputs[0], 0.); return m
def reveal_pbr(name, ng, col, metal, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True; g = NT(m); mk, gl = wave_mask(g, ng, g.n('ShaderNodeNewGeometry').outputs['Position'], 1., 8.)
    g.out(g.n('ShaderNodeMixShader', {0: mk, 1: g.n('ShaderNodeBsdfTransparent').outputs[0], 2: g.n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Metallic': metal, 'Roughness': rough}).outputs[0]}).outputs[0], 0.); return m

def sun_mat():
    """Stepped pixel sun -> smooth, hazy star. 'ev' keyed 0..1."""
    m = bpy.data.materials.new('sun'); m.use_nodes = True; g = NT(m); o = g.n('ShaderNodeTexCoord').outputs['Object']; x, y, z = g.n('ShaderNodeSeparateXYZ', {0: o}).outputs
    ev = g.n('ShaderNodeValue'); ev.name = 'ev'; q = .0833
    def disc(xx, zz): return g.m('SQRT', g.m('ADD', g.m('MULTIPLY', xx, xx), g.m('MULTIPLY', zz, zz)))
    qx, qz = [g.m('MULTIPLY', g.m('ADD', g.m('FLOOR', g.m('DIVIDE', a, q)), .5), q) for a in (x, z)]
    rq = g.m('LESS_THAN', disc(qx, qz), 1.); band = g.m('LESS_THAN', g.m('FRACT', g.m('ADD', g.m('DIVIDE', z, q * 3), .01)), g.m('MULTIPLY_ADD', qz, .35, .72)); rq = g.m('MULTIPLY', rq, band)
    ramp = g.n('ShaderNodeValToRGB', {0: g.m('MULTIPLY_ADD', qz, .5, .5)}); e = ramp.color_ramp.elements; e[0].color = (.9, .03, .015, 1); e[1].color = (*YELLOW, 1); e.new(.62).color = (*ORANGE, 1); e[1].position = .62; e[2].position = .85; ramp.color_ramp.interpolation = 'CONSTANT'
    r = disc(x, z); soft = g.n('ShaderNodeMapRange', {0: r, 1: .985, 2: 1., 3: 1., 4: 0.}).outputs[0]
    ramp2 = g.n('ShaderNodeValToRGB', {0: g.m('MULTIPLY_ADD', z, .5, .5)}); e = ramp2.color_ramp.elements; e[0].color = (1, .06, .01, 1); e[0].position = .45; e[1].color = (1, .55, .16, 1)
    c = g.mixc(ev.outputs[0], ramp.outputs[0], ramp2.outputs[0]); a = g.m('ADD', g.m('MULTIPLY', rq, g.m('SUBTRACT', 1., ev.outputs[0])), g.m('MULTIPLY', soft, ev.outputs[0]))
    st = g.m('MULTIPLY_ADD', ev.outputs[0], 2.6, 1.)
    g.out(g.n('ShaderNodeMixShader', {0: a, 1: g.n('ShaderNodeBsdfTransparent').outputs[0], 2: g.n('ShaderNodeEmission', {0: c, 1: st}).outputs[0]}).outputs[0], 0.); m.cycles.emission_sampling = 'NONE'; return m, ev

def main():
    a = args(); s = reset(a.w, a.spp); s.cycles.transparent_max_bounces = 12
    s.world.mist_settings.start = 25; s.world.mist_settings.depth = 600; s.world.mist_settings.falloff = 'LINEAR'
    ng, wv = wave_group()
    # sky
    wt = s.world.node_tree; g = NT(s.world); d = g.n('ShaderNodeTexCoord').outputs['Generated']; z = g.n('ShaderNodeSeparateXYZ', {0: d}).outputs[2]
    rp = g.n('ShaderNodeValToRGB', {0: g.m('ABSOLUTE', z)}); e = rp.color_ramp.elements; e[0].color = (1, .17, .03, 1); e[1].color = (.012, .006, .008, 1); e[1].position = .55; e.new(.10).color = (.42, .045, .015, 1); e.new(.25).color = (.07, .012, .012, 1)
    bg = g.n('ShaderNodeBackground', {0: rp.outputs[0], 1: 0.}); g.n('ShaderNodeOutputWorld', {0: bg.outputs[0]}); sky = bg.inputs[1]
    # ground, towers
    box(1600, 1500, .1, (0, 500, -.05), ground_mat(ng)); B = []
    for y in np.arange(170, 760, 17.):
        for sd in (-1, 1):
            for row, (x0, x1, h0, h1) in enumerate(((17, 24, 9, 34), (40, 60, 22, 80), (85, 130, 40, 130))):
                if row and rng.random() < .25: continue
                w, dp = rng.uniform(9, 14) * (1 + row * .6), rng.uniform(10, 15) * (1 + row * .5); h = round(rng.uniform(h0, h1) / 4) * 4; x = sd * (rng.uniform(x0, x1) + w / 2); yy = y + rng.uniform(-3, 3)
                B.append((x, yy, h / 2, w, dp, h)); 
                if rng.random() < .7: B.append((x, yy, h + h * .12, w * .66, dp * .66, h * .24))
                if rng.random() < .5: B.append((x, yy, h * 1.24 + 4, .5, .5, 9))
    for y in np.arange(60, 170, 14.):
        for sd in (-1, 1): h = 4 * rng.integers(1, 5); B.append((sd * rng.uniform(75, 120), y, h / 2, 14, 13, h))
    TW = boxes_mesh('towers', B, tower_mat(ng))
    # gantries, barriers: only behind the front
    steel = reveal_pbr('steel', ng, (.05, .045, .042), .8, .35); strip = reveal_mat('strip', ng, (1, .50, .16), 14); rl = reveal_mat('rail', ng, ORANGE, 8); sg = [reveal_mat('sg%d' % i, ng, c, 4) for i, c in enumerate((RED, ORANGE, YELLOW))]
    G, L, RL, SG = [], [], [], [[], [], []]
    for y in np.arange(205, 432, 24.):
        for sd in (-1, 1): G.append((sd * 8.6, y, 3.4, .5, .9, 6.8)); G.append((sd * 7.7, y, 6.3, 1.6, .5, .3))
        G.append((0, y, 6.9, 17.8, 1.0, .5)); L.append((0, y - .1, 6.6, 12, .28, .06))
    for sd in (-1, 1):
        G.append((sd * 8.0, 320, .45, .25, 240, .9)); RL.append((sd * 7.85, 320, .72, .05, 240, .09))
    for i, y in enumerate(np.arange(212, 425, 17.)):
        sd = -1 if i % 2 else 1; k = i % 3; z = rng.uniform(5, 12); h = rng.uniform(4, 8); x = sd * 14.5
        G.append((x, y, z, .35, 3.4, h + .5)); [SG[k].append((x - sd * .25, y, z + h * (q / 5 - .4), .08, 2.6 if q % 2 else 1.7, h * .11)) for q in range(5)]
    boxes_mesh('g', G, steel); boxes_mesh('l', L, strip); boxes_mesh('rl', RL, rl); [boxes_mesh('sg', b, m) for b, m in zip(SG, sg)]
    # sun follows the camera
    sm, ev = sun_mat(); sun = mesh('sun', [(-1.02, 0, -1.02), (1.02, 0, -1.02), (1.02, 0, 1.02), (-1.02, 0, 1.02)], [(0, 1, 2, 3)], sm); sun.scale = (190,) * 3
    # gate
    rim = pbr('gate', (.03, .028, .028), .9, .3, matte=0.); gl = emi('gl', (1, .35, .06), 16, 0.); GA = empty('gate'); GA.location = (0, GATE, 4.2)
    for i in range(28):
        an = 2 * math.pi * i / 28; Q = empty('q', GA); Q.rotation_euler = (0, an, 0); box(2.35, 2.6, 1.5, (0, 0, 10.3), rim, Q, .12); box(1.5, .3, .22, (0, -1.32, 10.2), gl, Q)
    tube([(9.35 * math.cos(i * math.pi / 48), 0, 9.35 * math.sin(i * math.pi / 48)) for i in range(96)], .10, gl, GA, True)
    mm = bpy.data.materials.new('memb'); mm.use_nodes = True; g = NT(mm); o = g.n('ShaderNodeTexCoord').outputs['Object']; wv2 = g.n('ShaderNodeTexNoise', {'Vector': o, 'Scale': .5, 'Detail': 6., 'Distortion': 2.5}).outputs[0]
    cr = g.n('ShaderNodeValToRGB', {0: wv2}); e = cr.color_ramp.elements; e[0].position = .35; e[0].color = (.5, .03, .005, 1); e[1].position = .68; e[1].color = (1, .75, .4, 1); e.new(.52).color = (1, .2, .02, 1)
    g.out(g.n('ShaderNodeEmission', {0: cr.outputs[0], 1: 1.5}).outputs[0], 0.)
    mb = lathe([(9.4, 0), (9.4, .02)], mm, GA, rot=(math.pi / 2, 0, 0), n=96)
    # hero car
    R, W = build_car(); bpy.context.view_layer.update(); objs = car_objs(R); LOD = [(z, *voxelize(objs, z, thick=.5)) for z in (.30, .15, .085)]
    lg, lv = wave_group(); lg.name = 'LOCALWAVE'
    for m in [m for m in bpy.data.materials if m.name in ('paint', 'carbon', 'canopy', 'alloy', 'tyre', 'head', 'tail', 'line', 'white')]:
        t = m.node_tree; out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); src = out.inputs[0].links[0].from_socket; g = NT.__new__(NT); g.t = t
        tc = g.n('ShaderNodeTexCoord'); tc.object = R; mk, ed = wave_mask(g, lg, tc.outputs['Object'], .085, .5, .42)
        ad = g.n('ShaderNodeAddShader', {0: src, 1: g.n('ShaderNodeEmission', {0: (1, .45, .08), 1: g.m('MULTIPLY', ed, 7.)}).outputs[0]}).outputs[0]
        t.links.new(g.n('ShaderNodeMixShader', {0: mk, 1: g.n('ShaderNodeBsdfTransparent').outputs[0], 2: ad}).outputs[0], out.inputs[0])
        if m.name in ('head', 'tail', 'line'): m.cycles.emission_sampling = 'NONE'
    vm = cube_mat(rough=.3); hero = Cloud('hero', vm, R); world = Cloud('world', vm)
    rig = [(area((0, 0, 7), (0, 0, .5), 3, 1, (1, .80, .62), 7, R), 700), (area((-7, -4, 3.2), (0, 0, .6), 5, 1, (1, .35, .10), .8, R), 700), (area((7, 1, 3), (0, 0, .5), 5, 1, (1, .55, .25), .7, R), 500)]
    # rivals enter from behind the lens once the world is real
    riv = []
    for col, tr in (((.75, .72, .66), 0), ((.7, .014, .008), 1), ((1., .48, .02), 2)):
        T = empty('rival'); mp = {R: T}
        for o in R.children_recursive:
            if o is hero.o or o.type == 'LIGHT' or (o.hide_render): continue
            q = o.copy(); link(q); mp[o] = q
        for o, q in mp.items():
            if o is not R: q.parent = mp.get(o.parent, T); q.matrix_parent_inverse = o.matrix_parent_inverse
        pm = bpy.data.materials['paint'].copy(); next(n for n in pm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (*col, 1)
        for o, q in mp.items():
            if q.type == 'MESH':
                for i, sl in enumerate(q.material_slots):
                    if sl.material and sl.material.name == 'paint': sl.link = 'OBJECT'; sl.material = pm
        riv.append((T, [mp[k] for k, _ in W]))
    RIV = [Spline([(11.9, 4.1, -34), (12.5, 4.0, -6), (13.1, 3.7, 9), (14.2, 3.4, 13)]), Spline([(12.9, -4.4, -48), (13.5, -4.2, -9), (14.2, -3.8, 7)]), Spline([(12.9, 4.3, -50), (13.7, 4.3, -12), (14.2, 4.1, -3)])]
    # keep the car's studio rig off the road
    lc = bpy.data.collections.new('cars'); [lc.objects.link(o) for q in [R] + [x[0] for x in riv] for o in q.children_recursive if o.type != 'LIGHT']
    for l, _ in rig: l.light_linking.receiver_collection = lc
    # animate
    f0, f1 = 118, 340
    cam = camera(28); rel = Spline([  # t, camera xyz relative to car, target xyz, lens, roll
        (5.0, 0, -.86, .50, 0, 2, .50, 26, 0), (5.35, 0, -2.4, .75, 0, 4, .55, 26, 0), (6.1, .3, -8.6, 2.9, 0, 9, .9, 26, 0), (7.0, .8, -8.0, 2.5, 0, 9, 1.1, 26, -.02), (7.7, 5.6, -5.4, 1.15, -.6, 4, 1.4, 24, -.07),
        (8.5, 5.2, 2.6, 1.0, -1.0, .5, 1.3, 24, .06), (9.15, .3, 8.6, 2.0, 0, 0, 1.0, 26, .03), (9.6, -5.0, 1.0, 2.3, 0, 2.6, 1.0, 26, -.08), (10.0, -1.2, -9.2, 2.8, 0, 5, 1.1, 25, -.03), (10.55, 2.6, -7.0, 1.6, 0, 1.6, .75, 27, .05), (11.1, 4.6, -4.4, 1.15, 0, 0, .62, 30, .03),
        (11.7, 5.1, .6, .95, 0, .1, .58, 30, -.02), (12.15, 3.9, 5.0, .85, 0, 0, .62, 29, -.05), (12.55, -2.2, 6.6, 1.35, 0, -.6, .7, 27, -.02), (13.0, -4.4, -3.6, 1.2, -.2, 2.2, .8, 26, .06), (13.5, -.8, -7.8, 1.7, 0, 5, 1.2, 25, 0), (14.0, 0, -7.4, 1.9, 0, 9, 2.0, 22, 0), (14.3, 0, -7.4, 1.9, 0, 9, 2.0, 22, 0)])
    def cp(t):
        k = rel(t); y = Y(t); sh = shake(t, .012 + .05 * math.exp(-max(0, t - 10) * 2.2) * (t >= 10)); p = k[:3] + sh; return (p[0], p[1] + y, max(.35, p[2])), (k[3] + sh[0] * .5, k[4] + y, k[5]), float(k[7]), float(k[6])
    bake_cam(cam, cp, f0, f1)
    wave_y = lambda t: Y(t) - 60 if t < 10.7 else Y(11.2) - 30 + 60 * (t - 11.2) + 420 * max(0, t - 11.55) ** 2 * 1.8 + 30 * smooth(10.7, 11.6, t) - 25 * (1 - smooth(10.7, 11.2, t))
    lw = lambda t: lerp(-3.4, 3.1, float(np.clip((t - 11.25) / .78, 0, 1))) if t < 12.04 else 1e4
    for f in range(f0 - 1, f1 + 2):
        t = f / FPS; R.location = (0, Y(t), 0); R.keyframe_insert('location', frame=f)
        for K, r in W: K.rotation_euler = (-Y(t) / r * .83, 0, 0); K.keyframe_insert('rotation_euler', frame=f)
        for (T, ws), sp in zip(riv, RIV):
            x, y = sp(t); T.location = (x, Y(t) + y, 0); T.keyframe_insert('location', frame=f)
            for K in ws: K.rotation_euler = (-Y(t) / .4, 0, 0); K.keyframe_insert('rotation_euler', frame=f)
        TW.scale = (1, 1, max(.001, float(ease_out((t - 7.0) / 1.0, 3)))); TW.keyframe_insert('scale', frame=f); sun.location = (0, Y(t) + 900, lerp(-215, 62, float(ease_out((t - 6.7) / 1.2, 3)))); sun.keyframe_insert('location', frame=f)
    P0, C0, BB, VV, PH = sprite_cloud(); dr = rng.normal(size=P0.shape); dr /= np.linalg.norm(dr, axis=1, keepdims=True); ax = rng.normal(size=P0.shape)
    # debris of the big bang, in car space
    ND = 5200; dd = rng.normal(size=(ND, 3)); dd /= np.linalg.norm(dd, axis=1, keepdims=True); dd[:, 2] = np.abs(dd[:, 2]) * .9 + .02; ds = rng.uniform(4, 60, ND) ; dz = rng.choice([.07, .12, .2, .34], ND, p=[.35, .35, .2, .1]); dc = np.array(PAL, np.float32)[rng.choice(4, ND, p=[.5, .2, .2, .1])]; dax = rng.normal(size=(ND, 3)); dsp = rng.uniform(4, 18, ND)
    lods = [(z, p, c, rng.normal(size=p.shape) * [1.6, 2.2, 1.3], rng.random(len(p))) for z, p, c in LOD]
    allreal = [o for o in objs]
    def cubes(t):
        """hero voxels in car space, world cubes in world space; pure function of t so velocity comes from differencing"""
        H = []
        for i, (z, p, c, rnd, ph) in enumerate(lods):
            if i == 0:   # assembled out of one white pixel, blown up at 10.0
                k = ease_out(np.clip((t - 6.15 - ph * .7) / .45, 0, 1), 3); q = lerp(np.array([0, 0, .5]), p, k[:, None]) + rnd * (np.sin(k * np.pi) * .8)[:, None]; sz = z * .96 * k
                x = np.clip((t - 10) / .5, 0, 1); q = q + rnd * 5 * ease_out(x, 2) + [0, 0, 1.2 * x]; sz = sz * (1 - x); em = np.full(len(p), 1.0)
            else:
                t0, t1 = ((10.0, 10.72), (10.72, 99))[i - 1]; k = ease_out(np.clip((t - t0 - ph * .22) / .34, 0, 1), 3); x = np.clip((t - t1 - ph * .15) / .22, 0, 1) if i == 1 else 0 * ph
                q = p + rnd * ((1 - k) * (1.6 if i == 1 else .7))[:, None] + rnd * (.5 * x)[:, None]; sz = z * .95 * k * (1 - x); em = np.full(len(p), (.55, .28)[i - 1]) + (1 - k) * 1.5
                if i == 2:  # torn away by the final front
                    d = lw(t) - (np.floor(p[:, 1] / .085) * .085 + ph * .5); g_ = np.clip(d / .9, 0, 1); q = q + (p - [0, 0, .5]) * [2.2, .2, 2.0] * (g_ ** 1.4)[:, None] + np.stack([0 * d, -2.8 * g_ ** 1.5, .7 * g_], 1); sz = sz * np.where(d > 0, (1 - g_) * .75, 1); em = em + np.where(d > -.25, 2.2, 0)
            H.append((q, sz, c, em))
        # the first pixel
        k = 1 - smooth(6.5, 6.9, t); H.append((np.array([[0, 0, .5]]), np.array([.42 * k]), np.array([(1, 1, 1)]), np.array([3.5])))
        # trail of the first pixel
        n = 26; j = np.arange(n); fade = smooth(5.15, 5.5, t) * (1 - smooth(6.6, 7.2, t)); H.append((np.stack([0 * j, -.55 - j * .62, .5 + 0 * j], 1), .30 * (1 - j / n) * fade, np.array(PAL)[[3, 2, 0, 1]][np.minimum(j // 7, 3)], np.full(n, 1.1)))
        # sprites: pop in, bob, spin; then burst
        vis = ease_out(np.clip((t - 7.0 - np.abs(BB[:, 1] - 120) / 500) / .35, 0, 1), 3); fr = np.floor(t * 4 + PH) % 2; ang = np.sin(t * 2.2 + PH) * .7; ca, sa = np.cos(ang), np.sin(ang)
        lx, lz = P0[:, 0], P0[:, 2]; q = np.stack([BB[:, 0] + VV[:, 0] * (t - 8) + lx * ca, BB[:, 1] + VV[:, 1] * (t - 8) + lx * sa, BB[:, 2] + lz + fr * BB[:, 3]], 1)
        e = np.clip((t - 10 - np.abs(BB[:, 1] - 200) / 900) / .7, 0, 1); q = q + dr * (ease_out(e, 2) * 16)[:, None]; WS = [(q, BB[:, 3] * .92 * vis * (1 - e), C0, 1. + 1.6 * (e > 0))]
        if t >= 9.95:
            x = max(t - 10, 0); r = 1.2 + ds * (1 - math.exp(-x * 3.2)); q = dd * r[:, None] + [0, 3 - 10 * x, .7]; q[:, 2] = np.maximum(q[:, 2] - 3.5 * x * x, dz * .5); sz = dz * np.clip(1.4 - x / 1.5, 0, 1) * min(1, x * 30); H.append((q, sz, dc, np.full(ND, 1.4) * np.exp(-x * .8)))
        cat = lambda L, i: np.concatenate([np.asarray(l[i], np.float32) for l in L]); return [cat(H, i) for i in range(4)], [cat(WS, i) for i in range(4)]
    def update(t):
        (hp, hs, hc, he), (wp, ws, wc, we) = cubes(t); (h2, *_), (w2, *_) = cubes(t + 1e-3) if abs(t - 10) > .002 else ((hp,), (wp,))
        cv = np.clip((h2 - hp) * 1000, -60, 60) if len(h2) == len(hp) else None; n0 = len(hp) - ND if t >= 9.95 else None
        rot = None
        if n0: rot = np.tile(np.eye(3, dtype=np.float32), (len(hp), 1, 1)); rot[n0:] = rotmats(dax, dsp * (t - 10))
        near = np.ones(len(hs))
        hero.set(hp, hs, hc, he, cv, rot); hero.o.location = (0, 0, 0)
        cy = Y(t); vz = np.where((wp[:, 1] > cy - 25) & (wp[:, 1] < cy + 330), ws, 0); world.set(wp, vz, wc, we, np.clip((w2 - wp) * 1000, -60, 60))
        wv.outputs[0].default_value = wave_y(t); lv.outputs[0].default_value = lw(t); real = float(smooth(10.9, 12.5, t)); ev.outputs[0].default_value = float(smooth(12.0, 12.5, t)); sky.default_value = .5 * real
        for l, e in rig: l.data.energy = e * float(.16 * smooth(10, 10.7, t) + .84 * smooth(10.9, 11.8, t))
        for o in allreal: o.hide_render = lw(t) < -3
        for (T, _), t0 in zip(riv, (12, 12.9, 12.9)):
            for o in T.children_recursive: o.hide_render = t < t0
        for o in GA.children_recursive: o.hide_render = t < 11.8
    render(a, update)
if __name__ == '__main__': main()
