"""VERYON X1 - original concept car. The body is one bicubic B-spline surface; panel gaps,
glass, lamps and intakes are signed-distance fields sampled on it and thresholded in the shader."""
import bpy, numpy as np, math
from mathutils import Matrix, Vector

WB_F, WB_R = 1.42, -1.38            # axle x
RW_F, RW_R = 0.355, 0.370           # tyre radius
ARCH_F, ARCH_R = 0.392, 0.408
ORANGE = (1.0, 0.16, 0.012)
import os
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts', 'Archivo-ExpandedBlack.ttf')

# ---------------------------------------------------------------- control net
XS = [2.28,2.25,2.10,1.78,1.40,0.98,0.60,0.20,-0.25,-0.70,-1.05,-1.40,-1.80,-2.12,-2.28]
Y = {
 0:[0]*15,
 1:[.70,.78,.82,.84,.85,.85,.86,.86,.86,.86,.85,.84,.80,.76,.72],
 2:[.80,.88,.94,.97,.98,.97,.965,.96,.96,.965,.97,.98,.95,.89,.82],
 3:[.81,.90,.965,1.01,1.025,.97,.92,.90,.905,.935,.99,1.025,.99,.92,.85],
 4:[.81,.89,.965,1.025,1.045,.96,.885,.86,.87,.93,1.02,1.065,1.02,.955,.88],
 5:[.80,.88,.96,1.035,1.065,1.01,.97,.96,.97,1.01,1.075,1.10,1.055,.97,.88],
 6:[.72,.77,.81,.84,.86,.84,.82,.815,.82,.83,.85,.86,.84,.80,.76],
 7:[.50,.54,.58,.60,.62,.66,.72,.75,.75,.72,.66,.60,.56,.52,.50],
 8:[.35,.38,.42,.45,.48,.56,.64,.67,.67,.62,.54,.46,.40,.36,.35],
 9:[.18,.20,.22,.24,.27,.36,.46,.52,.52,.47,.38,.30,.24,.20,.18],
 10:[0]*15}
Z = {
 0:[.30,.16,.11,.10,.10,.10,.10,.10,.10,.10,.11,.13,.20,.34,.50],
 1:[.30,.16,.11,.10,.10,.10,.10,.10,.10,.10,.11,.13,.20,.34,.50],
 2:[.33,.22,.16,.14,.13,.13,.13,.13,.13,.13,.14,.16,.24,.37,.53],
 3:[.39,.34,.31,.29,.28,.27,.26,.26,.26,.28,.31,.35,.42,.51,.62],
 4:[.45,.45,.45,.46,.47,.45,.43,.43,.44,.47,.52,.57,.62,.68,.73],
 5:[.50,.535,.60,.69,.74,.69,.635,.63,.665,.73,.80,.84,.84,.825,.81],
 6:[.51,.575,.69,.825,.905,.85,.77,.74,.775,.865,.965,1.01,.985,.925,.83],
 7:[.515,.565,.64,.71,.75,.775,.79,.80,.82,.86,.90,.915,.915,.89,.835],
 8:[.52,.57,.645,.71,.765,.83,.93,1.02,1.045,1.02,.98,.945,.92,.895,.838],
 9:[.52,.572,.65,.715,.775,.875,1.03,1.165,1.20,1.155,1.075,.995,.94,.90,.84],
 10:[.52,.572,.65,.715,.775,.875,1.03,1.165,1.20,1.155,1.075,.995,.94,.90,.84]}

def _bspl(n, m):
    """clamped uniform cubic B-spline basis: m samples x n control points"""
    from scipy.interpolate import BSpline
    k = 3; t = np.r_[[0]*k, np.linspace(0, 1, n-k+1), [1]*k]
    u = np.linspace(0, 1, m); B = np.zeros((m, n))
    for i in range(n):
        c = np.zeros(n); c[i] = 1; B[:, i] = BSpline(t, c, k)(u)
    return B, u

def surface(nu=820, nv=300):
    nst = 15; K = 11
    P = np.zeros((nst+2, K, 3))
    for i in range(nst):
        for k in range(K):
            y, z = Y[k][i], Z[k][i]; x = XS[i]
            wf = [1, 1, .9, .55, .15][i] if i < 5 else 0
            j = nst-1-i; wr = [1, 1, .8, .35, .1][j] if j < 5 else 0
            x -= wf*0.44*(y/0.9)**2.6; x += wr*0.26*(y/0.9)**2.6
            P[i+1, k] = (x, y, z)
    for a, b, zc in ((0, 1, .42), (nst+1, nst, .68)):      # flat caps close nose and tail
        P[a] = P[b]; P[a, :, 2] = zc
    Bu, u = _bspl(nst+2, nu)
    # mirrored, periodic section -> half range v in [0,10]
    loop = [(k, 1) for k in range(K)]+[(k, -1) for k in range(K-2, 0, -1)]; M = len(loop)
    v = np.linspace(0, 10, nv); Bv = np.zeros((nv, M))
    for r, vv in enumerate(v):
        i = int(math.floor(vv)); f = vv-i
        w = ((1-f)**3/6, (3*f**3-6*f*f+4)/6, (-3*f**3+3*f*f+3*f+1)/6, f**3/6)
        for q in range(4): Bv[r, (i-1+q) % M] += w[q]
    L = np.stack([P[:, k]*np.array([1, s, 1]) for k, s in loop], 1)
    S = np.einsum('ui,vj,ijc->uvc', Bu, Bv, L)
    U = np.repeat((u*(nst+1))[:, None], nv, 1); V = np.repeat(v[None], nu, 0)
    return S, U, V

def metric(f, S):
    """turn any field into an approximate metric distance on the surface"""
    fu, fv = np.gradient(f); Su = np.gradient(S, axis=0); Sv = np.gradient(S, axis=1)
    E = (Su**2).sum(-1)+1e-12; G = (Sv**2).sum(-1)+1e-12; F = (Su*Sv).sum(-1); D = np.maximum(E*G-F*F, 1e-14)
    g2 = (G*fu*fu-2*F*fu*fv+E*fv*fv)/D
    return f/np.sqrt(g2+1e-6)

def normals(S):
    Su = np.gradient(S, axis=0); Sv = np.gradient(S, axis=1); n = np.cross(Su, Sv)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)+1e-12
    return n
def sstep(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def seg(px, py, a, b):
    ax, ay = a; bx, by = b; dx, dy = bx-ax, by-ay
    t = np.clip(((px-ax)*dx+(py-ay)*dy)/(dx*dx+dy*dy), 0, 1)
    return np.hypot(px-ax-t*dx, py-ay-t*dy)
def poly(px, py, pts):
    d = seg(px, py, pts[0], pts[1])
    for a, b in zip(pts[1:-1], pts[2:]): d = np.minimum(d, seg(px, py, a, b))
    return d
def inside(px, py, pts):
    c = np.zeros(px.shape, bool); n = len(pts)
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i+1) % n]
        if y1 == y2: continue
        c ^= ((y1 > py) != (y2 > py)) & (px < (x2-x1)*(py-y1)/(y2-y1)+x1)
    return c
def polyarea(px, py, pts):
    d = poly(px, py, pts+[pts[0]]); return np.where(inside(px, py, pts), -d, d)

def fields(S, U, V):
    x, y, z = S[..., 0], S[..., 1], S[..., 2]; f = {}
    far = np.full(x.shape, .5)
    N = normals(S)
    # canopy: one teardrop of black glass
    e = (np.abs(V-10)/2.75)**2.3+(np.abs(U-(8.35))/np.where(U < 8.35, 3.05, 4.1))**2.2-1
    f['glass'] = np.clip(metric(e, S), -.5, .5)
    rail = np.abs(metric(V-8.42-.22*np.clip((U-8.3)/3, -1, 1), S))-.022
    f['rail'] = np.where((f['glass'] < -.004), rail, .5)
    bp = np.abs(metric(U-10.15+.25*(V-8), S))-.016; f['rail'] = np.where((f['glass'] < -.004) & (V < 8.5), np.minimum(f['rail'], bp), f['rail'])
    # wheel arches
    rf = np.hypot(x-WB_F, z-RW_F)-ARCH_F; rr = np.hypot(x-WB_R, z-RW_R)-ARCH_R
    arch = np.where(y > .42, np.minimum(rf, rr), .5); f['arch'] = arch
    side = (y > .55) & (V < 6.6) & (V > 1.5)
    # side intake, behind the door, feeding the rear axle
    sc = polyarea(x, z, [(-.36,.335), (-.60,.62), (-.80,.655), (-.86,.50), (-.80,.335)])
    f['scoop'] = np.where(side, sc, .5)
    # front fascia lives in the (y,z) view
    fr = (x > 1.35)
    lz = .515+.085*np.clip((y-.42)/.40, 0, 1.4)**1.25
    f['drl'] = np.where(fr, np.maximum(np.abs(z-lz)-.0065, y-.845), .5)
    lamp = polyarea(y, z, [(.44,.500), (.80,.575), (.79,.535), (.50,.462)])
    f['lamp'] = np.where(fr, lamp, .5)
    f['acc'] = np.where(fr, np.minimum(np.minimum(polyarea(y, z, [(.545,.488), (.585,.4965), (.565,.4725), (.525,.464)]),
        polyarea(y, z, [(.615,.503), (.655,.5115), (.635,.4875), (.595,.479)])),
        polyarea(y, z, [(.685,.518), (.725,.5265), (.705,.5025), (.665,.494)])), .5)
    lo = polyarea(y, z, [(-.1,.36), (.40,.36), (.56,.31), (.50,.20), (-.1,.20)])
    lo2 = polyarea(y, z, [(.64,.40), (.80,.45), (.82,.25), (.60,.22)])
    f['intake'] = np.where(fr, np.minimum(lo, lo2), .5)
    # rear
    re = (x < -1.75)
    rz = .775+.035*np.clip((y-.45)/.4, 0, 1.3)**1.5
    f['tail'] = np.where(re, np.maximum(np.abs(z-rz)-.0085, y-.835), .5)
    f['rmesh'] = np.where(re, polyarea(y, z, [(-.1,.735), (.60,.735), (.76,.755), (.70,.60), (.52,.54), (-.1,.54)]), .5)
    # silver lower blade + orange pinstripe above it
    bl = polyarea(x, z, [(1.06,.115), (.98,.20), (.30,.225), (-.40,.265), (-.80,.30), (-.98,.23), (-1.0,.115)])
    f['blade'] = np.where((y > .5) & (V < 5), bl, .5)
    f['stripe'] = np.where((y > .5) & (V < 5), np.maximum(poly(x, z, [(.93,.222), (.30,.243), (-.36,.283)])-.0045, -1), .5)
    # panel gaps
    door = poly(x, z, [(.80,.24), (.86,.50), (.80,.72), (.74,.80)]); door = np.minimum(door, poly(x, z, [(-.30,.30), (-.50,.62), (-.62,.74), (-.68,.90)]))
    door = np.minimum(door, poly(x, z, [(.80,.245), (-.28,.30)]))
    g = np.where(side | ((V > 5.5) & (V < 7.4) & (x < .9) & (x > -.9)), door, .5)
    hood = poly(x, y, [(2.0,.42), (1.6,.55), (1.1,.60), (.78,.66)]); hood = np.minimum(hood, seg(x, y, (2.0,.42), (2.05,0)))
    g = np.minimum(g, np.where((V > 6) & (x > .7), hood, .5))
    deck = poly(x, y, [(-1.15,.55), (-1.6,.58), (-1.98,.60)]); deck = np.minimum(deck, seg(x, y, (-1.98,.60), (-2.03,0)))
    g = np.minimum(g, np.where((V > 6) & (x < -1.1), deck, .5))
    fas = poly(x, z, [(1.80,.56), (1.88,.40), (1.84,.10)]); g = np.minimum(g, np.where((y > .5) & (V < 5) & (x > 1.5), fas, .5))
    fas = poly(x, z, [(-1.78,.72), (-1.86,.5), (-1.80,.2)]); g = np.minimum(g, np.where((y > .5) & (V < 5) & (x < -1.5), fas, .5))
    f['gap'] = np.where(f['glass'] < .012, .5, g)
    # hood vents, two slashes each side echo the brand accent
    hv = np.minimum(polyarea(x, y, [(1.12,.30), (1.32,.38), (1.30,.44), (1.06,.37)]), .5)
    f['vent'] = np.where((V > 6) & (x > .9), hv, .5)
    f['t'] = y
    return f, N

def deform(S, f, N):
    d = np.zeros(S.shape[:2])
    d += -.050*sstep(.004, -.045, f['scoop'])
    d += -.065*sstep(.003, -.035, f['intake'])
    d += -.012*sstep(.002, -.012, f['lamp'])
    d += -.018*sstep(.002, -.025, f['rmesh'])
    d += -.022*sstep(.003, -.022, f['vent'])
    d += .010*sstep(.004, -.010, f['blade'])
    d += .011*np.exp(-(np.clip(f['arch'], 0, 1)/.030)**2)*(S[..., 1] > .5)   # rolled arch lip
    d += -.0025*sstep(.010, .002, f['glass'])*sstep(-.012, -.002, f['glass'])
    return S+N*d[..., None]

# ---------------------------------------------------------------- mesh helpers
def mesh(name, verts, faces, mats=(), smooth=True, coll=None, mi=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, q)) for q in faces]) if not isinstance(faces, np.ndarray) else _fast(me, verts, faces)
    for m in mats: me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index', np.asarray(mi, np.int32))
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    me.update(); ob = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(ob); return ob
def _fast(me, v, q):
    v = np.asarray(v, np.float32); q = np.asarray(q, np.int32); n, k = q.shape
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
    me.loops.add(n*k); me.loops.foreach_set('vertex_index', q.ravel())
    me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n*k, k, dtype=np.int32))
    me.update(calc_edges=True); me.validate()
def lathe(prof, n=96, closed=False):
    """profile [(r, y)] about the y axis"""
    p = np.array(prof, float); a = np.linspace(0, 2*np.pi, n, endpoint=False); m = len(p)
    v = np.stack([p[None, :, 0]*np.cos(a)[:, None], np.repeat(p[None, :, 1], n, 0), p[None, :, 0]*np.sin(a)[:, None]], -1).reshape(-1, 3)
    q = []; mm = m if closed else m-1
    for i in range(n):
        for j in range(mm): q.append((i*m+j, i*m+(j+1) % m, ((i+1) % n)*m+(j+1) % m, ((i+1) % n)*m+j))
    return v, np.array(q)
def prism(pts, axis_len, bevel=None):
    n = len(pts); v = [(p[0], 0, p[1]) for p in pts]+[(p[0], axis_len, p[1]) for p in pts]
    return v, [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, i+n, (i+1) % n+n, (i+1) % n) for i in range(n)]

# ---------------------------------------------------------------- materials
class NT:
    def __init__(s, name):
        s.m = bpy.data.materials.new(name)
        try: s.m.use_nodes = True
        except Exception: pass
        s.n = s.m.node_tree.nodes; s.l = s.m.node_tree.links; s.n.clear()
        s.out = s.n.new('ShaderNodeOutputMaterial')
    def add(s, t, **k):
        o = s.n.new(t)
        for a, b in k.items(): setattr(o, a, b)
        return o
    def link(s, a, b): s.l.new(a, b)
    def math(s, op, a, b=None, c=None):
        o = s.n.new('ShaderNodeMath'); o.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): o.inputs[i].default_value = v
            else: s.l.new(v, o.inputs[i])
        return o.outputs[0]
    def attr(s, name): o = s.n.new('ShaderNodeAttribute'); o.attribute_name = name; return o.outputs['Fac']
    def ramp(s, x, a, b, lo=0., hi=1.):
        o = s.n.new('ShaderNodeMapRange'); o.interpolation_type = 'SMOOTHSTEP'; s.l.new(x, o.inputs[0])
        for i, v in enumerate((a, b, lo, hi)): o.inputs[1+i].default_value = v
        return o.outputs[0]
    def mask(s, name, w=.0012, off=0.): return s.ramp(s.attr(name), off-w, off+w, 1., 0.)
    def mixf(s, f, a, b):                       # a*(1-f)+b*f
        o = s.n.new('ShaderNodeMix'); o.data_type = 'FLOAT'; s.l.new(f, o.inputs[0])
        for i, v in ((2, a), (3, b)):
            if isinstance(v, (int, float)): o.inputs[i].default_value = v
            else: s.l.new(v, o.inputs[i])
        return o.outputs[0]
    def mixc(s, f, a, b):
        o = s.n.new('ShaderNodeMix'); o.data_type = 'RGBA'; s.l.new(f, o.inputs[0])
        for i, v in ((6, a), (7, b)):
            if isinstance(v, tuple): o.inputs[i].default_value = (*v[:3], 1)
            else: s.l.new(v, o.inputs[i])
        return o.outputs[2]
def plain(kind):
    t = NT('X1_'+kind); b = t.add('ShaderNodeBsdfPrincipled'); t.link(b.outputs[0], t.out.inputs[0]); i = b.inputs
    if kind == 'Paint':
        lw = t.add('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .35
        t.link(t.mixc(lw.outputs['Facing'], (.012, .0125, .014), (.045, .048, .055)), i['Base Color']); i['Metallic'].default_value = .75; i['Roughness'].default_value = .30
        i['Coat Weight'].default_value = 1; i['Coat Roughness'].default_value = .012; i['Coat IOR'].default_value = 1.6
    else:
        i['Base Color'].default_value = (.003, .0032, .0036, 1); i['Roughness'].default_value = .02; i['IOR'].default_value = 1.75
    return t.m
def simple(name, col, metal=0., rough=.4, coat=0., emit=None, estr=0., bump=None):
    t = NT(name); b = t.add('ShaderNodeBsdfPrincipled'); t.link(b.outputs[0], t.out.inputs[0])
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .03
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = estr
    return t.m

def body_material():
    t = NT('X1_Body'); b = t.add('ShaderNodeBsdfPrincipled')
    val = {}
    for k, v in (('drl', 14.), ('fill', 1.5), ('acc', 14.), ('tail', 5.), ('stripe', .6), ('scan', 0.), ('scan_x', 9.), ('master', 1.)):
        o = t.add('ShaderNodeValue'); o.name = o.label = k; o.outputs[0].default_value = v; val[k] = o.outputs[0]
    G = t.math('MULTIPLY', t.mask('glass'), t.ramp(t.attr('rail'), -.0012, .0012)); gap = t.ramp(t.attr('gap'), .0016, .0032, 1., 0.)
    trim = t.math('MULTIPLY', t.ramp(t.attr('glass'), .0005, .0015), t.ramp(t.attr('glass'), .0065, .0075, 1., 0.))
    dark = t.math('MAXIMUM', t.mask('scoop'), t.math('MAXIMUM', t.mask('intake'), t.math('MAXIMUM', t.mask('rmesh'), t.mask('vent'))))
    lamp = t.mask('lamp'); blade = t.mask('blade')
    # reveal of the light line grows from the centre outwards
    tt = t.attr('t'); rev = t.math('LESS_THAN', tt, val['fill'])
    drl = t.math('MULTIPLY', t.mask('drl', .0008), rev); acc = t.mask('acc', .0008); tail = t.mask('tail', .001); st = t.mask('stripe', .0008)
    # paint: obsidian metallic flake under a deep clear coat
    lw = t.add('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .35
    col = t.mixc(lw.outputs['Facing'], (.012, .0125, .014), (.045, .048, .055))
    col = t.mixc(blade, col, (.62, .63, .65)); col = t.mixc(trim, col, (.75, .76, .78)); col = t.mixc(G, col, (.003, .0032, .0036))
    col = t.mixc(dark, col, (.006, .006, .0065)); col = t.mixc(lamp, col, (.004, .004, .0045)); col = t.mixc(gap, col, (.001, .001, .001))
    met = t.mixf(G, .75, 0.); met = t.mixf(t.math('MAXIMUM', blade, trim), met, 1.); met = t.mixf(t.math('MAXIMUM', dark, gap), met, 0.)
    ro = t.mixf(G, .30, .04); ro = t.mixf(t.math('MAXIMUM', blade, trim), ro, .24); ro = t.mixf(dark, ro, .5); ro = t.mixf(gap, ro, .9)
    coat = t.mixf(t.math('MAXIMUM', dark, t.math('MAXIMUM', gap, t.math('MAXIMUM', blade, trim))), 1., 0.)
    t.link(col, b.inputs['Base Color']); t.link(met, b.inputs['Metallic']); t.link(ro, b.inputs['Roughness']); t.link(coat, b.inputs['Coat Weight'])
    b.inputs['Coat Roughness'].default_value = .012; b.inputs['Coat IOR'].default_value = 1.6
    # emission
    white = (1., .93, .84)
    ec = t.mixc(tail, white, (1., .045, .008)); ec = t.mixc(st, ec, ORANGE)
    # a band of light that sweeps along the body lines (the "particles" of scene 2 follow it)
    geo = t.add('ShaderNodeAttribute'); geo.attribute_name = 'px'
    sx = t.math('ABSOLUTE', t.math('SUBTRACT', geo.outputs['Fac'], val['scan_x']))
    band = t.ramp(sx, 0., .55, 1., 0.); wire = t.mask('flow', .0010)
    sc = t.math('MULTIPLY', t.math('MULTIPLY', band, wire), val['scan']); ec = t.mixc(wire, ec, ORANGE)
    es = t.math('MULTIPLY', drl, val['drl'])
    es = t.math('MAXIMUM', es, t.math('MULTIPLY', acc, val['acc'])); es = t.math('MAXIMUM', es, t.math('MULTIPLY', tail, val['tail']))
    es = t.math('MAXIMUM', es, t.math('MULTIPLY', st, val['stripe'])); es = t.math('MAXIMUM', es, sc)
    t.link(ec, b.inputs['Emission Color']); t.link(t.math('MULTIPLY', es, val['master']), b.inputs['Emission Strength'])
    # gap relief
    bp = t.add('ShaderNodeBump'); bp.inputs['Strength'].default_value = .6; bp.inputs['Distance'].default_value = .004
    t.link(t.ramp(t.attr('gap'), .001, .007), bp.inputs['Height']); t.link(bp.outputs[0], b.inputs['Normal'])
    tr = t.add('ShaderNodeBsdfTransparent'); mx = t.add('ShaderNodeMixShader'); t.link(t.math('LESS_THAN', t.attr('arch'), 0.), mx.inputs[0])
    t.link(b.outputs[0], mx.inputs[1]); t.link(tr.outputs[0], mx.inputs[2]); t.link(mx.outputs[0], t.out.inputs[0])
    return t.m

# ---------------------------------------------------------------- car
def build(coll=None, hi=True):
    coll = coll or bpy.context.scene.collection
    S, U, V = surface(*( (900, 330) if hi else (600, 230) )); f, N = fields(S, U, V)
    if N[N.shape[0]//2, -1, 2] < 0: N = -N
    # flow lines for the light sweep: shoulder crease + canopy edge + sill
    f['flow'] = np.minimum(np.minimum(np.abs(metric(V-5.55, S)), np.abs(metric(V-6.35, S))), np.abs(metric(V-3.4, S)))-.0022
    f['px'] = S[..., 0].copy()
    S = deform(S, f, N); nu, nv = S.shape[:2]
    idx = np.arange(nu*nv).reshape(nu, nv); q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    keep = (f['arch'].reshape(-1)[q] > 0).any(1); q = q[keep]
    v = S.reshape(-1, 3); v2 = v*np.array([1, -1, 1]); n0 = len(v)
    qq = np.r_[q, q[:, ::-1]+n0]; vv = np.r_[v, v2]
    # weld the centre line so reflections run across it unbroken
    remap = np.arange(2*n0)
    for col in (0, nv-1): remap[idx[:, col]+n0] = idx[:, col]
    vv[idx[:, 0], 1] = 0; vv[idx[:, -1], 1] = 0; qq = remap[qq]
    M = {'body': body_material(), 'carbon': simple('X1_Carbon', (.012, .012, .013), 0, .35, .6), 'rubber': simple('X1_Rubber', (.012, .012, .012), 0, .72),
         'rim': simple('X1_Rim', (.05, .052, .056), 1., .26, .5), 'silver': simple('X1_Silver', (.72, .73, .75), 1., .2), 'disc': simple('X1_Disc', (.35, .35, .36), 1., .32),
         'orange': simple('X1_Orange', ORANGE, 0., .3, 1.), 'black': simple('X1_Black', (.004, .004, .004), 0, .8), 'glow': simple('X1_Glow', (0, 0, 0), 0, .5, 0, ORANGE, 5.)}
    root = bpy.data.objects.new('X1', None); coll.objects.link(root)
    det = np.full(S.shape[:2], .5)
    for k, a in f.items():
        if k in ('t', 'px', 'flow', 'glass'): continue
        det = np.minimum(det, a)
    det = np.minimum(det, np.minimum(np.where(f['glass'] > -.006, np.abs(f['glass']-.004), .5), f['flow']))
    dq = det.reshape(-1)[q].min(1) > .010; gq = f['glass'].reshape(-1)[q].max(1) < 0
    mi = np.where(dq, np.where(gq, 2, 1), 0); M['paint'] = plain('Paint'); M['glass'] = plain('Glass')
    print('detail faces %.1f%%' % (100*(mi == 0).mean()))
    body = mesh('X1_Body', vv, qq, [M['body'], M['paint'], M['glass']], True, coll, np.r_[mi, mi]); body.parent = root
    if (np.array(body.data.polygons[len(q)//2].normal) @ np.array(N.reshape(-1, 3)[q[len(q)//2, 0]])) < 0: body.data.flip_normals()
    for k, a in f.items():
        at = body.data.attributes.new(k, 'FLOAT', 'POINT'); at.data.foreach_set('value', np.r_[a.ravel(), a.ravel()].astype(np.float32))
    def child(o): o.parent = root; return o
    # arch liners: outer rim follows the painted surface, then turns in
    from scipy.interpolate import griddata
    ym = (S[..., 1] > .5) & (V < 6.9) & (V > 1.2)
    for cx, cz, r in ((WB_F, RW_F, ARCH_F), (WB_R, RW_R, ARCH_R)):
        near = ym & (np.abs(np.hypot(S[..., 0]-cx, S[..., 2]-cz)-r) < .06)
        a = np.linspace(-.72, np.pi+.72, 120); px, pz = cx+r*np.cos(a), cz+r*np.sin(a)
        ye = griddata(np.c_[S[near][:, 0], S[near][:, 2]], S[near][:, 1], (px, pz), 'linear')
        ok = ~np.isnan(ye); ye = np.interp(a, a[ok], ye[ok])
        for s in (1, -1):
            rows = [np.c_[px, s*(ye+.0005), pz], np.c_[cx+(r-.005)*np.cos(a), s*(ye-.004), cz+(r-.005)*np.sin(a)], np.c_[cx+(r-.004)*np.cos(a), s*(ye-.05), cz+(r-.004)*np.sin(a)],
                    np.c_[cx+(r-.002)*np.cos(a), s*(ye-.06), cz+(r-.002)*np.sin(a)], np.c_[cx+(r-.002)*np.cos(a), 0*ye+s*.55, cz+(r-.002)*np.sin(a)], np.c_[cx+.0*np.cos(a), 0*ye+s*.54, cz+0*a]]
            n = len(a); vs = np.concatenate(rows); fs = [(j*n+i, j*n+i+1, (j+1)*n+i+1, (j+1)*n+i) for j in range(5) for i in range(n-1)]
            child(mesh('liner', vs, np.array(fs), [M['carbon'], M['black']], True, coll, [0 if j < 2 else 1 for j in range(5) for i in range(n-1)]))
    # front splitter, side skirts, diffuser
    def slab(outline, z0, z1, mat, name):
        n = len(outline); vs = [(x, y, z0) for x, y in outline]+[(x, y, z1) for x, y in outline]
        o = child(mesh(name, vs, [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)], [mat], False, coll))
        m = o.modifiers.new('b', 'BEVEL'); m.width = .004; m.segments = 2; return o
    yy = np.linspace(-.86, .86, 41); slab([(2.235-.44*(abs(y)/.9)**2.6, y) for y in yy]+[(1.80, .80), (1.80, -.80)], .098, .116, M['carbon'], 'splitter')
    for s in (1, -1):
        slab([(.98, s*.90), (.90, s*.985), (-.86, s*1.0), (-.95, s*.90)][::s], .092, .106, M['carbon'], 'skirt')
        for y in (.14, .34, .54):
            vs, fs = prism([(-1.60, .12), (-1.93, .15), (-2.02, .32), (-1.70, .24)], .006); o = child(mesh('fin', vs, fs, [M['carbon']], False, coll)); o.location.y = s*y
        # camera pods instead of mirrors
        u = np.linspace(0, 1, 14); th = np.linspace(0, 2*np.pi, 20, endpoint=False)
        rr_ = np.sqrt(np.clip(1-(2*u-1)**2, 0, 1))**.7
        vs = [(.66-.20*uu, s*(.945)+.026*r_*np.cos(t_)*s, .885+.017*r_*np.sin(t_)) for uu, r_ in zip(u, rr_) for t_ in th]
        fs = [(i*20+j, i*20+(j+1) % 20, (i+1)*20+(j+1) % 20, (i+1)*20+j) for i in range(13) for j in range(20)]
        child(mesh('pod', vs, np.array(fs), [M['carbon']], True, coll))
        vs, fs = prism([(.60, .0), (.52, .0), (.53, .012), (.60, .010)], .20)
        o = child(mesh('podarm', [(x+0*y, s*(.75+y), 0.815+z+.33*y) for x, y, z in vs], fs, [M['carbon']], False, coll))
    # deployable rear blade
    ys = np.linspace(-.72, .72, 31); vs = []; 
    prof = [(-1.98, .0), (-2.08, .012), (-2.20, .016), (-2.29, .008), (-2.20, .004), (-2.08, -.002)]
    for y in ys: vs += [(x+.10*(abs(y)/.8)**2.4, y, .945+z-.03*(abs(y)/.72)**6) for x, z in prof]
    fs = [(i*6+j, i*6+(j+1) % 6, (i+1)*6+(j+1) % 6, (i+1)*6+j) for i in range(30) for j in range(6)]
    wing = child(mesh('wing', vs, np.array(fs), [M['carbon']], True, coll))
    for s in (1, -1):
        vs, fs2 = prism([(-2.04, .84), (-2.12, .84), (-2.16, .953), (-2.08, .953)], .014); o = child(mesh('strut', vs, fs2, [M['carbon']], False, coll)); o.location.y = s*.40-.007
    # wheels
    wheels = []
    for name, cx, R, W, y0 in (('F', WB_F, RW_F, .245, .965), ('R', WB_R, RW_R, .305, .992)):
        for s in (1, -1):
            hub = bpy.data.objects.new(f'hub{name}{s}', None); coll.objects.link(hub); hub.parent = root; hub.location = (cx, s*y0, R)
            if s < 0: hub.rotation_euler = (0, 0, math.pi)
            spin = bpy.data.objects.new(f'spin{name}{s}', None); coll.objects.link(spin); spin.parent = hub; wheels.append((spin, R, s))
            Rr = R-.062                                             # rim radius: low-profile tyre
            tp = [(Rr-.012, -.020), (Rr+.012, -.004), (R-.030, 0.0), (R-.012, -.012), (R-.003, -.030), (R, -.060)]
            for g in (.075, .125, .175): tp += [(R, -g+.006), (R-.007, -g+.004), (R-.007, -g-.004), (R, -g-.006)]
            tp += [(R, -W+.05), (R-.006, -W+.02), (R-.03, -W), (Rr, -W+.01)]
            vs, fs = lathe(tp, 128); tyre = mesh('tyre', vs, fs, [M['rubber']], True, coll); tyre.parent = spin
            rp = [(Rr-.004, -.012), (Rr+.004, -.008), (Rr+.004, -.018), (Rr-.010, -.024), (Rr-.022, -.06), (Rr-.026, -.12), (Rr-.022, -W+.02)]
            vs, fs = lathe(rp, 128); o = mesh('barrel', vs, fs, [M['rim'], M['silver']], True, coll, [1 if (i % 6) < 2 else 0 for i in range(len(fs))]); o.parent = spin
            # turbine rim: 10 swept blades, machined face
            vs, fs, mi = [], [], []
            for b in range(10):
                a0 = 2*np.pi*b/10; ns = 12
                for i in range(ns+1):
                    r = .045+(Rr-.012-.045)*i/ns; sw = .34*(i/ns)**1.5; w = .017+.011*(1-i/ns)+.016*(i/ns)**5; dep = -.030-.030*math.sin(math.pi*min(1, (i/ns)*1.02))*0.9-.004
                    ca, sa = math.cos(a0+sw), math.sin(a0+sw); base = np.array([r*ca, 0, r*sa]); tn = np.array([-sa, 0, ca])
                    for off, dy in ((-w, -.010), (-w+.005, 0), (w-.005, 0), (w, -.010), (w*.7, -.040), (-w*.7, -.040)):
                        p = base+tn*off; vs.append((p[0], dep+dy, p[2]))
                o0 = b*(ns+1)*6
                for i in range(ns):
                    for j in range(6):
                        fs.append((o0+i*6+j, o0+i*6+(j+1) % 6, o0+(i+1)*6+(j+1) % 6, o0+(i+1)*6+j)); mi.append(1 if j == 1 else 0)
            o = mesh('spokes', vs, np.array(fs), [M['rim'], M['silver']], False, coll, mi); o.parent = spin
            vs, fs = lathe([(0, -.018), (.030, -.018), (.034, -.022), (.036, -.03), (.062, -.040), (.066, -.075)], 48); o = mesh('cap', vs, fs, [M['rim']], True, coll); o.parent = spin
            vs, fs = lathe([(.036, -.0215), (.040, -.0215), (.040, -.030)], 48); o = mesh('ring', vs, fs, [M['orange']], True, coll); o.parent = spin
            vs, fs = lathe([(.07, -.105), (R*.62, -.105), (R*.62, -.137), (.07, -.137)], 96); o = mesh('disc', vs, fs, [M['disc']], False, coll); o.parent = spin
            # caliper (does not spin)
            a = np.linspace(-.45, .45, 14)+(math.pi if name == 'F' else 0)*(1 if s > 0 else 1); r0, r1 = R*.44, R*.665
            sec = [(r0, -.080), (r1, -.080), (r1, -.160), (r0, -.160)]; vs = [(r*math.cos(t_), y, r*math.sin(t_)) for t_ in a for r, y in sec]
            fs = [(i*4+j, i*4+(j+1) % 4, (i+1)*4+(j+1) % 4, (i+1)*4+j) for i in range(13) for j in range(4)]+[(0, 1, 2, 3), (55, 54, 53, 52)]
            o = mesh('caliper', vs, fs, [M['orange']], False, coll); o.parent = hub
            m = o.modifiers.new('b', 'BEVEL'); m.width = .006; m.segments = 2
    # badges: symbol on the nose, wordmark on the tail
    for (tx, sz, loc, rot) in (('V\u00c9RYON', .085, (-2.262, 0, .640), (math.radians(90), 0, math.radians(-90))),):
        cu = bpy.data.curves.new('wm', 'FONT'); cu.body = tx; cu.size = sz; cu.extrude = .004; cu.align_x = 'CENTER'; cu.space_character = 1.45
        cu.font = bpy.data.fonts.load(FONT); cu.materials.append(M['silver']); o = bpy.data.objects.new('wm', cu); coll.objects.link(o); o.location = loc; o.rotation_euler = rot; o.parent = root
    # floor
    slab([(1.0, .80), (-1.0, .80), (-1.0, -.80), (1.0, -.80)], .10, .11, M['black'], 'floor')
    return root, wheels, M, body

def lights(M): return {n.name: n.outputs[0] for n in M['body'].node_tree.nodes if n.type == 'VALUE'}
