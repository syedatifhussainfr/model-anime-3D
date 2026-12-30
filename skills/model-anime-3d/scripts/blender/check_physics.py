"""Checks the cloth and hair simulation stored in Character.blend: it moves, it comes to rest again, it keeps the modelled shape and stays outside the body.
blender -b out/Character.blend --python check_physics.py     (run.py build does this)   ->  <project>/compare/physics_check.json, physics.png"""
import bpy, json, os, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import settings as ST
O = bpy.data.objects; rig = O["Char_Armature"]; sc = bpy.context.scene; out = {}
STORED = {o.name: (m.point_cache.is_baked and not m.point_cache.is_outdated, m.point_cache.frame_start, m.point_cache.frame_end) for o in O for m in o.modifiers if m.type == 'CLOTH'}        # read before this test touches anything
def note(n, ok, t): out[n] = dict(ok=bool(ok), text=t); print("!", "PASS" if ok else "FAIL", n, "-", t)
for o in O:
    for m in o.modifiers:
        if m.type == 'SOLIDIFY': m.show_viewport = False
CH = {}
for b in rig.pose.bones:
    if any(c.type == 'DAMPED_TRACK' and c.name == "Physics" for c in b.constraints): CH.setdefault(b.name.split("_")[0], []).append(b.name)
def anchor(n, k):          # the body bone the chain hangs on: movement is measured against it, so that turning the body does not count as swinging
    b = rig.pose.bones[n]
    while b.parent and b.name.startswith(k): b = b.parent
    return b.name
AN = {n: anchor(n, k) for k, v in CH.items() for n in v}
def tails(): e = rig.evaluated_get(bpy.context.evaluated_depsgraph_get()).pose.bones; return {k: np.array([(e[AN[n]].matrix.inverted() @ e[n].tail)[:] for n in v])*1000 for k, v in CH.items()}
def swing(P, still): return {k: float(np.linalg.norm(P[k] - still[k], axis=1).max()) for k in P}
def mesh(n):
    e = O[n].evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); c = np.array([v.co[:] for v in me.vertices]); f = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear(); return c, f
a = rig.animation_data.action; f0, f1 = sc.frame_start, sc.frame_end
rig["Physics"] = 0.; rig.update_tag(); sc.frame_set(1); REST = tails(); rig["Physics"] = 1.; rig.update_tag(); sc.frame_set(1); P = [tails()]; START = P[0]
for f in range(2, f1 + 1): sc.frame_set(f); P.append(tails())
move = {k: max(swing(p, START)[k] for p in P) for k in CH}; still = swing(P[-1], P[-6]); sag = swing(P[-1], REST)
fmt = lambda d: ", ".join(f"{k} {v:.1f} mm" for k, v in d.items())
bad = [k for p in P for k in p if not np.isfinite(p[k]).all()]
note("simulation is stable", not bad and max(move.values()) < 400, "no invalid positions" if not bad else str(set(bad)))
note("every part moves", min(move.values()) > 2, "largest swing: " + fmt(move))
if a and a.name == "Physics_Test": note("comes to rest", max(still.values()) < 3, "movement in the last 5 frames: " + fmt(still)); note("keeps the modelled shape at rest", max(sag.values()) < 15, "difference from the model: " + fmt(sag))
C = os.path.join(ST.PROJECT, "compare", "_soft_clips.json"); clips = json.load(open(C)) if os.path.exists(C) else {}
import soft_clip
for n, w in clips.items(): b_ = {k: v for k, v in w.items() if v[0] > soft_clip.LIMIT}; note(f"hair and skirt outside the body, {n}", not b_, "; ".join(f"{k} {v[0]} mm at frame {v[1]}" for k, v in b_.items()) or f"deepest {max([v[0] for v in w.values()] or [0]):.1f} mm, allowed {soft_clip.LIMIT:.0f}")
if a: old = [n for n, (ok, s0, s1) in STORED.items() if not ok or s0 > f0 or s1 < f1]; note("stored simulation is complete", bool(STORED) and not old, f"{len(STORED)} simulations stored for every frame of {a.name}" if not old else f"missing or older than the movement: {', '.join(old)}")
if "Char_Trousers" in O and "cuff" in CH:
    g = {i.index: (1 if i.name.endswith(".L") else -1) for i in O["Char_Trousers"].vertex_groups if i.name.startswith(("shin.", "cuff_"))}; worst = 0; gone = 0; wf = 0
    for f in range(1, f1 + 1, 3):
        sc.frame_set(f); c, F = mesh("Char_Trousers")
        if f == 1: e = O["Char_Trousers"].evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); s = np.array([sum(w.weight*g.get(w.group, 0) for w in v.groups) for v in e.vertices]); fl = [q for q in F if all(s[i] > .5 for i in q)]; fr = [q for q in F if all(s[i] < -.5 for i in q)]
        t = [BVHTree.FromPolygons([tuple(x) for x in c], q) for q in (fl, fr)]; n = len(t[0].overlap(t[1])); worst = max(worst, n)
        hc, hF = mesh("Char_Hoodie") if "Char_Hoodie" in O else (None, None)
        if hc is not None: k = len(BVHTree.FromPolygons([tuple(x) for x in hc], hF).overlap(BVHTree.FromPolygons([tuple(x) for x in c], F))); base = k if f == 1 else base; gone, wf = (k - base, f) if k - base > gone else (gone, wf)
    note("trouser legs stay apart", worst == 0, f"{worst} crossing faces"); note("hoodie stays outside the trousers", gone <= 0, f"{gone} new crossing faces" + (f" at frame {wf}" if gone > 0 else ""))
d = os.path.join(ST.PROJECT, "compare"); json.dump(out, open(os.path.join(d, "physics_check.json"), "w"), indent=1); print("! PHYSICS", "PASS" if all(v["ok"] for v in out.values()) else "FAIL")
sc.camera = O["Cam_Front"]; sc.render.resolution_x, sc.render.resolution_y = 600, 800
for o in O:
    for m in o.modifiers:
        if m.type == 'SOLIDIFY': m.show_viewport = True
T = []
for f in ([1, 18, 34, 70] if a and a.name == "Physics_Test" else np.linspace(1, f1, 4).astype(int).tolist()): sc.frame_set(f); p = os.path.join(d, f"_ph{f}.png"); sc.render.filepath = p; sc.render.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True); T.append(p)
A = []
for p in T: i = bpy.data.images.load(p); q = np.empty(i.size[0]*i.size[1]*4, np.float32); i.pixels.foreach_get(q); A.append(q.reshape(i.size[1], i.size[0], 4)); os.remove(p)
q = np.concatenate(A, 1); i = bpy.data.images.new("ph", q.shape[1], q.shape[0]); i.pixels.foreach_set(q.ravel()); i.filepath_raw = os.path.join(d, "physics.png"); i.file_format = 'PNG'; i.save()
