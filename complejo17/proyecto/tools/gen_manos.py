"""Mano derecha con manga: poses 'agarra' (linterna) y 'abre' (extendida). SDF -> marching cubes.
uso: python3 gen_manos.py <carpeta_glb>"""
import sys, numpy as np, trimesh
from skimage import measure
def cap(P, a, b, ra, rb):
    a, b = np.array(a, float), np.array(b, float); ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(P - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
def sm(a, b, k): h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def elip(P, c, r): q = (P - np.array(c)) / np.array(r); return (np.linalg.norm(q, axis=-1) - 1) * min(r)
# ejes: -z hacia delante, +y arriba, +x derecha; muneca en el origen, unidades en cm
def dedos(pose):
    base = [(-3.3, .3, -8.6), (-1.1, .7, -9.2), (1.1, .5, -8.9), (3.0, 0, -8.0)]; largo = [(4.3, 2.6, 2.0), (4.8, 3.0, 2.1), (4.4, 2.8, 2.1), (3.4, 2.1, 1.8)]; rad = [.88, .92, .88, .76]; R = []
    for i, (b, l, r) in enumerate(zip(base, largo, rad)):
        p = np.array(b, float); a = 0.; seg = []
        cur = [1.25, 1.35, .95] if pose == 'agarra' else [.22 + .07 * i, .28 + .05 * i, .2]
        ab = [-.10, -.02, .05, .13][i] * (1.6 if pose == 'abre' else .4)
        for k in range(3):
            a += cur[k]; d = np.array([np.sin(ab), -np.sin(a), -np.cos(a) * np.cos(ab)]); q = p + d * l[k]; seg.append((p, q, r * (1 - .09 * k), r * (1 - .09 * (k + 1)))); p = q
        R.append(seg)
    if pose == 'agarra': t = [((-3.0, -1.2, -2.6), (-4.9, -2.6, -5.0), 1.35, 1.1), ((-4.9, -2.6, -5.0), (-4.2, -4.0, -7.4), 1.1, .95), ((-4.2, -4.0, -7.4), (-2.6, -4.6, -8.8), .95, .8)]
    else: t = [((-2.8, -.8, -2.6), (-5.6, -1.6, -5.0), 1.35, 1.1), ((-5.6, -1.6, -5.0), (-7.0, -2.1, -8.0), 1.08, .95), ((-7.0, -2.1, -8.0), (-7.4, -2.6, -10.4), .95, .78)]
    R.append(t); return R
def mano(pose, paso=.24):
    lo, hi = np.array([-10, -9, -22.]), np.array([6.5, 4.5, 4.]); n = np.ceil((hi - lo) / paso).astype(int); g = np.stack(np.meshgrid(*[lo[i] + np.arange(n[i]) * paso for i in range(3)], indexing='ij'), -1)
    d = elip(g, (0, -.2, -4.6), (4.0, 1.75, 5.2)); d = sm(d, cap(g, (-2.4, 0, -4), (-3.0, .2, -8.4), 1.35, 1.1), 1.2); d = sm(d, cap(g, (2.2, -.2, -3.6), (2.8, 0, -7.8), 1.3, 1.0), 1.2); d = sm(d, cap(g, (0, 0, 4), (0, 0, -1), 2.55, 2.35), 1.4); d = sm(d, elip(g, (-2.2, -1.5, -3.2), (1.7, 1.3, 2.6)), .8)
    for k, seg in enumerate(dedos(pose)):
        f = None
        for a, b, ra, rb in seg: c = cap(g, a, b, ra, rb); f = c if f is None else sm(f, c, .28)
        d = sm(d, f, .55)
    v, f, _, _ = measure.marching_cubes(d, 0); v = v * paso + lo; m = trimesh.Trimesh(v, f[:, ::-1]); trimesh.smoothing.filter_taubin(m, iterations=8)
    try: m = m.simplify_quadric_decimation(face_count=2600)
    except Exception: pass
    return m
def manga():
    s, ni, nj = [], 18, 40
    for i in range(ni):
        z = 1.2 + i * 1.9; r = 3.35 + i * .13
        for j in range(nj):
            a = 2 * np.pi * j / nj; w = r + .16 * np.sin(3 * a + z * .9) + .20 * np.sin(z * 1.25 + 1.4 * np.sin(a)) + (.18 if i < 2 else 0); s.append((np.cos(a) * w, np.sin(a) * w * .94, z))
    f = []
    for i in range(ni - 1):
        for j in range(nj): a, b = i * nj + j, i * nj + (j + 1) % nj; c, d = a + nj, b + nj; f += [(a, b, c), (b, d, c)]
    k = len(s); s += [(np.cos(2 * np.pi * j / nj) * 2.4, np.sin(2 * np.pi * j / nj) * 2.3, 2.6) for j in range(nj)]
    for j in range(nj): a, b = j, (j + 1) % nj; f += [(a, k + j, b), (b, k + j, k + (j + 1) % nj)]
    m = trimesh.Trimesh(np.array(s), np.array(f), process=False); return m
def con_uv(m, e):
    v = m.vertices; uv = np.stack([np.arctan2(v[:, 1], v[:, 0]) / 6.2832 * 3, v[:, 2] * e], -1); mt = trimesh.visual.material.PBRMaterial(name='x'); return trimesh.Trimesh(v * .01, m.faces, vertex_normals=m.vertex_normals, visual=trimesh.visual.TextureVisuals(uv=uv, material=mt), process=False)
for p in ['agarra', 'abre']: con_uv(mano(p), .1).export(f'{sys.argv[1]}/mano_{p}.glb')
con_uv(manga(), .06).export(f'{sys.argv[1]}/manga.glb'); print('ok')
