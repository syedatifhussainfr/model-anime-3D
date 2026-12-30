STITCHES = STITCH.obj("Char_Stitching", "Char_Clothing", [MAT["Stitch"], MAT["Stitch_Shirt"]], smooth_shade=False) if STITCH.n else None; STITCH_TAG = STITCH.tags if STITCH.n else None
if not part('hoodie'):

    _p = co_px(SHIRT); _hub = {r_*NS + c_ for sg in (1, -1) for r_, c_ in armhole_loop(sg)}; _nb = set(_hub)
    for _ in range(3):
        _h = set(_nb)
        for f_ in ssh.F:
            if _h & set(f_): _nb |= set(f_)
    ink_group(SHIRT, np.where(np.isin(np.arange(len(_p)), list(_nb)) & (_p[:, 2] < 744) & (_p[:, 2] > 668) & (np.abs(_p[:, 0]) < 71), 0., 1.)); add_outline(SHIRT, 1.25, None, "Outline_Width"); SHIRT.modifiers["Anime_Outline"].thickness_vertex_group = 0
    for o, w_ in ((COLLAR, 1.2), (TRIM, 1.1), (BUTTONS, .6)): add_outline(o, w_)
if cfg('face.neck_shadow'):                    # the drawn neck shadow replaces shadows that other parts throw on the neck
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith(("Char_Ears", "Char_Hair", "Char_Jaw", "Char_Shirt", "Char_Collar", "Char_Hood")): o.visible_shadow = False
    material("Skin_Neck", PAL['skin'], PAL['skin'], next(n_.image for n_ in MAT["Skin_Face"].node_tree.nodes if n_.type == 'TEX_IMAGE'), rough=.55, rim=0, cel=1); hm = HEAD.data; [hm.materials.append(m_) for m_ in (MAT["Skin_Neck"], MAT_OUT_SKIN, MAT_OUT_SKIN)]      # below the jaw only the drawn shadow counts, light adds nothing
    uv_ = hm.uv_layers.active.data; k_ = len(hm.materials) - 3
    for f_ in hm.polygons:
        if f_.material_index == 0 and max(uv_[l_].uv[1] for l_ in f_.loop_indices) < 1 - 12.97/NV: f_.material_index = k_
if cfg('head.ear_outline') and EARS.modifiers.get("Anime_Outline"):      # drawn ear lines are ink already: no second outline round them
    s_ = EARS.modifiers["Anime_Outline"]; g_ = EARS.vertex_groups.get("Outline_Width") or EARS.vertex_groups.new(name="Outline_Width"); ink_ = {v for f in EARS.data.polygons if f.material_index == 2 for v in f.vertices}
    g_.add([i for i in range(len(EARS.data.vertices)) if i not in ink_], 1., 'REPLACE'); g_.add(sorted(ink_), 0., 'REPLACE'); s_.vertex_group = "Outline_Width"; s_.thickness_vertex_group = 0
