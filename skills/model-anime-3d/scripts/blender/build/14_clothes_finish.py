STITCHES = STITCH.obj("Char_Stitching", "Char_Clothing", [MAT["Stitch"], MAT["Stitch_Shirt"]], smooth_shade=False); STITCH_TAG = STITCH.tags

_p = co_px(SHIRT); _hub = {r_*NS + c_ for sg in (1, -1) for r_, c_ in armhole_loop(sg)}; _nb = set(_hub)
for _ in range(3):
    _h = set(_nb)
    for f_ in ssh.F:
        if _h & set(f_): _nb |= set(f_)
ink_group(SHIRT, np.where(np.isin(np.arange(len(_p)), list(_nb)) & (_p[:, 2] < 744) & (_p[:, 2] > 668) & (np.abs(_p[:, 0]) < 71), 0., 1.)); add_outline(SHIRT, 1.25, None, "Outline_Width"); SHIRT.modifiers["Anime_Outline"].thickness_vertex_group = 0
for o, w_ in ((COLLAR, 1.2), (TRIM, 1.1), (BUTTONS, .6)): add_outline(o, w_)
