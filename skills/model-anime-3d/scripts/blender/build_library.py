"""Second step of the animation library: writes every Action into Animation_Master.blend, the "Character" panel and the asset catalogs.
blender -b library/Animation_Master.blend --python build_library.py [-- FILES]      FILES: also one light .blend per clip in library/clips"""
import bpy, os, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import motion as M
LIB, MASTER = M.LIB, M.MASTER; sc = bpy.context.scene; FILES = "FILES" in sys.argv; NM = M.ST.NAME
if FILES: pass
else: M.build()
ob = bpy.data.objects["Char_Armature"]
if not FILES:
    CATS = dict(FULL="Complete Animations", BODY="Body Gestures", FACE="Expressions", EYES="Eyes", VISEME="Speech Mouth Shapes", HAND="Hand Poses"); ID = {k: str(uuid.uuid5(uuid.NAMESPACE_DNS, "character." + k)) for k in CATS}
    open(os.path.join(LIB, "blender_assets.cats.txt"), "w").write("VERSION 1\n\n" + "".join(f"{ID[k]}:Character/{v}:Character-{v.replace(' ', '-')}\n" for k, v in CATS.items()))
    for a in bpy.data.actions:
        k = a.name.split("_")[0]
        if k in ID and a.asset_data: a.asset_data.catalog_id = ID[k]
    t = bpy.data.texts.get("anim_library.py") or bpy.data.texts.new("anim_library.py"); t.clear(); t.write(open(os.path.join(HERE, "anim_library.py"), encoding="utf-8").read()); t.use_module = True
    import anim_library as K; K.register(); K.play(list(M.NAMES)[0]); sc.camera = bpy.data.objects["CAM_FullBody"]
    g = bpy.data.texts.get("READ_ME"); 
    if g: g.clear(); g.write("Animation library\n\n3D View > press N > tab 'Character'. If the tab is missing: Edit > Preferences > Save & Load > Auto Run Python Scripts, then reopen,\nor open the text 'anim_library.py' here and press Run Script.\nPress Play (Space).\n")
    bpy.ops.wm.save_as_mainfile(filepath=MASTER, compress=True); print("! master", round(os.path.getsize(MASTER)/1e6, 1), "MB", len(bpy.data.actions), "actions")
for i in M.NAMES if FILES else ():                                 # one light, directly editable file per clip
    n = M.full(i); bpy.ops.wm.open_mainfile(filepath=MASTER); keep = {p + n for p in ("FULL_", "BODY_", "FACE_", "VISEME_", "EYES_")}
    for a in list(bpy.data.actions):
        if a.name not in keep: bpy.data.actions.remove(a)
    for a in bpy.data.actions: a.asset_clear()
    M.use("FULL_" + n); bpy.context.scene.frame_set(1); d = os.path.join(LIB, "clips"); os.makedirs(d, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(d, n + ".blend"), compress=True)
if FILES: print("! clip files saved", len(M.NAMES))
