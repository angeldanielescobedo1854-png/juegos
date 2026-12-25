"""Scene 1 (2.0-5.0 s): original tabletop console with a built-in tube; camera orbits, then dives into the screen."""
from common import *
import common

def crt_material(img_strength):
    """Phosphor picture drawn in the shader: pixel horizon, stepped sun and one white pixel."""
    m = bpy.data.materials.new('crt'); m.use_nodes = True; g = NT(m)
    uv = g.n('ShaderNodeUVMap').outputs[0]; sp = g.n('ShaderNodeSeparateXYZ', {0: uv})
    W, H = 96., 60.
    px = g.m('FLOOR', g.m('MULTIPLY', sp.outputs[0], W)); py = g.m('FLOOR', g.m('MULTIPLY', sp.outputs[1], H))
    dx = g.m('SUBTRACT', px, W / 2); dy = g.m('SUBTRACT', py, 24.)
    r = g.m('SQRT', g.m('ADD', g.m('MULTIPLY', dx, dx), g.m('MULTIPLY', dy, dy)))
    sun = g.m('MULTIPLY', g.m('LESS_THAN', r, 17.), g.m('GREATER_THAN', dy, 0.))
    band = g.m('GREATER_THAN', g.m('MODULO', dy, 5.), .5); sun = g.m('MULTIPLY', sun, band)
    ramp = g.n('ShaderNodeValToRGB', {0: g.m('DIVIDE', dy, 17.)}); e = ramp.color_ramp.elements
    e[0].color = (*RED, 1); e[1].color = (*YELLOW, 1); x = e.new(.45); x.color = (*ORANGE, 1); ramp.color_ramp.interpolation = 'CONSTANT'
    # floor lines: perspective columns + rows below horizon
    d = g.m('ADD', g.m('SUBTRACT', 24., py), .5); below = g.m('LESS_THAN', py, 24.)
    col = g.m('LESS_THAN', g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('ADD', g.m('DIVIDE', g.m('MULTIPLY', dx, 1.15), d), .5)), .5)), g.m('DIVIDE', .75, d))
    row = g.m('LESS_THAN', g.m('FRACT', g.m('DIVIDE', 30., d)), .16); fl = g.m('MULTIPLY', below, g.m('MAXIMUM', col, row))
    hz = g.m('COMPARE', py, 24., .3)
    c = g.mixc(sun, (0.004, .002, .001), ramp.outputs[0]); c = g.mixc(g.m('MAXIMUM', fl, hz), c, ORANGE)
    # one white pixel, dead centre
    wp = g.m('MULTIPLY', g.m('COMPARE', px, W / 2, 1.1), g.m('COMPARE', py, 30., 1.1)); c = g.mixc(wp, c, (4, 4, 4))
    # dark gaps between pixels / scanlines
    fx = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('MULTIPLY', sp.outputs[0], W)), .5)); fy = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('MULTIPLY', sp.outputs[1], H)), .5))
    gap = g.m('MULTIPLY', g.m('LESS_THAN', fx, .43), g.m('LESS_THAN', fy, .40)); st = g.m('MULTIPLY', g.m('MULTIPLY_ADD', gap, .85, .15), img_strength)
    em = g.n('ShaderNodeEmission', {0: c, 1: st}).outputs[0]
    gl = g.n('ShaderNodeBsdfGlossy', {0: (1, 1, 1), 'Roughness': .06}).outputs[0]; fr = g.n('ShaderNodeFresnel', {0: 1.45}).outputs[0]
    g.out(g.n('ShaderNodeMixShader', {0: g.m('MULTIPLY', fr, .8), 1: em, 2: gl}).outputs[0], 1.); m.diffuse_color = (.5, .15, .02, 1); return m

SCREEN = dict(c=(0, .42, 1.62), tilt=math.radians(12), w=2.5, h=1.56)

def build_console(root=None, crt=2.2):
    R = root or empty('console')
    body = pbr('body', (.014, .013, .013), rough=.46, bump=.35, bscale=160, rough_var=.1)
    cheek = pbr('cheek', ORANGE, rough=.25, coat=1.); metal = pbr('metal', (.62, .6, .58), 1., .26, aniso=.6, rough_var=.12)
    dark = pbr('dark', (.004,)*3, rough=.3); chrome = pbr('chrome', (.8, .78, .75), 1., .08)
    red = pbr('redp', RED, rough=.16, coat=1.); yel = pbr('yelp', YELLOW, rough=.2, coat=1.); org = pbr('orgp', ORANGE, rough=.2, coat=1.); wht = pbr('whtp', (.8, .76, .7), rough=.3, coat=.5)
    prof = [(-1.75, .10), (-1.75, .42), (-.42, .86), (.12, 2.55), (.42, 2.72), (1.15, 2.60), (1.62, 1.1), (1.62, .10)]
    extrude_x(prof, 3.5, body, R, .07, name='hull')
    def grow(p, k):
        c = (0, 1.05); return [(y + (k if y > c[0] else -k), z + (k if z > c[1] else -k * .5)) for y, z in p]
    for s in (-1, 1): extrude_x(grow(prof, .07), .2, cheek, R, .05, loc=(s * 1.86, 0, 0), name='cheek')
    # screen: bezel + bulged tube
    S = empty('scr', R); S.location = SCREEN['c']; 
    n_y, n_z = 1.69, .54  # face direction from profile slope
    ang = math.atan2(.54, 1.69); S.rotation_euler = (math.pi / 2 - ang, 0, 0); S.location = (0, -.42 + .27 * 1.0 - .02, .86 + .845)
    outer = rounded_rect(3.1, 1.70, .16); inner = rounded_rect(2.62, 1.40, .24); n = len(outer)
    v = [(x, y, .0) for x, y in outer] + [(x, y, .10) for x, y in outer] + [(x * .985, y * .985, .12) for x, y in outer] + [(x * 1.03, y * 1.03, .12) for x, y in inner] + [(x, y, -.02) for x, y in inner]
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(4) for i in range(n)]
    mesh('bezel', v, f, dark, S, smooth=False, bevel=.012)
    nx, ny = 40, 26; v = []; uv = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, w = i / nx, j / ny; x, y = (u - .5) * 2.7, (w - .5) * 1.46
            v.append((x, y, .055 - .05 * (2 * u - 1) ** 2 - .035 * (2 * w - 1) ** 2)); uv.append((u, w))
    f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    o = mesh('tube', v, f, crt_material(crt), S, smooth=True); ul = o.data.uv_layers.new(name='UVMap')
    for l in o.data.loops: ul.data[l.index].uv = uv[l.vertex_index]
    # control deck
    D = empty('deck', R); a = math.atan2(.44, 1.33); D.location = (0, -1.085, .64); D.rotation_euler = (a, 0, 0)
    prism(rounded_rect(3.2, 1.14, .1), -.02, .035, metal, D, .012, name='deckplate')
    lathe([(.30, .03), (.30, .06), (.24, .10), (.10, .13), (.0001, .13)], dark, D, (-1.05, 0, 0))
    J = empty('stick', D); J.location = (-1.05, 0, .1); J.rotation_euler = (math.radians(-9), math.radians(7), 0)
    lathe([(.045, 0), (.045, .5)], chrome, J); lathe([(.19 * math.sin(math.pi * i / 24) + 1e-4, .62 - .19 * math.cos(math.pi * i / 24)) for i in range(25)], red, J)
    for x, y, m in ((.42, -.17, org), (.86, .02, yel), (1.30, .17, wht)):
        lathe([(.215, .03), (.215, .075), (.195, .09), (.175, .09), (.17, .05)], chrome, D, (x, y, 0))
        lathe([(.165, .03), (.165, .13), (.15, .152), (.10, .163), (.0001, .165)], m, D, (x, y, 0))
    # metal dial with knurling
    k = [((.2 + (.009 if i % 2 else 0)) * math.cos(2 * math.pi * i / 96), (.2 + (.009 if i % 2 else 0)) * math.sin(2 * math.pi * i / 96)) for i in range(96)]
    prism(k, .03, .17, metal, D, loc=(-.27, .06, 0), name='dial'); lathe([(.17, .17), (.165, .18), (.0001, .176)], chrome, D, (-.27, .06, 0)); box(.022, .12, .012, (-.27, .15, .184), org, D)
    for sx in (-1.5, 1.5):
        for sy in (-.47, .47): lathe([(.035, .03), (.035, .045), (.028, .05), (.0001, .05)], chrome, D, (sx, sy, 0), n=24)
    for i in range(9): box(.026, .26, .02, (-.36 + i * .055 + .0, -.36, .036), dark, D, .006)
    # three stripes over the hood, cartridge slot, vents
    for i, m in enumerate((red, org, yel)): extrude_x([(y, z + .012) for y, z in ((.10, 2.50), (.42, 2.715), (1.15, 2.595), (1.2, 2.45), (1.1, 2.4), (.42, 2.6), (.16, 2.45))], .11, m, R, .006, loc=(-1.25 + i * .15, 0, 0), name='stripe')
    box(1.1, .26, .1, (.55, .78, 2.655), dark, R, .02, (math.radians(-9.3), 0, 0)); box(.95, .15, .34, (.55, .78, 2.76), wht, R, .025, (math.radians(-9.3), 0, 0)); box(.7, .155, .13, (.55, .775, 2.84), org, R, .01, (math.radians(-9.3), 0, 0))
    for sx in (-1.5, 1.5):
        for y in (-1.45, 1.3): lathe([(.14, 0), (.14, .11), (.12, .11)], dark, R, (sx, y, 0), n=32)
    return R, S

if __name__ == '__main__':
    a = args(); s = reset(a.w, a.spp)
    R, S = build_console(); bpy.context.view_layer.update()
    # platform + stage floor
    plat = pbr('plat', (.008, .008, .009), rough=.12, coat=1., rough_var=.08, matte=0.)
    lathe([(3.6, -.35), (3.6, -.05), (3.52, 0), (.0001, 0)], plat, n=160); lathe([(3.63, -.09), (3.63, -.06)], emi('rim', ORANGE, 9, 0.), n=160)
    fl = box(80, 80, .1, (0, 0, -.42), pbr('floor', (.01, .01, .011), rough=.22, rough_var=.2, matte=0.))
    area((0, 1.2, 6.5), (0, 0, 1), 4.2, 300, (1, .93, .85), .5); area((-6, -1.5, 3.2), (0, 0, 1.3), .7, 260, (1, .42, .12), 4.5); area((6, 2.5, 3.0), (0, 0, 1.3), .6, 420, (1, .12, .04), 4.5)
    area((3.5, -6, 4.5), (0, 0, 1), 2.4, 110, (1, .85, .7), 1.2); area((0, 6, 3.5), (0, 0, 1.6), 5, 260, (1, .5, .2), .35)
    cam = camera(40, 7, 3.2)
    c = S.matrix_world @ Vector((0, 0, .05)); nrm = (S.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    def path(t):
        u = float(np.clip((t - 2) / 2.35, 0, 1)); ang = math.radians(lerp(-128, -84, ease_out(u, 1.6))); r = lerp(10.6, 9.2, u); z = lerp(1.2, 2.5, u)
        p = Vector((r * math.cos(ang), r * math.sin(ang), z)); tg = Vector((0, 0, 2.55)); L = lerp(40, 38, u)
        k = float(ease_io((t - 4.12) / .92, 3.2)); end = c + nrm * .055 + (S.matrix_world.to_3x3() @ Vector((.014, .012, 0)))
        p = p.lerp(end, k); tg = tg.lerp(end - nrm, min(1, k * 1.5)); return p, tg, .10 * math.sin(k * math.pi), lerp(L, 24, k), max((c - p).length if k > 0.2 else (Vector((0, -.7, 1.3)) - p).length, .1)
    bake_cam(cam, path, 48, 122)
    render(a)
