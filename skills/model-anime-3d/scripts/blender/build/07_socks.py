# ---------- white stockings ------------------------------------------------------
material("Sock_White", PAL['socks'], PAL['socks_shadow'], make_image("sock_basecolor", fabric_tex("sock", PAL['socks'], 512, .02, .012, 9)), rough=.8, pos=.19, soft=.03, bump=NRM_FABRIC, bump_scale=.15)
SOCK_TOP = 175 if part('trousers') else 478; so = Mesh(); SOCK_PAR = []
for sgn in (1, -1):
    R = leg_rings(1.3, SOCK_TOP); V = np.concatenate([r for _, r in R]) * [sgn, 1, 1]; n = len(R)
    top = R[0][1]*[sgn, 1, 1]; c = np.array((leg_axis(float(SOCK_TOP))[0]*sgn, 0, SOCK_TOP))
    band = [c + (top - c)*k + [0, 0, dz] for k, dz in ((1.0, 6), (.97, 7), (.94, 2))]           # welt with real thickness
    V = np.concatenate([band[2], band[1], band[0], V, [R[-1][1].mean(0)*[sgn, 1, 1] + [0, 3.5, 0]]]); th = np.tile(np.arange(20)/20, n+3)
    par = np.concatenate([np.full(60, float(SOCK_TOP))] + [np.full(20, float(z)) for z, _ in R] + [[-95.]]); SOCK_PAR.append(par)
    F = grid_faces(n+3, 20, True); e = (n+2)*20; F += [(e+j, e+(j+1) % 20, len(V)-1) for j in range(20)]
    so.add(V, F, np.stack([np.append(th, 0)*2, np.concatenate([V[:-1, 2]/120, [0]])], 1), tag=0 if sgn > 0 else 1)
SOCKS = so.obj("Char_Stockings", "Char_Clothing", MAT["Sock_White"]); SOCK_PAR = np.concatenate(SOCK_PAR); SOCK_SIDE = so.tags
m_ = SOCKS.modifiers.new("Subdivision", 'SUBSURF'); m_.levels = 1; m_.render_levels = 1
add_outline(SOCKS, 1.2)
