"""Versión fotorrealista para Cycles.
Uso: python3 tools/fotorreal.py <clave> <vistas|-> [ancho] [muestras] [--guardar]
Lee blend/<clave>.blend (nunca lo modifica). Con --guardar escribe blend_fotorreal/<clave>.blend.
Imágenes en renders/ (o en la carpeta de la variable SALIDA)."""
import bpy, sys, os, math, pathlib
from mathutils import Vector
R = pathlib.Path(__file__).resolve().parents[1]
args = [a for a in sys.argv[1:] if not a.startswith('--')]
key, views = args[0], [v for v in args[1].split(',') if v != '-']; W = int(args[2]) if len(args) > 2 else 2400; SPP = int(args[3]) if len(args) > 3 else 256
OUT = pathlib.Path(os.environ.get('SALIDA', R / 'renders'))
bpy.ops.wm.open_mainfile(filepath=str(pathlib.Path(os.environ.get('BASE', R / 'blend')) / f'{key}.blend'))
sc = bpy.context.scene; meshes = [o for o in sc.objects if o.type == 'MESH']
base = lambda n: n.split('.')[0]

# ---------------------------------------------------------------- nodos
# clave: (saturación, densidad de la capa base) para que rojos y amarillo igualen las fotos de referencia
VIVO = {'l200-2027': (1.4, .64), 'mirage-g4-2026': (1.4, .66), 'outlander-phev-2026': (1.4, .62), 'outlander-sport-2026': (1.5, .80)}
def node(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n
def bsdf(m): return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.node_tree else None
def setp(p, **kw):
    for k, v in kw.items():
        s = p.inputs[k.replace('_', ' ')]
        for l in list(s.links): p.id_data.links.remove(l)
        if hasattr(v, 'links'): p.id_data.links.new(v, s)
        else: s.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 else v
def noise(nt, scale, detail=2, tex='ShaderNodeTexNoise', stretch=None):
    co = node(nt, 'ShaderNodeTexCoord').outputs['Object']
    if stretch: mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; nt.links.new(co, mp.inputs[0]); co = mp.outputs[0]
    t = node(nt, tex, Scale=scale); nt.links.new(co, t.inputs['Vector'])
    if 'Detail' in t.inputs: t.inputs['Detail'].default_value = detail
    return t
def ramp(nt, v, a, b, lo, hi):
    n = node(nt, 'ShaderNodeMapRange'); [setattr(n.inputs[k], 'default_value', x) for k, x in (('From Min', a), ('From Max', b), ('To Min', lo), ('To Max', hi))]; nt.links.new(v, n.inputs['Value']); return n.outputs[0]
def bump(nt, h, dist, strength=1.0, prev=None):
    b = node(nt, 'ShaderNodeBump', Strength=strength, Distance=dist); nt.links.new(h, b.inputs['Height'])
    if prev: nt.links.new(prev, b.inputs['Normal'])
    return b.outputs['Normal']
def mixc(nt, f, a, b):
    m = node(nt, 'ShaderNodeMix', data_type='RGBA'); nt.links.new(f, m.inputs[0]); m.inputs[6].default_value = (*a, 1); m.inputs[7].default_value = (*b, 1); return m.outputs[2]

# ---------------------------------------------------------------- 1. materiales
for m in bpy.data.materials:            # fuera la oclusión horneada: Cycles calcula la luz de verdad
    if not m.node_tree: continue
    nt = m.node_tree
    for n in [n for n in nt.nodes if n.type == 'MIX' and any(l.from_node.type in ('ATTRIBUTE', 'VERTEX_COLOR') for i in n.inputs for l in i.links)]:
        col = next(tuple(i.default_value) for i in n.inputs if i.type == 'RGBA' and not i.is_linked)
        for l in list(n.outputs[2].links): to = l.to_socket; nt.links.remove(l); to.default_value = col
        nt.nodes.remove(n)

def paint(m):
    nt, p = m.node_tree, bsdf(m); c = tuple(p.inputs['Base Color'].default_value)[:3]; met = p.inputs['Metallic'].default_value
    lum = .2126 * c[0] + .7152 * c[1] + .0722 * c[2]; c = tuple(max(0, lum + (x - lum) * (VIVO.get(key, (1.25,))[0] if met > .2 else 1.)) for x in c); k = VIVO.get(key, (0, .58))[1] if met > .2 else .92   # la capa base real es más densa; el brillo lo pone el barniz
    vor = noise(nt, 1500, tex='ShaderNodeTexVoronoi'); sep = node(nt, 'ShaderNodeSeparateColor'); nt.links.new(vor.outputs['Color'], sep.inputs[0])
    lw = node(nt, 'ShaderNodeLayerWeight', Blend=.45)
    flop = mixc(nt, lw.outputs['Facing'], tuple(x * k for x in c), tuple(x * k * .28 for x in c))                      # capa base: vira a oscuro en rasante
    rough = ramp(nt, noise(nt, 2.2, 3).outputs[0], .3, .7, .33, .40)
    flake = node(nt, 'ShaderNodeVectorMath', operation='SUBTRACT'); nt.links.new(vor.outputs['Color'], flake.inputs[0]); flake.inputs[1].default_value = (.5, .5, .5)
    sc_ = node(nt, 'ShaderNodeVectorMath', operation='SCALE'); nt.links.new(flake.outputs[0], sc_.inputs[0]); sc_.inputs['Scale'].default_value = .10 if met > .2 else .0
    geo = node(nt, 'ShaderNodeNewGeometry'); add = node(nt, 'ShaderNodeVectorMath', operation='ADD'); nt.links.new(geo.outputs['Normal'], add.inputs[0]); nt.links.new(sc_.outputs[0], add.inputs[1])
    nz = node(nt, 'ShaderNodeVectorMath', operation='NORMALIZE'); nt.links.new(add.outputs[0], nz.inputs[0])
    setp(p, Base_Color=flop, Metallic=min(met, .72) if met > .2 else 0., Roughness=rough, Normal=nz.outputs[0], Coat_Weight=1., Coat_IOR=1.52,
         Coat_Roughness=ramp(nt, noise(nt, 9, 4).outputs[0], .35, .75, .006, .022), Coat_Normal=bump(nt, noise(nt, 190, 1).outputs[0], .00006))

def glass(m, tint, ior=1.5):
    nt = m.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); [nt.nodes.remove(n) for n in list(nt.nodes) if n != out]
    tr = node(nt, 'ShaderNodeBsdfTransparent', Color=(*tint, 1)); gl = node(nt, 'ShaderNodeBsdfGlossy', Roughness=.0); gl.inputs['Color'].default_value = (1, 1, 1, 1)
    mx = node(nt, 'ShaderNodeMixShader')
    # Fresnel (Schlick) con |N·V|: igual en ambas caras; el nodo estándar daría reflexión total por dentro
    g = node(nt, 'ShaderNodeNewGeometry'); dt = node(nt, 'ShaderNodeVectorMath', operation='DOT_PRODUCT'); nt.links.new(g.outputs['Normal'], dt.inputs[0]); nt.links.new(g.outputs['Incoming'], dt.inputs[1])
    def mth(op, a, b=None):
        n = node(nt, 'ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if hasattr(v, 'links'): nt.links.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[0]
    r0 = ((ior - 1) / (ior + 1)) ** 2; fres = mth('ADD', mth('MULTIPLY', mth('POWER', mth('SUBTRACT', 1., mth('ABSOLUTE', dt.outputs['Value'])), 5.), 1 - r0), r0)
    lp = node(nt, 'ShaderNodeLightPath'); ns = node(nt, 'ShaderNodeMath', operation='SUBTRACT'); ns.inputs[0].default_value = 1; nt.links.new(lp.outputs['Is Shadow Ray'], ns.inputs[1])
    f = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); nt.links.new(fres, f.inputs[0]); nt.links.new(ns.outputs[0], f.inputs[1])
    nt.links.new(f.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])

def edge(nt, r=.0012): return node(nt, 'ShaderNodeBevel', samples=6, Radius=r).outputs[0]                     # cantos con radio real
def plastic(m, col, lo, hi, scale=900, h=.00006):
    nt, p = m.node_tree, bsdf(m); setp(p, Base_Color=col, Metallic=0., Coat_Weight=0., Roughness=ramp(nt, noise(nt, 14, 5).outputs[0], .3, .7, lo, hi), Normal=bump(nt, noise(nt, scale, 2).outputs[0], h, prev=edge(nt)))
def metal(m, col, lo, hi, met=1., coat=0.):
    nt, p = m.node_tree, bsdf(m); setp(p, Base_Color=col, Metallic=met, Roughness=ramp(nt, noise(nt, 25, 5).outputs[0], .3, .7, lo, hi), Normal=edge(nt, .0008), Coat_Weight=coat, Coat_Roughness=.03)
def turned(m, col, axis_mat=None):
    """Cara torneada al diamante: surcos concéntricos finísimos (brillo anisótropo) bajo barniz."""
    nt, p = m.node_tree, bsdf(m); co = node(nt, 'ShaderNodeTexCoord').outputs['Object']; s = node(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(co, s.inputs[0])
    h = node(nt, 'ShaderNodeMath', operation='POWER'); r2 = node(nt, 'ShaderNodeCombineXYZ'); ax = 'YZ'
    nt.links.new(s.outputs['Y'], r2.inputs[0]); nt.links.new(s.outputs['Z'], r2.inputs[1]); ln = node(nt, 'ShaderNodeVectorMath', operation='LENGTH'); nt.links.new(r2.outputs[0], ln.inputs[0])
    nt.nodes.remove(h); w = node(nt, 'ShaderNodeTexNoise', Scale=1.0, Detail=3); w.noise_dimensions = '1D'; k = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); nt.links.new(ln.outputs['Value'], k.inputs[0]); k.inputs[1].default_value = 2600
    nt.links.new(k.outputs[0], w.inputs['W']); tg = node(nt, 'ShaderNodeTangent', direction_type='RADIAL', axis='X')
    setp(p, Base_Color=col, Metallic=1., Roughness=.24, Anisotropic=.65, Tangent=tg.outputs[0], Normal=bump(nt, w.outputs[0], .000012, prev=edge(nt, .0008)), Coat_Weight=.6, Coat_Roughness=.03)
def rubber(m):
    nt, p = m.node_tree, bsdf(m); d = noise(nt, 7, 6).outputs[0]
    setp(p, Base_Color=mixc(nt, d, (.013, .013, .014), (.030, .029, .028)), Metallic=0., Coat_Weight=0., Roughness=ramp(nt, noise(nt, 38, 6).outputs[0], .3, .7, .50, .78), Normal=bump(nt, noise(nt, 700, 3).outputs[0], .00012), Specular_IOR_Level=.42)
def hide(m, col, rough):
    nt, p = m.node_tree, bsdf(m); v = noise(nt, 420, tex='ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'
    old = p.inputs['Normal'].links[0].from_socket if base(m.name) == 'seat_insert' and p.inputs['Normal'].links else None
    setp(p, Base_Color=col, Roughness=rough, Metallic=0.); setp(p, Normal=old or bump(nt, ramp(nt, v.outputs[0], 0, .12, 0, 1), .00018))
def cloth(m, col): nt, p = m.node_tree, bsdf(m); setp(p, Base_Color=col, Roughness=.95, Sheen_Weight=.35, Normal=bump(nt, noise(nt, 900, 3).outputs[0], .0005))
def glow(m, col, e, white=None):
    p = bsdf(m); setp(p, Base_Color=col, Emission_Color=white or col, Emission_Strength=e, Roughness=.35)

G = {'glass': (.90, .935, .92), 'glass_front': (.93, .955, .94), 'glass_dark': (.66, .69, .685), 'lens': (.985, .99, .99), 'lens_smoke': (.70, .71, .73), 'lens_red': (.80, .10, .10), 'lens_dark_red': (.45, .03, .035)}
for m in bpy.data.materials:
    n = base(m.name); p = bsdf(m)
    if not p: continue
    nt = m.node_tree
    if n.startswith('paint'): paint(m)
    elif n in G: glass(m, G[n])
    elif n == 'tire': rubber(m)
    elif n == 'black_plastic': plastic(m, (.022, .022, .023), .46, .62)
    elif n == 'dark_plastic': plastic(m, (.040, .041, .043), .42, .58)
    elif n in ('grille_black', 'lamp_dark'): plastic(m, (.012, .012, .013), .30, .42, 500, .00002)
    elif n == 'gloss_black': setp(p, Base_Color=(.006, .006, .007), Roughness=.12, Metallic=0., Coat_Weight=1., Coat_Roughness=.012, Normal=edge(nt))
    elif n in ('chrome', 'lamp_chrome'): metal(m, (.80, .81, .82), .035, .085)
    elif n == 'chrome_dark': metal(m, (.22, .23, .24), .10, .18)
    elif n in ('silver', 'satin', 'metal_skid', 'grille_lip'): metal(m, (.50, .51, .52), .29, .32, .9, .25)
    elif n in ('wheel_machined', 'wheel_dark_face'): turned(m, (.60, .605, .61) if n == 'wheel_machined' else (.16, .165, .17))
    elif n == 'wheel_silver': metal(m, (.46, .47, .48), .24, .32, .9, .8)
    elif n in ('wheel_titan', 'wheel_graphite', 'wheel_mid'): metal(m, (.105, .11, .115), .26, .34, .9, .8)
    elif n in ('wheel_black', 'wheel_dark', 'wheel_lip'): metal(m, (.012, .012, .013), .20, .30, .3, .9)
    elif n == 'wheel_barrel': metal(m, (.05, .052, .055), .32, .45, .8)
    elif n == 'brake_disc': turned(m, (.42, .42, .42))
    elif n in ('caliper', 'metal_dark'): metal(m, (.10, .10, .105), .38, .55)
    elif n == 'under': setp(p, Base_Color=(.012, .012, .012), Roughness=.9)
    elif n in ('seat', 'seat_light'): hide(m, (.050, .050, .053), .46)
    elif n == 'seat_insert': hide(m, (.070, .070, .074), .55)
    elif n == 'interior_dark': plastic(m, (.045, .045, .048), .50, .66, 700, .00010)
    elif n == 'carpet': cloth(m, (.028, .028, .030))
    elif n in ('headliner', 'pillar'): cloth(m, (.36, .35, .33))
    elif n == 'belt': cloth(m, (.02, .02, .021))
    elif n == 'mirror': setp(p, Base_Color=(.86, .88, .89), Metallic=1., Roughness=.004)
    elif n == 'led_white': glow(m, (1, 1, 1), 3.2, (.93, .96, 1))
    elif n == 'led_soft': glow(m, (.85, .87, .88), .25)
    elif n == 'led_red': glow(m, (.80, .004, .002), .55)
    elif n == 'lamp_glass': setp(p, Base_Color=(.75, .82, .88), Metallic=0., Roughness=.02, Coat_Weight=1., Transmission_Weight=.85, IOR=1.5)

# ---------------------------------------------------------------- 2. geometría
def bounds(obs):
    P = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]; return Vector(map(min, zip(*P))), Vector(map(max, zip(*P)))
lo, hi = bounds(meshes); cut = lo.z + .007
for me in {o.data for o in meshes if o.name.startswith('rueda')}:                 # huella de contacto: 7 mm de aplastamiento y leve abombamiento del flanco
    o = next(q for q in meshes if q.data == me); mw = o.matrix_world; mi = mw.inverted(); cx = sum((mw @ Vector(c)).x for c in o.bound_box) / 8
    for v in me.vertices:
        w = mw @ v.co; h = w.z - lo.z
        if h < .075:
            b = math.exp(-((h - .035) / .022) ** 2) * .004; w.x += b * (1 if w.x > cx else -1)
            if w.z < cut: w.z = cut
            v.co = mi @ w
def pane(o, t=.004):
    """Cristal con espesor: cara exterior intacta, cara interior a 4 mm y canto propio, sin compartir normales."""
    me = o.data; nv = len(me.vertices); V = [v.co.copy() for v in me.vertices]; N = [Vector() for _ in V]
    for l, cn in zip(me.loops, me.corner_normals): N[l.vertex_index] += cn.vector
    N = [n.normalized() if n.length > 0 else Vector((0, 0, 1)) for n in N]; I = [v - n * t for v, n in zip(V, N)]
    F = [tuple(p.vertices) for p in me.polygons]; cnt = {}
    for f in F:
        for a, b in zip(f, f[1:] + f[:1]): cnt[(a, b)] = 1
    rim = [(a, b) for a, b in cnt if (b, a) not in cnt]; vs = V + I; fs = F + [tuple(nv + q for q in reversed(f)) for f in F]; cn = [N[q] for f in F for q in f] + [-N[q] for f in F for q in reversed(f)]
    for a, b in rim:
        k = len(vs); q = [V[b], V[a], I[a], I[b]]; vs += q; fs.append((k, k + 1, k + 2, k + 3)); n = (q[1] - q[0]).cross(q[2] - q[1]); cn += [n.normalized() if n.length > 1e-12 else N[a]] * 4
    new = bpy.data.meshes.new(me.name + '_4mm'); new.from_pydata(vs, [], fs); new.materials.append(me.materials[0]); new.polygons.foreach_set('use_smooth', [True] * len(fs)); new.normals_split_custom_set(cn); o.data = new
for o in meshes:
    if len(o.data.materials) == 1 and base(o.data.materials[0].name).startswith('glass'): pane(o)

# ---------------------------------------------------------------- 3. estudio
car = bpy.data.collections.new('vehiculo'); sc.collection.children.link(car); stu = bpy.data.collections.new('estudio'); sc.collection.children.link(stu)
for o in meshes: car.objects.link(o)
ctr = (lo + hi) / 2; H = hi.z - cut; L = hi.y - lo.y
def newmat(name): m = bpy.data.materials.new(name); m.use_nodes = True; return m
def cyc():
    prof = [(10 + 7 * math.sin(a), 7 - 7 * math.cos(a)) for a in [i / 24 * math.pi / 2 for i in range(25)]] + [(17, 14)]; V = [(ctr.x, ctr.y, cut)]; F = []; seg = 128; n = len(prof)
    for i in range(seg):
        a = 2 * math.pi * i / seg; V += [(ctr.x + r * math.cos(a), ctr.y + r * math.sin(a), cut + z) for r, z in prof]
    for i in range(seg):
        j = (i + 1) % seg; F.append((0, 1 + i * n, 1 + j * n)); F += [(1 + i * n + k, 1 + i * n + k + 1, 1 + j * n + k + 1, 1 + j * n + k) for k in range(n - 1)]
    me = bpy.data.meshes.new('ciclorama'); me.from_pydata(V, [], F); [setattr(f, 'use_smooth', True) for f in me.polygons]
    o = bpy.data.objects.new('estudio_ciclorama', me); stu.objects.link(o); m = newmat('suelo_estudio'); nt, p = m.node_tree, bsdf(m); me.materials.append(m)
    setp(p, Base_Color=(.40, .405, .413), Roughness=.21, Specular_IOR_Level=.4); return o
cyc()
wd = bpy.data.worlds.new('estudio'); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree
env = node(nt, 'ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(str(R / 'recursos' / 'studio_small_09_4k.hdr')); nt.nodes['Background'].inputs['Strength'].default_value = .20; nt.links.new(env.outputs[0], nt.nodes['Background'].inputs['Color'])
def softbox(name, loc, look, sx, sy, e, fade=.18, only=False):
    """Caja de luz de malla con caída suave en los bordes; only: ilumina el vehículo sin dibujarse en el suelo."""
    me = bpy.data.meshes.new(name); me.from_pydata([(-sx / 2, -sy / 2, 0), (sx / 2, -sy / 2, 0), (sx / 2, sy / 2, 0), (-sx / 2, sy / 2, 0)], [], [(3, 2, 1, 0)]); uv = me.uv_layers.new()
    for i, q in enumerate([(0, 1), (1, 1), (1, 0), (0, 0)]): uv.data[i].uv = q
    o = bpy.data.objects.new(name, me); stu.objects.link(o); o.location = ctr + Vector(loc); o.rotation_euler = (o.location - (ctr + Vector(look))).to_track_quat('Z', 'Y').to_euler()
    m = newmat(name); nt = m.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); nt.nodes.remove(bsdf(m)); me.materials.append(m)
    s = node(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(node(nt, 'ShaderNodeTexCoord').outputs['UV'], s.inputs[0]); f = None
    for ax, sz in (('X', sx), ('Y', sy)):
        d = node(nt, 'ShaderNodeMath', operation='PINGPONG'); nt.links.new(s.outputs[ax], d.inputs[0]); d.inputs[1].default_value = .5; r = node(nt, 'ShaderNodeMapRange', interpolation_type='SMOOTHERSTEP'); nt.links.new(d.outputs[0], r.inputs['Value']); r.inputs['From Max'].default_value = min(.5, fade * max(1, min(sx, sy) / sz * 1.6)) if sz == min(sx, sy) else fade
        if f: q = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); nt.links.new(f, q.inputs[0]); nt.links.new(r.outputs[0], q.inputs[1]); f = q.outputs[0]
        else: f = r.outputs[0]
    k = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); nt.links.new(f, k.inputs[0]); geo = node(nt, 'ShaderNodeNewGeometry'); k.inputs[1].default_value = e
    b = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); inv = node(nt, 'ShaderNodeMath', operation='SUBTRACT'); inv.inputs[0].default_value = 1; nt.links.new(geo.outputs['Backfacing'], inv.inputs[1]); nt.links.new(k.outputs[0], b.inputs[0]); nt.links.new(inv.outputs[0], b.inputs[1])
    em = node(nt, 'ShaderNodeEmission'); nt.links.new(b.outputs[0], em.inputs['Strength']); nt.links.new(em.outputs[0], out.inputs['Surface']); m.cycles.emission_sampling = 'FRONT' if hasattr(m, 'cycles') else 'AUTO'
    o.visible_camera = False; o.visible_shadow = False
    if only: o.light_linking.receiver_collection = car
    return o
def lights():
    softbox('caja_cenital', (0, 0, 3.6), (0, 0, 0), 4.4, 8.4, 6.4, .16)
    for s, e in ((1, 5.5), (-1, 4.5)): softbox(f'banco_lateral_{"izq" if s > 0 else "der"}', (s * 6.4, 0, 2.6), (0, 0, .3), 10.5, 1.7, e, .13, True)
    softbox('frontal', (1.0, -8.0, 2.2), (0, 0, 0), 6.0, 2.0, 4.5, .14, True); softbox('trasera', (1.0, 8.0, 2.3), (0, 0, 0), 6.0, 2.0, 4.5, .14, True)
    a = bpy.data.lights.new('luz_habitaculo', 'AREA'); a.shape = 'RECTANGLE'; a.size, a.size_y, a.energy = 1.0, 1.9, 5; o = bpy.data.objects.new('luz_habitaculo', a); stu.objects.link(o); o.location = (0, ctr.y - .15, cut + H * .87); o.visible_camera = o.visible_glossy = False; o.light_linking.receiver_collection = car
lights()

# ---------------------------------------------------------------- 4. cámara de 85 mm
cam = bpy.data.cameras.new('camara'); cam.sensor_width = 36; co = bpy.data.objects.new('camara', cam); stu.objects.link(co); sc.camera = co
DIR = {'frente34': (.68, -.84, .085), 'lateral': (1, -.02, .06), 'trasera34': (.68, .84, .10)}      # frente del coche hacia -Y, izquierda +X
fw = next(o for o in meshes if o.name == 'rueda_delantera_L'); wc = fw.matrix_world @ (sum((Vector(c) for c in fw.bound_box), Vector()) / 8)
part = lambda n: next((sum(bounds([o]), Vector()) / 2 for o in meshes if o.name == n), ctr)
DET = {'d_faro': (part('faro_L'), (.55, -.84, .15), 1.15), 'd_rueda': (wc, (.86, -.5, .10), .95), 'd_interior': (Vector((.35, wc.y + 1.35, cut + 1.2)), (.93, -.35, .22), 1.5), 'd_piloto': (part('piloto_L'), (.55, .84, .15), 1.15), 'd_emblema': (Vector((0, lo.y, cut + .75)), (.25, -.97, .10), 1.3), 'd_puerta': (Vector((hi.x - .1, wc.y + 1.5, cut + .85)), (.9, -.42, .15), 1.4)}
def aim(v):
    asp = sc.render.resolution_y / sc.render.resolution_x; cam.lens = 85; tx = 18 / 85; ty = tx * asp; cam.dof.use_dof = True
    if v in DET: tgt, d, w = DET[v]; d = Vector(d).normalized(); dist = w / 2 / tx; cam.dof.focus_distance = dist; cam.dof.aperture_fstop = 11
    else:
        d = Vector(DIR[v]).normalized(); tgt = Vector((ctr.x, ctr.y, cut + H * .45)); right = Vector((0, 0, 1)).cross(d).normalized(); up = d.cross(right)
        C = [Vector((x, y, z)) - tgt for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (cut, hi.z)]; dist = max(c.dot(d) + max(abs(c.dot(right)) / (tx * .97), abs(c.dot(up)) / (ty * .84)) for c in C) * .96
        cam.dof.focus_distance = dist - (.9 if v == 'lateral' else 1.8); cam.dof.aperture_fstop = 4
    co.location = tgt + d * dist; co.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); cam.shift_x = cam.shift_y = 0
    if v in DIR:                                       # centrado sobre la silueta real, no sobre la caja
        bpy.context.view_layer.update(); mi = co.matrix_world.inverted(); P = [mi @ (o.matrix_world @ q.co) for o in meshes for q in list(o.data.vertices)[::23]]; X = [-p.x / p.z for p in P]; Y = [-p.y / p.z for p in P]
        cam.lens = 85 * min(1.25, .90 * 2 * tx / (max(X) - min(X)), .70 * 2 * ty / (max(Y) - min(Y))); k = cam.lens / 36; cam.shift_x = (max(X) + min(X)) / 2 * k; cam.shift_y = (max(Y) + min(Y)) / 2 * k + .012
sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = SPP; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 12; c.glossy_bounces = 6; c.transparent_max_bounces = 32; c.sample_clamp_indirect = 8; c.caustics_reflective = False; c.caustics_refractive = False; sc.render.use_persistent_data = True
sc.render.resolution_x = W; sc.render.resolution_y = round(W * .625); sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EXP', .95))
if '--guardar' in sys.argv:
    aim('frente34'); sc.render.filepath = f'//../renders/{key}_frente34.png'; bpy.ops.file.pack_all(); (R / 'blend_fotorreal').mkdir(exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(R / 'blend_fotorreal' / f'{key}.blend'), compress=True, copy=True)
for v in views: aim(v); sc.render.filepath = str(OUT / f'{key}_{v}.png'); bpy.ops.render.render(write_still=True)
