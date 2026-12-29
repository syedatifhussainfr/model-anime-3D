def build_head():
    # rows denser through the face
    v = np.interp(np.linspace(0, 1, NHR), [0, .11, .30, .84, .92, 1], [0, 3.6, 6.0, 12.8, 15.0, NV]); u = np.linspace(0, 1, NHC + 1)[:-1]
    U, Vv = np.meshgrid(u, v)
    # --- slide one grid row on to the mouth line -------------------------
    P = head_surf(u_to_a(U), Vv); zc = P[:, NHC//2, 2] - CHIN; rm = int(np.argmin(np.abs(zc - MOUTH_Z)))
    for c in range(NHC):
        x = P[rm, c, 0]
        if P[rm, c, 1] > 30 and abs(x) < 20:
            g = np.linspace(v[rm] - .9, v[rm] + .9, 121); z = head_surf(np.full(121, u_to_a(u[c])), g)[:, 2] - CHIN
            vt = np.interp(-MOUTH_Z, -z, g); dv = (vt - v[rm]) * float(smooth(20, 11, abs(x)))
            for r in range(rm - 7, rm + 8): Vv[r, c] += dv * float(smooth(8, 0, abs(r - rm)))
    P = head_surf(u_to_a(U), Vv)
    # --- snap the grid to the eye outline, then relax in parameter space ---
    def phi(U, Vv):
        P = head_surf(u_to_a(U), Vv); p = np.full(U.shape, 50.)
        m = (P[..., 1] > 5) & (np.abs(P[..., 2] - CHIN - ECZ) < 22*EW) & (np.abs(P[..., 0]) > 8); p[m] = eye_phi(P[..., 0][m], P[..., 2][m] - CHIN); return p
    ph = phi(U, Vv); fixed = np.zeros(U.shape, bool); best = {}
    for dr, dc in ((0, 1), (1, 0)):
        for r in range(20, NHR - 30):
            for c in range(NHC - 1):
                r2, c2 = r + dr, c + dc; p1, p2 = ph[r, c], ph[r2, c2]
                if p1 * p2 < 0:
                    t = p1 / (p1 - p2)
                    for _ in range(4):
                        uu, vv = lerp(U[r, c], U[r2, c2], t), lerp(Vv[r, c], Vv[r2, c2], t)
                        q = float(phi(np.array([[uu]]), np.array([[vv]]))[0, 0]); t = np.clip(t - q / (p2 - p1), 0, 1)
                    uu, vv = lerp(U[r, c], U[r2, c2], t), lerp(Vv[r, c], Vv[r2, c2], t)
                    key, d = ((r, c), t) if t < .5 else ((r2, c2), 1 - t)
                    if key not in best or d < best[key][0]: best[key] = (d, uu, vv)
    for (r, c), (d, uu, vv) in best.items(): U[r, c], Vv[r, c], fixed[r, c] = uu, vv, True
    ph2 = phi(U, Vv); ph2[fixed] = 0
    lock = fixed.copy(); lock[rm-1:rm+2] = True; near = np.abs(ph) < 9
    for it in range(12):
        Un, Vn = U.copy(), Vv.copy()
        Un[1:-1, 1:-1] = (U[:-2, 1:-1] + U[2:, 1:-1] + U[1:-1, :-2] + U[1:-1, 2:]) / 4; Vn[1:-1, 1:-1] = (Vv[:-2, 1:-1] + Vv[2:, 1:-1] + Vv[1:-1, :-2] + Vv[1:-1, 2:]) / 4
        m = near & ~lock; U[m] = lerp(U[m], Un[m], .5); Vv[m] = lerp(Vv[m], Vn[m], .5)
    P = head_surf(u_to_a(U), Vv); V = list(P.reshape(-1, 3)); idx = lambda r, c: r * NHC + c % NHC
    UV = {}                       # per-loop uv so the back seam stays clean
    inside = (ph2 < -1e-6) & ~fixed
    # --- mouth: rip the row between the corners -----------------------------
    xm = P[rm, :, 0]; mc = [c for c in range(NHC) if abs(xm[c]) < MOUTH_W and P[rm, c, 1] > 30]; low = {}
    for c in mc: low[c] = len(V); V.append(P[rm, c].copy())
    F, LUV = [], []
    def add(vs, uvs): F.append(vs); LUV.extend(uvs)
    for r in range(NHR - 1):
        for c in range(NHC):
            cs = [(r, c), (r, c+1), (r+1, c+1), (r+1, c)]
            keep = [q for q in cs if not inside[q[0], q[1] % NHC]]
            if len(keep) < 3 or (len(keep) == 3 and not all(fixed[q[0], q[1] % NHC] for q in keep if (abs(q[0]-r)+abs(q[1]-c)) >= 0 and False)): 
                if len(keep) < 3: continue
            if len(keep) == 4 and all(fixed[q[0], q[1] % NHC] for q in cs):
                cu = np.mean([U[q[0], q[1] % NHC] for q in cs]); cv = np.mean([Vv[q[0], q[1] % NHC] for q in cs])
                if phi(np.array([[cu]]), np.array([[cv]]))[0, 0] < 0: continue
            vs, uv = [], []
            for q in keep[::-1]:
                cc = q[1] % NHC; i = idx(*q)
                if q[0] == rm and r == rm and cc in low: i = low[cc]
                vs.append(i); uu = U[q[0], cc] + (1 if (q[1] == NHC) else 0); uv.append((uu, 1 - Vv[q[0], cc] / NV))
            add(vs, uv)
    # --- top pole cap
    V.append(np.array((0, -9, CHIN + 148.1))); t = len(V) - 1
    for c in range(NHC): add([idx(0, c), idx(0, c+1), t], [(U[0, c], 1), (U[0, c] + .006, 1), (U[0, c], 1)])
    # --- mouth cavity: extrude lips inwards into a closed bag
    ups = [idx(rm, c) for c in mc]; lows = [low[c] for c in mc]; cl, cr = idx(rm, mc[0]-1), idx(rm, mc[-1]+1)
    loop = [cl] + ups + [cr] + lows[::-1]; nl = len(loop); nskin = len(F); prev = loop; lip_side = {}
    for depth, op in ((1.2, .25), (4, 2.2), (10, 4.5), (17, 4.0)):
        cur = []
        for j, i in enumerate(loop):
            p = V[i].copy(); s = 0 if i in (cl, cr) else (1 if j <= len(ups) else -1); w = 1 - (p[0] / (MOUTH_W + 1.2))**2
            p[1] -= depth; p[2] += s * op * max(w, 0) ** .5; p[0] *= 1 - .012 * depth; lip_side[len(V)] = s if s else 1; cur.append(len(V)); V.append(p)
        for j in range(nl): add([prev[j], prev[(j+1) % nl], cur[(j+1) % nl], cur[j]], [(.5, .4)] * 4)
        prev = cur
    add(prev, [(.5, .4)] * nl)
    nmouth = len(F)
    # --- eyelid rim: extrude the opening edge inwards (gives lids thickness)
    cnt = {}
    for f in F[:nskin]:
        for a, b in zip(f, f[1:] + f[:1]): cnt[(a, b)] = cnt.get((a, b), 0) + 1
    rim_v = {}
    for (a, b) in list(cnt):
        if (b, a) not in cnt and abs(V[a][2] - CHIN - ECZ) < 18*EW and V[a][1] > 10 and abs(V[a][0]) > 10:
            q = []
            for i in (a, b):
                if i not in rim_v:
                    p = V[i].copy(); n = face_n(p[0], p[2]-CHIN)[0]; p = p - n * 5.0; c = np.array((ECX * np.sign(p[0]), 0, ECZ + CHIN)); p[0] += .02*(p[0]-c[0]); p[2] += .02*(p[2]-c[2])
                    rim_v[i] = len(V); V.append(p)
                q.append(rim_v[i])
            add([b, a, q[0], q[1]], [(.1, .4)] * 4)
    ob = new_object("Char_Head", V, F, "Char_Face", [MAT["Skin_Face"], MAT["Mouth_Inside"]], face_uv=LUV, recalc=False)
    for i in range(nskin, nmouth): ob.data.polygons[i].material_index = 1
    lip = np.where(np.array([p[2] for p in V]) - CHIN < MOUTH_Z - .02, -1, 1); lip[lows] = -1; lip[ups] = 1
    for i, s_ in lip_side.items(): lip[i] = s_
    ob.vertex_groups.new(name="Outline_Width").add([i for i in range(len(V)) if i not in lip_side and i not in rim_v and i not in set(rim_v.values()) and i not in set(ups) | set(lows)], 1., 'REPLACE')
    PV = np.array(V); g_ = np.round(1 - .68*np.exp(-(PV[:, 0]/11)**4 - ((PV[:, 2] - CHIN - 31)/22)**4)*smooth(36, 48, PV[:, 1]), 2); m_ = (np.abs(PV[:, 2] - CHIN - ECZ) < 20*EW) & (PV[:, 1] > 8); g_[m_] *= smooth(.5, 5, eye_phi(PV[m_, 0], PV[m_, 2] - CHIN)); g_ *= 1 - smooth(2.5, 6.4, np.abs(PV[:, 0]))*smooth(24, 11, np.abs(PV[:, 0]))*smooth(15, 4, np.abs(PV[:, 2] - CHIN - MOUTH_Z))*smooth(26, 34, PV[:, 1]); g_ = np.round(g_, 2)       # no hull at the mouth corners
    for q_ in np.unique(g_[g_ < 1]): ob.vertex_groups["Outline_Width"].add(np.nonzero(g_ == q_)[0].tolist(), float(q_), 'REPLACE')
    ob.vertex_groups["Outline_Width"].remove(list(lip_side) + list(rim_v) + list(set(rim_v.values())) + ups + lows)
    ob.data.attributes.new("lip_side", 'INT', 'POINT').data.foreach_set("value", lip.astype(np.int32))
    bm = bmesh.new(); bm.from_mesh(ob.data)
    loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
    # remember lower-lip vertices for the mouth shape keys
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    return ob

# ---------- face texture painted through the position map --------------
def paint_face(n=2048//TEX_DIV):
    u, v = np.meshgrid((np.arange(n)+.5)/n, (np.arange(n)+.5)/n); P = head_surf(u_to_a(u), (1 - v) * NV)
    x, f, z = P[..., 0], P[..., 1], P[..., 2] - CHIN; ax = np.abs(x); front = smooth(0, 20, f); zr = z; z = canon(z)
    c = np.broadcast_to(srgb(PAL['skin']), (n, n, 3)).copy()
    c *= (1 + .012 * (vnoise(n, n, 9, 9, 3) - .5))[..., None]
    c = mixc(c, srgb(PAL['skin_blush']), .36 * front * np.exp(-((ax - 29)/8.5)**2 - ((z - 41)/6.0)**2))         # blush
    c = mixc(c, srgb(PAL['skin_lid']), .30 * front * np.exp(-((ax - ECX + 2)/14)**2 - ((zr - ECZ - 11.5*ESZ)/3.5)**2))          # lid warmth
    c = mixc(c, srgb(PAL['skin_nose_light']), .85 * front * smooth(1.25, .5, np.hypot(x/.85, (z - 45.6)/1.5)))          # nose highlight
    c = mixc(c, srgb(PAL['skin_nose_line']), .9 * front * smooth(1.2, .5, np.hypot(x/.45, (z - 40.0)/1.3)))            # nose tick
    c = mixc(c, srgb(PAL['skin_lip']), .55 * front * smooth(1.2, .4, np.hypot(x/6.4, (zr - MOUTH_Z - .3)/1.6)))           # lip tint
    c = mixc(c, srgb(PAL['skin_lip_light']), .5 * front * smooth(1.2, .3, np.hypot(x/3.2, (z - 18.9)/.9)))              # lower lip gleam
    c = mixc(c, srgb(PAL['skin_jaw']), .35 * smooth(6, -4, z) * smooth(46, 34, f))                                # under jaw warmth
    c = mixc(c, srgb("#6A4246"), smooth(120, 128, z + .35*np.minimum(f, 0)*-1) * smooth(40, 0, f) * .0)
    return make_image("face_basecolor", c)

material("Skin_Face", PAL['skin'], PAL['skin_shadow'], paint_face(), rough=.55, pos=.185, soft=.012, cel=.95, rim=.0)
material("Skin_Body", PAL['skin_body'], PAL['skin_body_shadow'], rough=.55, pos=.20, soft=.03, cel=.94, rim=.0)
material("Mouth_Inside", "#8A383E", "#8A383E", rough=.5, rim=0)
material("Ink_Lash", PAL['lash'], PAL['lash_shadow'], rough=.6, rim=0, cel=1)
material("Ink_Mouth", PAL['mouth_line'], PAL['mouth_line_shadow'], rough=.6, rim=0, cel=1)
material("Brow", PAL['brow'], PAL['brow_shadow'], rough=.7, rim=0, cel=1)
material("Lid_Crease", PAL['skin_crease'], PAL['skin_crease_shadow'], rough=.7, rim=0, cel=1)
material("Teeth", "#FFF8F2", "#E6D8D8", rough=.3, rim=0)
material("Tongue", "#E47F7F", "#C46066", rough=.4, rim=0)

HEAD = build_head()
def soften_face_normals(ob):
    """anime trick: nose, lips and sockets are shaded with the normals of the smooth underlying face"""
    n = len(ob.data.vertices); P = co_px(ob); N = np.empty(n*3); ob.data.vertices.foreach_get("normal", N); N = N.reshape(-1, 3)
    D0 = head_surf(u_to_a(_u), _v, False); bv = BVHTree.FromPolygons([Vector(p) for p in D0.reshape(-1, 3)], grid_faces(500, 401, False, 0, True)); z = P[:, 2] - CHIN
    G0 = N.copy(); edge = np.minimum(jaw_z(P[:, 0]), 13.); gap = np.where(P[:, 1] > 12, face_f(P[:, 0], z) - P[:, 1], 0)
    w = smooth(-14, -2, P[:, 1])*smooth(-1.3, -.5, z - edge)*smooth(96, 84, z)*smooth(6, 3.5, gap)*smooth(-.97, -.8, G0[:, 2])
    yj = np.interp(np.abs(P[:, 0]), _jx[:200], ring(_ja, _jr[6], _jr[3], _jr[4], _jr[5], _jr[7], 2.1)[1][:200]); w *= np.where((z < np.maximum(edge + .6, 15.5)) & (np.abs(P[:, 0]) < 18.6), smooth(6, 3, yj - P[:, 1]), 1)      # neck just below the edge is not face
    w = np.maximum(w, smooth(19, 27, P[:, 1])*smooth(-3, -1, z)*smooth(30, 20, z))
    for i in np.nonzero(w > 0)[0]:       # the whole face stays clean down to the jaw line, as drawn
        q = np.array(bv.find_nearest(Vector(P[i]))[1]); q = q if q[1] > 0 else -q; q = norm(np.array((q[0]*.30, -max(q[1], .35), q[2]*.25 + .22))); N[i] = norm(lerp(G0[i], q, w[i]))
    neck = (1 - w)*smooth(21, 17, z)*smooth(-24, -15, z)*smooth(-16, -6, P[:, 1])          # and its shadow falls on the neck
    for i in np.nonzero(neck > 0)[0]: N[i] = norm(lerp(N[i], norm(np.array((G0[i, 0]*.4, -.15, -1.))), neck[i]))
    ob.data.normals_split_custom_set_from_vertices(N.tolist())
soften_face_normals(HEAD)

# ---------- strips lying on the face (lashes, brows, creases) ----------
def face_strip(m, inner, outer, n, off, th, mat=0, mirror=True, seg=6, free=None):
    """lens-shaped solid ribbon between two (x,z) curves"""
    A, B = curve(inner, n), curve(outer, n); s = np.linspace(0, 1, seg)
    for sgn in ((1, -1) if mirror else (1,)):
        X = A[:, None] * (1 - s[None, :, None]) + B[:, None] * s[None, :, None]; x, z = X[..., 0], X[..., 1]
        bul = np.sin(np.pi * s)[None] * np.ones((n, 1)); taper = np.clip(np.linalg.norm(A - B, axis=1) / 1.5, 0, 1)[:, None]
        T = on_face(x, z, off + th * bul * taper); L = on_face(x, z, off - .8 * np.ones_like(x)*taper)
        if free is not None:      # outer lashes leave the skin and point sideways instead of wrapping round the temple
            q = np.maximum(x - free[0], 0); fr = float(face_f(free[0], ECZ + 2)) - free[1]*q + off
            for g, o_ in ((T, th*bul*taper), (L, -.8*taper)): g[..., 1] = np.where(q > 0, np.maximum(g[..., 1], fr + o_), g[..., 1]); g[..., 0] = np.where(q > 0, lerp(g[..., 0], x, smooth(0, 2, q)), g[..., 0])
        for g in (T, L): g[..., 0] *= sgn
        V = np.concatenate([T.reshape(-1, 3), L.reshape(-1, 3)]); k = n * seg
        F = grid_faces(n, seg) + grid_faces(n, seg, False, k, True)
        for i in range(n - 1): F += [(i*seg, (i+1)*seg, k+(i+1)*seg, k+i*seg), (k+i*seg+seg-1, k+(i+1)*seg+seg-1, (i+1)*seg+seg-1, i*seg+seg-1)]
        e = (n-1)*seg
        for i in range(seg - 1): F += [(i, k+i, k+i+1, i+1), (e+i+1, k+e+i+1, k+e+i, e+i)]
        m.add(V, F, mat=mat)
lash = Mesh()
LI = EY(cfg('face.lash_inner'))
LO = EY(cfg('face.lash_outer'))
face_strip(lash, LI, LO, 60, .9, .8, free=(ECX + 11.9*ESX, 1.3))
for root_a, root_b, tip in [EY(q) for q in cfg('face.lash_spikes')]:
    a, b, t = map(np.array, (root_a, root_b, tip)); mid = lambda p: (p*.55 + t*.45) + np.array([.1, -.2])
    face_strip(lash, [a, mid(a), t], [b, mid(b), t+1e-3], 6, 1.0, .5, seg=4, free=(ECX + 11.9*ESX, 1.3))
LASH = lash.obj("Char_Eyelashes_Upper", "Char_Face", MAT["Ink_Lash"])
lw = Mesh()
face_strip(lw, EY(cfg('face.lower_lash_upper')), EY(cfg('face.lower_lash_lower')), 16, .4, .25, seg=4)
for x, z in EY(cfg('face.lower_lash_dots')): face_strip(lw, [(x-.35,z),(x,z-.35),(x+.35,z-.7)], [(x-.1,z+.3),(x+.25,z-.05),(x+.45,z-.6)], 4, .3, .12, seg=4)
LASHL = lw.obj("Char_Eyelashes_Lower", "Char_Face", MAT["Ink_Lash"])
cr = Mesh(); face_strip(cr, EY(cfg('face.crease_lower')), EY(cfg('face.crease_upper')), 20, .15, .25, seg=4)
CREASE = cr.obj("Char_Eyelid_Crease", "Char_Face", MAT["Lid_Crease"])
br = Mesh(); face_strip(br, [(x, z + cfg('face.brow_move')) for x, z in cfg('face.brow_lower')], [(x, z + cfg('face.brow_move')) for x, z in cfg('face.brow_upper')], 28, .4, .6, seg=6)
BROWS = br.obj("Char_Eyebrows", "Char_Face", MAT["Brow"])
mo = Mesh(); face_strip(mo, [(x*(MOUTH_W + .3)/8.2, MOUTH_Z + z) for x, z in cfg('face.mouth_line_lower')], [(x*(MOUTH_W + .3)/8.2, MOUTH_Z + z) for x, z in cfg('face.mouth_line_upper')], 24, .12, .12, mirror=False, seg=4)
MOUTHL = mo.obj("Char_Mouth_Line", "Char_Face", MAT["Ink_Mouth"])

# ---------- teeth and tongue -------------------------------------------
mt = Mesh()
for s, z0 in ((1, MOUTH_Z + 2.3), (-1, MOUTH_Z - 4.4)):
    a = np.linspace(-1.15, 1.15, 19); G = np.array([[(8.2*np.sin(t), 38 + 11*np.cos(t), CHIN + z0 + s*q) for t in a] for q in (0, 1.4, 2.8)])
    mt.add(*thick_sheet(G, 1.2), mat=0)
ph_, th_ = np.meshgrid(np.linspace(0, 2*np.pi, 17)[:-1], np.linspace(0.02, np.pi-.02, 9))
mt.add(np.stack([5.4*np.sin(th_)*np.cos(ph_), 40 + 9*np.cos(th_), CHIN + MOUTH_Z - 4.4 + 1.7*np.sin(th_)*np.sin(ph_)], -1), grid_faces(9, 16, True), mat=1)
TEETH = mt.obj("Char_Teeth_Tongue", "Char_Face", [MAT["Teeth"], MAT["Tongue"]]); TEETH.visible_shadow = False

# ---------- eyeballs ----------------------------------------------------
EYE_SPAN = 17.0*max(1., ESX, ESZ)       # half size of the eyeball texture window
def paint_eye(n=1024//TEX_DIV):
    y, x = np.mgrid[0:n, 0:n]; x = ((x+.5)/n*2-1)*EYE_SPAN; y = ((y+.5)/n*2-1)*EYE_SPAN
    c = np.broadcast_to(srgb(PAL['eye_white']), (n, n, 3)).copy(); aa = .22
    c = mixc(c, srgb(PAL['eye_white_shadow']), smooth(2.2, 5.2, y + .10*np.abs(x)))                       # lid shadow on the sclera
    x, y = x*8.8/IRIS_W, y*10.9/IRIS_H; e = np.hypot(x/8.8, y/10.9); r = lambda k: smooth(k + aa/9, k - aa/9, e); t = y / 10.9
    g = np.empty_like(c)
    stops = [(-1, PAL['iris_bottom']), (-.6, PAL['iris_low']), (-.25, PAL['iris']), (.05, PAL['iris_mid']), (.35, PAL['iris_high']), (1, PAL['iris_top'])]
    for k in range(3): g[..., k] = np.interp(t, [s[0] for s in stops], [srgb(s[1])[k] for s in stops])
    ang = np.arctan2(y, x); rad = .5 + .5*np.sin(ang*46 + 2*np.sin(ang*7)); g = mixc(g, g*.80, rad * smooth(.25, .6, e) * smooth(.95, .7, e) * .5)
    g = mixc(g, srgb(PAL['iris_glow']), .85 * smooth(1.08, .9, np.hypot(x/5.3, (y + 9.3)/4.6)))          # lower glow
    g = mixc(g, srgb(PAL['iris_glow_ring']), .35 * smooth(.62, .8, e) * smooth(.95, .85, e) * smooth(.1, -.5, t))
    c = mixc(c, srgb(PAL['iris_ring']), r(1.0)); c = mixc(c, g, r(.90))
    c = mixc(c, srgb(PAL['iris_core']), smooth(1.35, 1.0, np.hypot(x/2.9, (y - .1)/4.7)) * .6)
    c = mixc(c, srgb(PAL['iris_pupil']), smooth(1.06, .94, np.hypot(x/2.35, (y - .1)/3.9)))                    # pupil
    return make_image("eye_basecolor", c)
material("Eye", "#FFFFFF", "#D9CFDA", paint_eye(), rough=.12, pos=.12, soft=.05, cel=1, rim=0)
material("Eye_Highlight", "#FFFFFF", "#FFFFFF", rough=.1, cel=1, rim=0, emit=1.)
EYES = {}
for side, sgn in (("L", 1), ("R", -1)):
    nr, na = 18, 48; V, UV, F = [], [], []
    rr = np.linspace(0, 1, nr)[1:]; an = np.linspace(0, 2*np.pi, na + 1)[:-1]
    cx, cz = ECX, ECZ; RX, RZ = 15.6*ESX, 13.8*ESZ
    c0 = float(eye_surface(cx, cz)); V.append((cx, c0, cz)); UV.append((cx, cz))
    for q in rr:
        x = cx + RX*q*np.cos(an); z = cz + RZ*q*np.sin(an); f = eye_surface(np.minimum(x, ECX + 17*ESX), z); f = np.maximum(f, 14)
        V += list(zip(x, f, z)); UV += list(zip(x, z))
    rim = np.array(V[-na:]); back = np.array((14., 18., cz))
    for q in np.linspace(0, 1, 9)[1:]:
        k = np.cos(q * np.pi/2); p = back + (rim - back) * np.array((k, 1, k)) ; p[:, 1] = rim[:, 1] - (rim[:, 1] - 8) * np.sin(q*np.pi/2)
        if q == 1: V.append(p.mean(0)); UV.append((cx + 16, cz + 16))
        else: V += list(map(tuple, p)); UV += [(cx + 16, cz + 16)] * na
    V = np.array(V); nring = nr - 1 + 7
    F = [(0, 1 + j, 1 + (j+1) % na) for j in range(na)] + grid_faces(nring, na, True, 1)
    last = 1 + (nring-1)*na; F += [(last + (j+1) % na, last + j, len(V)-1) for j in range(na)]
    UV = (np.array(UV) - np.array(IRIS_C)); UV[:, 0] *= sgn; UV = np.clip(UV / EYE_SPAN * .5 + .5, .002, .998)
    V[:, 0] *= sgn; V[:, 2] += CHIN
    EYES[side] = new_object("Char_Eyeball_" + side, V, F, "Char_Face", MAT["Eye"], uv=UV)
    hl = Mesh()          # raised catch-lights (same screen side on both eyes, like the sheet)
    for dx, dz, a_, b_ in ((-4.3, 5.0, 2.1, 2.25), (4.6, 4.4, .55, .55), (5.4, -4.6, .75, .75)):
        dx, a_, dz, b_ = dx*IRIS_W/8.8, a_*IRIS_W/8.8, dz*IRIS_H/10.9, b_*IRIS_H/10.9; X = sgn*IRIS_C[0] + dx; Z = IRIS_C[1] + dz; pts = [(X, Z)] + [(X + a_*q*np.cos(t), Z + b_*q*np.sin(t)) for q in (.6, 1) for t in np.linspace(0, 2*np.pi, 21)[:-1]]
        pts = np.array(pts); f = eye_surface(pts[:, 0], pts[:, 1]) + np.concatenate([[.75], np.full(20, .65), np.full(20, .15)])
        hl.add(np.stack([pts[:, 0], f, pts[:, 1] + CHIN], 1), [(0, 1+j, 1+(j+1) % 20) for j in range(20)] + grid_faces(2, 20, True, 1))
    EYES["H" + side] = hl.obj("Char_Eye_Highlights_" + side, "Char_Face", MAT["Eye_Highlight"])

# ---------- ears ---------------------------------------------------------
ear = Mesh(); EAR_Z = cfg('head.ear_height')
nr, na = 12, 36; an = np.linspace(0, 2*np.pi, na+1)[:-1]
for sgn in (1, -1):
    G = []
    for q in np.linspace(.06, 1, nr):
        ez = np.where(np.sin(an) > 0, 17, 14.5) * np.sin(an); ef = (10.5 + 2.0*np.sin(an)) * np.cos(an)
        rim = 3.0*np.exp(-((q-.84)/.12)**2) * (1 - .75*np.exp(-((np.arctan2(np.sin(an+.2), np.cos(an+.2)))/.7)**2))
        ant = 1.6*np.exp(-((q-.55)/.10)**2) * smooth(-.2, .5, -np.cos(an)); bowl = -3.0*np.exp(-(q/.42)**2)
        out = 2.5 + rim + ant + bowl - 4.5*smooth(.88, 1, q)
        f = -8 + ef*q; z = EAR_Z + ez*q
        G.append(np.stack([44.4 + out + .30*(-f - 8 + 6) * 1.0, f - .16*out, CHIN + z], -1))
    G = np.array(G); inn = G[-1].copy(); inn[:, 0] = 40.8; inn[:, 1:] = (inn[:, 1:] - [-6, CHIN+EAR_Z])*.86 + [-6, CHIN+EAR_Z]
    G = np.concatenate([G, inn[None]]); G[..., 0] *= sgn
    o = ear.add(np.concatenate([G.reshape(-1, 3), G[0].mean(0)[None]]), grid_faces(nr+1, na, True)); ear.F += [(o + (nr+1)*na, o + j, o + (j+1) % na) for j in range(na)]; ear.M += [0]*na
EARS = ear.obj("Char_Ears", "Char_Face", MAT["Skin_Body"])
