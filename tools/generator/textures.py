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
    # cuero perforado, metal cepillado y piel de naranja del barniz
    y, x = np.mgrid[0:256, 0:256]; d = np.minimum(np.hypot((x % 32) - 8, (y % 32) - 8), np.hypot((x % 32) - 24, (y % 32) - 24)); h = np.clip((d - 3.0) / 2.5, 0, 1) * 2 + .25 * gaussian_filter(r.normal(size=(256, 256)), 1.6, mode='wrap') * 4; T['perf'] = _png(nrm(h, .45), 88)
    h = gaussian_filter(r.normal(size=(256, 256)), (.6, 14), mode='wrap'); T['brushed'] = _png(nrm(h / h.std(), .35), 86)
    h = gaussian_filter(r.normal(size=(256, 256)), 5, mode='wrap'); T['peel'] = _png(nrm(h / h.std(), .16))
    T['ui_nav'], T['ui_dash'] = ui_nav(), ui_dash(); return T


def _font(n):
    from PIL import ImageFont; from matplotlib.font_manager import findfont, FontProperties
    return ImageFont.truetype(findfont(FontProperties(family='DejaVu Sans')), n)


def ui_nav(W=768, H=330):
    '''Interfaz neutra de la pantalla central (mapa, música, clima).'''
    from PIL import ImageDraw
    im = Image.new('RGB', (W, H), '#0b0f14'); d = ImageDraw.Draw(im); r = np.random.default_rng(3); d.rectangle((0, 0, 470, H), fill='#18222c')
    for _ in range(26):
        x, y = r.integers(-40, 470), r.integers(0, H); w, h = r.integers(40, 110), r.integers(30, 80); d.rectangle((x, y, min(x + w, 466), y + h), fill='#202d39')
    for a in range(-300, 700, 95): d.line((a, H, a + 260, 0), fill='#34475a', width=5)
    for b in range(20, H, 78): d.line((0, b, 470, b - 30), fill='#2c3c4c', width=4)
    d.line((60, H, 175, 190, 300, 165, 345, 40), fill='#3f8cff', width=11, joint='curve'); d.polygon([(175, 168), (160, 204), (175, 196), (190, 204)], fill='#ffffff'); d.rectangle((470, 0, W, H), fill='#0e1318')
    d.rounded_rectangle((488, 16, W - 16, 196), 12, fill='#1a222b'); d.rounded_rectangle((502, 32, 602, 132), 8, fill='#7a3b2e'); d.ellipse((528, 58, 576, 106), fill='#d9a441'); d.text((616, 44), 'Radio', font=_font(24), fill='#eef2f5'); d.text((616, 78), '98.5 FM', font=_font(20), fill='#93a1ad')
    d.line((504, 158, W - 34, 158), fill='#3a4753', width=5); d.line((504, 158, 610, 158), fill='#e8edf1', width=5); d.rounded_rectangle((488, 210, W - 16, H - 16), 12, fill='#1a222b'); d.text((508, 238), '22.0\N{DEGREE SIGN}', font=_font(34), fill='#eef2f5'); d.text((650, 238), '22.0\N{DEGREE SIGN}', font=_font(34), fill='#eef2f5'); d.text((20, 12), '10:24', font=_font(24), fill='#eef2f5')
    b = io.BytesIO(); im.save(b, 'JPEG', quality=88); return b.getvalue()


def ui_dash(W=768, H=288):
    from PIL import ImageDraw
    im = Image.new('RGB', (W, H), '#090b0e'); d = ImageDraw.Draw(im)
    for cx, v, t in ((140, .30, 'rpm'), (W - 140, .0, 'km/h')):
        for i in range(33): a = np.radians(140 + i * 260 / 32); q = 112 if i % 4 else 104; d.line((cx + q * np.cos(a), 146 + q * np.sin(a), cx + 120 * np.cos(a), 146 + 120 * np.sin(a)), fill='#dfe5ea', width=3 if i % 4 == 0 else 1)
        d.arc((cx - 124, 22, cx + 124, 270), 140, 140 + 260 * max(v, .02), fill='#e23b2e', width=6); d.text((cx, 140), '0' if v == 0 else '0.8', font=_font(48), fill='#ffffff', anchor='mm'); d.text((cx, 186), t, font=_font(18), fill='#93a1ad', anchor='mm')
    d.text((W / 2, 60), 'P', font=_font(54), fill='#ffffff', anchor='mm'); d.text((W / 2, 130), '22\N{DEGREE SIGN}C', font=_font(24), fill='#c9d2d9', anchor='mm'); d.text((W / 2, 236), 'ODO 00012 km', font=_font(18), fill='#93a1ad', anchor='mm')
    b = io.BytesIO(); im.save(b, 'JPEG', quality=88); return b.getvalue()
