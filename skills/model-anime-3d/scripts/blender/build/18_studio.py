# ---------- preview (dev only) ----------
def studio():
    w = bpy.data.worlds.new("Studio_World"); scene.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*lin(srgb(PAL['background'])), 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1
    N, L = w.node_tree.nodes, w.node_tree.links; bg = N['Background']; bg.inputs[1].default_value = .22
    b2 = N.new('ShaderNodeBackground'); b2.inputs[0].default_value = (*lin(srgb(PAL['background'])), 1); lp = N.new('ShaderNodeLightPath'); mx = N.new('ShaderNodeMixShader')
    L.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); L.new(bg.outputs[0], mx.inputs[1]); L.new(b2.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], N['World Output'].inputs[0])
    k = bpy.data.lights.new("Key_Sun", 'SUN'); k.energy = 2.6; k.angle = .05; o = bpy.data.objects.new("Key_Sun", k); o.rotation_euler = (math.radians(48), math.radians(-6), math.radians(-11)); COL["Studio"].objects.link(o)
    k = bpy.data.lights.new("Back_Sun", 'SUN'); k.energy = 1.9; k.angle = .05; o = bpy.data.objects.new("Back_Sun", k); o.rotation_euler = (math.radians(50), 0, math.radians(160)); COL["Studio"].objects.link(o)
    scene.render.engine = 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'Standard'; scene.render.film_transparent = False
studio()
# =====================================================================
#  STUDIO, SAVE, BAKE & EXPORT
# =====================================================================
def add_cam(name, ang, zc, dist, lens, elev=3):
    c = bpy.data.cameras.new(name); c.lens = lens; o = bpy.data.objects.new(name, c); COL["Studio"].objects.link(o); a, e = math.radians(ang), math.radians(elev); t = Vector((0, 0, zc*K))
    o.location = t + Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e)))*dist; o.rotation_euler = (t - o.location).to_track_quat('-Z', 'Y').to_euler(); return o
CAM = add_cam("Cam_Front", 0, 500, 6.2, 85); add_cam("Cam_ThreeQuarter", 35, 500, 6.2, 85); add_cam("Cam_Side", 90, 500, 6.2, 85); add_cam("Cam_Back", 180, 500, 6.2, 85); add_cam("Cam_Face", 20, 850, 2.4, 100, 2)
scene.camera = CAM; scene.render.resolution_x, scene.render.resolution_y = 1080, 1440; scene.render.film_transparent = False
for scr in bpy.data.screens:
    for ar in scr.areas:
        if ar.type == 'VIEW_3D':
            sp = ar.spaces.active; sp.shading.type = 'RENDERED'; sp.overlay.show_relationship_lines = False
            sp.region_3d.view_perspective = 'PERSP'; sp.region_3d.view_location = (0, 0, .85); sp.region_3d.view_distance = 3.2; sp.region_3d.view_rotation = Quaternion((.7071, .7071, 0, 0))
note = bpy.data.texts.new("READ_ME"); note.write("""CHARACTER - quick guide
Select 'Char_Armature' (Object Mode) -> Object Properties > Custom Properties:
  Physics      1 = hair and clothes follow the cloth simulation, 0 = pose those bones by hand
  Blink_L/R, Smile, Mouth_A, Mouth_O, Brow_Up, Brow_Worried, Look_*   facial controls
  Leg_IK / Arm_IK   0 = FK, 1 = IK (use the ik_* bones)
Actions (Action Editor): see the list there; Physics_Test only shows the cloth and hair moving.
After changing the animation: select the SIM_ objects (collection Char_Physics) > Physics > Cloth > Cache > Delete Bake, then Bake.
Outline width: 'Anime_Outline' modifier on each mesh. Cel look: 'NPR_AnimeCel' node group (Cel Amount 0 = pure PBR).
""")
