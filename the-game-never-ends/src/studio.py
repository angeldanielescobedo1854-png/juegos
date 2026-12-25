"""Scenes 4-5 (17.0-30.0 s): out of the screen into a dark studio, 360 orbit, tunnel of worlds, pixels, emblem."""
from common import *
import cv2, glob
rng = np.random.default_rng(3)
TEX = os.environ.get('TEX', '')   # folder with graded NNNN.png of scenes 2-3
CELL = (320, 180); GX, GY = 6, 4  # atlas of 24 live pictures

def frame_img(f, cache={}):
    f = int(np.clip(f, 126, 428))
    if f not in cache:
        if len(cache) > 400: cache.clear()
        im = cv2.imread(f'{TEX}/{f:04d}.png'); im = np.zeros((CELL[1], CELL[0], 3), np.uint8) if im is None else cv2.resize(im, CELL, interpolation=cv2.INTER_AREA); cache[f] = im
    return cache[f]
CLIPS = [(408, 428)] + [(126 + int(i * 12.3), 0) for i in range(23)]
def clip_frame(k, f):
    if k == 0: return min(f, 428)
    s = [150, 176, 186, 196, 206, 214, 222, 240, 246, 252, 262, 270, 280, 286, 292, 298, 312, 320, 338, 346, 354, 370, 384][k - 1]; L = 34; x = (f + k * 7) % (2 * L); return s + (x if x < L else 2 * L - x) * .7
def atlas(f):
    A = np.zeros((GY * CELL[1], GX * CELL[0], 3), np.uint8)
    for k in range(GX * GY): r, c = divmod(k, GX); A[r * CELL[1]:(r + 1) * CELL[1], c * CELL[0]:(c + 1) * CELL[0]] = frame_img(clip_frame(k, f))
    return A

def screen_mat(img):
    m = bpy.data.materials.new('screen'); m.use_nodes = True; g = NT(m); uv = g.n('ShaderNodeUVMap').outputs[0]
    t = g.n('ShaderNodeTexImage', {0: uv}); t.image = img; t.interpolation = 'Linear'; oi = g.n('ShaderNodeObjectInfo').outputs['Color']
    c = g.n('ShaderNodeGamma', {0: t.outputs[0], 1: 1.}).outputs[0]
    br = g.n('ShaderNodeSeparateColor', {0: oi}).outputs[0]
    em = g.n('ShaderNodeEmission', {0: c, 1: g.m('MULTIPLY', br, 1.9)}).outputs[0]; gl = g.n('ShaderNodeBsdfGlossy', {0: (1, 1, 1), 'Roughness': .1}).outputs[0]
    g.out(g.n('ShaderNodeMixShader', {0: .03, 1: em, 2: gl}).outputs[0], 0.); m.cycles.emission_sampling = 'NONE'; return m
def panel(k, w, mat, frame_mat, parent=None):
    """w x 9/16 w panel in local XZ, facing -Y; shows atlas cell k"""
    h = w * 9 / 16; K = empty('panel', parent); o = mesh('scr', [(-w/2, 0, -h/2), (w/2, 0, -h/2), (w/2, 0, h/2), (-w/2, 0, h/2)], [(0, 1, 2, 3)], mat, K)
    if o.data.polygons[0].normal.y > 0: o.data.flip_normals()
    r, c = divmod(k, GX); u0, v0 = c / GX, 1 - (r + 1) / GY; ul = o.data.uv_layers.new(name='UVMap')
    for l in o.data.loops: x, _, z = o.data.vertices[l.vertex_index].co; ul.data[l.index].uv = (u0 + (x / w + .5) / GX * .996 + .001, v0 + (z / h + .5) / GY * .996 + .001)
    b = box(w + .14, .10, h + .14, (0, .07, 0), frame_mat, K, .03, seg=2); return K, o, b

LEM = lambda s, a=1.: (a * math.cos(s) / (1 + math.sin(s) ** 2), a * math.sin(s) * math.cos(s) / (1 + math.sin(s) ** 2))
def emblem_points(width=7.4, q=.155):
    """original mark: an infinity ribbon made of pixels"""
    a = width / 2; S = np.linspace(0, 2 * np.pi, 1400, endpoint=False); C = np.array([LEM(s, a) for s in S]); C[:, 1] *= 1.28; X = np.arange(-int(a / q) - 5, int(a / q) + 6); Z = np.arange(-int(a * .6 / q) - 5, int(a * .6 / q) + 6); P, col, u = [], [], []
    for i in X:
        for k in Z:
            d = np.hypot(C[:, 0] - i * q, C[:, 1] - k * q); j = d.argmin()
            if d[j] < .054 * width:
                for l in (-1, 0, 1): P.append((i * q, l * q, k * q)); f = (i * q / a + 1) / 2; col.append(lerp(np.array(YELLOW), np.array(ORANGE), min(1, f * 2)) if f < .5 else lerp(np.array(ORANGE), np.array((.95, .03, .012)), f * 2 - 1)); u.append(S[j])
    return np.array(P, np.float32), np.array(col, np.float32), np.array(u, np.float32)

def build_modern(R):
    """original floating console: chamfered slab split by a light seam, machined dial, pixel-infinity inlay"""
    blk = pbr('anod', (.018, .017, .017), .85, .30, rough_var=.08, bump=.12, bscale=260); gl = pbr('glass', (.004, .004, .004), 0., .045, coat=1., spec=.8); tit = pbr('titan', (.60, .56, .52), 1., .22, aniso=.7, rough_var=.1); org = pbr('opaint', ORANGE, .2, .22, coat=1.)
    seam = emi('seam', (1, .20, .018), 3.6); wh = emi('wled', (1, .9, .78), 9); dark = pbr('hole', (.003,) * 3, rough=.6)
    def oct_(w, d, c): return [(w/2, -d/2 + c), (w/2, d/2 - c), (w/2 - c, d/2), (-w/2 + c, d/2), (-w/2, d/2 - c), (-w/2, -d/2 + c), (-w/2 + c, -d/2), (w/2 - c, -d/2)]
    prism(oct_(4.0, 2.7, .55), -.40, -.045, blk, R, .07, seg=5); prism(oct_(3.86, 2.56, .52), -.05, .01, seam, R); prism(oct_(4.0, 2.7, .55), .005, .24, blk, R, .06, seg=5)
    prism(oct_(3.62, 2.32, .46), .235, .262, gl, R, .012); prism(oct_(3.70, 2.40, .48), .228, .250, tit, R, .008)
    lathe([(.52, .25), (.52, .33), (.49, .36), (.44, .36), (.43, .345), (.0001, .345)], tit, R, (1.05, 0, 0), n=128); lathe([(.60, .255), (.60, .268), (.55, .268)], seam, R, (1.05, 0, 0), n=128)
    for i in range(60):
        a = 2 * math.pi * i / 60; box(.012, .03, .075, (1.05 + .522 * math.cos(a), .522 * math.sin(a), .295), dark, R, rot=(0, 0, a + math.pi / 2))
    box(.03, .17, .02, (1.05, .30, .355), org, R, .004)
    p, c, u = emblem_points(1.5, .052)
    for y in (0,): 
        v = np.unique(np.round(p[:, [0, 2]] / .052).astype(int), axis=0)
        V = np.concatenate([(CUBE * [.045, .045, .02] + [-.72 + i * .052, k * .052, .266]) for i, k in v]); F = (QUADS[None] + np.arange(len(v))[:, None, None] * 8).reshape(-1, 4); me = bpy.data.meshes.new('inlay'); me.from_pydata(V.tolist(), [], F.tolist()); link(bpy.data.objects.new('inlay', me), R); me.materials.append(seam)
    # front: ports, slot, status pixels
    for x in (-1.1, -.72): box(.24, .05, .09, (x, -1.345, -.22), tit, R, .015); box(.19, .05, .05, (x, -1.36, -.22), dark, R, .008)
    box(1.05, .05, .035, (.1, -1.345, -.22), dark, R, .008)
    for i in range(5): box(.05, .03, .05, (.95 + i * .085, -1.355, -.22), wh if i == 0 else seam, R, .004)
    for sx in (-1, 1):
        for i in range(13): box(.05, .055, .20, (sx * 1.985, -.62 + i * .10, -.22), dark, R, .01)
        for i in range(13): box(.05, .055, .10, (sx * 1.985, -.62 + i * .10, .12), dark, R, .01)
    for i in range(18): box(.075, .05, .22, (-1.1 + i * .13, 1.34, -.22), dark, R, .01)
    lathe([(1.0, -.44), (1.02, -.42), (.96, -.40)], tit, R, n=96)

def build_pad(R):
    """original controller; faces +Z, player side is -Y"""
    blk = pbr('padb', (.020, .019, .019), .1, .42, bump=.25, bscale=220, rough_var=.06); tit = bpy.data.materials['titan']; seam = bpy.data.materials['seam']; dark = bpy.data.materials['hole']; org = bpy.data.materials['opaint']
    rub = pbr('rub', (.012,) * 3, rough=.62); cols = [pbr('b%d' % i, c, rough=.16, coat=1.) for i, c in enumerate((ORANGE, RED, YELLOW, (.85, .82, .76)))]
    # half outline, mirrored
    H = [(0, .62), (.55, .64), (1.02, .60), (1.36, .40), (1.54, .02), (1.62, -.48), (1.52, -.92), (1.24, -1.04), (1.0, -.80), (.80, -.44), (.48, -.34), (0, -.33)]
    P = H + [(-x, y) for x, y in H[-2:0:-1]]; V = np.array(P); n = len(V)
    # smooth outline by periodic spline
    from scipy.interpolate import CubicSpline
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(np.r_[V, V[:1]], axis=0).T))]; cs = CubicSpline(s, np.r_[V, V[:1]], bc_type='periodic'); O = cs(np.linspace(0, s[-1], 120, endpoint=False)); cen = np.array([0, .08])
    # inset profile rings -> soft, thick shell
    nx = np.roll(O, -1, 0) - np.roll(O, 1, 0); N = np.stack([-nx[:, 1], nx[:, 0]], 1); N /= np.linalg.norm(N, axis=1, keepdims=True); N *= np.sign(((cen - O) * N).sum(1).mean())
    v = []; rings = [(.26, -.235), (.13, -.215), (.04, -.13), (0, -.02), (0, .02), (.03, .10), (.10, .165), (.22, .195)]
    for d, z in rings: v += [(*q, z) for q in (O + N * d)]
    m = 120; f = [(r * m + i, r * m + (i + 1) % m, (r + 1) * m + (i + 1) % m, (r + 1) * m + i) for r in range(len(rings) - 1) for i in range(m)] + [tuple(range(m)), tuple(range((len(rings) - 1) * m, len(rings) * m))]
    o = mesh('shell', v, f, blk, R, smooth=True); e = o.modifiers.new('e', 'EDGE_SPLIT'); e.split_angle = math.radians(40)
    tube([(*q, 0.) for q in O - N * .004], .016, seam, R, True, res=3)
    for sx, y in ((-1, .20), (1, -.12)):
        x = sx * (.98 if sx < 0 else .46); lathe([(.255, .18), (.255, .21), (.235, .222), (.215, .20), (.12, .15)], tit, R, (x, y, 0)); S = empty('st', R); S.location = (x, y, .18); S.rotation_euler = (.10, .06 * sx, 0)
        lathe([(.075, -.02), (.065, .13), (.13, .16), (.19, .175), (.205, .20), (.20, .222), (.17, .222), (.13, .205), (.0001, .195)], rub, S); lathe([(.206, .186), (.212, .20), (.206, .212)], tit, S, n=96)
    for k, (dx, dy) in enumerate(((0, .165), (.165, 0), (0, -.165), (-.165, 0))):
        x, y = .98 + dx, .20 + dy; lathe([(.088, .18), (.088, .205), (.078, .207)], dark, R, (x, y, 0), n=40); lathe([(.074, .18), (.074, .245), (.064, .258), (.0001, .262)], cols[k], R, (x, y, 0), n=48)
    for rx in (0, 1): box(.36 if rx == 0 else .115, .115 if rx == 0 else .36, .07, (-.46, -.12, .205), tit, R, .015)
    lathe([(.30, .185), (.30, .20), (.27, .20)], dark, R, (-.46, -.12, 0))
    lathe([(.13, .18), (.13, .225), (.115, .235), (.0001, .235)], tit, R, (0, .28, 0), n=80); lathe([(.155, .19), (.155, .2), (.14, .2)], seam, R, (0, .28, 0), n=80)
    for sx in (-1, 1): box(.13, .05, .03, (sx * .27, .40, .20), rub, R, .012); box(.62, .20, .13, (sx * .92, .60, .04), tit, R, .05, (0, 0, -sx * .16)); box(.56, .22, .16, (sx * .92, .59, -.13), rub, R, .06, (0, 0, -sx * .16))

def main():
    a = args(); s = reset(a.w, a.spp); s.world.mist_settings.start = 6; s.world.mist_settings.depth = 60
    img = bpy.data.images.new('atlas', GX * CELL[0], GY * CELL[1]); img.colorspace_settings.name = 'sRGB'
    sm = screen_mat(img); fm = pbr('frame', (.01,) * 3, .8, .3, matte=0.)
    FL = -1.75; floor = box(140, 140, .1, (0, 0, FL - .05), pbr('floor', (.006, .006, .0065), rough=.13, rough_var=.12, matte=0.))
    C = empty('console'); build_modern(C); PAD = empty('pad'); build_pad(PAD)
    prodL = [area((0, .4, 5.0), (0, 0, 0), 4.6, 620, (1, .92, .84), .8), area((-5.5, 1, 1.6), (0, 0, 0), .7, 420, (1, .36, .08), 4.5), area((5.5, 1.6, 1.4), (0, 0, 0), .7, 420, (1, .12, .03), 4.5), area((1.5, -5.5, 3.4), (0, 0, 0), 3.4, 330, (1, .88, .76), 1.2), area((0, 5.5, 2.6), (0, 0, 0), 5, 420, (1, .55, .25), .5)]
    E0 = [l.data.energy for l in prodL]
    # studio ring: 12 screens, #0 is the one the camera leaves
    RING = []
    for i in range(12):
        an = math.pi / 2 + 2 * math.pi * i / 12; w = 7.2 if i == 0 else 4.6; K, o, b = panel(i, w, sm, fm); rad = 10.5; z = 1.55 if i == 0 else [.6, 2.3, 1.2][i % 3]; K.location = (rad * math.cos(an), rad * math.sin(an), z); K.rotation_euler = (0, 0, an - math.pi / 2); RING.append((K, o, an, rad, z))
    # tunnel of worlds around the y axis
    TUN = []
    for r in range(6):
        for i in range(8):
            an = 2 * math.pi * (i + .5 * (r % 2)) / 8 + .1; K, o, b = panel((r * 8 + i * 5 + 1) % 24, 6.6, sm, fm); y = 9 - r * 6.6; R0 = 7.8; z0 = 1.8
            ca, sa = math.cos(an), math.sin(an); th = math.radians(52); c_, s_ = math.cos(th), math.sin(th)
            Yv = Vector((ca * c_, s_, sa * c_)); Xv = Vector((-sa, 0, ca)); Zv = Xv.cross(Yv); K.matrix_world = Matrix(((Xv.x, Yv.x, Zv.x, R0 * ca), (Xv.y, Yv.y, Zv.y, y), (Xv.z, Yv.z, Zv.z, z0 + R0 * sa), (0, 0, 0, 1)))  # tilted toward the retreating lens
            TUN.append((K, o, b, r, i, (r * 8 + i * 5 + 1) % 24))
    for i in range(12):   # far wall
        k = (i * 7 + 3) % 24; K, o, b = panel(k, 6.6, sm, fm); K.location = ((i % 4 - 1.5) * 6.9, 13.5, 1.95 + (1 - i // 4) * 4.05); TUN.append((K, o, b, 0, i, k))
    bpy.context.view_layer.update()
    # pixel swarm: 32x18 per tunnel screen
    nx, nz = 32, 18; loc = np.array([((i + .5) / nx - .5, 0, (k + .5) / nz - .5) for k in range(nz) for i in range(nx)]) * [6.6, 1, 6.6 * 9 / 16]
    SP = np.concatenate([np.array([K.matrix_world @ Vector(p) for p in loc]) for K, *_ in TUN]).astype(np.float32); SR = np.repeat([t[3] for t in TUN], nx * nz)
    A = atlas(24 * 24); lin = lambda im: (im[..., ::-1].astype(np.float32) / 255) ** 2.2
    SC = np.concatenate([lin(cv2.resize(A[(k // GX) * CELL[1]:(k // GX + 1) * CELL[1], (k % GX) * CELL[0]:(k % GX + 1) * CELL[0]], (nx, nz), interpolation=cv2.INTER_AREA))[::-1].reshape(-1, 3) for *_, k in TUN]); NS = len(SP); print('swarm', NS)
    EP, EC, EU = emblem_points(); ZE = 1.95; EP = EP + [0, 0, ZE]; NE = len(EP); print('emblem', NE); pick = rng.permutation(NS)[:NE]; tgt = np.full(NS, -1); tgt[pick] = np.arange(NE)
    u = rng.random((NS, 4)).astype(np.float32); th0 = np.arctan2(SP[:, 2] - ZE, SP[:, 0]); r0 = np.hypot(SP[:, 0], SP[:, 2] - ZE); axr = rng.normal(size=(NS, 3))
    order = np.argsort(np.argsort(EU)) / NE  # builds along the loop
    cl = Cloud('px', cube_mat('px', rough=.18))
    def swarm(t):
        rel = 24.35 + (5 - SR) * .07 + u[:, 0] * .45; x = np.clip((t - rel) / (25.98 - rel), 0, 1); xe = ease_in(x, 2.1); isE = tgt >= 0
        T = np.where(isE[:, None], EP[np.maximum(tgt, 0)], np.stack([(u[:, 1] - .5) * 2, (u[:, 2] - .5) * 2, ZE + (u[:, 3] - .5) * 2], 1))
        ang = th0 + xe * (2.2 + 1.6 * u[:, 1]) + .25 * np.sin(x * 3); swirl = np.stack([np.cos(ang) * r0 * (1 - xe), lerp(SP[:, 1], 0, xe) , ZE + np.sin(ang) * r0 * (1 - xe)], 1); b = smooth(.72, 1., x)[:, None]
        p = swirl * (1 - b) + T * b + np.stack([np.sin(x * 9 + u[:, 1] * 6), np.cos(x * 7 + u[:, 2] * 6), np.sin(x * 8 + u[:, 3] * 6)], 1) * (.5 * np.sin(np.pi * x))[:, None]
        sz = lerp(.206 * .97, .150, x); sz = np.where(isE, sz, sz * (1 - smooth(.86, 1., x))); sz = np.where(t < rel - .5, 0, sz) if t < 24.3 else sz
        col = SC * (1 - b) + np.where(isE[:, None], EC[np.maximum(tgt, 0)], SC) * b; em = lerp(1.9, .55, np.where(isE, smooth(.9, 1, x), 0)); spin = np.sin(np.pi * x) * 5 * (u[:, 3] - .3); return p, sz, col, em, rotmats(axr, spin)
    def settled(t):
        k = t - 26; w = np.exp(-((k * 3.2 - np.hypot(EP[:, 0], EP[:, 2] - ZE)) ** 2) * 1.3) * math.exp(-k * 1.1); p = EP + np.stack([0 * w, -w * .55, 0 * w], 1)
        run = (t * .42) % 1; d = np.abs(((EU / (2 * np.pi) - run + .5) % 1) - .5); hot = np.exp(-(d / .018) ** 2); tail = np.exp(-np.maximum(0, (run - EU / (2 * np.pi)) % 1) / .07); w8 = np.maximum(hot, tail * .75)[:, None]
        return p, np.full(NE, .148), EC * (1 - w8) + np.array(WHITE) * w8, .42 + 3.2 * w8[:, 0] + 2.5 * w + 3 * math.exp(-k * 5), None
    warm = [area((0, -4, 9.5), (0, 0, 2), 9, 1, (1, .85, .7), 2.0), area((-9, -3, 3), (0, 0, 2), 1, 1, (1, .3, .05), 7), area((9, -3, 3), (0, 0, 2), 1, 1, (1, .12, .04), 7), area((0, 9, 3.0), (0, 0, 2), 14, 1, (1, .32, .06), .5)]; WE = [650, 420, 420, 500]
    for l in warm[1:]: l.visible_glossy = False
    back = mesh('back', [(-40, 26, -2), (40, 26, -2), (40, 26, 26), (-40, 26, 26)], [(0, 1, 2, 3)], None); bm = bpy.data.materials.new('backm'); bm.use_nodes = True; g = NT(bm); o = g.n('ShaderNodeTexCoord').outputs['Object']; x, _, z = g.n('ShaderNodeSeparateXYZ', {0: o}).outputs
    rd = g.m('SQRT', g.m('ADD', g.m('POWER', g.m('DIVIDE', x, 17.), 2.), g.m('POWER', g.m('DIVIDE', g.m('SUBTRACT', z, 2.), 8.), 2.))); val = g.m('POWER', g.m('MAXIMUM', g.m('SUBTRACT', 1., rd), 0.), 1.7); BK = g.n('ShaderNodeValue'); g.out(g.n('ShaderNodeEmission', {0: (1, .17, .015), 1: g.m('MULTIPLY', val, BK.outputs[0])}).outputs[0], 0.); back.data.materials.append(bm); bm.cycles.emission_sampling = 'NONE'
    cam = camera(26, 6, 3.5); cam.data.dof.use_dof = True
    d0 = 7.2 / (36 / 26)  # distance at which screen 0 fills the frame
    pre = Spline([(16.9, 0, 10.4 - d0, 1.55, 0, 10.4, 1.55, 26), (17.05, 0, 10.4 - d0, 1.55, 0, 10.4, 1.55, 26), (17.45, 0, 2.2, 2.3, 0, 9, 1.3, 26), (17.95, .3, -5.2, 1.75, 0, 2, .2, 30), (18.3, 1.2, -6.2, 1.35, 0, 0, .15, 33)])
    def cp(t):
        if t <= 18.3: k = pre(t); fd = max(1., abs(k[1] - k[4])) if t < 17.7 else 6.; p, g_, L, ro = k[:3], k[3:6], k[6], 0.
        else:
            u_ = (t - 18.3) / (22.95 - 18.3); an = math.radians(-79 + 360 * float(lerp(u_, ease_io(u_, 1.6), .55))) if u_ < 1 else math.radians(281); uu = min(1, u_); rr = 6.31 - 2.35 * math.sin(math.pi * uu) ** 2 + 1.35 * float(smooth(.62, 1., uu)); z = 1.35 + .75 * math.sin(2 * math.pi * uu) + 1.1 * math.sin(math.pi * uu) ; p = np.array([rr * math.cos(an), rr * math.sin(an), z]); g_ = np.array([1.2 * smooth(19.3, 20.6, t), -.25 * smooth(19.3, 20.6, t), .15]); L = 33.; ro = .05 * math.sin(2 * math.pi * uu); fd = float(np.linalg.norm(p - g_)) - .9
            if t > 22.9:
                p0 = np.array([7.66 * math.cos(math.radians(281)), 7.66 * math.sin(math.radians(281)), 1.35]); x = float(ease_io((t - 22.85) / 1.75, 2.4)); q = float(ease_out((t - 26) / 4.2, 2)) if t > 26 else 0; tar = np.array([0, -27.5, 1.95]); p = lerp(p0, tar, x) + np.array([0, 9.0 * float(ease_io((t - 24.6) / 1.5, 2.2)) + 1.6 * q, 0]); g_ = lerp(np.array([1.2, -.25, .15]), np.array([0, 0, -.55]), x); ro = .5 * math.sin(math.pi * float(np.clip((t - 23) / 2.6, 0, 1))) ; L = lerp(33, 30, x); fd = float(np.linalg.norm(p - np.array([0, 0, 1.5])))
        sh = shake(t, .004 + .16 * math.exp(-max(0, t - 26) * 6) * (t >= 26)); return tuple(p + sh), tuple(g_ + sh * .3), ro, float(L), fd
    bake_cam(cam, cp, 406, 722)
    for f in range(405, 722):
        t = f / FPS; dis = float(smooth(23.2, 23.75, t)); C.location = (0, 0, .06 * math.sin(t * 1.7)); C.rotation_euler = (.05 * math.sin(t * 1.1), .04 * math.sin(t * .9), 0); C.scale = (max(1e-3, 1 - dis),) * 3
        k = float(ease_out((t - 19.0) / 1.3, 4)); PAD.location = (lerp(7.0, 3.0, k), lerp(-3.8, -1.75, k), lerp(4.5, .28, k) + .07 * math.sin(t * 1.9 + 1)); PAD.rotation_euler = (lerp(-2.4, .62, k) + .05 * math.sin(t * 1.3), lerp(1.8, -.10, k), lerp(3.5, -.38, k) + .06 * math.sin(t)); PAD.scale = (max(1e-3, (1 - dis) * .92),) * 3
        for o in (C, PAD): [o.keyframe_insert(p, frame=f) for p in ('location', 'rotation_euler', 'scale')]
        for i, (K, o, an, rad, z) in enumerate(RING): r_ = rad + 40 * float(ease_in((t - 22.95) / .9, 2)); K.location = (r_ * math.cos(an), r_ * math.sin(an), z); K.keyframe_insert('location', frame=f)
    def update(t):
        im = atlas(round(t * 24))[::-1, :, ::-1].astype(np.float32) / 255; px = np.ones((*im.shape[:2], 4), np.float32); px[..., :3] = im
        if t < 24.9: img.pixels.foreach_set(px.ravel()); img.update()
        for i, (K, o, *_) in enumerate(RING):
            hide = t > 23.35; b = 1.35 if i == 0 and t < 17.5 else .55; b = lerp(1.0 if i == 0 else 0., .42, float(smooth(17.05 + .05 * i, 17.7 + .05 * i, t))); o.color = (b, 0, 0, 1)
            for q in K.children: q.hide_render = hide
        for K, o, b, r, i, k in TUN:
            on = float(ease_out((t - (22.75 + r * .10 + ((i * 3) % 8) * .03)) / .35)); gone = t >= 24.35 + (5 - r) * .07 - .02; o.hide_render = on <= 0 or gone; b.hide_render = o.hide_render; o.color = (on * .8, 0, 0, 1)
        if t < 24.3: cl.set(np.zeros((0, 3)), 1, np.zeros((0, 3)), 0)
        elif t < 26: 
            p, sz, c, e, R_ = swarm(t); p2 = swarm(min(t + .002, 25.999))[0]; rel = 24.35 + (5 - SR) * .07 - .02; sz = np.where(t < rel, 0, sz); cl.set(p, sz, c, e, np.clip((p2 - p) / .002, -90, 90), R_)
        else: p, sz, c, e, _ = settled(t); p2 = settled(t + .002)[0]; cl.set(p, sz, c, e, (p2 - p) / .002)
        d = 1 - float(smooth(23.1, 23.8, t)); on = float(smooth(17.15, 17.8, t))
        for l, e in zip(prodL, E0): l.data.energy = max(1e-4, e * d * on)
        w = float(smooth(25.5, 26.05, t)); fl = 1 + 5 * math.exp(-max(0, t - 26) * 5) * (t >= 26)
        for l, e in zip(warm, WE): l.data.energy = max(1e-4, e * w * fl * .8)
        BK.outputs[0].default_value = .42 * w * fl; back.hide_render = t < 25.4
        for o in list(C.children_recursive) + list(PAD.children_recursive): o.hide_render = t > 23.75
        for o in PAD.children_recursive: o.hide_render = t > 23.75 or t < 19.0
    render(a, update)
if __name__ == '__main__': main()
