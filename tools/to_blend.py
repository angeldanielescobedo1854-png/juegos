"""Convierte vehicles/<clave>/model.glb a blend/<clave>.blend (comprimido y con texturas dentro)."""
import bpy, sys, pathlib
R = pathlib.Path(__file__).resolve().parents[1]
for k in sys.argv[1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(R / 'vehicles' / k / 'model.glb'))
    bpy.ops.file.pack_all()
    out = R / 'blend' / f'{k}.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(out))
    print('OK', k, sum(o.type == 'MESH' for o in bpy.data.objects), 'mallas', len(bpy.data.images), 'imagenes', round(out.stat().st_size / 1e6, 1), 'MB')
