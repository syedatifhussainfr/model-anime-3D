"""Opens the Unity FBX again in an empty scene and checks it: size, Humanoid bones, weights, textures, blend shapes; bends it once and draws it.   ->  <project>/compare/unity_check.json, unity.png"""
import bpy, glob, json, math, os, sys
import numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import settings as ST, pictures as P
f = glob.glob(os.path.join(ST.PROJECT, "out", "unity", "*.fbx"))[0]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f); out = {}
def note(n, ok, t): out[n] = dict(ok=bool(ok), text=t); print("!", "PASS" if ok else "FAIL", n, "-", t)
A = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); M = [o for o in bpy.data.objects if o.type == 'MESH']; W = [np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]) for o in M]; lo, hi = min(w[:, 2].min() for w in W), max(w[:, 2].max() for w in W)
note("real size", abs((hi - lo)/ST.HEIGHT - 1) < .06 and abs(lo) < .01, f"{hi - lo:.2f} m tall, feet at {lo:.3f}")
need = ["Hips", "Spine", "Chest", "Neck", "Head"] + [s + b for s in ("Left", "Right") for b in ("Shoulder", "UpperArm", "LowerArm", "Hand", "UpperLeg", "LowerLeg", "Foot", "Toes", "ThumbProximal", "IndexProximal", "MiddleProximal", "RingProximal", "LittleProximal")]; miss = [b for b in need if b not in A.data.bones]
note("Humanoid bones", not miss, f"{len(A.data.bones)} bones, all {len(need)} needed ones found" if not miss else "missing: " + ", ".join(miss))
bw = lambda n: (A.matrix_world @ A.data.bones[n].head_local, A.matrix_world @ A.data.bones[n].tail_local); t = [abs(math.degrees(math.asin(np.clip((bw(s + "LowerArm")[0] - bw(s + "UpperArm")[0]).normalized().z, -1, 1)))) for s in ("Left", "Right")]; note("arms in T-pose", max(t) < 12, f"{max(t):.1f} degrees away from level"); note("left is left", bw("LeftHand")[0].x > 0 > bw("RightHand")[0].x, "character faces forward")
c = max(sum(g.weight > 1e-4 for g in v.groups) for o in M for v in o.data.vertices); s = min(sum(g.weight for g in v.groups) for o in M for v in o.data.vertices); note("weights", c <= 4 and s > .98, f"at most {c} bones per point, smallest sum {s:.2f}")
bad = sorted({i.name for i in bpy.data.images if i.source == 'FILE' and not i.has_data and not os.path.exists(bpy.path.abspath(i.filepath))}); note("textures found", not bad and any(i.source == 'FILE' for i in bpy.data.images), f"{sum(i.source == 'FILE' for i in bpy.data.images)} pictures" if not bad else "missing: " + ", ".join(bad))
k = sorted({b.name for o in M if o.data.shape_keys for b in o.data.shape_keys.key_blocks[1:]}); note("face shapes", len(k) >= 3, ", ".join(k)); tri = sum(len(p.vertices) - 2 for o in M for p in o.data.polygons); note("light enough for a game", tri < ST.cfg('unity.most_triangles'), f"{tri} triangles in {len(M)} meshes")
# ---------- pictures: rest pose, open mouth with one eye shut, bent pose
sc = bpy.context.scene; wd = bpy.data.worlds.new("W"); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); sc.view_settings.view_transform = 'Standard'
for m in bpy.data.materials:                        # flat colours, outline seen from behind only: like a toon shader in the engine
    N, L = m.node_tree.nodes, m.node_tree.links; b = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None)
    if not b: continue
    e = N.new('ShaderNodeEmission'); l = b.inputs['Base Color'].links
    if l: L.new(l[0].from_socket, e.inputs[0])
    else: e.inputs[0].default_value = b.inputs['Base Color'].default_value
    L.new(e.outputs[0], next(n for n in N if n.type == 'OUTPUT_MATERIAL').inputs[0]); m.use_backface_culling = m.name.startswith("Outline")
H = ST.HEIGHT; cam = bpy.data.objects.new("C", bpy.data.cameras.new("C")); sc.collection.objects.link(cam); cam.data.type = 'ORTHO'; sc.camera = cam; r = sc.render; r.resolution_percentage = 100; r.image_settings.file_format = 'PNG'; D = os.path.join(ST.PROJECT, "compare"); os.makedirs(D, exist_ok=True)
def shot(a, z, size, w, h):
    a = math.radians(a); t = Vector((0, 0, z*H)); cam.location = t + Vector((math.sin(a), -math.cos(a), 0))*4; cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = size*H*max(w, h)/h; r.resolution_x, r.resolution_y = w, h; r.filepath = os.path.join(D, "_u.png"); bpy.ops.render.render(write_still=True); return P.load(r.filepath)
R = [shot(0, .5, 1.1, 640, 640), shot(35, .9, .27, 640, 640), shot(180, .9, .27, 640, 640)]
def mouth(v):
    for o in M:
        for kb in (o.data.shape_keys.key_blocks if o.data.shape_keys else []):
            if kb.name in ("Mouth_A", "Blink_L"): kb.value = v
mouth(1.); R.append(shot(0, .895, .15, 640, 640)); mouth(0.)
def turn(b, ax, deg): p = A.pose.bones[b]; q = (A.matrix_world.to_3x3() @ p.bone.matrix_local.to_3x3()).normalized(); p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = (q.inverted() @ Matrix.Rotation(math.radians(deg), 3, ax) @ q).to_quaternion()
for b, ax, g in (("LeftUpperArm", 'Y', 60), ("RightUpperArm", 'Y', 35), ("LeftLowerArm", 'Z', -50), ("Head", 'Z', 20), ("LeftUpperLeg", 'X', -35), ("LeftLowerLeg", 'X', 45), ("RightUpperLeg", 'X', 12)): turn(b, ax, g)
bpy.context.view_layer.update(); R.append(shot(25, .5, 1.1, 640, 640)); P.save(np.concatenate([np.asarray(q)[..., :3] for q in R], 1), os.path.join(D, "unity.png")); os.remove(os.path.join(D, "_u.png"))
json.dump(out, open(os.path.join(D, "unity_check.json"), "w"), indent=1); print("! UNITY", "PASS" if all(v["ok"] for v in out.values()) else "FAIL")
