"""Drawing and model side by side under the same measuring grid: read the drawn outline off it, point by point, and type the points into character.json.
blender -b --python grid.py -- VIEW LEFT RIGHT BOTTOM TOP [STEP]     (run.py grid does this)   ->  <project>/compare/grid_VIEW.png
Units are those of character.json: height above the chin; sideways from the middle (front view) or forward (side view). Red lines every second step. Needs an earlier "model" or "compare"."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import settings as ST, pictures as P
from face_geometry import CHIN
A = sys.argv[sys.argv.index("--") + 1:]
if len(A) < 5: raise SystemExit("! ERROR grid needs: VIEW LEFT RIGHT BOTTOM TOP [STEP], for example: grid head_side -35 75 0 85")
n = A[0]; x0, x1, z0, z1 = map(float, A[1:5]); st = float(A[5]) if len(A) > 5 else 5.; V = ST.cfg('reference')['views']
if n not in V: raise SystemExit(f"! ERROR no view '{n}' in reference.views (there are: {', '.join(V)})")
if x1 <= x0 or z1 <= z0: raise SystemExit("! ERROR LEFT must be smaller than RIGHT and BOTTOM smaller than TOP")
q = V[n]; s = q.get('scale', 1.); z = q.get('zoom', max(1., round(900/q['crop'][3], 2))); ground = q['ground_y'] if 'ground_y' in q else q['chin_y'] + CHIN*s; hs = ST.cfg('head.scale'); u = z*s*hs; ax = (q['axis_x'] - q['crop'][0])*z; ch = (ground - CHIN*s - q['crop'][1])*z
D = os.path.join(ST.PROJECT, "compare"); I = P.load(os.path.join(D, n + ".png")); w = (I.shape[1] - 24)//5; W = 950; k = W/((x1 - x0)*u); H = int((z1 - z0)*u*k); out = np.ones((H, 2*W + 20, 4), np.float32); sg = -1 if 45 < q['angle'] < 135 else 1
G = {"0": "111101101101111", "1": "010110010010111", "2": "111001111100111", "3": "111001111001111", "4": "101101111001001", "5": "111100111001111", "6": "111100111101111", "7": "111001001001001", "8": "111101111101111", "9": "111101111001111", "-": "000000111000000"}
def text(T, x, y, t):
    for i, c in enumerate(t):
        g = np.kron(np.array(list(G[c]), int).reshape(5, 3), np.ones((3, 3), int)) > 0; yy, xx = y + 2, x + 3 + i*12
        if yy + 15 < T.shape[0] and xx + 9 < T.shape[1] and xx >= 0: T[yy-1:yy+16, xx-1:xx+10, :3] = 1; T[yy:yy+15, xx:xx+9][g] = [.85, 0, 0, 1]
for p in (0, 1):
    a, b = sorted((ax + sg*x0*u, ax + sg*x1*u)); pan = I[:, p*(w + 6):p*(w + 6) + w]; Y = np.arange(H)/k + ch - z1*u; X = a + np.arange(W)/k; T = np.ones((H, W, 4), np.float32); iy, ix = np.floor(Y).astype(int), np.floor(X).astype(int); my, mx = (iy >= 0) & (iy < pan.shape[0]), (ix >= 0) & (ix < w); T[np.ix_(my, mx)] = pan[np.ix_(iy[my], ix[mx])]; L = []
    for i in range(int(np.ceil(x0/st)), int(np.floor(x1/st)) + 1): c = int((ax + sg*i*st*u - a)*k); c = min(max(c, 0), W - 1); T[:, c, :3] = [1, .25, .25] if i % 2 == 0 else [0, .65, 1]; L.append((c, 0, f"{i*st:.0f}"))
    for i in range(int(np.ceil(z0/st)), int(np.floor(z1/st)) + 1): c = min(max(int((z1 - i*st)*u*k), 0), H - 1); T[c, :, :3] = [1, .25, .25] if i % 2 == 0 else [0, .65, 1]; L.append((0, c, f"{i*st:.0f}"))
    for l in L: text(T, *l)
    out[:, p*(W + 20):p*(W + 20) + W] = T
P.save(out, os.path.join(D, f"grid_{n}.png")); print("! grid", os.path.join(D, f"grid_{n}.png"))
