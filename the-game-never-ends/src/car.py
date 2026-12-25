"""Original futuristic racer, modelled as a loft. Forward = +Y. ~4.8 long, 2.2 wide."""
from common import *

def build_car(root=None):
    R = root or empty('car')
    org = pbr('paint', (1., .16, .008), metal=.25, rough=.22, coat=1.); blk = pbr('carbon', (.012, .012, .013), rough=.3, coat=.8, rough_var=.1)
    gl = pbr('canopy', (.003, .003, .004), rough=.04, coat=1., spec=1.); mt = pbr('alloy', (.55, .53, .5), 1., .24); ty = pbr('tyre', (.012,) * 3, rough=.7)
    head = emi('head', (1., .82, .55), 30); tail = emi('tail', (1., .05, .012), 24); line = emi('line', YELLOW, 7); wht = pbr('white', (.8, .77, .72), rough=.25, coat=1.)
    # stations: y, halfwidth, floor z, shoulder z, centre-top z
    st = [(-2.36, .86, .40, .74, .80), (-2.2, .98, .30, .84, .86), (-1.75, 1.08, .20, .93, .90), (-1.35, 1.10, .15, .95, .93), (-.95, 1.04, .13, .84, .96), (-.4, .90, .12, .66, .94), (.2, .86, .12, .60, .84),
          (.75, .95, .12, .66, .70), (1.2, 1.05, .13, .76, .60), (1.6, 1.06, .15, .74, .50), (2.0, .98, .17, .58, .40), (2.3, .80, .19, .40, .31), (2.46, .5, .21, .29, .25)]
    prof = lambda w, z0, zs, zt: [(0, z0), (w * .62, z0), (w * .93, z0 + .02), (w, z0 + (zs - z0) * .38), (w * .97, zs - .07), (w * .86, zs + .015), (w * .66, lerp(zs, zt, .35) - .035), (w * .42, zt - .015), (0, zt)]
    v = []; f = []; mi = []; m = 9
    for y, w, a, b, c in st:
        h = prof(w, a, b, c); v += [(x, y, z) for x, z in h] + [(-x, y, z) for x, z in h[1:-1]]
    ring = list(range(9)) + [15, 14, 13, 12, 11, 10, 9]; N = 16
    for i in range(len(st) - 1):
        for k in range(16):
            f.append((i * N + ring[k], i * N + ring[(k + 1) % 16], (i + 1) * N + ring[(k + 1) % 16], (i + 1) * N + ring[k])); kk = min(k, 15 - k)
            mi.append(1 if kk <= 2 else (1 if kk == 6 and 3 < i < 9 else 0))
    f += [tuple(ring), tuple((len(st) - 1) * N + r for r in ring)]; mi += [1, 1]
    body = mesh('body', v, f, org, R, smooth=True, sub=2); body.data.materials.append(blk); body.data.polygons.foreach_set('material_index', mi); body.data.update()
    cuts = []
    for sx in (-1, 1):
        for y, r in ((-1.42, .47), (1.42, .44)):
            c = lathe([(r, -.3), (r, .3)], blk, None, (sx * 1.02, y, .40), (0, math.pi / 2, 0)); c.modifiers.clear(); c.hide_render = True; cuts.append(c)
            b = body.modifiers.new('cut', 'BOOLEAN'); b.object = c; b.operation = 'DIFFERENCE'; b.solver = 'EXACT'
    for c in cuts: c.parent = R; c.hide_viewport = False
    # canopy
    nu, nv = 28, 14; v = []; f = []
    for j in range(nv + 1):
        for i in range(nu):
            a = 2 * math.pi * i / nu; e = math.pi / 2 * j / nv; y = math.sin(a) * math.cos(e); x = math.cos(a) * math.cos(e)
            v.append((x * (.60 - .16 * max(0, y) - .10 * max(0, -y)), -.22 + y * (1.25 if y > 0 else 1.45), .60 + .62 * math.sin(e) ** .85 - .10 * max(0, y)))
    f = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(nv) for i in range(nu)]
    mesh('canopy', v, f, gl, R, smooth=True)
    extrude_x([(-1.75, .92), (-.9, 1.16), (-.2, 1.225), (.2, 1.19), (-.25, 1.255), (-.95, 1.26), (-1.85, 1.24)], .035, org, R, .01)  # spine fin
    # wing, endplates, splitter, diffuser
    box(2.05, .40, .035, (0, -2.22, 1.24), blk, R, .015, (math.radians(-9), 0, 0)); box(2.05, .035, .05, (0, -2.41, 1.285), line, R)
    for s in (-1, 1):
        box(.03, .56, .30, (s * 1.03, -2.20, 1.16), org, R, .012); box(.04, .22, .42, (s * .42, -2.12, 1.03), blk, R, .012, (math.radians(-14), 0, 0))
        box(.05, 2.1, .06, (s * .99, 0, .14), blk, R, .02); box(.018, 1.7, .018, (s * 1.02, 0, .16), line, R)
        # lights
        box(.52, .10, .035, (s * .62, 2.13, .475), head, R, rot=(math.radians(-35), 0, s * -.42)); box(.30, .06, .022, (s * .70, 1.98, .565), head, R, rot=(math.radians(-35), 0, s * -.42))
        box(.36, .04, .20, (s * .62, -2.33, .58), blk, R, .02)
        for r, d in ((.47, .40),): lathe([(.075, 0), (.075, .14), (.06, .14), (.055, .06), (.0001, .06)], mt, R, (s * .16, -2.40, .40), (math.pi / 2, 0, 0), n=32)
    box(1.72, .05, .045, (0, -2.385, .735), tail, R, .01)
    for s in (-1, 1): box(.05, .05, .20, (s * .84, -2.36, .64), tail, R, .01)
    for i in range(-3, 4): box(.025, .40, .16, (i * .2, -2.22, .27), blk, R, .006)
    box(1.75, .5, .03, (0, 2.25, .165), blk, R, .012); box(.10, 1.05, .012, (0, 1.75, .515), wht, R, rot=(math.radians(-18.5), 0, 0))
    # wheels
    W = []
    for s in (-1, 1):
        for y, r in ((-1.42, .42), (1.42, .39)):
            H = empty('wh', R); H.location = (s * .93, y, r); K = empty('spin', H); W.append((K, r)); rot = (0, s * math.pi / 2, 0)
            G = empty('g', K); G.rotation_euler = rot
            lathe([(r * .74, -.15), (r * .97, -.15), (r, -.11), (r, .11), (r * .97, .15), (r * .74, .15)], ty, G); lathe([(r * .76, -.14), (r * .76, .15), (r * .70, .15), (r * .66, .02), (.0001, .02)], blk, G)
            for i in range(10):
                a = 2 * math.pi * i / 10; box(r * .62, .035, .03, (math.cos(a) * r * .38, math.sin(a) * r * .38, .10), mt, G, .008, (0, .12, a))
            lathe([(.075, .08), (.075, .14), (.05, .155), (.0001, .155)], org, G, n=32); tube([(r * .715 * math.cos(k * math.pi / 24), r * .715 * math.sin(k * math.pi / 24), .15) for k in range(48)], .008, line, G, True, res=2)
    return R, W
def car_objs(R): return [o for o in R.children_recursive if o.type in ('MESH', 'CURVE') and not o.hide_render]

if __name__ == '__main__':
    a = args(); s = reset(a.w, a.spp); R, W = build_car(); box(60, 60, .1, (0, 0, -.05), pbr('f', (.02,) * 3, rough=.2, matte=0.))
    area((0, 0, 6), (0, 0, 0), 5, 500, (1, .9, .8), 1); area((-6, -5, 3), (0, 0, .6), 4, 300, (1, .5, .2), .5); area((6, 5, 3), (0, 0, .6), 4, 400, (1, .25, .1), .5); area((3, -8, 3), (0, 0, .6), 3, 160)
    cam = camera(42); bpy.context.view_layer.update()
    A = [(4.5, -6, 2.2), (-4, 6.2, 1.6), (0, -7, 1.7), (7.5, 0, 1.4)]
    cl = Cloud('c', cube_mat()); vox = {}
    def up(t):
        i = round(t * FPS); look(cam, A[i % 4], (0, 0, .55)); bpy.context.view_layer.update()
        if i >= 4:
            for o in car_objs(R): o.hide_render = True
            sz = [.30, .15, .08][(i - 4) % 3]; P, C = voxelize(car_objs2, sz, thick=.5); print(sz, len(P)); cl.set(P, sz * .94, C, .25)
        else: cl.set(np.zeros((0, 3)), 1, np.zeros((0, 3)), 0)
    car_objs2 = car_objs(R); s.render.use_motion_blur = False; render(a, up)
