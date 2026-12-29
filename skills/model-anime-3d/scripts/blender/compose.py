"""Light-gray background + contact shadow -> MP4 preview, contact sheet and (with ALL) the named compilation video.
blender -b --factory-startup --python compose.py -- E01,E02 <work folder> | ALL <work folder>"""
import bpy, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import motion as M
what, W = sys.argv[sys.argv.index("--")+1:][:2]; [os.makedirs(d, exist_ok=True) for d in (W, os.path.join(M.LIB, "mp4"), os.path.join(M.LIB, "sheets"))]; sc = bpy.context.scene; r = sc.render; sc.view_settings.view_transform = 'Standard'; r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = 1920, 1080, 100, 24
def load(p): m = bpy.data.images.load(p); b = np.empty(m.size[0]*m.size[1]*4, np.float32); m.pixels.foreach_get(b); b = b.reshape(m.size[1], m.size[0], 4); bpy.data.images.remove(m); return b
def save(b, p): m = bpy.data.images.new("t", b.shape[1], b.shape[0], alpha=False); m.pixels.foreach_set(b.astype(np.float32).ravel()); m.filepath_raw = p; m.file_format = 'PNG'; m.save(); bpy.data.images.remove(m)
def movie(files, out, titles=None):
    if sc.sequence_editor: sc.sequence_editor_clear()
    se = sc.sequence_editor_create(); f = 1
    for k, group in enumerate(files):
        s = se.strips.new_image(f"img{k}", group[0], 1, f, fit_method='ORIGINAL'); [s.elements.append(os.path.basename(p)) for p in group[1:]]; s.colorspace_settings.name = 'sRGB'
        if titles: t = se.strips.new_effect(f"t{k}", 'TEXT', 2, f, length=len(group)); t.text = titles[k]; t.font_size = 54; t.color = (.23, .16, .2, 1); t.location = (.05, .09); t.use_shadow = False; t.anchor_x = t.alignment_x = 'LEFT'
        f += len(group)
    sc.frame_start, sc.frame_end = 1, f - 1; r.image_settings.media_type = 'VIDEO'; r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'; r.ffmpeg.constant_rate_factor = 'HIGH'; r.ffmpeg.audio_codec = 'NONE'; r.ffmpeg.gopsize = 6; r.filepath = out; bpy.ops.render.render(animation=True)
seq = lambda n: [os.path.join(W, n, f"{n}_{f:04d}.png") for f in range(1, 24)]
if what == "ALL": movie([seq(M.full(i)) for i in M.NAMES], os.path.join(M.LIB, "mp4", "All_Animations.mp4"), [M.full(i).replace("_", " ") for i in M.NAMES]); print("! compilation"); sys.exit()
yy, xx = np.mgrid[0:1080, 0:1920]; BG = .925
for i in what.split(","):
    n = M.full(i); os.makedirs(os.path.join(W, n), exist_ok=True); cells = []
    for f in range(1, 24):
        b = load(os.path.join(M.LIB, "png", n, f"{n}_{f:04d}.png")); a = b[..., 3:]
        if f == 1: ys, xs = np.nonzero(a[..., 0] > .5); y0 = ys.min(); fx = xs[ys < y0 + 40]; cx = (fx.min() + fx.max())/2; rx = (fx.max() - fx.min())*.85; sh = np.exp(-(((xx - cx)/rx)**2 + ((yy - y0 - 6)/11)**2)*1.6)[..., None]*.16
        bg = np.array((BG, BG, BG + .004))*(1 - sh); c = np.ones_like(b); c[..., :3] = b[..., :3]*a + bg*(1 - a) if f else 0; save(c, os.path.join(W, n, f"{n}_{f:04d}.png")); q = c[:, 480:1440]; cells.append((q[::2, ::2] + q[1::2, ::2] + q[::2, 1::2] + q[1::2, 1::2])/4)
    rows = [np.concatenate(cells[k:k+6] + [np.full_like(cells[0], BG)*np.array((1, 1, 1, 1/BG), np.float32)]*(6 - len(cells[k:k+6])), 1) for k in range(0, 23, 6)]; save(np.concatenate(rows[::-1], 0), os.path.join(M.LIB, "sheets", n + ".png")); movie([seq(n)], os.path.join(M.LIB, "mp4", n + ".mp4")); print("! composed", n)
