# =====================================================================
#  TROUSERS  -  own cut: wide, straight or tapered, traced from the drawing
#  waist rows like body.torso_rows; leg rows [height, inner x, outer x, front, back, height at the front]
# =====================================================================
WR = np.array(cfg('trousers.waist_rows'), float); LR = cfg('trousers.leg_rows'); NT = cfg('trousers.squareness'); tsh = Shell()
_keep = (TORSO, TORSO_N); TORSO = WR; TORSO_N = [2.4]*len(WR); G = torso_grid(); TORSO, TORSO_N = _keep; I_ = [tsh.verts(g, 'torso', r) for r, g in enumerate(G)]
for a_, b_ in zip(I_, I_[1:]): tsh.bridge(a_, b_)
fr, bk = tsh.V[I_[-1][0]], tsh.V[I_[-1][16]]; zc_ = min(fr[2], bk[2]); cv = tsh.verts([np.array((0, lerp(fr[1], bk[1], q), zc_ - 13*math.sin(math.pi*q)**.8)) for q in (.25, .5, .75)], 'torso', 99); th = np.linspace(0, 2*np.pi, 21)[:-1]; TH_ = []
AMP = cfg('trousers.folds')
for sg in (1, -1):
    half = [I_[-1][(j*sg) % 32] for j in range(17)] + cv[::-1]; P = np.array([tsh.V[i] for i in half])*[sg, 1, 1]; prev = half; best = None
    for r in LR:
        z, xi, xo, ff, fb = r[:5]; zf = r[5] if len(r) > 5 else z; s, c = np.sin(th), np.cos(th); rad = (np.abs(s)**NT + np.abs(c)**NT)**(-1/NT); x = (xi + xo)/2 + (xo - xi)/2*rad*s; f = (ff + fb)/2 + (ff - fb)/2*rad*c; zz = z + (zf - z)*np.clip(rad*c, 0, 1)**1.5
        k = AMP*smooth(330, 90, z)*smooth(LR[-1][0] - 1, 75, z)*np.sin(z*.17 + 2.1*np.sin(th + .8) + 1.3*np.cos(2*th + z*.02)); x = x + k*rad*s*.8; f = f + k*rad*c; R = np.stack([x, f, zz], 1)
        if best is None: best = min(((np.linalg.norm(np.roll(R[::d], j, 0) - P, axis=1).sum(), j, d) for j in range(20) for d in (1, -1)), key=lambda q: q[0])
        cur = tsh.verts(np.roll(R[::best[2]], best[1], 0)*[sg, 1, 1], 'leg' + 'LR'[sg < 0], z); tsh.bridge(prev, cur); prev = cur
V = np.array(tsh.V); TR_PART, TR_PAR = np.array(tsh.part), np.array(tsh.par, float); _m = {tuple(f): np.mean([V[i, 1] for i in f]) for f in tsh.F}
material("Trousers", PAL['trousers'], PAL['trousers_shadow'], paint_cloth("trousers_basecolor", PAL['trousers'], PAL['trousers_shadow'], cfg('trousers.fold_shapes')), rough=.85, pos=.23, soft=.03, rim=0, bump=NRM_FABRIC, bump_scale=.35)
material("Trouser_Stitch", PAL['trousers_stitch'], PAL['trousers_stitch'], rough=.9, rim=0, cel=1)
TROUSERS = new_object("Char_Trousers", V, tsh.F, "Char_Clothing", MAT["Trousers"], face_uv=cloth_uv(V, tsh.F, lambda f: _m[tuple(f)] > 0)); m_ = TROUSERS.modifiers.new("Subdivision", 'SUBSURF'); m_.levels = 1; m_.render_levels = 2; add_outline(TROUSERS, 1.2); TR_BVH, _, _ = eval_bvh(TROUSERS)
tl = Mesh()
for side, pts, *one in cfg('trousers.lines'):                 # seams: [side, [[x, height], ...]] seen from the front or back, or [forward, height] from the side
    for sg in one or (1, -1):                          # a third value 1 or -1 = only on that side
        P = curve(pts, 60) if len(pts) > 2 else np.linspace(pts[0], pts[1], 60); o_ = {"front": (0, 1, 0), "back": (0, -1, 0), "side": (1, 0, 0)}[side]; Q = []
        for a_, z in P:
            h = TR_BVH.ray_cast(Vector((200*sg, a_, z)) if side == "side" else Vector((a_*sg, 200*o_[1], z)), Vector((-sg, 0, 0)) if side == "side" else Vector((0, -o_[1], 0)))
            if h[0] is not None: n = np.array(h[1]); n = -n if n @ (np.array(o_)*[sg, 1, 1]) < 0 else n; Q.append(np.array(h[0]) + n*.35)
        if len(Q) > 3: tube(tl, sm(np.array(Q), 2), .38, 0)
TR_LINES = tl.obj("Char_Trousers_Stitching", "Char_Clothing", MAT["Trouser_Stitch"]) if tl.n else None
# legs underneath stay inside the cloth
_bp = co_px(BODY)
for i in np.nonzero(np.char.startswith(BODY_PART, 'leg') & (BODY_PAR > 95) | (BODY_PART == 'torso') & (_bp[:, 2] < 545))[0]:
    h_ = TR_BVH.find_nearest(Vector(_bp[i])); d_ = (_bp[i] - np.array(h_[0])) @ np.array(h_[1])
    if d_ > -3: _bp[i] -= np.array(h_[1])*(d_ + 3)
BODY.data.vertices.foreach_set("co", to_m(_bp).astype(np.float32).ravel()); BODY.data.update()
