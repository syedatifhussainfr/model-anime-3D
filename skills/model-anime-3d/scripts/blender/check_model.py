"""Checks of the finished model that do not need the drawing: legs, feet, knees, weights, textures, shape keys.
blender -b <file>.blend --python check_model.py        (run.py check-model does this)   ->  <project>/compare/model_check.json"""
import bpy, json, math, os, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import settings as ST
from face_geometry import K
O = bpy.data.objects; rig = O["Char_Armature"]; sc = bpy.context.scene; out = {}
def note(name, ok, text): out[name] = dict(ok=bool(ok), text=text); print("!", "PASS" if ok else "FAIL", name, "-", text)
for o in O:
    for m in o.modifiers:
        if m.type in ('SOLIDIFY', 'CLOTH'): m.show_viewport = False
LEG = ("thigh.", "shin.", "foot.", "toe.")
def sides(o):
    """+1 left leg, -1 right leg, 0 rest, per vertex of the evaluated mesh"""
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh(); g = {i.index: (1 if i.name.endswith(".L") else -1) for i in o.vertex_groups if i.name.startswith(LEG)}; s = np.array([sum(w.weight*g.get(w.group, 0) for w in v.groups) for v in me.vertices]); c = np.empty(len(me.vertices)*3); me.vertices.foreach_get("co", c); c = c.reshape(-1, 3); f = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear(); return c, np.where(s > .5, 1, np.where(s < -.5, -1, 0)), f
LEGS = [o for o in O if o.type == 'MESH' and (o.name in ("Char_Stockings", "Char_Body", "Char_Trousers") or o.name.startswith("Char_") and any(q["name"] == o.name[5:] and q.get("legs") for q in ST.cfg('shells')))]
def leg_gap():
    """smallest free space between the legs from the ankle to the upper thigh, and whether the surfaces cross"""
    g = 9.; cross = 0
    for o in LEGS:
        c, s, f = sides(o); L, R_ = s > 0, s < 0
        for z in np.arange(110, 440, 12)*K:
            a, b = c[L & (abs(c[:, 2] - z) < .010)], c[R_ & (abs(c[:, 2] - z) < .010)]
            if len(a) and len(b): g = min(g, a[:, 0].min() - b[:, 0].max())
        t = [BVHTree.FromPolygons([tuple(x) for x in c], [q for q in f if all(m[i] for i in q)]) for m in (L, R_)]; cross += len(t[0].overlap(t[1]))
    return g*1000, cross
def feet():
    o = O["Char_Shoes"]; c, s, f = sides(o); t = [BVHTree.FromPolygons([tuple(x) for x in c], [q for q in f if all(m[i] for i in q)]) for m in (s > 0, s < 0)]; return min(t[1].find_nearest(Vector(p))[3] for p in c[s > 0])*1000, len(t[0].overlap(t[1])), c
ad = rig.animation_data
if ad: ad.action = None; [setattr(t, "mute", True) for t in ad.nla_tracks]
def zero():
    for b in rig.pose.bones: b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0)
    for k in list(rig.keys()):
        if isinstance(rig[k], float): rig[k] = 0.
    rig.update_tag(); bpy.context.view_layer.update()
zero(); g, x = leg_gap(); note("legs separate, standing", g > 3 and x == 0, f"smallest gap {g:.1f} mm, {x} crossing faces")
g, x, c0 = feet(); note("feet do not collide, standing", x == 0 and g > .5, f"gap between the shoes {g:.1f} mm, {x} crossing faces")
note("shoes on the ground", abs(c0[:, 2].min()) < .004, f"lowest point {c0[:, 2].min()*1000:.1f} mm")
top = max(float(np.array([(o.matrix_world @ v.co).z for v in o.data.vertices]).max()) for o in O if o.type == 'MESH' and o.name.startswith("Char_") and len(o.data.vertices)); note("real height", -.02 < top/ST.HEIGHT - 1 < (.05 if not ST.part("cap") else .12), f"{top:.2f} m with loose strands, asked for {ST.HEIGHT:.2f} m")
# knees bent with planted feet: the case that hid the back-to-front legs while the straight pose looked fine
P0 = {b: rig.pose.bones[b].matrix.copy() for b in ("foot.L", "foot.R")}; rig["Leg_IK"] = 1.; worst, back, drift, tilt, cr = 9e9, -9, 0, 0, 0
for d in (.01, .03, .06, .10):
    b = rig.pose.bones["hips"]; b.location = b.bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, -d*K/.0017))
    for s in "LR": rig.pose.bones["shin." + s].rotation_quaternion = (.99144, -.13053, 0, 0)
    rig.update_tag(); bpy.context.view_layer.update(); g, x = leg_gap(); worst = min(worst, g); cr += x + feet()[1]; pb = rig.evaluated_get(bpy.context.evaluated_depsgraph_get()).pose.bones
    for s in "LR":
        k, h, a = [pb[n + s].matrix.translation for n in ("shin.", "thigh.", "foot.")]; back = max(back, (k.y - (h.y + a.y)/2)*1000); m = pb["foot." + s].matrix; drift = max(drift, (m.translation - P0["foot." + s].translation).length*1000); tilt = max(tilt, math.degrees(m.to_quaternion().rotation_difference(P0["foot." + s].to_quaternion()).angle))
tilt = min(tilt, 360 - tilt)
note("legs separate, knees bent", worst > 3 and cr == 0, f"smallest gap {worst:.1f} mm, {cr} crossing faces"); note("knees bend forward", back < 0, f"knee lies {-back:.0f} mm or more in front of the hip-ankle line"); note("planted feet stay", drift < .5 and tilt < .5, f"drift {drift:.2f} mm, tilt {tilt:.2f} degrees")
zero(); bad = [(o.name, sum(1 for v in o.data.vertices if not v.groups)) for o in O if o.type == 'MESH' and o.name.startswith("Char_") and any(m.type == 'ARMATURE' for m in o.modifiers)]; bad = [b for b in bad if b[1]]; note("every point follows a bone", not bad, "no loose points" if not bad else str(bad))
nan = [o.name for o in O if o.type == 'MESH' and not np.isfinite(np.array([v.co[:] for v in o.data.vertices])).all()]; note("clean geometry", not nan, "no invalid points" if not nan else str(nan))
miss = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file and not os.path.exists(bpy.path.abspath(i.filepath))]; note("textures present", not miss, f"{sum(1 for i in bpy.data.images if i.size[0])} pictures packed" if not miss else str(miss))
h = O["Char_Head"].data.shape_keys; note("face controls present", h and len(h.key_blocks) > 5, f"{len(h.key_blocks) - 1 if h else 0} shapes on the head")
d = os.path.join(ST.PROJECT, "compare"); os.makedirs(d, exist_ok=True); json.dump(out, open(os.path.join(d, "model_check.json"), "w"), indent=1); print("! MODEL", "PASS" if all(v["ok"] for v in out.values()) else "FAIL")
