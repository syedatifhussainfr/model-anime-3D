# =====================================================================
#  ARMATURE
# =====================================================================
arm_data = bpy.data.armatures.new("Char_Armature"); RIG = bpy.data.objects.new("Char_Armature", arm_data); COL["Char_Rig"].objects.link(RIG)
bpy.context.view_layer.objects.active = RIG; RIG.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
BONES = {}; BCOL = {}
for n in ("Body", "Fingers", "Face", "Hair (physics)", "Skirt (physics)", "IK Controls"): BCOL[n] = arm_data.collections.new(n)
def bone(name, h, t, parent=None, connect=False, group="Body", deform=True, roll_to=None):
    b = arm_data.edit_bones.new(name); b.head = to_m(h); b.tail = to_m(t); b.use_deform = deform
    if parent: b.parent = arm_data.edit_bones[parent]; b.use_connect = connect
    if roll_to is not None: b.align_roll(Vector((roll_to[0], -roll_to[1], roll_to[2])))
    BCOL[group].assign(b); BONES[name] = (np.array(h, float), np.array(t, float)); return b
bone("root", (0,0,0), (0,40,0), deform=False, group="IK Controls")
bone("hips", (0,-2,530), (0,2,600), "root", roll_to=(0,1,0)); bone("spine", (0,2,600), (0,4,652), "hips", True, roll_to=(0,1,0)); bone("chest", (0,4,652), (0,1,702), "spine", True, roll_to=(0,1,0))
bone("upper_chest", (0,1,702), (0,-6,752), "chest", True, roll_to=(0,1,0)); bone("neck", (0,-6,752), (0,-5,CHIN+8), "upper_chest", True, roll_to=(0,1,0)); bone("head", (0,-5,CHIN+8), (0,-5,CHIN+150), "neck", True, roll_to=(0,1,0))
KNEE, ANKLE = np.array(cfg('body.knee'), float), np.array(cfg('body.ankle'), float)
for sd, sg in (("L", 1), ("R", -1)):
    M = np.array((sg, 1, 1.)); q = lambda p: np.asarray(p, float)*M
    bone("shoulder."+sd, q((7,-5,741)), q(SHOULDER), "upper_chest", roll_to=(0,1,0)); bone("upper_arm."+sd, q(SHOULDER), q(ELBOW), "shoulder."+sd, True, roll_to=(0,1,0)); bone("forearm."+sd, q(ELBOW), q(WRIST), "upper_arm."+sd, True, roll_to=(0,1,0)); bone("hand."+sd, q(WRIST), q(hand_pt(38, 0, 0)), "forearm."+sd, True, roll_to=q(HN))
    for fn in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
        par_ = "hand."+sd
        for i in range(3): nm = f"{fn.lower()}_{i+1}.{sd}"; bone(nm, q(FJ[fn][i]), q(FJ[fn][i+1]), par_, i > 0, "Fingers", roll_to=q(HN)); par_ = nm
    bone("thigh."+sd, q((33,-1,512)), q(KNEE), "hips", roll_to=(0,1,0)); bone("shin."+sd, q(KNEE), q(ANKLE), "thigh."+sd, True, roll_to=(0,1,0)); bone("foot."+sd, q(ANKLE), q((27.5,38,18)), "shin."+sd, True, roll_to=(0,0,1)); bone("toe."+sd, q((27.5,38,18)), q((28.5,76,16)), "foot."+sd, True, roll_to=(0,0,1))
    bone("eye."+sd, q((ECX - 1,22,CHIN+ECZ)), q((ECX + 3,52,CHIN+ECZ)), "head", group="Face", roll_to=(0,0,1))
    bone("ik_foot."+sd, q(ANKLE), q(ANKLE + [0,-45,0]), "root", group="IK Controls", deform=False); bone("ik_knee."+sd, q(KNEE + [0,120,0]), q(KNEE + [0,150,0]), "root", group="IK Controls", deform=False)
    bone("ik_hand."+sd, q(WRIST), q(WRIST + [0,-40,0]), "root", group="IK Controls", deform=False); bone("ik_elbow."+sd, q(ELBOW + [0,-120,0]), q(ELBOW + [0,-150,0]), "root", group="IK Controls", deform=False)
# --- physics chains : skirt ---
N_SK = 16 if part('skirt') else 0; SKJ = cfg('skirt.bone_heights')
for i in range(N_SK):
    a = 2*np.pi*i/N_SK; par_ = "hips"
    for s in range(4): nm = f"skirt_{i:02d}_{s+1}"; bone(nm, skirt_pt(a, SKJ[s], 2, .3), skirt_pt(a, SKJ[s+1], 2, .3), par_, s > 0, "Skirt (physics)", roll_to=(math.sin(a), math.cos(a), 0)); par_ = nm
for sd, sg in (("L", 1), ("R", -1)) if part('apron') else ():
    T_ = [np.array(p)*[sg,1,1] for p in ((3,-39,606),(12,-53,580),(21,-65,545))]; bone("bow_1."+sd, T_[0], T_[1], "skirt_08_1", group="Skirt (physics)", roll_to=(0,-1,0)); bone("bow_2."+sd, T_[1], T_[2], "bow_1."+sd, True, "Skirt (physics)", roll_to=(0,-1,0))
# --- physics chains : hair ---
HAIR_AZ = np.radians([52, 76, 100, 126, 153, 180, 207, 234, 260, 284, 308]); HJ = cfg('hair.bone_heights')
for i, a in enumerate(HAIR_AZ):
    par_ = "head"
    for s in range(3): nm = f"hair_{i:02d}_{s+1}"; bone(nm, hair_env(a, hair_z2v(HJ[s]), .95), hair_env(a, hair_z2v(HJ[s+1]), .95), par_, s > 0, "Hair (physics)", roll_to=(math.sin(a), math.cos(a), 0)); par_ = nm
BANG_X = cfg('hair.front_bone_x'); BJ = {abs(x): h for x, h in zip(BANG_X, cfg('hair.front_bone_heights'))}
def bang_joint(x, z): return np.array((x*(1 if z > 60 else .9), float(face_f(x*.95, z)) + (5 if abs(x) > 30 else 8), z + CHIN))
for i, x in enumerate(BANG_X):
    par_ = "head"; J = BJ[abs(x)]
    for s in range(2): nm = f"bang_{i:02d}_{s+1}"; bone(nm, bang_joint(x, J[s]), bang_joint(x, J[s+1]), par_, s > 0, "Hair (physics)", roll_to=(0,1,0)); par_ = nm
bpy.ops.object.mode_set(mode='OBJECT')
arm_data.display_type = 'STICK'; RIG.show_in_front = True

# =====================================================================
#  SKINNING  (analytic, layered garments share identical weights)
# =====================================================================
def add_w(W, name, w): W[name] = W.get(name, 0) + w
def chain_w(z, joints, names, hw):
    """weights along a descending or ascending chain with smooth blends at the joints"""
    out = {}; rem = np.ones_like(z)
    for j, nm, h in zip(joints, names[:-1], hw if hasattr(hw, '__len__') else [hw]*len(joints)):
        up = smooth(j - h, j + h, z); add_w(out, nm, rem*(1 - up)); rem = rem*up
    add_w(out, names[-1], rem); return out
def torso_w(P, arm_l=0, arm_r=0):
    z, x = P[:, 2], P[:, 0]; W = chain_w(z, [601, 653, 702, 759], ["hips", "spine", "chest", "upper_chest", "neck"], [20, 20, 18, 9])
    for sd, sg in (("L", 1), ("R", -1)):
        s = smooth(10, 52, sg*x)*smooth(702, 740, z)*.7*smooth(768, 757, z); m = W["upper_chest"]*s; W["shoulder."+sd] = m; W["upper_chest"] = W["upper_chest"] - m
    for sd, a in (("L", arm_l), ("R", arm_r)):
        if np.any(a):
            for k in list(W): W[k] = W[k]*(1 - a)
            add_w(W, "upper_arm."+sd, a)
    return W
def leg_w(z, side):       # z = path parameter (negative on the foot)
    return chain_w(z, [-86.5, ANKLE[2] + 6, KNEE[2], 505], ["toe."+side, "foot."+side, "shin."+side, "thigh."+side, "hips"], [3.5, 16, 24, 24])
def shell_weights(P, part, par, sh_f):
    n = len(P); W = {}
    def put(m, D):
        for k, v in D.items():
            if k not in W: W[k] = np.zeros(n)
            W[k][m] += v
    # topological falloff around the armholes
    nb = [set() for _ in range(n)]
    for f in sh_f:
        for a, b in zip(f, list(f[1:]) + [f[0]]): nb[a].add(b); nb[b].add(a)
    A = {}
    for sd, sg in (("L", 1), ("R", -1)):
        w = np.zeros(n); ring = {r*NS + c for r, c in armhole_loop(sg)}; seen = set(ring)
        for lv in (.42, .20, .08, .02):
            for i in ring:
                if part[i] == 'torso': w[i] = lv*(1 if P[i, 2] > 690 else .75)
            ring = {q for i in ring for q in nb[i] if q not in seen and part[q] == 'torso'}; seen |= ring
        A[sd] = w
    m = part == 'torso'; T = torso_w(P[m], A["L"][m], A["R"][m]); low = P[m][:, 2]
    hipz = np.clip(1 - smooth(500, 575, low), 0, 1)*.85          # buttocks / hip crease follow the thighs a little
    x = P[m][:, 0]; h = T["hips"]*hipz; T["hips"] = T["hips"] - h; T["thigh.L"] = h*smooth(-12, 12, x); T["thigh.R"] = h*smooth(12, -12, x); put(m, T)
    for sd in "LR":
        m = part == 'arm'+sd; t = par[m]; a = np.interp(t, [0, .10, .22, .35, .5], [.5, .60, .80, .93, 1]); base = torso_w(P[m]); D = {k: v*(1-a) for k, v in base.items()}
        e = smooth(.87, 1.13, t); h = smooth(1.88, 2.03, t); add_w(D, "upper_arm."+sd, a*(1-e)); add_w(D, "forearm."+sd, a*e*(1-h)); add_w(D, "hand."+sd, a*e*h); put(m, D)
        m = part == 'hand'+sd; q = par[m]; D = {"hand."+sd: np.where(q < 100, 1., 0.)}
        for fi, fn in enumerate(("index", "middle", "ring", "pinky")):
            s = (q >= 100 + fi*10 - .01) & (q < 110 + fi*10 - .05); t = (q - 100 - fi*10)/9.9; b0 = smooth(-.02, .24, t); b1 = smooth(.39, .53, t); b2 = smooth(.71, .83, t)
            D["hand."+sd] = D["hand."+sd] + s*(1-b0); D[f"{fn}_1.{sd}"] = s*b0*(1-b1); D[f"{fn}_2.{sd}"] = s*b1*(1-b2); D[f"{fn}_3.{sd}"] = s*b2
        s = q >= 140 - .01; t = (q - 140)/3.3; b0 = smooth(-.1, .7, t); b1 = smooth(.85, 1.2, t); b2 = smooth(1.75, 2.15, t); D["hand."+sd] = D["hand."+sd] + s*(1-b0); D["thumb_1."+sd] = s*b0*(1-b1); D["thumb_2."+sd] = s*b1*(1-b2); D["thumb_3."+sd] = s*b2; put(m, D)
        m = part == 'leg'+sd; put(m, leg_w(par[m], sd))
    return W
def assign(ob, W, mod=True):
    n = len(ob.data.vertices); names = list(W); A = np.stack([np.broadcast_to(np.asarray(W[k], float), n) for k in names], 1); A = np.where(A < .004, 0, A)
    if A.shape[1] > 4:                                          # max 4 influences, engine friendly
        th = np.sort(A, 1)[:, -4][:, None]; A = np.where(A < th, 0, A)
    A /= A.sum(1, keepdims=True) + 1e-12
    for j, k in enumerate(names):
        idx = np.nonzero(A[:, j] > 0)[0]
        if not len(idx): continue
        g = ob.vertex_groups.get(k) or ob.vertex_groups.new(name=k); qv = np.round(A[idx, j], 3)
        for v in np.unique(qv): g.add(idx[qv == v].tolist(), float(v), 'REPLACE')
    ob.parent = RIG
    if mod:
        m = ob.modifiers.new("Armature", 'ARMATURE'); m.object = RIG; ob.modifiers.move(len(ob.modifiers)-1, 0)
    WEIGHTS[ob.name] = (names, A)
WEIGHTS = {}
def bvert_W(names, A): return {k: A[:, j] for j, k in enumerate(names)}
def transfer(P, srcs, k=4, mask=None):
    """inverse-distance weight transfer from already skinned objects"""
    pts = [co_px(o) for o in srcs]
    if mask is not None: pts[0] = np.where(mask[:, None], pts[0], 1e5)
    tot = sum(map(len, pts)); kd = KDTree(tot); names = sorted({n for o in srcs for n in WEIGHTS[o.name][0]}); ix = {n: i for i, n in enumerate(names)}; A = np.zeros((tot, len(names))); o0 = 0
    for o, p in zip(srcs, pts):
        for i, q in enumerate(p): kd.insert(Vector(q), o0 + i)
        nn, a = WEIGHTS[o.name]; A[o0:o0+len(p), [ix[n] for n in nn]] = a; o0 += len(p)
    kd.balance(); out = np.zeros((len(P), len(names)))
    for i, p in enumerate(P):
        r = kd.find_n(Vector(p), k); w = np.array([1/(d + .3)**2 for _, _, d in r]); out[i] = (A[[j for _, j, _ in r]]*w[:, None]).sum(0)/w.sum()
    return bvert_W(names, out)

assign(BODY, shell_weights(co_px(BODY), BODY_PART, BODY_PAR, bsh.F))
W = shell_weights(co_px(SHIRT), SHIRT_PART, SHIRT_PAR, ssh.F); assign(SHIRT, W)
if part('socks'):
    W = {}
    for t_, sd in ((0, "L"), (1, "R")):
        for k, v in leg_w(SOCK_PAR, sd).items(): W[k] = W.get(k, 0) + v*(SOCK_SIDE == t_)
    assign(SOCKS, W)
for o in SHELLS: assign(o, bvert_W(WEIGHTS["Char_Body"][0], WEIGHTS["Char_Body"][1][SHELLS[o]]))
P = co_px(SHOES); W = {}
for sg, sd in ((1, "L"), (-1, "R")): t = smooth(28, 50, P[:, 1]); s = SHOE_SIDE == sg; W["foot."+sd] = s*(1-t); W["toe."+sd] = s*t
assign(SHOES, W)
assign(NAILS, transfer(co_px(NAILS), [BODY], 3))
P = co_px(HEAD); r = P[:, 2] - CHIN; nk = smooth(-1, -15, r) * (1 - smooth(26, 34, P[:, 1])*smooth(-8, 0, r)); up = smooth(-28, -46, r)*.7
assign(HEAD, {"head": 1 - nk, "neck": nk*(1-up), "upper_chest": nk*up})
for o in (LASH, LASHL, CREASE, BROWS, MOUTHL, TEETH, EARS, *HEADWEAR): assign(o, {"head": 1.})
for sd in "LR": assign(EYES[sd], {"eye."+sd: 1.}); assign(EYES["H"+sd], {"eye."+sd: 1.})
P = co_px(COLLAR); w = .5*smooth(748, 776, P[:, 2]); T = torso_w(P*[1, 1, 0] + [0, 0, 740]); T = {k: v*(1-w) for k, v in T.items()}; add_w(T, "neck", w); assign(COLLAR, T)
P = co_px(TRIM); T = transfer(P, [SHIRT], 4, SHIRT_PART == 'torso'); T = {k: v*(TRIM_SRC == 0) for k, v in T.items()}; add_w(T, "forearm.L", (TRIM_SRC == 1)*1.); add_w(T, "forearm.R", (TRIM_SRC == -1)*1.); assign(TRIM, T)
P = co_px(BUTTONS); T = {"upper_chest": (BUTTON_SRC == 0)*1., "forearm.L": (BUTTON_SRC == 1)*1., "forearm.R": (BUTTON_SRC == -1)*1.}; assign(BUTTONS, T)
if part('apron'):
    def bib_w(P):
        T = transfer(P, [SHIRT], 6, SHIRT_PART == 'torso'); b = smooth(632, 620, P[:, 2]); C_ = chain_w(P[:, 2], [601], ["hips", "spine"], 20); T = {k: v*(1-b) for k, v in T.items()}
        for k, v in C_.items(): add_w(T, k, v*b)
        return T
    assign(BIB, bib_w(co_px(BIB))); BUCKTAB.data.update(); assign(BUCKLES, transfer(co_px(BUCKLES), [BIB], 12)); assign(BUCKTAB, transfer(co_px(BUCKTAB), [BIB], 12))
if BELT: assign(BELT, chain_w(co_px(BELT)[:, 2], [601], ["hips", "spine"], 20))
def skirt_w(P):
    a = np.arctan2(P[:, 0]/116., (P[:, 1] - 2)/93.) % (2*np.pi); u = a/(2*np.pi)*N_SK; i0 = np.floor(u).astype(int) % N_SK; fr = u - np.floor(u); W = {}; z = P[:, 2]
    S = chain_w(z, [SKJ[3], SKJ[2], SKJ[1], SKJ[0] - 10], ["4", "3", "2", "1", "hips"], [22, 22, 22, 13])
    for i in range(N_SK):
        c = (i0 == i)*(1-fr) + ((i0+1) % N_SK == i)*fr
        for s in "1234": W[f"skirt_{i:02d}_{s}"] = c*S[s]
    W["hips"] = S["hips"]; return W
if part('skirt'): assign(SKIRT, skirt_w(co_px(SKIRT)))
if part('apron'):
    assign(APRON, skirt_w(co_px(APRON))); P = co_px(BOW); W = {"hips": (BOW_SRC == 1)*1.}
    for sd, tg in (("L", 2), ("R", 3)): t = smooth(604, 592, P[:, 2]); s = smooth(586, 566, P[:, 2]); m = BOW_SRC == tg; W["hips"] = W["hips"] + m*(1-t); W["bow_1."+sd] = m*t*(1-s); W["bow_2."+sd] = m*t*s
    assign(BOW, W)
assign(STITCHES, transfer(co_px(STITCHES), [COLLAR, TRIM] + ([SKIRT] if part('skirt') else []) + ([APRON, BIB] if part('apron') else []), 2))
def hair_w(P, prefix_only=None):
    a = np.arctan2(P[:, 0], P[:, 1] + 12) % (2*np.pi); r = P[:, 2] - CHIN; S = chain_w(r, [HJ[2], HJ[1], HJ[0] - 4], ["3", "2", "1", "head"], [15, 15, 16]); W = {"head": S["head"].copy()}; n = len(HAIR_AZ); u = np.interp(a, HAIR_AZ, np.arange(n)); i0 = np.minimum(np.floor(u).astype(int), n-2); fr = u - i0
    for i in range(n):
        c = (i0 == i)*(1-fr) + (i0+1 == i)*fr
        for s in "123": W[f"hair_{i:02d}_{s}"] = c*S[s]
    return W
def bang_w(P):
    u = np.interp(P[:, 0], BANG_X, np.arange(5)); i0 = np.minimum(np.floor(u).astype(int), 3); fr = u - i0; r = P[:, 2] - CHIN; W = {"head": 0*r}
    for i, x in enumerate(BANG_X):
        J = BJ[abs(x)]; S = chain_w(r, [J[1], J[0] - 4], ["2", "1", "head"], [11, 13]); c = (i0 == i)*(1-fr) + (i0+1 == i)*fr; W["head"] = W["head"] + c*S["head"]; W[f"bang_{i:02d}_1"] = c*S["1"]; W[f"bang_{i:02d}_2"] = c*S["2"]
    return W
for o in (HAIR_BK, HAIR_SD, HAIR_IN): assign(o, hair_w(co_px(o)))
assign(HAIR_BG, bang_w(co_px(HAIR_BG)))

# =====================================================================
#  FACIAL SHAPE KEYS  (driven from custom properties on the armature)
# =====================================================================
def reproject(P, Q):
    """keep each point's height above the skin while it slides over the face (front surface only)"""
    m = np.abs(P - Q).max(1) > 1e-4; Q = Q.copy(); f0 = face_f(P[m, 0], P[m, 2] - CHIN); df = face_f(Q[m, 0], Q[m, 2] - CHIN) - f0
    Q[m, 1] += np.clip(df, -5, 5) * (np.abs(P[m, 1] - f0) < 6) * smooth(3, 9, P[m, 2] - CHIN); return Q
def k_blink(sg):
    def fn(P, kind, lip):
        Q = P.copy()
        if kind in ('brow', 'mouth', 'teeth'): return Q
        x, z = P[:, 0]*sg, P[:, 2] - CHIN; m = (x > 4) & (x < EYE_OUT + 11.4) & (P[:, 1] > 5) & (z > ECZ - 29*EW) & (z < BROW_Z - 1.7); xc = np.clip(x, EYE_IN, EYE_OUT); zu, zl = eye_up(xc), eye_lo(xc)
        zc = ECZ + ESZ*(-8.4 + 5.2*((xc - ECX)/(12.6*ESX))**2); fade = smooth(9, 0, np.abs(x - xc)); upper = z > (zu + zl)/2        # both lids meet on a soft downward arc
        if kind == 'lash': o_ = z - zu; dz = zc + np.where(o_ > 0, 5.5*np.tanh(o_/5.5), 2.2*np.tanh(o_/5.5)) - z     # keep a thin, tidy lash line when closed
        elif kind == 'lashlow': dz = zc - zl - .4
        elif kind == 'crease': dz = (zc - zu)*.30
        else: dz = np.where(upper, (zc - zu)*(1 - np.clip((z - zu)/(BROW_Z - 2.2 - zu), 0, 1))**2, (zc - zl)*(1 - np.clip((zl - z)/15, 0, 1))**2)*fade
        Q[:, 2] += np.where(m, dz, 0); R = reproject(P, Q)
        if kind == 'head': R[:, 1] += np.where(m & upper, 1.1*np.clip(-dz/14, 0, 1), 0)
        elif kind == 'lash': R[:, 1] += np.where(m, .8, 0)
        elif kind == 'crease': R[:, 1] += np.where(m, .9, 0)
        return R
    return fn
def k_smile(P, kind, lip):
    Q = P.copy(); x, z = P[:, 0], P[:, 2] - CHIN
    if kind in ('head', 'mouth', 'teeth'):
        m = (P[:, 1] > 15); g = np.exp(-((z - MOUTH_Z - 1.8)/8.5)**2)*np.exp(-(np.abs(x)/15)**4)*m; e = np.clip(np.abs(x)/8.0, 0, 1.4); Q[:, 0] += x*.16*g; Q[:, 2] += (3.0*e**1.8 - .7)*g; ck = 1.6*np.exp(-((z - NOSE_Z + 2)/8)**2 - ((np.abs(x) - 24)/9)**2)*m*(kind == 'head'); Q[:, 2] += ck
    if kind in ('head', 'lashlow'):
        xc = np.clip(np.abs(x), EYE_IN, EYE_OUT); low = (z < (eye_up(xc) + eye_lo(xc))/2) & (z > ECZ - 23*ESZ) & (P[:, 1] > 5); Q[:, 2] += low*1.5*np.exp(-((np.abs(x) - ECX + 2)/10)**2)*smooth(ECZ - 23*ESZ, ECZ - 11*ESZ, z)
    if kind == 'brow': Q[:, 2] += 1.2
    return reproject(P, Q)
def k_open(wide, amount):
    def fn(P, kind, lip):
        Q = P.copy(); x, z = P[:, 0], P[:, 2] - CHIN; m = (P[:, 1] > 12)*1.
        if kind not in ('head', 'mouth', 'teeth'): return Q
        near = np.exp(-((z - MOUTH_Z)/9)**2)*np.exp(-(np.abs(x)/13)**4)*m; Q[:, 0] += x*(wide - 1)*near; sh = np.maximum(1 - (np.abs(x)/8.7)**2, 0)**.55
        lower = lip < 0; jaw = np.exp(-(np.abs(x)/24)**4)*smooth(26, 8, z)*smooth(-14, -2, z)*smooth(12, 40, P[:, 1])
        if kind == 'teeth': Q[:, 2] += np.where(z < MOUTH_Z + .4, -amount*.75, .6); return Q
        if kind == 'mouth': Q[:, 2] += 1.1*sh; return Q
        Q[:, 2] += np.where(lower, -amount*sh*np.exp(-((z - MOUTH_Z)/8)**2)*m - .35*amount*jaw*(1 - .0*sh), 1.1*sh*np.exp(-((z - MOUTH_Z)/5)**2)*m); return Q
    return fn
def k_brow(dz, inner=0.):
    def fn(P, kind, lip):
        Q = P.copy()
        if kind == 'brow': Q[:, 2] += dz + inner*np.clip(1 - np.abs(P[:, 0])/30, 0, 1)
        elif kind == 'crease': Q[:, 2] += dz*.2
        return reproject(P, Q)
    return fn
def k_look(dx, dz):
    def fn(P, kind, lip):
        Q = P.copy(); x, z = P[:, 0], P[:, 2] - CHIN; s = np.sign(x); cx = 25.4*s; m = np.exp(-(np.hypot((np.abs(x) - ECX + 1)/(14*ESX), (z - ECZ)/(13*ESZ)))**6)*(P[:, 1] > 14); Q[:, 0] += dx*m; Q[:, 2] += dz*m
        f0, f1 = eye_surface(P[:, 0], z), eye_surface(Q[:, 0], Q[:, 2] - CHIN); Q[:, 1] += np.where(m > 1e-3, f1 - f0 - .25*np.abs(dx)/4.2*m, 0); return Q
    return fn
FACE = {HEAD: 'head', LASH: 'lash', LASHL: 'lashlow', CREASE: 'crease', BROWS: 'brow', MOUTHL: 'mouth', TEETH: 'teeth'}
KEYS = {"Blink_L": k_blink(1), "Blink_R": k_blink(-1), "Smile": k_smile, "Mouth_A": k_open(1.0, 8.5), "Mouth_O": k_open(.68, 6.5), "Brow_Up": k_brow(3.2), "Brow_Worried": k_brow(-.6, 3.6)}
LOOK = {"Look_Left": k_look(4.2, 0), "Look_Right": k_look(-4.2, 0), "Look_Up": k_look(0, 2.6), "Look_Down": k_look(0, -2.8)}
RIG["Physics"] = 1.0; RIG.id_properties_ui("Physics").update(min=0., max=1., description="1 = hair / skirt bones follow the cloth simulation, 0 = manual posing")
for k in list(KEYS) + list(LOOK): RIG[k] = 0.0; RIG.id_properties_ui(k).update(min=0., max=1.)
def add_driver(owner, path, prop, expr=None):
    d = owner.driver_add(path).driver; d.type = 'SCRIPTED' if expr else 'AVERAGE'; v = d.variables.new(); v.name = "v"; v.targets[0].id = RIG; v.targets[0].data_path = f'["{prop}"]'
    if expr: d.expression = expr
def make_keys(ob, kind, table_):
    P = co_px(ob); lip = np.zeros(len(P), int); a = ob.data.attributes.get("lip_side")
    if a: a.data.foreach_get("value", lip.view(np.int64) if False else (tmp := np.zeros(len(P), np.int32))); lip = tmp
    else: lip = np.where(P[:, 2] - CHIN < MOUTH_Z, -1, 1)
    ob.shape_key_add(name="Basis")
    for k, fn in table_.items():
        Q = fn(P, kind, lip)
        if np.abs(Q - P).max() < 1e-3: continue
        sk = ob.shape_key_add(name=k); sk.data.foreach_set("co", to_m(Q).astype(np.float32).ravel()); sk.slider_max = 1; add_driver(sk, "value", k)
    ob.data.shape_keys.name = ob.name + "_Keys"
for o, kind in FACE.items(): make_keys(o, kind, KEYS)
for sd in "LR": make_keys(EYES[sd], 'eye', LOOK); make_keys(EYES["H"+sd], 'eye', {k: k_look(*[c*.8 for c in v]) for k, v in (("Look_Left", (4.2, 0)), ("Look_Right", (-4.2, 0)), ("Look_Up", (0, 2.6)), ("Look_Down", (0, -2.8)))})

# ---------- IK (switchable, off by default) -------------------------------
PB = RIG.pose.bones
for b in PB: b.rotation_mode = 'QUATERNION'
RIG["Leg_IK"] = 0.0; RIG["Arm_IK"] = 0.0
for k in ("Leg_IK", "Arm_IK"): RIG.id_properties_ui(k).update(min=0., max=1.)
for sd in "LR":
    for bn, tg, pole, prop, ang in (("shin."+sd, "ik_foot."+sd, "ik_knee."+sd, "Leg_IK", 90), ("forearm."+sd, "ik_hand."+sd, "ik_elbow."+sd, "Arm_IK", 90)):
        c = PB[bn].constraints.new('IK'); c.name = "IK"; c.target = RIG; c.subtarget = tg; c.pole_target = RIG; c.pole_subtarget = pole; c.pole_angle = math.radians(ang); c.chain_count = 2; add_driver(c, "influence", prop)
# planted feet follow the ground controls exactly, otherwise the heels lift when the knees bend
for sd in "LR":
    c = PB["foot."+sd].constraints.new('COPY_ROTATION'); c.name = "Planted foot"; c.target = RIG; c.subtarget = "ik_foot."+sd; c.target_space = 'LOCAL_OWNER_ORIENT'; c.owner_space = 'LOCAL_WITH_PARENT'; add_driver(c, "influence", "Leg_IK")
