"""Lays the drawing over the model, view by view, and measures the difference.
blender -b <file>.blend --python compare.py -- [view,view ...]      (run.py compare does this)
For every view in character.json > reference.views it writes to <project>/compare/:
  <view>.png          drawing | model | drawing at 50 % opacity over the model | outline map | outline directions
  outline map         red = line only in the drawing, blue = line only in the model, black = both agree
  closeups/<view>_<part>.png   the same area of drawing and model, enlarged, side by side: this is where wrong details show
and <view>.json with the gaps in model units, PASS / FAIL and the differences in plain words."""
import bpy, json, math, os, sys
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import settings as ST, pictures as P
from face_geometry import K, CHIN, MOUTH_Z, NOSE_Z, IRIS_C
R = ST.cfg('reference'); V = R['views']; A = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []; NAMES = A[0].split(",") if A and A[0] else list(V); D = os.path.join(ST.PROJECT, "compare"); os.makedirs(D, exist_ok=True)
if not V: raise SystemExit("! ERROR character.json has no reference.views yet: see references/measuring.md")
bg = ST.rgb(R['background']); sc = bpy.context.scene; r = sc.render; rig = bpy.data.objects["Char_Armature"]; rig.data.pose_position = 'REST'; r.film_transparent = True; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.resolution_percentage = 100
CAM = bpy.data.objects.new("Compare", bpy.data.cameras.new("Compare")); sc.collection.objects.link(CAM); CAM.data.type = 'ORTHO'; CAM.data.clip_start = .01; sc.camera = CAM; SHEET = {}
def view(n):
    q = dict(V[n]); q.setdefault('scale', 1.); q.setdefault('zoom', max(1., round(900/q['crop'][3], 2))); q['ground'] = q['ground_y'] if 'ground_y' in q else q['chin_y'] + CHIN*q['scale']; return q
def render(q, p):
    x0, y0, w, h = q['crop']; z, s = q['zoom'], q['scale']; W, H = int(w*z), int(h*z); a = math.radians(q['angle']); xc, zc = (x0 + w/2 - q['axis_x'])/s, (q['ground'] - (y0 + h/2))/s
    t = Vector((math.cos(a), math.sin(a), 0))*xc*K + Vector((0, 0, zc*K)); CAM.location = t + Vector((math.sin(a), -math.cos(a), 0))*4; CAM.rotation_euler = (t - CAM.location).to_track_quat('-Z', 'Y').to_euler(); CAM.data.ortho_scale = max(W, H)/(z*s)*K
    r.resolution_x, r.resolution_y = W, H; r.filepath = p; bpy.ops.render.render(write_still=True); m = P.load(p); os.remove(p); m[..., :3] = m[..., :3]*m[..., 3:] + np.array(bg)*(1 - m[..., 3:]); m[..., 3] = 1; return m
def gaps(a, b):
    k = KDTree(int(b.sum()))
    for i, q in enumerate(np.argwhere(b)): k.insert((q[0], q[1], 0), i)
    k.balance(); return np.array([k.find((q[0], q[1], 0))[2] for q in np.argwhere(a)])
def side_edge(O, q, front=1):
    """furthest figure edge towards the face, per height above the chin"""
    out = []; x0, y0, z, s = *q['crop'][:2], q['zoom'], q['scale']
    for i, row in enumerate(~O):
        j = np.nonzero(row)[0]
        if len(j): x = (x0 + (j[-1] + 1 if front > 0 else j[0])/z - q['axis_x'])/s; out.append(((q['ground'] - (y0 + (i + .5)/z))/s - CHIN, x*front))
    return np.array(out)[::-1]
def turn(E, lo, hi):
    """sharpest bend of a contour piece, in degrees per unit (measured over 12 units so that pixels do not matter)"""
    e = E[(E[:, 0] > lo) & (E[:, 0] < hi)]; best = 0
    if len(e) < 9: return 0
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]); g = np.arange(0, s[-1], .5); p = np.stack([np.interp(g, s, e[:, k]) for k in (0, 1)], 1); k = 12
    for i in range(k, len(p) - k): u, v = p[i] - p[i-k], p[i+k] - p[i]; best = max(best, math.degrees(math.acos(np.clip(u @ v/(np.linalg.norm(u)*np.linalg.norm(v) + 1e-9), -1, 1)))/6)
    return best
def profile(q, OC, OR):
    f = 1 if q['angle'] < 0 else -1; a, b = side_edge(OC, q, f)/ST.cfg('head.scale'), side_edge(OR, q, f)/ST.cfg('head.scale'); words, worst, rows = [], 0, []
    zones = (("fringe", IRIS_C[1] + 6, IRIS_C[1] + 24), ("nose bridge", NOSE_Z + 8, IRIS_C[1] - 3), ("nose", NOSE_Z - 5, NOSE_Z + 7), ("upper lip", MOUTH_Z + 1, NOSE_Z - 6), ("lower lip", MOUTH_Z - 7, MOUTH_Z), ("chin", 1, MOUTH_Z - 8))
    for n, lo, hi in zones:
        z = np.arange(lo, hi, .5); d = np.interp(z, b[:, 0], b[:, 1]) - np.interp(z, a[:, 0], a[:, 1]); i = int(np.abs(d).argmax()); m = float(d[i]); worst = max(worst, abs(m)); rows.append((n, round(float(d.mean()), 2), round(m, 2), round(float(z[i]), 1)))
        if abs(m) > ST.cfg('reference.tolerance.profile_max'): words.append(f"the {n} is {abs(m):.1f} units too far {'forward' if m > 0 else 'back'} (at height {z[i]:.0f} above the chin)")
    ta, tb = turn(a, -1, MOUTH_Z - 6), turn(b, -1, MOUTH_Z - 6)
    if tb > ta*1.35 + 1.5: words.append(f"the chin is sharper than the drawing in side view (bend {tb:.0f} against {ta:.0f} degrees per unit)")
    elif ta > tb*1.35 + 1.5: words.append(f"the chin is rounder than the drawing in side view (bend {tb:.0f} against {ta:.0f} degrees per unit)")
    return dict(zones=rows, max=round(worst, 2), chin_bend=[round(ta, 1), round(tb, 1)]), words
hexa = lambda c: "#" + "".join(f"{int(round(float(np.clip(x, 0, 1))*255)):02X}" for x in c)
def detail(n, q, C, M, F, G, IC, IR, u):
    """enlarged pairs, and what the outline cannot tell: colours and the amount of drawn detail, per height"""
    H, W = F.shape; z = q['zoom']; tall = q['crop'][3]/q['scale'] > 450; parts = ("1_head", "2_body", "3_legs", "4_feet") if tall else ("1_top", "2_bottom"); cut = (0, .16, .43, .8, 1) if tall else (0, .55, 1); rows = np.nonzero((F | G).any(1))[0]; words, gap = [], []
    if not len(rows): return dict(colour_gap=0, notes=[])
    top, hi = rows[0], np.ptp(rows) + 1
    for name, c0, c1 in zip(parts, cut, cut[1:]):
        y0, y1 = int(top + c0*hi), max(int(top + c1*hi), int(top + c0*hi) + 8); m = (F | G)[y0:y1]; cols = np.nonzero(m.any(0))[0]
        if not len(cols): continue
        x0, x1 = max(cols[0] - 10, 0), min(cols[-1] + 10, W); k = min(3., 1100/(x1 - x0), 1100/(y1 - y0)); w_, h_ = int((x1 - x0)*k), int((y1 - y0)*k); a, b = (P.crop(A_, x0, y0, x1 - x0, y1 - y0, w_, h_)[..., :3] for A_ in (C, M)); P.save(np.concatenate([a, np.ones((h_, 8, 3), np.float32)*.3, b], 1), os.path.join(D, "closeups", f"{n}_{name}.png"))
        both = F[y0:y1] & G[y0:y1]
        if both.sum() < 200: continue
        ca, cb = (np.median(A_[y0:y1][both][:, :3], 0) for A_ in (C, M)); d = cb - ca; gap.append(float(np.abs(d).mean())); la, lb = (IC[y0:y1].sum()/both.sum(), IR[y0:y1].sum()/both.sum())
        if np.abs(d).max() > .045: words.append(f"{name[2:]}: the main colour is {'lighter' if d.mean() > .01 else 'darker' if d.mean() < -.01 else 'of another hue'} than the drawing ({hexa(cb)} against {hexa(ca)})")
        if la > .004 and lb < la*.5: words.append(f"{name[2:]}: only {lb/la*100:.0f} % of the drawn inner lines (folds, strands, seams are missing)")
        elif lb > .01 and lb > la*2.2: words.append(f"{name[2:]}: {lb/max(la, 1e-4):.1f} times as many inner lines as the drawing (too busy, or broken edges)")
    return dict(colour_gap=round(float(np.mean(gap)) if gap else 0., 3), notes=words)
INSPIRED = ST.cfg("design.mode") == "inspired"; SHOULDER = 735
out = {}
for n in NAMES:
    if n not in V: raise SystemExit(f"! ERROR no view '{n}' in reference.views (there are: {', '.join(V)})")
    q = view(n); p = os.path.join(ST.PROJECT, q.get('image', R['image'])); SHEET.setdefault(p, None); SHEET[p] = P.load(p) if SHEET[p] is None else SHEET[p]; M = render(q, os.path.join(D, f"_{n}.png")); H, W = M.shape[:2]; C = P.crop(SHEET[p], *q['crop'], W, H); C[..., 3] = 1; z = q['zoom']; u = z*q['scale']
    OC, OR = P.outside(C[..., :3], bg), P.outside(M[..., :3], bg); EC, ER = P.edge(OC), P.edge(OR); IC, IR = P.lines(C, z) & ~P.dilate(EC, int(z*1.6)), P.lines(M, z) & ~P.dilate(ER, int(z*1.6))
    if INSPIRED:                                                                # head and hair are meant to differ from the drawing: only what lies below the shoulders is measured
        low = (q['ground'] - (q['crop'][1] + np.arange(H)/z))/q['scale'] < SHOULDER
        if q.get('profile') or low.mean() < .3: P.save(np.concatenate([C[..., :3], M[..., :3]], 1), os.path.join(D, n + ".png")); e = dict(ok=True, silhouette_mean=0, silhouette_p90=0, silhouette_max=0, inner_lines_mean=None, colour_gap=0, differences=[], notes=[], left_out="head view: this character is inspired by the drawing, its head is its own"); out[n] = e; print("! SKIP", n, "-", e['left_out']); continue
        EC, ER, IC, IR = [m_ & low[:, None] for m_ in (EC, ER, IC, IR)]
    L = np.ones((H, W, 3), np.float32); a_, b_ = P.dilate(EC, 2) | P.dilate(IC, 1), P.dilate(ER, 2) | P.dilate(IR, 1); L[a_] = [.92, .1, .1]; L[b_] = [.1, .35, .95]; L[a_ & P.dilate(b_, 1) | b_ & P.dilate(a_, 1)] = [0, 0, 0]
    N = np.ones((H, W, 3), np.float32); half = W//2; nc, nr = P.direction_colours(OC), P.direction_colours(OR); m = P.dilate(EC, 4); N[m] = nc[m]*.55 + .45; m = P.dilate(ER, 2); N[m] = nr[m]; bar = np.ones((H, 6, 3), np.float32)*.3
    P.save(np.concatenate([C[..., :3], bar, M[..., :3], bar, (C[..., :3] + M[..., :3])/2, bar, L, bar, N], 1), os.path.join(D, n + ".png"))
    # a silhouette in one picture may be an inner line in the other (between the legs, arm against skirt), so any line counts as its partner
    m = 2; g = gaps(EC[m:-m, m:-m], ER | IR)/u; g2 = gaps(ER[m:-m, m:-m], EC | IC)/u; t = {**ST.cfg('reference.tolerance'), **q.get('tolerance', {})}; mean = (g.mean() + g2.mean())/2; p90 = max(np.percentile(g, 90), np.percentile(g2, 90)); e = dict(silhouette_mean=round(float(mean), 2), silhouette_p90=round(float(p90), 2), silhouette_max=round(float(max(g.max(), g2.max())), 2), inner_lines_mean=round(float(gaps(IC, IR).mean()/u), 2) if IC.any() and IR.any() else None); words = []
    F, G = ~OC, ~OR; bands = 8
    if INSPIRED: F, G = F & low[:, None], G & low[:, None]
    for b in range(bands):                                                      # where is the figure wider or narrower than the drawing
        y0, y1 = b*H//bands, (b + 1)*H//bands; both = F[y0:y1].any(1) & G[y0:y1].any(1); wc, wr = [np.mean([np.ptp(np.nonzero(r_)[0]) for r_ in M_[y0:y1][both]])/u if both.sum() > 8 else 0 for M_ in (F, G)]
        if max(wc, wr) > 3 and abs(wr - wc) > max(3.5, .05*wc): h = (q['ground'] - (q['crop'][1] + (y0 + y1)/2/z))/q['scale']; words.append(f"at height {h:.0f} the model is {abs(wr - wc):.0f} units {'wider' if wr > wc else 'narrower'} than the drawing")
    e.update(detail(n, q, C, M, F, G, IC, IR, u))
    if INSPIRED: e['left_out'] = "everything above the shoulders (inspired design)"
    if q.get('profile'): e['profile'], w = profile(q, OC, OR); words += w
    e['ok'] = bool(mean <= t['silhouette_mean'] and p90 <= t['silhouette_p90'] and (not q.get('profile') or e['profile']['max'] <= t['profile_max'])); e['differences'] = words; out[n] = e; print("!", "PASS" if e['ok'] else "FAIL", n, json.dumps({k: v for k, v in e.items() if k not in ('differences', 'ok', 'notes')})); [print("!      -", w) for w in words]
have = {("front" if abs(v['angle']) < 12 else "side" if 78 < abs(v['angle']) < 102 else "back" if abs(v['angle']) > 160 else "three-quarter") for v in V.values()}; miss = {"front", "side", "three-quarter"} - have
if miss: print("! NOTE these views are not compared yet:", ", ".join(sorted(miss)), "- add them to reference.views if the drawing has them")
for n, e in out.items(): [print("!      ~", n, w) for w in e.get('notes', [])]
# one result file per view, so that several views can be compared at the same time
for n, e in out.items(): json.dump(e, open(os.path.join(D, n + ".json"), "w"), indent=1)
print("! pictures:", D)
