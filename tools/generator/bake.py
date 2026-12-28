"""Luz global horneada: por cada vértice lanza rayos contra la geometría real y guarda cuánta luz de estudio recibe
(cielo directo + rebote del suelo + rebote interior). También genera la sombra de contacto del suelo."""
import os, io, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh

SKIP = ('glass', 'lens')


def hemi(n):
    """Direcciones con densidad coseno (Hammersley)."""
    i = np.arange(n); u = (i + .5) / n; b = i.astype(np.uint32); r = np.zeros(n)
    f = .5
    while b.any(): r += f * (b & 1); b >>= 1; f /= 2
    p = 2 * np.pi * r; s = np.sqrt(u); return np.stack([s * np.cos(p), s * np.sin(p), np.sqrt(1 - u)], 1)


def frame(n):
    """Base tangente continua (Duff et al.)."""
    s = np.where(n[:, 2] >= 0, 1., -1.); a = -1 / (s + n[:, 2]); b = n[:, 0] * n[:, 1] * a
    return np.stack([1 + s * n[:, 0] ** 2 * a, s * b, -s * n[:, 0]], 1), np.stack([b, s + n[:, 1] ** 2 * a, -n[:, 1]], 1)


def bake(groups, inst, ext, rays=80, out=None):
    """groups: {(comp, mat): Mesh}; inst: [(comp, src, M, t)]. Devuelve {(comp, mat): luz 0..1} y PNG de la sombra."""
    src = {i[1] for i in inst}; tri = [m.v[m.f] for (c, k), m in groups.items() if c not in src and not k.startswith(SKIP)]
    for _, s_, M, t in inst: tri += [m.v[m.f] @ M.T + t for (c, k), m in groups.items() if c == s_ and not k.startswith(SKIP)]
    T = np.concatenate(tri).astype(np.float32); sc = rs.EmbreeScene(); TriangleMesh(sc, T); D = hemi(rays)
    # suelo
    x0, x1, y0, y1 = ext; nx, ny = 176, 104; gx = np.linspace(x0, x1, nx); gy = np.linspace(y0, y1, ny); G = np.stack(np.meshgrid(gx, gy, indexing='ij'), -1).reshape(-1, 2); Dg = hemi(400)
    def occ(O, d):
        return sc.run(O.astype(np.float32), d.astype(np.float32), query='OCCLUDED').astype(np.int64) if False else sc.run(O.astype(np.float32), d.astype(np.float32), query='INTERSECT')
    def gchunk(q):
        O = np.repeat(np.column_stack([q, np.full(len(q), .0006)]), len(Dg), 0); d = np.tile(Dg, (len(q), 1)); return (occ(O, d) < 0).reshape(len(q), -1).mean(1)
    ga = np.concatenate([gchunk(q) for q in np.array_split(G, 24)]).reshape(nx, ny); ga = gaussian_filter(ga, .8)
    def vis(P, N):
        t, b = frame(N); O = P + N * .0016; d = (D[None, :, :1] * t[:, None] + D[None, :, 1:2] * b[:, None] + D[None, :, 2:] * N[:, None]).reshape(-1, 3); O = np.repeat(O, len(D), 0)
        hit = occ(O, d) >= 0; dz = d[:, 2]; L = np.ones(len(d)); dn = dz < -1e-3; k = np.where(dn, -O[:, 2] / np.minimum(dz, -1e-3), 0); X = O[:, :2] + d[:, :2] * k[:, None]
        u = (X[:, 0] - x0) / (x1 - x0) * (nx - 1); v = (X[:, 1] - y0) / (y1 - y0) * (ny - 1); g = map_coordinates(ga, [u, v], order=1, mode='constant', cval=1.0)
        L = np.where(dn, .50 * g, .80 + .20 * np.clip(dz * 1.6, 0, 1)); L = np.where(hit, .085, L); return L.reshape(len(P), -1).mean(1)
    res = {}; I = {i[1]: i for i in inst}
    for (c, k), m in groups.items():
        P, N = m.v, m.n / np.maximum(np.linalg.norm(m.n, axis=1, keepdims=True), 1e-9)
        if k.startswith(SKIP): continue
        if c in I: _, _, M, t = I[c]; P, N = P @ M.T + t, N @ M.T
        q, ix, iv = np.unique(np.round(np.hstack([P, N]), 3), axis=0, return_index=True, return_inverse=True)
        a = np.concatenate([vis(P[j], N[j]) for j in np.array_split(ix, max(1, len(ix) // 4000))])[iv.ravel()]; a = np.clip(a / .80, 0, 1); res[c, k] = .42 + .58 * a if k.startswith('paint') else 0.16 + .84 * a
    if out:
        a = map_coordinates(1 - ga, np.mgrid[0:nx - 1:512j, 0:ny - 1:304j], order=3); e = np.minimum(np.minimum(np.linspace(0, 12, 512), np.linspace(12, 0, 512))[:, None], np.minimum(np.linspace(0, 8, 304), np.linspace(8, 0, 304))[None]).clip(0, 1)
        Image.fromarray((np.clip(a * e, 0, 1) * 255).astype(np.uint8)).save(out, optimize=True)
    return res
