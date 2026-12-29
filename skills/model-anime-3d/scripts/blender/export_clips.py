"""Animated GLB / FBX for games, web and other 3D apps.
1) blender -b <master> --python export_clips.py -- BASE <work>          bakes all clips and makes plain export meshes
2) blender -b <work>/export_glb.blend --python export_clips.py -- GLB <work> E01,E02     one file per clip
   blender -b <work>/export_fbx.blend --python export_clips.py -- FBX <work> E01,E02
3) blender -b <work>/export_glb.blend --python export_clips.py -- GLB_ALL <work>         all clips in one file"""
import bpy, os, sys, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import motion as M
from bpy_extras import anim_utils
A = sys.argv[sys.argv.index("--")+1:]; mode, W = A[:2]; sc = bpy.context.scene; FR = np.arange(1, 24, dtype=float); PK = os.path.join(W, "baked.pkl"); GL, FB = os.path.join(M.LIB, "glb"), os.path.join(M.LIB, "fbx")
for d in (GL, FB): os.makedirs(d, exist_ok=True)
def coords(me): a = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", a); return a
def base():
    os.makedirs(W, exist_ok=True); rig = bpy.data.objects["Char_Armature"]; CH = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith("Char_") and not o.hide_render and not o.name.startswith(("SIM", "COL"))]; K = [o for o in CH if o.data.shape_keys]; BK = {}
    for i in M.NAMES:
        M.use("FULL_" + M.full(i)); bones = {b.name: [] for b in rig.pose.bones}; keys = {(o.name, k.name): [] for o in K for k in o.data.shape_keys.key_blocks[1:]}
        for f in range(1, 24):
            sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); e = rig.evaluated_get(dg); P = {b.name: b.matrix.copy() for b in e.pose.bones}
            for b in rig.data.bones: R = b.matrix_local; m = (b.parent.matrix_local.inverted() @ R).inverted() @ (P[b.parent.name].inverted() @ P[b.name]) if b.parent else R.inverted() @ P[b.name]; l, q, s = m.decompose(); bones[b.name].append((*l, *q))
            for o in K:
                for k in o.evaluated_get(dg).data.shape_keys.key_blocks[1:]: keys[(o.name, k.name)].append(float(k.value))
        BK[M.full(i)] = (bones, keys)
    pickle.dump(BK, open(PK, "wb")); rig.animation_data.action = None; M.use("FULL_" + M.full(list(M.NAMES)[0])); rig.animation_data.action = None
    for k in list(rig.keys()):
        if isinstance(rig[k], float): rig[k] = 0.
    for o in K: o.data.shape_keys.animation_data_clear(); [setattr(k, "value", 0.) for k in o.data.shape_keys.key_blocks]; [setattr(k, "slider_max", 1.) for k in o.data.shape_keys.key_blocks[1:]]
    for m in bpy.data.materials:                                      # the anime shader does not exist in GLB / FBX: plain PBR with the same textures
        if not m.node_tree: continue
        N, L = m.node_tree.nodes, m.node_tree.links; out = next((n for n in N if n.type == 'OUTPUT_MATERIAL'), None); b = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None)
        if out and b: L.new(b.outputs[0], out.inputs[0])
        elif out and m.name.startswith("Outline"):
            c = next(n for n in N if n.type == 'EMISSION').inputs[0].default_value[:]; N.clear(); out = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0; b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = 1; L.new(b.outputs[0], out.inputs[0]); m.use_backface_culling = True
    for outline, name in ((True, "glb"), (False, "fbx")):
        ex = bpy.data.collections.new("EXPORT"); sc.collection.children.link(ex); er = bpy.data.objects.new("Char_Rig", rig.data.copy()); ex.objects.link(er); bpy.context.view_layer.update(); mx = 0
        for b in er.pose.bones: b.rotation_mode = 'QUATERNION'
        ev = lambda o: bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get())
        for o in CH:
            am = o.modifiers["Armature"]; am.show_viewport = False; ol = o.modifiers.get("Anime_Outline")
            if ol: ol.show_viewport = outline
            bpy.context.view_layer.update(); me = ev(o); D = []
            if o in K:
                for k in o.data.shape_keys.key_blocks[1:]: k.value = 1.; bpy.context.view_layer.update(); t = ev(o); D.append((k.name, coords(t))); bpy.data.meshes.remove(t); k.value = 0.
                bpy.context.view_layer.update()
            if not outline:
                for i in reversed(range(len(me.materials))):
                    if me.materials[i] and me.materials[i].name.startswith("Outline"): me.materials.pop(index=i)
            n = bpy.data.objects.new(o.name + "_mesh", me); ex.objects.link(n); [n.vertex_groups.new(name=g.name) for g in o.vertex_groups if g.name not in n.vertex_groups]
            if n.vertex_groups.get("Outline_Width"): n.vertex_groups.remove(n.vertex_groups["Outline_Width"])
            if D:
                n.shape_key_add(name="Basis"); B0 = coords(me)
                for nm, c in D:
                    if np.abs(c - B0).max() > 1e-6: n.shape_key_add(name=nm).data.foreach_set("co", c)
            n.parent = er; md = n.modifiers.new("Armature", 'ARMATURE'); md.object = er; am.show_viewport = True; mx += len(D)
        dst = bpy.data.scenes.new("Export_" + name); dst.render.fps = 24; dst.frame_start, dst.frame_end = 1, 23; dst.collection.children.link(ex); bpy.data.libraries.write(os.path.join(W, f"export_{name}.blend"), {dst}, path_remap='ABSOLUTE'); print("! base", name, mx, "shape keys"); sc.collection.children.unlink(ex)
        for o in list(ex.objects): bpy.data.objects.remove(o)
        bpy.data.scenes.remove(dst); bpy.data.collections.remove(ex)
def curves(idb, name, C):
    act = bpy.data.actions.new(name); ad = idb.animation_data or idb.animation_data_create(); slot = act.slots.new(idb.id_type, idb.name); cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)
    for (p, i), v in C.items(): fc = cb.fcurves.new(p, index=i); fc.keyframe_points.add(23); fc.keyframe_points.foreach_set("co", np.stack([FR, v], 1).astype(np.float32).ravel()); fc.keyframe_points.foreach_set("interpolation", np.ones(23, np.int32)); fc.update()
    return act, slot
def strip(idb, act, slot, clip): t = idb.animation_data.nla_tracks.new(); t.name = clip; s = t.strips.new(clip, 1, act); s.action_slot = slot; s.name = clip
def bone_curves(bones):
    C = {}
    for b, v in bones.items():
        v = np.array(v); q = v[:, 3:]
        for k in range(1, 23):
            if (q[k]*q[k-1]).sum() < 0: q[k] *= -1
        for i in range(4): C[(f'pose.bones["{b}"].rotation_quaternion', i)] = q[:, i]
        if np.abs(v[:, :3]).max() > 1e-6:
            for i in range(3): C[(f'pose.bones["{b}"].location', i)] = v[:, i]
    return C
def prune(objs, used):
    for o in objs:
        if o.data.shape_keys:
            for k in list(o.data.shape_keys.key_blocks[1:]):
                if (o.name[:-5], k.name) not in used: o.shape_key_remove(k)
            if len(o.data.shape_keys.key_blocks) == 1: o.shape_key_clear()
def glb(path): bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=False, export_animations=True, export_animation_mode='NLA_TRACKS', export_frame_range=False, export_force_sampling=True, export_def_bones=False, export_morph=True, export_morph_normal=False, export_morph_animation=True, export_try_sparse_sk=True, export_skins=True, export_image_format='AUTO', export_yup=True, export_optimize_animation_size=False, export_extras=False)
def main():
    global sc
    if mode == "BASE": return base()
    BK = pickle.load(open(PK, "rb")); kind = mode[:3].lower(); clips = list(BK) if mode.endswith("ALL") else [M.full(i) for i in A[2].split(",")]
    for group in ([clips] if mode.endswith("ALL") else [[c] for c in clips]):
        bpy.ops.wm.open_mainfile(filepath=os.path.join(W, f"export_{kind}.blend")); sc = next(s for s in bpy.data.scenes if s.name.startswith("Export_")); bpy.context.window.scene = sc; sc.render.fps = 24; sc.frame_start, sc.frame_end = 1, 23; er = next(o for o in sc.objects if o.type == 'ARMATURE'); objs = [o for o in sc.objects if o.type == 'MESH']
        used = {k for c in group for k, v in BK[c][1].items() if max(np.abs(v)) > .002}; prune(objs, used)
        for c in group: strip(er, *curves(er, c, bone_curves(BK[c][0])), c) if er.animation_data or er.animation_data_create() else 0
        for o in objs:
            ks = o.data.shape_keys
            if ks:
                for k in ks.key_blocks[1:]: k.slider_min = -1.; k.slider_max = 1.
                ks.animation_data_create()
                for c in group: strip(ks, *curves(ks, f"{c}_{o.name}", {(f'key_blocks["{k.name}"].value', 0): np.array(BK[c][1][(o.name[:-5], k.name)]) for k in ks.key_blocks[1:]}), c)
        for o in sc.objects: o.select_set(True)
        bpy.context.view_layer.objects.active = er; sc.frame_set(1)
        if kind == "glb": p = os.path.join(GL, ("All_Animations" if len(group) > 1 else group[0]) + ".glb"); glb(p)
        else:
            c = group[0]; p = os.path.join(FB, c + ".fbx"); KB = [(k, BK[c][1][(o.name[:-5], k.name)]) for o in objs if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]]
            def feed(s, dg=None): [setattr(k, "value", v[max(0, min(22, s.frame_current - 1))]) for k, v in KB]
            bpy.app.handlers.frame_change_post.append(feed); bpy.ops.export_scene.fbx(filepath=p, use_selection=True, object_types={'ARMATURE', 'MESH'}, use_mesh_modifiers=False, add_leaf_bones=False, use_armature_deform_only=False, bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=True, bake_anim_use_all_actions=False, bake_anim_simplify_factor=0., path_mode='COPY', embed_textures=True, mesh_smooth_type='FACE'); bpy.app.handlers.frame_change_post.clear()
        print("!", kind, os.path.basename(p), round(os.path.getsize(p)/1e6, 1), "MB", len(used), "shape keys")
main()
