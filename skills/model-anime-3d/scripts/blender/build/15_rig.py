# =====================================================================
#  ARMATURE
# =====================================================================
arm_data = bpy.data.armatures.new("Char_Armature"); RIG = bpy.data.objects.new("Char_Armature", arm_data); COL["Char_Rig"].objects.link(RIG)
bpy.context.view_layer.objects.active = RIG; RIG.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
BONES = {}; BCOL = {}; HSC = cfg('head.scale')
def head_place(P):
    """the head is built, skinned and given its expressions in standard size and brought to the size of the drawing at the end (about the chin)"""
    c = np.array((0, 0, CHIN)); return c + (np.asarray(P, float) - c)*HSC
for n in ("Body", "Fingers", "Face", "Hair (physics)", "Skirt (physics)", "Clothes (physics)", "IK Controls"): BCOL[n] = arm_data.collections.new(n)
def bone(name, h, t, parent=None, connect=False, group="Body", deform=True, roll_to=None):
    if name == "head" or group == "Face" or group.startswith("Hair"): h, t = head_place(h), head_place(t)
    elif name == "neck": t = head_place(t)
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
    bone("thigh."+sd, q((33,-1,512)), q(KNEE), "hips", roll_to=(0,1,0)); bone("shin."+sd, q(KNEE), q(ANKLE), "thigh."+sd, True, roll_to=(0,1,0)); bone("foot."+sd, q(ANKLE), q(foot_place((27.5,38,18))), "shin."+sd, True, roll_to=(0,0,1)); bone("toe."+sd, q(foot_place((27.5,38,18))), q(foot_place((28.5,76,16))), "foot."+sd, True, roll_to=(0,0,1))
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
# --- physics chains : hoodie hem, drawstrings, wide trouser legs ---
def ring_rows(R):
    """rows from top to bottom, without the part that is turned in at the hem"""
    n = 1 + next((i for i in range(1, len(R)) if R[i][0] >= R[i-1][0]), len(R)) - 1; return np.array(R[:n], float)[::-1]
def hem_pt(a, z):
    r = ring_rows([list(q) for q in HR]); v = [np.interp(z, r[:, 0], r[:, j]) for j in (3, 4, 6)]; return np.array((v[0]*math.sin(a), (v[1] if math.cos(a) > 0 else -v[2])*math.cos(a), z))
def cuff_pt(sg, a, z):
    r = ring_rows([q[:5] for q in LR]); xi, xo, ff, fb = [np.interp(z, r[:, 0], r[:, j]) for j in (1, 2, 3, 4)]; return np.array((((xi + xo)/2 + (xo - xi)/2*math.sin(a))*sg, (ff + fb)/2 + (ff - fb)/2*math.cos(a), z))
CLOTHSIM = cfg('physics.clothes'); N_HEM = 10 if part('hoodie') and CLOTHSIM else 0; N_CUFF = 6 if part('trousers') and CLOTHSIM else 0; HEMJ = CUFFJ = CORDJ = None
if N_HEM:
    z0 = ring_rows([list(q) for q in HR])[0, 0]; HEMJ = [z0 + 74, z0 + 38, z0 + 2]
    for i in range(N_HEM):
        a = 2*np.pi*i/N_HEM; par_ = "hips"
        for s in (0, 1): nm = f"hem_{i:02d}_{s+1}"; bone(nm, hem_pt(a, HEMJ[s]), hem_pt(a, HEMJ[s+1]), par_, s > 0, "Clothes (physics)", roll_to=(math.sin(a), math.cos(a), 0)); par_ = nm
    if cfg('hoodie.strings'):
        q_ = np.array(cfg('hoodie.strings'), float); zt, zb = q_[0, 1] - 14, q_[-1, 1]; CORDJ = [zt, (zt + zb)/2, zb]; _bp2 = co_px(BUTTONS)
        def cord_pt(sg, z): m = _bp2[(_bp2[:, 0]*sg > 0) & (np.abs(_bp2[:, 2] - z) < 6)]; return m.mean(0)*[1, 1, 0] + [0, 0, z]
        for sd, sg in (("L", 1), ("R", -1)): bone("cord_1."+sd, cord_pt(sg, CORDJ[0]), cord_pt(sg, CORDJ[1]), "upper_chest", group="Clothes (physics)", roll_to=(0,1,0)); bone("cord_2."+sd, cord_pt(sg, CORDJ[1]), cord_pt(sg, CORDJ[2]), "cord_1."+sd, True, "Clothes (physics)", roll_to=(0,1,0))
if N_CUFF:
    z0 = ring_rows([q[:5] for q in LR])[0, 0]; CUFFJ = [KNEE[2] - 60, (KNEE[2] - 60 + z0)/2, z0 + 2]
    for sd, sg in (("L", 1), ("R", -1)):
        for i in range(N_CUFF):
            a = 2*np.pi*i/N_CUFF; par_ = "shin."+sd
            for s in (0, 1): nm = f"cuff_{i:02d}_{s+1}.{sd}"; bone(nm, cuff_pt(sg, a, CUFFJ[s]), cuff_pt(sg, a, CUFFJ[s+1]), par_, s > 0, "Clothes (physics)", roll_to=(math.sin(a)*sg, math.cos(a), 0)); par_ = nm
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
part_on = part          # inside the function 'part' means the body part of every point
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
    hipz = np.clip(1 - smooth(500, 575, low), 0, 1)*(.3 if part_on('trousers') else .85)          # buttocks / hip crease follow the thighs a little
    x = P[m][:, 0]; h = T["hips"]*hipz; T["hips"] = T["hips"] - h; T["thigh.L"] = h*smooth(-12, 12, x); T["thigh.R"] = h*smooth(12, -12, x); put(m, T)
    for sd in "LR":
        # wide hoodie sleeves need a longer bend, otherwise they turn into a ball
        m = part == 'arm'+sd; t = par[m]; a = np.interp(t, [0, .12, .28, .46, .66], [.44, .54, .70, .87, 1]) if part_on('hoodie') else np.interp(t, [0, .10, .22, .35, .5], [.5, .60, .80, .93, 1]); base = torso_w(P[m]); D = {k: v*(1-a) for k, v in base.items()}
        w_ = lerp(.18, .55, smooth(-34, 12, P[m][:, 1])); e = smooth(1 - w_, 1 + w_, t) if part_on('hoodie') else smooth(.87, 1.13, t); h = smooth(1.88, 2.03, t); add_w(D, "upper_arm."+sd, a*(1-e)); add_w(D, "forearm."+sd, a*e*(1-h)); add_w(D, "hand."+sd, a*e*h); put(m, D)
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
def hip_w(P):
    """how much a point of the trousers follows the thigh: a crease at the hip joint, the crotch stays with the hips"""
    f = smooth(-15, 20, P[:, 1]); return lerp(smooth(562, 440, P[:, 2]), smooth(541, 480, P[:, 2]), f)*(1 - .5*smooth(380, 440, P[:, 2])*smooth(34, 6, np.abs(P[:, 0])))
def knee_w(P, sd):
    """in front the cloth breaks over the kneecap, behind it folds softly"""
    h = lerp(44., 26., smooth(-25, 15, P[:, 1])); k = smooth(KNEE[2] - h, KNEE[2] + h, P[:, 2]); return {"shin."+sd: 1 - k, "thigh."+sd: k}
def trouser_weights(P):
    W = {}
    def put(m, D):
        for k, v in D.items(): W.setdefault(k, np.zeros(len(P)))[m] += v
    m = TR_PART == 'torso'; Q = P[m]; h = hip_w(Q); s = smooth(-14, 14, Q[:, 0]); put(m, {"hips": 1 - h, "thigh.L": h*s, "thigh.R": h*(1 - s)})
    for sd in "LR":
        m = TR_PART == 'leg' + sd; D = knee_w(P[m], sd); t = 1 - hip_w(P[m]); D["hips"] = D["thigh."+sd]*t; D["thigh."+sd] = D["thigh."+sd]*(1 - t); put(m, D)
    return W
def ring_w(W, m, u, z, J, name, n, amount=1.):
    """hands the part below J[0] over to a ring of n physics chains; u = position round the ring in chains"""
    S = chain_w(z, [J[1], J[0] - 10], ["2", "1", "rest"], [12, 14]); i0 = np.floor(u).astype(int) % n; fr = u - np.floor(u); k = 1 - S["rest"]
    for key in W: W[key] = np.asarray(W[key], float).copy(); W[key][m] *= 1 - k*amount
    for i in range(n):
        c = ((i0 == i)*(1 - fr) + ((i0 + 1) % n == i)*fr)*amount
        for s in "12": W.setdefault(name(i, s), np.zeros(len(m)))[m] += c*S[s]
    return W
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

W = shell_weights(co_px(BODY), BODY_PART, BODY_PAR, bsh.F)
if part('trousers'):                          # hips and legs move exactly like the cloth over them, so they never come through
    bp_ = co_px(BODY); leg_ = np.char.startswith(BODY_PART, 'leg'); on_ = np.where(leg_, smooth(ANKLE[2] + 40, ANKLE[2] + 90, BODY_PAR), np.where(BODY_PART == 'torso', smooth(575, 545, bp_[:, 2]), 0.)); h_ = hip_w(bp_); s_ = smooth(-14, 14, bp_[:, 0]); s_ = np.where(leg_, bp_[:, 0] > 0, s_); new_ = {"hips": 1 - h_}
    for sd, w_ in (("L", s_), ("R", 1 - s_)): k_ = knee_w(bp_, sd); new_["thigh."+sd] = h_*w_*k_["thigh."+sd]; new_["shin."+sd] = h_*w_*k_["shin."+sd]
    for k in set(W) | set(new_): W[k] = W.get(k, np.zeros(len(bp_)))*(1 - on_) + new_.get(k, 0)*on_
assign(BODY, W)
if part('trousers') and part('hoodie'):       # skin that is always covered is switched off, like in games: nothing can come through in any pose
    bp_ = co_px(BODY); cov_ = ((BODY_PART == 'torso') & (bp_[:, 2] < 712)) | (np.char.startswith(BODY_PART, 'arm') & (BODY_PAR > .25) & (BODY_PAR < 1.6)) | (np.char.startswith(BODY_PART, 'leg') & (BODY_PAR > ANKLE[2] + 75))
    g_ = BODY.vertex_groups.new(name="Covered_Skin"); g_.add(np.nonzero(cov_)[0].tolist(), 1., 'REPLACE'); mk_ = BODY.modifiers.new("Hide_Covered_Skin", 'MASK'); mk_.vertex_group = "Covered_Skin"; mk_.invert_vertex_group = True; BODY.modifiers.move(len(BODY.modifiers) - 1, 1)
W = shell_weights(co_px(SHIRT), SHIRT_PART, SHIRT_PAR, ssh.F)
if N_HEM: P = co_px(SHIRT); m = SHIRT_PART == 'torso'; W = ring_w(W, m, (np.arctan2(P[m][:, 0]/70, (P[m][:, 1] - 5)/47) % (2*np.pi))/(2*np.pi)*N_HEM, P[m][:, 2], HEMJ, lambda i, s: f"hem_{i:02d}_{s}", N_HEM)
assign(SHIRT, W)
if part('socks'):
    W = {}
    for t_, sd in ((0, "L"), (1, "R")):
        for k, v in leg_w(SOCK_PAR, sd).items(): W[k] = W.get(k, 0) + v*(SOCK_SIDE == t_)
    assign(SOCKS, W)
for o in SHELLS: assign(o, bvert_W(WEIGHTS["Char_Body"][0], WEIGHTS["Char_Body"][1][SHELLS[o]]))
P = co_px(SHOES); W = {}
for sg, sd in ((1, "L"), (-1, "R")): t = smooth(28, 50, foot_forward(P)); s = SHOE_SIDE == sg; W["foot."+sd] = s*(1-t); W["toe."+sd] = s*t
assign(SHOES, W)
assign(NAILS, transfer(co_px(NAILS), [BODY], 3))
P = co_px(HEAD); r = P[:, 2] - CHIN; nk = smooth(-1, -15, r) * (1 - smooth(26, 34, P[:, 1])*smooth(-8, 0, r)); up = smooth(-28, -46, r)*.7
assign(HEAD, {"head": 1 - nk, "neck": nk*(1-up), "upper_chest": nk*up})
for o in (LASH, LASHL, CREASE, BROWS, MOUTHL, TEETH, EARS, *([JAWL] if JAWL else []), *HEADWEAR): assign(o, {"head": 1.})
for sd in "LR": assign(EYES[sd], {"eye."+sd: 1.}); assign(EYES["H"+sd], {"eye."+sd: 1.})
P = co_px(COLLAR); w = (.25 if part('hoodie') else .5)*smooth(748, 776, P[:, 2]); T = torso_w(P*[1, 1, 0] + [0, 0, 740]); T = {k: v*(1-w) for k, v in T.items()}; add_w(T, "neck", w); assign(COLLAR, T)
P = co_px(TRIM); T = transfer(P, [SHIRT], 4, SHIRT_PART == 'torso'); T = {k: v*(TRIM_SRC == 0) for k, v in T.items()}; add_w(T, "forearm.L", (TRIM_SRC == 1)*1.); add_w(T, "forearm.R", (TRIM_SRC == -1)*1.); assign(TRIM, T)
P = co_px(BUTTONS); T = transfer(P, [TRIM], 4) if BUTTON_SRC is None else {"upper_chest": (BUTTON_SRC == 0)*1., "forearm.L": (BUTTON_SRC == 1)*1., "forearm.R": (BUTTON_SRC == -1)*1.}
if N_HEM and CORDJ:
    S = chain_w(P[:, 2], [CORDJ[1], CORDJ[0] - 6], ["2", "1", "rest"], [8, 7]); T = {k: v*S["rest"] for k, v in T.items()}
    for sd, sg in (("L", 1), ("R", -1)):
        for s in "12": T[f"cord_{s}.{sd}"] = S[s]*(P[:, 0]*sg > 0)
assign(BUTTONS, T)
if part('apron'):
    def bib_w(P):
        T = transfer(P, [SHIRT], 6, SHIRT_PART == 'torso'); b = smooth(632, 620, P[:, 2]); C_ = chain_w(P[:, 2], [601], ["hips", "spine"], 20); T = {k: v*(1-b) for k, v in T.items()}
        for k, v in C_.items(): add_w(T, k, v*b)
        return T
    assign(BIB, bib_w(co_px(BIB))); BUCKTAB.data.update(); assign(BUCKLES, transfer(co_px(BUCKLES), [BIB], 12)); assign(BUCKTAB, transfer(co_px(BUCKTAB), [BIB], 12))
if part('trousers'):
    P = co_px(TROUSERS); W = trouser_weights(P)
    for sd, sg in (("L", 1), ("R", -1)) if N_CUFF else ():
        m = TR_PART == 'leg' + sd; r = ring_rows([q[:5] for q in LR]); q = P[m]; xm = np.interp(q[:, 2], r[:, 0], (r[:, 1] + r[:, 2])/2); s_ = (q[:, 0]*sg - xm)/45; a = np.arctan2(s_, (q[:, 1] + 12)/50) % (2*np.pi)
        ring_w(W, m, a/(2*np.pi)*N_CUFF, q[:, 2], CUFFJ, lambda i, s: f"cuff_{i:02d}_{s}.{sd}", N_CUFF, .25 + .75*smooth(-1, .3, s_))      # the inner side moves little, so that the legs stay apart
    assign(TROUSERS, W)
    if TR_LINES: assign(TR_LINES, transfer(co_px(TR_LINES), [TROUSERS], 4))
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
if STITCHES: assign(STITCHES, transfer(co_px(STITCHES), [COLLAR, TRIM] + ([SKIRT] if part('skirt') else []) + ([APRON, BIB] if part('apron') else []), 2))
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
for o in HAIR_DR:
    P = co_px(o); a = np.abs(np.arctan2(P[:, 0], P[:, 1] + 12)); s_ = smooth(math.radians(38), math.radians(62), a); A_, B_ = hair_w(P), bang_w(P); W = {k: v*s_ for k, v in A_.items()}
    for k, v in B_.items(): add_w(W, k, v*(1 - s_))
    assign(o, W)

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
if JAWL and cfg('head.tuck_under'):            # the outline along the jaw opens with the mouth: every ring follows the skin next to it
    from mathutils.kdtree import KDTree as KD_
    def key_co(kb_): a = np.empty(len(kb_.data)*3, np.float32); kb_.data.foreach_get("co", a); return a.reshape(-1, 3)
    hk_ = HEAD.data.shape_keys.key_blocks; hb_ = key_co(hk_[0]); kd_ = KD_(len(hb_)); [kd_.insert(c_, i_) for i_, c_ in enumerate(hb_)]; kd_.balance(); jb_ = np.array([v_.co[:] for v_ in JAWL.data.vertices], np.float32); near_ = [kd_.find_n(c_, 6) for c_ in jb_.reshape(-1, 16, 3).mean(1)]; JAWL.shape_key_add(name="Basis")
    for kb_ in hk_[1:]:
        dl_ = key_co(kb_) - hb_; m_ = np.array([np.average(dl_[[q_[1] for q_ in n_]], axis=0, weights=[1/(q_[2] + 1e-5) for q_ in n_]) for n_ in near_])
        if np.abs(m_).max() < 1e-5: continue
        for _ in range(4): m_[1:-1] = (m_[:-2] + 2*m_[1:-1] + m_[2:])/4
        sk_ = JAWL.shape_key_add(name=kb_.name); sk_.data.foreach_set("co", (jb_ + np.repeat(m_, 16, 0)).astype(np.float32).ravel()); sk_.slider_max = 1; add_driver(sk_, "value", kb_.name)
for sd in "LR": make_keys(EYES[sd], 'eye', LOOK); make_keys(EYES["H"+sd], 'eye', {k: k_look(*[c*.8 for c in v]) for k, v in (("Look_Left", (4.2, 0)), ("Look_Right", (-4.2, 0)), ("Look_Up", (0, 2.6)), ("Look_Down", (0, -2.8)))})

if HSC != 1:
    for o in list(COL["Char_Face"].objects) + list(COL["Char_Hair"].objects) + HEADWEAR:
        for d in [o.data.vertices] + ([k.data for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else []): a = np.empty(len(d)*3, np.float32); d.foreach_get("co", a); a = a.reshape(-1, 3); a = (a - (0, 0, CHIN*K))*HSC + (0, 0, CHIN*K); d.foreach_set("co", a.astype(np.float32).ravel())
        if "Anime_Outline" in o.modifiers: o.modifiers["Anime_Outline"].thickness *= lerp(HSC, 1, .5)
        o.data.update()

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
