"""Tone-map EXR frames to small PNGs used on the studio screens: tex.py outdir dir..."""
import sys, glob, os, cv2, numpy as np
from view import load, tone
o = sys.argv[1]; os.makedirs(o, exist_ok=True)
for d in sys.argv[2:]:
    for p in sorted(glob.glob(d + '/*.exr')):
        q = f'{o}/{os.path.basename(p)[:4]}.png'
        if os.path.exists(q): continue
        r = cv2.resize(load(p)[0], (640, 360), interpolation=cv2.INTER_AREA); cv2.imwrite(q, (tone(r)[..., ::-1] * 255).astype(np.uint8))
