"""Imagenes que dependen del plano: plano, plano_mod, radiografia, espejos y malla. uso: gen_extra.py <escena.json> <proyecto>"""
import sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
salas, huecos = json.load(open(sys.argv[1])); P = sys.argv[2]; rng = np.random.default_rng(17); F = lambda n, t: ImageFont.truetype(f'{P}/assets/fonts/{n}.ttf', t)
def ruido(w, h, e): return np.asarray(Image.fromarray((rng.random((max(2, h // e), max(2, w // e))) * 255).astype('uint8')).resize((w, h), Image.BICUBIC), float) / 255
def papel(w, h, c=(222, 208, 176)):
    n = .5 * ruido(w, h, 160) + .3 * ruido(w, h, 40) + .2 * ruido(w, h, 3); a = np.array(c)[None, None] * (.78 + .26 * n[..., None]); y, x = np.mgrid[0:h, 0:w]; b = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y)); a *= (1 - .3 * np.exp(-b / 22.))[..., None]; return Image.fromarray(a.clip(0, 255).astype('uint8'))
N = {'A1': 'RECEPCIÓN', 'A2': 'OFICINA', 'A3': 'ASEOS', 'A4': 'COMEDOR', 'A5': 'COCINA', 'HX': '', 'B0': 'DORMITORIOS', 'C4': 'TEATRO', 'C1': 'JUEGOS', 'C2': 'DIBUJO', 'C3': 'SIESTA', 'C5': 'JUGUETES', 'D0': 'MEDICINA', 'D6': 'ENFERMERÍA', 'D7': 'ARCHIVO', 'D5': 'CONSULTA', 'D4': 'RX', 'D8': 'ESC.', 'ELV': 'ASC.'}
def plano(mod):
    W, H = 1280, 960; im = papel(W, H, (150, 172, 180) if not mod else (196, 190, 166)); d = ImageDraw.Draw(im); tin = (26, 44, 66) if not mod else (52, 46, 40); e = 16.2; ox, oy = 38 * e, 53 * e
    X = lambda x, z: (x * e + ox + 30, z * e + oy)
    for i in range(0, W, 40): d.line([(i, 0), (i, H)], fill=tuple(int(c * .55 + q * .45) for c, q in zip(im.getpixel((5, 400)), (120, 140, 150))), width=1)
    for s, x0, z0, x1, z1, y in salas:
        if s == 'EXT' or s[0] in 'FGE' and s != 'ELV': continue
        d.rectangle([X(x0, z0), X(x1, z1)], outline=tin, width=4)
        n = N.get(s, '')
        if n:
            f = F('texto', 17 if x1 - x0 > 7 else 12); c = X((x0 + x1) / 2, (z0 + z1) / 2); d.text(c, n, fill=tin, font=f, anchor='mm')
    for a, b, eje, en, pos, w, t in huecos:
        if a[0] in 'FGE' or t in ('ventana', 'tapiada', 'espejo'): continue
        q = [X(pos - w / 2, en), X(pos + w / 2, en)] if eje == 'z' else [X(en, pos - w / 2), X(en, pos + w / 2)]; d.line(q, fill=im.getpixel((9, 9)), width=6)
    d.rectangle([24, 24, W - 24, H - 24], outline=tin, width=3); d.rectangle([W - 430, H - 150, W - 24, H - 24], outline=tin, width=3); d.text((W - 415, H - 140), 'COMPLEJO N.º 17', fill=tin, font=F('titulo', 34)); d.text((W - 415, H - 96), 'PLANTA BAJA — E 1:200 — 1971', fill=tin, font=F('texto', 18)); d.text((W - 415, H - 66), 'REVISADO: 14 NOV 1979', fill=tin, font=F('maquina', 20))
    if mod: # lapiz rojo: alguien midio lo que no estaba
        r = (150, 26, 20)
        def tr(p, w=4):
            q = []
            for (a, b), (c, f) in zip(p, p[1:]):
                n = max(2, int(np.hypot(c - a, f - b) / 14)); q += [(a + (c - a) * i / n + rng.normal(0, 1.3), b + (f - b) * i / n + rng.normal(0, 1.3)) for i in range(n + 1)]
            d.line(q, fill=r, width=w, joint='curve')
        for _ in range(2): tr([X(1.6, -23.5), X(12, -23.5), X(12, -40), X(15, -40), X(15, -20.5), X(1.6, -20.5), X(1.6, -23.5)])
        tr([X(15, -32), X(27, -32), X(27, -22), X(15, -22)]); tr([X(10, -40), X(10, -58 + 5.4)], 5); tr([X(30, -40), X(30, -58 + 5.4)], 5); tr([X(15, -40), X(30, -40)])
        d.text(X(16.5, -45), '¿y esto?', fill=r, font=F('mano', 54)); d.text(X(16, -30), '14 pasos de más', fill=r, font=F('mano', 40)); d.text(X(-33, -45), 'Medido tres veces.', fill=r, font=F('mano', 44)); d.text(X(-33, -41), 'Por fuera no cabe.', fill=r, font=F('mano', 44))
    im.filter(ImageFilter.GaussianBlur(.6)).save(f'{P}/assets/papel/{"plano_mod" if mod else "plano"}.jpg', quality=88)
plano(False); plano(True)
# radiografia: dos craneos superpuestos, uno sin rostro
W, H = 960, 440; y, x = np.mgrid[0:H, 0:W].astype(float); a = np.zeros((H, W))
def el(cx, cy, rx, ry, v, s=6): return v / (1 + np.exp(np.clip((np.hypot((x - cx) / rx, (y - cy) / ry) - 1) * min(rx, ry) / s, -40, 40)))
for cx, cara in [(170, 1), (480, 1), (790, 0)]:
    a += el(cx, 180, 104, 128, .55) - el(cx, 180, 92, 116, .22) + el(cx, 275, 62, 78, .28) + el(cx, 400, 34, 90, .35)
    for k in range(6): a += el(cx, 330 + k * 19, 30, 6, .16, 3)
    if cara:
        for s in (-1, 1): a -= el(cx + s * 38, 205, 25, 21, .30, 4)
        a -= el(cx, 252, 12, 22, .25, 4)
        for k in range(8): a += el(cx - 35 + k * 10, 300, 4, 11, .22, 2)
a = a.clip(0, 1) * (.85 + .3 * ruido(W, H, 30)) + .05 * ruido(W, H, 2); a[:, 316:324] = 0; a[:, 636:644] = 0; im = Image.fromarray((np.stack([a * .72, a * .88, a], -1) * 255).clip(0, 255).astype('uint8')); d = ImageDraw.Draw(im)
for i, t in enumerate(['R. 211', 'R. 212', 'R. 213']): d.text((22 + i * 320, 14), t, fill=(200, 220, 230), font=F('maquina', 24))
im.save(f'{P}/assets/papel/radio_x.jpg', quality=88)
# espejo viejo: azogue comido y vaho
W, H = 1024, 300; n = .6 * ruido(W, H, 60) + .4 * ruido(W, H, 9); y, x = np.mgrid[0:H, 0:W]; b = np.minimum(np.minimum(x % 341, 341 - x % 341), np.minimum(y, H - y)); m = np.clip((n - .55) * 4 + np.exp(-b / 26.) * 1.4, 0, 1); c = np.array([70, 80, 78])[None, None] * (.55 + .5 * (y / H)[..., None]) * (.8 + .3 * n[..., None]); c = c * (1 - m[..., None]) + np.array([24, 20, 15]) * m[..., None]; c[:, (np.arange(W) % 341) < 7] = [40, 34, 26]; Image.fromarray(c.clip(0, 255).astype('uint8')).save(f'{P}/assets/papel/espejo_a.jpg', quality=88)
im = Image.new('RGBA', (256, 256), (120, 118, 110, 0)); d = ImageDraw.Draw(im)
for k in range(-4, 9): d.line([(k * 64, 0), (k * 64 + 256, 256)], fill=(96, 92, 84, 255), width=7); d.line([(k * 64, 256), (k * 64 + 256, 0)], fill=(112, 104, 92, 255), width=7)
im.save(f'{P}/assets/tex/malla.png')
if len(sys.argv) > 3:
    for n in ['vestibulo', 'comedor', 'nueve', 'pasillo', 'monitor']: papel(640, 480, (90, 80, 62)).save(f'{P}/assets/papel/foto_{n}.jpg')
