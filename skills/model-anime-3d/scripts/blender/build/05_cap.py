# =====================================================================
#  CAP
# =====================================================================
def paint_cap(n=1024):
    """folded shaded facet along the lower edge, drawn like the sheet"""
    c = fabric_tex("cap", PAL['cap'], weave=.012, blotch=.012); u, v = np.meshgrid((np.arange(n)+.5)/n, (np.arange(n)+.5)/n); s_ = np.abs((u*2.2 - 1.1)); t_ = v/.55
    g = np.interp(s_, [0, .3, .55, .74, .97, 1], [.07, .09, .19, .46, .93, .93]); return mixc(c, srgb(PAL['cap_fold']), .95*smooth(.012, -.012, t_ - g)*(v < .62))
material("Cap_Fabric", PAL['cap'], PAL['cap_shadow'], make_image("cap_basecolor", paint_cap()), rough=.85, pos=.17, soft=.03, bump=NRM_FABRIC, bump_scale=.25)
material("Cross_Red", PAL['emblem'], PAL['emblem_shadow'], rough=.6, pos=.34)
# bottom and top edge curves of the band, right half: centre -> corner
CAP_B = cfg('cap.bottom')
CAP_T = cfg('cap.top')
def cap_pt(s, t, off=0.):
    """s in -1..1 across the band, t 0 bottom .. 1 top"""
    s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float)); e_ = smooth(.93, 1, np.abs(s)); t = .5 + (t - .5)*(1 - .10*e_**2); s = s*(1 - .022*np.abs(2*t - 1)**5*e_)     # rounded corners
    mirB = np.array([(-x, f, z) for x, f, z in CAP_B[:0:-1]] + CAP_B, float); mirT = np.array([(-x, f, z) for x, f, z in CAP_T[:0:-1]] + CAP_T, float)
    B, T = cspline(mirB, s*5 + 5), cspline(mirT, s*5 + 5); P = B + (T - B) * t[..., None]
    c = np.array((0., -30., 150.)); n = norm(norm(P - c) * [1, 1, .35]); bulge = 1.0*np.sin(np.pi*t)*(1 - np.abs(s)**5)
    R = cspline(HAIR_ROWS, hair_z2v(np.minimum(P[..., 2], 156.5)))         # stay outside the hair volume
    cx, dd = P[..., 0] / R[..., 1], P[..., 1] - R[..., 3]; cd = dd / np.where(dd > 0, R[..., 2] - R[..., 3], R[..., 3] - R[..., 4]); qq = (np.abs(cx)**2.1 + np.abs(cd)**2.1)**(1/2.1)
    k = np.maximum(1.05 / np.maximum(qq, .3), 1); k = 1 + (np.minimum(k, 1.2) - 1)*smooth(159, 143, P[..., 2])*(1 - .8*smooth(.8, 1, np.abs(s))); P[..., 0] *= k; P[..., 1] = R[..., 3] + dd*k
    P = P + n * (bulge + off)[..., None]; P[..., 2] += CHIN
    return P
cap = Mesh(); s = np.linspace(-1, 1, 65); t = np.linspace(0, 1, 15); S_, T_ = np.meshgrid(s, t)
V, F, UV = thick_sheet(cap_pt(S_, T_, np.zeros_like(S_)), 2.6, np.stack([(S_ + 1.1)/2.2, T_*.55], -1), normal_hint=np.array((0, -30, CHIN+150))); cap.add(V, F, UV)
# crown panel that closes the cap behind the band
G = []
top = cap_pt(s, np.full(65, .90), np.full(65, -1.6)); 
low = np.array([(-x, f, z+CHIN) for x, f, z in [(0,-50,155),(16,-50,153.5),(32,-49,149),(46,-47,141),(56,-45,132),(60,-43,127)][:0:-1]] + [(x, f, z+CHIN) for x, f, z in [(0,-50,155),(16,-50,153.5),(32,-49,149),(46,-47,141),(56,-45,132),(60,-43,127)]], float); low = cspline(low, s*5 + 5)
low = lerp(low, cap_pt(s, np.full(65, .05), np.full(65, -1.4)), smooth(.62, 1, np.abs(s))[:, None])
for q in np.linspace(0, 1, 13): G.append(lerp(top, low, q) + np.array((0, -1, 1.)) * (np.sin(np.pi*q)*(6 + 0*s)*(1-np.abs(s)**3))[:, None])
S3, Q3 = np.meshgrid(s, np.linspace(0, 1, 13)); cap.add(*thick_sheet(np.array(G), 1.8, np.stack([(S3 + 1.1)/2.2, .75 + Q3*.2], -1), normal_hint=np.array((0, -10, CHIN+140))))
CAP = cap.obj("Char_Cap", "Char_Accessories", MAT["Cap_Fabric"])
# tuck the hair under the band
_g = cap_pt(*np.meshgrid(np.linspace(-1, 1, 81), np.linspace(0, 1, 17)), np.zeros((17, 81))); CAP_BVH = BVHTree.FromPolygons([Vector(p) for p in _g.reshape(-1, 3)], grid_faces(17, 81))
for o in (HAIR_BK, HAIR_SD, HAIR_BG, HAIR_IN):
    P = co_px(o)
    for i in np.nonzero(P[:, 2] > CHIN + 108)[0]:
        q, nn = [np.array(h) for h in CAP_BVH.find_nearest(Vector(P[i]))[:2]]; nn = nn if (nn*(q - [0, -30, CHIN + 135])).sum() > 0 else -nn; dl = P[i] - q; sd = dl @ nn; lat = np.linalg.norm(dl - sd*nn)
        if -3.4 < sd < 14: P[i] -= nn*(sd + 3.4)*float(smooth(9, 0, lat))
    o.data.vertices.foreach_set("co", to_m(P).astype(np.float32).ravel()); o.data.update()
# raised medical cross, conforming to the band
A_, B_ = cfg('cap.emblem_half_size'), cfg('cap.emblem_arm_half_width')
def cross_grid():
    xs = [-A_, -A_+.35, -8.6, -B_-.0, -2.2, 0, 2.2, B_, 8.6, A_-.35, A_]; m = Mesh(); idx = {}; V = []; F = []
    cell = lambda i, j: (abs(xs[i]+xs[i+1])/2 < B_) or (abs(xs[j]+xs[j+1])/2 < B_)
    def vid(i, j, lvl):
        if (i, j, lvl) not in idx:
            idx[(i, j, lvl)] = len(V); X, Y = xs[i], xs[j]; h = 37.5; s = X/18.2/5; V.append((s, .52 + Y/h, 1.9 if lvl else -.6))
        return idx[(i, j, lvl)]
    n = len(xs) - 1
    for i in range(n):
        for j in range(n):
            if not cell(i, j): continue
            F.append((vid(i,j,1), vid(i+1,j,1), vid(i+1,j+1,1), vid(i,j+1,1))); F.append((vid(i,j+1,0), vid(i+1,j+1,0), vid(i+1,j,0), vid(i,j,0)))
            for di, dj, e in ((-1,0,((i,j+1),(i,j))), (1,0,((i+1,j),(i+1,j+1))), (0,-1,((i,j),(i+1,j))), (0,1,((i+1,j+1),(i,j+1)))):
                a, b = i+di, j+dj
                if not (0 <= a < n and 0 <= b < n and cell(a, b)): F.append((vid(*e[0],0), vid(*e[1],0), vid(*e[1],1), vid(*e[0],1)))
    V = np.array(V); P = cap_pt(V[:, 0], V[:, 1], V[:, 2]); P[:, 2] = cap_pt(V[:, 0]*0, V[:, 1], V[:, 2])[:, 2]; return P, F
if part('emblem'):
    V, F = cross_grid()
    CROSS = new_object("Char_Cap_Cross", V, F, "Char_Accessories", MAT["Cross_Red"], uv=np.zeros((len(V), 2)))
    CROSS.data.set_sharp_from_angle(angle=math.radians(50))

add_outline(CAP, 1.25)
