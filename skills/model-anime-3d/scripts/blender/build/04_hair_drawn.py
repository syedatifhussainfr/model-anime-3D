# =====================================================================
#  HAIR TAKEN FROM THE DRAWING  -  hair.from_drawing = {"front": {"view": name, "remove": [polygons]}, "side": {...}}
#  The dark hair shape of the front and of the side drawing is cut out, its exact outline becomes the edge of a thin curved shell that lies on the
#  hair volume, and the drawn strands and shine become its texture.  Outside the volume the shell runs on as pointed tufts.
#  A point is only kept where both drawings allow hair, so the front view stays clear of the eyes and the side view clear of the cheek.
#  "remove" cuts away what is dark but not hair (eyes, brows, ear lines, loose curls that are built separately), in head units [sideways or forward, height].
# =====================================================================
import pictures as PIC
DQ = 4                                          # samples per head unit
def hd_edt(M, R=30):
    """distance to the nearest sample outside M, up to R"""
    h, w = M.shape; d = np.where(M, 1e3, 0.)
    for i in range(1, h): d[i] = np.minimum(d[i], d[i-1] + 1)
    for i in range(h - 2, -1, -1): d[i] = np.minimum(d[i], d[i+1] + 1)
    P_ = np.pad(d, ((0, 0), (R, R)), mode='edge')**2; return np.minimum(np.sqrt(np.min([P_[:, R+k:R+k+w] + k*k for k in range(-R, R + 1)], 0)), R)
class Drawn:
    def __init__(s, q):
        v = cfg('reference')['views'][q['view']]; sc_ = v.get('scale', 1.); u = sc_*cfg('head.scale'); gy = v['ground_y'] if 'ground_y' in v else v['chin_y'] + CHIN*sc_; cy = gy - CHIN*sc_; sg = -1 if 45 < v['angle'] < 135 else 1
        im = PIC.load(os.path.join(ST.PROJECT, v.get('image', cfg('reference').get('image'))))[..., :3]; s.a0, s.a1, s.z0, s.z1 = q.get('window', [-100, 100, -45, 175]); s.W, s.H = int((s.a1 - s.a0)*DQ), int((s.z1 - s.z0)*DQ)
        cr = v['crop']; xa, xb = sorted((v['axis_x'] + sg*s.a0*u, v['axis_x'] + sg*s.a1*u)); C = PIC.crop(im, xa, cy - s.z1*u, xb - xa, (s.z1 - s.z0)*u, s.W, s.H); C = C if sg > 0 else C[:, ::-1]; C = C[::-1].astype(float)      # row 0 = bottom
        a, z = np.meshgrid(s.a0 + (np.arange(s.W) + .5)/DQ, s.z0 + (np.arange(s.H) + .5)/DQ); zc_ = (cy - (cr[1] + cr[3]))/u; ok = (z > zc_ + .5) & (a*sg*u + v['axis_x'] > cr[0]) & (a*sg*u + v['axis_x'] < cr[0] + cr[2])
        L = PIC.blur(C.mean(2), 1); D_ = (L < q.get('dark', .36)) & ok
        for p in q.get('remove', []): D_ &= poly_mask(a, z, p, .02) < .5
        core = hd_edt(D_) > q.get('thin', .9)*DQ; near = core.copy()                            # ink lines are thinner than locks: drop them, then let the lock tips grow back
        for _ in range(int(q.get('tips', 8)*DQ)): n_ = near.copy(); n_[1:] |= near[:-1]; n_[:-1] |= near[1:]; n_[:, 1:] |= near[:, :-1]; n_[:, :-1] |= near[:, 1:]; near = n_ & D_
        if q.get('close'): near |= (hd_edt(hd_edt(~near) <= q['close']*DQ) > q['close']*DQ) & (np.abs(a) > 55)           # small gaps between strands are filled
        s.M = near; s.S = PIC.blur((hd_edt(near) - hd_edt(~near))/DQ, 1); inn = hd_edt(near)
        ink = lin(srgb(PAL['hair_shadow'])); k = smooth(.2, 1.1, inn/DQ)[..., None]; med = np.median(C[inn > 3*DQ], 0); s.C = C*k + np.array(srgb(PAL['hair_shadow']))*(1 - k); s.C = np.where(near[..., None], np.minimum(s.C, med + .22), np.array(srgb(PAL['hair_shadow'])))
        if _d.get('locks'):                                                                    # the locks have their own edges: no dark rim in the picture, and where the drawing shows skin the strand above runs on
            ink_ = med + (np.minimum(C, med + .22) - med)*np.where(C.mean(2) < med.mean(), q.get('lines', 1.), 1.)[..., None]; s.C = np.minimum(C, med + .22); good = inn > 2.4*DQ; cur = np.tile(med, (s.W, 1))
            for i in range(s.H - 1, -1, -1): cur = np.where(good[i][:, None], s.C[i], cur*.985 + med*.015); s.C[i] = np.where(good[i][:, None], s.C[i], cur)
            s.C = np.stack([np.where(good, s.C[..., k], PIC.blur(s.C[..., k], 2)) for k in range(3)], -1)
            if q.get('ink'): m_ = (near & (np.abs(a) < 44))[..., None]; s.C = np.where(m_, np.clip(ink_, 0, 1)*lerp(.3, 1, smooth(.2, q['ink'], inn/DQ))[..., None], s.C)
        s.med = med; s.core = hd_edt(hd_edt(near, 40) <= 7*DQ, 40) >= 7*DQ - 1; s.core = ~(hd_edt(~(hd_edt(near, 40) > 7*DQ), 40) >= 7*DQ)                             # the mass without its tufts
        tf = s.M & ~s.core; tf = hd_edt(tf) > .7*DQ; s.T = PIC.blur((hd_edt(~tf, 40) <= q.get('root', 6)*DQ).astype(float), 1)      # tufts with their roots
    def at(s, A, a, z): i, j = np.clip(((z - s.z0)*DQ - .5), 0, s.H - 1.01), np.clip(((a - s.a0)*DQ - .5), 0, s.W - 1.01); y, x = i.astype(int), j.astype(int); fy, fx = i - y, j - x; return (A[y, x]*(1 - fx) + A[y, x+1]*fx)*(1 - fy) + (A[y+1, x]*(1 - fx) + A[y+1, x+1]*fx)*fy
    def span(s, z):
        """left and right end of the mass at a height"""
        r = np.nonzero(s.core[int(np.clip((z - s.z0)*DQ, 0, s.H - 1))])[0]; return (s.a0 + r[0]/DQ, s.a0 + r[-1]/DQ) if len(r) else None
_d = cfg('hair.from_drawing'); DF, DS = Drawn(_d['front']), Drawn(_d['side']); DB = Drawn(_d['back']) if 'back' in _d else None
if _d.get('skin_shadow'):                       # the fringe throws a drawn shadow on the skin below it: [length down, sideways, strength]
    dz_, dx_, k_ = _d['skin_shadow']; im_ = TEX['face_basecolor']; n_ = im_.size[0]; m_ = n_//4; u_, v_ = np.meshgrid((np.arange(m_) + .5)/m_, (np.arange(m_) + .5)/m_); P_ = head_surf(u_to_a(u_), (1 - v_)*NV); x_, z_ = P_[..., 0], P_[..., 2] - CHIN; sh_ = np.zeros(x_.shape); on_ = (P_[..., 1] > 5) & (np.abs(x_) < 50) & (z_ > 36) & (z_ < 125)
    for t_ in np.linspace(0, 1, 9): sh_[on_] = np.maximum(sh_[on_], smooth(-.4, .4, DF.at(DF.S, x_[on_] + dx_*t_, z_[on_] + dz_*t_)))
    sh_ = np.clip(PIC.crop(np.repeat(sh_[..., None], 4, -1), 0, 0, m_, m_, n_, n_)[..., 0], 0, 1); px_ = np.empty(n_*n_*4, np.float32); im_.pixels.foreach_get(px_); px_ = px_.reshape(n_, n_, 4); px_[..., :3] = mixc(px_[..., :3], srgb(PAL['skin_shadow'])*np.array((.93, .88, .9)), sh_*k_); im_.name = 'face_old'; new_ = make_image('face_basecolor', px_[..., :3])          # a packed picture cannot be repainted: put a new one in its place
    im_.user_remap(new_); bpy.data.images.remove(im_)
for r_ in HAIR_ROWS:                             # the volume is fitted to both drawings
    if r_[0] > HAIR_ROWS[0, 0] - 2: continue
    _e, _g = DF.span(r_[0]), DS.span(r_[0])
    if _e and r_[0] > 40 and min(-_e[0], _e[1]) > .75*r_[1]: r_[1] = min(-_e[0], _e[1]) - .5
    if _g: r_[4] = _g[0] + .5
    if _g and r_[0] > 58: r_[2] = _g[1] - .5
print("! hair volume from the drawing", [[round(float(x)) for x in r_] for r_ in HAIR_ROWS])
Z_F = np.arange(DF.z0, DF.z1, .5); HD_TOP = max(z for z in Z_F if DF.span(z) and DS.span(z)) - .5
def _ends(D, k, col, sg, low):
    """end of the drawn mass at every height, smoothed; below `low` the settings count"""
    r = np.interp(-Z_F, -HAIR_ROWS[:, 0], HAIR_ROWS[:, col])*sg; e = np.array([(D.span(z) or (np.nan, np.nan))[k] for z in Z_F]); ok = np.isfinite(e) & (Z_F > low) & (np.abs(e) > .7*np.abs(r)); r = np.where(ok, e, r); r = np.where(Z_F > HD_TOP, r[int(np.searchsorted(Z_F, HD_TOP))], r); g = lambda n: np.convolve(np.pad(r, n//2 - 1, mode='edge'), np.hanning(n)[1:-1]/np.hanning(n).sum(), 'valid'); return lerp(g(61) + .8, g(17), smooth(112, 138, Z_F))
HD_END = dict(L=_ends(DF, 1, 1, 1, 42), R=-_ends(DF, 0, 1, -1, 42), F=_ends(DS, 1, 2, 1, 60), B=_ends(DS, 0, 4, 1, 0))
def hd_ends(z): return [np.interp(z, Z_F, HD_END[k]) for k in "LRFB"]
HD_E = 2.1
def hd_mid(z): return np.interp(-z, -HAIR_ROWS[:, 0], HAIR_ROWS[:, 3])
_face = {}
def hd_face(x, z):
    """skin of the face, continued past the temples"""
    k = np.clip(x, -44, 44); return face_f(k, np.clip(z, 2, 108)) - 1.3*np.maximum(np.abs(x) - 44, 0)
_gx, _gz = np.arange(-60, 61, 2.), np.arange(20, 112, 2.); _GX, _GZ = np.meshgrid(_gx, _gz); FACE_T = None
def hd_table(T, x, z): i, j = np.clip((z - 20)/2, 0, len(_gz) - 1.01), np.clip((x + 60)/2, 0, len(_gx) - 1.01); a, b = i.astype(int), j.astype(int); y, w = i - a, j - b; return (T[a, b]*(1-w) + T[a, b+1]*w)*(1-y) + (T[a+1, b]*(1-w) + T[a+1, b+1]*w)*y
def hd_front(x, z):
    """how far forward the front shell lies: the drawn side outline in the middle, close to the skin at the temples"""
    L, R_, F_, B_ = hd_ends(z); w = np.where(x > 0, L, R_); q = np.abs(x)/w; c = hd_mid(z); d = c + (F_ - c)*np.maximum(1 - np.minimum(q, 1)**HD_E, 0)**(1/HD_E); face = hd_table(FACE_T, x, z); s = smooth(18, 34, np.abs(x)); g = lerp(7, lerp(1.6, 7, smooth(56, 100, z)), s); k = smooth(3, 26, np.abs(x))*smooth(126, 70, z)*(smooth(56, 30, np.abs(x)) if _d.get('locks') else 1); d = lerp(d, np.minimum(d, face + g), k)
    if _d.get('temple'): tm = np.array(_d['temple'], float); d = lerp(d, np.minimum(d, np.maximum(np.interp(z, tm[:, 0], tm[:, 1]), face + 1.4)), smooth(24, 34, np.abs(x)))      # the side drawing leaves eye and brow free
    return np.maximum(d, np.where((z < 104) & (np.abs(x) < 50), face, -99)), q, c
def hd_soften(A, m, r): w = PIC.blur(m.astype(float), r); return np.where(m, PIC.blur(np.where(m, A, 0.), r)/np.maximum(w, 1e-6), A)
def drawn_shell(D, view, sgn=1):
    global FACE_T
    if FACE_T is None: FACE_T = hd_face(_GX, _GZ) + 2.4
    st = cfg('hair.from_drawing').get('step', 1.); a = np.arange(D.a0 + 2, D.a1 - 2, st); z = np.arange(D.z0 + 2, D.z1 - 2, st); A_, Z_ = np.meshgrid(a, z); S = D.at(D.S, A_, Z_); gy, gx = np.gradient(S, st); g2 = np.maximum(np.hypot(gx, gy), .3)
    near = (S <= 0) & (S > -st*1.05); A2, Z2 = A_ - np.where(near, S*gx/g2**2, 0), Z_ - np.where(near, S*gy/g2**2, 0); use = S > -st*1.05; bend = 5*np.sin(Z2*.13 + 1.); L, R_, F_, B_ = hd_ends(Z2); c = hd_mid(Z2)
    if view == "front":
        ax_ = np.abs(A2); A3 = A2
        d, q, _ = hd_front(A3, Z2); d = hd_soften(d, use, 1); az = np.degrees(np.arctan2(ax_, np.maximum(d - c, .01))); low = (ax_ > 46) & (Z2 < 78) | (ax_ > 22) & (Z2 < 43); fin = (q > .93) | (Z2 > HD_TOP); d = np.where(fin, c + bend*smooth(1, 1.12, q), d); d = np.where((ax_ > 44) & (Z2 < 82) | low, c - 18*smooth(82, 60, Z2), d)
        keep = (fin & (D.at(D.T, A2, Z2) > .5) | low) & (Z2 < HD_TOP - 7) & ((Z2 > 60) | (not _d.get('locks')));      # solid locks take over below the ears
        P0 = np.stack([A3, d, Z2 + CHIN], -1); back_ = np.array((0, -1., 0)); jump = d
    else:
        w = L if sgn > 0 else R_; q = np.where(A2 > c, (A2 - c)/(F_ - c), (c - A2)/(c - B_)); d = w*np.maximum(1 - np.clip(q, 0, 1)**HD_E, 0)**(1/HD_E); d = np.where(Z2 < HD_TOP, d, 0); side_ = np.zeros(A2.shape); m = use & (Z2 < 150) & (A2 < c + 50)
        for i in np.argwhere(m): h = HEAD_BVH.ray_cast(Vector((120, A2[tuple(i)], Z2[tuple(i)] + CHIN)), Vector((-1, 0, 0))); side_[tuple(i)] = h[0].x + 2.2 if h[0] is not None and h[0].x > 0 else 0
        front = use & (A2 > c + 8) & (Z2 < HD_TOP); x = np.zeros(A2.shape); todo = front.copy()                # lies under the front shell and only where the front drawing shows hair
        for k in np.arange(70, 0, -.75):
            hit = todo & (k <= w); hit[hit] = hd_front(np.full(hit.sum(), k*sgn), Z2[hit])[0] >= A2[hit] + 1.2 + 1.2*smooth(HD_TOP - 18, HD_TOP - 10, Z2[hit]); low = hit & (Z2 < 100); hit[low] = DF.at(DF.S, np.full(low.sum(), k*sgn), Z2[low]) > .3; x[hit] = k; todo &= ~hit
        tip = todo & (Z2 < 68); look = tip.copy()             # the lowest tips of the middle lock: where the front drawing has them
        for k in np.arange(.5, 20, .5): hit = look & (DF.at(DF.S, np.full(A2.shape, k*sgn), Z2) > .5); x[hit] = k; look &= ~hit
        gone = look; d = np.where(front, x, d); d = np.where(q < 1.0, hd_soften(d, use, 2), d); d = np.where(front & (Z2 < 100) & (A2 > c + 40), np.minimum(d, x + .3), d); d = np.maximum(d, np.where(A2 < c + 46, side_, 0)); d = np.maximum(d, .12); face0 = hd_table(FACE_T, np.zeros(A2.shape), Z2); wd = np.zeros(A2.shape); go = np.ones(A2.shape, bool)              # wedge that carries the middle lock: never wider than the lock in the front drawing
        for k in np.arange(0, 10, .5): go = DF.at(DF.S, np.full(A2.shape, k*sgn), Z2) > (1.7 if _d.get('locks') else .6); wd[go] = k
        if _d.get('locks'): keep_t = (Z2 > 62) | (A2 < c - 24)
        else: keep_t = np.ones(A2.shape, bool)
        wedge = (A2 > face0 - 1) & (A2 < F_ + 1) & (Z2 < 112) & (wd > 0); temple = (A2 > face0 - 14) & (A2 <= face0 - 1) & (Z2 < 112) & (Z2 > 46) & (side_ > 0) & (DF.at(DF.S, side_*sgn, Z2) > .3); wedge = (wedge & ((Z2 > 58 + .9*np.maximum(face0 + 9 - A2, 0)) | (not _d.get('locks'))) | temple) & ~((q > .93) & (D.at(D.T, A2, Z2) > .5) & (A2 > hd_front(A2*0, Z2)[0] - 5) & (Z2 > 62)); keep = ((q > .93) | (Z2 > HD_TOP)) & ((A2 < c) | (Z2 > 62)) & (D.at(D.T, A2, Z2) > .5) & (Z2 < HD_TOP - 7) & keep_t | wedge; d = np.where(wedge, np.maximum(wd*(1 - np.clip((A2 - face0)/np.maximum(F_ - face0, 1), 0, 1)**2), .12), .12); d = np.where(temple, side_, d); keep &= ~(wedge & ~temple) | (A2 < hd_front(d*sgn, Z2)[0] - 1.6); jump = d; fin = (q > 1) | (Z2 > HD_TOP) | (d < 1); P0 = np.stack([d*sgn + np.where(fin, bend*smooth(1, 1.12, q)*(A2 < c), 0), A2, Z2 + CHIN], -1); back_ = np.array((-sgn, 0, 0.))
    t = np.where(fin, np.clip(S*.7, .1, 2.2), np.clip(S*1.1, .12, 2.4))[..., None]; P0 = P0 - back_*(np.where(fin, np.clip(S*.6, 0, 1.8), 0)[..., None] if view == 'side' else 0); P1 = P0 + back_*t; n = A2.size; uv = np.stack([(A2 - D.a0)/(D.a1 - D.a0), (Z2 - D.z0)/(D.z1 - D.z0)], -1); I_ = np.arange(n).reshape(A2.shape); F = []; edges = {}; use = use & keep
    for i, j in np.argwhere(use[:-1, :-1].astype(int) + use[1:, :-1] + use[:-1, 1:] + use[1:, 1:] >= 3):
        k_ = [(i, j), (i, j+1), (i+1, j+1), (i+1, j)]; k_ = [int(I_[k]) for k in k_ if use[k]]
        if max(S.flat[k] for k in k_) <= 0 or view == "front" and np.ptp(jump.flat[k_]) > 14 and Z2.flat[k_[0]] < 76: continue
        F.append(tuple(k_))
        for x_, y_ in zip(k_, k_[1:] + k_[:1]): edges[(x_, y_)] = 1
    rim = [(x_, y_) for x_, y_ in edges if (y_, x_) not in edges]; flip = (sgn < 0) if view == "side" else True; F0 = F[:]; F = [f[::-1] if flip else f for f in F0] + [tuple(k + n for k in (f if flip else f[::-1])) for f in F0] + [((x_, y_, y_ + n, x_ + n) if flip else (y_, x_, x_ + n, y_ + n)) for x_, y_ in rim]
    V = np.concatenate([P0.reshape(-1, 3), P1.reshape(-1, 3)]); UV_ = np.concatenate([uv.reshape(-1, 2)]*2); k = np.unique(np.concatenate([np.array(f) for f in F])); r_ = np.full(len(V), -1); r_[k] = np.arange(len(k)); return V[k], [tuple(int(r_[i]) for i in f) for f in F], UV_[k]
def hd_place(T, Z):
    """point of the hair volume at section angle T (0 = front, + = character's left) and height Z"""
    L, R_, F_, B_ = hd_ends(Z); c = hd_mid(Z); sn, cs = np.sin(T), np.cos(T); e = 2/HD_E; x = np.where(sn > 0, L, R_)*np.sign(sn)*np.abs(sn)**e; f = c + np.where(cs > 0, F_ - c, c - B_)*np.sign(cs)*np.abs(cs)**e
    return x, np.where(cs > 0, np.maximum(hd_front(x, Z)[0], c), f), c
def drawn_volume():
    """one closed hair volume between the two drawn outlines, its lower edge cut along the drawn lock tips: the front drawing counts in front, the side drawing at the side"""
    global FACE_T
    if FACE_T is None: FACE_T = hd_face(_GX, _GZ) + 2.4
    nt, nz = 481, 270; th = np.linspace(-np.pi, np.pi, nt); t = np.linspace(0, 1, nz)**1.35; r = np.linspace(0, 1, 9)[:-1]; top = HD_TOP - 3; z = np.concatenate([top + 5*np.sqrt(1 - r*r), top - (top - DS.z0 - 2)*t]); r = np.concatenate([r, np.ones(nz)])
    T, Z = np.meshgrid(th, z); R = r[:, None]*np.ones_like(T)
    def place(T, Z): x, f, c = hd_place(T, Z); return x*R, c + (f - c)*R, c
    def skin(x, f, Z):
        P = np.stack([x, f, Z + CHIN], -1); s = P.reshape(-1, 3)
        for i in np.nonzero(Z.ravel() < 125)[0]:
            h_ = HEAD_BVH.find_nearest(Vector(s[i])); n = np.array(h_[1]); o = np.array(h_[0]); n = n if n @ (o - (0, -8, CHIN + 55)) > 0 else -n; k = (s[i] - o) @ n
            if k < 1.4: s[i] += n*(1.4 - k)
        return P
    def look(P, Z, c):
        x, f = P[..., 0], P[..., 1]; az = np.degrees(np.arctan2(np.abs(x), f - c)); w = smooth(47, 58, az) if _d.get('hairline') else smooth(0, 1, (az - lerp(59, 47, smooth(60, 84, Z)))/lerp(7, 11, smooth(60, 84, Z))); return x, f, w
    def edge(P, Z, c):
        x, f, w = look(P, Z, c); az = np.degrees(np.arctan2(np.abs(x), f - c)); w = np.where(Z < 66, np.minimum(w, smooth(70, 80, az)), w); s = lerp(DF.at(DF.S, x*.97, Z), DS.at(DS.S, c + (f - c)*.95, Z), w)
        if _d.get('hairline'): hl = np.array(_d['hairline'], float); e_ = (Z - np.interp(f, hl[:, 0], hl[:, 1]))*.8; s = DF.at(DF.S, x*.97, Z)
        if _d.get('hairline') and 'behind_ear' in _d: be = np.array(_d['behind_ear'], float); e_ = np.maximum(e_, np.minimum(be[-1, 0] - Z, np.interp(Z, be[:, 0], be[:, 1]) - f)*.8); e_ = np.minimum(e_, (Z - be[0, 0])*.8)          # ends at the lowest given height, otherwise it runs down the whole neck
        if _d.get('hairline'): s = lerp(np.where(np.abs(x) > 28, np.maximum(np.minimum(s, e_), -9), s), e_, smooth(42, 50, az))
        return np.where(Z > 104, 9., np.minimum(s, 9))
    x, f, c = place(T, Z); P = skin(x, f, Z); S = edge(P, Z, c); w_ = look(P, Z, c)[2]; S = np.where((w_ > .02) & (w_ < .98) | (Z < 34), PIC.blur(np.clip(S, -6, 6), 2), S); S = np.where((np.abs(x) > 30) & (Z < 80) & (f > 5), PIC.blur(np.clip(S, -4, 4), 2), S); S = np.where(Z < 46, lerp(S, PIC.blur(np.clip(S, -6, 6), 5), smooth(46, 40, Z)), S)
    du = np.maximum(np.linalg.norm(np.gradient(P, axis=1), axis=-1), .3); dv = np.maximum(np.abs(np.gradient(Z, axis=0)), .3); gu, gv = np.gradient(S, axis=1)/du, np.gradient(S, axis=0)/dv; g2 = np.maximum(gu**2 + gv**2, .15); st = np.where(Z < 45, 1.9, .95); near = (S <= 0) & (S > -st)      # border points move onto the drawn line
    mu, mv = np.where(near, -S*gu/g2, 0), np.where(near, -S*gv/g2, 0); n_ = np.maximum(np.hypot(mu/du, mv/dv), 1); T2 = np.clip(T + mu/n_/du*(th[1] - th[0]), -np.pi, np.pi); Z2 = Z - mv/n_/dv*np.abs(np.gradient(Z, axis=0)); x, f, c = place(T2, Z2); P = skin(x, f, Z2); use = S > -st
    a, b = np.gradient(P, axis=1), np.gradient(P, axis=0); a[:, 0] = a[:, -1] = P[:, 1] - P[:, -2]; N = norm(np.cross(b, a) + 1e-9); N = np.where((np.sum(N*(P - np.stack([0*c, c, np.minimum(Z2, 90) + CHIN], -1)), -1) < 0)[..., None], -N, N); P1 = P - N*np.clip(S*.8, .1, 1.6)[..., None]
    n = P[..., 0].size; I = np.arange(n).reshape(T.shape); F0 = []; E = {}
    for i, j in np.argwhere(use[:-1, :-1].astype(int) + use[1:, :-1] + use[:-1, 1:] + use[1:, 1:] >= 3):
        k = [q for q in ((i, j), (i, j+1), (i+1, j+1), (i+1, j)) if use[q]]
        if max(S[q] for q in k) <= 0: continue
        k = [int(I[q]) for q in k]; F0.append(tuple(k))
        for q in zip(k, k[1:] + k[:1]): E[q] = 1
    seam = lambda q: q % nt in (0, nt - 1); rim = [q for q in E if q[::-1] not in E and not (seam(q[0]) and seam(q[1])) and min(q) >= nt]
    V = P.reshape(-1, 3); q = F0[len(F0)//2]; o = np.cross(V[q[1]] - V[q[0]], V[q[2]] - V[q[0]]) @ N.reshape(-1, 3)[q[0]] > 0
    F = [f_ if o else f_[::-1] for f_ in F0] + [tuple(k + n for k in (f_[::-1] if o else f_)) for f_ in F0] + [((y, x_, x_ + n, y + n) if o else (x_, y, y + n, x_ + n)) for x_, y in rim]
    global HD_V; v_ = np.linspace(0, 1, len(z)); HD_V = lambda q, z_=z.copy(), v_=v_: np.interp(-q, -z_, v_)
    # one picture for the whole volume, blended where the two drawings meet
    v = np.linspace(0, 1, len(z)); H, W = 1024, 2048; vt = np.linspace(0, 1, H); ut = np.linspace(-np.pi, np.pi, W); zz = np.interp(vt, v, z); TT, ZZ = np.meshgrid(ut, zz); jj, ii = (TT + np.pi)/(2*np.pi)*(nt - 1), np.interp(vt, v, np.arange(len(z)))[:, None]*np.ones(W); a_, b_ = np.minimum(ii.astype(int), len(z) - 2), np.minimum(jj.astype(int), nt - 2); y, w = (ii - a_)[..., None], (jj - b_)[..., None]
    PT = skin(*place_flat(place, T, Z), Z); Q = (PT[a_, b_]*(1-w) + PT[a_, b_+1]*w)*(1-y) + (PT[a_+1, b_]*(1-w) + PT[a_+1, b_+1]*w)*y; cc = hd_mid(ZZ); x, f, w = look(Q, ZZ, cc)
    if _d.get('hairline'):
        n_ = np.cross(np.gradient(PT, axis=0), np.gradient(PT, axis=1)); n_ = np.stack([PIC.blur(n_[..., k_], 3) for k_ in range(3)], -1); an = np.degrees(np.arctan2(np.abs(n_[..., 0]), n_[..., 1]*np.sign(np.sum(n_[..., 1]*np.cos(T))))); an = np.where(np.cos(T) < 0, 180, an); an = PIC.blur(an, 2)[..., None]; w = smooth(44, 58, ((an[a_, b_]*(1-(jj - b_)[..., None]) + an[a_, b_+1]*(jj - b_)[..., None])*(1-y) + (an[a_+1, b_]*(1-(jj - b_)[..., None]) + an[a_+1, b_+1]*(jj - b_)[..., None])*y)[..., 0])
    pick = lambda D, a: np.stack([D.at(D.C[..., k], a, ZZ) for k in range(3)], -1); im = lerp(pick(DF, x*.97), pick(DS, cc + (f - cc)*.95), w[..., None])
    if _d.get('temple'): td_ = np.degrees(np.abs(TT)); im = lerp(im, np.array(DF.med), (.85*smooth(84, 74, ZZ)*smooth(38, 48, td_)*smooth(98, 80, td_))[..., None])      # neither drawing shows this corner straight on: plain hair instead of a stretched picture
    if DB: im = lerp(im, pick(DB, -x*.95), (smooth(118, 134, np.degrees(np.arctan2(np.abs(x), f - cc)))*smooth(_d['back'].get('from', 20), _d['back'].get('from', 20) + 14, ZZ))[..., None])
    if _d.get('under_layer'): im = im*(1 - .45*smooth(_d['under_layer'], _d['under_layer'] - 6, ZZ)*smooth(112, 128, np.degrees(np.abs(TT))))[..., None]      # the hair below the upper layer at the back lies in shadow
    if _d.get('crown', True):                     # seen from above no drawing helps: strands painted from the crown outwards instead of a stretched picture
        lo_ = lerp(HD_TOP - 8.5, HD_TOP - 13.5, smooth(100, 125, np.degrees(np.abs(TT)))); m_ = smooth(lo_, lo_ + 4, ZZ)          # only above the drawn parting
        rd = np.maximum(np.hypot(x, f - cc), .5); g_ = np.random.default_rng(7); dk, lt = np.zeros(TT.shape), np.zeros(TT.shape)
        for q_ in range(46):
            t0, r0, w1, sw = (q_ + g_.uniform(-.35, .35))/46*2*np.pi - np.pi, g_.uniform(6, 32), g_.uniform(.35, 1.0), g_.uniform(-.25, .25); dt = np.abs((TT - t0 - sw*rd/60 + np.pi) % (2*np.pi) - np.pi)*rd
            e_ = np.exp(-(dt/(w1*(1 + rd/45)))**2)*smooth(r0, r0 + 10, rd); (dk if q_ % 4 else lt)[:] = np.maximum(dk if q_ % 4 else lt, e_*(1 if q_ % 4 else smooth(26, 38, rd)*smooth(62, 48, rd)))
        md = np.array(DF.med); top_ = md*(1 - .62*dk*(1 - .5*lt))[..., None] + (.085*lt*(1 - dk))[..., None]; im = lerp(im, top_, m_[..., None])
    uv = np.stack([(T2 + np.pi)/(2*np.pi), np.interp(-Z2, -z, v)], -1).reshape(-1, 2); V = np.concatenate([V, P1.reshape(-1, 3)]); uv = np.concatenate([uv, uv]); k = np.unique(np.concatenate([np.array(f_) for f_ in F])); r_ = np.full(len(V), -1); r_[k] = np.arange(len(k)); return V[k], [tuple(int(r_[i]) for i in f_) for f_ in F], uv[k], im
def place_flat(place, T, Z): x, f, _ = place(T, Z); return x, f
print('! neck hair in the front drawing', [(z_, round(float((DF.at(DF.M.astype(float), np.arange(20, 60, .5), np.full(80, float(z_))) > .5).sum()/2), 1)) for z_ in range(8, 50, 4)])
def drawn_locks(L):
    """separate solid locks with pointed tips: [root angle in degrees, root height, tip x, tip f, tip z, width, bow outwards, bow upwards, bow sideways, 0 = lies on the head .. 1 = stands upright]"""
    V, F, UV = [], [], []; ns, nk = 26, 10; s = np.linspace(0, 1, ns)
    for q in L:
        T = np.radians(q[0]); x, f, c = [float(v) for v in hd_place(np.array(T), np.array(float(q[1])))]; A = np.array((x, f, q[1])); B = np.array(q[2:5], float); out = norm(np.array((x, f - c, 0.))); up_ = q[9] if len(q) > 9 else 0.; ref = norm(out*(1 - up_) + np.cross((0, 0, 1.), out)*up_*np.sign(q[0])); A = A - out*(2.2 + 7*up_); M = (A + B)/2 + out*q[6] + np.array((0, 0, q[7])) + np.cross((0, 0, 1.), out)*(q[8] if len(q) > 8 else 0); C = 2*M - (A + B)/2
        P = (1-s)[:, None]**2*A + 2*(s*(1-s))[:, None]*C + s[:, None]**2*B; D = norm(np.gradient(P, axis=0)); N = ref - np.sum(D*ref, -1)[:, None]*D; N = norm(N + 1e-6); S_ = np.cross(D, N); w = q[5]/2*np.interp(s, [0, .2, .45, .62, .78, .9, 1], [.75, 1, .92, .66, .36, .16, .01]); t = np.minimum(w*.5, 2.4 + 1.2*up_)
        an = np.linspace(0, 2*np.pi, nk, endpoint=False); R_ = P[:, None] + S_[:, None]*(w[:, None]*np.cos(an))[..., None] + N[:, None]*(t[:, None]*np.where(np.sin(an) > 0, 1, .45)*np.sin(an))[..., None]; n = len(V)*ns*nk; V.append(R_.reshape(-1, 3))
        L_, Q_, F_, B_ = hd_ends(R_[..., 2]); cc = hd_mid(R_[..., 2]); az = np.arctan2(R_[..., 0]/np.where(R_[..., 0] > 0, L_, Q_), (R_[..., 1] - cc)/np.where(R_[..., 1] > cc, F_ - cc, cc - B_)); UV.append(np.stack([.5 + (T + (az - T + np.pi) % (2*np.pi) - np.pi)/(2*np.pi), HD_V(np.maximum(R_[..., 2], _d['under_layer'] + 5) if _d.get('under_layer') and q[1] > 80 else R_[..., 2])], -1).reshape(-1, 2)); I = np.arange(ns*nk).reshape(ns, nk) + n
        F += [(int(I[i, j]), int(I[i, (j+1) % nk]), int(I[i+1, (j+1) % nk]), int(I[i+1, j])) for i in range(ns-1) for j in range(nk)] + [tuple(int(v) for v in I[0]), tuple(int(v) for v in I[-1][::-1])]
    V = np.concatenate(V); V[:, 2] += CHIN; return V, F, np.concatenate(UV)
HAIR_DR = []
def build_drawn():
    for nm, D, w_ in (("front", DF, 0), ("side", DS, 0)):
        n_ = 1024; im = PIC.crop(np.concatenate([D.C, np.ones(D.C.shape[:2] + (1,))], -1), 0, 0, D.W, D.H, n_, n_)[..., :3]; material("Hair_Drawn_" + nm.title(), PAL['hair'], PAL['hair'], make_image(f"hair_{nm}_basecolor", im), rough=.6, pos=.12, soft=.06, rim=0, cel=1)
    V, F, UV, im = drawn_volume(); material("Hair_Drawn_Volume", PAL['hair'], PAL['hair'], make_image("hair_volume_basecolor", np.clip(im, 0, 1)), rough=.6, pos=.12, soft=.06, rim=0, cel=1); o = new_object("Char_Hair_Volume", V, F, "Char_Hair", MAT["Hair_Drawn_Volume"], uv=UV, recalc=False); o.visible_shadow = False; HAIR_DR.append(o); print("! drawn hair volume", len(V), "points")
    if _d.get('locks'):
        V, F, UV = drawn_locks(_d['locks']); o = new_object("Char_Hair_Locks", V, F, "Char_Hair", MAT["Hair_Drawn_Volume"], uv=UV, recalc=True); o.visible_shadow = False; HAIR_DR.append(o); print("! drawn hair locks", len(_d['locks']))
    for nm, D, sg in (("Front", DF, 1), ("Side_L", DS, 1), ("Side_R", DS, -1)):
        V, F, UV = drawn_shell(D, nm.split("_")[0].lower(), sg); o = new_object("Char_Hair_" + nm, V, F, "Char_Hair", MAT["Hair_Drawn_" + nm.split("_")[0]], uv=UV, recalc=False); o.visible_shadow = False; HAIR_DR.append(o); print("! drawn hair", nm, len(V), "points")
