"""Reads sizes off the reference sheet.
blender -b --factory-startup --python measure.py -- FIGURES            finds the drawn figures on the sheet: box, ground line, axis (pixels)
blender -b --factory-startup --python measure.py -- <view> [step]      grid in model units over that view + table of the outline, per height"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import settings as ST, pictures as P
A = sys.argv[sys.argv.index("--")+1:]; R = ST.cfg('reference'); bg = np.array(ST.rgb(R['background'])); D = os.path.join(ST.PROJECT, "measure"); CHIN = 782.
FONT = {c: [int(b, 2) for b in r.split()] for c, r in {"0": "111 101 101 101 111", "1": "010 110 010 010 111", "2": "111 001 111 100 111", "3": "111 001 111 001 111", "4": "101 101 111 001 001", "5": "111 100 111 001 111", "6": "111 100 111 101 111", "7": "111 001 010 010 010", "8": "111 101 111 101 111", "9": "111 101 111 001 111", "-": "000 000 111 000 000"}.items()}
def text(I, s, x, y, col, k=2):
    I[max(0, y - k):y + 6*k, max(0, x - k):x + 4*k*len(s)] = 1
    for c in s:
        for i, row in enumerate(FONT[c]):
            for j in range(3):
                if row >> (2 - j) & 1: I[y + i*k:y + (i+1)*k, x + j*k:x + (j+1)*k] = col
        x += 4*k
def runs(m, gap):
    out = []; i = np.nonzero(m)[0]
    if len(i): b = np.nonzero(np.diff(i) > gap)[0]; out = list(zip(i[np.r_[0, b + 1]], i[np.r_[b, len(i) - 1]] + 1))
    return out
if A[0] == "FIGURES":
    I = P.load(os.path.join(ST.PROJECT, R['image'])); h, w = I.shape[:2]; seen = np.median(np.concatenate([I[:6].reshape(-1, I.shape[2]), I[-6:].reshape(-1, I.shape[2])]), 0)[:3]; print(f"! sheet {w} x {h}; background looks like #{''.join(f'{round(float(v)*255):02X}' for v in seen)}"); O = P.outside(I, seen); n = 0; J = I[..., :3].copy()
    for x0, x1 in runs((~O).sum(0) > 1, max(3, w//300)):
        for y0, y1 in runs((~O[:, x0:x1]).sum(1) > 0, max(4, h//60)):
            if y1 - y0 < h*.12 or x1 - x0 < w*.02: continue
            n += 1; F = ~O[y0:y1, x0:x1]; c = np.nonzero(F.any(0))[0]; low = np.nonzero(F[-max(2, (y1 - y0)//16):].any(0))[0]; print(f"! figure {n}: box x {x0}-{x1}, y {y0}-{y1}  ->  crop [{max(0, x0-12)}, {max(0, y0-12)}, {min(w, x1+12)-max(0, x0-12)}, {min(h, y1+12)-max(0, y0-12)}], ground_y {y1}, axis_x about {x0 + (low.min() + low.max())/2:.0f} (between the feet) or {x0 + (c.min() + c.max())/2:.0f} (middle of the box)")
            for a, b in ((y0, y0 + 3), (y1 - 3, y1)): J[a:b, x0:x1] = [.9, .1, .1]
            J[y0:y1, x0:x0 + 3] = J[y0:y1, x1 - 3:x1] = [.9, .1, .1]; text(J, str(n), int(x0) + 6, int(y0) + 6, [.9, .1, .1], 5)
    P.save(J, os.path.join(D, "figures.png")); print("! picture:", os.path.join(D, "figures.png"))
    print("! next: read the height of the chin (chin_y) in the front figure; scale = (ground_y - chin_y)/782; then fill reference.views")
else:
    n = A[0]; q = dict(R['views'][n]); s = q.get('scale', 1.); g = q.get('ground_y', q.get('chin_y', 0) + CHIN*s); x0, y0, w, h = q['crop']; z = max(1., 1500/h); W, H = int(w*z), int(h*z); I = P.crop(P.load(os.path.join(ST.PROJECT, q.get('image', R['image']))), x0, y0, w, h, W, H)[..., :3]; O = P.outside(I, bg); J = I*.75 + .25; ux = lambda p: (x0 + p/z - q['axis_x'])/s; uz = lambda p: (g - (y0 + p/z))/s; top, bot = uz(0), uz(H); span = top - bot; step = float(A[1]) if len(A) > 1 else next(v for v in (2, 5, 10, 20, 50) if span/v < 45); rel = bot > CHIN - 120
    big = step*5
    for v in np.arange(np.ceil(bot/step)*step, top, step):
        p = int((g - v*s - y0)*z); b = abs(v/big - round(v/big)) < 1e-6
        if 0 <= p < H: J[p] = J[p]*.35 + np.array([.1, .3, .9])*.65 if b else J[p]*.75 + np.array([.1, .3, .9])*.25
        if 0 <= p < H - 14 and b: text(J, str(int(v - (CHIN if rel else 0))), 4, p + 3, [.1, .2, .8], 2)
    for v in np.arange(np.ceil(ux(0)/step)*step, ux(W), step):
        p = int((v*s + q['axis_x'] - x0)*z); b = abs(v/big - round(v/big)) < 1e-6
        if 0 <= p < W: J[:, p] = J[:, p]*.35 + np.array([.9, .3, .1])*.65 if b or v == 0 else J[:, p]*.75 + np.array([.9, .3, .1])*.25
        if 0 <= p < W - 30 and b: text(J, str(int(v)), p + 3, 4, [.8, .2, .1], 2)
    P.save(J, os.path.join(D, n + ".png")); print(f"! view {n}: units = model units; heights {'above the chin' if rel else 'above the ground (chin = 782)'}; grid every {step:g}, thick every {big:g}"); print("! height: outline segments (left edge, right edge), measured from the axis")
    for v in np.arange(np.floor(top/step)*step, bot, -step):
        p = int((g - v*s - y0)*z)
        if 0 <= p < H: r = [(round(float(ux(a)), 1), round(float(ux(b)), 1)) for a, b in runs(~O[p], 2) if b - a > 3]; print(f"  {v - (CHIN if rel else 0):7.0f}: {r}") if r else 0
    print("! picture:", os.path.join(D, n + ".png"))
