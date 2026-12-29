"""Re-opens / re-imports every delivered file and compares it with the source motion.
blender -b --factory-startup --python validate_files.py -- <baked.pkl> <result.json> BLEND|GLB|FBX|MEDIA|ALLGLB E01,E02"""
import bpy, os, re, sys, json, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import motion as M
from mathutils import Quaternion, Vector, Matrix
A = sys.argv[sys.argv.index("--")+1:]; BK = pickle.load(open(A[0], "rb")) if os.path.exists(A[0]) else {}; kind = A[2]; ids = A[3].split(","); L = M.LIB; R = {}
REST = None; PROBE = ("head", "hand.L", "hand.R", "index_3.R", "foot.L", "foot.R", "chest"); FS = (1, 4, 7, 10, 13, 16, 19, 23)
def rest():
    p = os.path.join(L, "Animation_Master.blend"); 
    with bpy.data.libraries.load(p) as (a, b): b.armatures = list(a.armatures)[:1]
    ar = b.armatures[0]; o = bpy.data.objects.new("x", ar); bpy.context.scene.collection.objects.link(o); d = {b.name: (b.parent.name if b.parent else None, b.matrix_local.copy()) for b in ar.bones}; bpy.data.objects.remove(o); return d
def world(clip, f):
    out = {}
    def g(b):
        if b in out: return out[b]
        par, m = REST[b]; v = BK[clip][0][b][f-1]; loc = Matrix.Translation(v[:3]) @ Quaternion(v[3:]).to_matrix().to_4x4(); out[b] = (g(par) @ REST[par][1].inverted() @ m if par else m) @ loc; return out[b]
    return {b: g(b).translation.copy() for b in PROBE}
def check_scene(clip, rig, offset=0):
    sc = bpy.context.scene; e = 0; ke = 0; n = 0; keys = [(re.sub(r"(_mesh)?(\.\d+)?$", "", o.name), k) for o in bpy.data.objects if o.type == 'MESH' and o.data.shape_keys and o.name.startswith("Char_") for k in o.data.shape_keys.key_blocks[1:]]
    for f in FS:
        sc.frame_set(f + offset); dg = bpy.context.evaluated_depsgraph_get(); r = rig.evaluated_get(dg); w = world(clip, f)
        for b in PROBE: e = max(e, ((r.matrix_world @ r.pose.bones[b].matrix).translation - w[b]).length)
        for o, k in keys:
            t = BK[clip][1].get((o, k.name))
            if t: v = k.value; ke = max(ke, abs(v - t[f-1])); n += 1
    moved = [k.name for o, k in keys if max(np.abs(BK[clip][1].get((o, k.name), [0]))) > .002]; need = {k for k, v in BK[clip][1].items() if max(np.abs(v)) > .002}; have = {(o, k.name) for o, k in keys}
    return dict(bone_error_mm=round(e*1000, 2), face_error=round(ke, 3), face_keys=len(set(moved)), missing_face_keys=len(need - have))
if kind in ("GLB", "FBX", "ALLGLB"): REST = rest()
def clear(): bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 24
for i in ids:
    n = M.full(i); r = {}
    if kind == "BLEND":
        bpy.ops.wm.open_mainfile(filepath=os.path.join(L, "clips", n + ".blend")); ob = bpy.data.objects["Char_Armature"]; act = ob.animation_data.action; sc = bpy.context.scene; cb = act.layers[0].strips[0].channelbags[0]; fr = sorted({round(k.co.x, 3) for c in cb.fcurves for k in c.keyframe_points}); mv = sum(1 for c in cb.fcurves if np.ptp([k.co.y for k in c.keyframe_points]) > 1e-4)
        sc.frame_set(1); a = {b.name: b.matrix.copy() for b in ob.pose.bones}; p1 = {k: ob[k] for k in ob.keys() if isinstance(ob[k], float)}; sc.frame_set(23); loop = max((ob.pose.bones[b].matrix.translation - m.translation).length for b, m in a.items()); miss = [im.name for im in bpy.data.images if im.source == 'FILE' and not im.packed_file and not os.path.exists(bpy.path.abspath(im.filepath))]
        r = dict(action=act.name, range=[sc.frame_start, sc.frame_end], fps=sc.render.fps, first_last_key=[fr[0], fr[-1]], channels=len(cb.fcurves), moving_channels=mv, layers=len(bpy.data.actions), loop_gap_mm=round(loop*1000, 3), missing_textures=miss, resolution=[sc.render.resolution_x, sc.render.resolution_y]); r["ok"] = act.name == "FULL_" + n and fr[0] == 1 and fr[-1] == 23 and r["range"] == [1, 23] and r["fps"] == 24 and mv > 20 and not miss and (loop < .0015 or not M.CLIPS[i].get("loop", True))
    elif kind in ("GLB", "FBX"):
        p = os.path.join(L, kind.lower(), n + "." + kind.lower()); clear()
        bpy.ops.import_scene.gltf(filepath=p) if kind == "GLB" else bpy.ops.import_scene.fbx(filepath=p)
        rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); acts = [a.name for a in bpy.data.actions]; act = rig.animation_data and (rig.animation_data.action or (rig.animation_data.nla_tracks and rig.animation_data.nla_tracks[0].strips[0].action)); rng = [float(x) for x in act.frame_range] if act else None; off = min(1, max(0, round(rng[0]) - 1)) if rng else 0; off = round(rng[0]) - 1 if rng else 0
        r = check_scene(n, rig, off); r.update(clip=act.name if act else None, frames=round(rng[1] - rng[0] + 1, 2) if rng else 0, bones=len(rig.data.bones), meshes=sum(o.type == 'MESH' and o.name.startswith("Char_") for o in bpy.data.objects), images=sum(1 for im in bpy.data.images if im.size[0] > 0), mb=round(os.path.getsize(p)/1e6, 1)); r["ok"] = r["frames"] == 23 and r["bone_error_mm"] < 1.5 and r["face_error"] < .02 and r["missing_face_keys"] == 0 and r["images"] > 0
    elif kind == "MEDIA":
        d = os.path.join(L, "png", n); P = sorted(x for x in os.listdir(d) if x.endswith(".png")); prev = None; still = 0; edge = 0; tr = op = 0
        for k, x in enumerate(P):
            im = bpy.data.images.load(os.path.join(d, x)); size = tuple(im.size); b = np.empty(size[0]*size[1]*4, np.float32); im.pixels.foreach_get(b); b = b.reshape(size[1], size[0], 4); a = b[..., 3]; edge += int((a[0] > 0).any() or (a[-1] > 0).any() or (a[:, 0] > 0).any() or (a[:, -1] > 0).any()); tr = float((a < .01).mean()); op = float((a > .99).mean()); s = b[::4, ::4]; still += int(prev is not None and np.abs(s - prev).max() < .004); prev = s; ch = im.channels; bpy.data.images.remove(im)
        mv = bpy.data.movieclips.load(os.path.join(L, "mp4", n + ".mp4")); r = dict(png=len(P), png_size=size, channels=ch, transparent=round(tr, 3), opaque=round(op, 3), cut_off_frames=edge, identical_neighbours=still, mp4_frames=mv.frame_duration, mp4_size=tuple(mv.size), mp4_fps=round(mv.fps, 2), sheet=os.path.exists(os.path.join(L, "sheets", n + ".png"))); r["ok"] = r["png"] == 23 and size == (1920, 1080) and ch == 4 and tr > .5 and op > .05 and edge == 0 and r["mp4_frames"] == 23 and r["mp4_size"] == (1920, 1080) and abs(mv.fps - 24) < .01 and r["sheet"]
    elif kind == "ALLGLB":
        if i == ids[0]: clear(); bpy.ops.import_scene.gltf(filepath=os.path.join(L, "glb", "All_Animations.glb"))
        rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
        for idb in [rig] + [o.data.shape_keys for o in bpy.data.objects if o.type == 'MESH' and o.data.shape_keys]:
            ad = idb.animation_data
            if ad:
                ad.action = None
                for t in ad.nla_tracks: t.mute = t.name.split(".")[0] != n; t.is_solo = False
        st = next((t.strips[0] for t in rig.animation_data.nla_tracks if t.name == n), None); r = check_scene(n, rig, round(st.frame_start) - 1) if st else {}; r["clip"] = bool(st); r["ok"] = bool(st) and r["bone_error_mm"] < 1.5 and r["face_error"] < .02 and r["missing_face_keys"] == 0
    R[i] = r; print("!", kind, i, r)
print("! FILES", kind, "PASS" if all(r["ok"] for r in R.values()) else "FAIL")
json.dump(R, open(A[1], "w"), indent=1, default=str)
