# =====================================================================
#  TEXTURE MAPS  -  one full set per material in out/textures/maps:
#  basecolor, shade (colour in shadow, for toon shaders), normal, roughness, metallic
#  painted folds and seams become relief in the normal map, on top of the fabric weave
# =====================================================================
def save_map(name, a, noncolor):
    h, w = a.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=False); px = np.ones((h, w, 4), np.float32); px[..., :3] = np.clip(a, 0, 1)
    if noncolor: im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(px.ravel()); im.update(); d = os.path.join(OUT, "textures", "maps"); os.makedirs(d, exist_ok=True); im.filepath_raw = os.path.join(d, name + ".png"); im.file_format = 'PNG'; im.save(); im.pack(); return im
def gam(c): c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= .0031308, c*12.92, 1.055*c**(1/2.4) - .055)
def pixels(im): a = np.empty(im.size[0]*im.size[1]*4, np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)[..., :3].astype(float)
def blur(a, r):
    for ax in (0, 1):
        c = np.cumsum(np.concatenate([np.take(a, range(-r, 0), ax), a, np.take(a, range(r + 1), ax)], ax), ax); n = a.shape[ax]; a = (np.take(c, range(2*r, 2*r + n), ax) - np.take(c, range(n), ax))/(2*r)
    return a
if cfg('physics.texture_maps'):
    used = {s.material.name for o in bpy.data.objects if o.name.startswith("Char_") and o.type == 'MESH' for s in o.material_slots if s.material and not s.material.name.startswith("Outline")}; MAPS = {}
    for nm in sorted(used):
        m = MAT.get(nm)
        if not m: continue
        N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); g = next(n for n in N if n.type == 'GROUP'); ln = b.inputs['Base Color'].links; src = ln[0].from_node.image if ln and ln[0].from_node.type == 'TEX_IMAGE' else None
        base = pixels(src) if src else np.broadcast_to(np.array(gam(np.array(b.inputs['Base Color'].default_value[:3]))), (64, 64, 3)).copy(); h, w = base.shape[:2]; lum = base.mean(2); fabric = bool(b.inputs['Normal'].links)
        tint = np.array(g.inputs['Shadow Tint'].default_value[:3]); shade = gam(lin(base)*tint)
        if src: q = blur(lum, 3); rel = (q - blur(q, 24))/max(np.percentile(np.abs(q - blur(q, 24)), 99.5), .02); dy, dx = np.gradient(blur(np.clip(rel, -1, 1), 2)*w/1024*5.); dx, dy = dx*(1. if fabric else .35), dy*(1. if fabric else .35)
        else: rel = dx = dy = np.zeros((h, w))
        if fabric: t = pixels(NRM_FABRIC); t = t[np.arange(h)*2 % t.shape[0]][:, np.arange(w)*2 % t.shape[1]]; dx, dy = dx - (t[..., 0] - .5)*.5, dy - (t[..., 1] - .5)*.5
        q = np.sqrt(dx*dx + dy*dy + 1); nrm = np.stack([.5 - .5*dx/q, .5 - .5*dy/q, .5 + .5/q], -1); r0 = b.inputs['Roughness'].default_value; rough = np.clip(r0 - np.clip(rel, -1, 1)*.08, .02, 1); metal = np.full((h, w), b.inputs['Metallic'].default_value); s3 = lambda a: np.repeat(a[..., None], 3, -1)
        save_map(nm + "_basecolor", base, False); save_map(nm + "_shade", shade, False); ni = save_map(nm + "_normal", nrm, True); ri = save_map(nm + "_roughness", s3(rough), True); save_map(nm + "_metallic", s3(metal), True); MAPS[nm] = dict(size=[w, h], painted=bool(src))
        if src:                                    # the painted materials use their maps in the .blend, .glb and .fbx too
            for l_ in list(b.inputs['Normal'].links): L.remove(l_)
            tn = N.new('ShaderNodeTexImage'); tn.image = ni; tn.location = (-450, -700); k = N.new('ShaderNodeNormalMap'); k.location = (-150, -700); k.inputs['Strength'].default_value = .6; L.new(tn.outputs[0], k.inputs['Color']); L.new(k.outputs[0], b.inputs['Normal'])
            tr = N.new('ShaderNodeTexImage'); tr.image = ri; tr.location = (-450, -1000); L.new(tr.outputs[0], b.inputs['Roughness'])
    import json as _json; _json.dump(MAPS, open(os.path.join(OUT, "textures", "maps", "materials.json"), "w"), indent=1); print("! texture maps for", len(MAPS), "materials,", sum(v["painted"] for v in MAPS.values()), "painted")
