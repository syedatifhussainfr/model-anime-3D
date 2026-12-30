# =====================================================================
#  HOODIE  -  body and sleeves in one piece, hood lying on the back, front pocket, drawstrings
#  Everything is traced: torso rows like body.torso_rows, sleeves [x, top, bottom, middle, half depth], hood ribs from the front middle to the back middle
# =====================================================================
def paint_cloth(name, col, fold, folds, n=2048//TEX_DIV):
    """planar cloth texture: front in the left half, back in the right half; folds = [side, [[x, height], ...]]"""
    c = fabric_tex(name, col, n, .02, .03, 4); u, v = np.meshgrid((np.arange(n)+.5)/n, (np.arange(n)+.5)/n); s = np.zeros((n, n)); X = np.where(u < .5, u*4 - 1, u*4 - 3)*250; Z = v*800
    for side, pts in folds: s = np.maximum(s, ((u < .5) if side == "front" else (u >= .5))*poly_mask(X, Z, pts, .8))
    return make_image(name, mixc(c, srgb(fold), s))
def cloth_uv(V, F, front):
    """per-corner coordinates for paint_cloth"""
    out = []
    for f in F: b = front(f); out += [((V[i, 0]/250 + (1 if b else 3))/4, np.clip(V[i, 2]/800, .001, .999)) for i in f]
    return out
def face_front(V, F):
    V = np.asarray(V); mid = np.array([V[list(f)].mean(0) for f in F]); return mid
HR = np.array(cfg('hoodie.torso_rows'), float); SL = np.array(cfg('hoodie.sleeve_rows'), float); _keep = (TORSO, TORSO_N)
TORSO = HR; TORSO_N = [cfg('hoodie.torso_squareness')]*len(HR); ssh = Shell(); I_, _ = build_torso_arms(ssh, 0., []); TORSO, TORSO_N = _keep
SLT = lambda x: np.interp(x, [SHOULDER[0], ELBOW[0], WRIST[0]], [0, 1, 2])
th = np.linspace(0, 2*np.pi, 21)[:-1]
for sg in (1, -1):
    prev = [I_[r][c] for r, c in armhole_loop(sg)]; ax = norm(WRIST - SHOULDER)
    for k, (x, zt, zb, fc, d, *lean) in enumerate(SL):
        zc, h = (zt + zb)/2, (zt - zb)/2; z = zc + h*np.sign(np.cos(th))*np.abs(np.cos(th))**.92; f = fc + d*np.sin(th); xx = x + (z - zc)*(lean[0] if lean else .10)
        R = np.stack([xx, f, z], 1); cur = ssh.verts(np.roll(R[::-1], 3, 0)*[sg, 1, 1], 'arm' + 'LR'[sg < 0], float(min(max(SLT(x), .02), 1.86))); ssh.bridge(prev, cur); prev = cur
relax_armhole(ssh, 3); V = np.array(ssh.V); prt, par = np.array(ssh.part), np.array(ssh.par, float)
_mid = np.array([V[list(f)].mean(0) for f in ssh.F]); _cen = np.interp(np.abs(_mid[:, 0]), [70, 200], [-1, -12]); _fr = dict(zip(map(tuple, ssh.F), _mid[:, 1] > _cen))
material("Hoodie", PAL['shirt'], PAL['shirt_shadow'], paint_cloth("hoodie_basecolor", PAL['shirt'], PAL['shirt_fold'], cfg('hoodie.folds')), rough=.85, pos=.23, soft=.03, rim=0, bump=NRM_FABRIC, bump_scale=.2)
SHIRT = new_object("Char_Hoodie", V, ssh.F, "Char_Clothing", MAT["Hoodie"], face_uv=cloth_uv(V, ssh.F, lambda f: _fr[tuple(f)])); SHIRT_PART, SHIRT_PAR = prt, par
m_ = SHIRT.modifiers.new("Subdivision", 'SUBSURF'); m_.levels = 1; m_.render_levels = 2; SH_BVH, _sv, _sf = eval_bvh(SHIRT); add_outline(SHIRT, 1.2)
# the body stays inside the cloth
_bp = co_px(BODY)
for i in np.nonzero((BODY_PART == 'torso') & (_bp[:, 2] < 742) & (_bp[:, 2] > 540) | (np.char.startswith(BODY_PART, 'arm') & (BODY_PAR < 1.85)))[0]:
    h_ = SH_BVH.find_nearest(Vector(_bp[i])); d_ = (_bp[i] - np.array(h_[0])) @ np.array(h_[1])
    if d_ > -3: _bp[i] -= np.array(h_[1])*(d_ + 3)
BODY.data.vertices.foreach_set("co", to_m(_bp).astype(np.float32).ravel()); BODY.data.update()
# ---------- hood
RB = np.array(cfg('hoodie.hood_ribs'), float); full = np.concatenate([RB, (RB[1:-1]*[-1, 1, 1])[::-1]]); m0 = len(full); ext = np.concatenate([full[-3:], full, full[:4]]); nc, nr = 96, 40
G = cspline(ext.reshape(len(ext), -1), 3 + np.arange(nc)*m0/nc).reshape(nc, -1, 3); G = cspline(G.transpose(1, 0, 2).reshape(G.shape[1], -1), np.linspace(0, RB.shape[1] - 1, nr)).reshape(nr, nc, 3)
hd = Mesh(); V, F, UV = thick_sheet(G, 1.6, closed=True); _b = lambda f: np.mean([V[i, 1] for i in f]) > -10
COLLAR = new_object("Char_Hood", V, F, "Char_Clothing", MAT["Hoodie"], face_uv=cloth_uv(V, F, _b)); add_outline(COLLAR, 1.2); HOOD_BVH = bvh_of(G, grid_faces(nr, nc, True)); HOOD_G = G.copy()
# ---------- pocket, drawstrings, seams
material("Seam", PAL['shirt_stitch'], PAL['shirt_stitch'], rough=.9, rim=0, cel=1); trim = Mesh(); btn = Mesh()
def on_front(x, z, off, sgn=1, bvhs=None): return np.stack(np.broadcast_arrays(x, front_f(x, z, SH_BVH, sgn) + off*sgn, z), -1)
PK = cfg('hoodie.pocket')
if PK:
    zz = np.linspace(PK[0][0], PK[-1][0], 26); hw = np.interp(-zz, [-p[0] for p in PK], [p[1] for p in PK]); s = np.linspace(-1, 1, 41); X = hw[:, None]*s[None]; Z = np.repeat(zz[:, None], 41, 1); G = on_front(X, Z, 1.7); V, F, UV = thick_sheet(G, 1.6, normal_hint=np.array((0, 0, 600.))); trim.add(V, F, np.stack([(V[:, 0]/250 + 1)/4, V[:, 2]/800], 1), 0)
    for ln_ in (G[0], G[:, 0], G[:, -1], G[-1]): tube(trim, ln_ + [0, .5, 0], .5, 1)
STR = cfg('hoodie.strings')
if STR:
    for sg in (1, -1):
        P = curve([(x*sg, 0, z) for x, z in STR], 40); f = np.maximum(front_f(P[:, 0], P[:, 2], SH_BVH), [(q[0].y if q[0] is not None else -99) for q in (HOOD_BVH.ray_cast(Vector((x, 200, z)), Vector((0, -1, 0))) for x, _, z in P)]); f = sm(f[:, None], 4)[:, 0] + 3.0; P[:, 1] = f; k = 33
        tube(btn, P[:k + 1], 2.0, 1, k=10); tube(btn, curve(P[k:], 24), 2.1, 0, k=10); c = P[0] + [0, .6, 0]; a = np.linspace(0, 2*np.pi, 25)[:-1]; tube(btn, np.stack([c[0] + 3.3*np.cos(a), np.full(24, c[1]) - 1.2*np.sin(a), c[2] + 3.3*np.sin(a)], 1), .7, 0, closed=True)
for side, pts in cfg('hoodie.seams'):
    for sg in (1, -1): P = curve([(x*sg, z) for x, z in pts], 30); tube(trim, on_front(P[:, 0], P[:, 1], .3, 1 if side == "front" else -1), .42, 1)
# the ink line where the hood sinks into the shoulders: the outline hull disappears inside the cloth there
hl_on = []
for k in range(nc):
    d_ = [(lambda h: (g_ - np.array(h[0])) @ np.array(h[1]))(SH_BVH.find_nearest(Vector(g_))) for g_ in HOOD_G[nr//2:, k]]; i = next((i for i in range(len(d_) - 1, 0, -1) if d_[i] <= 0 < d_[i-1]), None)
    hl_on.append(None if i is None else lerp(HOOD_G[nr//2 + i, k], HOOD_G[nr//2 + i - 1, k], -d_[i]/max(d_[i-1] - d_[i], 1e-6)))
hl_on = [q if q is not None and q[1] < 6 else None for q in hl_on]; hl_s = next((k for k in range(nc) if hl_on[k] is None), 0); hl_run = []; print("! hood line on", sum(q is not None for q in hl_on), "of", nc, "ribs")
for q in hl_on[hl_s:] + hl_on[:hl_s] + [None]:
    if q is not None and (not hl_run or np.linalg.norm(q - hl_run[-1]) < 14): hl_run.append(q); continue
    if len(hl_run) > 5: hl_run = [hl_run[0]*k - hl_run[1]*(k - 1) for k in (3.2, 2)] + hl_run + [hl_run[-1]*k - hl_run[-2]*(k - 1) for k in (2, 3.2)]; P = curve(np.array(hl_run), 60); P = sm(P, 5); P = P + np.array([np.array(SH_BVH.find_nearest(Vector(q_))[1]) for q_ in P])*.7; tube(trim, P, 1.15, 2)
    hl_run = [] if q is None else [q]
TRIM = trim.obj("Char_Hoodie_Pocket_Strings", "Char_Clothing", [MAT["Hoodie"], MAT["Seam"], MAT["Ink_Line"]]); BUTTONS = btn.obj("Char_Hoodie_Metal", "Char_Accessories", [MAT["Metal_Silver"], MAT["Hoodie"]]); add_outline(BUTTONS, .7)
TRIM_SRC = np.zeros(sum(map(len, trim.V))); BUTTON_SRC = None
