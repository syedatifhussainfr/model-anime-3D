# =====================================================================
#  SHOES
# =====================================================================
material("Shoe_White", PAL['shoes'], PAL['shoes_shadow'], rough=.75, pos=.16, soft=.03)
material("Shoe_Sole", PAL['sole'], PAL['sole_shadow'], rough=.7, pos=.17, soft=.03)
NP = 88; pa = np.linspace(0, 2*np.pi, NP+1)[:-1]
SOLE_TOP = pairs('shoes.sole_top')          # sole / upper seam seen from the side
def plan(k=1.):
    """sole outline (left foot): forward -50..80, boxy loafer toe"""
    f = 15 + 65*np.sign(np.cos(pa))*np.abs(np.cos(pa))**.90*k; q = (f + 50)/130; s = np.sin(pa)
    w = np.interp(q, [0,.06,.15,.3,.45,.6,.75,.88,.95,1], cfg('shoes.sole_half_widths')); return 28.2 - 3.0*smooth(.45, .1, q) + np.sign(s)*np.abs(s)**.62*w*k, f
def opening():
    c = np.cos(pa); s = np.sin(pa); x = 24 + np.sign(s)*np.abs(s)**.9*17.4; f = np.where(c > 0, -3 + 18.8*np.abs(c)**1.1, -3 - 38.6*np.abs(c)**.95)
    return np.stack([x, f, np.where(c > 0, 43 + 19.6*np.abs(c)**1.25, 43 + 20.5*np.abs(c)**1.5)], 1)
_tk = np.linspace(0, 1, 8)
UP = {'front': ([0,.02,.07,.19,.40,.60,.78,1], [0,.16,.31,.44,.53,.62,.76,1]), 'side': ([0,-.02,0,.10,.28,.50,.75,1], [0,.17,.35,.50,.63,.76,.89,1]), 'heel': ([0,-.06,-.12,-.13,-.02,.22,.58,1], [0,.14,.28,.42,.56,.70,.85,1])}
material("Ink_Line", PAL['outline'], PAL['outline'], rough=.9, rim=0, cel=1)
shoe = Mesh()
for sgn in (1, -1):
    M = np.array((sgn, 1, 1)); px_, pf_ = plan(.965); O_ = opening(); R = []; cp = np.cos(pa)
    SNK = part('sneakers'); wf, wh = smooth(.25, .92, cp), smooth(-.25, -.9, cp); ws = 1 - wf - wh; base = np.stack([px_, pf_, table(SOLE_TOP, pf_) - .5], 1)
    for t in np.linspace(0, 1, 19):
        h, v = [sum(w_*float(table(dict(zip(_tk, UP[n_][k_])), t)) for w_, n_ in ((wf, 'front'), (ws, 'side'), (wh, 'heel'))) for k_ in (0, 1)]
        R.append(np.stack([lerp(base[:, 0], O_[:, 0], h), lerp(base[:, 1], O_[:, 1], h), lerp(base[:, 2], O_[:, 2], v)], 1))
    R = np.array(R); R = (np.roll(R, 1, 1) + 2*R + np.roll(R, -1, 1))/4
    V, F, UV = thick_sheet(foot_place(R)*M, 1.8, closed=True, normal_hint=foot_place(np.array((28., 5, 10)))*M); shoe.add(V, F, UV, 0, sgn)
    # rolled piping round the opening
    c = R[-1] + [0, 0, .3]; T = norm(np.roll(c, -1, 0) - np.roll(c, 1, 0)); N1 = norm(np.cross(T, np.array((0, 0, 1.)))); N2 = np.cross(T, N1); th = np.linspace(0, 2*np.pi, 9)[:-1]
    G = c[:, None] + N1[:, None]*np.cos(th)[None, :, None]*1.3 + N2[:, None]*np.sin(th)[None, :, None]*1.3
    F = [(i*8+j, i*8+(j+1) % 8, ((i+1) % NP)*8+(j+1) % 8, ((i+1) % NP)*8+j) for i in range(NP) for j in range(8)]; shoe.add(foot_place(G.reshape(-1, 3))*M, F, None, 0, sgn)
    # loafer saddle strap over the instep : follows the upper surface
    def upper(ang, t):
        i = (ang % (2*np.pi))/(2*np.pi)*NP; i0 = int(i) % NP; j = t*18; j0 = min(int(j), 17); u, v = i-int(i), j-j0
        g = lambda a, b: R[b, a % NP]; return (g(i0, j0)*(1-u)+g(i0+1, j0)*u)*(1-v)+(g(i0, j0+1)*(1-u)+g(i0+1, j0+1)*u)*v
    ss_ = np.linspace(-1, 1, 33); G = []
    for q in np.linspace(0, 1, 7):
        G.append([upper(s_*lerp(1.40, 1.66, q), lerp(lerp(.85, .66, abs(s_)**2.0), .985, q)) for s_ in ss_])
    G = np.array(G); c = np.array((25., 5., 5.)); G = G + norm(G - c)*1.8; V, F, UV = thick_sheet(foot_place(G)*M, 2.4, normal_hint=foot_place(c)*M)
    if not SNK:
        shoe.add(V, F, UV, 0, sgn)
        for ln_ in (G[0], G[:, 0], G[:, -1]): tube(shoe, foot_place(ln_ + norm(ln_ - c)*.15)*M, .75, 2, sgn)
    else:                                                     # sneaker: lace panel with laces, toe cap and side panel as fine lines
        up = lambda a_, t_: (p := upper(a_, t_)) + norm(p - c)*.5
        for q in (.60, .72, .84, .95): tube(shoe, foot_place(np.array([up(s_*.50, q) + norm(up(s_*.50, q) - c)*1.5*(1 - s_**4) for s_ in np.linspace(-1, 1, 15)]))*M, 2.0, 0, sgn, k=8)
        for L_ in ([(s_*.62, .50 + .5*abs(s_)**6) for s_ in np.linspace(-1, 1, 41)], [(s_*1.15, .44 - .22*abs(s_)**3) for s_ in np.linspace(-1, 1, 31)], [(1.25 + .35*math.sin(q*3), q) for q in np.linspace(.03, .97, 21)], [(-1.25 - .35*math.sin(q*3), q) for q in np.linspace(.03, .97, 21)]): tube(shoe, foot_place(np.array([up(*p_) for p_ in L_]))*M, .38, 2, sgn)
    # sole : welt line, separate heel block, arch notch and a little toe spring
    zb = lambda f: 11.6*smooth(-12.5, -9.5, f)*smooth(13, -2, f)**.7 + 5.5*np.clip((f - 56)/24, 0, 1)**2 if not SNK else 2.2*smooth(-14, -11, f)*smooth(12, 6, f) + 4*np.clip((f - 58)/22, 0, 1)**2
    ringz = []
    for k_, dz, mode in ((.93, .4, 0), (.99, .7, 0), (1.012, .1, 0), (1.018, -1.2, 0), (1.018, .55, 1), (1.015, .18, 1), (.995, .04, 1), (.965, 0, 1)):
        x, f = plan(k_); top = table(SOLE_TOP, f); bot = zb(f); ringz.append(np.stack([x, f, top + dz if mode == 0 else lerp(bot, top, dz)], 1))
    x2, f2 = plan(.965)
    for q in (.8, .55, .3, .08): cx_ = 28.2 - 3.0*smooth(.45, .1, (f2 + 50)/130); ringz.append(np.stack([cx_ + (x2 - cx_)*q, f2, zb(f2)], 1))
    V = np.concatenate(ringz); F = grid_faces(len(ringz), NP, True); o_ = (len(ringz) - 1)*NP; E_ = {q for f_ in F for q in zip(f_, f_[1:] + f_[:1])}; fw = (o_, o_ + 1) not in E_          # the last ring is closed across the middle of the sole
    for i in range(NP//2): c_ = [o_ + i, o_ + i + 1, o_ + (NP - i - 1) % NP, o_ + (NP - i) % NP]; c_ = [q for n_, q in enumerate(c_) if q not in c_[:n_]]; F.append(tuple(c_ if fw else c_[::-1]))
    shoe.add(foot_place(V)*M, F, None, 1, sgn)
    if SNK:                                                   # tread: one line round the sole and waves across it
        def sole_at(f_, s_): i_ = np.arange(NP//2 + 1); w_ = np.interp(-f_, -f2[i_], np.abs(x2 - (28.2 - 3.0*smooth(.45, .1, (f2 + 50)/130)))[i_]); return np.stack([28.2 - 3.0*smooth(.45, .1, (f_ + 50)/130) + w_*s_, f_, zb(f_) - .05], -1)
        x, f = plan(.80); tube(shoe, foot_place(np.stack([x, f, zb(f) - .05], 1))*M, .35, 2, sgn, True)
        for f0 in (-30, -22, -14, 12, 20, 28, 36, 44, 52, 60): s_ = np.linspace(-.74, .74, 25); tube(shoe, foot_place(sole_at(f0 + 2.2*np.cos(s_*8.5), s_))*M, .3, 2, sgn)
    x, f = plan(1.0); tube(shoe, foot_place(np.stack([x, f, table(SOLE_TOP, f) + .5], 1))*M, .5 if SNK else 1.05, 2, sgn, True)
SHOES = shoe.obj("Char_Shoes", "Char_Clothing", [MAT["Shoe_White"], MAT["Shoe_Sole"], MAT["Ink_Line"]]); SHOE_SIDE = shoe.tags
SHOES.data.set_sharp_from_angle(angle=math.radians(55)); ink_group(SHOES, np.concatenate([np.full(len(v), 0. if q else 1.) for v, q in zip(shoe.V, shoe.ink)])); add_outline(SHOES, 1.2, None, 'Outline_Width'); SHOES.modifiers['Anime_Outline'].thickness_vertex_group = 0
