"""Weez Pop's face as a height map for the button, traced from the front view of the clean turnaround.

Coordinates are pixels of that sheet. Writes relief.bin (float32 N*N each: height, then shade = occlusion x ink).
Usage: python3 relief.py OUT_DIR
"""
import sys, numpy as np, cv2
from scipy.ndimage import gaussian_filter as G, distance_transform_edt as EDT
N, CX, CY, R = 1800, 349., 291., 172.          # disc centre and radius on the sheet
S = N / (2 * R)
yy, xx = np.mgrid[0:N, 0:N]
X, Y = xx / S + CX - R, yy / S + CY - R

def spline(pts, n=24):
    p = np.array(pts, float); out = []
    for i in range(len(p)):
        a, b, c, d = p[i-1], p[i], p[(i+1) % len(p)], p[(i+2) % len(p)]
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t**2+(3*b-a-3*c+d)*t**3))
    return np.concatenate(out)

def mask(pts, smooth=True):
    p = spline(pts) if smooth else np.array(pts, float)
    m = np.zeros((N, N), np.uint8)
    cv2.fillPoly(m, [np.round((p - [CX-R, CY-R]) * S * 16).astype(np.int32)], 1, shift=4)
    return m.astype(bool)

def pillow(m, w):                               # rounded edge, w sheet-pixels wide
    d = np.clip(EDT(m) / S / w, 0, 1)
    return np.sqrt(1 - (1 - d)**2)

def ell(cx, cy, a, b, rot=0):
    r = np.radians(rot); u, v = X-cx, Y-cy
    return ((u*np.cos(r)+v*np.sin(r))/a)**2 + ((v*np.cos(r)-u*np.sin(r))/b)**2 < 1

face = mask([(275,228),(274,257),(267,275),(266,300),(270,332),(276,360),(292,379),(312,391),(332,399),(349,401.5),
             (367,399),(387,390),(406,379),(420,361),(427,332),(432,300),(431,275),(424,257),(422,229),(398,170),(349,158),(300,170)])
hair_out = mask([(262,306),(252,286),(246,262),(245,240),(252,212),(265,189),(285,172),(315,159),(349,155.5),(383,159),
                 (412,172),(433,189),(446,212),(453,240),(451,262),(446,286),(436,306),(425,318),(349,300),(272,318)])
skin = mask([(278,227),(300,215.5),(325,209),(349,207),(374,209),(399,217),(421,229)] +
            [(423,257),(431,276),(432,300),(430,330),(349,420),(268,330),(266,300),(267,276),(274,257)], False)
hair = hair_out & ~skin
ears = mask([(264,304),(252,300),(243,306),(238.5,320),(240,334),(248,347),(260,355),(270,358),(280,350),(280,310)]) | \
       mask([(434,306),(445,300),(454,304),(461,322),(457,336),(446,350),(434,358),(424,357),(416,345),(420,312)])
ear_in = mask([(243,322),(246,310),(251,309),(262,320),(265,326),(262,333),(270,343),(258,341),(251,333),(251,322)]) | \
         mask([(434,319),(441,311),(449,308),(454,317),(452,320),(446,319),(446,331),(440,340),(430,341),(436,331),(433,325)])
brows = mask([(276,274),(286,250.5),(305,250),(331,256.5),(334,272.5),(318,266),(299,264),(287,266)], False) | \
        mask([(364,271),(367,256),(398,250),(411,251.5),(421.5,274),(409,265.5),(396,264),(380,267)], False)
eyes = ell(305.5,301,25,28.5) | ell(392.5,301,25,28.5)
pupils = ell(312.5,303.5,14.3,18.6) | ell(386,303.5,14.3,18.6)
glint = ell(305.3,293.5,3.6,4.6,15) | ell(380,293.5,3.8,4.6,15)
nose = mask([(337,331.5),(350,322),(348.5,340)], False)
mouth = mask([(319.5,366.5),(326,360.5),(341,357.5),(358,356),(372,359),(382,366.5),(384,371),(379,374),(362,371.5),(343,371),(326,373)])
teeth = mask([(325,363.5),(341,359.5),(358,358.5),(371,361.5),(377,367),(379.5,372),(362,369.5),(343,369),(326,370.5)])
chin = ell(350,380.8,8,1.0,1)
play = mask([(338.5,414),(338.5,444),(364.5,429)], False)

h = .55*pillow(ears, 9) - .22*G(ear_in.astype(float), S*1.0)
head = face | hair_out
hh = .78*pillow(head, 15)
seam = np.exp(-(np.maximum(EDT(face), EDT(~face))/S/1.5)**2) * ears      # line where cheek meets ear
h = np.where(head, np.maximum(hh, .1), h) - .35*seam
# tight curls: jittered domes, seeded
rng = np.random.default_rng(7); curls = np.zeros((N, N)); step = 6.2
for j, gy in enumerate(np.arange(150, 320, step*.86)):
    for gx in np.arange(238, 460, step):
        px, py = gx+(j % 2)*step/2+rng.uniform(-1,1), gy+rng.uniform(-1,1); r = step*.68*rng.uniform(.85,1.15)
        i0, i1 = [int(np.clip((v-(CY-R))*S, 0, N)) for v in (py-r, py+r)]; k0, k1 = [int(np.clip((v-(CX-R))*S, 0, N)) for v in (px-r, px+r)]
        d = 1-((X[i0:i1,k0:k1]-px)**2+(Y[i0:i1,k0:k1]-py)**2)/r**2
        curls[i0:i1,k0:k1] = np.maximum(curls[i0:i1,k0:k1], np.sqrt(np.clip(d, 0, 1)))
h += pillow(hair, 5)*(.20 + .24*curls)
h += .30*pillow(brows, 3.5)
ring = np.exp(-(np.maximum(EDT(eyes), EDT(~eyes))/S/1.7)**2)
h += -.42*ring + .20*pillow(eyes, 22) - .50*pillow(pupils, 4) + .50*pillow(glint, 2.5)
h -= .45*pillow(nose, 3)
h += -.55*pillow(mouth, 2.5) + .52*pillow(teeth, 3.5)
h -= .30*G(chin.astype(float), S*.5)
h += .75*pillow(play, 5)
h = G(h, S*.8)
occ = np.clip(1 - 1.5*np.clip(G(h, S*3) - h, 0, 1) - .7*np.clip(G(h, S*9) - h, 0, 1), .25, 1)
# ink: darker inlay so the features read from across the room
gap = mouth & ~teeth
ink = 1 - .86*(pupils & ~glint) - .8*nose - .8*gap - .62*brows - .45*hair - .3*chin
occ *= G(ink.astype(float), S*.45)
out = sys.argv[1]
np.concatenate([h.ravel(), occ.ravel()]).astype('<f4').tofile(f'{out}/relief.bin')
cv2.imwrite(f'{out}/relief_check.png', np.hstack([np.clip(h/1.3, 0, 1)*255, occ*255])[::2, ::2].astype(np.uint8))
