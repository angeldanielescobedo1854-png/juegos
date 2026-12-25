"""Alpine heightfield: domain-warped ridged noise + thermal/hydraulic smoothing, with a valley carved for the viaduct."""
import numpy as np
from scipy.ndimage import zoom, gaussian_filter
def vnoise(shape, cells, rng):
    g = rng.random((cells[0]+4, cells[1]+4)); z = zoom(g, (shape[0]/cells[0], shape[1]/cells[1]), order=3)
    oy, ox = int(shape[0]/cells[0]), int(shape[1]/cells[1]); return z[oy:oy+shape[0], ox:ox+shape[1]]*2-1
def height(nx=1700, ny=1200, seed=11):
    """returns X,Y,H in metres; x in [-3900, 5900], y in [-3400, 3400]"""
    r = np.random.default_rng(seed); x = np.linspace(-3900, 5900, nx); y = np.linspace(-3400, 3400, ny)
    # denser rows next to the road
    y = np.sign(y)*np.abs(y/3400)**1.45*3400; X, Y = np.meshgrid(x, y, indexing='ij'); sh = X.shape
    from scipy.ndimage import map_coordinates
    base = (1800, 1800); H = np.zeros(base); amp = 1.; tot = 0; prev = np.ones(base)
    for o in range(9):
        c = int(7*1.95**o); n = 1-np.abs(vnoise(base, (c, c), r)); n = np.clip(n, 0, 1)**2.1; H += amp*n*prev; prev = np.clip(n*1.35, 0, 1); tot += amp; amp *= .50
    H /= tot; H = (H-H.min())/(H.max()-H.min())
    b = gaussian_filter(H, 1.6); H = np.where(H < b, b*.4+H*.6, H)      # soften gullies, keep ridges
    U = (X+3900)/9800*1799; W = (Y+3400)/6800*1799
    U = U+38*np.interp(W, np.linspace(0, 1799, 40), np.random.default_rng(5).normal(size=40)); U = np.clip(U, 0, 1799)
    h = map_coordinates(H, [U.ravel(), W.ravel()], order=1, mode='reflect').reshape(sh)
    d = np.abs(Y-road_y(X)); val = 1-np.exp(-(np.maximum(d-45, 0)/620)**1.35); far = np.clip((X-3200)/2200, 0, 1)
    A = 1750*(.55+.55*np.clip(np.abs(Y)/2200, 0, 1)); az = np.degrees(np.arctan2(Y, X-150)); gap = 1-.72*np.exp(-((az+10)/9.)**2)*np.clip((X-500)/900, 0, 1)   # let the sun through
    h = -230+h**1.0*A*gap*np.maximum(val, far**1.5*.62)+70*val
    return X, Y, h
def road_y(x): x = np.asarray(x, float); return 34*np.sin(x/310.)-30*np.sin(x/310.*.5)*np.clip(x/400, 0, 3)+0*x
def road_z(x): return 4*np.sin(np.asarray(x, float)/420.)
