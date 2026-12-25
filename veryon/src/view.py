"""quick contact sheet of EXR frames: view.py out.png cols a.exr b.exr ..."""
import sys, numpy as np, cv2, OpenEXR
def load(p):
    with OpenEXR.File(p) as f: return {k: np.array(v.pixels) for q in f.parts for k, v in q.channels.items()}
def beauty(ch):
    for k, v in ch.items():
        if 'Combined' in k: return v[..., :3].astype(np.float32)
    k = next(k for k in ch if k.endswith('RGBA') or k.endswith('RGB')); return ch[k][..., :3].astype(np.float32)
if __name__ == '__main__':
    ims = []
    for p in sys.argv[3:]:
        im = beauty(load(p)); im = 1-np.exp(-im*1.3); im = np.clip(im, 0, 1)**(1/2.2); ims.append((im[..., ::-1]*255).astype(np.uint8))
    h, w = ims[0].shape[:2]; c = int(sys.argv[2]); ims += [np.zeros_like(ims[0])]*(-len(ims) % c)
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(ims[i:i+c]) for i in range(0, len(ims), c)]))
