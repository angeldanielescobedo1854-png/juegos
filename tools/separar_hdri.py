"""Copia un .blend fotorrealista dejando el HDRI como archivo aparte (misma carpeta). Uso: separar_hdri.py <clave>
Comprueba que geometría, materiales, objetos y render sean idénticos al archivo completo."""
import bpy, sys, os, hashlib, pathlib
import numpy as np
R = pathlib.Path(__file__).resolve().parents[1]; k = sys.argv[1]; H = 'studio_small_09_4k.hdr'
src, dst = R / f'blend_fotorreal/{k}.blend', R / f'blend_separado/{k}.blend'

def huella():
    h = hashlib.sha256(); d = bpy.data
    for m in sorted(d.meshes, key=lambda m: m.name):
        for n, a in sorted(m.attributes.items()):
            f = {'FLOAT': 'value', 'INT': 'value', 'BOOLEAN': 'value', 'INT8': 'value', 'FLOAT_COLOR': 'color', 'BYTE_COLOR': 'color', 'INT16_2D': 'value', 'INT32_2D': 'value', 'QUATERNION': 'value', 'FLOAT2': 'vector', 'FLOAT_VECTOR': 'vector'}.get(a.data_type)
            if f is None or not len(a.data): h.update(f'{m.name}{n}{a.data_type}'.encode()); continue
            w = {'FLOAT_COLOR': 4, 'BYTE_COLOR': 4, 'QUATERNION': 4, 'FLOAT_VECTOR': 3, 'FLOAT2': 2, 'INT16_2D': 2, 'INT32_2D': 2}.get(a.data_type, 1)
            b = np.empty(len(a.data) * w, {'INT': np.int32, 'INT8': np.int32, 'INT16_2D': np.int32, 'INT32_2D': np.int32, 'BOOLEAN': bool}.get(a.data_type, np.float32)); a.data.foreach_get(f, b); h.update(n.encode() + b.tobytes())
        h.update(str((m.name, len(m.polygons), [x and x.name for x in m.materials])).encode())
    for o in sorted(d.objects, key=lambda o: o.name): h.update(str((o.name, o.type, [tuple(r) for r in o.matrix_world], [(x.name, x.type) for x in o.modifiers], [c.name for c in o.users_collection])).encode())
    for t in [m.node_tree for m in sorted(d.materials, key=lambda m: m.name) if m.node_tree] + [w.node_tree for w in d.worlds if w.node_tree]:
        for n in t.nodes: h.update(str((n.name, n.type, [(i.name, tuple(i.default_value) if hasattr(i.default_value, '__len__') and not isinstance(i.default_value, str) else i.default_value) for i in n.inputs if hasattr(i, 'default_value')])).encode())
        h.update(str([(l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name) for l in t.links]).encode())
    for i in sorted(d.images, key=lambda i: i.name):
        if i.packed_file: h.update(i.name.encode() + i.packed_file.data)
        elif i.source == 'FILE': h.update(i.name.encode() + pathlib.Path(bpy.path.abspath(i.filepath)).read_bytes())
    return h.hexdigest()

def foto(n):
    s = bpy.context.scene; s.render.resolution_percentage = 100; s.render.resolution_x, s.render.resolution_y = 320, 200; s.cycles.samples = 4; s.cycles.use_denoising = False
    p = f"{os.environ.get('TMPDIR', '/tmp')}/{k}_{n}.png"; s.render.filepath = p; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(p); a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); return a

bpy.ops.wm.open_mainfile(filepath=str(src)); h0 = huella(); f0 = foto('a')
bpy.ops.wm.open_mainfile(filepath=str(src)); im = bpy.data.images[H]
assert bytes(im.packed_file.data) == (dst.parent / H).read_bytes(), 'el HDRI empaquetado no coincide'
bpy.context.preferences.filepaths.save_version = 0
im.filepath = str(dst.parent / H); im.unpack(method='REMOVE'); im.filepath_raw = '//' + H
bpy.ops.wm.save_as_mainfile(filepath=str(dst), compress=True, relative_remap=False, copy=True)
bpy.ops.wm.open_mainfile(filepath=str(dst)); h1 = huella(); f1 = foto('b')
print('##', k, 'MB', round(dst.stat().st_size / 1e6, 1), 'ruta', bpy.data.images[H].filepath, 'contenido idéntico', h0 == h1, 'dif. máx. render', float(abs(f0 - f1).max()))
