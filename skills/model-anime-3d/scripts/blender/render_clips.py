"""Transparent 1920x1080 frames, resumable:  blender -b <master> --python render_clips.py -- E01,E02,..."""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import motion as M
ids = sys.argv[sys.argv.index("--")+1].split(","); sc = bpy.context.scene; r = sc.render; sc.camera = bpy.data.objects["CAM_FullBody"]
r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent = 1920, 1080, 100, True; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.image_settings.color_depth = '8'; r.use_persistent_data = True
for i in ids:
    n = M.full(i); d = os.path.join(M.LIB, "png", n); os.makedirs(d, exist_ok=True); M.use("FULL_" + n)
    for f in range(1, 24):
        p = os.path.join(d, f"{n}_{f:04d}.png")
        if os.path.exists(p) and os.path.getsize(p) > 20000: continue
        sc.frame_set(f); r.filepath = p[:-4] + ".part.png"; bpy.ops.render.render(write_still=True); os.replace(p[:-4] + ".part.png", p)
    print("! rendered", n)
