"""Frame by frame check of the movement: clipping, feet, legs, knees, loop. Mesh-against-mesh clipping check of every frame: hands and forearm sleeves against clothes, head, hair and the other arm. Depths in millimetres.
blender -b master.blend --python clip_check.py -- E01,E02 out.json"""
import bpy, sys, json, math, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import motion as M, soft_clip
from mathutils import Vector; from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index("--")+1:]; ids = a[0].split(","); sc = bpy.context.scene; D = bpy.data.objects; LIMIT = 3.          # mm; less is hidden by the ink outline
for i_ in ids:                                                   # a talking scene (talk.py) is one long action that is not part of the library
    if i_ not in M.CLIPS: x_ = next(q for q in bpy.data.actions if q.name.startswith(f"FULL_{i_}_")); M.CLIPS[i_] = dict(name=x_.name[len(i_) + 6:], steps=bool(x_["steps"]), loop=False, kind="talk")
if "FULL_"+M.full(ids[0]) not in bpy.data.actions: M.build(ids)
for o in D:
    for m in o.modifiers:
        if m.type in ('SOLIDIFY', 'SUBSURF', 'CLOTH'): m.show_viewport = False
RG = D["Char_Armature"]; RG.data.pose_position = 'REST'; RG.update_tag(); bpy.context.view_layer.update(); SOFT = soft_clip.Soft([q["name"] for q in M.ST.cfg("shells")]).rest(); RG.data.pose_position = 'POSE'; RG.update_tag()
JOLT = 9.                                                       # degrees a joint may lie beside the middle of the frames before and after it
def jolt(Q):
    """a joint that jumps for one frame: {bone: rotations} -> (degrees, bone, frame).  A quick but smooth gesture stays far below the limit"""
    w = (0., "", 0)
    for b, q in Q.items():
        q = np.array(q); q = q*np.where(np.cumprod(np.concatenate([[1], np.where((q[1:]*q[:-1]).sum(1) < 0, -1, 1)])) < 0, -1, 1)[:, None]; m = q[:-2] + q[2:]; m /= np.linalg.norm(m, axis=1)[:, None]; a = np.degrees(2*np.arccos(np.clip(np.abs((m*q[1:-1]).sum(1)), 0, 1)))
        if len(a) and a.max() > w[0]: w = (round(float(a.max()), 1), b, int(a.argmax()) + 2)
    return w
def groups(o, test):
    g = {i.index for i in o.vertex_groups if test(i.name)}; return np.array([sum(e.weight for e in v.groups if e.group in g) > .6 for v in o.data.vertices])
hand = lambda s: (lambda n: n.endswith("."+s) and n.split("_")[0].split(".")[0] in ("hand", "thumb", "index", "middle", "ring", "pinky")); arm = lambda s: (lambda n: n in ("forearm."+s,))
B, S, C = D["Char_Body"], D["Char_Shirt"], D["Char_Shirt_Cuffs_Placket"]; mk = {}
for s in "LR": mk["hand"+s] = (B, groups(B, hand(s))); mk["sleeve"+s] = (S, groups(S, arm(s)))
mk["torso"] = (S, groups(S, lambda n: n in ("spine", "chest", "upper_chest", "hips"))); mk["cuffL"] = (C, groups(C, lambda n: n in ("forearm.L", "hand.L"))); mk["cuffR"] = (C, groups(C, lambda n: n in ("forearm.R", "hand.R")))
T = {n: n for n in [q for q in ("Char_Apron_Bib_Straps", "Char_Apron_Skirt", "Char_Skirt", "Char_Head", "Char_Hair_Sides", "Char_Hair_Bangs", "Char_Shirt_Collar", "Char_Belt", *["Char_" + q["name"] for q in M.ST.cfg("shells") if not q.get("arms")]) if q in D]}      # every garment, own ones too
def co(o, dg): e = o.evaluated_get(dg); me = e.to_mesh(); c = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", c); e.to_mesh_clear(); return c.reshape(-1, 3)
polys = {}
def tree(o, c, mask=None):
    k = (o.name, id(mask))
    if k not in polys: polys[k] = [tuple(p.vertices) for p in o.data.polygons if mask is None or all(mask[v] for v in p.vertices)]
    return BVHTree.FromPolygons([tuple(x) for x in c], polys[k])
def depth(P, t, own):
    w = 0
    if not own.overlap(t): return 0                          # surfaces that never cross are not clipping
    for p in P:
        h = t.find_nearest(Vector(p.tolist()), .03)
        if h[0] is not None and (Vector(p.tolist()) - h[0]).dot(h[1]) < 0: w = max(w, h[3])
        if h[0] is not None and (Vector(p.tolist()) - h[0]).dot(h[1]) < 0 and h[3] > .003 and os.environ.get("DBG"): print("! at", [round(x*1000) for x in p.tolist()], round(h[3]*1000, 1))
    return w*1000
def leg_side(o): gi = {g.index: (1 if g.name.endswith(".L") else -1) for g in o.vertex_groups if g.name.startswith(("thigh.", "shin.", "foot.", "toe."))}; w = np.array([sum(e.weight*gi.get(e.group, 0) for e in v.groups) for v in o.data.vertices]); return np.where(w > .5, 1, np.where(w < -.5, -1, 0))
LG = [(o, w > 0, w < 0) for o, w in ((o, leg_side(o)) for o in D if o.name in ("Char_Stockings", "Char_Body") or o.name[5:] in [q["name"] for q in M.ST.cfg("shells") if q.get("legs")])]; SH = D["Char_Shoes"]; ss = leg_side(SH); SL, SR = ss > 0, ss < 0; SC = M.SC; shoe = {}
def legs(dg):
    """smallest free space between the two legs (m) and whether they cross; the same for the shoes"""
    g = 9.; x = 0
    for o, L, R in LG:
        q = co(o, dg); TL, TR = tree(o, q, L), tree(o, q, R); x += len(TL.overlap(TR)); P = q[L & (q[:, 2] > .12*SC) & (q[:, 2] < .75*SC)][::3]
        for p in P:
            h = TR.find_nearest(Vector(p.tolist()), .05)
            if h[0] is not None: g = min(g, h[3])
    q = co(SH, dg); a, b = tree(SH, q, SL), tree(SH, q, SR); x += len(a.overlap(b)); return g, x, min(b.find_nearest(Vector(p.tolist()))[3] for p in q[SL][::4])
def skirt_and_floor(dg, c):
    """legs that come through the skirt, and shoes that sink into the floor (mm)"""
    w = 0; low = float(co(SH, dg)[:, 2].min())*1000
    if "Char_Skirt" in T:
        ts = tree(D["Char_Skirt"], c["Char_Skirt"]); hem = float(c["Char_Skirt"][:, 2].min())
        for o, L, R in LG:
            q = c[o.name] if o.name in c else co(o, dg)
            for m in (L, R):
                if not tree(o, q, m).overlap(ts): continue
                for p in q[m & (q[:, 2] > hem + .01) & (q[:, 2] < hem + .30)]:
                    h = ts.find_nearest(Vector(p.tolist()), .06)
                    if h[0] is not None and (Vector(p.tolist()) - h[0]).dot(h[1]) > 0: w = max(w, h[3]*1000)
    return round(w, 1), round(low, 1)
out = {}; foot = {}; gap = {}; knee = {}
for i in ids:
    M.use("FULL_"+M.full(i)); worst = {}; cross = 0; knees = (0, 0); floor = (0, 0); soft = {}; turn = {}; LAST = int(bpy.data.actions["FULL_"+M.full(i)].frame_end); FIRST = 1
    if len(a) > 2: FIRST, LAST = map(int, a[2].split("-"))           # a long scene is checked in pieces at the same time
    for f in range(FIRST, LAST + 1):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); c = {o.name: co(o, dg) for o in [B, S, C] + [D[n] for n in T]}; t = {n: tree(D[n], c[n]) for n in T}; pt = {k: c[o.name][m] for k, (o, m) in mk.items()}; tt = {k: tree(o, c[o.name], m) for k, (o, m) in mk.items()}
        for k_, v_ in SOFT.depth().items():
            if v_ > soft.get(k_, (0, 0))[0]: soft[k_] = (v_, f)
        for b_ in RG.evaluated_get(dg).pose.bones: turn.setdefault(b_.name, []).append(((b_.parent.matrix.inverted() @ b_.matrix) if b_.parent else b_.matrix).to_quaternion()[:])
        sk_, fl_ = skirt_and_floor(dg, c); knees = max(knees, (sk_, f)); floor = min(floor, (fl_, f)); g, x, sg_ = legs(dg); gap[i] = min(gap.get(i, 9), g); shoe[i] = min(shoe.get(i, 9), sg_); cross = max(cross, x)
        e_ = D["Char_Armature"].evaluated_get(dg).pose.bones; knee[i] = max(knee.get(i, -9), max(e_["shin."+s].matrix.translation.y - .5*(e_["thigh."+s].matrix.translation.y + e_["foot."+s].matrix.translation.y) for s in "LR"))
        def hit(k, n, d):                               # deepest point and its frame
            if d > worst.get(f"{k}>{n}", (0, 0))[0]: worst[f"{k}>{n}"] = (round(d, 1), f)
        for s, r in ("LR", "RL"):
            for n in T: hit("hand"+s, n, depth(pt["hand"+s], t[n], tt["hand"+s])); hit("sleeve"+s, n, depth(pt["sleeve"+s], t[n], tt["sleeve"+s])) if n != "Char_Shirt_Collar" else 0
            hit("hand"+s, "torso", depth(pt["hand"+s], tt["torso"], tt["hand"+s])); hit("sleeve"+s, "torso", depth(pt["sleeve"+s], tt["torso"], tt["sleeve"+s]))
            for n in ("sleeve"+r, "cuff"+r): hit("hand"+s, n, depth(pt["hand"+s], tt[n], tt["hand"+s]))
            hit("sleeve"+s, "sleeve"+r, depth(pt["sleeve"+s], tt["sleeve"+r], tt["sleeve"+s]))
        hit("handR", "handL", depth(pt["handR"], tt["handL"], tt["handR"])); e = D["Char_Armature"].evaluated_get(dg); q = np.array([e.pose.bones[b].matrix.translation[:] for b in ("foot.L", "foot.R", "toe.L", "toe.R")]); foot.setdefault(i, []).append(q)
    F = np.array(foot[i]); steps = M.CLIPS[i]["steps"]; loop = float(np.abs(F[0] - F[-1]).max()*1000); r = dict(clip={k: v for k, v in sorted(worst.items(), key=lambda x: -x[1][0]) if v[0] >= LIMIT}, foot_slide_mm=None if steps else round(float(np.abs(F - F[0]).max()*1000), 2), foot_loop_mm=round(loop, 2), leg_gap_mm=round(float(gap[i])*1000, 1), shoe_gap_mm=round(float(shoe[i])*1000, 1), leg_cross=cross, leg_through_skirt_mm=knees[0], lowest_shoe_mm=floor[0], knee_back_mm=round(float(knee[i])*1000, 1)); bad = []
    r["soft_mm"] = {k: v for k, v in soft.items() if v[0] > soft_clip.LIMIT}; r["jolt_deg"] = jolt(turn)
    r["jolt_deg"] = (r["jolt_deg"][0], r["jolt_deg"][1], r["jolt_deg"][2] + FIRST - 1)
    if r["soft_mm"]: bad.append("hair or skirt cut into the body: " + ", ".join(f"{k} {v[0]} mm at frame {v[1]}" for k, v in r["soft_mm"].items()))
    if r["jolt_deg"][0] > JOLT: bad.append(f"{r['jolt_deg'][1]} jumps {r['jolt_deg'][0]} degrees at frame {r['jolt_deg'][2]}")
    if r["clip"]: bad.append("surfaces cross: " + ", ".join(f"{k} {v[0]} mm at frame {v[1]}" for k, v in r["clip"].items()))
    if not steps and r["foot_slide_mm"] > .5: bad.append(f"the feet slide {r['foot_slide_mm']} mm")
    if loop > 1.5 and M.CLIPS[i].get("loop", True): bad.append("the feet do not return to the first frame")
    if cross: bad.append("the legs or the shoes cut into each other")
    elif r["leg_gap_mm"] < 3: bad.append(f"the legs come too close ({r['leg_gap_mm']} mm, at least 3)")
    if r["knee_back_mm"] > 2: bad.append("a knee bends backwards")
    if knees[0] > LIMIT: bad.append(f"a leg or hip cuts through the skirt at frame {knees[1]}")
    if floor[0] < -LIMIT: bad.append(f"a shoe sinks {-floor[0]} mm into the floor at frame {floor[1]}")
    r["ok"] = not bad; r["problems"] = bad; out[i] = r; print("!", "PASS" if r["ok"] else "FAIL", M.full(i), "; ".join(bad) or f"leg gap {r['leg_gap_mm']} mm, shoes {r['shoe_gap_mm']} mm, {'feet move as planned' if steps else 'feet still'}, largest jolt {r['jolt_deg'][0]} degrees, nothing crosses")
if len(a) > 1: os.makedirs(os.path.dirname(os.path.abspath(a[1])), exist_ok=True); json.dump(out, open(a[1], "w"), indent=1)
