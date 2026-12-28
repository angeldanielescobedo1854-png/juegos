"""Versión fotorrealista para Cycles. Uso: python3 tools/foto.py <clave> <vistas> [ancho] [muestras] [--guardar]
Lee blend/<clave>.blend (no lo modifica); guarda blend_fotorreal/<clave>.blend y renders/<clave>_<vista>.png."""
import bpy, sys, math, pathlib
from mathutils import Vector
R = pathlib.Path(__file__).resolve().parents[1]
args = [a for a in sys.argv[1:] if not a.startswith('--')]
key, views = args[0], args[1].split(','); W = int(args[2]) if len(args) > 2 else 2400; SPP = int(args[3]) if len(args) > 3 else 192
bpy.ops.wm.open_mainfile(filepath=str(R / 'blend' / f'{key}.blend'))
sc = bpy.context.scene
meshes = [o for o in sc.objects if o.type == 'MESH']

def node(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n
def bsdf(m): return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)

# 1. quitar la oclusión horneada: Cycles calcula la luz de verdad
for m in bpy.data.materials:
    if not m.node_tree: continue
    nt = m.node_tree
    for n in [n for n in nt.nodes if n.type == 'MIX' and any(l.from_node.type in ('ATTRIBUTE', 'VERTEX_COLOR') for i in n.inputs for l in i.links)]:
        col = next(tuple(i.default_value) for i in n.inputs if i.type == 'RGBA' and not i.is_linked)
        tex = next((i.links[0].from_socket for i in n.inputs if i.type == 'RGBA' and i.is_linked and i.links[0].from_node.type == 'TEX_IMAGE'), None)
        for l in list(n.outputs[2].links):
            to = l.to_socket; nt.links.remove(l)
            if tex: nt.links.new(tex, to)
            else: to.default_value = col
        nt.nodes.remove(n)

def bump(nt, scale, strength, dist, detail=0.0, tex='ShaderNodeTexNoise'):
    co = node(nt, 'ShaderNodeTexCoord'); t = node(nt, tex, Scale=scale)
    if 'Detail' in t.inputs: t.inputs['Detail'].default_value = detail
    nt.links.new(co.outputs['Object'], t.inputs['Vector'])
    b = node(nt, 'ShaderNodeBump', Strength=strength, Distance=dist); nt.links.new(t.outputs[0], b.inputs['Height']); return b.outputs['Normal']

def paint(m):
    nt, p = m.node_tree, bsdf(m); base = tuple(p.inputs['Base Color'].default_value)
    for name in ('Normal', 'Coat Normal', 'Base Color', 'Roughness'):
        for l in list(p.inputs[name].links): nt.links.remove(l)
    lw = node(nt, 'ShaderNodeLayerWeight', Blend=.35); mix = node(nt, 'ShaderNodeMix', data_type='RGBA')   # viraje metálico: más oscuro en rasante
    nt.links.new(lw.outputs['Facing'], mix.inputs[0])
    mix.inputs[6].default_value = (*(min(1, c * 1.12) for c in base[:3]), 1); mix.inputs[7].default_value = (*(c * .45 for c in base[:3]), 1)
    nt.links.new(mix.outputs[2], p.inputs['Base Color'])
    p.inputs['Metallic'].default_value = min(p.inputs['Metallic'].default_value, .8); p.inputs['Roughness'].default_value = .32
    p.inputs['Coat Weight'].default_value = 1; p.inputs['Coat Roughness'].default_value = .025; p.inputs['Coat IOR'].default_value = 1.5
    nt.links.new(bump(nt, 2600, .12, .0006, tex='ShaderNodeTexVoronoi'), p.inputs['Normal'])      # partículas metálicas
    nt.links.new(bump(nt, 260, .025, .0012), p.inputs['Coat Normal'])                              # piel de naranja del barniz

def glass(m, tint, ior=1.52):
    nt = m.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    tr = node(nt, 'ShaderNodeBsdfTransparent', Color=(*tint, 1)); gl = node(nt, 'ShaderNodeBsdfGlossy', Color=(1, 1, 1, 1), Roughness=.004)
    fr = node(nt, 'ShaderNodeFresnel', IOR=ior); geo = node(nt, 'ShaderNodeNewGeometry')
    inv = node(nt, 'ShaderNodeMath', operation='SUBTRACT'); inv.inputs[0].default_value = 1; nt.links.new(geo.outputs['Backfacing'], inv.inputs[1])
    f = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); f.inputs[0].default_value = 0; nt.links.new(fr.outputs[0], f.inputs[0]); nt.links.new(inv.outputs[0], f.inputs[1])
    two = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); nt.links.new(f.outputs[0], two.inputs[0]); two.inputs[1].default_value = 1.7   # dos caras del cristal
    mx = node(nt, 'ShaderNodeMixShader'); nt.links.new(two.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])

def noisy_rough(m, lo, hi, scale):
    nt, p = m.node_tree, bsdf(m)
    for l in list(p.inputs['Roughness'].links): nt.links.remove(l)
    co = node(nt, 'ShaderNodeTexCoord'); t = node(nt, 'ShaderNodeTexNoise', Scale=scale); t.inputs['Detail'].default_value = 4
    mr = node(nt, 'ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .3; mr.inputs['From Max'].default_value = .7; mr.inputs['To Min'].default_value = lo; mr.inputs['To Max'].default_value = hi
    nt.links.new(co.outputs['Object'], t.inputs['Vector']); nt.links.new(t.outputs[0], mr.inputs['Value']); nt.links.new(mr.outputs[0], p.inputs['Roughness'])

G = {'glass': (.80, .86, .84), 'glass_front': (.86, .91, .89), 'glass_dark': (.16, .19, .19), 'lens': (.96, .98, .99), 'lens_smoke': (.45, .47, .5), 'lens_red': (.75, .04, .05), 'lens_dark_red': (.22, .01, .015)}
for m in bpy.data.materials:
    n = m.name.split('.')[0]
    if not m.node_tree or not bsdf(m): continue
    if n.startswith('paint'): paint(m)
    elif n in G: glass(m, G[n])
    elif n == 'tire': bsdf(m).inputs['Base Color'].default_value = (.016, .016, .017, 1); noisy_rough(m, .55, .82, 55)
    elif n in ('black_plastic', 'dark_plastic'): noisy_rough(m, .42, .62, 30)
    elif n in ('seat', 'interior_dark', 'headliner', 'carpet'):
        p = bsdf(m); c = p.inputs['Base Color'].default_value; p.inputs['Base Color'].default_value = (*(max(v, .022) for v in c[:3]), 1)

# 2. huella de contacto del neumático
zmin = min((o.matrix_world @ Vector(c)).z for o in meshes for c in o.bound_box)
cut = zmin + .009
for o in meshes:
    if not o.name.startswith('rueda'): continue
    mi = o.matrix_world.inverted()
    for v in o.data.vertices:
        w = o.matrix_world @ v.co
        if w.z < cut: w.z = cut; v.co = mi @ w

# 3. estudio: ciclorama, HDRI y cajas de luz
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector(map(min, zip(*pts))); hi = Vector(map(max, zip(*pts))); ctr = (lo + hi) / 2; H = hi.z - cut
def mat(name, color, rough, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = bsdf(m); p.inputs['Base Color'].default_value = (*color, 1); p.inputs['Roughness'].default_value = rough; return m
prof = [(-30.0, 0.0)] + [(9 + 6 * math.sin(a), 6 - 6 * math.cos(a)) for a in [i / 24 * math.pi / 2 for i in range(25)]] + [(15, 25)]
def cyc(angle):
    V, F = [], []
    seg = 96
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for r, z in [(0, 0)] + prof[1:]: V.append((ctr.x + r * math.cos(a), ctr.y + r * math.sin(a), cut + z))
    n = len(prof)
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(n - 1):
            q = (i * n + k, i * n + k + 1, j * n + k + 1, j * n + k)
            F.append(q if k else (q[0], q[1], q[2]))
    me = bpy.data.meshes.new('ciclorama'); me.from_pydata(V, [], F); me.update()
    for f in me.polygons: f.use_smooth = True
    o = bpy.data.objects.new('estudio_ciclorama', me); sc.collection.objects.link(o); me.materials.append(mat('suelo_estudio', (.34, .345, .355), .17)); return o
cyclo = cyc(0); cyclo.visible_shadow = False
wd = bpy.data.worlds.new('estudio'); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree
env = node(nt, 'ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(str(R / 'recursos' / 'studio_small_09_4k.hdr')); env.image.pack()
bg = nt.nodes['Background']; bg.inputs['Strength'].default_value = .55; nt.links.new(env.outputs[0], bg.inputs['Color'])
cyclo.visible_diffuse = True
def softbox(name, loc, sx, sy, power):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy = sx, sy, power
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = ctr + Vector(loc)
    o.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False
softbox('caja_cenital', (0, 0, 4.2), 3.2, 6.5, 190); softbox('tira_izq', (5.0, -.5, 1.9), .9, 7, 110); softbox('tira_der', (-5.0, .8, 2.3), .9, 7, 75); softbox('frontal', (1.8, -6, 2.4), 3, 1.1, 60); softbox('contra', (-2.5, 5.5, 2.8), 4, 1, 90)

# 4. cámara de 85 mm
cam = bpy.data.cameras.new('camara'); cam.lens = 85; cam.sensor_width = 36; co = bpy.data.objects.new('camara', cam); sc.collection.objects.link(co); sc.camera = co
DIR = {'frente34': (.66, -.84, .17), 'lateral': (1, -.02, .09), 'trasera34': (.66, .84, .19)}   # frente del coche hacia -Y, izquierda +X
def shoot(v):
    d = Vector(DIR[v]).normalized(); tgt = Vector((ctr.x, ctr.y, cut + H * .46))
    right = d.cross(Vector((0, 0, 1))).normalized() * -1; up = right.cross(-d).normalized()
    tx = 18 / 85; ty = tx * sc.render.resolution_y / sc.render.resolution_x; dist = 0
    for c in [Vector((x, y, z)) - tgt for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (cut, hi.z)]:
        dist = max(dist, c.dot(d) + max(abs(c.dot(right)) / (tx * .93), abs(c.dot(up)) / (ty * .86)))
    dist *= .96
    co.location = tgt + d * dist; co.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    cam.dof.use_dof = True; cam.dof.focus_distance = dist - 1.0; cam.dof.aperture_fstop = 5.6
    sc.render.filepath = str(R / 'renders' / f'{key}_{v}.png'); bpy.ops.render.render(write_still=True)

sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = SPP; c.use_adaptive_sampling = True; c.adaptive_threshold = .012
c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 10; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 6
sc.render.resolution_x = W; sc.render.resolution_y = round(W * .625); sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .15
if '--guardar' in sys.argv:
    bpy.ops.file.pack_all(); (R / 'blend_fotorreal').mkdir(exist_ok=True)
    d = Vector(DIR['frente34']); co.location = ctr + d.normalized() * 13; co.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    bpy.ops.wm.save_as_mainfile(filepath=str(R / 'blend_fotorreal' / f'{key}.blend'), compress=True)
for v in views: shoot(v)
