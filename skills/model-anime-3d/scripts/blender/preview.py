"""One sheet of the model alone: front, three-quarter, side, back, the head from three sides, and the feet.   ->  <project>/compare/preview.png"""
import bpy, math, os, sys
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import settings as ST, pictures as P
SC = ST.cfg('height_m')/1.6014; sc = bpy.context.scene; r = sc.render; bpy.data.objects["Char_Armature"].data.pose_position = 'REST'; r.film_transparent = False; r.image_settings.file_format = 'PNG'; r.resolution_percentage = 100; D = os.path.join(ST.PROJECT, "compare"); os.makedirs(D, exist_ok=True)
c = bpy.data.objects.new("Preview", bpy.data.cameras.new("Preview")); sc.collection.objects.link(c); c.data.type = 'ORTHO'; sc.camera = c
def shot(ang, z, size, w, h):
    a = math.radians(ang); t = Vector((0, 0, z*SC)); c.location = t + Vector((math.sin(a), -math.cos(a), 0))*4; c.rotation_euler = (t - c.location).to_track_quat('-Z', 'Y').to_euler(); c.data.ortho_scale = size*SC*max(w, h)/h; r.resolution_x, r.resolution_y = w, h; r.filepath = os.path.join(D, "_preview.png"); bpy.ops.render.render(write_still=True); I = P.load(r.filepath)[..., :3]; os.remove(r.filepath); return I
top = [shot(a, .83, 1.76, 480, 900) for a in (0, 35, 90, 180)]; low = [shot(a, 1.45, .46, 480, 480) for a in (0, 35, 90)] + [shot(20, .13, .34, 480, 480)]; P.save(np.concatenate([np.concatenate(top, 1), np.concatenate(low, 1)], 0), os.path.join(D, "preview.png")); print("! preview:", os.path.join(D, "preview.png"))
turn = [shot(a, 1.46, .37, 620, 620) for a in (-65, -35, 35, 65)]; P.save(np.concatenate([np.concatenate(turn[:2], 1), np.concatenate(turn[2:], 1)], 0), os.path.join(D, "head_turn.png"))        # the head between front and side, larger: only here a flat face, a hard chin or loose locks show
