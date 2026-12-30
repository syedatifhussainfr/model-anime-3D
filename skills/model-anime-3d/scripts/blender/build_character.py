"""Builds the character described by <project>/character.json.
Normally started by run.py:  python run.py build --project <folder>
CHAR_STAGE=model stops after the model (fast, for comparing); without it the clips are simulated and .blend, .glb and .fbx are written."""
import bpy, bmesh, json, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import settings as ST
import face_geometry
globals().update({k: v for k, v in vars(face_geometry).items() if not k.startswith("__")})     # helpers, head surface, eye curves, cfg, PAL, part
OUT = ST.OUT; os.makedirs(OUT, exist_ok=True); random.seed(7); np.random.seed(7)
TEX_DIV = int(os.environ.get("CHAR_TEXDIV", "1")); STAGE = os.environ.get("CHAR_STAGE", "full")
BELT = None; HEADWEAR = []; SHELLS = {}
def run(name):
    p = os.path.join(HERE, "build", name + ".py"); print("! part", name, flush=True)
    with open(p, encoding="utf-8") as f: exec(compile(f.read(), p, "exec"), globals())
for name, on in (("01_core", 1), ("02_materials", 1), ("03_head", 1), ("04_hair", 1), ("05_cap", part("cap")), ("06_body", 1), ("07_socks", part("socks")), ("08_shoes", 1), ("09_cloth", 1), ("09_shirt", not part("hoodie")), ("09_hoodie", part("hoodie")), ("10_trousers", part("trousers")), ("10_skirt", part("skirt")),
                 ("11_belt", part("belt") and not part("apron")), ("12_apron", part("apron")), ("13_shells", 1), ("14_clothes_finish", 1), ("15_rig", 1), ("16_physics", 1), ("17_actions", 1), ("18_studio", 1)):
    if on: run(name)
    if name == "05_cap" and on: HEADWEAR = [CAP] + ([CROSS] if part("emblem") else [])
if STAGE == "model":
    CHAR = [o for c in ("Char_Body", "Char_Face", "Char_Hair", "Char_Clothing", "Char_Accessories") for o in COL[c].objects]
    RIG.animation_data.action = None; RIG["Physics"] = 0.0; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Model_Preview.blend"), compress=True); print("! saved preview", len(CHAR), "objects", len(RIG.data.bones), "bones")
else: run("18_texture_maps"); run("19_save_export")
