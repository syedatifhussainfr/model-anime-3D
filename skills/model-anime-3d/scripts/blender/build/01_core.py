# ---------- scene reset & collections --------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Character"
scene.unit_settings.system = 'METRIC'
COL = {}
def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(c)
    COL[name] = c
    return c
root_col = collection("CHARACTER")
for n in ("Char_Body", "Char_Face", "Char_Hair", "Char_Clothing", "Char_Accessories", "Char_Rig", "Char_Physics"):
    collection(n, root_col)
collection("Studio")

def new_object(name, V, F, col, mat=None, uv=None, smooth_shade=True, recalc=True, face_uv=None):
    """V in reference pixels. uv = per-vertex (n,2) or face_uv = per-loop list"""
    me = bpy.data.meshes.new(name)
    me.from_pydata(to_m(V).tolist(), [], [list(map(int, f)) for f in F])
    if uv is not None or face_uv is not None:
        l = me.uv_layers.new(name="UVMap")
        if face_uv is not None: arr = np.asarray(face_uv, float).reshape(-1, 2)
        else:
            vi = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", vi); arr = np.asarray(uv, float)[vi]
        l.data.foreach_set("uv", arr.astype(np.float32).ravel())
    if recalc:
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [smooth_shade] * len(me.polygons))
    me.update()
    ob = bpy.data.objects.new(name, me); COL[col].objects.link(ob)
    if mat:
        for m in (mat if isinstance(mat, (list, tuple)) else [mat]): me.materials.append(m)
    return ob
def co_px(ob):
    n = len(ob.data.vertices); a = np.empty(n * 3); ob.data.vertices.foreach_get("co", a); a = a.reshape(-1, 3) / K
    return np.stack([a[:, 0], -a[:, 1], a[:, 2]], 1)
class Mesh:
    """tiny accumulator for multi-shell meshes"""
    ink_mat = 2              # shells with this material index are drawn lines (no hull)
    def __init__(s): s.V = []; s.F = []; s.UV = []; s.M = []; s.n = 0; s.tag = []; s.ink = []
    def add(s, V, F, uv=None, mat=0, tag=0):
        V = np.asarray(V, float).reshape(-1, 3); s.V.append(V)
        s.F += [tuple(i + s.n for i in f) for f in F]; s.M += [mat] * len(F)
        s.UV.append(np.asarray(uv, float).reshape(-1, 2) if uv is not None else np.zeros((len(V), 2)))
        s.tag.append(np.full(len(V), tag)); s.n += len(V); s.ink.append(len(F) > 0 and mat == s.ink_mat)
        return s.n - len(V)
    def obj(s, name, col, mat, **k):
        ob = new_object(name, np.concatenate(s.V), s.F, col, mat, uv=np.concatenate(s.UV), **k)
        ob.data.polygons.foreach_set("material_index", s.M)
        return ob
    @property
    def tags(s): return np.concatenate(s.tag)
def frames(P, up):
    """tangent / normal / binormal along a polyline, normal guided by 'up' vectors"""
    P = np.asarray(P, float); T = norm(np.gradient(P, axis=0)); U = np.broadcast_to(np.asarray(up, float), P.shape)
    N = norm(U - (U * T).sum(1, keepdims=True) * T); return T, N, np.cross(T, N)
def thick_sheet(G, th, uv=None, closed=False, normal_hint=None):
    """solid sheet from a point grid G[r,c,3]: outer surface G, inner surface offset by -th"""
    nr, nc = G.shape[:2]
    if closed: E1 = np.roll(G, -1, 1) - np.roll(G, 1, 1)
    else: E1 = np.gradient(G, axis=1)
    N = norm(np.cross(E1, np.gradient(G, axis=0)))
    if normal_hint is not None:
        if (N * (G - normal_hint)).sum() < 0: N = -N
    I = G - N * (th if np.isscalar(th) else np.asarray(th)[..., None])
    V = np.concatenate([G.reshape(-1, 3), I.reshape(-1, 3)]); m = nr * nc
    F = grid_faces(nr, nc, closed) + grid_faces(nr, nc, closed, m, True)
    for c in range(nc if closed else nc - 1):
        d = (c + 1) % nc
        F.append((c, m + c, m + d, d)); a = (nr-1)*nc
        F.append((a + d, m + a + d, m + a + c, a + c))
    if not closed:
        for r in range(nr - 1):
            F.append((r*nc, (r+1)*nc, m+(r+1)*nc, m+r*nc)); e = nc-1
            F.append((m+r*nc+e, m+(r+1)*nc+e, (r+1)*nc+e, r*nc+e))
    if uv is None:
        v, u = np.meshgrid(np.linspace(0, 1, nr), np.linspace(0, 1, nc), indexing='ij'); uv = np.stack([u, v], -1)
    UV = np.concatenate([uv.reshape(-1, 2)] * 2)
    return V, F, UV

def tube(m, P, r, mat=0, tag=0, closed=False, k=6):
    """thin drawn ink line as real geometry"""
    P = np.asarray(P, float); n = len(P); T = norm(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else norm(np.gradient(P, axis=0)); U = norm(np.cross(T, [.31, .17, 1.])); W = np.cross(T, U); th = np.arange(k)*2*np.pi/k
    rr = np.full(n, r) if closed else r*np.clip(np.minimum(np.arange(n), np.arange(n)[::-1])/2., .15, 1)*np.ones(n); V = P[:, None] + (U[:, None]*np.cos(th)[None, :, None] + W[:, None]*np.sin(th)[None, :, None])*rr[:, None, None]
    F = [(i*k+j, i*k+(j+1) % k, ((i+1) % n)*k+(j+1) % k, ((i+1) % n)*k+j) for i in range(n if closed else n-1) for j in range(k)]; m.add(V.reshape(-1, 3), F, None, mat, tag)

# ---------- image helper ----------------------------------------------
TEX = {}
def srgb(h):
    h = h.lstrip('#'); return np.array([int(h[i:i+2], 16) / 255 for i in (0, 2, 4)])
def lin(c):
    c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def make_image(name, rgb, noncolor=False):
    """rgb: array [h,w,3] in sRGB, row 0 = v 0 (bottom)"""
    h, w = rgb.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False)
    if noncolor: im.colorspace_settings.name = 'Non-Color'
    px = np.ones((h, w, 4), np.float32); px[..., :3] = np.clip(rgb, 0, 1)
    im.pixels.foreach_set(px.ravel()); im.update()
    d = os.path.join(OUT, "textures"); os.makedirs(d, exist_ok=True)
    im.filepath_raw = os.path.join(d, name + ".png"); im.file_format = 'PNG'; im.save(); im.pack()
    TEX[name] = im
    return im
def mixc(base, col, m):
    return base + (np.asarray(col) - base) * np.clip(m, 0, 1)[..., None]
def vnoise(h, w, fy, fx, seed=0):
    """tileable-ish smooth value noise 0..1"""
    r = np.random.RandomState(seed); g = r.rand(fy + 1, fx + 1); g[-1] = g[0]; g[:, -1] = g[:, 0]
    y = np.linspace(0, fy, h, endpoint=False); x = np.linspace(0, fx, w, endpoint=False)
    iy, ix = y.astype(int), x.astype(int); ty, tx = smooth(0, 1, y - iy)[:, None], smooth(0, 1, x - ix)[None]
    a = g[iy][:, ix]; b = g[iy][:, ix+1]; c = g[iy+1][:, ix]; d = g[iy+1][:, ix+1]
    return (a*(1-tx)+b*tx)*(1-ty) + (c*(1-tx)+d*tx)*ty

def poly_mask(X, Y, pts, soft, smooth_curve=True):
    """soft anti-aliased mask of a closed shape (for painted fold shadows)"""
    C = curve(pts, 48, True) if smooth_curve else np.asarray(pts, float); D = np.roll(C, -1, 0) - C; out = np.zeros(X.size, np.float32); P = np.stack([X.ravel(), Y.ravel()], 1)
    lo, hi = C.min(0) - soft, C.max(0) + soft; sel = np.nonzero(((P > lo) & (P < hi)).all(1))[0]
    for k in range(0, len(sel), 60000):
        s = sel[k:k+60000]; p = P[s]; w = p[:, None] - C[None]; t = np.clip((w*D).sum(-1)/np.maximum((D*D).sum(-1), 1e-9), 0, 1); d = np.linalg.norm(w - t[..., None]*D, axis=-1).min(1)
        y1, y2 = C[:, 1][None], np.roll(C[:, 1], -1)[None]; x1, x2 = C[:, 0][None], np.roll(C[:, 0], -1)[None]
        with np.errstate(divide='ignore', invalid='ignore'): cr = ((y1 > p[:, 1:]) != (y2 > p[:, 1:])) & (p[:, :1] < (x2-x1)*(p[:, 1:]-y1)/(y2-y1) + x1)
        sd = np.where(cr.sum(1) % 2 == 1, d, -d); out[s] = smooth(-soft, soft, sd)
    return out.reshape(X.shape)
def eval_bvh(ob, lv=2):
    s = ob.modifiers["Subdivision"]; old = s.levels; s.levels = lv; off = [m for m in ob.modifiers if m != s and m.show_viewport]
    for m in off: m.show_viewport = False            # ignore the ink hull
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); e = ob.evaluated_get(dg); me = e.to_mesh(); v = np.empty(len(me.vertices)*3); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)/K; v = np.stack([v[:, 0], -v[:, 1], v[:, 2]], 1)
    f = [tuple(p.vertices)[::-1] for p in me.polygons]; e.to_mesh_clear(); s.levels = old      # y is mirrored in px space -> flip winding
    for m in off: m.show_viewport = True
    return bvh_of(v, f), v, f
