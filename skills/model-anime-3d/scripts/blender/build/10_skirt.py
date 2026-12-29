def pleat(a):
    """soft knife pleats, symmetric about the front centre"""
    b = np.abs((a + np.pi) % (2*np.pi) - np.pi); ph = b*cfg('skirt.pleats')/2 + .12*np.sin(3*b); t = (ph/np.pi) % 1.0
    return np.where(t < .72, np.maximum(np.sin(np.pi*(t/.72)), 0)**.9, -.55*np.sin(np.pi*(t-.72)/.28))
def paint_skirt(n=2048//TEX_DIV):
    c = fabric_tex("skirt", PAL['skirt'], n, .03, .025, 12); u, v = np.meshgrid((np.arange(n)+.5)/n, (np.arange(n)+.5)/n); a = u*2*np.pi; p = pleat(a); d = 1 - v        # v = 1 waist, 0 hem
    b = np.abs((a + np.pi) % (2*np.pi) - np.pi); sh = smooth(-.02, -.10, p) * smooth(.12, .5, d + .15*np.sin(b*7))
    lit = smooth(.80, .98, p) * smooth(.3, .8, d); c = mixc(c, srgb(PAL['skirt_light']), .35*lit); c = mixc(c, srgb(PAL['skirt_fold']), .85*sh)
    c = mixc(c, srgb(PAL['skirt_fold']), .75 * smooth(.865, .85, d + .012*np.sin(b*9)) * smooth(.75, .8, d) * smooth(2.40, 2.36, b)); return make_image("skirt_basecolor", c)
# ---------- skirt & apron skirt --------------------------------------------------------
SK_Z0, SK_Z1 = cfg('skirt.waist_height'), cfg('skirt.hem_height')
SK_W  = pairs('skirt.half_width')
SK_F  = pairs('skirt.front')
SK_B  = pairs('skirt.back')
def skirt_pt(a, z, off=0., k=1.):
    a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float)); v = smooth(606, 420, z); amp = (4.2*v + .5*smooth(612, 590, z))*k
    x, f = ring(a, table(SK_W, z), table(SK_F, z), 5 - 3*v, table(SK_B, z), 2.12, 2.12); p = pleat(a)*amp + off
    n = norm(np.stack([x/1.0, f - 3], -1)); return np.stack([x + n[..., 0]*p, f + n[..., 1]*p, z], -1)
na, nz = 220, 44; a = np.linspace(0, 2*np.pi, na+1)[:-1]; G = []
for q in np.linspace(0, 1, nz): G.append(skirt_pt(a, SK_Z0 + (SK_Z1 + 5*np.cos(a) *-.6 + 1.2*pleat(a) - SK_Z0)*q**.92))
SKG = np.array(G); uv = np.stack(np.broadcast_arrays(a[None]/(2*np.pi), 1 - np.linspace(0, 1, nz)[:, None]), -1)
V, F, UV = thick_sheet(SKG, 1.7, uv, closed=True, normal_hint=np.array((0, 0, 500)))
UV2 = []                                          # fix the wrap seam in uv
for f_ in F:
    u = UV[list(f_)].copy()
    if u[:, 0].max() - u[:, 0].min() > .5: u[u[:, 0] < .5, 0] += 1
    UV2 += u.tolist()
material("Skirt_Cloth", PAL['skirt'], PAL['skirt_shadow'], paint_skirt(), rough=.8, pos=.23, soft=.03, sheen=.10, bump=NRM_FABRIC, bump_scale=.2)
SKIRT = new_object("Char_Skirt", V, F, "Char_Clothing", MAT["Skirt_Cloth"], face_uv=UV2)
N = grid_normals(np.concatenate([SKG, SKG[:, :1]], 1), np.array((0, 0, 500))); P = np.concatenate([SKG, SKG[:, :1]], 1); stitches(P[-3], N[-3], 0, 1, step=5.5, ln=3.2)
add_outline(SKIRT, 1.25)
