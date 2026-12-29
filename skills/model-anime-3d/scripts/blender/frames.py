"""The 12 reference frames of an animation.
blender -b library/Animation_Master.blend --python frames.py -- DRAW|LINES|COMPARE <clip id>
DRAW     no pictures from the user: draws 12 simple reference frames from the pose numbers, to agree on the movement before it is built
LINES    lays the arms of the pose numbers over the reference frames (red upper arm, green forearm, blue hand), to correct the numbers
COMPARE  renders the 12 key frames of the finished clip: reference | model | 50 % overlay | outline map (red reference, blue model, black both)
Reference frames: <project>/animations/<clip id>_reference/01 ... 12 (.png .jpg .webp), full body, front view, same framing in all twelve."""
import bpy, glob, json, math, os, sys
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import motion as M, pictures as P
ST = M.ST; mode, ID = sys.argv[sys.argv.index("--")+1:][:2]; W, H, S, GY, AX = 560, 840, .8, 805, 280      # picture size, pixels per model unit, ground line, body axis
if ID not in M.CLIPS: raise SystemExit(f"! ERROR no animation '{ID}'. There are: {', '.join(M.CLIPS)}")
C = M.CLIPS[ID]; RD = os.path.join(ST.PROJECT, "animations", ID + "_reference"); OUT = os.path.join(ST.LIB, "checks"); KF = M.KEYF; rig = M.Rig(); UN = M.UN; BG = np.array(ST.rgb(ST.cfg('reference.background')))
yy, xx = np.mgrid[0:H, 0:W] + .5; px = lambda v: np.array((AX + v[0]/UN*S, GY - v[2]/UN*S))     # frontal picture: the character's left is on the right side
def seg(a, b, ra, rb):
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; t = np.clip(((xx - a[0])*d[0] + (yy - a[1])*d[1])/max(d @ d, 1e-6), 0, 1); return np.hypot(xx - a[0] - t*d[0], yy - a[1] - t*d[1]) - (ra + (rb - ra)*t)
def ell(c, rx, ry, rot=0): r = math.radians(rot); u, v = xx - c[0], yy - c[1]; u, v = u*math.cos(r) + v*math.sin(r), -u*math.sin(r) + v*math.cos(r); return (np.hypot(u/rx, v/ry) - 1)*min(rx, ry)
def put(I, d, col, line=1.6):
    k = np.clip(.5 - d, 0, 1)[..., None]; I[:] = I*(1 - k) + np.array(ST.rgb(col))*k
    if line: k = np.clip(line/2 + .5 - np.abs(d), 0, 1)[..., None]; I[:] = I*(1 - k) + np.array(ST.rgb(ST.PAL['outline']))*k
def joints(f):
    """shoulder, elbow, wrist, finger tip of both arms and the head, exactly as the pose numbers say"""
    _, loc, T = M.pose_body(rig, ID, f); J = {}
    for sd in "LR": So = M.Solver(rig, sd); sh = M.shoulder(rig, T, sd); e, w, dh = So.points(sh, M.base_angles(ID, f, sd, M.A[ID][sd]["p"])); J[sd] = [px(sh), px(e), px(w), px(w + dh*.128)]
    R, p = T["head"]; J["head"] = px(p + R @ Vector((0, 0, .105))); J["neck"] = px(p); J["hips"] = px(T["hips"][1]); return J
def ctrl(f): F, V, E = M.face_curves(ID); return {k: float(np.interp(f, [q[0] for q in kv], [q[1] for q in kv])) for D in (F, V, E) for k, kv in D.items()}
def draw(f):
    I = np.ones((H, W, 3))*BG; J = joints(f); PL = ST.PAL; sk, hr, top = PL['skin'], PL['hair'], PL['shirt']; low = PL['skirt'] if ST.part('skirt') else (ST.cfg('shells') or [dict(color=PL['shirt'])])[0]["color"]; h = J["hips"]; roll = M.MOTION[ID]["poses"][f-1]["headRoll"]; hd = J["head"]
    put(I, ell(hd + (0, 6), 74, 80, roll), hr)
    for sd, sg in (("L", 1), ("R", -1)):
        ft = M.MOTION[ID]["poses"][f-1]["foot"+sd]; a = np.array((AX + sg*(29 + ft[2])*S, GY - (62 + ft[1])*S)); k = ((h + (sg*30*S, 0)) + a)/2; put(I, np.minimum(seg(h + (sg*30*S, 0), k, 30, 23), seg(k, a, 23, 14)), PL['socks'] if ST.part('socks') else low); put(I, seg(a + (0, 16), a + (sg*2, 38), 17, 19), PL['shoes'])
    t = J["neck"]; bd = np.minimum(seg(t + (-30, 24), t + (30, 24), 15, 15), seg(t + (0, 40), h - (0, 45), 47, 36))
    if ST.part('skirt'): hem = GY - ST.cfg('skirt.bone_heights')[-1]*S; q = np.clip((yy - (h[1] - 60))/(hem - h[1] + 60), 0, 1); hw = 38 + 70*q; put(I, np.maximum(np.abs(xx - h[0]) - hw, np.maximum(h[1] - 60 - yy, yy - hem)), low)
    else: put(I, seg(h - (18, 30), h + (18, -30), 32, 32), low)
    put(I, bd, top); put(I, seg(t - (0, 6), t + (0, 8), 13, 14), sk)
    put(I, ell(hd + (0, 14), 45, 54, roll), sk); a = math.radians(roll); rot = lambda x, y: hd + (x*math.cos(a) - y*math.sin(a), x*math.sin(a) + y*math.cos(a)); c = ctrl(f); g = lambda *k: max([c.get(q, 0) for q in k] + [0])
    for x, s in ((21, "L"), (-21, "R")):
        o = 1 - max(g("Blink_"+s), g("Lid_Happy_"+s)); e = rot(x, 17)
        if o > .3: put(I, ell(e, 8, 10*o + 2*g("Lid_Wide_"+s), roll), '#FFFFFF', 1.4); put(I, ell(e, 5, 7*o, roll), PL.get('iris', '#40302A'), 0)
        else: put(I, seg(rot(x - 8, 18), rot(x + 8, 18), 1.2, 1.2), PL['outline'], 0)
        b = -3*g("Brow_Raise_"+s) + 4*g("Brow_Down_"+s); put(I, seg(rot(x - 8*np.sign(x), 1 + b - 4*g("Brow_InnerUp_"+s)), rot(x + 9*np.sign(x), 1 + b/2 + 2*g("Brow_InnerUp_"+s)), 1.1, .8), hr, 0)
    op = g("Open_Smile", "Vis_AH", "Mouth_Round", "Vis_OH", "Vis_L", "Mouth_A"); n = g("Mouth_Round", "Vis_OH", "Vis_OO"); sm = g("Smile", "Open_Smile") - g("Frown"); m = rot(0, 48)
    if op > .15: put(I, ell(m, 9 - 4*n, 3 + 7*op, roll), '#8E3440', 1.4)
    else: [put(I, seg(rot(x0, 48 - sm*4*(x0/8)**2), rot(x0 + 4, 48 - sm*4*((x0 + 4)/8)**2), 1, 1), PL['outline'], 0) for x0 in (-8, -4, 0, 4)]
    put(I, np.maximum(ell(hd + (0, 6), 74, 80, roll), yy - hd[1] + 14 - 6*np.cos((xx - hd[0])/9)), hr, 0)
    for sd in "RL": q = J[sd]; put(I, np.minimum(seg(q[0], q[1], 19, 16), seg(q[1], q[2], 16, 13)), top); put(I, seg(q[2], q[3], 10, 6), sk)
    return I
def frame(n):
    for e in ("png", "jpg", "jpeg", "webp"):
        for p in (f"{n:02d}", str(n)):
            q = os.path.join(RD, f"{p}.{e}")
            if os.path.exists(q): return q
def references():
    """all twelve at the scale of the model: same scale and position for every frame, so real movement stays visible"""
    F = [frame(n) for n in range(1, 13)]; miss = [n for n, p in enumerate(F, 1) if not p]
    if miss: raise SystemExit(f"! ERROR reference frames missing: {miss}. Expected 01.png ... 12.png in {RD}")
    A = [P.load(p) for p in F]; bg = np.median(np.concatenate([A[0][:8, :8, :3].reshape(-1, 3), A[0][:8, -8:, :3].reshape(-1, 3)]), 0); fr = C.get("framing")
    if not fr: O = ~P.outside(A[0], bg); ys = np.nonzero(O.sum(1) > 2)[0]; y1 = ys.max(); foot = np.nonzero(O[int(y1 - .06*np.ptp(ys)):y1 + 1].any(0))[0]; ax = float(foot.min() + foot.max())/2; O = ~P.figure(~O, ax); ys = np.nonzero(O.any(1))[0]; fr = dict(top=int(ys.min()), ground=int(ys.max()), axis_x=ax)
    k = (fr["ground"] - fr["top"])/HEIGHT; out = []                       # reference pixels per model unit
    for a in A:
        if a.shape[2] > 3: a = a.copy(); a[..., :3] = a[..., :3]*a[..., 3:] + bg*(1 - a[..., 3:])
        w, h = W/S*k, H/S*k; x0, y0 = fr["axis_x"] - AX/S*k, fr["ground"] - GY/S*k; pad = int(max(0, -x0, -y0, x0 + w - a.shape[1], y0 + h - a.shape[0])) + 2; b = np.ones((a.shape[0] + 2*pad, a.shape[1] + 2*pad, 3), np.float32)*bg.astype(np.float32); b[pad:-pad, pad:-pad] = a[..., :3]; out.append(P.crop(b, x0 + pad, y0 + pad, w, h, W, H))
    return out, bg
V = rig.verts([o.name for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith("Char_") and o.visible_get()]); HEIGHT = float(np.ptp(V[:, 2]))/UN
def grid(cells, cols=6): cells = cells + [np.ones_like(cells[0])]*(-len(cells) % cols); return np.concatenate([np.concatenate(cells[i:i+cols], 1) for i in range(0, len(cells), cols)], 0)
if mode == "DRAW":
    if frame(1): raise SystemExit(f"! ERROR {RD} already holds reference frames; nothing was overwritten")
    os.makedirs(RD, exist_ok=True); F = [draw(f) for f in KF]; [P.save(I, os.path.join(RD, f"{n:02d}.png")) for n, I in enumerate(F, 1)]; P.save(grid([P.shrink(I, 500) for I in F]), os.path.join(OUT, ID + "_storyboard.png")); json.dump({"drawn": True}, open(os.path.join(RD, "drawn.json"), "w")); print("! 12 reference frames drawn:", RD, "\n! storyboard:", os.path.join(OUT, ID + "_storyboard.png"))
elif mode == "LINES":
    F, _ = references(); cells = []
    for I, f in zip(F, KF):
        I = I[..., :3].astype(float).copy(); J = joints(f)
        for sd in "LR":
            for a, b, c in zip(J[sd][:-1], J[sd][1:], ('#E01818', '#12A050', '#1848E0')): put(I, seg(a, b, 2.5, 2.5), c, 0)
            put(I, ell(J[sd][0], 5, 5), '#FFE000')
        cells.append(P.shrink(I[30:], 620))
    P.save(grid(cells), os.path.join(OUT, ID + "_lines.png")); print("! pose lines over the reference:", os.path.join(OUT, ID + "_lines.png"))
else:
    F, bg = references(); sc = bpy.context.scene; r = sc.render; M.use("FULL_" + M.full(ID)); ob = rig.ob; r.film_transparent = True; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
    c = bpy.data.objects.new("Frames", bpy.data.cameras.new("Frames")); sc.collection.objects.link(c); c.data.type = 'ORTHO'; c.data.ortho_scale = max(W, H)/S*UN*M.SC; c.rotation_euler = (math.pi/2, 0, 0); c.location = ((W/2 - AX)/S*UN*M.SC, -4, (GY - H/2)/S*UN*M.SC); sc.camera = c; rows, rep, bad = [], [], []; os.makedirs(OUT, exist_ok=True)
    def ang(sd, bn, tn, e):
        v = e[tn].matrix.translation - e[bn].matrix.translation if tn else e[bn].tail - e[bn].head; return math.degrees(math.atan2(v.x*(1 if sd == "L" else -1), -v.z)), math.hypot(v.x, v.z)/v.length
    drawn = os.path.exists(os.path.join(RD, "drawn.json"))
    for n, (R, f) in enumerate(zip(F, KF), 1):
        sc.frame_set(f); p = os.path.join(OUT, f"_{ID}.png"); r.filepath = p; bpy.ops.render.render(write_still=True); m = P.load(p); os.remove(p); m = m[..., :3]*m[..., 3:] + bg*(1 - m[..., 3:]); R = R[..., :3]; OR, OM = P.figure(P.outside(R, bg), AX), P.figure(P.outside(m, bg), AX); e1, e2 = P.edge(OR), P.edge(OM); L = np.ones((H, W, 3), np.float32); a, b = P.dilate(e1, 2), P.dilate(e2, 2); L[a] = [.92, .1, .1]; L[b] = [.1, .35, .95]; L[a & b] = 0
        def far(x, y):
            k = KDTree(int(y.sum())); [k.insert((*q, 0), i) for i, q in enumerate(np.argwhere(y))]; k.balance(); return np.array([k.find((*q, 0))[2] for q in np.argwhere(x)[::2]])/S
        gp = round(float((far(e1, e2).mean() + far(e2, e1).mean())/2), 1); pose = C["poses"][n-1]; dev = {}; e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).pose.bones
        for sd, s in (("R", "right"), ("L", "left")):
            for j, (bn, tn, lim) in enumerate((("upper_arm.", "forearm.", 20), ("forearm.", "hand.", 15), ("hand.", None, 30))):
                g, flat = ang(sd, bn + sd, tn and tn + sd, e); d = abs((g - pose[s][j] + 180) % 360 - 180); key = f"{s} {('upper arm', 'forearm', 'hand')[j]}"
                if flat > .5: dev[key] = round(d, 1)                      # a limb that points at the camera has no angle in the picture
                if flat > .5 and d > lim: bad.append(f"frame {n}: the {key} is {d:.0f} degrees away from the pose")
        rep.append(dict(frame=n, outline_gap=gp, angles=dev)); bar = np.ones((H, 4, 3))*.5; rows.append(P.shrink(np.concatenate([R, bar, m, bar, (R + m)/2, bar, L], 1), 560))
    G = [q["outline_gap"] for q in rep]; lim = float(C.get("outline_tolerance", 12)); far_ = [q["frame"] for q in rep if q["outline_gap"] > lim]
    if far_ and not drawn: bad.append(f"the outline is more than {lim:g} units away from the reference in frames {far_}")
    ok = not bad; json.dump(dict(ok=ok, problems=bad, frames=rep), open(os.path.join(OUT, ID + "_frames.json"), "w"), indent=1)
    for k in (0, 6): P.save(grid(rows[k:k+6], 2), os.path.join(OUT, f"{ID}_frames_{k+1:02d}-{k+6:02d}.png"))
    print("!", "PASS" if ok else "FAIL", M.full(ID), "outline gap per frame:", G, "(own drawing: only the angles count)" if drawn else ""); [print("!      -", b) for b in bad]; print("! pictures:", OUT)
