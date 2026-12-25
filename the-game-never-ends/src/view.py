"""Contact sheet of rendered EXRs: view.py out.png w cols a.exr b.exr ..."""
import sys, numpy as np, cv2, OpenEXR
def load(p):
    k = {}
    for q in OpenEXR.File(p, separate_channels=True).parts: k.update({(q.name() or '') + '|' + n: v.pixels for n, v in q.channels.items()})
    g = lambda s: next(v for n, v in k.items() if n.endswith(s))
    return np.dstack([g('Combined.' + x) for x in 'RGB']).astype(np.float32), k
def tone(x):
    x = np.maximum(x, 0) * .9; y = (x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14); return np.clip(y, 0, 1) ** (1 / 2.2)
if __name__ == '__main__':
    o, w, cols = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); im = []
    for p in sys.argv[4:]:
        r, _ = load(p); r = cv2.resize(r, (w, w * 9 // 16), interpolation=cv2.INTER_AREA); im.append((tone(r)[..., ::-1] * 255).astype(np.uint8))
    while len(im) % cols: im.append(im[0] * 0)
    cv2.imwrite(o, np.vstack([np.hstack(im[i:i + cols]) for i in range(0, len(im), cols)]))
