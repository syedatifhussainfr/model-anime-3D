CHAR = [o for c in ("Char_Body", "Char_Face", "Char_Hair", "Char_Clothing", "Char_Accessories") for o in COL[c].objects]
print("! objects", len(CHAR), "bones", len(RIG.data.bones))

import soft_clip
_sh = [(m, m.show_viewport) for o in bpy.data.objects for m in o.modifiers]; soft_clip.flat(); RIG.data.pose_position = 'REST'; RIG.update_tag(); bpy.context.view_layer.update(); SOFT = soft_clip.Soft([q["name"] for q in cfg('shells')]).rest(); RIG.data.pose_position = 'POSE'; RIG.update_tag(); CUT = {}
FINE = {}
def solver(q):
    for o in SIMS: c = o.modifiers["Cloth"]; c.settings.quality = q; c.collision_settings.collision_quality = q//2
def run_action(name, frames):
    """step the simulation and sample every bone + face control; if hair or skirt cut into the body, again with another solver precision (cloth that caught on a leg once rarely does it twice), and the best run counts"""
    best = None
    TRY = (8, 16, 12, 22, 10)
    for q in TRY:
        solver(q); use_action(name); out = []; cut = {}
        for f in range(1 - PRE - 30, frames[-1] + 1):
            scene.frame_set(f)
            if f < frames[0]: continue
            if f % 2 == 0 or frames[-1] < 60:
                for k_, v_ in SOFT.depth().items():
                    if v_ > cut.get(k_, (0, 0))[0]: cut[k_] = (v_, f)
            ev = RIG.evaluated_get(bpy.context.evaluated_depsgraph_get()); M = {}
            for b in ev.pose.bones:
                if b.bone.use_deform or b.name == "root": M[b.name] = ev.convert_space(pose_bone=b, matrix=b.matrix, from_space='POSE', to_space='LOCAL').copy()
            out.append((f, M, {k: float(ev[k]) for k in FACE_PROPS}))
        w = max([v[0] for v in cut.values()] or [0])
        if best is None or w < best[0]: best = (w, out, cut, q)
        if w <= soft_clip.LIMIT: break
        print(f"! {name}: hair or skirt {w} mm inside the body, {'once more with another precision' if q != TRY[-1] else 'the best run is kept'}")
    CUT[name], FINE[name] = best[2], best[3]; return best[1]
BAKED = {n: run_action(n, list(range(RANGES[n][0], RANGES[n][1] + 1))) for n in CLIPS}
os.makedirs(os.path.join(ST.PROJECT, "compare"), exist_ok=True); json.dump({n: CUT.get(n, {}) for n in CLIPS}, open(os.path.join(ST.PROJECT, "compare", "_soft_clips.json"), "w"))      # read by check_physics.py
for m_, v_ in _sh: m_.show_viewport = v_
# --- store the main simulation in the .blend so it plays back instantly ---
solver(FINE.get(MAIN_CLIP, 8)); use_action(MAIN_CLIP); scene.frame_set(scene.frame_start)
for o in SIMS:
    pc = o.modifiers["Cloth"].point_cache; pc.use_disk_cache = False
    with bpy.context.temp_override(scene=scene, active_object=o, object=o, point_cache=pc): bpy.ops.ptcache.bake(bake=True)
    print("! cache", o.name, pc.is_baked, pc.info)
def find_lc(lc, n):
    if lc.name == n: return lc
    for c in lc.children:
        r = find_lc(c, n)
        if r: return r
find_lc(bpy.context.view_layer.layer_collection, "Char_Physics").hide_viewport = True
scene.frame_set(1); bpy.context.view_layer.objects.active = RIG
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Character.blend"), compress=True); print("! saved blend")

# ============  EXPORT COPIES (made after saving; the .blend stays clean)  ============
RIG.animation_data.action = None
for k in FACE_PROPS: RIG[k] = 0.0
RIG["Physics"] = 0.0; RIG.update_tag(); bpy.context.view_layer.update()
for m in bpy.data.materials:                                  # plain PBR for other apps
    if not m.node_tree: continue
    N, L = m.node_tree.nodes, m.node_tree.links; out = next((n for n in N if n.type == 'OUTPUT_MATERIAL'), None); b = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None)
    if out and b: L.new(b.outputs[0], out.inputs[0])
    elif out and m.name.startswith("Outline"):
        c = next(n for n in N if n.type == 'EMISSION').inputs[0].default_value[:]; N.clear(); out = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0; b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = 1; L.new(b.outputs[0], out.inputs[0]); m.use_backface_culling = True
ex = bpy.data.collections.new("EXPORT"); scene.collection.children.link(ex)
rd = RIG.data.copy(); ERIG = bpy.data.objects.new("Char_Rig", rd); ex.objects.link(ERIG); bpy.context.view_layer.update()
def eval_mesh(o):
    dg = bpy.context.evaluated_depsgraph_get(); return bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
def coords(me): a = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", a); return a
def make_export(outline):
    objs = []
    for o in CHAR:
        if not outline and o.name == "Char_Chin_Outline": continue          # part of the ink outline
        arm_mod = o.modifiers.get("Armature"); arm_mod.show_viewport = False; ol = o.modifiers.get("Anime_Outline")
        if ol: ol.show_viewport = outline
        ks = o.data.shape_keys; bpy.context.view_layer.update(); me = eval_mesh(o); base = coords(me); D = []
        if ks:
            for kb in ks.key_blocks[1:]:
                RIG[kb.name] = 1.0; RIG.update_tag(); bpy.context.view_layer.update(); t = eval_mesh(o); D.append((kb.name, coords(t))); bpy.data.meshes.remove(t); RIG[kb.name] = 0.0
            RIG.update_tag(); bpy.context.view_layer.update()
        if not outline and me.materials:                                # drop the now unused ink slot
            for i in reversed(range(len(me.materials))):
                if me.materials[i] and me.materials[i].name.startswith("Outline"): me.materials.pop(index=i)
        n = bpy.data.objects.new(o.name + ("_x" if not outline else "_e"), me); ex.objects.link(n)
        for g in o.vertex_groups: n.vertex_groups.new(name=g.name)
        for gn in ("Outline_Width",):
            if n.vertex_groups.get(gn): n.vertex_groups.remove(n.vertex_groups[gn])
        if D:
            n.shape_key_add(name="Basis")
            for nm, c in D: kb = n.shape_key_add(name=nm); kb.data.foreach_set("co", c); kb.value = 0.
        n.parent = ERIG; m = n.modifiers.new("Armature", 'ARMATURE'); m.object = ERIG; objs.append(n); arm_mod.show_viewport = True
        if ol: ol.show_viewport = True
    return objs
from bpy_extras import anim_utils
def write_curves(idb, act, curves):
    """fast fcurve writer. curves: {(path, index, group): values}"""
    ad = idb.animation_data or idb.animation_data_create(); ad.action = act; slot = act.slots.new(idb.id_type, idb.name) ; ad.action_slot = slot; cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)
    for (path, i), (fr, vals) in curves.items():
        fc = cb.fcurves.new(path, index=i); fc.keyframe_points.add(len(vals)); fc.keyframe_points.foreach_set("co", np.stack([fr, vals], 1).astype(np.float32).ravel()); fc.keyframe_points.foreach_set("interpolation", np.ones(len(vals), np.int32)); fc.update()
    return slot
def push_nla(idb, act, slot, name):
    t = idb.animation_data.nla_tracks.new(); t.name = name; s = t.strips.new(name, 1, act); s.action_slot = slot; s.name = name; t.mute = False; idb.animation_data.action = None
for n in RANGES: bpy.data.actions[n].name = "src_" + n
EACT = {}
for n, data in BAKED.items():
    act = bpy.data.actions.new(n); EACT[n] = act; fr = np.array([d[0] for d in data], float); C = {}
    if n in ("Idle", "Walk"): data[-1] = (data[-1][0], data[0][1], data[0][2])             # seamless loop
    for bn in data[0][1]:
        L_, Q_, last = [], [], None
        for _, M, _f in data:
            l, q, s = M[bn].decompose()
            if last and q.dot(last) < 0: q.negate()
            last = q; L_.append(l[:]); Q_.append(q[:])
        L_, Q_ = np.array(L_), np.array(Q_); pt = f'pose.bones["{bn}"].'
        for i in range(4): C[(pt + "rotation_quaternion", i)] = (fr, Q_[:, i])
        if np.abs(L_).max() > 1e-5:
            for i in range(3): C[(pt + "location", i)] = (fr, L_[:, i])
    for b in ERIG.pose.bones: b.rotation_mode = 'QUATERNION'
    push_nla(ERIG, act, write_curves(ERIG, act, C), n)
def face_anim(objs):
    for o in objs:
        ks = o.data.shape_keys
        if not ks: continue
        for n, data in BAKED.items():
            act = bpy.data.actions.new(f"{n}_{o.name}"); fr = np.array([d[0] for d in data], float); C = {(f'key_blocks["{kb.name}"].value', 0): (fr, np.array([d[2][kb.name] for d in data])) for kb in ks.key_blocks[1:]}; push_nla(ks, act, write_curves(ks, act, C), n)
def select(objs):
    for o in bpy.context.view_layer.objects: o.select_set(False)
    for o in objs + [ERIG]: o.select_set(True)
    bpy.context.view_layer.objects.active = ERIG
stats = lambda objs: sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
E1 = make_export(True); face_anim(E1); select(E1); scene.frame_set(1); print("! GLB triangles (with outline hull)", stats(E1))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "Character.glb"), export_format='GLB', use_selection=True, export_apply=False, export_animations=bool(CLIPS), export_animation_mode='NLA_TRACKS', export_def_bones=False, export_morph=True, export_morph_normal=False, export_morph_animation=True, export_skins=True, export_image_format='AUTO', export_yup=True, export_optimize_animation_size=True, export_extras=False)
print("! GLB done")
for o in E1: bpy.data.objects.remove(o)
E2 = make_export(False); 
for o in E2: o.name = o.name[:-2] + "_mesh"
# the FBX exporter bakes one clip per armature strip; feed the matching face values in while it steps through the frames
FACE_KB = [kb for o in E2 if o.data.shape_keys for kb in o.data.shape_keys.key_blocks[1:]]
def face_feed(sc, dg=None):
    if not ERIG.animation_data: return
    st = next((t.strips[0] for t in ERIG.animation_data.nla_tracks if not t.strips[0].mute), None)
    if st is None: return
    d = BAKED[st.name]; vals = d[max(0, min(len(d) - 1, sc.frame_current - d[0][0]))][2]
    for kb in FACE_KB: kb.value = vals[kb.name]
bpy.app.handlers.frame_change_post.append(face_feed)
select(E2); print("! FBX triangles", stats(E2))
for a_ in list(bpy.data.actions):
    if a_ not in EACT.values(): bpy.data.actions.remove(a_)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "Character.fbx"), use_selection=True, object_types={'ARMATURE', 'MESH'}, use_mesh_modifiers=False, add_leaf_bones=False, use_armature_deform_only=False, bake_anim=bool(CLIPS), bake_anim_use_all_bones=True, bake_anim_use_nla_strips=True, bake_anim_use_all_actions=False, bake_anim_simplify_factor=.05, path_mode='COPY', embed_textures=True, mesh_smooth_type='FACE', use_tspace=False)
print("! FBX done")
bpy.app.handlers.frame_change_post.remove(face_feed)
