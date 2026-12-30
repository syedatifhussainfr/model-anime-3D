"""Game version of the finished character for Unity:  <project>/out/unity/<name>.fbx + Textures/
blender -b out/Character.blend --python export_unity.py      (run.py unity)
T-pose, bones with the names Unity's Humanoid setup knows, at most 4 bones per point, dense meshes thinned out, one mesh each for body, hair and clothes, face parts with their blend shapes, the ink outline as inverted hull."""
import bpy, math, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import settings as ST
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree
OUT = os.path.join(ST.PROJECT, "out", "unity"); TEXD = os.path.join(OUT, "Textures"); os.makedirs(TEXD, exist_ok=True)
sc = bpy.context.scene; RIG = bpy.data.objects["Char_Armature"]; NAME = re.sub(r"\W+", "_", ST.NAME).strip("_") or "Character"
CHAR = [o for c in ("Char_Body", "Char_Face", "Char_Hair", "Char_Clothing", "Char_Accessories") for o in bpy.data.collections[c].objects if o.type == 'MESH' and len(o.data.polygons) > 1]
# ---------- rest pose, no physics
for o in list(bpy.data.objects):
    if o.name.startswith(("SIM_", "COL_")): bpy.data.objects.remove(o)          # nothing to simulate here: much faster
if RIG.animation_data: RIG.animation_data.action = None
RIG.data.pose_position = 'REST'; RIG["Physics"] = 0.
KEYS = sorted({k.name for o in CHAR if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]})
for k in KEYS: RIG[k] = 0.
RIG.update_tag(); bpy.context.view_layer.update()
# ---------- plain materials
for m in bpy.data.materials:
    if not m.node_tree: continue
    N, L = m.node_tree.nodes, m.node_tree.links; out = next((n for n in N if n.type == 'OUTPUT_MATERIAL'), None); b = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None)
    if out and b: L.new(b.outputs[0], out.inputs[0])
    elif out and m.name.startswith("Outline"):
        c = next(n for n in N if n.type == 'EMISSION').inputs[0].default_value[:]; N.clear(); out = N.new('ShaderNodeOutputMaterial'); b = N.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = c; b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0; L.new(b.outputs[0], out.inputs[0]); m.use_backface_culling = True
# ---------- bones
def unity(n):
    m = re.match(r"(.+)\.([LR])$", n)
    if not m: return {"root": "Root", "hips": "Hips", "spine": "Spine", "chest": "Chest", "upper_chest": "UpperChest", "neck": "Neck", "head": "Head"}.get(n, n)
    b, s = m[1], {"L": "Left", "R": "Right"}[m[2]]; f = re.match(r"(thumb|index|middle|ring|pinky)_([123])$", b)
    if f: return s + {"pinky": "Little"}.get(f[1], f[1].title()) + ("Proximal", "Intermediate", "Distal")[int(f[2]) - 1]
    q = {"eye": "Eye", "shoulder": "Shoulder", "upper_arm": "UpperArm", "forearm": "LowerArm", "hand": "Hand", "thigh": "UpperLeg", "shin": "LowerLeg", "foot": "Foot", "toe": "Toes"}.get(b); return s + q if q else f"{b}_{m[2]}"
ex = bpy.data.collections.new("UNITY"); sc.collection.children.link(ex); rd = RIG.data.copy(); rd.pose_position = 'POSE'; A = bpy.data.objects.new(NAME, rd); ex.objects.link(A)
for o in bpy.context.view_layer.objects: o.select_set(False)
bpy.context.view_layer.objects.active = A; A.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
for b in list(rd.edit_bones):
    if b.name.startswith("ik_"): rd.edit_bones.remove(b)          # controls: only useful in Blender
bpy.ops.object.mode_set(mode='OBJECT'); MAP = {b.name: unity(b.name) for b in rd.bones}
for b in rd.bones: b.name = MAP[b.name]
# ---------- meshes
BUDGET = ST.cfg('unity.faces')                 # most triangles per mesh before the outline is added
def group(o): return "Hair" if o.name.startswith("Char_Hair") else "Body" if o.name in ("Char_Body", "Char_Fingernails", "Char_Ears", "Char_Chin_Outline") else "Clothes"
def evaluated(o): dg = bpy.context.evaluated_depsgraph_get(); return bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
def co(me): a = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", a); return a
def thin_keys(o, lim):
    """fewer faces where no face shape moves anything; every point that moves stays exactly where it is"""
    old = o.data; ks = old.shape_keys; B0 = np.empty(len(old.vertices)*3, np.float32); ks.key_blocks[0].data.foreach_get("co", B0); B0 = B0.reshape(-1, 3); D = {}
    for kb in ks.key_blocks[1:]: a = np.empty_like(B0).ravel(); kb.data.foreach_get("co", a); D[kb.name] = a.reshape(-1, 3) - B0
    moving = np.max([np.abs(d).max(1) for d in D.values()], 0) > 1e-6; K = ST.cfg('height_m')/942; hs = ST.cfg('head.scale'); z = (B0[:, 2]/K - 782)/hs; hold = moving | ((z > -60) & (z < 95) & (B0[:, 1] < .0)); P0 = B0 + .3*sum(D.values())          # the visible face, jaw edge and throat stay too; P0: closed lips share their points, slightly opened they can be told apart
    for p in old.polygons:
        if any(hold[i] for i in p.vertices) and not all(hold[i] for i in p.vertices): moving[list(p.vertices)] = True
    from mathutils.bvhtree import BVHTree; tree = BVHTree.FromPolygons([tuple(map(float, c)) for c in B0], [tuple(p.vertices) for p in old.polygons]); onto = lambda T, Q: np.array([T.find_nearest(Vector(c))[0][:] for c in Q])          # thinning can throw single points far out: back onto the surface
    hold |= moving; tmp = bpy.data.objects.new("tmp", old.copy()); sc.collection.objects.link(tmp); tmp.shape_key_clear(); tmp.data.vertices.foreach_set("co", P0.astype(np.float32).ravel()); g = tmp.vertex_groups.new(name="_thin"); g.add([int(i) for i in np.nonzero(~hold)[0]], 1., 'REPLACE'); n = sum(len(p.vertices) - 2 for p in old.polygons)
    d = tmp.modifiers.new("Thin", 'DECIMATE'); d.vertex_group = "_thin"; d.vertex_group_factor = 1000; d.ratio = min(1, lim/n); bpy.context.view_layer.update(); me = evaluated(tmp); bpy.data.objects.remove(tmp)
    kd = KDTree(len(B0)); [kd.insert(c, i) for i, c in enumerate(P0)]; kd.balance(); F = [kd.find(v.co) for v in me.vertices]; ix = np.array([f[1] for f in F]); ds = np.array([f[2] for f in F]); lost = moving.sum() - len(set(ix[(ds < 1e-6)].tolist()) & set(np.nonzero(moving)[0].tolist()))
    drv = list(ks.animation_data.drivers) if ks.animation_data else []; o.data = me; b1 = np.where((ds < 1e-6)[:, None], B0[ix], onto(tree, co(me).reshape(-1, 3))); me.vertices.foreach_set("co", b1.astype(np.float32).ravel()); o.shape_key_add(name="Basis")
    for nm, dd in D.items(): kb = o.shape_key_add(name=nm); kb.data.foreach_set("co", (b1 + np.where((ds < 1e-6)[:, None], dd[ix], 0)).ravel())
    nk = me.shape_keys; ad = nk.animation_data_create(); [ad.drivers.from_existing(src_driver=q) for q in drv]; print("! thinned", o.name, n, "->", sum(len(p.vertices) - 2 for p in me.polygons), "triangles, moving points lost:", int(lost))
def cut_hidden(o, others):
    """removes skin that no direction can see: it only pokes through the clothes when a limb bends"""
    from mathutils.bvhtree import BVHTree; import bmesh; dg = bpy.context.evaluated_depsgraph_get(); T = [BVHTree.FromObject(q, dg) for q in others if q.name.split("_")[1] in ("Hoodie", "Hood", "Trousers", "Shoes", "Shirt", "Skirt", "Apron", "Stockings", "Shells", "Belt")]; i = np.arange(32) + .5; ph, th = np.arccos(1 - i/32), np.pi*(1 + 5**.5)*i; H = [Vector((math.cos(a)*math.sin(p), math.sin(a)*math.sin(p), math.cos(p))) for p, a in zip(ph, th)]; K = ST.cfg('height_m')/942
    def hidden(v): R = v.normal.to_track_quat('Z', 'Y'); return all(any(t.ray_cast(v.co + v.normal*K*.3, R @ h)[0] for t in T) for h in H[:28])
    S = {v.index for v in o.data.vertices if hidden(v)}; bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); inner = {i for i in S if all(e.other_vert(bm.verts[i]).index in S for e in bm.verts[i].link_edges)}; F = [f for f in bm.faces if all(v.index in inner for v in f.verts)]; n = len(bm.faces); bmesh.ops.delete(bm, geom=F, context='FACES'); bm.to_mesh(o.data); bm.free(); print("! hidden skin removed", o.name, len(F), "of", n)
G, FACE = {}, []
for o in CHAR:
    if o.name in ("Char_Body", "Char_Stockings"): cut_hidden(o, [q for q in CHAR if q is not o])
for o in CHAR:
    o.modifiers["Armature"].show_viewport = False; ks = o.data.shape_keys; n = sum(len(p.vertices) - 2 for p in o.data.polygons)*(4 if "Subdivision" in o.modifiers else 1); lim = BUDGET.get(o.name, BUDGET["default"])
    if not ks and n > lim:
        d = o.modifiers.new("Thin", 'DECIMATE'); d.ratio = lim/n; d.use_collapse_triangulate = False; i = o.modifiers.find("Anime_Outline")
        if i >= 0: o.modifiers.move(len(o.modifiers) - 1, i)
    if ks and n > lim: thin_keys(o, lim); ks = o.data.shape_keys
    bpy.context.view_layer.update(); me = evaluated(o); base = co(me); D = []
    for kb in (ks.key_blocks[1:] if ks else []):
        RIG[kb.name] = 1.; RIG.update_tag(); bpy.context.view_layer.update(); t = evaluated(o); c = co(t); bpy.data.meshes.remove(t); RIG[kb.name] = 0.
        if len(c) == len(base) and np.abs(c - base).max() > 1e-5: D.append((kb.name, c))
    RIG.update_tag(); q = bpy.data.objects.new(o.name.replace("Char_", ""), me); ex.objects.link(q); q.matrix_world = o.matrix_world
    if not len(q.vertex_groups):
        for g in o.vertex_groups: q.vertex_groups.new(name=g.name)
    for g in q.vertex_groups: g.name = MAP.get(g.name, g.name)          # the copied mesh brings its groups along
    for g in [g for g in q.vertex_groups if g.name not in rd.bones]: q.vertex_groups.remove(g)
    if D:
        q.shape_key_add(name="Basis")
        for nm, c in D: kb = q.shape_key_add(name=nm); kb.data.foreach_set("co", c); kb.value = 0.
        FACE.append(q)
    else: G.setdefault(group(o) if o.users_collection[0].name != "Char_Face" or o.name in ("Char_Ears", "Char_Chin_Outline") else "Face_Static", []).append(q)
def only(objs, act):
    for o in bpy.context.view_layer.objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = act
ALL = FACE[:]
for nm, L_ in G.items():
    only(L_, L_[0])
    if len(L_) > 1: bpy.ops.object.join()
    L_[0].name = nm; ALL.append(L_[0])
for q in ALL:
    only([q], q); bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4); bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False); bpy.ops.object.material_slot_remove_unused()
    q.data.name = q.name; q.parent = A; m = q.modifiers.new("Armature", 'ARMATURE'); m.object = A
# ---------- arms exactly level: Unity's Humanoid setup expects a true T-pose
bpy.context.view_layer.update()
for s in ("Left", "Right"):
    for a, b in (("UpperArm", "LowerArm"), ("LowerArm", "Hand")):
        pa, pb = A.pose.bones[s + a], A.pose.bones[s + b]; d = pb.head - pa.head; w = math.atan2(d.z, abs(d.x))*(1 if d.x > 0 else -1); m = pa.matrix.copy(); h = Matrix.Translation(pa.head); pa.matrix = h @ Matrix.Rotation(w, 4, 'Y') @ h.inverted() @ m; bpy.context.view_layer.update()
for q in ALL:
    if q.data.shape_keys: continue
    only([q], q); bpy.ops.object.modifier_apply(modifier="Armature"); m = q.modifiers.new("Armature", 'ARMATURE'); m.object = A
only([A], A); bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.armature_apply(selected=False); bpy.ops.object.mode_set(mode='OBJECT')
# ---------- textures beside the FBX: Unity finds them by name
used = {s.material for q in ALL for s in q.material_slots if s.material}; IMG = {}
for m in used:
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); keep = {id(b)}
    for l in b.inputs['Base Color'].links:
        im = getattr(l.from_node, "image", None)
        if im: IMG[im.name] = im
    nl = b.inputs['Normal'].links
    if nl and nl[0].from_node.type == 'NORMAL_MAP' and nl[0].from_node.inputs['Color'].links: im = nl[0].from_node.inputs['Color'].links[0].from_node.image; IMG[im.name] = im
    for l in list(b.inputs['Roughness'].links): m.node_tree.links.remove(l)
for n, im in IMG.items():
    p = os.path.join(TEXD, re.sub(r"[^\w-]", "_", n) + ".png"); s = sc.render.image_settings; s.file_format = 'PNG'; im.filepath_raw = p; im.file_format = 'PNG'; im.save()
    if im.packed_file: im.unpack(method='REMOVE')
    im.filepath = p
only(ALL + [A], A); tris = sum(len(p.vertices) - 2 for q in ALL for p in q.data.polygons); fbx = os.path.join(OUT, NAME + ".fbx")
bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, object_types={'ARMATURE', 'MESH'}, apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y', use_mesh_modifiers=False, add_leaf_bones=False, primary_bone_axis='Y', secondary_bone_axis='X', use_armature_deform_only=False, bake_anim=False, path_mode='RELATIVE', embed_textures=False, mesh_smooth_type='FACE', use_tspace=False)
print("! unity fbx", fbx); print("! unity meshes", len(ALL), "triangles with outline", tris, "bones", len(rd.bones), "textures", len(IMG))
