# =====================================================================
#  SHELLS  -  garments that follow the body: trousers, shorts, leggings, vest, gloves ...
#  settings: "shells": [{"name", "legs": [from, to], "torso": [from, to], "arms": [from, to], "offset": [[height, distance], ...], "color", "shadow"}]
#  legs / torso are heights; arms run 0 shoulder, 1 elbow, 2 wrist (offset then uses that number)
# =====================================================================
def shell(q):
    ids = np.zeros(len(_bv), bool); at = _bv[:, 2].copy()
    lim = np.zeros((len(_bv), 2)); core = np.zeros(len(_bv), bool)
    for key, sel in (("legs", np.char.startswith(BODY_PART, 'leg')), ("arms", np.char.startswith(BODY_PART, 'arm')), ("torso", BODY_PART == 'torso')):
        if q.get(key): v = BODY_PAR if key == "arms" else _bv[:, 2]; ids |= sel; core |= sel & (v >= q[key][0]) & (v <= q[key][1]); at = np.where(sel & (key == "arms"), BODY_PAR, at); lim[sel] = q[key] if key != "arms" else (-1e4, 1e4)
    armv = np.char.startswith(BODY_PART, 'arm'); F = [f for f in bsh.F if all(ids[i] for i in f) and (all if any(armv[i] for i in f) else any)(core[i] for i in f)]; keep = np.array(sorted({i for f in F for i in f})); new = {int(o): n for n, o in enumerate(keep)}
    me = BODY.data; N = np.empty(len(me.vertices)*3); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3)*[1, -1, 1]
    off = q.get("offset", 3.5); off = np.full(len(keep), float(off)) if np.isscalar(off) else np.interp(at[keep], [p[0] for p in off], [p[1] for p in off]); V = _bv[keep] + N[keep]*off[:, None]
    ring_ = {}                                                       # a trouser hem keeps the width of the leg above it instead of flaring with the foot
    for f in F:
        for i in f:
            if not core[i] and str(BODY_PART[i]).startswith('leg'): ring_.setdefault(int(i), set()).update(int(x) for x in f if core[x])
    V0 = V.copy()
    for i, nb in ring_.items():
        if nb: b = min(nb, key=lambda x: np.hypot(*(V0[new[x], :2] - V0[new[i], :2]))); V[new[i], :2] = V0[new[b], :2]
    V[:, 2] = np.clip(V[:, 2], lim[keep, 0], lim[keep, 1])          # straight hems: the last row is cut at the height you gave
    leg = np.char.startswith(BODY_PART[keep], 'leg'); sg = np.where(BODY_PART[keep] == 'legR', -1, 1); V[:, 0] = np.where(leg, sg*np.maximum(V[:, 0]*sg, 1.9), V[:, 0])       # the two legs never touch
    mn = "Shell_" + q["name"]; col = q["color"]; material(mn, col, q.get("shadow") or ST.derive("#FB8DAB", "#D4608A", col), rough=.85, pos=.22, soft=.03)
    ob = new_object("Char_" + q["name"], V, [tuple(new[i] for i in f) for f in F], "Char_Clothing", MAT[mn], uv=np.stack([V[:, 0]/280 + .5, V[:, 2]/800], 1))
    th = ob.modifiers.new("Cloth_Thickness", 'SOLIDIFY'); th.thickness = 1.6*K; th.offset = -1; s = ob.modifiers.new("Subdivision", 'SUBSURF'); s.levels = 1; s.render_levels = 1; add_outline(ob, 1.15); return ob, keep
for _q in cfg('shells'): _o, _k = shell(_q); SHELLS[_o] = _k
