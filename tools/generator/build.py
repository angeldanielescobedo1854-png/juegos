"""Genera los GLB: python3 build.py [clave ...]"""
import sys, os, json, time, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
CARS = {'outlander-sport-2027': ('osport', 2027), 'outlander-sport-2026': ('osport', 2026), 'outlander-2027': ('outlander', '2027'), 'outlander-2026': ('outlander', '2026'), 'outlander-phev-2026': ('outlander', 'phev'), 'xpander-cross-2026': ('xpander', 'cross'), 'xpander-2026': ('xpander', 'base'), 'mirage-g4-2026': ('mirage', '2026'), 'l200-2027': ('l200', '2027'), 'l200-2026': ('l200', '2026'), 'l200-gsr-2026': ('l200', 'gsr')}
def main(keys, out):
    for k in keys:
        t = time.time(); mod, arg = CARS[k]; c, info = importlib.import_module('cars.' + mod).build(arg)
        d = os.path.join(out, k); os.makedirs(d, exist_ok=True); p = os.path.join(d, 'model.glb'); c.sc.bake = None if os.environ.get('NOBAKE') else (-1.9, info['batalla'] + 2.0, -1.75, 1.75); c.sc.write(p, dict(title=c.title, **info))
        print(k, 'tris', c.sc.tris(), c.sc.stats()[:9] if os.environ.get('V') else '', 'MB', round(os.path.getsize(p) / 1e6, 2), 's', round(time.time() - t, 1), flush=True)
if __name__ == '__main__':
    out = os.environ.get('OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../vehicles')); main(sys.argv[1:] or list(CARS), out)
