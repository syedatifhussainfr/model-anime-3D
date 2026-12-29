# =====================================================================
#  MATERIALS : PBR Principled BSDF + cel-shaded anime layer
# =====================================================================
def toon_group():
    g = bpy.data.node_groups.new("NPR_AnimeCel", 'ShaderNodeTree')
    I = g.interface
    for n, t, d in (("Base", 'NodeSocketColor', (1,1,1,1)), ("Shadow Tint", 'NodeSocketColor', (.6,.5,.6,1)),
                    ("Shade Position", 'NodeSocketFloat', .42), ("Softness", 'NodeSocketFloat', .05), ("Cel Amount", 'NodeSocketFloat', .9),
                    ("Rim", 'NodeSocketFloat', .1), ("PBR", 'NodeSocketShader', None)):
        s = I.new_socket(name=n, in_out='INPUT', socket_type=t)
        if d is not None: s.default_value = d
    I.new_socket(name="Shader", in_out='OUTPUT', socket_type='NodeSocketShader')
    N, L = g.nodes, g.links
    gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    dif = N.new('ShaderNodeBsdfDiffuse'); dif.inputs['Color'].default_value = (.8,.8,.8,1)
    s2r = N.new('ShaderNodeShaderToRGB'); bw = N.new('ShaderNodeRGBToBW')
    L.new(dif.outputs[0], s2r.inputs[0]); L.new(s2r.outputs[0], bw.inputs[0])
    lo, hi = N.new('ShaderNodeMath'), N.new('ShaderNodeMath'); lo.operation='SUBTRACT'; hi.operation='ADD'
    for m in (lo, hi): L.new(gi.outputs['Shade Position'], m.inputs[0]); L.new(gi.outputs['Softness'], m.inputs[1])
    mr = N.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'
    L.new(bw.outputs[0], mr.inputs['Value']); L.new(lo.outputs[0], mr.inputs['From Min']); L.new(hi.outputs[0], mr.inputs['From Max'])
    mul = N.new('ShaderNodeMix'); mul.data_type='RGBA'; mul.blend_type='MULTIPLY'; mul.inputs['Factor'].default_value=1
    L.new(gi.outputs['Base'], mul.inputs['A']); L.new(gi.outputs['Shadow Tint'], mul.inputs['B'])
    mx = N.new('ShaderNodeMix'); mx.data_type='RGBA'
    L.new(mr.outputs[0], mx.inputs['Factor']); L.new(mul.outputs['Result'], mx.inputs['A']); L.new(gi.outputs['Base'], mx.inputs['B'])
    fr = N.new('ShaderNodeLayerWeight'); fr.inputs['Blend'].default_value=.25
    rs = N.new('ShaderNodeMapRange'); rs.inputs['From Min'].default_value=.55; rs.inputs['From Max'].default_value=.62
    L.new(fr.outputs['Facing'], rs.inputs['Value'])
    rm = N.new('ShaderNodeMath'); rm.operation='MULTIPLY'; L.new(rs.outputs[0], rm.inputs[0]); L.new(gi.outputs['Rim'], rm.inputs[1])
    rm2 = N.new('ShaderNodeMath'); rm2.operation='MULTIPLY'; L.new(rm.outputs[0], rm2.inputs[0]); L.new(mr.outputs[0], rm2.inputs[1])
    ad = N.new('ShaderNodeMix'); ad.data_type='RGBA'; ad.blend_type='SCREEN'; ad.inputs['B'].default_value=(1,.95,.9,1)
    L.new(rm2.outputs[0], ad.inputs['Factor']); L.new(mx.outputs['Result'], ad.inputs['A'])
    em = N.new('ShaderNodeEmission'); L.new(ad.outputs['Result'], em.inputs[0])
    ms = N.new('ShaderNodeMixShader'); L.new(gi.outputs['Cel Amount'], ms.inputs[0]); L.new(gi.outputs['PBR'], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], go.inputs[0])
    for i, n in enumerate(N): n.location = ((i % 6) * 200, -(i // 6) * 220)
    return g
CEL = toon_group()
MAT = {}
def material(name, color, shadow, image=None, rough=.7, metal=0., pos=.42, soft=.05, cel=.9, rim=.08, sheen=0., bump=None, bump_scale=1., emit=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links
    N.clear(); out = N.new('ShaderNodeOutputMaterial'); out.location = (700, 0)
    b = N.new('ShaderNodeBsdfPrincipled'); b.location = (100, -150); c = (*lin(srgb(color)), 1)
    b.inputs['Base Color'].default_value = c; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = .3 if not metal else .5
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    g = N.new('ShaderNodeGroup'); g.node_tree = CEL; g.location = (450, 0)
    g.inputs['Base'].default_value = c
    # shadow tint is stored as a multiplier relative to the base colour
    g.inputs['Shadow Tint'].default_value = (*np.clip(lin(srgb(shadow)) / np.maximum(lin(srgb(color)), 1e-3), 0, 1), 1)
    for k, v in (("Shade Position", pos), ("Softness", soft), ("Cel Amount", cel), ("Rim", rim)): g.inputs[k].default_value = v
    if image:
        t = N.new('ShaderNodeTexImage'); t.image = image; t.location = (-250, 0)
        L.new(t.outputs[0], b.inputs['Base Color']); L.new(t.outputs[0], g.inputs['Base'])
    if bump:
        t2 = N.new('ShaderNodeTexImage'); t2.image = bump; t2.location = (-450, -350)
        nm = N.new('ShaderNodeNormalMap'); nm.location = (-150, -350); nm.inputs['Strength'].default_value = bump_scale
        L.new(t2.outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], b.inputs['Normal'])
    if emit:
        b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = emit
    L.new(b.outputs[0], g.inputs['PBR']); L.new(g.outputs[0], out.inputs[0])
    m.diffuse_color = c; m.use_backface_culling = False
    MAT[name] = m
    return m
def outline_material(name, color):
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links
    N.clear(); out = N.new('ShaderNodeOutputMaterial'); out.location = (500, 0); c = (*lin(srgb(color)), 1)
    em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = c
    tr = N.new('ShaderNodeBsdfTransparent'); geo = N.new('ShaderNodeNewGeometry'); lp = N.new('ShaderNodeLightPath')
    mx = N.new('ShaderNodeMixShader'); L.new(geo.outputs['Backfacing'], mx.inputs[0]); L.new(em.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2])
    mx2 = N.new('ShaderNodeMixShader'); tr2 = N.new('ShaderNodeBsdfTransparent')   # only the camera sees the ink hull (no shadows)
    L.new(lp.outputs['Is Camera Ray'], mx2.inputs[0]); L.new(tr2.outputs[0], mx2.inputs[1]); L.new(mx.outputs[0], mx2.inputs[2])
    L.new(mx2.outputs[0], out.inputs[0]); m.use_backface_culling = True; m.use_backface_culling_shadow = True
    for i, n in enumerate(N):
        if n != out: n.location = ((i % 3) * 180 - 300, -(i // 3) * 200)
    m.diffuse_color = c; MAT[name] = m
    return m
MAT_OUT_DARK = outline_material("Outline_Ink", PAL['outline'])
MAT_OUT_SKIN = outline_material("Outline_Skin", PAL['outline_skin'])
def add_outline(ob, width, mat=None, group=None, order_last=True):
    """anime ink line = inverted hull (Solidify with flipped normals)"""
    mat = mat or MAT_OUT_DARK
    ob.data.materials.append(mat)
    s = ob.modifiers.new("Anime_Outline", 'SOLIDIFY'); s.thickness = width * (1.55 if width >= 1 else 1.15) * K; s.offset = 1; s.use_flip_normals = True; s.use_rim = False
    s.material_offset = 50; s.use_quality_normals = True
    if group: s.vertex_group = group; s.thickness_vertex_group = .05
    return s

# ---------- fabric textures -------------------------------------------
def fabric_tex(name, base, n=1024, weave=.018, blotch=.02, seed=1):
    y, x = np.mgrid[0:n, 0:n]; w = .5 + .25 * np.sin(x * 2*np.pi*128/n) * np.cos(y * 2*np.pi*128/n) + .25 * np.random.RandomState(seed).rand(n, n)
    b = vnoise(n, n, 6, 6, seed) * .6 + vnoise(n, n, 17, 17, seed+1) * .4
    return srgb(base) * (1 + weave * (w - .5) * 2 + blotch * (b - .5) * 2)[..., None]
def weave_normal(name, n=512, amp=.35):
    y, x = np.mgrid[0:n, 0:n] * 2*np.pi*64/n
    dx, dy = amp*np.cos(x)*np.cos(y), -amp*np.sin(x)*np.sin(y); q = np.sqrt(dx*dx+dy*dy+1)
    return make_image(name, np.stack([.5-.5*dx/q, .5-.5*dy/q, .5+.5/q], -1), True)
NRM_FABRIC = weave_normal("fabric_normal")
