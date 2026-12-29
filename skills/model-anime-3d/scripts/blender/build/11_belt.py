# =====================================================================
#  BELT  -  hides the seam between shirt and skirt / trousers when there is no apron
# =====================================================================
material("Belt", PAL['belt'], PAL['belt_shadow'], rough=.7, pos=.2, soft=.03)
_m = Mesh(); a = np.linspace(0, 2*np.pi, 129)[:-1]; G = []
for z, o in ((601.5, -2), (601, .6), (603, 1.8), (609, 2.2), (617, 2.0), (623, 1.6), (625, .6), (624.5, -2)):
    x, f = ring(a, 46.5 + o, 57 + o, 7, -32 - o, 2.2, 2.15); G.append(np.stack([x, f, np.full(128, z)], 1))
G = np.array(G); _m.add(G.reshape(-1, 3), grid_faces(len(G), 128, True)); BELT = _m.obj("Char_Belt", "Char_Clothing", MAT["Belt"]); add_outline(BELT, 1.1)
