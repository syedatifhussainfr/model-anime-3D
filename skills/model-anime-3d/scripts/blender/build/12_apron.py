# apron atlas: left half = skirt front (x -130..130, z 350..610), right half = bib & plain cloth (x -65..65, z 610..740)
def paint_apron(n=2048//TEX_DIV):
    c = fabric_tex("apron", PAL['apron'], n, .014, .012, 4); u, v = np.meshgrid((np.arange(n)+.5)/n, (np.arange(n)+.5)/n); sh = np.zeros((n, n))
    X, Z = (u/.5)*260 - 130, 350 + v*260; L = u < .495
    for sg in (1, -1):
        for pts, k in ((([(-1,522),(14,540),(29,568),(23,545),(12,523),(1,512),(-1,512)]), .9), (([(-1,396),(9,404),(20,438),(31,490),(19,462),(9,434),(-1,428)]), .85),
                       (([(66,560),(71,520),(78,460),(85,368),(76,368),(73,440),(68,510)]), .95), (([(44,590),(52,570),(60,535),(54,560),(47,580)]), .8), (([(97,520),(104,470),(112,378),(104,378),(100,450)]), .8)):
            sh = np.maximum(sh, k * poly_mask(sg*X, Z, pts, 1.1) * L)
    X, Z = ((u - .5)/.5)*130 - 65, 610 + v*130; R = u > .505
    sh = np.maximum(sh, R * .9 * poly_mask(X, Z, [(-33,664),(-14,668),(10,668),(31,671),(20,655),(6,648),(-10,646),(-24,653)], .8) * smooth(.0, 1, (671 - Z)/10 + .55))
    for sg in (1, -1):
        for pts, k in (([(44,712),(49,690),(52,668),(49,672),(46,690)], .7), ([(38,650),(36,636),(33,622),(38,622),(41,636)], .85), ([(14,640),(12,630),(10,621),(15,621),(17,630)], .7)): sh = np.maximum(sh, k * R * poly_mask(sg*X, Z, pts, .7))
    c = mixc(c, srgb(PAL['apron']), smooth(.85, .86, u)*smooth(.90, .91, v)); return make_image("apron_basecolor", mixc(c, srgb(PAL['apron_fold']), sh))
PLAIN = lambda P: np.stack([.93 + .05*np.sin(P[..., 0]*.02), .955 + .035*np.sin(P[..., 2]*.02)], -1)      # flat cloth patch in the atlas
def apron_uv(P):
    f = (np.abs(P[..., 0]) < 129) & (P[..., 1] > 0) & (P[..., 2] < 611); q = np.stack([(P[..., 0] + 130)/260*.5, (P[..., 2] - 350)/260], -1); return np.where(f[..., None], np.clip(q, .003, .996), PLAIN(P))
def bib_uv(P): return np.stack([.5 + (np.clip(P[..., 0], -64, 64) + 65)/130*.5, np.clip((P[..., 2] - 610)/130, .003, .9)], -1)
material("Apron_White", PAL['apron'], PAL['apron_shadow'], paint_apron(), rough=.85, pos=.18, soft=.03, bump=NRM_FABRIC, bump_scale=.3)
apron = Mesh()
def apron_off(a, z): return 3.4 + 3.0*smooth(600, 420, z) + 2.4*smooth(.74, .66, np.abs((a+np.pi) % (2*np.pi)-np.pi))*smooth(590, 440, z)
def panel(a_of, zh_of, nu, nv):
    G = []
    for q in np.linspace(0, 1, nv):
        z0 = 611.0; zz = z0 + (HEM + 14 - z0)*q; a_ = a_of(q, zz); zh = zh_of(a_); z = z0 + (zh - z0)*q; G.append(skirt_pt(a_, z, apron_off(a_, z), .92))
    G = np.array(G); u = np.linspace(0, 1, nu); hem = 1.0*np.exp(-((1-np.linspace(0, 1, nv))/.012)**2)
    c = np.array((0, 0, 500)); V, F, UV = thick_sheet(G, 1.9, apron_uv(G) if nu > 100 else PLAIN(G), normal_hint=c); apron.add(V, F, UV); N = grid_normals(G, c)
    stitches(G[-2], N[-2], 0, 0, 5.2, 3.1); stitches(G[3:, 1], N[3:, 1], 0, 0, 5.2, 3.1); stitches(G[3:, -2], N[3:, -2], 0, 0, 5.2, 3.1)
    return G
A1 = math.radians(95)
HEM = cfg('apron.hem_height'); hemz = lambda a_: HEM + 14*smooth(.64, .74, np.abs(a_)) + 3*np.sin(np.abs(a_)*3)
APG = panel(lambda q, z: np.linspace(-A1, A1, 171), hemz, 171, 40)
for sg in (1, -1):
    panel(lambda q, z: sg*np.linspace(A1 - .03 + math.radians(17)*smooth(545, 380, z), math.radians(139), 31)[::sg], lambda a_: HEM + 15 + 0*a_, 31, 40)
APRON = apron.obj("Char_Apron_Skirt", "Char_Clothing", MAT["Apron_White"])

# ---------- waistband --------------------------------------------------------------------
wb = Mesh(); a = np.linspace(0, 2*np.pi, 129)[:-1]; G = []
for z, o in ((603.5, -2), (603, .4), (605, 1.4), (609, 1.8), (614, 2.0), (619, 1.8), (623, 1.4), (625, .4), (624.5, -2)):
    x, f = ring(a, 45+o, 56+o, 7, -30.5-o, 2.2, 2.15); G.append(np.stack([x, f, np.full(128, z)], 1))
G = np.array(G); wb.add(G.reshape(-1, 3), grid_faces(9, 128, True), PLAIN(G.reshape(-1, 3))); N = norm((G - [0, 7, 0])*[1, 1, 0])

# ---------- bib ------------------------------------------------------------------------------
BIB_W = pairs('apron.bib_half_width')
nu, nv = 61, 40; G = []
for q in np.linspace(0, 1, nv):
    z = lerp(720, 618, q); u = np.linspace(-1, 1, nu); x = u*float(table(BIB_W, z)); f = front_f(x, np.full(nu, z)) + 3.2
    f = f + smooth(668, 630, z)*(.7*np.cos(x*.33) + .3*np.cos(x*.71 + .4)) * smooth(1, .75, np.abs(u)) + .9*np.exp(-((z - 662 - 10*np.abs(u))/5)**2)*smooth(.8, .3, np.abs(u))
    G.append(np.stack([x, f, np.full(nu, z)], 1))
G = np.array(G); G[..., 1] = sm(sm(G[..., 1], 3, 0), 2, 1); G = rest_on(G, SH_BVH, 2.6, 'min', np.array((0, 0, 670))); BIBG = G
V, F, UV = thick_sheet(G, 2.0, bib_uv(G), normal_hint=np.array((0, 0, 670))); wb.add(V, F, UV); N = grid_normals(G, np.array((0, 0, 670)))
stitches(G[2], N[2], 0); stitches(G[3:-2, 1], N[3:-2, 1], 0); stitches(G[3:-2, -2], N[3:-2, -2], 0)
BIB_BVH = bvh_of(np.concatenate([G.reshape(-1, 3)]), grid_faces(nv, nu))

# ---------- shoulder straps (cross at the back) ------------------------------------------------
STRAP_PTS = cfg('apron.strap_path')
STRAPG = {}
for sg in (1, -1):
    C = curve(STRAP_PTS, 64); C = rest_on(C, TORSO_BVH, 3.0, 1., np.array((0, 0, 690))); C = sm(C, 3); t = np.linspace(0, 1, 64)
    h = []
    for p in C:
        q = TORSO_BVH.find_nearest(Vector(p)); n = np.array(q[1]); n = n if n @ (np.array(q[0]) - np.array((0, 0, 690))) > 0 else -n; h.append(n)
    T, N, B = frames(C, sm(np.array(h), 6)); lift = 3.0*np.exp(-((t - .76)/.10)**2)*(sg < 0)
    C = C + N*lift[:, None]; w = np.linspace(-1, 1, 9); G = C[:, None] + B[:, None]*(w[None, :, None]*8.3) - N[:, None]*(1.3*w**2)[None, :, None]
    G = rest_on(G, TORSO_BVH, 1.9 + lift[:, None], 'min', np.array((0, 0, 690))); G = sm(G, 2); G[:14] = rest_on(G[:14], SH_BVH, 2.2, 'min', np.array((0, 0, 690))); G = G*[sg, 1, 1]; STRAPG[sg] = G
    s_ = np.arange(64)*3.2/110; V, F, UV = thick_sheet(G, 1.8, PLAIN(G), normal_hint=np.array((0, 0, 690))); wb.add(V, F, UV); NN = grid_normals(G, np.array((0, 0, 690)))
    for c in (1, -2): stitches(G[7:-3, c], NN[7:-3, c], 0)
# drawn waistband edges : dropped onto whatever is outermost there (bib gathers, straps, apron)
_V, _F = [], []; _o = 0
for m_ in (wb, apron):
    _V += [Vector(v) for v in np.concatenate([np.asarray(v).reshape(-1, 3) for v in m_.V])]; _F += [tuple(int(i) + _o for i in f_) for f_ in m_.F]; _o = len(_V)
_T = BVHTree.FromPolygons(_V, _F)
for z_ in (624.3, 604.8):
    P_ = []
    for a_ in np.linspace(0, 2*np.pi, 161)[:-1]:
        d_ = np.array((np.cos(a_), np.sin(a_), 0.)); h_ = _T.ray_cast(Vector(np.array((0, 12., z_)) + d_*160), Vector(-d_))[0]; P_.append(np.array(h_) + d_*.45)
    P_ = np.array(P_); P_ = (np.roll(P_, 1, 0) + 2*P_ + np.roll(P_, -1, 0))/4; tube(wb, P_, .85, 2, 0, True)
BIB = wb.obj("Char_Apron_Bib_Straps", "Char_Clothing", [MAT["Apron_White"], MAT["Stitch"], MAT["Ink_Line"]])

# ---------- metal buckles -------------------------------------------------------------------------
buc = Mesh(); wb2 = Mesh()
for sg in (1, -1):
    ib = int(np.argmin(np.abs(STRAPG[sg][:16, 4, 2] - 716))); c = STRAPG[sg][ib, 4].copy(); n = grid_normals(STRAPG[sg], np.array((0, 0, 690)))[ib, 4]; n = norm(n*[.75, 1, .8]); up = norm(np.array((0, 0, 1.)) - n*n[2]); rt = np.cross(up, n); c = c + n*2.6
    th = np.linspace(0, 2*np.pi, 61)[:-1]; e = lambda q, p: np.sign(q)*np.abs(q)**p
    path = c + rt*(e(np.cos(th), .42)*10.0)[:, None] + up*(e(np.sin(th), .42)*7.7)[:, None]; T = norm(np.roll(path, -1, 0) - np.roll(path, 1, 0)); O = np.cross(T, n); ph = np.linspace(0, 2*np.pi, 13)[:-1]
    G = path[:, None] + O[:, None]*(e(np.cos(ph), .75)*2.4)[None, :, None] + n*(e(np.sin(ph), .8)*1.9)[None, :, None]
    F = [(i*12+j, i*12+(j+1) % 12, ((i+1) % 60)*12+(j+1) % 12, ((i+1) % 60)*12+j) for i in range(60) for j in range(12)]; buc.add(G.reshape(-1, 3), F)
    # strap end folded over the buckle bar
    u_, v_ = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(-1, 1, 9)); pad = c[None, None] + rt*(u_*7.4)[..., None] + up*(v_*5.2)[..., None] + n*(1.5 - 1.7*np.abs(v_)**3 - .5*np.abs(u_)**4)[..., None]
    wb2.add(*thick_sheet(pad, 2.4, PLAIN(pad), normal_hint=c - n*30))
BUCKLES = buc.obj("Char_Buckles", "Char_Accessories", MAT["Metal_Silver"]); BUCKTAB = wb2.obj("Char_Buckle_Straps", "Char_Clothing", MAT["Apron_White"])

# ---------- bow ---------------------------------------------------------------------------------------
SK_BVH = bvh_of(np.concatenate([SKG, SKG[:, :1]], 1), grid_faces(nz, na+1))
bow = Mesh(); BOW_C = np.array((0., -38., 611.))
for sg in (1, -1):
    n = 26; t = np.linspace(0, 1, n); C = curve([(2,-38,611),(8,-45,609.5),(17.5,-52,604),(27,-56,596),(34,-57,589)], n); hh = np.interp(t, [0,.12,.35,.7,.9,1], [4.5,5.5,9,11.6,11.6,10.6]); hd = np.interp(t, [0,.12,.35,.7,.92,1], [3,3.4,5.8,7,5,1.8]); th = np.linspace(0, 2*np.pi, 29)[:-1]; G = []
    for i in range(n):
        s, c = np.sin(th), np.cos(th); crease = 1.1*np.cos(s*5.2)*(1-t[i])**.5*np.minimum(1, t[i]*6)
        y = C[i, 1] + np.sign(c)*np.abs(c)**.8*(hd[i]) + np.sign(c)*crease; z = C[i, 2] + s*hh[i]*.93; x_ = C[i, 0] + s*hh[i]*.36*t[i] + (2.2*s*(t[i] > .5)*(t[i]-.5)*2) - 2.5*(1-np.abs(s))*0 + (t[i]**4)*(-3.5*np.cos(2*th) + 1)*.6; G.append(np.stack([x_, y, z], 1))
    G = np.array(G); V = np.concatenate([G.reshape(-1, 3), [G[-1].mean(0) + [-1.5, 0, 0]], [G[0].mean(0)]]); k = 28; e_ = (n-1)*k
    F = grid_faces(n, k, True) + [(e_+j, e_+(j+1) % k, len(V)-2) for j in range(k)] + [((j+1) % k, j, len(V)-1) for j in range(k)]; bow.add(V*[sg, 1, 1], F, PLAIN(V), tag=1)
    # tails
    C = curve([(2.5,-39,607),(7.5,-47,594),(13.5,-55,576),(18,-61,559),(21.5,-66,543)], 24); w = np.linspace(-1, 1, 9); hw = np.interp(np.linspace(0, 1, 24), [0, .2, 1], [4.0, 6.5, 10.0]); G = []
    for i in range(24):
        T_ = norm(C[min(i+1, 23)] - C[max(i-1, 0)]); S_ = norm(np.cross(T_, (0, 1, 0))); S_ = S_ if S_[0] > 0 else -S_; G.append(C[i] + S_*(w*hw[i])[:, None] + np.array((0, -1, 0))*(1.6*np.cos(w*2.6 + i*.18))[:, None] + T_*(w*3.4*(i/23)**6)[:, None])
    G = np.array(G)*[sg, 1, 1]; G = rest_on(G, SK_BVH, 5.0, 'min', np.array((0, 0, 560))); G = sm(G, 1); V, F, UV = thick_sheet(G, 1.8, PLAIN(G), normal_hint=np.array((0, 20, 560))); bow.add(V, F, UV, tag=2 if sg > 0 else 3)
    NN = grid_normals(G, np.array((0, 20, 560))); 
u, v = np.meshgrid(np.linspace(0, 2*np.pi, 25)[:-1], np.linspace(-1, 1, 9)); q = np.sqrt(np.maximum(1 - np.abs(v)**5, .04)); e = lambda k_, p: np.sign(k_)*np.abs(k_)**p
KN = np.stack([e(np.sin(u), .7)*5.4*q + .4*np.sin(v*6), -42 + e(np.cos(u), .7)*6.2*q, 610.5 + v*8.6], -1); bow.add(np.concatenate([KN.reshape(-1, 3), [KN[0].mean(0)], [KN[-1].mean(0)]]), grid_faces(9, 24, True) + [((j+1) % 24, j, 216) for j in range(24)] + [(192+j, 192+(j+1) % 24, 217) for j in range(24)], np.full((218, 2), (.93, .955)), tag=1)
BOW = bow.obj("Char_Apron_Bow", "Char_Clothing", MAT["Apron_White"]); BOW_SRC = bow.tags
ink_group(BIB, np.concatenate([np.full(len(v), 0. if q else 1.) for v, q in zip(wb.V, wb.ink)])); add_outline(BIB, 1.2, None, "Outline_Width"); BIB.modifiers["Anime_Outline"].thickness_vertex_group = 0
for o, w_ in ((APRON, 1.25), (BOW, 1.2), (BUCKLES, .8), (BUCKTAB, .7)): add_outline(o, w_)
