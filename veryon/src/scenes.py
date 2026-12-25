"""VERYON film - five sets, eleven shots. Usage: scenes.py SHOT f0 f1 step outdir [scale] [samples]"""
import bpy, sys, os, math, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import car
from car import ORANGE, simple, mesh, NT
from mathutils import Vector, Quaternion
ASSETS = os.environ.get('VERYON_ASSETS', '/tmp/claude-0/s/545103327776/scratchpad/assets')
SHOTS = {'1a': (20, 83), '1b': (84, 143), '2a': (144, 205), '2b': (206, 237), '2c': (238, 287), '3a': (288, 329), '3b': (330, 365),
         '3c': (366, 400), '3d': (401, 455), '4a': (456, 519), '4b': (520, 651), '5': (652, 839)}
WARM = (1., .93, .84)
def ss(a, b, x): t = min(1, max(0, (x-a)/(b-a))); return t*t*(3-2*t)
def lerp(a, b, t): return a+(b-a)*t
def vl(a, b, t): return tuple(lerp(p, q, t) for p, q in zip(a, b))
def shake(f, amp, s=0): return amp*(math.sin(f*.61+s)+.6*math.sin(f*1.13+2*s+1)+.35*math.sin(f*2.07+3*s))/1.95

scn = None
def reset():
    global scn
    bpy.ops.wm.read_factory_settings(use_empty=True); scn = bpy.context.scene
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    w = bpy.data.worlds.new('W'); scn.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
    c = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', c); scn.collection.objects.link(o); scn.camera = o; c.clip_end = 20000; c.clip_start = .02
    return o
def world(col, s=1.): b = scn.world.node_tree.nodes['Background']; b.inputs[0].default_value = (*col, 1); b.inputs[1].default_value = s
def area(name, loc, tgt, sx, sy, p, col=(1, 1, 1), spread=None, parent=None):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = p; l.color = col
    if spread: l.spread = spread
    o = bpy.data.objects.new(name, l); scn.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if parent: o.parent = parent
    return o
def emis(name, col, s, sampled=True):
    t = NT(name); e = t.add('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = s; t.link(e.outputs[0], t.out.inputs[0])
    if not sampled: t.m.cycles.emission_sampling = 'NONE'
    return t.m
def boxes(name, bs, mats, mi=None):
    """merged boxes (x0,x1,y0,y1,z0,z1)"""
    v, f = [], []; Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    for i, (a, b, c, d, e, g) in enumerate(bs):
        v += [(x, y, z) for x in (a, b) for y in (c, d) for z in (e, g)]; f += [tuple(8*i+k for k in q) for q in Q]
    return mesh(name, v, np.array(f), mats, False, None, None if mi is None else np.repeat(mi, 6))

DOF = False      # tested: at this sample count depth of field costs more in shimmer than it gives
class Rig:
    """collects per-frame values and bakes them as linear keys (so motion blur is exact)"""
    def __init__(s, cam): s.cam = cam; s.q = None
    def look(s, f, pos, tgt, lens, focus=None, fst=None, roll=0.):
        c = s.cam; c.location = pos; q = (Vector(tgt)-Vector(pos)).to_track_quat('-Z', 'Y')
        if roll: q = q @ Quaternion((0, 0, 1), roll)
        if s.q and s.q.dot(q) < 0: q.negate()
        s.q = q.copy(); c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = q; c.data.lens = lens
        for p in ('location', 'rotation_quaternion'): c.keyframe_insert(p, frame=f)
        c.data.keyframe_insert('lens', frame=f)
        if fst and DOF:
            d = c.data.dof; d.use_dof = True; d.aperture_fstop = fst; d.focus_distance = focus if isinstance(focus, (int, float)) else (Vector(focus)-Vector(pos)).length
            d.keyframe_insert('focus_distance', frame=f)
    def val(s, sock, v, f): sock.default_value = v; sock.keyframe_insert('default_value', frame=f)
    def en(s, o, v, f): o.data.energy = v; o.data.keyframe_insert('energy', frame=f)
    def loc(s, o, v, f): o.location = v; o.keyframe_insert('location', frame=f)

def headlights(root, p, ang=38):
    for y in (.66, -.66):
        l = bpy.data.lights.new('head', 'SPOT'); l.energy = p; l.spot_size = math.radians(ang); l.spot_blend = .9; l.shadow_soft_size = .05; l.color = WARM
        o = bpy.data.objects.new('head', l); scn.collection.objects.link(o); o.parent = root; o.location = (2.32, y, .50); o.rotation_euler = Vector((-1, -.10*y, .075)).to_track_quat('Z', 'Y').to_euler()
def add_car(hi=True):
    root, wheels, M, body = car.build(hi=hi); L = car.lights(M)
    for m in M.values():                                    # matte used to place titles behind the car
        nt = m.node_tree; a = nt.nodes.new('ShaderNodeOutputAOV'); a.aov_name = 'car'; a.inputs['Value'].default_value = 1
    return root, wheels, M, L, body
def drive(rig, root, wheels, f, x, y=0, z=0, yaw=0, pitch=0, dist=None):
    root.location = (x, y, z); root.rotation_euler = (0, pitch, yaw); root.keyframe_insert('location', frame=f); root.keyframe_insert('rotation_euler', frame=f)
    for sp, R, s in wheels:
        sp.rotation_euler = (0, s*((x if dist is None else dist)/R), 0); sp.keyframe_insert('rotation_euler', frame=f)

# ================================================================ SET 1 / 2
def light_lines(rows, n, seed):
    """streaks of light riding just above the body; returns updater(frame)"""
    S, U, V = car.surface(420, 171); f_, N = car.fields(S, U, V)
    if N[210, -1, 2] < 0: N = -N
    r = np.random.default_rng(seed); k = 9
    rowv = r.choice(rows, n)+r.normal(0, .16, n); off = .012+r.gamma(1.6, .022, n); sp = r.uniform(.55, 1.25, n); ph = r.uniform(0, 1, n); ln = r.uniform(.012, .05, n); th = r.uniform(.0009, .0024, n); sd = r.choice([1, -1], n)
    fs = [];
    for i in range(n):
        for j in range(k-1):
            for q in range(3): a = i*k*3+j*3; fs.append((a+q, a+(q+1) % 3, a+3+(q+1) % 3, a+3+q))
    ob = mesh('streaks', np.zeros((n*k*3, 3)), np.array(fs), [emis('streak', (1, .30, .05), 26, False)], False)
    def upd(t, gain=1.):
        g = (1.12-((ph+t*sp*.42) % 1.24))                       # travels nose -> tail
        u = g[:, None]*-1+1.0+np.linspace(0, 1, k)[None]*ln[:, None]*-1
        ui = np.clip(u, 0.02, .98)*419; vi = np.clip(rowv+.12*np.sin(u*9+ph[:, None]*6).mean(1), .5, 9.7)*17.0
        iu = ui.astype(int); fu = ui-iu; iv = np.repeat(vi.astype(int)[:, None], k, 1)
        P = S[iu, iv]*(1-fu)[..., None]+S[np.minimum(iu+1, 419), iv]*fu[..., None]; NN = N[iu, iv]; P = P+NN*(off*(1+.5*np.sin(ph*50)))[:, None, None]
        P[..., 1] *= sd[:, None]; w = np.sin(np.linspace(0, np.pi, k))[None]*th[:, None]*gain; w = np.where((u > .97) | (u < .03), 0, w)
        out = []
        for q in range(3): a = q*2.0944; out.append(P+np.stack([0*w, w*math.cos(a), w*math.sin(a)], -1))
        ob.data.vertices.foreach_set('co', np.stack(out, 2).reshape(-1).astype(np.float32)); ob.data.update()
    return ob, upd

def set_1(shot):
    cam = reset(); rig = Rig(cam); root, wheels, M, L, body = add_car(); hooks = []
    fl = mesh('floor', [(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], np.array([(0, 1, 2, 3)]), [simple('fl', (.004, .004, .0045), 0, .12, 0)], False)
    f0, f1 = SHOTS[shot]
    if shot == '1a':
        rim = area('rim', (-.2, .4, 3.1), (0, -.1, .6), 5.4, .16, 0, (.82, .9, 1)); rim2 = area('rim2', (0, -5.2, 1.0), (0, 0, .7), 6., .05, 0, (.8, .88, 1))
        sp = area('spark', (0, 0, 0), (0, 0, -1), .55, .22, 0, ORANGE)
        L['master'].default_value = 0
        for f in range(f0-2, f1+3):
            t = (f-24)/(f1-24); e = ss(-.05, 1.02, t)
            pos = vl((-3.9, -3.2, 1.12), (1.9, -3.55, .74), e); tg = vl((-1.2, -.55, .80), (1.25, -.35, .64), e)
            rig.look(f, pos, tg, lerp(56, 47, e), vl((-1.35, -.95, .85), (1.5, -.9, .68), e), 2.8)
            fl_ = math.exp(-max(0, f-24)/5.)*(f >= 24)
            sx = lerp(-1.9, 3.1, ss(0, 1, t)); sp.location = (sx, -1.25-.15*math.sin(t*3), 1.75); sp.rotation_euler = (Vector((sx+.1, -.75, .72))-Vector(sp.location)).to_track_quat('-Z', 'Y').to_euler()
            sp.keyframe_insert('location', frame=f); sp.keyframe_insert('rotation_euler', frame=f)
            h = lerp(.22, .028, ss(35, 46, f)); sp.data.size_y = h; sp.data.keyframe_insert('size_y', frame=f)      # a blade, not a panel, once it crosses the glass
            rig.en(sp, 13*ss(23.5, 25, f)*(.6+2.6*fl_)*(h/.22)**.55, f); rig.en(rim, 150*ss(26, 62, f), f); rig.en(rim2, 46*ss(38, 74, f), f)
    else:
        area('rim', (.5, 0, 3.4), (.8, 0, .5), 4.6, .22, 46, (.82, .9, 1)); a = area('sideL', (1.5, 5, 1.6), (1.6, 0, .5), 4, .10, 26, (.82, .9, 1)); area('sideR', (1.5, -5, 1.3), (1.6, 0, .5), 4, .10, 20, ORANGE)
        for f in range(f0-2, f1+3):
            t = (f-f0)/(f1-f0); e = t*.75+.25*ss(0, 1, t)
            rig.look(f, vl((6.0, -1.25, .40), (5.15, -.35, .44), e), vl((1.9, -.02, .90), (1.9, 0, .93), e), lerp(47, 50, e), (2.0, 0, .5), 3.5)
            rig.val(L['master'], 1, f); rig.val(L['fill'], lerp(-.02, .86, ss(88, 108, f)), f); rig.val(L['drl'], 9+16*math.exp(-abs(f-109)/3.), f)
            on = 1 if f >= 112 else 0; rig.val(L['acc'], on*(11+30*math.exp(-max(0, f-112)/4.))+190*ss(135, 143, f)**2, f); rig.val(L['stripe'], .0, f)
    return cam, hooks

def set_2(shot):
    cam = reset(); rig = Rig(cam); root, wheels, M, L, body = add_car(); f0, f1 = SHOTS[shot]
    black = simple('mono', (.012, .012, .013), 0, .32); lit = emis('slit', (.85, .92, 1), 5., False); org = emis('oslit', ORANGE, 5., False)
    t = NT('floor2'); b = t.add('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (.008, .008, .009, 1); n = t.add('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .9
    t.link(t.ramp(n.outputs[0], .3, .7, .07, .20), b.inputs['Roughness']); t.link(b.outputs[0], t.out.inputs[0])
    mesh('floor', [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], np.array([(0, 1, 2, 3)]), [t.m], False)
    # colonnade of monoliths, one slit of light in every gap, every sixth one is orange
    N = 44; vs, fs, mi = [], [], []
    def rbox(a, r0, r1, w, z0, z1, m):
        o = len(vs); c, s = math.cos(a), math.sin(a)
        for r in (r0, r1):
            for y in (-w/2, w/2):
                for z in (z0, z1): vs.append((r*c-y*s, r*s+y*c, z))
        for q in [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]: fs.append(tuple(o+k for k in q)); mi.append(m)
    for i in range(N):
        a = 2*math.pi*i/N; h = 7.5+1.6*math.sin(i*1.7); rbox(a, 15, 17.5, 1.45, 0, h, 0)
        a += math.pi/N; rbox(a, 17.4, 17.45, .07, 0, 9, 2 if i % 6 == 0 else 1)
    mesh('colonnade', vs, np.array(fs), [black, lit, org], False, None, mi)
    # ceiling: long blades of light, the classic car studio reflection, here split in three
    area('c0', (0, 0, 5.0), (0, 0, 0), 6.4, .95, 460, (.93, .96, 1)); area('c1', (0, 2.6, 4.6), (0, .2, .4), 6.8, .22, 120, (.93, .96, 1)); area('c2', (0, -2.6, 4.6), (0, -.2, .4), 6.8, .22, 120, (.93, .96, 1))
    area('s1', (0, 8, 1.7), (0, 0, .6), 9, .30, 150, (.8, .88, 1)); area('s2', (0, -8, 1.7), (0, 0, .6), 9, .30, 150, (.8, .88, 1)); area('o1', (-7.5, 0, 1.1), (0, 0, .6), 5, .22, 90, ORANGE).visible_glossy = True; area('f1', (8, 0, 2.2), (0, 0, .6), 3, .3, 70, (.9, .95, 1))
    world((.0025, .003, .004))
    st, upd = light_lines([3.2, 3.6, 5.4, 5.8, 6.3, 6.9, 7.6], 230, 3); hooks = [lambda f: upd((f-150)/24*.55, ss(150, 166, f)*(.6 if shot == '2b' else 1))]
    L['acc'].default_value = 12; L['drl'].default_value = 11
    for f in range(f0-2, f1+3):
        t = (f-f0)/(f1-f0); rig.val(L['scan'], 9, f); rig.val(L['scan_x'], 3.2-((f-150)*.115) % 6.6, f)
        if shot == '2a':
            th = math.radians(lerp(-14, -74, t*.8+.2*ss(0, 1, t))); R = lerp(6.4, 7.3, t)
            rig.look(f, (R*math.cos(th), R*math.sin(th), lerp(.62, 1.25, t)), (lerp(.35, 0, t), 0, lerp(.62, .66, t)), lerp(40, 44, t), 5.0, 5.6)
        elif shot == '2b':
            rig.look(f, vl((3.05, -2.55, .52), (2.35, -2.85, .74), t), vl((1.62, -.95, .46), (1.18, -.9, .52), t), 48, vl((1.62, -1.0, .46), (1.3, -1.0, .52), t), 2.2)
        else:
            th = math.radians(lerp(-128, -166, t*.85+.15*ss(0, 1, t))); R = lerp(6.3, 7.2, t)
            rig.look(f, (R*math.cos(th), R*math.sin(th), lerp(1.25, 1.65, t)), (-.1, 0, lerp(1.12, 1.24, t)), 38, 6.0, 5.6)
    return cam, hooks

# ================================================================ SET 3  night megacity
def set_3(shot):
    cam = reset(); rig = Rig(cam); root, wheels, M, L, body = add_car(False); f0, f1 = SHOTS[shot]; r = np.random.default_rng(4); headlights(root, 260)
    V = 2.35                                                   # metres per frame, about 200 km/h
    X = lambda f: (f-288)*V
    TUN = X(396) if shot != '3c' else X(450)                                               # tunnel mouth
    # road
    t = NT('asphalt'); b = t.add('ShaderNodeBsdfPrincipled'); g = t.add('ShaderNodeNewGeometry'); sep = t.add('ShaderNodeSeparateXYZ'); t.link(g.outputs['Position'], sep.inputs[0]); px, py = sep.outputs[0], sep.outputs[1]
    n = t.add('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .35; n.inputs['Detail'].default_value = 4; t.link(g.outputs['Position'], n.inputs['Vector'])
    dash = t.math('MULTIPLY', t.math('LESS_THAN', t.math('ABSOLUTE', t.math('SUBTRACT', t.math('ABSOLUTE', py), 1.9)), .07), t.math('LESS_THAN', t.math('FRACT', t.math('DIVIDE', px, 9.)), .42))
    edge = t.math('LESS_THAN', t.math('ABSOLUTE', t.math('SUBTRACT', t.math('ABSOLUTE', py), 5.6)), .08); mk = t.math('MAXIMUM', dash, edge)
    t.link(t.mixc(mk, (.014, .0145, .016), (.7, .7, .7)), b.inputs['Base Color']); t.link(t.ramp(n.outputs[0], .35, .65, .06, .30), b.inputs['Roughness']); t.link(b.outputs[0], t.out.inputs[0])
    x0, x1 = -160, TUN+520
    mesh('road', [(x0, -30, 0), (x1, -30, 0), (x1, 30, 0), (x0, 30, 0)], np.array([(0, 1, 2, 3)]), [t.m], False)
    conc = simple('conc', (.035, .036, .04), 0, .42); wl = emis('barW', (.80, .90, 1), 7, False); ol = emis('barO', ORANGE, 9, False)
    bs, mi = [], []
    for x in np.arange(x0, TUN, 6.):
        for y in (-6.6, 6.6): bs.append((x, x+6, y-.2, y+.2, 0, .62)); mi.append(0); bs.append((x+.4, x+4.2, y-.215*np.sign(-y)-.02 if False else y-(.22 if y > 0 else -.20), y-(.20 if y > 0 else -.22), .44, .50)); mi.append(1 if y > 0 else 2)
    boxes('barrier', bs, [conc, wl, ol], mi)
    # megastructure: leaning V portals, straight from the brand symbol
    vs, fs, mi = [], [], []
    def beam(p, q, w, d, m):                                    # beam between two (y,z) points, d deep along x
        o = len(vs); p, q = np.array(p, float), np.array(q, float); u = (q-p)/np.linalg.norm(q-p); nrm = np.array([-u[1], u[0]])*w/2
        for x in (beam.x-d/2, beam.x+d/2):
            for c in (p+nrm, p-nrm, q-nrm, q+nrm): vs.append((x, c[0], c[1]))
        for z in [(0, 1, 2, 3), (7, 6, 5, 4)]+[(i, i+4, (i+1) % 4+4, (i+1) % 4) for i in range(4)]: fs.append(tuple(o+k for k in z)); mi.append(m)
    pl = []
    for i, x in enumerate(np.arange(x0+10, TUN-4, 34.)):
        beam.x = x
        for s in (1, -1): beam((s*9.5, 0), (s*15, 21), 1.7, 2.6, 0); beam((s*15, 21), (0, 13.5), 1.5, 2.6, 0); beam((s*14.0, 19.7), (s*.8, 13.0), .10, .5, 1 if i % 3 else 2)
        pl.append(x)
    mesh('portals', vs, np.array(fs), [conc, emis('pW', (.85, .93, 1), 16, True), emis('pO', ORANGE, 16, True)], False, None, mi)
    # towers with lit windows
    t = NT('tower'); b = t.add('ShaderNodeBsdfPrincipled'); g = t.add('ShaderNodeNewGeometry'); sep = t.add('ShaderNodeSeparateXYZ'); t.link(g.outputs['Position'], sep.inputs[0])
    u = t.math('DIVIDE', t.math('ADD', sep.outputs[0], sep.outputs[1]), 1.15); w = t.math('DIVIDE', sep.outputs[2], 2.7)
    cb = t.add('ShaderNodeCombineXYZ'); t.link(t.math('FLOOR', u), cb.inputs[0]); t.link(t.math('FLOOR', w), cb.inputs[1]); wn = t.add('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'; t.link(cb.outputs[0], wn.inputs['Vector'])
    fr = t.math('MULTIPLY', t.math('LESS_THAN', t.math('ABSOLUTE', t.math('SUBTRACT', t.math('FRACT', u), .5)), .40), t.math('LESS_THAN', t.math('ABSOLUTE', t.math('SUBTRACT', t.math('FRACT', w), .5)), .28))
    n2 = t.add('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = .035; t.link(g.outputs['Position'], n2.inputs['Vector'])
    on = t.math('GREATER_THAN', t.math('ADD', wn.outputs['Value'], n2.outputs[0]), 1.15)
    sepc = t.add('ShaderNodeSeparateColor'); t.link(wn.outputs['Color'], sepc.inputs[0]); ec = t.mixc(t.math('GREATER_THAN', sepc.outputs[1], .72), (.62, .78, 1), (1, .50, .20))
    b.inputs['Base Color'].default_value = (.010, .011, .014, 1); b.inputs['Roughness'].default_value = .18; t.link(ec, b.inputs['Emission Color'])
    t.link(t.math('MULTIPLY', t.math('MULTIPLY', fr, on), t.math('MULTIPLY', sepc.outputs[2], 1.1)), b.inputs['Emission Strength']); t.link(b.outputs[0], t.out.inputs[0]); t.m.cycles.emission_sampling = 'NONE'
    bs = []
    for side in (1, -1):
        for row, (y0, h0) in enumerate(((40, 40), (80, 95), (140, 165))):
            x = x0-60
            while x < TUN+60+row*200:
                w_ = r.uniform(16, 34)+row*8; d = r.uniform(18, 30); h = h0*r.uniform(.55, 1.6); y = side*(y0+r.uniform(0, 14)); bs.append((x, x+w_, min(y, y+side*d), max(y, y+side*d), 0, h)); x += w_+r.uniform(5, 26)
    # the wall the tunnel goes through
    boxes('towers', bs, [t.m]); boxes('portal wall', [(TUN, TUN+12, -60, -8.2, 0, 46), (TUN, TUN+12, 8.2, 60, 0, 46), (TUN, TUN+12, -8.2, 8.2, 7.4, 46)], [conc])
    # tunnel: hexagonal ribs of light
    hx = [(-7.6, 0), (-8.2, 3.4), (-4.6, 7.0), (4.6, 7.0), (8.2, 3.4), (7.6, 0)]; TL = 500
    v = [(x, y, z) for x in (TUN, TUN+TL) for y, z in hx]; mesh('tunnel', v, np.array([(i, i+1, i+7, i+6) for i in range(5)]), [simple('twall', (.05, .052, .058), 0, .22)], False)
    vs, fs, mi = [], [], []
    for i, x in enumerate(np.arange(TUN+3, TUN+TL, 7.)):
        beam.x = x
        for a, c in zip(hx[:-1], hx[1:]): beam(np.array(a)*.985, np.array(c)*.985, .13, .20, 1 if i % 5 == 0 else 0)
    mesh('ribs', vs, np.array(fs), [emis('rW', (.88, .94, 1), 7.5, True), emis('rO', ORANGE, 13, True)], False, None, mi)
    exitx = X(474)+30; mesh('exit', [(exitx, y, z) for y, z in hx], [tuple(range(6))], [emis('exit', (1, .80, .60), 26, True)], False)
    # opposing traffic drawn as trails
    vs, fs, mi = [], [], []; bs, m2 = [], []
    for i in range(70):
        y = r.choice([-11.2, -14.2, 10.6, 13.6])+r.uniform(-.3, .3); x = r.uniform(x0, TUN); l = r.uniform(7, 24)
        for dy in (-.7, .7): bs.append((x, x+l, y+dy-.03, y+dy+.03, .62, .69)); m2.append(0 if y > 0 else 1)
    boxes('trails', bs, [emis('tw', (1, .92, .8), 10, False), emis('tr', (1, .06, .01), 9, False)], m2)
    world((.010, .015, .030), .55)
    key = area('key', (0, 0, 4.6), (0, 0, 0), 5.5, .5, 60, (.85, .92, 1), parent=root); fl = area('flank', (.2, -4.6, 2.5), (0, 0, .55), 6.5, .16, 60, (.85, .92, 1), parent=root); area('kick', (-5.5, 0, 2.0), (0, 0, .5), 2.5, .4, 26, ORANGE, parent=root)
    L['stripe'].default_value = 3.; L['tail'].default_value = 7
    for f in range(f0-2, f1+3):
        t = (f-f0)/(f1-f0); x = X(f); drive(rig, root, wheels, f, x, 0, 0, shake(f*.18, .004), 0)
        puls = .35+1.5*max(0, 1-min(abs(x-p) for p in pl)/11.) if x < TUN else .9; rig.en(fl, 75*(.6+.6*puls) if shot in ('3a', '3b') else 20*puls, f); rig.en(key, (62 if shot != '3c' else 260)*puls, f)
        sy, sz = shake(f, .016), shake(f, .014, 2)
        if shot == '3a':
            q = lerp(-3.2, 1.3, ss(0, 1, t)*.6+t*.4); rig.look(f, (x+q, -5.75+sy, .62+sz), (x+lerp(-.9, .45, t), 0, .72+sz*.6), lerp(27, 30, t), roll=.02)
        elif shot == '3b':
            rig.look(f, (x+lerp(7.4, 5.0, t), lerp(-2.0, -.9, t)+sy, .34+sz), (x+.9, .05, .74), lerp(38, 34, t), roll=-.035)
        elif shot == '3c':
            rig.look(f, (x+lerp(-13, 1.5, t*.7+.3*ss(0, 1, t)), lerp(-8, -4.2, t), lerp(11.8, 8.4, t)), (x+lerp(5.2, 2.4, t), 0, 0), 27, roll=lerp(.08, -.03, t))
        else:
            rig.look(f, (x-lerp(5.6, 7.8, ss(0, 1, t)), lerp(1.5, .0, ss(0, .8, t))+sy, lerp(.72, 1.55, ss(0, 1, t))+sz), (x+6, 0, lerp(1.4, 2.25, ss(0, .8, t))), lerp(22, 25, t), roll=lerp(.05, 0, t))
    return cam, []

# ================================================================ SET 4  dawn viaduct
WARMF, COOLF = (2.35, 1.16, .50), (.235, .315, .47)
class NX(NT):                                                # node helper working on an existing tree
    def __init__(s, tree): s.n, s.l = tree.nodes, tree.links
    def v3(s, op, a, b=None, k=None):
        o = s.n.new('ShaderNodeVectorMath'); o.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, tuple): o.inputs[i].default_value = v
            else: s.l.new(v, o.inputs[i])
        if k is not None:
            if isinstance(k, (int, float)): o.inputs['Scale'].default_value = k
            else: s.l.new(k, o.inputs['Scale'])
        return o.outputs['Value' if op == 'DOT_PRODUCT' else 0]
    def xyz(s, v): o = s.n.new('ShaderNodeSeparateXYZ'); s.l.new(v, o.inputs[0]); return o.outputs
def sunvec(): a, e = math.radians(SUN_AZ), math.radians(SUN_EL); return (math.cos(a)*math.cos(e), math.sin(a)*math.cos(e), math.sin(e))
def air_colour(t, D):
    ph = t.math('MAXIMUM', t.v3('DOT_PRODUCT', D, sunvec()), 0.); a = t.math('POWER', ph, 4.); b = t.math('POWER', ph, 60.)
    c = t.mixc(a, COOLF, tuple(p*.30+q*.42 for p, q in zip(COOLF, WARMF))); return t.v3('ADD', c, t.v3('SCALE', WARMF, None, t.math('MULTIPLY', b, .55))), a
def fogged(m):
    """aerial perspective and a sea of cloud, evaluated analytically per camera ray inside the shader"""
    t = NX(m.node_tree); out = next(n for n in t.n if n.type == 'OUTPUT_MATERIAL'); src = out.inputs[0].links[0].from_socket
    av = t.n.new('ShaderNodeOutputAOV'); av.aov_name = 'cov'; av.inputs['Value'].default_value = 1
    g = t.n.new('ShaderNodeNewGeometry'); P, I = g.outputs['Position'], g.outputs['Incoming']; dist = t.n.new('ShaderNodeCameraData').outputs['View Distance']; D = t.v3('SCALE', I, None, -1.)
    col, a = air_colour(t, D); C = t.v3('ADD', P, t.v3('SCALE', I, None, dist)); pz, cz = t.xyz(P)[2], t.xyz(C)[2]
    den = lambda z: t.math('EXPONENT', t.math('DIVIDE', t.math('ADD', t.math('MAXIMUM', z, -60.), 20.), -170.))
    tau = t.math('MULTIPLY', dist, t.math('ADD', t.math('MULTIPLY', t.math('ADD', den(pz), den(cz)), .5/3600), 1/16000)); fg = t.math('SUBTRACT', 1., t.math('EXPONENT', t.math('MULTIPLY', tau, -1.)))
    L0 = -34.; q = t.math('DIVIDE', t.math('SUBTRACT', cz, L0), t.math('MAXIMUM', t.math('SUBTRACT', cz, pz), .01)); q = t.math('MINIMUM', q, 1.); Q = t.v3('ADD', C, t.v3('SCALE', D, None, t.math('MULTIPLY', dist, q)))
    dv = t.n.new('ShaderNodeValue'); cb = t.n.new('ShaderNodeCombineXYZ'); t.l.new(dv.outputs[0], cb.inputs[0]); t.l.new(t.math('MULTIPLY', dv.outputs[0], .7), cb.inputs[2]); Q = t.v3('MULTIPLY', Q, (1., 1., 0.)); Q = t.v3('ADD', Q, cb.outputs[0])
    def nz(off):
        n = t.n.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .0105; n.inputs['Detail'].default_value = 5; n.inputs['Roughness'].default_value = .52; t.l.new(t.v3('ADD', Q, off) if off else Q, n.inputs['Vector']); return n.outputs[0]
    n1 = nz(None); n2 = nz((20., -3.5, 0.)); rel = t.math('SUBTRACT', n1, n2); lv = t.math('ADD', t.math('MULTIPLY', t.math('SUBTRACT', n1, .5), 95.), L0); sea = t.ramp(t.math('SUBTRACT', lv, pz), -8., 30.); sea = t.math('MULTIPLY', sea, t.math('LESS_THAN', pz, -3.))
    lit = t.math('MAXIMUM', t.math('ADD', t.math('MULTIPLY', rel, 4.6), t.math('ADD', .34, t.math('MULTIPLY', n1, .62))), .16); sc = t.v3('ADD', (.27, .33, .46), t.v3('SCALE', (1.30, .74, .42), None, t.math('ADD', .34, t.math('MULTIPLY', a, .75)))); sc = t.v3('SCALE', sc, None, lit)
    far = t.math('SUBTRACT', 1., t.math('EXPONENT', t.math('DIVIDE', t.math('MULTIPLY', dist, q), -1900.))); sc = t.mixc(far, sc, col)
    fac = t.math('SUBTRACT', 1., t.math('MULTIPLY', t.math('SUBTRACT', 1., fg), t.math('SUBTRACT', 1., sea))); c = t.mixc(sea, col, sc); lp = t.n.new('ShaderNodeLightPath'); fac = t.math('MULTIPLY', fac, lp.outputs['Is Camera Ray'])
    e = t.n.new('ShaderNodeEmission'); t.l.new(c, e.inputs[0]); mx = t.n.new('ShaderNodeMixShader'); t.l.new(fac, mx.inputs[0]); t.l.new(src, mx.inputs[1]); t.l.new(e.outputs[0], mx.inputs[2]); t.l.new(mx.outputs[0], out.inputs[0]); m.cycles.emission_sampling = 'NONE'; return dv.outputs[0]
def fog_world(w, env):
    t = NX(w); tc = t.n.new('ShaderNodeTexCoord'); D = t.v3('NORMALIZE', tc.outputs['Generated']); col, a = air_colour(t, D); z = t.math('MAXIMUM', t.xyz(D)[2], 0.); g = t.math('MULTIPLY', t.math('EXPONENT', t.math('DIVIDE', z, -.085)), .92)
    sky = t.v3('MULTIPLY', env.outputs[0], (.40, .315, .29)); bg = t.n['Background']; bg.inputs[1].default_value = 1.; t.l.new(t.mixc(g, sky, col), bg.inputs[0])
def set_4(shot):
    import terrain as T
    from terrain import road_y, road_z
    cam = reset(); rig = Rig(cam); root, wheels, M, L, body = add_car(False); f0, f1 = SHOTS[shot]
    drifts = []
    X_, Y_, H = T.height(); n0, n1 = X_.shape; idx = np.arange(n0*n1).reshape(n0, n1)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    t = NT('alps'); b = t.add('ShaderNodeBsdfPrincipled'); g = t.add('ShaderNodeNewGeometry'); sN = t.add('ShaderNodeSeparateXYZ'); t.link(g.outputs['Normal'], sN.inputs[0]); sP = t.add('ShaderNodeSeparateXYZ'); t.link(g.outputs['Position'], sP.inputs[0])
    n = t.add('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .016; n.inputs['Detail'].default_value = 11; n.inputs['Roughness'].default_value = .72; t.link(g.outputs['Position'], n.inputs['Vector'])
    k = t.math('ADD', sN.outputs[2], t.math('MULTIPLY', t.math('SUBTRACT', n.outputs[0], .5), .55)); alt = t.ramp(sP.outputs[2], 60, 420)
    snow = t.math('MULTIPLY', t.ramp(k, .62, .76), alt); rock = t.mixc(n.outputs[0], (.030, .029, .032), (.12, .105, .098)); col = t.mixc(snow, rock, (.78, .80, .86))
    bp = t.add('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.; bp.inputs['Distance'].default_value = 26; t.link(n.outputs[0], bp.inputs['Height']); t.link(bp.outputs[0], b.inputs['Normal'])
    t.link(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .85; t.link(b.outputs[0], t.out.inputs[0])
    mesh('alps', np.stack([X_, Y_, H], -1).reshape(-1, 3), q, [t.m], True)
    # viaduct deck, parapets, piers
    s = np.arange(-260, 1500, 4.); ry, rz = road_y(s), road_z(s); tx = np.gradient(s); ty = np.gradient(ry); nl = np.hypot(tx, ty); nx, ny = -ty/nl, tx/nl
    def ribbon(prof, mats, name, mi=None):
        m = len(prof); vs = np.stack([np.stack([s+nx*a, ry+ny*a, rz+c], -1) for a, c in prof], 1).reshape(-1, 3); ii = np.arange(len(s)*m).reshape(len(s), m)
        fs = [(ii[i, j], ii[i+1, j], ii[i+1, j+1], ii[i, j+1]) for i in range(len(s)-1) for j in range(m-1)]; return mesh(name, vs, np.array(fs), mats, False, None, None if mi is None else mi*(len(s)-1))
    t = NT('road4'); b = t.add('ShaderNodeBsdfPrincipled'); at = t.attr('lat'); al = t.attr('lon'); mk = t.math('LESS_THAN', t.math('ABSOLUTE', t.math('SUBTRACT', t.math('ABSOLUTE', at), 4.55)), .07)
    cl = t.math('MULTIPLY', t.math('LESS_THAN', t.math('ABSOLUTE', at), .07), t.math('LESS_THAN', t.math('FRACT', t.math('DIVIDE', al, 9.)), .45))
    ng = t.add('ShaderNodeNewGeometry'); nn = t.add('ShaderNodeTexNoise'); nn.inputs['Scale'].default_value = 1.3; nn.inputs['Detail'].default_value = 6; t.link(ng.outputs['Position'], nn.inputs['Vector'])
    t.link(t.mixc(t.math('MAXIMUM', mk, cl), t.mixc(nn.outputs[0], (.022, .023, .026), (.055, .055, .06)), (.75, .75, .74)), b.inputs['Base Color']); t.link(t.ramp(nn.outputs[0], .35, .7, .22, .55), b.inputs['Roughness']); t.link(b.outputs[0], t.out.inputs[0])
    rd = ribbon([(-5.2, 0), (-2.6, 0), (0, 0), (2.6, 0), (5.2, 0)], [t.m], 'deck')
    a_ = rd.data.attributes.new('lat', 'FLOAT', 'POINT'); a_.data.foreach_set('value', np.tile(np.array([-5.2, -2.6, 0, 2.6, 5.2], np.float32), len(s))); a_ = rd.data.attributes.new('lon', 'FLOAT', 'POINT'); a_.data.foreach_set('value', np.repeat(s.astype(np.float32), 5))
    conc = simple('conc4', (.30, .29, .285), 0, .7)
    for sg in (1, -1): ribbon([(sg*5.2, 0), (sg*5.2, .52), (sg*5.45, .60), (sg*5.7, .52), (sg*5.9, -.9), (sg*3.2, -2.6), (0, -2.6)], [conc], 'parapet'); ribbon([(sg*5.19, .30), (sg*5.185, .34)], [emis('ledge%d' % sg, ORANGE, 5, False)], 'ledge')
    vs, fs = [], []
    for i in range(0, len(s), 14):
        o = len(vs); d = np.array([tx[i], ty[i]])/nl[i]; m_ = np.array([nx[i], ny[i]])
        for z, w, l in ((-260, 3.4, 1.9), (rz[i]-2.5, 2.4, 1.3)):
            for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1)): p = np.array([s[i], ry[i]])+d*a*l+m_*c*w; vs.append((p[0], p[1], z))
        fs += [(o+j, o+(j+1) % 4, o+4+(j+1) % 4, o+4+j) for j in range(4)]
    mesh('piers', vs, np.array(fs), [conc], False)
    # sky + sun
    w = scn.world.node_tree; e = w.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(ASSETS+'/sky.hdr'); mp = w.nodes.new('ShaderNodeMapping'); tc = w.nodes.new('ShaderNodeTexCoord')
    sx = w.nodes.new('ShaderNodeSeparateXYZ'); cx = w.nodes.new('ShaderNodeCombineXYZ'); w.links.new(tc.outputs['Generated'], mp.inputs[0]); w.links.new(mp.outputs[0], sx.inputs[0])
    m1 = w.nodes.new('ShaderNodeMath'); m1.operation = 'MAXIMUM'; m1.inputs[1].default_value = 0; m2 = w.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY_ADD'; m2.inputs[1].default_value = .86; m2.inputs[2].default_value = .165
    w.links.new(sx.outputs[0], cx.inputs[0]); w.links.new(sx.outputs[1], cx.inputs[1]); w.links.new(sx.outputs[2], m1.inputs[0]); w.links.new(m1.outputs[0], m2.inputs[0]); w.links.new(m2.outputs[0], cx.inputs[2]); w.links.new(cx.outputs[0], e.inputs[0]); w.links.new(e.outputs[0], w.nodes['Background'].inputs[0]); mp.inputs['Rotation'].default_value = (0, 0, math.radians(SKYROT)); w.nodes['Background'].inputs[1].default_value = .30
    scn.world.cycles.sampling_method = 'MANUAL'; scn.world.cycles.sample_map_resolution = 512
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = 8.5; l.angle = math.radians(1.2); l.color = (1, .56, .27); so = bpy.data.objects.new('sun', l); scn.collection.objects.link(so)
    sd = Vector((math.cos(math.radians(SUN_AZ))*math.cos(math.radians(SUN_EL)), math.sin(math.radians(SUN_AZ))*math.cos(math.radians(SUN_EL)), math.sin(math.radians(SUN_EL)))); so.rotation_euler = sd.to_track_quat('Z', 'Y').to_euler()
    for m in bpy.data.materials:
        if m.node_tree: drifts.append(fogged(m))
    fog_world(w, e)
    for f in (f0-2, f1+2):
        for d_ in drifts: d_.default_value = f*.55; d_.keyframe_insert('default_value', frame=f)
    L['stripe'].default_value = 2.5; L['tail'].default_value = 7; L['drl'].default_value = 12
    V = 1.75
    def carpose(f):
        x = 40+(f-456)*V; lane = -2.4; dy = float(road_y(x+.5)-road_y(x-.5)); yaw = math.atan(dy); return x+math.sin(yaw)*-lane*0, float(road_y(x))+lane, float(road_z(x)), yaw, -math.atan(float(road_z(x+.5)-road_z(x-.5)))
    for f in range(f0-2, f1+3):
        t = (f-f0)/(f1-f0); x, y, z, yaw, pit = carpose(f); drive(rig, root, wheels, f, x, y, z, yaw, pit)
        fw = np.array([math.cos(yaw), math.sin(yaw)]); lt = np.array([-fw[1], fw[0]])
        P = lambda a, b, c: (x+fw[0]*a+lt[0]*b, y+fw[1]*a+lt[1]*b, z+c)
        sy, sz = shake(f, .010), shake(f, .010, 2)
        if shot == '4a':
            rig.look(f, P(lerp(11.5, 5.6, ss(0, 1, t)*.5+.5*t), lerp(1.5, 4.3, t)+sy, lerp(1.35, .62, t)+sz), P(lerp(.4, .5, t), lerp(.5, 0, t), lerp(1.55, .98, t)), lerp(33, 30, t), roll=lerp(-.03, .02, t))
        else:
            e = max(0, ss(0, 1, t)*.65+.35*t); back = lerp(6.2, 30, e**1.25); up = lerp(1.05, 15.5, e**1.35)
            rig.look(f, P(-back, lerp(1.6, 3.2, e)+sy*(1-t), up+sz*(1-t)), P(lerp(5, 24, e), lerp(0, 1.6, e), lerp(1.5, 5.2, e)), lerp(29, 25, e))
    return cam, []
SKYROT, SUN_AZ, SUN_EL = -26., -10., 8.5

# ================================================================ SET 5  the mark
def symbol_polys():
    lf = [(-1, .9), (-.54, .9), (.23, -.486), (0, -.9)]; g = .53
    low = [(.265, -.423), (.583, .15), (.123, .15), (.035, -.009)]; acc = [(.667, .30), (1., .9), (.54, .9), (.207, .30)]
    return lf, low, acc
def set_5(shot):
    cam = reset(); rig = Rig(cam); f0, f1 = SHOTS[shot]; root = bpy.data.objects.new('mark', None); scn.collection.objects.link(root); D = .20
    t = NT('steel'); b = t.add('ShaderNodeBsdfPrincipled'); b.inputs['Metallic'].default_value = 1; b.inputs['Base Color'].default_value = (.66, .67, .69, 1); b.inputs['Anisotropic'].default_value = 0.
    tc = t.add('ShaderNodeTexCoord'); mp = t.add('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2, 260, 2); mp.inputs['Rotation'].default_value = (0, 0, .5); n = t.add('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3; n.inputs['Detail'].default_value = 5
    t.link(tc.outputs['Object'], mp.inputs[0]); t.link(mp.outputs[0], n.inputs['Vector']); t.link(t.ramp(n.outputs[0], .3, .7, .17, .27), b.inputs['Roughness']); t.link(b.outputs[0], t.out.inputs[0]); steel = t.m
    # glow edge: brightness follows a pulse that runs round each outline
    t = NT('edge'); e = t.add('ShaderNodeEmission'); e.inputs[0].default_value = (*ORANGE, 1); vh = t.add('ShaderNodeValue'); vb = t.add('ShaderNodeValue'); a = t.attr('arc')
    d = t.math('FRACT', t.math('SUBTRACT', vh.outputs[0], a)); s_ = t.math('ADD', t.math('MULTIPLY', t.math('POWER', t.math('SUBTRACT', 1., d), 5.), 34.), vb.outputs[0]); t.link(t.math('MULTIPLY', s_, t.math('GREATER_THAN', vh.outputs[0], a)), e.inputs[1]); t.link(e.outputs[0], t.out.inputs[0]); edge = t.m
    for pi, pts in enumerate(symbol_polys()):
        n_ = len(pts); area2 = sum(pts[i][0]*pts[(i+1) % n_][1]-pts[(i+1) % n_][0]*pts[i][1] for i in range(n_)); pts = pts if area2 > 0 else pts[::-1]
        vs = [(x, y, -D/2) for x, y in pts]+[(x, y, D/2) for x, y in pts]; fs = [tuple(range(n_-1, -1, -1)), tuple(range(n_, 2*n_))]+[(i, (i+1) % n_, (i+1) % n_+n_, i+n_) for i in range(n_)]
        o = mesh('blade', vs, fs, [steel], False); o.parent = root; m = o.modifiers.new('b', 'BEVEL'); m.width = .028; m.segments = 4; m.harden_normals = False
        # light line inset around the perimeter, both faces
        P = np.array(pts); per = np.r_[0, np.cumsum(np.linalg.norm(np.roll(P, -1, 0)-P, axis=1))]; ctr = P.mean(0)
        for sg in (1, -1):
            vs, fs, at = [], [], []; K = 24
            for i in range(n_):
                p, q = P[i], P[(i+1) % n_]; pm, qn = P[i-1], P[(i+2) % n_]
                def off(c, prv, nxt, dd):
                    u1 = (c-prv)/np.linalg.norm(c-prv); u2 = (nxt-c)/np.linalg.norm(nxt-c); n1 = np.array([-u1[1], u1[0]]); n2 = np.array([-u2[1], u2[0]]); bi = n1+n2; bi /= np.linalg.norm(bi); return c+bi*dd/max(.2, bi@n1)
                a0, a1, b0, b1 = off(p, pm, q, .046), off(p, pm, q, .062), off(q, p, qn, .046), off(q, p, qn, .062)
                for j in range(K+1):
                    u = j/K; c0, c1 = a0+(b0-a0)*u, a1+(b1-a1)*u; vs += [(*c0, sg*(D/2+.0015)), (*c1, sg*(D/2+.0015))]; at += [(per[i]+(per[i+1]-per[i])*u)/per[-1]]*2
                o0 = i*(K+1)*2; fs += [(o0+2*j, o0+2*j+2, o0+2*j+3, o0+2*j+1) for j in range(K)]
            o = mesh('line', vs, np.array(fs), [edge], False); o.parent = root; aa = o.data.attributes.new('arc', 'FLOAT', 'POINT'); aa.data.foreach_set('value', np.array(at, np.float32))
    # camera looks along -Y onto the X/Z plane, the mark is built in X/Y so stand it up
    root.rotation_mode = 'XYZ'
    k1 = area('k1', (-3.2, -3.4, 3.6), (0, 0, 0), 3.4, .35, 260, (.86, .93, 1)); k2 = area('k2', (3.6, -2.4, .4), (0, 0, 0), .3, 4.2, 150, (.9, .95, 1)); k3 = area('k3', (0, 3.2, 2.4), (0, 0, 0), 4, .5, 170, ORANGE); k5 = area('k5', (-2.5, -13, 5.5), (0, 0, 0), 12, 2.2, 900, (.88, .94, 1)); k4 = area('k4', (0, -4.5, -2.8), (0, 0, 0), 5, .3, 50, ORANGE)
    orb = area('orb', (0, 0, 0), (0, 0, -1), .5, .5, 0, ORANGE)
    for f in range(f0-2, f1+3):
        t = f-f0; e = ss(0, 50, t); yaw = lerp(-2.55, 0, 1-(1-min(1, max(0, t/56)))**2.4)+.12*math.sin(max(0, t-52)*.018)*min(1, max(0, t-52)/40)
        root.rotation_euler = (math.radians(90), 0, yaw); root.keyframe_insert('rotation_euler', frame=f)
        z = lerp(0, -.62, ss(26, 58, t)); dist = lerp(3.3, 9.9, ss(0, 58, t))-.75*(max(0, t-40)/148)
        rig.look(f, (0, -dist, lerp(.55, 0, e)+z), (0, 0, lerp(.12, 0, e)+z), 50)
        rig.val(vh.outputs[0], lerp(-.02, 2.4, ss(4, 84, t)) if t < 84 else 2.4+(t-84)*.011, f); rig.val(vb.outputs[0], .3+1.6*ss(40, 60, t)+14*math.exp(-max(0, t-52)/6.)*(t >= 52)+16*math.exp(-max(0, t-140)/7.)*(t >= 140), f)
        g = ss(4, 40, t); hit = 1+1.3*math.exp(-max(0, t-52)/7.)*(t >= 52)+1.5*math.exp(-max(0, t-140)/8.)*(t >= 140)
        rig.en(k1, 260*g*hit, f); rig.en(k2, 150*ss(12, 44, t)*hit, f); rig.en(k3, lerp(170, 55, ss(14, 50, t))*ss(0, 14, t)*hit, f); rig.en(k4, 14*g*hit, f); rig.en(k5, 1500*ss(20, 54, t)*hit, f)
        a = t*.085; orb.location = (1.9*math.cos(a), -1.5, 1.4*math.sin(a)); orb.rotation_euler = (-orb.location).to_track_quat('-Z', 'Y').to_euler(); orb.keyframe_insert('location', frame=f); orb.keyframe_insert('rotation_euler', frame=f); rig.en(orb, lerp(70, 14, ss(14, 50, t))*g, f)
    return cam, []

SETS = {'1': set_1, '2': set_2, '3': set_3, '4': set_4, '5': set_5}
SAMPLES = {'1': 20, '2': 16, '3': 16, '4': 16, '5': 36}
def configure(shot, scale, samples):
    s = scn; s.render.engine = 'CYCLES'; c = s.cycles; c.samples = (samples or 0) or SAMPLES[shot[0]]; c.use_adaptive_sampling = True; c.adaptive_threshold = .035; c.adaptive_min_samples = 8
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'
    c.max_bounces = 5; c.diffuse_bounces = 1; c.glossy_bounces = 4; c.transmission_bounces = 0; c.volume_bounces = 0; c.transparent_max_bounces = 6; c.caustics_reflective = False; c.caustics_refractive = False
    c.sample_clamp_indirect = 2; c.use_light_tree = False; s.render.use_persistent_data = True; c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 1.4
    s.render.resolution_x = 1600; s.render.resolution_y = 900; s.render.resolution_percentage = scale; s.render.fps = 24
    s.render.use_motion_blur = True; s.render.motion_blur_shutter = {'3': .62, '4': .5}.get(shot[0], .5)
    vl_ = s.view_layers[0]
    for n, ty in (('car', 'VALUE'), ('cov', 'VALUE')):
        if n == 'car' and shot[0] == '5' or n == 'cov' and shot[0] != '4': continue
        a = vl_.aovs.add(); a.name = n; a.type = ty
    im = s.render.image_settings; im.media_type = 'MULTI_LAYER_IMAGE'; im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; im.exr_codec = 'DWAA'
def dump_cam(shot, out):
    import json; d = {}
    for f in range(SHOTS[shot][0], SHOTS[shot][1]+1):
        scn.frame_set(f); c = scn.camera; d[f] = {'m': [list(r_) for r_ in c.matrix_world], 'lens': c.data.lens}
    json.dump(d, open(f'{out}/cam_{shot}.json', 'w'))
def run(shot, f0, f1, step, out, scale=100, samples=None):
    os.makedirs(out, exist_ok=True); t = time.time(); cam, hooks = SETS[shot[0]](shot); configure(shot, scale, samples); dump_cam(shot, out); print('set', shot, '%.1fs' % (time.time()-t), flush=True)
    for f in range(f0, f1+1, step):
        p = f'{out}/{f:04d}.exr'
        if os.path.exists(p): continue
        t = time.time(); scn.frame_set(f)
        for h in hooks: h(f)
        scn.render.filepath = p+'.tmp.exr'; bpy.ops.render.render(write_still=True); os.replace(p+'.tmp.exr', p); print(f'frame {f} {time.time()-t:.1f}s', flush=True)
if __name__ == '__main__':
    a = sys.argv; run(a[1], int(a[2]), int(a[3]), int(a[4]), a[5], int(a[6]) if len(a) > 6 else 100, int(a[7]) if len(a) > 7 else None)
