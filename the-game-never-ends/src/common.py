"""Shared Blender helpers: scene setup, materials, geometry, voxel clouds, render loop."""
import bpy, bmesh, math, os, sys, time, argparse
import numpy as np
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

FPS = 24
ORANGE = (1.0, 0.20, 0.012)
RED = (0.72, 0.018, 0.012)
YELLOW = (1.0, 0.52, 0.03)
WHITE = (1.0, 0.93, 0.85)
BLACK = (0.006, 0.006, 0.007)
PAL = [ORANGE, RED, YELLOW, WHITE]

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def ease_out(t, p=3): t = np.clip(t, 0, 1); return 1 - (1 - t) ** p
def ease_in(t, p=3): t = np.clip(t, 0, 1); return t ** p
def ease_io(t, p=3):
    t = np.clip(t, 0, 1); return np.where(t < .5, .5 * (2 * t) ** p, 1 - .5 * (2 - 2 * t) ** p)

def args():
    p = argparse.ArgumentParser()
    p.add_argument('--frames', required=True, help='e.g. 48-119 or 48,60,72')
    p.add_argument('--out', required=True); p.add_argument('--w', type=int, default=2560)
    p.add_argument('--spp', type=int, default=16)
    a = p.parse_args(sys.argv[1:])
    fr = []
    for s in a.frames.split(','):
        if '-' in s:
            x = s.split('-'); step = 1
            if ':' in x[1]: x[1], step = x[1].split(':')
            fr += list(range(int(x[0]), int(x[1]) + 1, int(step)))
        else: fr.append(int(s))
    a.frames = fr; return a

def reset(w, spp, bounces=4, shutter=.5):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; c = s.cycles
    c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .06; c.adaptive_min_samples = 4
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.denoising_prefilter = 'FAST'; c.denoising_quality = 'FAST'
    c.max_bounces = bounces; c.diffuse_bounces = 1; c.glossy_bounces = 3; c.transmission_bounces = 3; c.transparent_max_bounces = 6
    c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4; c.sample_clamp_direct = 0
    c.use_light_tree = True; c.blur_glossy = 1.
    s.render.use_persistent_data = True
    s.render.use_motion_blur = True; s.render.motion_blur_shutter = shutter
    s.render.resolution_x = w; s.render.resolution_y = w * 9 // 16; s.render.resolution_percentage = 100
    s.render.fps = FPS; s.frame_start = 0; s.frame_end = 719
    s.view_settings.view_transform = 'Raw' if 'Raw' in [i.name for i in type(s.view_settings).bl_rna.properties['view_transform'].enum_items] else 'Standard'
    s.world = bpy.data.worlds.new('W')
    s.world.use_nodes = True
    for n in s.world.node_tree.nodes:
        if n.type == 'BACKGROUND': n.inputs[0].default_value = (0, 0, 0, 1); n.inputs[1].default_value = 0
    vl = s.view_layers[0]; vl.use_pass_mist = True
    a = vl.aovs.add(); a.name = 'matte'; a.type = 'VALUE'
    s.render.image_settings.media_type = 'MULTI_LAYER_IMAGE' if hasattr(s.render.image_settings, 'media_type') else None
    s.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; s.render.image_settings.color_depth = '16'; s.render.image_settings.exr_codec = 'DWAA'
    return s

# ---------- materials ----------
class NT:
    """Tiny node-graph helper."""
    def __init__(s, mat): s.t = mat.node_tree; s.t.nodes.clear()
    def n(s, typ, ins=None, **kw):
        nd = s.t.nodes.new(typ)
        for k, v in kw.items(): setattr(nd, k, v)
        for k, v in (ins or {}).items():
            sock = nd.inputs[k]
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
            else:
                if sock.type == 'RGBA' and len(v) == 3: v = (*v, 1)
                sock.default_value = v
        return nd
    def m(s, op, a, b=0., c=0.): return s.n('ShaderNodeMath', {0: a, 1: b, 2: c}, operation=op).outputs[0]
    def mixc(s, f, a, b):
        nd = s.n('ShaderNodeMix', data_type='RGBA')
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, nd.inputs[i])
            else: nd.inputs[i].default_value = (*v, 1) if i else v
        return nd.outputs[2]
    def out(s, surf, matte=None):
        o = s.n('ShaderNodeOutputMaterial', {0: surf})
        if matte is not None:
            a = s.n('ShaderNodeOutputAOV', {'Value': float(matte)}); a.aov_name = 'matte'
        return o

def pbr(name, col, metal=0., rough=.4, coat=0., emit=None, es=0., bump=0., bscale=200., matte=1., aniso=0., rough_var=0., spec=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; g = NT(m)
    ins = {'Base Color': col, 'Metallic': metal, 'Roughness': rough, 'Coat Weight': coat, 'Coat Roughness': .04, 'Anisotropic': aniso, 'Specular IOR Level': spec}
    if emit: ins['Emission Color'] = emit; ins['Emission Strength'] = es
    if bump or rough_var:
        tc = g.n('ShaderNodeTexCoord').outputs['Object']
        nz = g.n('ShaderNodeTexNoise', {'Vector': tc, 'Scale': bscale, 'Detail': 3.}).outputs[0]
        if bump: ins['Normal'] = g.n('ShaderNodeBump', {'Height': nz, 'Strength': bump, 'Distance': .01}).outputs[0]
        if rough_var:
            n2 = g.n('ShaderNodeTexNoise', {'Vector': tc, 'Scale': 3., 'Detail': 6.}).outputs[0]
            ins['Roughness'] = g.m('MULTIPLY_ADD', n2, rough_var, rough - rough_var / 2)
    g.out(g.n('ShaderNodeBsdfPrincipled', ins).outputs[0], matte); m.diffuse_color = (*col, 1)
    return m

def emi(name, col, s, matte=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True; g = NT(m)
    g.out(g.n('ShaderNodeEmission', {0: col, 1: s}).outputs[0], matte); m.diffuse_color = (*col, 1); return m

# ---------- geometry ----------
def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o
def empty(name='E', parent=None): return link(bpy.data.objects.new(name, None), parent)
def mesh(name, v, f, mat=None, parent=None, smooth=False, bevel=0., seg=3, sub=0, loc=None, rot=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in v], [], [tuple(x) for x in f]); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return finish(bpy.data.objects.new(name, me), mat, parent, smooth, bevel, seg, sub, loc, rot)
def finish(o, mat, parent, smooth, bevel, seg, sub, loc, rot):
    link(o, parent)
    if mat: o.data.materials.append(mat)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(28); b.harden_normals = True
        smooth = True
    if sub: s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = sub; smooth = True
    if smooth: o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    if loc is not None: o.location = loc
    if rot is not None: o.rotation_euler = rot
    return o
def box(sx, sy, sz, loc=(0, 0, 0), mat=None, parent=None, bevel=0., rot=None, name='box', seg=3):
    x, y, z = sx / 2, sy / 2, sz / 2
    v = [(a, b, c) for a in (-x, x) for b in (-y, y) for c in (-z, z)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return mesh(name, v, f, mat, parent, bevel=bevel, loc=loc, rot=rot, seg=seg)
def extrude_x(profile, w, mat=None, parent=None, bevel=0., loc=(0, 0, 0), name='ex', seg=4):
    """profile = [(y,z)...] extruded along x, centred."""
    n = len(profile); v = [(-w / 2, y, z) for y, z in profile] + [(w / 2, y, z) for y, z in profile]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, v, f, mat, parent, bevel=bevel, loc=loc, seg=seg)
def lathe(prof, mat=None, parent=None, loc=(0, 0, 0), rot=None, n=64, name='lathe', bevel=0.):
    """prof = [(r,z)...]; r=0 ends are closed."""
    v = []; f = []
    for r, z in prof: v += [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    for k in range(len(prof) - 1): f += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
    f += [tuple(range(n)), tuple(range((len(prof) - 1) * n, len(prof) * n))]
    o = mesh(name, v, f, mat, parent, smooth=True, loc=loc, rot=rot)
    e = o.modifiers.new('e', 'EDGE_SPLIT'); e.split_angle = math.radians(35); return o
def rounded_rect(w, h, r, n=8):
    p = []
    for cx, cy, a0 in ((w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); p.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return p
def prism(poly, z0, z1, mat=None, parent=None, bevel=0., loc=(0, 0, 0), rot=None, name='prism', seg=3):
    n = len(poly); v = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]
    f = [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, v, f, mat, parent, bevel=bevel, loc=loc, rot=rot, seg=seg)
def tube(pts, r, mat=None, parent=None, cyclic=False, name='tube', res=4):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = res
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    sp.use_cyclic_u = cyclic; o = link(bpy.data.objects.new(name, cu), parent)
    if mat: cu.materials.append(mat)
    return o

def area(loc, target, size, energy, col=(1, 1, 1), sy=None, parent=None, cam_vis=False):
    l = bpy.data.lights.new('A', 'AREA'); l.energy = energy; l.color = col; l.size = size
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    o = link(bpy.data.objects.new('A', l), parent); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = cam_vis
    return o

def camera(lens=35, dof=None, fstop=2.8):
    c = bpy.data.cameras.new('C'); c.lens = lens; c.clip_end = 5000; c.clip_start = .02
    o = link(bpy.data.objects.new('C', c)); bpy.context.scene.camera = o
    if dof: c.dof.use_dof = True; c.dof.focus_distance = dof; c.dof.aperture_fstop = fstop
    return o
def look(o, pos, tgt, roll=0.):
    pos, tgt = Vector(pos), Vector(tgt)
    q = (tgt - pos).to_track_quat('-Z', 'Y'); o.matrix_world = Matrix.Translation(pos) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
def key(o, f, paths=('location', 'rotation_quaternion')):
    for p in paths: o.keyframe_insert(p, frame=f)
def bake_cam(cam, fn, f0, f1):
    """fn(t)->(pos,target,roll,lens[,focus])"""
    cam.rotation_mode = 'QUATERNION'; prev = None
    for f in range(f0 - 2, f1 + 3):
        r = fn(f / FPS); look(cam, *r[:3]); 
        if prev is not None and cam.rotation_quaternion.dot(prev) < 0: cam.rotation_quaternion.negate()
        prev = cam.rotation_quaternion.copy(); key(cam, f); cam.data.lens = r[3]; cam.data.keyframe_insert('lens', frame=f)
        if len(r) > 4: cam.data.dof.focus_distance = r[4]; cam.data.dof.keyframe_insert('focus_distance', frame=f)

# ---------- cube clouds: one realised mesh per frame with per-point velocity for motion blur ----------
CUBE = np.array([(a, b, c) for a in (-.5, .5) for b in (-.5, .5) for c in (-.5, .5)], np.float32)
QUADS = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], np.int32)
def cube_mat(name='cubes', rough=.35, matte=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True; g = NT(m)
    c = g.n('ShaderNodeAttribute', attribute_name='col').outputs['Color']; e = g.n('ShaderNodeAttribute', attribute_name='emit').outputs['Fac']
    g.out(g.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Emission Color': c, 'Emission Strength': e}).outputs[0], matte); return m
class Cloud:
    def __init__(s, name, mat, parent=None):
        s.o = link(bpy.data.objects.new(name, bpy.data.meshes.new(name)), parent); s.o.data.materials.append(mat); s.n = -1; s.mat = mat
    def set(s, pos, size, col, emit, vel=None, rot=None):
        pos = np.asarray(pos, np.float32); size = np.broadcast_to(np.asarray(size, np.float32), (len(pos),)); keep = size > 1e-4
        n = int(keep.sum()); s.o.hide_render = n == 0
        if n == 0: return
        col = np.broadcast_to(np.asarray(col, np.float32), (len(pos), 3))[keep]; emit = np.broadcast_to(np.asarray(emit, np.float32), (len(pos),))[keep]
        base = CUBE[None] * size[keep][:, None, None]
        if rot is not None: base = np.einsum('nij,nkj->nki', rot[keep], np.broadcast_to(base, (n, 8, 3)))
        v = (base + pos[keep][:, None]).reshape(-1, 3); me = s.o.data
        if n != s.n:
            me.clear_geometry(); me.vertices.add(n * 8); me.loops.add(n * 24); me.polygons.add(n * 6)
            me.loops.foreach_set('vertex_index', (QUADS[None] + np.arange(n)[:, None, None] * 8).ravel().astype(np.int32))
            me.polygons.foreach_set('loop_start', np.arange(n * 6, dtype=np.int32) * 4)
            me.attributes.new('col', 'FLOAT_COLOR', 'POINT'); me.attributes.new('emit', 'FLOAT', 'POINT')
            me.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); s.n = n
            sh = me.attributes.get('sharp_face') or me.attributes.new('sharp_face', 'BOOLEAN', 'FACE'); sh.data.foreach_set('value', np.ones(n * 6, bool))
        me.vertices.foreach_set('co', v.ravel())
        c4 = np.ones((n, 4), np.float32); c4[:, :3] = col
        me.attributes['col'].data.foreach_set('color', np.repeat(c4, 8, 0).ravel())
        me.attributes['emit'].data.foreach_set('value', np.repeat(emit, 8).astype(np.float32))
        ve = np.zeros((n, 3), np.float32) if vel is None else np.asarray(vel, np.float32)[keep]
        me.attributes['velocity'].data.foreach_set('vector', np.repeat(ve, 8, 0).ravel())
        me.update(calc_edges=True)

class Spline:
    """C2 camera path through (t, values...) keys."""
    def __init__(s, keys):
        from scipy.interpolate import CubicSpline
        K = np.array(keys, float); s.t = K[:, 0]; s.c = CubicSpline(K[:, 0], K[:, 1:], bc_type='clamped')
    def __call__(s, t): return s.c(np.clip(t, s.t[0], s.t[-1]))
def shake(t, amp, seed=0): return amp * np.array([math.sin(t * 31 + seed) + .6 * math.sin(t * 47.3 + seed * 2), 0, math.sin(t * 37.7 + seed * 3) + .5 * math.sin(t * 53.9 + seed)])

def rotmats(ax, ang):
    ax = ax / (np.linalg.norm(ax, axis=1, keepdims=True) + 1e-9); c, s = np.cos(ang), np.sin(ang); x, y, z = ax.T; C = 1 - c
    return np.stack([np.stack([c+x*x*C, x*y*C-z*s, x*z*C+y*s], 1), np.stack([y*x*C+z*s, c+y*y*C, y*z*C-x*s], 1), np.stack([z*x*C-y*s, z*y*C+x*s, c+z*z*C], 1)], 1)

def voxelize(objs, size, root_inv=Matrix(), thick=.62):
    """Surface voxels of evaluated meshes, coloured by material.diffuse_color. Returns pos,col (root space)."""
    dg = bpy.context.evaluated_depsgraph_get(); V = []; F = []; C = []; k = 0
    for o in objs:
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        if me is None or not len(me.polygons): continue
        M = root_inv @ o.matrix_world; mats = [m.diffuse_color[:3] if m else (.5,)*3 for m in me.materials] or [(.5,)*3]
        V += [M @ v.co for v in me.vertices]
        for p in me.polygons: F.append([i + k for i in p.vertices]); C.append(mats[min(p.material_index, len(mats) - 1)])
        k += len(me.vertices); ev.to_mesh_clear()
    A = np.array(V); lo = np.floor(A.min(0) / size) - 1; hi = np.ceil(A.max(0) / size) + 1; bvh = BVHTree.FromPolygons(V, F)
    P = []; K = []
    for i in range(int(lo[0]), int(hi[0]) + 1):
        for j in range(int(lo[1]), int(hi[1]) + 1):
            for l in range(int(lo[2]), int(hi[2]) + 1):
                p = Vector(((i + .5) * size, (j + .5) * size, (l + .5) * size)); r = bvh.find_nearest(p, size * thick)
                if r[0] is not None: P.append(p); K.append(C[r[2]])
    return np.array(P, np.float32), np.array(K, np.float32)

def render(a, update=None):
    s = bpy.context.scene; os.makedirs(a.out, exist_ok=True)
    for f in a.frames:
        p = os.path.join(a.out, f'{f:04d}.exr')
        if os.path.exists(p) and os.path.getsize(p) > 5000: continue
        t = time.time(); s.frame_set(f)
        if update: update(f / FPS)
        s.render.filepath = p + '.tmp'; s.render.use_file_extension = False
        bpy.ops.render.render(write_still=True); os.replace(p + '.tmp', p)
        print(f'FRAME {f} {time.time()-t:.1f}s', flush=True)
