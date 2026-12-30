# =====================================================================
#  BODY  -  one connected mesh: torso + arms + hands + legs + feet
# =====================================================================
# rows: zf zs zb  w  yf yc yb   (figure height in reference pixels)
TORSO = np.array(cfg('body.torso_rows'), float)
if part('skirt'):                             # hips stay inside the drawn skirt
    _w = np.array(sorted(cfg('skirt.half_width'))); _i = TORSO[:, 1] < cfg('skirt.waist_height') - 5; TORSO[_i, 3] = np.minimum(TORSO[_i, 3], np.interp(TORSO[_i, 1], _w[:, 0], _w[:, 1]) - np.interp(TORSO[_i, 1], [530, 575], [9.5, 6]))
TORSO_N = cfg('body.torso_squareness')
NS = 32                                   # torso segments
ARM_R0, ARM_R1, ARM_C = 3, 9, (6, 10)      # armhole: rows 3..9, columns 6..10 -> 20 boundary verts
SHOULDER, ELBOW, WRIST, HAND = np.array(cfg('body.shoulder'), float), np.array(cfg('body.elbow'), float), np.array(cfg('body.wrist'), float), None
def arm_axis(t):
    """t: 0 shoulder, 1 elbow, 2 wrist"""
    return cspline(np.array([[58, -9, 765] if ELBOW[2] < SHOULDER[2] - 60 else 2*SHOULDER - ELBOW, SHOULDER, ELBOW, WRIST, WRIST + np.array(cfg('body.hand_direction'))*120*[.65, 1, 1.009] + [0, 4, 0]], float), np.asarray(t, float) + 1)
def torso_grid(off=0., rows=None, taper=None):
    T = TORSO if rows is None else rows; a = np.linspace(0, 2*np.pi, NS + 1)[:-1]; out = []
    for i, r in enumerate(T):
        o = off if np.isscalar(off) else off[i]; s = np.abs(np.cos(a))**1.6
        x, f = ring(a, r[3] + o, r[4] + o, r[5], r[6] - o, TORSO_N[i], 2.3); z = np.where(np.cos(a) >= 0, lerp(r[1], r[0], s), lerp(r[1], r[2], s))
        out.append(np.stack([x, f, z], 1))
    return np.array(out)
def arm_ring(c, axis, rx, rf, n=20, ref=(0., 1., 0.)):
    """ring of n verts around axis; index 0 = top/outside, winding matches the armhole loop"""
    ax = norm(np.asarray(axis, float)); F_ = norm(np.array(ref) - ax*np.dot(ref, ax)); O = np.cross(ax, F_)   # O points outward (+x, up)
    if O[0] < 0: O = -O
    th = np.linspace(0, 2*np.pi, n + 1)[:-1] + np.pi*0
    return np.asarray(c) + O[None]*np.cos(th)[:, None]*rx + F_[None]*np.sin(th)[:, None]*rf
class Shell:
    """quad mesh builder for the left half limbs, mirrored on request"""
    def __init__(s): s.V, s.F, s.part, s.par = [], [], [], []
    def verts(s, P, part, par):
        i = len(s.V); s.V += [np.asarray(p, float) for p in P]; s.part += [part]*len(P); s.par += list(np.broadcast_to(par, len(P))); return list(range(i, i + len(P)))
    def bridge(s, A, B, closed=True):
        n = len(A)
        for j in range(n if closed else n - 1): s.F.append((A[j], A[(j+1) % n], B[(j+1) % n], B[j]))
def armhole_loop(sgn):
    c0, c1 = ARM_C; r0, r1 = ARM_R0, ARM_R1
    L = [(r0, c) for c in range(c0, c1)] + [(r, c1) for r in range(r0, r1)] + [(r1, c) for c in range(c1, c0, -1)] + [(r, c0) for r in range(r1, r0, -1)]
    if sgn < 0: L = [(r, (NS - c) % NS) for r, c in L]
    return L
def build_torso_arms(sh, off, arm_rows, neck_cap=False):
    """arm_rows: list of (t, radius_x, radius_f, wrinkle fn or None)"""
    G = torso_grid(off); nr = len(G); I = []
    for r in range(nr): I.append(sh.verts(G[r], 'torso', r))
    hole = set((r, c) for r in range(ARM_R0, ARM_R1) for c in range(*ARM_C)) | set((r, NS - 1 - c) for r in range(ARM_R0, ARM_R1) for c in range(*ARM_C))
    for r in range(nr - 1):
        for c in range(NS):
            if (r, c) not in hole: sh.F.append((I[r][c], I[r][(c+1) % NS], I[r+1][(c+1) % NS], I[r+1][c]))
    ends = {}
    for sgn in (1, -1):
        loop = [I[r][c] for r, c in armhole_loop(sgn)]
        P = np.array([sh.V[i] for i in loop]) * [sgn, 1, 1]
        rings = []
        for t, rx, rf, wr in arm_rows:
            c = arm_axis(t); ax = arm_axis(t + .02) - arm_axis(t - .02); R = arm_ring(c, ax, rx, rf)
            if wr is not None:
                th = np.linspace(0, 2*np.pi, 21)[:-1]; R = R + norm(R - c) * wr(t, th)[:, None]
            rings.append(R)
        best = (0, 3, -1)          # ring 'outside' vertex meets the top centre of the armhole, winding front -> top -> back
        prev = loop
        for (t, *_), R in zip(arm_rows, rings):
            cur = sh.verts(np.roll(R[::best[2]], best[1], 0) * [sgn, 1, 1], 'arm' + 'LR'[sgn < 0], t); sh.bridge(prev, cur); prev = cur
        ends[sgn] = prev
    return I, ends

# ---------- hand ----------------------------------------------------------
# palm frame: D down the hand, W towards the thumb (forward), N out of the back of the hand
HD = norm(np.array(cfg('body.hand_direction'), float)); HS_ = cfg('body.hand_scale'); HW = np.array((0., 1., 0.)); HN = np.cross(HW, HD); HN = HN if HN[0] > 0 else -HN
HO = WRIST - [1, 0, 0] + HD*cfg('body.hand_out')          # hand_out: how much further the palm comes out of the sleeve
def hand_pt(d, w, n): return HO + (HD*d + HW*w + HN*n)*HS_
FINGERS = cfg('body.fingers')
THUMB = cfg('body.thumb')
NOINK = set(); FJ = {}      # finger joint positions for the rig (left hand)
def add_hand(sh, end, sgn):
    M = np.array((sgn, 1, 1)); part = 'hand' + 'LR'[sgn < 0]
    E = np.array([sh.V[i] for i in end]) * M; q = E - HO; ew, en = q @ HW, q @ HN
    # palm rings: 20 verts = 9 x 3 grid perimeter; start index matched by angle
    gw = np.linspace(1, -1, 9)
    per = [(gw[i], 1) for i in range(9)] + [(-1, 0)] + [(gw[i], -1) for i in range(8, -1, -1)] + [(1, 0)]      # 20
    def palm(d, W0, Wc, N0, Nc, th_=0.):
        P = []
        for w, n in per:
            nn = n * N0 * (1 - .45*abs(w)**3.0); ww = w*W0*(1 if n else 1.06); P.append(hand_pt(d, Wc + ww, Nc + nn + (1.0*(1-w*w) if n > 0 else 1.4*(w*w) - .4 - th_*max(w, 0)*(1.6 - w)/.6)))
        return np.array(P)
    rows = [(4, 12.0, 0, 8.0, 0, .6), (13, 13.4, .2, 8.2, -.2, 3.2), (23, 15.4, .1, 8.0, -.1, 4.2), (33, 16.4, -.5, 7.4, .1, 2.4), (42, 16.4, -.9, 6.2, .4, .2)]
    R0 = palm(*rows[0]); best = min(((np.linalg.norm(np.roll(R0[::d], k, 0) - E, axis=1).sum(), k, d) for k in range(20) for d in (1, -1)), key=lambda z: z[0]); k, d = best[1], best[2]
    inv = {}                                       # perimeter index -> position in rolled ring
    order = np.roll(np.arange(20)[::d], k)
    prev = end; ids = []
    thumb_rows = (1, 2, 3)
    for ri, row in enumerate(rows):
        P = palm(*row); v = sh.verts(P * M, part, row[0]); ids.append(v); cur = [v[o] for o in order]
        n = 20
        for j in range(n):
            o1, o2 = order[j], order[(j+1) % n]
            if ri in (2, 3) and {o1, o2} <= {18, 19, 0, 1}  and {o1, o2} in ({18, 19}, {19, 0}): continue   # thumb opening on the index side
            sh.F.append((prev[j], prev[(j+1) % n], cur[(j+1) % n], cur[j]))
        prev = cur
    last = ids[-1]
    # knuckle row: middle line verts between fingers
    mid = {0: last[19], 8: last[9]}; top = {i: last[i] for i in range(9)}; bot = {i: last[18 - i] for i in range(9)}
    for i in range(1, 8): mid[i] = sh.verts([(sh.V[top[i]] + sh.V[bot[i]])/2 - HD*M*.3], part, 42)[0]
    flip = d; webs = set(mid.values()) - {mid[0], mid[8]}
    def quadring(A, B):                             # orientation is repaired by recalc afterwards
        sh.bridge(A, B)
    for fi, (name, kn, L, rad, tilt, spread) in enumerate([(a, k, l*HS_, r*HS_, *o) for a, k, l, r, *o in FINGERS]):
        a = fi*2; base = [top[a], top[a+1], top[a+2], mid[a+2], bot[a+2], bot[a+1], bot[a], mid[a]]
        P0 = hand_pt(*kn); seg = [(0, 0), (.08, 1.02), (.20, .98), (.36, .97), (.46, 1.05), (.55, .98), (.68, .92), (.77, .97), (.85, .91), (.93, .77), (.985, .47)]
        js = [P0]; pos = P0.copy(); dirs = []
        bend = [tilt, tilt + .36*cfg('body.finger_curl'), tilt + .60*cfg('body.finger_curl')]
        def fdir(b): return norm(HD*math.cos(b) - HN*math.sin(b) + HW*spread)
        cut = [0, .46, .77, 1.0]
        for s in range(3): js.append(js[-1] + fdir(bend[s])*L*(cut[s+1]-cut[s]))
        FJ[name] = [p.copy() for p in js]
        cur = base; k8 = [(1, .75), (0, 1.05), (-1, .75), (-1.12, 0), (-1, -.75), (0, -1.05), (1, -.75), (1.12, 0)]
        for t, rr in seg[1:]:
            s = min(int(np.searchsorted(cut, t, side='right') - 1), 2); u = (t - cut[s])/(cut[s+1]-cut[s]); c = lerp(js[s], js[s+1], u)
            b = np.interp(t, [0, .34, .46, .58, .77, .88], [bend[0], bend[0], (bend[0]+bend[1])/2, bend[1], (bend[1]+bend[2])/2, bend[2]]); D_ = fdir(b); W_ = norm(HW - D_*np.dot(HW, D_)); N_ = np.cross(W_, D_); N_ = N_ if N_ @ HN > 0 else -N_
            r = rad*rr*(1 - cfg('body.finger_taper')*t); ring8 = [c + W_*w*r*.80 + N_*n*r*.86 for w, n in k8]; v = sh.verts(np.array(ring8)*M, part, 100 + fi*10 + t*9.9); quadring(cur, v); cur = v
        tipc = sh.verts([(js[3] + fdir(bend[2])*.4)*M], part, 100 + fi*10 + 9.9)[0]
        for j in range(8): sh.F.append((cur[j], cur[(j+1) % 8], tipc))
    # thumb
    base = [ids[1][18], ids[1][19], ids[1][0], ids[2][0], ids[3][0], ids[3][19], ids[3][18], ids[2][18]]
    J = [hand_pt(*p) for p in THUMB]; FJ["Thumb"] = [p.copy() for p in J]
    cur = base; Bc = np.mean([sh.V[i] for i in base], 0)*M
    tp = [(.15, 7.6), (.45, 6.9), (.8, 6.0), (1.05, 5.7), (1.4, 5.0), (1.8, 4.9), (2.05, 5.2), (2.35, 5.0), (2.65, 4.2), (2.87, 3.0), (2.97, 1.7)]
    prev8 = np.array([sh.V[i]*M for i in base])
    for t, r in ((a_, b_*HS_) for a_, b_ in tp):
        s = min(int(t), 2); c = lerp(J[s], J[s+1], t - s); D_ = norm(J[min(s+1, 3)] - J[max(s, 0)]) if t < 2.4 else norm(J[3]-J[2])
        a1 = prev8[2] - prev8[6]; U1 = norm(a1 - D_*(a1@D_)); U2 = np.cross(D_, U1); th = np.arange(8)*np.pi/4
        R = np.array([c + U1*np.cos(q)*r*.92 + U2*np.sin(q)*r*.86 for q in th]); bk = min(((np.linalg.norm(np.roll(R[::dd], kk, 0) - prev8 - (R.mean(0)-prev8.mean(0)), axis=1).sum(), kk, dd) for kk in range(8) for dd in (1, -1)), key=lambda z: z[0]); R = np.roll(R[::bk[2]], bk[1], 0)
        v = sh.verts(R*M, part, 140 + t*3.3); quadring(cur, v); cur = v; prev8 = R
    # melt the thumb root into the palm
    P_ = np.array(sh.V); nb = {}
    for f_ in sh.F:
        for a_, b_ in zip(f_, f_[1:] + f_[:1]): nb.setdefault(a_, set()).add(b_); nb.setdefault(b_, set()).add(a_)
    hub = set(base); r1 = hub | {q for i in hub for q in nb[i]}; r2 = r1 | {q for i in r1 for q in nb[i]}; fix = set(prev)
    for _ in range(7):
        W_2 = P_.copy()
        for i in r2 - fix: W_2[i] = lerp(P_[i], np.mean([P_[q] for q in nb[i]], 0), .5 if i in r1 else .3)
        P_ = W_2
    sh.V = [v for v in P_]; NOINK.update(webs)
    tipc = sh.verts([J[3]*M], part, 149.9)[0]
    for j in range(8): sh.F.append((cur[j], cur[(j+1) % 8], tipc))

# ---------- legs -------------------------------------------------------------
# z, centre x, centre f, half width, half depth
LEG = cfg('body.leg_rows')
def leg_axis(z):
    L = np.array(LEG)[::-1]; return np.stack([-np.interp(z, L[:, 0], L[:, 1]), np.interp(z, L[:, 0], L[:, 2]), np.asarray(z, float)*1.0], -1)
FT_ = cfg('body.feet'); _fa = math.radians(FT_["angle"])
def foot_place(P):
    """moves the standard left foot (middle x 28.2, forward 15) to its place in the drawing: size, turned out by an angle, position"""
    P = np.array(P, float); x, f = (P[..., 0] - 28.2)*FT_["scale"][0], (P[..., 1] - 15)*FT_["scale"][1]; P[..., 0] = FT_["centre"][0] + x*math.cos(_fa) + f*math.sin(_fa); P[..., 1] = FT_["centre"][1] + f*math.cos(_fa) - x*math.sin(_fa); return P
def foot_forward(P):
    """the reverse: forward coordinate of a point in the standard foot (either side)"""
    return ((np.abs(P[:, 0]) - FT_["centre"][0])*math.sin(_fa) + (P[:, 1] - FT_["centre"][1])*math.cos(_fa))/FT_["scale"][1] + 15
def leg_rings(off=0., z_hi=None):
    """rings of 20 verts, left leg, from the hip to the toes"""
    th = np.linspace(0, 2*np.pi, 21)[:-1]; out = []
    for z, x, f, w, d in LEG:
        if z_hi and z > z_hi: continue
        calf = 1 + .0*th; out.append((z, np.stack([-x + (w+off)*np.sin(th), f + (d+off)*np.cos(th)*np.where(np.cos(th) > 0, .97, 1.03), np.full(20, float(z))], 1)))
    # foot: rings pivot from horizontal (ankle) to vertical (toes)
    for ang, c, w, h in ((22,(23.4,-14,60),14.6,20),(45,(24.6,-7,46),15.4,22),(66,(26,6,36),16.2,18.5),(82,(27.4,22,29),17.2,14),(90,(28.2,38,25),18.2,10.5),(92,(28.4,52,22),17.4,8.5),(94,(28.2,62,20),13.5,6.5)):
        q = math.radians(ang); dn = np.array((0, math.cos(q), math.sin(q)))   # 'front' direction of the ring rotates up
        out.append((-ang, foot_place(np.stack([c[0] + (w+off)*np.sin(th), c[1] + (h+off)*np.cos(th)*dn[1], c[2] + (h+off)*np.cos(th)*dn[2]], 1))))
    return out

def relax_armhole(sh, it=6):
    """smooth the shoulder junction so torso and sleeve flow into each other"""
    V = np.array(sh.V); nb = [set() for _ in V]
    for f in sh.F:
        for a, b in zip(f, f[1:] + f[:1]): nb[a].add(b); nb[b].add(a)
    hub = set()
    for sgn in (1, -1): hub |= {r*NS + c for r, c in armhole_loop(sgn)}
    r1 = hub | {n for i in hub for n in nb[i]}; r2 = r1 | {n for i in r1 for n in nb[i]}
    for _ in range(it):
        W = V.copy()
        for i in r2: W[i] = lerp(V[i], np.mean([V[n] for n in nb[i]], 0), .5 if i in r1 else .22)
        V = W
    sh.V = [v for v in V]
SHOULDER_LINE = np.array(cfg('body.shoulder_line'))     # traced shoulder silhouette
def square_shoulders(sh, inset=0.):
    """push the shoulder cap out to the traced front silhouette"""
    V = np.array(sh.V); C = np.array((58., 684.)); L = SHOULDER_LINE - C; la, lr = np.arctan2(L[:, 1], L[:, 0]), np.hypot(L[:, 0], L[:, 1]) - inset; o_ = np.argsort(la)
    for sg in (1, -1):
        q = V[:, [0, 2]]*[sg, 1] - C; r_ = np.hypot(q[:, 0], q[:, 1]); th = np.arctan2(q[:, 1], q[:, 0]); m = (V[:, 0]*sg > 38) & (q[:, 1] > -4) & (r_ > 4); g = np.linspace(la.min(), la.max(), 40)
        cur = np.array([max((r_[m & (np.abs(th - a_) < .13)]*np.cos(th[m & (np.abs(th - a_) < .13)] - a_)).max(initial=20.), 20.) for a_ in g]); cur = np.convolve(np.pad(cur, 2, mode='edge'), [.1, .2, .4, .2, .1], 'valid')
        k = np.interp(th, la[o_], lr[o_])/np.interp(th, g, cur); w = smooth(8, 34, r_)*smooth(-.02, .25, th)*smooth(38, 50, V[:, 0]*sg)*m; V[:, 0] += sg*q[:, 0]*(k - 1)*w; V[:, 2] += q[:, 1]*(k - 1)*w
    sh.V = [v for v in V]
def build_body():
    sh = Shell()
    armr = [(.14,14.5,17,None),(.32,14,16.5,None),(.55,13.4,15,None),(.78,12.8,13.6,None),(.92,12.2,13,None),(1.0,12.2,12.8,None),(1.08,12.6,12.8,None),(1.25,13,13.4,None),(1.5,11.8,13,None),(1.75,9.8,12.2,None),(1.92,8.8,11.8,None),(2.0,8.7,11.9,None)]
    armr = [(t, *(lerp(1, HS_, float(smooth(1.3, 1.95, t)))*r for r in (a, b_)), w) for t, a, b_, w in armr]; I, ends = build_torso_arms(sh, 0., armr); relax_armhole(sh, 4)
    if len(SHOULDER_LINE): square_shoulders(sh, 4.5)
    for sgn in (1, -1): add_hand(sh, ends[sgn], sgn)
    # neck stump cap
    c = sh.verts([np.array((0, -4, 765.))], 'torso', 0)[0]
    for j in range(NS): sh.F.append((I[0][(j+1) % NS], I[0][j], c))
    # crotch: 3 bridge verts between front centre and back centre, leg loop = 17 + 3 = 20
    lastr = I[-1]; fr, bk = sh.V[lastr[0]], sh.V[lastr[16]]
    cv = sh.verts([np.array((0, lerp(fr[1], bk[1], q), 526 - 27*math.sin(math.pi*q)**.8)) for q in (.25, .5, .75)], 'torso', 16.5)
    for sgn in (1, -1):
        half = [lastr[(j*sgn) % NS] for j in range(17)] + cv[::-1]
        P = np.array([sh.V[i] for i in half]) * [sgn, 1, 1]; prev = half; first = True
        for z, R in leg_rings():
            if first:
                best = min(((np.linalg.norm(np.roll(R[::d], k, 0) - P, axis=1).sum(), k, d) for k in range(20) for d in (1, -1)), key=lambda q: q[0]); first = False
            R = np.roll(R[::best[2]], best[1], 0); cur = sh.verts(R * [sgn, 1, 1], 'leg' + 'LR'[sgn < 0], z); sh.bridge(prev, cur); prev = cur
        c = sh.verts([np.mean([sh.V[i] for i in prev], 0) + [0, 3, 0]], 'leg' + 'LR'[sgn < 0], -95)[0]
        for j in range(20): sh.F.append((prev[j], prev[(j+1) % 20], c))
    return sh
bsh = build_body()
_bv = np.array(bsh.V)
BODY = new_object("Char_Body", _bv, bsh.F, "Char_Body", MAT["Skin_Body"], uv=np.stack([_bv[:, 0]/280+.5, _bv[:, 2]/800], 1))
BODY_PART, BODY_PAR = np.array(bsh.part), np.array(bsh.par, float)
m_ = BODY.modifiers.new("Subdivision", 'SUBSURF'); m_.levels = 1; m_.render_levels = 1

# fitted undersuit: torso, upper arms and hips are fabric, never bare skin
material("Undersuit", PAL['undersuit'], PAL['undersuit_shadow'], rough=.85, pos=.36, soft=.04)
BODY.data.materials.append(MAT["Undersuit"])
material("Undershirt", PAL['shirt'], PAL['shirt_shadow'], rough=.85, pos=.36, soft=.04); BODY.data.materials.append(MAT["Undershirt"])
_cov = ((BODY_PART == 'torso') & (_bv[:, 2] < 752)) | (np.char.startswith(BODY_PART, 'arm') & (BODY_PAR < min(1.3, cfg('shirt.sleeve_rows')[-1][0] - .12))) | (np.char.startswith(BODY_PART, 'leg') & (BODY_PAR > 390))
for p in BODY.data.polygons:
    if all(_cov[i] for i in p.vertices): p.material_index = 2 if min(_bv[i, 2] for i in p.vertices) > 600 or any(str(BODY_PART[i]).startswith('arm') for i in p.vertices) else 1

# ---------- fingernails --------------------------------------------------------
material("Nail", PAL['skin_nail'], PAL['skin_nail_shadow'], rough=.25, pos=.3, rim=0)
nl = Mesh()
def nail(tip, prev, nrm, r):
    for sgn in (1, -1):
        M = np.array((sgn, 1, 1)); D_ = norm(tip - prev); N_ = norm(nrm - D_*(nrm@D_)); W_ = np.cross(D_, N_)
        u, v = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(-1, 1, 7)); q = 1/np.maximum(1, (np.abs(u)**4+np.abs(v)**4)**.25); u, v = u*q, v*q
        c = tip - D_*r*1.25; G = c + W_*(u*r*.60)[..., None] + D_*(v*r*.95)[..., None] + N_*(r*(.90 - .30*u**2 - .14*np.maximum(v, 0)**2))[..., None]
        V, F, UV = thick_sheet(G*M, .8, normal_hint=(tip - N_*30)*M); nl.add(V, F, UV)
for n_, k_, L_, r_, *_ in FINGERS: nail(FJ[n_][3], FJ[n_][2], HN, r_*(1.02 - cfg('body.finger_taper'))*.82*HS_)
nail(FJ["Thumb"][3], FJ["Thumb"][2], norm(HN*.62 + HW*.72), 4.0*HS_)
NAILS = nl.obj("Char_Fingernails", "Char_Body", MAT["Nail"])

ink_group(BODY, np.where(np.isin(np.arange(len(_bv)), list(NOINK)), 0., np.where(np.char.startswith(np.array(BODY_PART), 'hand'), cfg('body.hand_line'), 1.))); add_outline(BODY, .9, MAT_OUT_SKIN, 'Outline_Width'); BODY.modifiers['Anime_Outline'].thickness_vertex_group = 0; add_outline(NAILS, .25, MAT_OUT_SKIN)

