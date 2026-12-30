# =====================================================================
#  CLOTH  -  materials and helpers shared by all garments
# =====================================================================
material("Shirt_Cloth", PAL['shirt'], PAL['shirt_shadow'], make_image("shirt_cloth", fabric_tex("shirt", PAL['shirt'], 1024, .03, .025, 2)), rough=.8, pos=.23, soft=.03, sheen=.10, bump=NRM_FABRIC, bump_scale=.3)
material("Stitch", PAL['apron_stitch'], PAL['apron_stitch_shadow'], rough=.9, rim=0)
material("Stitch_Shirt", PAL['shirt_stitch'], PAL['shirt_stitch_shadow'], rough=.9, rim=0)
material("Metal_Silver", PAL['metal'], PAL['metal_shadow'], rough=.24, metal=1., pos=.42, soft=.06, cel=.80, rim=.9)
material("Button_Pearl", PAL['button'], PAL['button_shadow'], rough=.2, pos=.42, soft=.06, rim=.5)
def px_uv(P, s=110.): return np.stack([P[..., 0]/s, P[..., 2]/s], -1)
def bvh_of(V, F): return BVHTree.FromPolygons([Vector(v) for v in np.asarray(V).reshape(-1, 3)], F)
def rest_on(P, bvh, gap, blend=1., centre=None):
    """lift points so that they sit 'gap' above a surface"""
    P = np.asarray(P, float); sh = P.shape; Q = P.reshape(-1, 3).copy(); g = np.broadcast_to(gap, sh[:-1]).ravel()
    for i, p in enumerate(Q):
        h = bvh.find_nearest(Vector(p)); q, n = np.array(h[0]), np.array(h[1]); c = centre if centre is not None else np.array((0, 0, p[2]))
        if (q - c) @ n < 0: n = -n
        d = (p - q) @ n
        if blend == 'min': 
            if d < g[i]: Q[i] = p + n*(g[i] - d)
        else: Q[i] = q + n*g[i]
    return Q.reshape(sh)
def sm(P, k=1, axis=0):
    for _ in range(k):
        Q = P.copy(); s = [slice(None)]*P.ndim; a, b, c = list(s), list(s), list(s); a[axis], b[axis], c[axis] = slice(0, -2), slice(1, -1), slice(2, None); Q[tuple(b)] = (P[tuple(a)] + 2*P[tuple(b)] + P[tuple(c)])/4; P = Q
    return P
STITCH = Mesh(); STITCH_SRC = []
def stitches(path, nrm, src, mat=0, step=4.6, ln=2.7, r=.42, lift=.25):
    """real thread dashes along a path"""
    path = np.asarray(path, float); nrm = np.asarray(nrm, float); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    for q in np.arange(1.5, d[-1] - ln, step):
        a = np.array([np.interp(q, d, path[:, k]) for k in range(3)]); b = np.array([np.interp(q + ln, d, path[:, k]) for k in range(3)]); n = norm(np.array([np.interp(q, d, nrm[:, k]) for k in range(3)])); t = norm(b - a); s = np.cross(t, n)
        V = [a + n*(lift - .3) - s*r, a + n*(lift - .3) + s*r, a + t*.3 + n*(lift + r), b - t*.3 + n*(lift + r), b + n*(lift - .3) - s*r, b + n*(lift - .3) + s*r]
        STITCH.add(V, [(0, 1, 2), (0, 2, 3, 4), (1, 5, 3, 2), (4, 3, 5), (0, 4, 5, 1)], mat=mat, tag=src)
def grid_normals(G, out=None):
    N = norm(np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)))
    if out is not None and (N*(G - out)).sum() < 0: N = -N
    return N

# dense evaluated copy -> collision reference for everything worn on top
def front_f(x, z, bvh=None, sgn=1):
    """forward (sgn 1) or backward (sgn -1) position of a surface at x and height z"""
    bvh = bvh or TORSO_BVH; x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); o = np.empty(x.size)
    for i, (p, q) in enumerate(zip(x.ravel(), z.ravel())):
        h = bvh.ray_cast(Vector((p, 200*sgn, q)), Vector((0, -sgn, 0)))
        if h[0] is None: h = bvh.find_nearest(Vector((p, 0, q)))
        o[i] = h[0].y
    return o.reshape(x.shape)
