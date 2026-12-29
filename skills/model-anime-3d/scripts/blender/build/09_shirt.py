# =====================================================================
#  CLOTHING
# =====================================================================
material("Shirt_Cloth", PAL['shirt'], PAL['shirt_shadow'], make_image("shirt_cloth", fabric_tex("shirt", PAL['shirt'], 1024, .03, .025, 2)), rough=.8, pos=.23, soft=.03, sheen=.10, bump=NRM_FABRIC, bump_scale=.3)
material("Stitch", PAL['apron_stitch'], PAL['apron_stitch_shadow'], rough=.9, rim=0)
material("Stitch_Shirt", PAL['shirt_stitch'], PAL['shirt_stitch_shadow'], rough=.9, rim=0)
material("Metal_Silver", PAL['metal'], PAL['metal_shadow'], rough=.24, metal=1., pos=.42, soft=.06, cel=.80, rim=.9)
material("Button_Pearl", PAL['button'], PAL['button_shadow'], rough=.2, pos=.42, soft=.06, rim=.5)
def paint_shirt(n=2048//TEX_DIV):
    """left half: torso (planar), right half: sleeves (u around the arm, v along it)"""
    c = fabric_tex("shirt", PAL['shirt'], n, .03, .025, 2); u, v = np.meshgrid((np.arange(n)+.5)/n, (np.arange(n)+.5)/n); s = np.zeros((n, n)); A = (u - .5)*2; T = (1 - v)*1.88; R = u > .5
    for a0, k in ((.02,.85), (.27,.35), (.52,.85), (.77,.35)):          # curved elbow folds
        x = ((A - a0 + .5) % 1 - .5)*10; y = (T - 1.02)*10
        s = np.maximum(s, k*R*poly_mask(x, y, [(-1.15,.75),(-.7,.0),(0,-.38),(.75,-.1),(1.2,.6),(.6,.32),(0,.22),(-.6,.42)], .05))
    r = np.random.RandomState(3)
    for j in range(11): 
        a0, L_ = (j + r.uniform(-.2, .2))/11, r.uniform(.10, .30); x = (A - a0 + .5) % 1 - .5; w = .020*smooth(1.82 - L_, 1.82, T); s = np.maximum(s, R * smooth(w + .003, w*.6, np.abs(x))*(w > .0015)*.85)
    X, Z = u*2*130 - 65, 600 + v*180
    for sg in (1, -1): s = np.maximum(s, .7*(u < .5)*poly_mask(sg*X, Z, [(58,690),(50,672),(47,650),(52,655),(57,670)], 1.2))
    return make_image("shirt_basecolor", mixc(c, srgb(PAL['shirt_fold']), s))
def px_uv(P, s=110.): return np.stack([P[..., 0]/s, P[..., 2]/s], -1)
def bvh_of(V, F): return BVHTree.FromPolygons([Vector(v) for v in np.asarray(V).reshape(-1, 3)], F)
def rest_on(P, bvh, gap, blend=1., centre=None):
    """lift points so that they sit 'gap' above a surface"""
    P = np.asarray(P, float); sh = P.shape; Q = P.reshape(-1, 3).copy(); g = np.broadcast_to(gap, sh[:-1]).ravel()
    for i, p in enumerate(Q):
        h = bvh.find_nearest(Vector(p)); q, n = np.array(h[0]), np.array(h[1]); c = centre if centre is not None else np.array((0, 0, p[2]))
        if (q - c) @ n < 0: n = -n
        d = (p - q) @ n
        if blend == 'min': 
            if d < g[i]: Q[i] = p + n*(g[i] - d)
        else: Q[i] = q + n*g[i]
    return Q.reshape(sh)
def sm(P, k=1, axis=0):
    for _ in range(k):
        Q = P.copy(); s = [slice(None)]*P.ndim; a, b, c = list(s), list(s), list(s); a[axis], b[axis], c[axis] = slice(0, -2), slice(1, -1), slice(2, None); Q[tuple(b)] = (P[tuple(a)] + 2*P[tuple(b)] + P[tuple(c)])/4; P = Q
    return P
STITCH = Mesh(); STITCH_SRC = []
def stitches(path, nrm, src, mat=0, step=4.6, ln=2.7, r=.42, lift=.25):
    """real thread dashes along a path"""
    path = np.asarray(path, float); nrm = np.asarray(nrm, float); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    for q in np.arange(1.5, d[-1] - ln, step):
        a = np.array([np.interp(q, d, path[:, k]) for k in range(3)]); b = np.array([np.interp(q + ln, d, path[:, k]) for k in range(3)]); n = norm(np.array([np.interp(q, d, nrm[:, k]) for k in range(3)])); t = norm(b - a); s = np.cross(t, n)
        V = [a + n*(lift - .3) - s*r, a + n*(lift - .3) + s*r, a + t*.3 + n*(lift + r), b - t*.3 + n*(lift + r), b + n*(lift - .3) - s*r, b + n*(lift - .3) + s*r]
        STITCH.add(V, [(0, 1, 2), (0, 2, 3, 4), (1, 5, 3, 2), (4, 3, 5), (0, 4, 5, 1)], mat=mat, tag=src)
def grid_normals(G, out=None):
    N = norm(np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)))
    if out is not None and (N*(G - out)).sum() < 0: N = -N
    return N

# dense evaluated copy -> collision reference for everything worn on top
def eval_bvh(ob, lv=2):
    s = ob.modifiers["Subdivision"]; old = s.levels; s.levels = lv; off = [m for m in ob.modifiers if m != s and m.show_viewport]
    for m in off: m.show_viewport = False            # ignore the ink hull
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); e = ob.evaluated_get(dg); me = e.to_mesh(); v = np.empty(len(me.vertices)*3); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)/K; v = np.stack([v[:, 0], -v[:, 1], v[:, 2]], 1)
    f = [tuple(p.vertices)[::-1] for p in me.polygons]; e.to_mesh_clear(); s.levels = old      # y is mirrored in px space -> flip winding
    for m in off: m.show_viewport = True
    return bvh_of(v, f), v, f
# ---------- shirt : torso + sleeves (same topology as the body underneath) ---
SH_OFF = cfg('shirt.torso_offset')
_T = TORSO; TORSO_BODY = TORSO.copy()
TORSO = TORSO[:13].copy(); TORSO[0, :5] = (752, 766, 769, 15.5, 19); TORSO[1, :5] = (748, 761, 764, 20.5, 21.5); TORSO[2, :5] = (741, 757, 759, 33, 27); TORSO[3, :5] = (732, 752.5, 754, 48, 31)
def wr(t, th):
    j = np.arange(20); g = (-1.)**j * 1.5*smooth(1.50, 1.68, t)*smooth(1.81, 1.76, t)
    e = 2.1*np.sin(t*26 + 1.6*np.cos(th - .6))*np.exp(-((t - 1.02)/.17)**2)*(.6 + .4*np.cos(th + 2.6))
    d = .9*np.sin(t*15 + 2*th)*np.exp(-((t - .45)/.25)**2)*.6
    return g + e + d
SLEEVE = cfg('shirt.sleeve_rows')
ssh = Shell(); _, _ends = build_torso_arms(ssh, SH_OFF, [(t, a, b, wr) for t, a, b in SLEEVE]); relax_armhole(ssh, 4); square_shoulders(ssh)
BODY_BVH, _, _ = eval_bvh(BODY, 1); V = np.array(ssh.V)
for i, p in enumerate(V):               # the shirt never dips below the shoulder underneath
    if p[2] > 640 and abs(p[0]) > 25:
        h_ = BODY_BVH.find_nearest(Vector(p)); d_ = (p - np.array(h_[0])) @ np.array(h_[1]); g_ = 3.6
        if d_ < g_: V[i] = p + np.array(h_[1])*(g_ - d_)
ssh.V = list(V); par = np.array(ssh.par, float); prt = np.array(ssh.part)
FUV = []
_n = 20
for f_ in ssh.F:                       # per-loop uv: torso planar, sleeves wrapped (no seam smear)
    arm_ = [i for i in f_ if prt[i] != 'torso']
    if len(arm_) < 4: FUV += [((V[i, 0] + 65)/130*.5 if abs(V[i, 0]) < 64 else .25, np.clip((V[i, 2] - 600)/180, .002, .998)) for i in f_]; continue
    uu = []
    for i in f_:
        t_ = par[i]; c_ = arm_axis(t_)*[np.sign(V[i, 0]), 1, 1]; ax_ = norm((arm_axis(t_+.02) - arm_axis(t_-.02))*[np.sign(V[i, 0]), 1, 1]); e1 = norm(np.array((0, 1., 0)) - ax_*ax_[1]); e2 = np.cross(ax_, e1)*np.sign(V[i, 0]); q_ = V[i] - c_; uu.append((math.atan2(q_@e2, q_@e1)/(2*math.pi)) % 1.0)
    if max(uu) - min(uu) > .5: uu = [w + 1 if w < .5 else w for w in uu]; m__ = min(uu); uu = [min(w, 1.0) if m__ < 1 else w - 1 for w in uu]
    FUV += [(.5 + np.clip(w, .002, .998)*.5, 1 - par[i]/1.88) for w, i in zip(uu, f_)]
material("Shirt_Painted", PAL['shirt'], PAL['shirt_shadow'], paint_shirt(), rough=.8, pos=.23, soft=.03, sheen=.10, bump=NRM_FABRIC, bump_scale=.2)
SHIRT = new_object("Char_Shirt", V, ssh.F, "Char_Clothing", MAT["Shirt_Painted"], face_uv=FUV); SHIRT_PART, SHIRT_PAR = prt, par
m_ = SHIRT.modifiers.new("Subdivision", 'SUBSURF'); m_.levels = 1; m_.render_levels = 2
SH_BVH, _sv, _sf = eval_bvh(SHIRT)
# torso only (no sleeves) for forward projections of the bib
TG = torso_grid(SH_OFF); TSET = [i for i, f in enumerate(_sf) if all(abs(_sv[j][0]) < 66 for j in f)]
_tv = cspline(np.array([TG[i] for i in range(len(TG))]).reshape(len(TG), -1), np.linspace(0, len(TG)-1, 90)).reshape(90, NS, 3)
_tv = np.stack([np.interp(np.linspace(0, NS, 129)[:-1], np.arange(NS+1), np.append(_tv[r, :, k], _tv[r, 0, k])) for r in range(90) for k in range(3)]).reshape(90, 3, 128).transpose(0, 2, 1)
_tv = (np.roll(_tv, 1, 1) + _tv*2 + np.roll(_tv, -1, 1))/4
TORSO_BVH = bvh_of(_tv, grid_faces(90, 128, True))
def front_f(x, z, bvh=TORSO_BVH, sgn=1):
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); o = np.empty(x.size)
    for i, (p, q) in enumerate(zip(x.ravel(), z.ravel())):
        h = bvh.ray_cast(Vector((p, 200*sgn, q)), Vector((0, -sgn, 0)))
        if h[0] is None: h = bvh.find_nearest(Vector((p, 0, q)))
        o[i] = h[0].y
    return o.reshape(x.shape)

# the undersuit always stays inside the shirt (no poke-through, also while posing)
_bp = co_px(BODY)
for i in np.nonzero((BODY_PART == 'torso') & (_bp[:, 2] < 748) & (_bp[:, 2] > 612) | (np.char.startswith(BODY_PART, 'arm') & (BODY_PAR < min(1.7, SLEEVE[-1][0] - .06))))[0]:
    h_ = SH_BVH.find_nearest(Vector(_bp[i])); d_ = (_bp[i] - np.array(h_[0])) @ np.array(h_[1])
    if d_ > -3.2: _bp[i] -= np.array(h_[1])*(d_ + 3.2)
BODY.data.vertices.foreach_set("co", to_m(_bp).astype(np.float32).ravel()); BODY.data.update()

# ---------- collar ---------------------------------------------------------------
col = Mesh()
for sg in (1, -1):
    n = 34; s = np.linspace(0, 1, n)
    top = curve(cfg('shirt.collar_top'), n)
    edge = curve(cfg('shirt.collar_edge'), n)
    base = curve([(2.0,21,752),(9,18,758),(15,10,764),(17,-2,767),(15.6,-16,768),(9,-24,768),(0,-26,768)], n); G = []
    for q in np.linspace(0, .8, 4): G.append(lerp(base, top, q))
    for q in np.linspace(0, 1, 12):
        P = lerp(top, edge, q); o = norm((P - np.array((0, -4, 0)))*[1, 1, 0]); G.append(P + o*(3.0*np.sin(np.pi*min(q*1.15, 1))**.8*(1 - .35*q))[..., None] if False else P + o*(3.2*math.sin(math.pi*q)**.7) + np.array((0, 0, 1.6*math.sin(math.pi*q))))
    G = np.array(G); low = rest_on(G[6:], SH_BVH, 2.6, 'min', np.array((0, -3, 740))); G[6:] = low; G = sm(G, 1, 1); G[:, 0] = np.array(G)[:, 0]
    V, F, UV = thick_sheet(G*[sg, 1, 1], 1.7, px_uv(G), normal_hint=np.array((0, -4, 745)))
    col.add(V, F, UV); N = grid_normals(G, np.array((0, -4, 745)))
    e = [G[-2, j] for j in range(n)]; stitches(np.array(e)*[sg, 1, 1], N[-2]*[sg, 1, 1], 0, 1); stitches(np.array(G[5:-1, 2])*[sg, 1, 1], N[5:-1, 2]*[sg, 1, 1], 0, 1)
COLLAR = col.obj("Char_Shirt_Collar", "Char_Clothing", MAT["Shirt_Cloth"])

# ---------- placket, buttons, cuffs --------------------------------------------------
trim = Mesh()
x, z = np.meshgrid(np.linspace(-6, 6, 7), np.linspace(752, 700, 24)); f = front_f(x, z, SH_BVH) + 1.1 - .5*(np.abs(x)/6)**6
G = np.stack([x, f, z], -1); trim.add(*thick_sheet(G, 1.6, px_uv(G), normal_hint=np.array((0, 0, 720)))); N = grid_normals(G, np.array((0, 0, 720)))
for c in (1, -2): stitches(G[:, c], N[:, c], 0, 1)
btn = Mesh(); BTN_SRC = []
def button(c, n, r, src):
    n = norm(np.asarray(n, float)); u = norm(np.cross(n, (0, 0, 1.))); v = np.cross(n, u); th = np.linspace(0, 2*np.pi, 25)[:-1]; prof = [(1.0, -.5), (1.03, .25), (.95, .62), (.80, .66), (.70, .48), (.3, .42)]
    V = np.concatenate([c + (u*np.cos(th)[:, None] + v*np.sin(th)[:, None])*r*a + n*b*r*.62 for a, b in prof] + [[c + n*.42*r*.62]]); btn.add(V, grid_faces(6, 24, True) + [(120+j, 120+(j+1) % 24, 144) for j in range(24)], tag=src)
    for a, b in ((.22, 0), (-.22, 0)):
        o = c + u*a*r + n*r*.30; V = np.concatenate([o + (u*np.cos(th[::3])[:, None] + v*np.sin(th[::3])[:, None])*r*.10, [o + n*.02*r]]); btn.add(V, [(j, (j+1) % 8, 8) for j in range(8)], mat=1, tag=src)
for z_ in cfg('shirt.button_heights'): button(np.array((0, float(front_f(0, z_, SH_BVH)) + 2.0, z_)), (0, 1, .35), 3.9, 0)
CUFF_T = (1.82, 2.03)
for sg in ((1, -1) if part('cuffs') else ()):
    G = []
    CR = ((1.85,11.4,15.4),(CUFF_T[0]+.004,12.0,16.2),(CUFF_T[0],13.0,17.3),(1.833,13.7,18.1),(1.885,13.6,17.8),(1.945,13.4,17.4),(2.005,13.2,16.9),(2.023,13.1,16.7),(2.031,12.5,16.1),(2.025,11.6,15.2),(1.975,11.4,15.0))
    for t, rx, rf in CR:
        c = arm_axis(t); R = arm_ring(c, arm_axis(t+.02) - arm_axis(t-.02), rx, rf, 48); G.append(R)
    G = np.array(G); trim.add(G.reshape(-1, 3)*[sg, 1, 1], grid_faces(len(G), 48, True), np.stack([np.tile(np.arange(48)/48, len(G)), np.repeat(np.linspace(0, .3, len(G)), 48)], 1), tag=sg)
    ax = norm(arm_axis(2.0) - arm_axis(1.85)); N = norm(G - np.array([arm_axis(t) for t, *_ in CR])[:, None])
    for r_, o in ((3, -1.6), (7, 1.6)):
        P = np.concatenate([G[r_], G[r_][:1]]) - ax*o; stitches(P*[sg, 1, 1], np.concatenate([N[r_], N[r_][:1]])*[sg, 1, 1], sg, 1)
    k = 41; ov = np.array([[lerp(G[r_, k+j], G[r_, k+j], 0) + N[r_, k+j]*(1.0 if 0 < j < 5 else .2) for j in range(6)] for r_ in range(2, 9)]); trim.add(*thick_sheet(ov*[sg, 1, 1], .9, px_uv(ov), normal_hint=arm_axis(1.9)*[sg, 1, 1]), tag=sg)
    button((G[5, k+3] + N[5, k+3]*1.6)*[sg, 1, 1], N[5, k+3]*[sg, 1, 1], 2.7, sg)
TRIM = trim.obj("Char_Shirt_Cuffs_Placket", "Char_Clothing", MAT["Shirt_Cloth"]); TRIM_SRC = trim.tags
material("Button_Hole", "#7D7483", "#5A5262", rough=.8, rim=0)
BUTTONS = btn.obj("Char_Buttons", "Char_Accessories", [MAT["Button_Pearl"], MAT["Button_Hole"]]); BUTTON_SRC = btn.tags
