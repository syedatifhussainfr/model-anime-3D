"""Turns gesture poses (angles measured in the frontal picture) into real 3D bone rotations and builds every Action.
Clips come from settings/animations.json (24 ready-made ones) and from <project>/animations/*.json (your own); format: references/animation.md.
Angles are absolute in the picture plane; each limb direction also gets a depth angle, the elbow bends about its real hinge, forearm
twist is shared between elbow and wrist, and the hands are kept outside the body, the clothes and the hair."""
import bpy, glob, json, math, os, sys
import numpy as np
from mathutils import Vector, Quaternion, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import settings as ST
SC = ST.cfg('height_m')/1.6014; UN = .0017                      # everything here is calculated at the default size; SC turns it into the real size
LIB = ST.LIB; MASTER = os.path.join(LIB, "Animation_Master.blend"); FRAMES = list(range(1, 24)); KEYF = list(range(1, 24, 2))
_d = ST.load(os.path.join(ST.SKILL, "settings", "animations.json")); HANDS = _d["hands"]; CLIPS = {c["id"]: c for c in _d["clips"]}; BUILTIN = list(CLIPS)
def fail(c, t): raise SystemExit(f"! ERROR animation {c.get('id', '?')}: {t}")
def check(c):
    """refuse a clip with a clear message instead of making a broken animation"""
    for k in ("id", "name", "poses"):
        if k not in c: fail(c, f"'{k}' is missing")
    if not c["id"].isalnum() or not c["name"].replace("_", "").isalnum(): fail(c, "id: letters and digits only; name: letters, digits and _ only")
    if len(c["poses"]) != 12: fail(c, f"needs exactly 12 key poses (frames 1, 3, 5 ... 23), found {len(c['poses'])}")
    for n, p in enumerate(c["poses"], 1):
        for s in ("right", "left"):
            q = p.get(s)
            if not q or len(q) < 4 or not all(isinstance(v, (int, float)) and abs(v) <= 200 for v in q[:3]): fail(c, f"pose {n}: '{s}' must be [upper arm, forearm, hand angle, hand shape]")
            if q[3] not in HANDS: fail(c, f"pose {n}: unknown hand shape '{q[3]}' (known: {', '.join(HANDS)})")
    if c.get("loop", True):
        a, b = c["poses"][0], c["poses"][-1]
        if max(abs(x - y) for s in ("right", "left") for x, y in zip(a[s][:3], b[s][:3])) > 1.5: fail(c, "pose 12 must equal pose 1 so that the clip loops (or set \"loop\": false)")
    return c
for _p in sorted(glob.glob(os.path.join(ST.PROJECT, "animations", "*.json"))): _c = check({"kind": "custom", **ST.load(_p)}); CLIPS[_c["id"]] = _c
_only = [q for q in os.environ.get("CHAR_CLIPS", "").split(",") if q]
for q in _only:
    if q not in CLIPS: raise SystemExit(f"! ERROR no animation '{q}'. There are: {', '.join(CLIPS)}")
NAMES = {i: c["name"] for i, c in CLIPS.items() if not _only or i in _only}
full = lambda i: f"{i}_{CLIPS[i]['name']}"
def between(v):
    """12 key values -> 23 frames, through a smooth curve that does not overshoot"""
    v = np.asarray(v, float); d = np.diff(v, axis=0); m = np.zeros_like(v); same = d[:-1]*d[1:] > 0; m[1:-1] = np.where(same, 2*d[:-1]*d[1:]/np.where(same, d[:-1] + d[1:], 1), 0); out = np.empty((23,) + v.shape[1:]); out[::2] = v; out[1::2] = (v[:-1] + v[1:])/2 + (m[:-1] - m[1:])/8; return out
def frames_of(c):
    P = c["poses"]; get = lambda k, d: between([p.get(k, d) for p in P]); w, r = get("weight", 1), get("headRoll", 0); F = [dict(weight=float(w[f]), headRoll=float(r[f])) for f in range(23)]
    for s in ("right", "left"):
        a = between([p[s][:3] for p in P]); dep = between([p[s][4] for p in P]) if all(len(p[s]) > 4 for p in P) else None
        for f in range(23): F[f][s] = [*map(float, a[f]), P[f//2][s][3]] + ([list(map(float, dep[f]))] if dep is not None else [])
    face = [float(p.get("face", 1 if c["kind"] == "custom" else 0)) for p in P]
    for f in range(23): F[f]["face"] = face[f//2] if f % 2 == 0 else max(face[f//2], face[f//2 + 1])
    for k, d in (("hips", [0, 0, 0]), ("torso", [0, 0, 0]), ("head", [0, 0])):
        v = get(k, d)
        for f in range(23): F[f][k] = v[f]
    c["steps"] = any("feet" in p for p in P)
    for s in "LR":
        v = between([(p.get("feet") or {}).get(s, [0, 0, 0, 0]) for p in P])
        for f in range(23): F[f]["foot"+s] = v[f]
    return F
def arm_spec(q):
    q = dict(q); o = dict(p=tuple(q.get("depth", (12, 22, 10)))); o.update({k: q[k] for k in ("hang", "first") if q.get(k)})
    if q.get("palm"): o["n"] = tuple(q["palm"])
    if q.get("touch") is not None: o["touch"] = q["touch"]*UN
    if q.get("to"): x, f, z = q["to"]; o["to"] = (x*UN, None if f is None else -f*UN, z*UN); o["tip"] = q.get("tip", 44)*UN
    return o
def acting(c):
    a = c.get("acting", {}); o = dict(R=arm_spec(a.get("right", {})), L=arm_spec(a.get("left", {})), chest=tuple(a.get("chest", (0, 0, 0))), head=tuple(a.get("head", (0, 0))), sh=a.get("shoulders", 0), shake=a.get("shake", 0), hips=tuple(v*UN for v in a.get("hips", (0, 0)))); o["hand"] = a.get("hand"); return o
MOTION = {i: dict(id=i, body=c.get("note", c["name"]), poses=frames_of(c)) for i, c in CLIPS.items()}; A = {i: acting(c) for i, c in CLIPS.items()}
VIS_ALL = ["Vis_Rest", "Vis_AH", "Vis_EE", "Vis_OH", "Vis_OO", "Vis_MBP", "Vis_FV", "Vis_L", "Vis_SZ", "Vis_SHCH"]
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)); rad = math.radians
q_ = lambda ax, d: Quaternion(ax, rad(d))
class Rig:
    def __init__(s):
        s.ob = bpy.data.objects["Char_Armature"]; B = s.ob.data.bones; s.h = {b.name: b.head_local/SC for b in B}; s.t = {b.name: b.tail_local/SC for b in B}
        s.q = {b.name: b.matrix_local.to_quaternion() for b in B}; s.par = {b.name: b.parent.name if b.parent else None for b in B}; s.names = [b.name for b in B]
        s.body = s.profile(); s.head = s.shell()
    def verts(s, names):
        out = []
        for n in names:
            o = bpy.data.objects.get(n)
            if not o: continue
            a = np.empty(len(o.data.vertices)*3); (o.data.shape_keys.reference_key.data if o.data.shape_keys else o.data.vertices).foreach_get("co", a); out.append(a.reshape(-1, 3)/SC)
        return np.concatenate(out)
    def trunk(s, o):
        """points of a garment or of the body that do not belong to an arm"""
        g = {i.index for i in o.vertex_groups if i.name.split(".")[0].split("_")[0] in ("upper", "forearm", "hand", "thumb", "index", "middle", "ring", "pinky") and i.name != "upper_chest"}; keep = np.array([sum(e.weight for e in v.groups if e.group in g) < .5 for v in o.data.vertices]); V = s.verts([o.name])[keep]; return V[V[:, 2] < 1.27]
    def profile(s):
        """how far the clothed body reaches out, per height and direction"""
        V = s.verts(["Char_Skirt", "Char_Apron_Skirt", "Char_Apron_Bib_Straps", "Char_Buckles", "Char_Belt", "Char_Shirt_Collar"]); V = np.concatenate([V] + [s.trunk(o) for o in bpy.data.objects if o.name == "Char_Body" or o.name[5:] in [q["name"] for q in ST.cfg("shells")]]); S = s.verts(["Char_Shirt"]); S = S[(np.abs(S[:, 0]) < .098) & (S[:, 2] > .9)]; V = np.concatenate([V, S]); V = V[V[:, 1] < .10]
        z = np.clip(((V[:, 2] - .5)/.012).astype(int), 0, 71); a = ((np.arctan2(V[:, 0], -V[:, 1])/(2*np.pi)) % 1*72).astype(int) % 72; R = np.zeros((72, 72)); np.maximum.at(R, (z, a), np.hypot(V[:, 0], V[:, 1]))
        for _ in range(2): R = np.maximum.reduce([R, np.roll(R, 1, 1)*.995, np.roll(R, -1, 1)*.995]); U = R.copy(); U[1:] = np.maximum(U[1:], R[:-1]); U[:-1] = np.maximum(U[:-1], R[1:]); R = U
        return R
    def shell(s):
        V = s.verts(["Char_Head", "Char_Hair_Sides", "Char_Hair_Back", "Char_Hair_Bangs"]); V = V[V[:, 2] > 1.318]; c = np.array((0, 0, 1.45)); D = V - c; r = np.linalg.norm(D, axis=1); a = ((np.arctan2(D[:, 0], -D[:, 1])/(2*np.pi)) % 1*48).astype(int) % 48; e = np.clip((np.arccos(D[:, 2]/r)/np.pi*24).astype(int), 0, 23); R = np.zeros((24, 48)); np.maximum.at(R, (e, a), r)
        for _ in range(1): R = np.maximum.reduce([R, np.roll(R, 1, 1)*.98, np.roll(R, -1, 1)*.98])
        return R
    def gap(s, p, tr, head=True):
        """distance outside the clothes / hair, measured in the moving body's own space"""
        H = tr["hips"] if p.z < 1.02 else tr["chest"]; q = H[0].inverted() @ (p - H[1]) + s.h["hips" if p.z < 1.02 else "chest"]; g = 9.
        if .5 < q.z < 1.32: i = int(np.clip((q.z - .5)/.012, 0, 71)); a = int((math.atan2(q.x, -q.y)/(2*math.pi)) % 1*72) % 72; g = math.hypot(q.x, q.y) - s.body[i, a]
        if head:
            H = tr["head"]; q = H[0].inverted() @ (p - H[1]) + s.h["head"] - Vector((0, 0, 1.45)); r = q.length
            if r < .3: e = int(np.clip(math.acos(q.z/max(r, 1e-6))/math.pi*24, 0, 23)); a = int((math.atan2(q.x, -q.y)/(2*math.pi)) % 1*48) % 48; g = min(g, r - s.head[e, a]) if s.head[e, a] > 0 else g
        return g
def _sole_lift(s, sd, deg):
    """how far a tilted foot has to go up so that neither toe nor heel sinks into the floor"""
    if not hasattr(s, "sole"): s.sole = s.verts(["Char_Shoes"])
    V = s.sole[(s.sole[:, 0] > 0) == (sd == "L")]; d = V - np.array(s.h["foot."+sd]); a = rad(deg); z = d[:, 1]*math.sin(a) + d[:, 2]*math.cos(a); return max(0., float(d[:, 2].min() - z.min()))
def _skirt_push(s, LOC, TT):
    """a thigh that swings out carries the skirt with it: angle of each skirt chain, spread to its neighbours and softened over time"""
    cols = sorted({b[:8] for b in s.names if b.startswith("skirt_")}); out = {f: {} for f in FRAMES}
    if not cols: return out
    P = {c: [np.array(s.h[f"{c}_{k}"]) for k in range(1, 5)] + [np.array(s.t[f"{c}_4"])] for c in cols}; az = {c: math.atan2(P[c][-1][0], -P[c][-1][1]) for c in cols}; need = np.zeros((23, len(cols)))
    for f in FRAMES:
        Rh, ph = TT[f]["hips"]
        for sd in "LR":
            hip = ph + Rh @ (s.h["thigh."+sd] - s.h["hips"]); ank = s.h["foot."+sd] + LOC["feet"]["ik_foot."+sd][f]; l1, l2 = (s.t["thigh."+sd] - s.h["thigh."+sd]).length, (s.t["shin."+sd] - s.h["shin."+sd]).length; d = ank - hip; D = min(d.length, (l1 + l2)*.9999); u = d.normalized(); x = (l1*l1 - l2*l2 + D*D)/(2*D); fw = Vector((0, -1, 0)); fw = (fw - u*fw.dot(u)).normalized(); knee = hip + u*x + fw*math.sqrt(max(0, l1*l1 - x*x))
            for t, r in ((.55, .058), (.75, .054), (.9, .052), (1., .050), (1.12, .048)):
                q = hip.lerp(knee, t) if t <= 1 else knee.lerp(ank, t - 1); q = np.array(q - ph + s.h["hips"])          # leg against the skirt in the space of the hips
                for j, c in enumerate(cols):
                    n = np.array((math.sin(az[c]), -math.cos(az[c]), 0)); side = abs(q @ np.array((n[1], -n[0], 0)) - P[c][-1] @ np.array((n[1], -n[0], 0))); reach = q @ n + math.sqrt(max(0, r*r - min(side, r)**2)) if side < r + .03 else -1
                    z = [p[2] for p in P[c]][::-1]; rr = [p @ n for p in P[c]][::-1]; zz = max(q[2], z[0]); gap = reach + .012 - np.interp(zz, z, rr)
                    if gap > 0 and q[2] > z[0] - .06: need[f-1, j] = max(need[f-1, j], math.degrees(math.atan2(gap, max(.06, P[c][0][2] - zz))))
    need = np.minimum(need, 50); wide = np.maximum.reduce([need] + [np.roll(need, k, 1)*w for k, w in ((1, .8), (-1, .8), (2, .45), (-2, .45))]); soft = np.maximum(wide, .5*wide + .25*np.roll(wide, 1, 0) + .25*np.roll(wide, -1, 0)); soft[22] = soft[0] = np.maximum(soft[0], soft[22])
    for f in FRAMES:
        for j, c in enumerate(cols): n = Vector((math.sin(az[c]), -math.cos(az[c]), 0)); out[f][c + "_1"] = Quaternion(Vector((0, 0, -1)).cross(n), rad(float(soft[f-1, j])))
    return out
Rig.sole_lift, Rig.skirt_push = _sole_lift, _skirt_push
def frame3(d, a): d = d.normalized(); a = (a - d*a.dot(d)).normalized(); return Matrix((d, a, d.cross(a))).transposed()
def direction(ang, pitch, sg): a, p = rad(ang), rad(pitch); return Vector((sg*math.sin(a)*math.cos(p), -math.sin(p), -math.cos(a)*math.cos(p)))
class Solver:
    """one arm: directions in, armature-space rotations out"""
    def __init__(s, rig, sd):
        s.r, s.sd, s.sg = rig, sd, 1 if sd == "L" else -1; h, t = rig.h, rig.t; s.U, s.F, s.H = "upper_arm."+sd, "forearm."+sd, "hand."+sd
        s.u0, s.f0, s.h0 = [(t[b] - h[b]) for b in (s.U, s.F, s.H)]; s.n0 = Vector((-.925*s.sg, 0, -.385))
    def points(s, sh, a):
        du, df, dh = [direction(a[i], a[i+3], s.sg) for i in range(3)]; e = sh + du*s.u0.length; w = e + df*s.f0.length; return e, w, dh
    def solve(s, a, base, palm, wn):
        du, df, dh = [direction(a[i], a[i+3], s.sg) for i in range(3)]; u0 = base @ s.u0
        sw = u0.rotation_difference(du) @ base; hinge = du.cross(df); k = min(1, hinge.length/.35)
        fr = (frame3(du, hinge) @ frame3(s.u0, Vector((-1, 0, 0))).transposed()).to_quaternion() if hinge.length > 1e-3 else sw
        if fr.dot(sw) < 0: fr.negate()
        Ru = sw.slerp(fr, .45*k); Rn = (Ru @ s.f0).rotation_difference(df) @ Ru; Rh = (Rn @ s.h0).rotation_difference(dh) @ Rn
        if palm is not None and wn > 0:
            T = (frame3(dh, Vector((-s.sg*palm[0], palm[1], palm[2]))) @ frame3(s.h0, s.n0).transposed()).to_quaternion()
            if T.dot(Rh) < 0: T.negate()
            Rh = Rh.slerp(T, wn); Rh = (Rh @ s.h0).rotation_difference(dh) @ Rh
        Rf = (Rh @ s.f0).rotation_difference(df) @ Rh
        if Rf.dot(Rn) < 0: Rf.negate()
        return Ru, Rn.slerp(Rf, .55), Rh
RIG = None
def env(i, f): return MOTION[i]["poses"][f-1]["weight"]
def ease(f, i): return 1 if CLIPS[i]["kind"] != "custom" else 0      # the small wind-up of the ready-made gestures
def pose_body(rig, i, f):
    """torso and head for one frame -> local rotations (armature axes) and resulting transforms"""
    a = A[i]; w = env(i, f); wl = env(i, max(1, f-1)); lead = env(i, min(23, f+1)); hr = MOTION[i]["poses"][f-1]["headRoll"]; c = a.get("chest", (0, 0, 0)); hd = a.get("head", (0, 0)); hx, hz = a.get("hips", (0, 0)); L = {}
    x_ = MOTION[i]["poses"][f-1]; tp, tr, ty = x_["torso"]; hp_, hy_ = x_["head"]; hm = x_["hips"]*UN; ant = -1.4*ease(f, i)*math.sin(math.pi*min(1, (f-1)/6))*(1 if f < 7 else 0); br = .5*math.sin(2*math.pi*(f-1)/22); sk = a.get("shake", 0)*w*math.sin(2*math.pi*(f-1)/5.5)
    L["hips"] = q_(Y, hx*140*w) @ q_(Z, c[2]*.25*w); L["spine"] = q_(X, c[0]*.35*w + ant*.3) @ q_(Y, c[1]*.4*w - hx*150*w) @ q_(Z, c[2]*.25*w); L["chest"] = q_(X, c[0]*.35*w - br + sk) @ q_(Y, c[1]*.3*w) @ q_(Z, c[2]*.25*w); L["upper_chest"] = q_(X, c[0]*.3*w - br*.6 + sk*.6) @ q_(Y, c[1]*.3*w) @ q_(Z, c[2]*.25*w)
    back = -c[0]*.7*w + br                                          # the head stays level while the chest moves
    L["neck"] = q_(X, back*.5 + hd[0]*.35*wl) @ q_(Y, (hr - c[1]*w)*.4) @ q_(Z, (hd[1]*lead - c[2]*w)*.4); L["head"] = q_(X, back*.5 + hd[0]*.65*w - sk*.7) @ q_(Y, (hr - c[1]*w)*.6) @ q_(Z, (hd[1]*lead - c[2]*w)*.6)
    # extra body movement of the key poses: torso [forward, side, turn], head [down, turn], hips [left, forward, up]
    for b, k in (("spine", .4), ("chest", .35), ("upper_chest", .25)): L[b] = L[b] @ q_(X, tp*k) @ q_(Y, tr*k) @ q_(Z, ty*k)
    L["head"] = L["head"] @ q_(X, hp_) @ q_(Z, hy_)
    sh = a.get("sh", 0)*w + abs(sk)*1.5
    for sd, sg in (("L", 1), ("R", -1)):
        up = max(0, MOTION[i]["poses"][f-1]["left" if sd == "L" else "right"][0] - 14)*.12
        L["shoulder."+sd] = q_(Y, -sg*(sh + up))
    loc = Vector((hm[0], -hm[1], hm[2])) + Vector((hx*w, 0, hz*w*.6 - .0040 - .0008*abs(br))); T = {"root": (Quaternion(), Vector((0, 0, 0)))}
    for b in ("hips", "spine", "chest", "upper_chest", "neck", "head", "shoulder.L", "shoulder.R"): pr = rig.par[b]; Rp, Pp = T[pr]; T[b] = (Rp @ L[b], Pp + Rp @ (rig.h[b] - rig.h[pr]) + (loc if b == "hips" else Vector((0, 0, 0))))
    return L, loc, T
def shoulder(rig, T, sd): R, P = T["shoulder."+sd]; return P + R @ (rig.h["upper_arm."+sd] - rig.h["shoulder."+sd])
REST_GAP = .014                                                      # metres of air between a hanging hand and the thigh or skirt
def arm_samples(S, sh, a):
    e, w, dh = S.points(sh, a); return [(e.lerp(w, k), r) for k, r in ((.55, .034), (.8, .033), (1., .030))] + [(w + dh*d, r) for d, r in ((.045, .020), (.085, .017), (.125, .013), (.155, .010))]
def clearance(rig, S, T, a, head=True, other=None, sleeve=True):
    sh = shoulder(rig, T, S.sd); P = arm_samples(S, sh, a); e, w_, _ = S.points(sh, a); g = min([rig.gap(p, T, head) - r for p, r in P] + ([] if not sleeve else [rig.gap(e.lerp(w_, .32), T, head) - .046, rig.gap(e.lerp(w_, .10), T, head) - .043, rig.gap(sh.lerp(e, .85), T, head) - .042]))        # the last three: the wide sleeve on both sides of the elbow
    return min(g, min((p - q).length - r1 - r2 - .016 for p, r1 in P for q, r2 in other)) if other else g
def base_angles(i, f, sd, pk):
    m = MOTION[i]["poses"][f-1]["left" if sd == "L" else "right"]; w = max(0, min(1, env(i, f)))**.65; p0 = (2, 6, 8)
    if len(m) > 4: return [m[0], m[1], m[2]] + list(m[4])            # own depth angles per pose
    return [m[0], m[1], m[2]] + [p0[k] + (pk[k] - p0[k])*w for k in range(3)]
def fit_peak(rig, S, i, spec, T, other=None):
    """correction at the strongest pose so that the hand really arrives (chin, lips, heart, other hand, waist)"""
    f = max(FRAMES, key=lambda g: (env(i, g), -abs(g - 13))); a0 = np.array(base_angles(i, f, S.sd, spec["p"]), float); sh = shoulder(rig, T[f], S.sd); to, touch = spec.get("to"), spec.get("touch")
    if to is None and touch is None: return np.zeros(6), f
    hr, hp = T[f]["head"]; up = to and to[2] > 1.3
    def cost(d):
        a = a0 + d; e, w, dh = S.points(sh, a); c = .000022*(d*d*np.array((2.5, 1, .45, .15, .12, .3))).sum() + (0 if -25 < a[3] < 55 and a[0] > -4 else 1)
        if to:
            tp = w + dh*spec["tip"]; g = Vector((to[0], to[1] if to[1] is not None else 0, to[2])); g = hp + hr @ (g - rig.h["head"]) if up else g; c += 60*((tp.x - g.x)**2 + (tp.z - g.z)**2 + ((tp.y - g.y)**2 if to[1] is not None else 0))
        if touch is not None: q = [rig.gap(p, T[f], False) - r for p, r in arm_samples(S, sh, a)[1:]]; c += 60*((min(q) - touch)**2 + (0 if to is None else .4*(q[3] - touch)**2))
        elif to: c += 400*min(0, clearance(rig, S, T[f], a, head=not up, sleeve=False) - .008)**2       # the drawn arm angles come first, the sleeve is freed afterwards
        if other: c += 300*min(0, min((p - q).length - r1 - r2 - .010 for p, r1 in arm_samples(S, sh, a) for q, r2 in other[f]))**2
        ang = math.degrees(direction(a[0], a[3], 1).angle(direction(a[1], a[4], 1))); c += .0005*max(0, ang - 140)**2; ww = math.degrees(direction(a[1], a[4], 1).angle(direction(a[2], a[5], 1))); return c + .0002*max(0, ww - 42)**2
    rng = np.random.default_rng(3); best = np.zeros(6); cb = cost(best); st = 18.
    for k in range(2600):
        d = best + rng.normal(0, st, 6)*(rng.random(6) < .5); c = cost(d)
        if c < cb: best, cb = d, c
        if k % 200 == 199: st *= .72
    return best, f
def finger_quats(shape, sg):
    out = {}
    for j, fn in enumerate(("index", "middle", "ring", "pinky")):
        for s in range(3): out[f"{fn}_{s+1}"] = q_(Y, sg*shape[fn][s]) @ (q_(X, (1.5 - j)*-shape["fan"]*(1 if s == 0 else 0)))
    t = shape["thumb"]; D = Vector((.385*sg, 0, -.925)); out["thumb_1"] = q_(D, sg*t[0]*.8); out["thumb_2"] = q_(D, sg*(t[1] + .2*t[0])); out["thumb_3"] = q_(D, sg*t[2]); return out
def finger_points(rig, sd, q):
    """joints and tips of the bent fingers, measured from the wrist of the resting hand"""
    out = []
    for fn in ("index", "middle", "ring", "pinky", "thumb"):
        R, P = Quaternion(), rig.h[f"{fn}_1.{sd}"] - rig.h["hand."+sd]
        for k in (1, 2, 3): b = f"{fn}_{k}"; R = R @ q[b]; P = P + R @ (rig.t[f"{b}.{sd}"] - rig.h[f"{b}.{sd}"]); out.append(P)
    return out
def room(i, sd):
    """extra air (metres) that the movement check asked for: library/arm_room.json, written by run.py library"""
    p = os.path.join(ST.LIB, "arm_room.json"); return json.load(open(p, encoding="utf-8")).get(i, {}).get(sd, 0)/1000/SC if os.path.exists(p) else 0
def solve_sequence(rig, i):
    a = A[i]; poses = MOTION[i]["poses"]; LB, LOC, TT = {}, {}, {}
    for f in FRAMES: LB[f], LOC[f], TT[f] = pose_body(rig, i, f)
    Q = {f: dict(LB[f]) for f in FRAMES}; rep = {}
    done = None; order = "LR" if a["L"].get("first") else "RL"                      # the arm that lies on the body first, the other one passes in front of it
    for sd in order:
        S = Solver(rig, sd); sp = dict(a[sd]); more = room(i, sd); sp.update({"touch": sp["touch"] + more} if sp.get("touch") is not None else {}); dl, pf = fit_peak(rig, S, i, sp, TT, done); ang = {}; up = sp.get("to") and sp["to"][2] > 1.3
        for f in FRAMES:
            w = max(0, min(1, env(i, f))); v = np.array(base_angles(i, f, sd, sp["p"]), float) + dl*w**.8; lim = .014 if up else .010 if sp.get("first") else .004 if (sp.get("touch") is not None or sp.get("to")) else REST_GAP if sp.get("hang") else .008
            lim += more
            ang[f] = v
        shape = a["hand"] or max((poses[g-1]["left" if sd == "L" else "right"][3] for g in (11, 13, 15, 7)), key=lambda n: n != "rest"); FP = [finger_points(rig, sd, finger_quats(HANDS[n], S.sg)) for n in ("rest", shape)]
        def fingers(f, v, w):                                        # real finger positions: bent fingers reach much further back than the line of the hand
            Rh = S.solve(v, TT[f]["shoulder."+sd][0], sp.get("n"), min(1, w*1.15)**.8 if sp.get("n") else 0)[2]; wr = S.points(shoulder(rig, TT[f], sd), v)[1]; return min(rig.gap(wr + Rh @ x, TT[f], False) for x in ([p.lerp(q, w) for p, q in zip(*FP)])) - .008
        for rnd in range(3):
            for f in FRAMES:
                w = max(0, min(1, env(i, f))); v = ang[f]
                for _ in range(60):                                  # swing the forearm forward until nothing is touched
                    if clearance(rig, S, TT[f], v, head=not up, other=done and done[f]) >= REST_GAP + (lim - REST_GAP)*w**3 and fingers(f, v, w) >= .008 + (min(lim, .003 + more) - .008)*w**3 + (more if w < .9 else 0): break
                    if sp.get("hang"): v[0] += .28; v[1] += .8; v[2] += .75; v[4] += .45; v[5] += .3
                    else: v[4] += 1.2; v[5] += .9; v[3] += .35; v[1] += .1
                ang[f] = v
            if rnd == 2: break
            k = {f: np.mean([ang[max(1, f-1)], ang[f], ang[f], ang[min(23, f+1)]], 0) if 1 < f < 23 else ang[f] for f in FRAMES}      # light smoothing: natural arcs
            for f in FRAMES: ang[f] = np.concatenate([ang[f][:3]*.7 + k[f][:3]*.3, k[f][3:]])
        done = {f: arm_samples(S, shoulder(rig, TT[f], sd), ang[f]) for f in FRAMES}; ang[23] = ang[1].copy() if CLIPS[i].get("loop", True) else ang[23]; rep[sd] = (min(clearance(rig, S, TT[f], ang[f], head=not up) for f in FRAMES), [round(float(x), 1) for x in ang[pf]])
        peak = max((poses[g-1]["left" if sd == "L" else "right"][3] for g in (11, 13, 15, 7)), key=lambda n: n != "rest"); shp = HANDS[a["hand"] or peak]; fr = finger_quats(HANDS["rest"], S.sg); fp = finger_quats(shp, S.sg)
        for f in FRAMES:
            w = max(0, min(1, env(i, f))); Ru, Rf, Rh = S.solve(ang[f], TT[f]["shoulder."+sd][0], sp.get("n"), min(1, w*1.15)**.8 if sp.get("n") else 0); P = TT[f]["shoulder."+sd][0]
            Q[f][S.U] = P.inverted() @ Ru; Q[f][S.F] = Ru.inverted() @ Rf; Q[f][S.H] = Rf.inverted() @ Rh
            wl = max(0, min(1, env(i, max(1, f-1)))); u = 0 if peak == "rest" and not a["hand"] else float(np.clip((.55*w + .45*wl - .12)/.55, 0, 1)); u = u*u*(3 - 2*u)
            if CLIPS[i]["kind"] == "custom" and not a["hand"]:           # own clips may change the hand shape from pose to pose
                nm = [poses[g-1]["left" if sd == "L" else "right"][3] for g in ((f, f) if f % 2 else (f - 1, f + 1))]; fr, fp, u = finger_quats(HANDS[nm[0]], S.sg), finger_quats(HANDS[nm[1]], S.sg), .5
            for n in fr: Q[f][f"{n}.{sd}"] = fr[n].slerp(fp[n], u)
    for f in FRAMES: Q[f]["shin.L"] = Q[f]["shin.R"] = q_(X, 15)      # tells the leg IK to bend the knees forward
    if CLIPS[i]["steps"]:                                          # feet [forward, up, outward, toe angle] move the ground controls; the knee controls follow
        for f in FRAMES:
            for sd, sg in (("L", 1), ("R", -1)): ft = poses[f-1]["foot"+sd]; v = Vector((sg*ft[2]*UN, -ft[0]*UN, ft[1]*UN + rig.sole_lift(sd, ft[3]))); LOC.setdefault("feet", {}).setdefault("ik_foot."+sd, {})[f] = v; LOC["feet"].setdefault("ik_knee."+sd, {})[f] = v*.6; Q[f]["ik_foot."+sd] = q_(X, ft[3])
        push = rig.skirt_push(LOC, TT)
    # hair and skirt follow a moment later
    H = {f: np.array(TT[f]["head"][0].to_euler('XYZ')) for f in FRAMES}; hx = {f: np.array((LOC[f].x, LOC[f].z)) for f in FRAMES}; g = lambda D, f: D[int(np.clip(f, 1, 23))]
    for f in FRAMES:
        lag = (g(H, f-1) + g(H, f-2) + g(H, f-3))/3 - H[f]; hang = -.22*H[f]; s = np.degrees(lag*.85 + hang); s = np.clip(s, -6, 6); end = 0 if f in (1, 23) else 1
        for b in rig.names:
            if b.startswith(("hair_", "bang_")): k = {"1": .22, "2": .36, "3": .42}[b[-1]]*(.55 if b.startswith("bang") else 1); Q[f][b] = q_(X, s[0]*k*end) @ q_(Y, s[1]*k*end) @ q_(Z, s[2]*k*.6*end)
            elif b.startswith("skirt_"): v = (g(hx, f-1) + g(hx, f-2))/2 - hx[f]; k = {"1": .15, "2": .3, "3": .3, "4": .25}[b[-1]]; Q[f][b] = q_(Y, float(np.clip(-v[0]*900, -4, 4))*k*end) @ (push[f][b] if CLIPS[i]["steps"] and b in push[f] else Quaternion())
    return Q, LOC, rep
# ---------------------------------------------------------------- Actions
from bpy_extras import anim_utils
def write_action(name, idb, curves, interp='BEZIER', asset=None):
    """curves: {(rna path, index, group): [(frame, value), ...]}  ->  editable action with fake user"""
    old = bpy.data.actions.get(name)
    if old: bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name); act.use_fake_user = True; slot = act.slots.new('OBJECT', idb.name); cb = anim_utils.action_ensure_channelbag_for_slot(act, slot); groups = {}
    for (path, i, grp), kv in curves.items():
        fc = cb.fcurves.new(path, index=i); groups.setdefault(grp, cb.groups.get(grp) or cb.groups.new(grp)); fc.group = groups[grp]; fc.keyframe_points.add(len(kv))
        for kp, (f, v) in zip(fc.keyframe_points, kv): kp.co = (f, v); kp.interpolation = interp; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
        fc.update()
    act.use_frame_range = True; act.frame_start, act.frame_end = 1, 23
    if asset:
        act.asset_mark(); act.asset_data.description = asset
        for t in ("Character", name.split("_")[0]): act.asset_data.tags.new(t)
    return act
def rot_curves(rig, Q, LOC=None, frames=KEYF, only=None):
    C = {}; last = {}
    for b in rig.names:
        if b not in Q[frames[0]] or (only and not only(b)): continue
        vals = []
        for f in frames:
            B = rig.q[b]; q = B.inverted() @ Q[f][b] @ B
            if b in last and last[b].dot(q) < 0: q.negate()
            last[b] = q.copy(); vals.append(q)
        for k in range(4): C[(f'pose.bones["{b}"].rotation_quaternion', k, b)] = [(f, q[k]) for f, q in zip(frames, vals)]
    if LOC and (not only or only("hips")):
        Bi = rig.q["hips"].inverted(); L = [Bi @ LOC[f] for f in frames]
        for k in range(3): C[('pose.bones["hips"].location', k, "hips")] = [(f, l[k]*SC) for f, l in zip(frames, L)]
        for b, D in LOC.get("feet", {}).items():
            Bi = rig.q[b].inverted(); L = [Bi @ D[f] for f in frames]
            for k in range(3): C[(f'pose.bones["{b}"].location', k, b)] = [(f, l[k]*SC) for f, l in zip(frames, L)]
    return C
def prop_curves(vals, grp): return {(f'["{p}"]', 0, grp): kv for p, kv in vals.items()}
def spread(v, k0): return [sum(v[min(22, max(0, k+d))]*c for d, c in ((-1, k0), (0, 1 - 2*k0), (1, k0))) for k in range(23)]
def face_curves(i):
    """expression, speech and eye curves of one clip: its face preset times the face level of each pose, blended instead of switched"""
    c = CLIPS[i]; lv = [p["face"] for p in MOTION[i]["poses"]]; eyes = c["kind"] == "eyes"; w = spread(lv, .16 if eyes else .22); w[0], w[22] = lv[0], lv[22]
    if eyes: w = [1. if l == 1 else x for l, x in zip(lv, w)]
    red = lambda s: [kv for k, kv in enumerate(s) if k in (0, len(s)-1) or not (abs(s[k-1][1] - kv[1]) < 1e-6 and abs(s[k+1][1] - kv[1]) < 1e-6)]; F, V, E = {}, {}, {}; put = lambda p, kv: (V if layer(p) == "VISEMES" else E if layer(p) == "EYES" else F).__setitem__(p, kv)
    for p, v in c.get("face", {}).items(): put(p, red([(f, v*w[f-1]) for f in FRAMES]))
    for p in sorted({k for q in c["poses"] for k in q.get("controls", {})}): put(p, [(f, float(v)) for f, v in zip(FRAMES, between([q.get("controls", {}).get(p, 0.) for q in c["poses"]]))])       # face controls given pose by pose
    for p, kv in c.get("curves", {}).items(): put(p, [tuple(q) for q in kv])
    return F, V, E
is_finger = lambda b: b.split("_")[0] in ("thumb", "index", "middle", "ring", "pinky")
def all_props(rig): return [k for k in rig.ob.keys() if isinstance(rig.ob[k], float) and k not in ("Physics", "Leg_IK", "Arm_IK", "Speech_Active")]
def layer(p): return "EYES" if p.startswith(("Blink", "Look")) else "VISEMES" if p.startswith("Vis_") else "FACE"
def neutral(props): return {p: [(1, 0.), (23, 0.)] for p in props}
def build(ids=None):
    """every reusable layer plus the complete 23 frame demonstrations"""
    rig = Rig(); ob = rig.ob; props = all_props(rig); FP, VP, EP = [[p for p in props if layer(p) == l] for l in ("FACE", "VISEMES", "EYES")]; report = {}
    bad = {p for i in NAMES for q in [CLIPS[i].get("face", {}), CLIPS[i].get("curves", {})] + [z.get("controls", {}) for z in CLIPS[i]["poses"]] for p in q} - set(props)
    if bad: raise SystemExit(f"! ERROR unknown face control {sorted(bad)}. Known: {', '.join(props)}")
    for b in ob.pose.bones: b.rotation_mode = 'QUATERNION'
    for i in ids or list(NAMES):
        Q, LOC, rep = solve_sequence(rig, i); report[i] = rep; C = rot_curves(rig, Q, LOC); C[('["Leg_IK"]', 0, "IK")] = [(1, 1.), (23, 1.)]; C[('["Physics"]', 0, "IK")] = [(1, 0.), (23, 0.)]; n = full(i); note = MOTION[i]["body"]
        write_action("BODY_"+n, ob, C, asset=f"Body gesture: {note}")
        F, V, E = face_curves(i); allp = {**neutral(props), **F, **V, **E}
        write_action("FULL_"+n, ob, {**C, **{k: v for l in ("FACE", "VISEMES", "EYES") for k, v in prop_curves({p: kv for p, kv in allp.items() if layer(p) == l}, l).items()}}, asset=f"Complete demonstration: {note}")
        hold = lambda d, P: {**neutral(P), **{p: [(1, float(v)), (23, float(v))] for p, v in d.items()}}
        kd = CLIPS[i]["kind"]; fc = CLIPS[i].get("face", {}); full_eye = max(p["face"] for p in MOTION[i]["poses"])
        if kd == "speech": write_action("VISEME_"+n, ob, prop_curves(hold(fc, VP), "VISEMES"), asset=f"Mouth shape: {CLIPS[i]['name']}")
        elif kd == "eyes": write_action("EYES_"+n, ob, prop_curves(hold({k: v*full_eye for k, v in fc.items()}, EP), "EYES"), asset=f"Eyelids: {CLIPS[i]['name']}")
        elif all(layer(k) == "FACE" for k in fc): write_action("FACE_"+n, ob, prop_curves(hold(fc, FP), "FACE"), asset=f"Expression preset: {CLIPS[i]['name']}")
    for h, shp in HANDS.items():
        for sd, sg, long in (("L", 1, "Left"), ("R", -1, "Right")): fq = finger_quats(shp, sg); write_action(f"HAND_{h.title()}_{long}", ob, rot_curves(rig, {f: {f"{n}.{sd}": q for n, q in fq.items()} for f in (1, 23)}, frames=[1, 23]), asset=f"Hand pose: {h}, {long.lower()} hand")
    pr = lambda kv: prop_curves({**neutral(EP), **kv}, "EYES")
    write_action("EYES_Open", ob, pr({}), asset="Eyes open, looking ahead")
    b = [(1, 0.), (8, 0.), (10, .6), (11, 1.), (12, 1.), (14, .45), (17, 0.), (23, 0.)]; write_action("EYES_Natural_Blink", ob, pr({"Blink_L": b, "Blink_R": b}), asset="One soft natural blink")
    write_action("EYES_Wink_Right", ob, pr({"Blink_R": b}), asset="Wink, her right eye"); write_action("EYES_Wink_Left", ob, pr({"Blink_L": b}), asset="Wink, her left eye")
    for d in ("Left", "Right", "Up", "Down"): write_action("EYES_Look_"+d, ob, pr({"Look_"+d: [(1, 1.), (23, 1.)]}), asset=f"Gaze {d.lower()} (her own {d.lower()})" if d in ("Left", "Right") else f"Gaze {d.lower()}")
    return report
def use(name):
    ob = bpy.data.objects["Char_Armature"]; ad = ob.animation_data or ob.animation_data_create()
    for b in ob.pose.bones: b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0); b.scale = (1, 1, 1)
    for k in list(ob.keys()):
        if isinstance(ob[k], float) and k not in ("Physics", "Leg_IK", "Arm_IK"): ob[k] = 0.0
    act = bpy.data.actions[name]; ad.action = act; ad.action_slot = act.slots[0]; return act
