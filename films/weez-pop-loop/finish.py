"""Film finish: halation, vignette, edge-clamped chroma fringe, fresh seeded grain, warm lifted blacks.
Usage: python3 finish.py IN.png OUT.png FRAME"""
import sys, numpy as np, cv2
cv2.setNumThreads(1)
_v = {}
def finish(a, frame):                                   # a: uint8 RGB
    a = a.astype(np.float32)/255; H, W = a.shape[:2]
    hot = np.clip(a.max(2)-.72, 0, 1)*1.6
    s = cv2.resize(hot, (W//4, H//4), interpolation=cv2.INTER_AREA)
    glow = cv2.resize(cv2.GaussianBlur(s, (0, 0), 2.25)*.55+cv2.GaussianBlur(s, (0, 0), 8.5)*.6, (W, H))
    a = 1-(1-a)*(1-np.clip(glow[..., None]*np.float32([1, .62, .46]), 0, 1)*.5)
    r = np.concatenate([a[:, :1, 0], a[:, :-1, 0]], 1); b = np.concatenate([a[:, 1:, 2], a[:, -1:, 2]], 1)
    a = np.dstack([r, a[..., 1], b])
    if (H, W) not in _v:
        y, x = np.mgrid[-1:1:H*1j, -1:1:W*1j]; _v[H, W] = (1-.35*((x*x+y*y)/2)**1.3).astype(np.float32)[..., None]
    a = np.float32([.022, .018, .014])+a*_v[H, W]*.98
    g = cv2.GaussianBlur(np.random.default_rng(1000+frame).standard_normal((H, W), np.float32), (0, 0), .6); g /= g.std()
    a += (g*.017*(1-.55*a.mean(2)))[..., None]
    return (np.clip(a, 0, 1)*255+.5).astype(np.uint8)
if __name__ == '__main__':
    cv2.imwrite(sys.argv[2], finish(cv2.imread(sys.argv[1])[..., ::-1], int(sys.argv[3]))[..., ::-1])
