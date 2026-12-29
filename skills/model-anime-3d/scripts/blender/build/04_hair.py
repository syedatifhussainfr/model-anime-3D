# =====================================================================
#  HAIR  -  individually lofted locks over an inner volume shell
# =====================================================================
HAIR_ROWS = np.array(cfg('hair.rows'), float)
HNV = len(HAIR_ROWS) - 1; HLOW = float(HAIR_ROWS[-1, 0]); HZ0 = min(-20., HLOW - 6); HZH = 160 - HZ0        # lowest hair height, texture window
def hair_env(a, v, k=1.0):
    R = cspline(HAIR_ROWS, np.clip(v, 0, HNV)); x, f = ring(np.asarray(a, float), R[..., 1], R[..., 2], R[..., 3], R[..., 4], 2.1, 2.1)
    x = x * k; f = -12 + (f + 12) * k
    return np.stack([x, f, R[..., 0] + CHIN - (1-k)*20*smooth(4, 0, v)], -1)
def hair_z2v(z): return np.interp(-np.asarray(z, float), -cspline(HAIR_ROWS, np.linspace(0, HNV, 300))[:, 0], np.linspace(0, HNV, 300))

def paint_hair(n=2048//TEX_DIV):
    """v follows height, u = 8 lock tiles (0-5 normal, 6 = bright front streak, 7 = short streak)"""
    u, v = np.meshgrid((np.arange(n)+.5)/n, (np.arange(n)+.5)/n); z = v*HZH + HZ0; r = np.random.RandomState(11)
    c = np.broadcast_to(srgb(PAL['hair']), (n, n, 3)).copy(); c *= (1 + .05*(vnoise(n, n, 3, 120, 5) - .5))[..., None]
    c = mixc(c, srgb(PAL['hair_low']), .5 * smooth(45, -12, z)); c = mixc(c, srgb(PAL['hair_top']), .4 * smooth(132, 152, z))
    k = np.minimum(np.floor(u*8), 7).astype(int); q = u*8 - k; peach = srgb(PAL['hair_shine']); gap = [.34, .62, .28, .55, .7, .45, .5, .3]
    for j in range(8):                                              # zig-zag gloss : a few big teeth per lock
        m = r.randint(3, 5); xs = np.linspace(.10, .90, 2*m + 1); xs[1:-1] += r.uniform(-.02, .02, 2*m - 1)
        up = np.where(np.arange(2*m+1) % 2, r.uniform(8, 15, 2*m+1), r.uniform(-1, 3, 2*m+1)); dn = np.where(np.arange(2*m+1) % 2, r.uniform(-1, 3, 2*m+1), r.uniform(8, 16, 2*m+1)); up[[0, -1]] = -4; dn[[0, -1]] = -2
        top, bot = 110 + np.interp(q, xs, up), 107 - np.interp(q, xs, dn); a_ = smooth(-.5, .9, top - z)*smooth(-.5, .9, z - bot)*(k == j)*smooth(.09, .12, q)*smooth(.86, .83, q)*smooth(.022, .032, np.abs(q - gap[j]))
        c = c + (lerp(srgb(PAL['hair_shine_low']), peach, smooth(96, 110, z)[..., None]) - c)*(a_*.96)[..., None]
    e = np.minimum(q, 1-q); c = mixc(c, srgb(PAL['hair_side']), .85*smooth(.87, .90, q)*smooth(135, 95, z))
    for j in range(8):                                              # drawn strand lines
        for _ in range(2 if j < 6 else 1):
            q0, amp, z0, z1 = r.uniform(.3, .8), r.uniform(-.10, .10), r.uniform(70, 98), r.uniform(0, 30); ln = np.abs(q - (q0 + amp*(z-50)/60)); wd = .016*smooth(z1-14, z1+16, z)*smooth(z0+6, z0-22, z)
            c = mixc(c, srgb(PAL['hair_strand']), .85*(k == j)*smooth(wd+.006, wd*.5, ln)*(wd > .001))
    st = smooth(0, 1, q/.03 - .8)*smooth(.02, -.02, q - .62*smooth(148, 118, z)*smooth(28, 85, z)**.6)*(k == 6)*smooth(26, 36, z); c = mixc(c, srgb(PAL['hair_streak']), st)
    st = smooth(0, 1, q/.03 - .8)*smooth(.02, -.02, q - .5*smooth(140, 128, z)*smooth(98, 122, z))*(k == 7); c = mixc(c, srgb(PAL['hair_streak']), st)
    c = mixc(c, srgb(PAL['outline']), smooth(.034, .022, e))                       # ink line along both edges of every lock
    return make_image("hair_basecolor", c)
material("Hair", PAL['hair_body'], PAL['hair_shadow'], paint_hair(), rough=.42, pos=.19, soft=.04, cel=.95, rim=.0, sheen=.1)
material("Hair_Streak", PAL['hair_streak_mat'], PAL['hair_streak_shadow'], rough=.42, pos=.26, soft=.05, cel=.95, rim=.1)
material("Hair_Inner", PAL['hair_inner'], PAL['hair_inner_shadow'], rough=.6, pos=.34, soft=.05, cel=.95, rim=0)

HAIR_TAGS = {}
def lock(m, P, W, H, U=None, n=30, seg=12, tip=2.2, root=.35, curv=1.45, clear=True, mat=0, tag=0, urange=None, twist=0., tipk=1.0, streak=0):
    """one hair lock: closed lens cross-section lofted along a spline"""
    C = curve(P, n); t = np.linspace(0, 1, n)
    if U is None:
        c0 = np.array((0, -12, CHIN + 78)); q = C - c0; q[:, 2] = np.where(q[:, 2] > 0, q[:, 2], q[:, 2]*.25); U = norm(q / np.array((1., 1., 1.)))
    if clear:                     # keep the spine of the lock outside the head
        for _ in range(3):
            d, nn = head_clearance(C); push = np.clip(H*.35 + 1.6 - d, 0, 12) * smooth(CHIN - 10, CHIN + 6, C[:, 2])
            k_ = np.exp(-np.linspace(-2, 2, 9)**2); push = np.maximum(np.convolve(np.pad(push, 4, mode='edge'), k_/k_.sum(), 'valid'), push*.7); C = C + nn*push[:, None]
    T, N, B = frames(C, U)
    if twist: c_, s_ = np.cos(twist*t)[:, None], np.sin(twist*t)[:, None]; N, B = N*c_ + B*s_, B*c_ - N*s_
    w = W * (root + (1-root) * smooth(0, .34, t)) * np.maximum(1 - t**tip, 0) ** tipk; w = np.maximum(w, .06)
    h = H * (.45 + .55*smooth(0, .3, t)) * np.maximum(1 - t**3, 0) ** .75; h = np.maximum(h, .05)
    if B[n//2] @ np.array((1., 0, 0)) < 0 and False: B = -B
    th = np.linspace(0, 2*np.pi, seg + 1)[:-1]; s = np.cos(th); up = np.sin(th)
    prof = np.where(up > 0, np.abs(up)**.85, -.35*np.abs(up)**.9)
    R = 62.0 / curv
    V = C[:, None] + B[:, None] * (s[None, :, None] * w[:, None, None]) + N[:, None] * (h[:, None] * prof[None] - (w[:, None]*s[None])**2 / (2*R))[..., None]
    V = V.reshape(-1, 3)
    lo = random.randrange(8)/8; lo, hi = urange or (lo + .002, lo + .123)
    uu = np.broadcast_to(lo + (hi-lo) * (s*.5 + .5), (n, seg)).ravel(); UV = np.stack([uu, np.clip((V[:, 2] - CHIN - HZ0 + random.uniform(-5, 6)) / HZH, .003, .997)], 1)
    F = grid_faces(n, seg, True) + [tuple(range(seg))[::-1], tuple((n-1)*seg + i for i in range(seg))]
    m.add(V, F, UV, mat, np.repeat(np.clip(w/3.2, .12, 1), seg))
def lock2(m, L, R, h=4., tile=0, dz=0., mat=0, n=36, seg=12, rad=58., back=.4, root=1.):
    """lock drawn by its two edges (traced from the sheet): L and R are (x, f, z) curves that meet in the tip"""
    def pair(P):                                                    # same spline parameter on both edges
        P = np.array(P, float); P[:, 2] += CHIN; return P
    L, R = curve(pair(L), n), curve(pair(R), n); t = np.linspace(0, 1, n); mid_ = (L + R)/2; rt = lerp(root, 1., smooth(0, .22, t))[:, None]; L, R = mid_ + (L - mid_)*rt, mid_ + (R - mid_)*rt; D_ = R - L; W = np.linalg.norm(D_, axis=1); C = (L + R)/2
    T = norm(np.gradient(C, axis=0)); B = D_/(W[:, None] + 1e-9); N = norm(np.cross(T, B)); o = norm((C - np.array((0, -12, CHIN + 60)))*[1, 1, .35]); sgn = np.sign((N*o).sum(1)[:, None] + 1e-9); N = N*sgn
    k_ = np.exp(-np.linspace(-2, 2, 7)**2); N = norm(np.stack([np.convolve(np.pad(N[:, c], 3, mode='edge'), k_/k_.sum(), 'valid') for c in range(3)], 1))
    hh = np.minimum(h, .42*W + .05)*(.5 + .5*smooth(0, .15, t)); sag = W**2/(8*rad)
    th = np.linspace(0, 2*np.pi, seg + 1)[:-1]; s = .5 - .5*np.cos(th); up = np.sin(th); arch = 4*s*(1 - s)
    V = L[:, None] + D_[:, None]*s[None, :, None] + N[:, None]*(sag[:, None]*arch[None] + hh[:, None]*np.where(up >= 0, np.abs(up)**.6, -back*np.abs(up)))[..., None]
    V = V.reshape(-1, 3); uu = np.broadcast_to((tile + .012 + .976*s)/8, (n, seg)).ravel(); UV = np.stack([uu, np.clip((V[:, 2] - CHIN - dz - HZ0)/HZH, .003, .997)], 1)
    F = grid_faces(n, seg, True) + [tuple(range(seg))[::-1], tuple((n-1)*seg + i for i in range(seg))]; m.add(V, F, UV, mat, np.repeat(np.clip(W/7, .12, 1), seg))
def ink_group(ob, tags):
    g = ob.vertex_groups.new(name="Outline_Width")
    for q in np.unique(np.round(tags, 2)): g.add(np.nonzero(np.round(tags, 2) == q)[0].tolist(), float(q), 'REPLACE')
def clear_of_head(ob, gap=1.2, zmin=14):
    P = co_px(ob); d, nn = head_clearance(P); k = (d < gap) & (P[:, 2] > CHIN + zmin); P[k] += nn[k] * (gap - d[k])[:, None]
    ob.data.vertices.foreach_set("co", to_m(P).astype(np.float32).ravel()); ob.data.update()

# ---------- inner volume (blocks the scalp from every angle) ------------
a = np.linspace(-np.pi, np.pi, 97)[:-1]; G = []
for q in np.linspace(0, 1, 30):
    zend = np.interp(np.abs(a), [0, .75, 1.05, 1.35, 1.75, 2.3, np.pi], cfg('hair.inner_hem'))
    zend = zend + np.where(np.abs(a) > 1.2, (np.arange(96) % 4 - 1.5)*3.2, 0); vend = hair_z2v(zend); k = (.90 - .07*smooth(.5, 1, q))*(1 - .17*smooth(2.15, 1.6, np.abs(a))*smooth(0, .3, q))[:, None][:, 0]
    G.append(hair_env(a, .15 + (vend - .15) * q, 1.0) * np.stack([k, k, k*0 + 1], 1) + np.stack([k*0, -12*(1-k), k*0 - 4*(1-q)], 1))
G = np.array(G); m = Mesh(); V, F, UV = thick_sheet(G, 3.0, closed=True, normal_hint=np.array((0, -12, CHIN + 70)))
m.add(np.concatenate([V, G[0].mean(0)[None] + [0, 0, .4]]), F, np.concatenate([UV, [[.5, .5]]])); m.F += [(len(V), (j+1) % 96, j) for j in range(96)]; m.M += [0]*96
HAIR_IN = m.obj("Char_Hair_InnerVolume", "Char_Hair", MAT["Hair_Inner"]); clear_of_head(HAIR_IN, 1.0)

# ---------- back & side locks : follow the bob envelope -----------------
# 'tag' encodes the hair-bone sector: 1..n assigned from azimuth later on
back = Mesh(); random.seed(21)
def env_lock(m, az, az_tip, ztip, W, H, k=1.0, mat=0, v0=.25, hook=0., kt=None, **kw):
    vt = float(hair_z2v(max(ztip, HLOW + 1.5))); v = np.linspace(v0, vt, 11); q = np.linspace(0, 1, 11); kk = lerp(k, kt if kt else k, q**2)
    A = az + (az_tip - az) * smooth(0, 1, q); P = np.array([hair_env(aa, vv, kz) for aa, vv, kz in zip(A, v, kk)])
    if hook:                      # the little outward flick at the very tip
        d = P[-1] - P[-2]; o = norm(np.array((np.sin(A[-1]), np.cos(A[-1]), 0.))); P = np.vstack([P, P[-1] + .5*d + o*hook*.8 + [0, 0, -2]])
    lock(m, P, W, H, mat=mat, **kw)
D = math.radians
# under layer - darker, a little shorter radius, gives depth between tips
for i, az in enumerate(np.linspace(106, 254, 9)):
    env_lock(back, D(az), D(az + random.uniform(-4, 4)), HLOW + 11 + random.uniform(-3, 3) + (4 if az < 115 or az > 245 else 0), 21, 4, .86, 1, v0=1.2, hook=4.5, tip=2.8, tipk=.85)
# main locks : edges follow the drawn separations (azimuth at the crown, mid length, nape)
def az_edge(A, z, k=1.): return [tuple(hair_env(D(a_), float(hair_z2v(max(z_, HLOW + .5))), k_)*[1, 1, 0] + [0, 0, z_]) for a_, z_, k_ in zip(A, z, k if np.ndim(k) else [k]*len(A))]
ZK = cfg('hair.back_heights'); CROWN = [] if part('cap') else [157.3, 156, 153]         # under a cap the locks start at its edge, without one they run up to the crown
def back_lock(m, a0, a1, tip, tile, k=1., h=4.2, flick=1., mat=0, z0=0):
    """a0, a1 : azimuths of the two edges at (crown, middle, nape); tip = (azimuth, height)"""
    q = [0, .25, .5, .8, 1, 1.35, 1.7]; f_ = lambda a_: np.interp(q, [0, 1, 2], a_); K_ = [k*c for c in (.98, .985, .99, 1, 1, 1, .985)]; ta, tz = tip; e0, e1 = f_(a0), f_(a1); mid = (e0[-1] + e1[-1])/2; up = [] if z0 else CROWN
    zm = (ZK[-1] + tz)/2 - 1; zz = up + ZK[z0:]; K_ = [k*.99]*len(up) + K_[z0:]
    E0 = az_edge([e0[0]]*len(up) + list(e0[z0:]) + [lerp(e0[-1], ta, .55) - flick], zz + [zm], K_ + [k*.955]); E1 = az_edge([e1[0]]*len(up) + list(e1[z0:]) + [lerp(e1[-1], ta, .55) - flick], zz + [zm + 2], K_ + [k*.955]); t_ = az_edge([ta], [tz], [k*1.0]); fw = lambda E: [(x, f + ([27, 19, 9][i] if i < len(up) else 0), z) for i, (x, f, z) in enumerate(E)]; E0, E1 = fw(E0), fw(E1)     # the crown closes against the front locks
    lock2(m, E0 + t_, E1 + t_, h, tile, mat=mat, n=40, root=.3 if z0 else 1.)
for sg in (1, -1):
    g = lambda *a_: tuple(a_) if sg > 0 else tuple(360 - x for x in a_)
    for a0, a1, tip, tile, k in cfg('hair.back_locks'):
        back_lock(back, g(*a0), g(*a1), (g(tip[0])[0], tip[1]), tile, k, flick=1.5*sg)
        am = (a0[2] + a1[2])/2; back_lock(back, g(a0[0] + 3, a0[1] + 1, a0[2] - 2), g(a0[0] + 11, a0[1] + 9, a0[2] + 7), (g(a0[2] - 1)[0], tip[1] + 2), (tile + 2) % 6, k*1.004, 3.0, -5*sg, z0=2)
        back_lock(back, g(a1[0] - 9, a1[1] - 7, a1[2] - 6), g(a1[0], a1[1] + 1, a1[2] + 2), (g(a1[2] + 3)[0], tip[1] - 1), (tile + 1) % 6, k*.985, 3.0, 5*sg, z0=2)
back_lock(back, *cfg('hair.back_centre'))
back_lock(back, *cfg('hair.back_centre_left'), z0=2); back_lock(back, *cfg('hair.back_centre_right'), z0=2)
# loose outer strands with air between them and the bob
def drawn(m, locks):
    """hand-traced locks of the settings: two edge curves [x, forward, height above the chin] that meet in the tip"""
    for q in locks:
        kw = {k: v for k, v in q.items() if k in ("h", "tile", "dz", "mat", "n", "seg", "rad", "root")}
        for sg in ((1, -1) if q.get("mirror") else (1,)): lock2(m, [(x*sg, f, z) for x, f, z in q["L"]], [(x*sg, f, z) for x, f, z in q["R"]], **kw)
drawn(back, cfg('hair.loose_locks'))
HAIR_BK = back.obj("Char_Hair_Back", "Char_Hair", [MAT["Hair"], MAT["Hair_Inner"]]); clear_of_head(HAIR_BK)

# ---------- side locks framing the face (traced edges, rear edge first) ----
side = Mesh()
drawn(side, cfg('hair.side_locks'))
HAIR_SD = side.obj("Char_Hair_Sides", "Char_Hair", [MAT["Hair"], MAT["Hair_Inner"]]); clear_of_head(HAIR_SD, 2.3)

# ---------- bangs ----------------------------------------------------------
bang = Mesh()
drawn(bang, cfg('hair.front_locks'))
HAIR_BG = bang.obj("Char_Hair_Bangs", "Char_Hair", [MAT["Hair"], MAT["Hair_Inner"]]); clear_of_head(HAIR_BG, 2.9)

# front and side view only fix the width and the depth; how round the hair is in between is seen in the three-quarter view alone
FULL = cfg('hair.diagonal_fullness')
if any(FULL):
    for o in (HAIR_BK, HAIR_SD, HAIR_BG, HAIR_IN):
        P = co_px(o); d = P[:, :2] - (0, -20); az = np.arctan2(d[:, 0], d[:, 1]); k = np.where(np.cos(az) > 0, FULL[0], FULL[1])*np.sin(2*az)**2*smooth(158, 125, P[:, 2] - CHIN); P[:, :2] += d*k[:, None]
        o.data.vertices.foreach_set("co", to_m(P).astype(np.float32).ravel()); o.data.update()

for o, mm in ((HAIR_BK, back), (HAIR_SD, side), (HAIR_BG, bang)): ink_group(o, mm.tags); add_outline(o, 1.2, group="Outline_Width")

for o in (HAIR_BK, HAIR_SD, HAIR_BG): o.visible_shadow = False        # drawn shading instead of hard cast shadows
add_outline(HAIR_IN, .6); add_outline(HEAD, 1.0, MAT_OUT_SKIN, "Outline_Width"); HEAD.modifiers["Anime_Outline"].thickness_vertex_group = 0; HEAD.data.materials.append(MAT["Mouth_Inside"]); HEAD.modifiers["Anime_Outline"].material_offset = 2; add_outline(EARS, .6, MAT_OUT_SKIN)
