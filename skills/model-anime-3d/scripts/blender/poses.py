"""Bends the finished model like an animation would and draws it: hands, elbows, shoulders, hips and knees.   ->  <project>/compare/poses.png
Skin through cloth, thin hips, balloon sleeves and stiff hands show up here and nowhere else."""
import bpy, math, os, sys
import numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import settings as ST, pictures as P
sc = bpy.context.scene; R = bpy.data.objects["Char_Armature"]; H = ST.HEIGHT
if R.animation_data: R.animation_data.action = None
for k in ("Physics", "Leg_IK", "Arm_IK"):
    if k in R: R[k] = 0.
R.data.pose_position = 'POSE'; R.update_tag()
def aim(b, d):
    """turns a bone so that it points in the direction d (character's left, forward = -Y, up)"""
    p = R.pose.bones[b]; bpy.context.view_layer.update(); m = p.matrix.copy(); q = (p.tail - p.head).rotation_difference(Vector(d)); h = Matrix.Translation(p.head); p.matrix = h @ q.to_matrix().to_4x4() @ h.inverted() @ m; bpy.context.view_layer.update()
def curl(s, deg):
    """closes the fingers towards the palm"""
    for f in ("index", "middle", "ring", "pinky"):
        for i in (1, 2, 3):
            p = R.pose.bones[f"{f}_{i}.{s}"]; bpy.context.view_layer.update(); d = (p.tail - p.head).normalized(); side = (R.pose.bones["index_1." + s].head - R.pose.bones["pinky_1." + s].head).normalized(); ax = side if s == "L" else -side; h = Matrix.Translation(p.head); m = p.matrix.copy(); p.matrix = h @ Matrix.Rotation(math.radians(deg), 4, ax) @ h.inverted() @ m
    bpy.context.view_layer.update()
DOWN = {"upper_arm.L": (.3, 0, -1), "upper_arm.R": (-.3, 0, -1), "forearm.L": (.2, -.1, -1), "forearm.R": (-.2, -.1, -1)}
POSES = {"stand": DOWN, "elbow": {"upper_arm.L": (.3, 0, -1), "forearm.L": (.0, -1, .1), "upper_arm.R": (-.4, -.1, -1), "forearm.R": (.2, -1, -.6)},
         "step": {**DOWN, "thigh.L": (.05, -1, -.35), "shin.L": (.05, .1, -1), "thigh.R": (-.05, .4, -1), "shin.R": (-.05, .8, -1)},
         "sit": {**DOWN, "thigh.L": (.05, -1, 0), "shin.L": (0, 0, -1), "thigh.R": (-.05, -1, 0), "shin.R": (0, 0, -1)},
         "squat": {**DOWN, "thigh.L": (.05, -1, -.7), "shin.L": (.03, .8, -1), "thigh.R": (-.05, -1, -.7), "shin.R": (-.03, .8, -1)}}
cam = bpy.data.objects.new("PoseCam", bpy.data.cameras.new("PoseCam")); sc.collection.objects.link(cam); cam.data.type = 'ORTHO'; sc.camera = cam; r = sc.render; N = 420; r.resolution_x = r.resolution_y = N; r.resolution_percentage = 100; r.image_settings.file_format = 'PNG'; sc.eevee.taa_render_samples = 8; D = os.path.join(ST.PROJECT, "compare"); os.makedirs(D, exist_ok=True); tmp = os.path.join(D, "_pose.png")
def shot(t, a, e, s): a, e = math.radians(a), math.radians(e); d = Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e))); cam.location = Vector(t) + d*3; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = s; r.filepath = tmp; bpy.ops.render.render(write_still=True); return np.asarray(P.load(tmp))[..., :3]
rows = []
for n, B in POSES.items():
    for b in R.pose.bones: b.matrix_basis.identity()
    for b, d in B.items(): aim(b, d)
    if n == "elbow": curl("R", 65)
    c, s = ((0, 0, .70*H), .62*H) if n in ("stand", "elbow") else ((0, 0, .36*H), .74*H); L = [shot(c, a, 0, s) for a in (0, 45, 90)]; hb = R.pose.bones["hand." + ("R" if n == "elbow" else "L")]
    L.append(shot(hb.tail, -45 if n == "elbow" else 45, 10, .17*H) if n in ("stand", "elbow") else shot(c, 180, 0, s)); rows.append(np.concatenate(L, 1))
P.save(np.concatenate(rows, 0), os.path.join(D, "poses.png")); os.remove(tmp); print("! poses drawn: LOOK at compare/poses.png")
