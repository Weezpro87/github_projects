"""Film finish for one frame: halation, vignette, edge-clamped chroma fringe, seeded grain, warm lifted blacks.
Usage: python3 finish.py IN.png OUT.png FRAME"""
import sys, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
def finish(a, frame):
    a = a.astype(np.float32)/255; H, W = a.shape[:2]
    hot = np.clip(a.max(2)-.72, 0, 1)*1.6
    glow = gaussian_filter(hot, 9)*.55 + gaussian_filter(hot, 34)*.6
    a = 1-(1-np.clip(a, 0, 1))*(1-np.clip(glow[..., None]*np.array([1, .52, .34]), 0, 1)*.55)
    idx = np.arange(W)
    a = np.dstack([a[:, np.clip(idx-1, 0, W-1), 0], a[..., 1], a[:, np.clip(idx+1, 0, W-1), 2]])
    y, x = np.mgrid[-1:1:H*1j, -1:1:W*1j]; d = (x*x+y*y)/2
    a *= (1-.35*d**1.3)[..., None]
    a = np.array([.022, .018, .014]) + a*(1-.02)
    rng = np.random.default_rng(1000+frame)
    g = gaussian_filter(rng.normal(size=(H, W)), .6); g /= g.std()
    a += (g*.017*(1-.55*a.mean(2)))[..., None]
    return (np.clip(a, 0, 1)*255+.5).astype(np.uint8)
if __name__ == '__main__':
    Image.fromarray(finish(np.asarray(Image.open(sys.argv[1]).convert('RGB')), int(sys.argv[3]))).save(sys.argv[2])
