"""Texturas procedurales en mosaico (pequeñas, embebidas en cada GLB)."""
import io, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter


def _png(a, q=None):
    b = io.BytesIO(); im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    im.save(b, 'JPEG', quality=q) if q else im.save(b, 'PNG', optimize=True); return b.getvalue()


def nrm(h, k):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    n = np.stack([-gx, gy, np.ones_like(h)], 2); n /= np.linalg.norm(n, axis=2, keepdims=True); return n * 127.5 + 127.5


def make():
    r = np.random.default_rng(7); T = {}
    # escamas metálicas: celdas con normales aleatorias
    n = 256; p = r.random((900, 2)) * n; yy, xx = np.mgrid[0:n, 0:n]; best = np.full((n, n), 1e9); idx = np.zeros((n, n), int)
    for i, (a, b) in enumerate(p):
        dx = np.abs(xx - a); dx = np.minimum(dx, n - dx); dy = np.abs(yy - b); dy = np.minimum(dy, n - dy); d = dx * dx + dy * dy; m = d < best; best[m] = d[m]; idx[m] = i
    v = r.normal(0, .16, (900, 2))[idx]; f = np.dstack([v, np.ones((n, n))]); f /= np.linalg.norm(f, axis=2, keepdims=True); T['flakes'] = _png(f * 127.5 + 127.5, 88)
    # grano de plástico
    h = gaussian_filter(r.normal(size=(256, 256)), 1.6, mode='wrap'); h /= h.std(); T['grain'] = _png(nrm(np.clip(h, -.6, 1.6), .55), 86)
    # tela / cuero perforado
    y, x = np.mgrid[0:128, 0:128]; w = np.sin(x * 2 * np.pi / 8) * np.cos(y * 2 * np.pi / 8) + .3 * r.normal(size=(128, 128)); T['fabric'] = _png(nrm(gaussian_filter(w, .7, mode='wrap'), .5), 86)
    h = gaussian_filter(r.normal(size=(256, 256)), 2.6, mode='wrap'); h = np.abs(h / h.std()); T['leather'] = _png(nrm(np.minimum(h, .7), .9), 86)
    # goma
    h = gaussian_filter(r.normal(size=(128, 128)), 1.0, mode='wrap'); T['rubber'] = _png(nrm(h / h.std(), .18), 84)
    # panal de parrilla / rejilla óptica de faro
    y, x = np.mgrid[0:128, 0:128] / 128.; l = np.abs((x * 4) % 1 - .5) * 2; T['flute'] = _png(nrm(np.sqrt(1 - np.clip(l, 0, .98) ** 2), 3.0), 86)
    a = ((x * 4 % 1 - .5) ** 2 + (y * 4 % 1 - .5) ** 2); T['reflex'] = _png(nrm(np.sqrt(np.clip(.3 - a, 0, 1)) * 3, 2.0), 86)
    return T
