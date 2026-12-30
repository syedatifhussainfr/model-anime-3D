# =====================================================================
#  PHYSICS : cloth-simulated proxies drive the skirt, bow and hair bones
#  proxy (cloth, pinned at the root) -> Damped Track -> bones -> skinned mesh
#  This gives a live simulation in Blender AND bakes to plain bone keys
#  for FBX / GLB.
# =====================================================================
m_sim = bpy.data.materials.new("SIM_Proxy"); m_sim.diffuse_color = (.2, .7, 1, .35)
def bone_parent(ob, bn):
    ob.parent = RIG; ob.parent_type = 'BONE'; ob.parent_bone = bn; b = RIG.data.bones[bn]
    ob.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
def proxy(name, V, F, pin, groups, bn):
    ob = new_object(name, V, F, "Char_Physics", m_sim, uv=np.zeros((len(V), 2)), recalc=False); g = ob.vertex_groups.new(name="Pin")
    for i, w in enumerate(pin): g.add([i], float(w), 'REPLACE')
    for k, idx in groups.items(): ob.vertex_groups.new(name=k).add([int(i) for i in idx], 1., 'REPLACE')
    bone_parent(ob, bn); ob.hide_render = True; ob.display_type = 'WIRE'; ob.show_in_front = False; return ob
def cloth(ob, gravity, mass, stiff, bend, damp, air, pin_k, collide):
    c = ob.modifiers.new("Cloth", 'CLOTH'); s = c.settings; s.quality = 8; s.mass = mass; s.tension_stiffness = s.compression_stiffness = stiff; s.shear_stiffness = stiff*.4; s.bending_stiffness = bend
    s.tension_damping = s.compression_damping = damp; s.shear_damping = damp; s.bending_damping = .6; s.air_damping = air; s.vertex_group_mass = "Pin"; s.pin_stiffness = pin_k; s.effector_weights.gravity = gravity; s.time_scale = 1.
    c.collision_settings.use_collision = collide; c.collision_settings.distance_min = .006; c.collision_settings.collision_quality = 4; c.collision_settings.use_self_collision = False; return c
SOFT = cfg('physics.soft')          # 0 = firm cloth (long hair, skirts), 1 = soft cloth that swings but returns to the modelled shape (short hair, heavy hoodie, wide trousers)
def soften(ob, k):
    s = ob.modifiers["Cloth"].settings; mix = lambda a, b: a + (b - a)*k
    s.tension_stiffness = s.compression_stiffness = mix(s.tension_stiffness, 4); s.shear_stiffness = mix(s.shear_stiffness, .4); s.bending_stiffness = mix(s.bending_stiffness, .15)
    s.tension_damping = s.compression_damping = mix(s.tension_damping, 2); s.shear_damping = mix(s.shear_damping, 2); s.bending_damping = mix(s.bending_damping, .3); s.air_damping = mix(s.air_damping, 1)
# ---- skirt shell + bow tails ----
SIMS = []
if part('skirt'):
    na, zs = 48, np.interp(np.arange(13)/3, np.arange(5), SKJ); a = np.arange(na)*2*np.pi/na
    V = np.array([skirt_pt(a, z, 2, .3) for z in zs]).reshape(-1, 3); F = grid_faces(len(zs), na, True); pin = np.repeat(np.interp(np.arange(len(zs)), [0, 1, 2, 5, 12], [1, 1, .42, .10, .025]), na); G = {}
    for i in range(N_SK):
        for s in range(1, 5): r = {1: 3, 2: 6, 3: 9, 4: 12}[s]; G[f"skirt_{i:02d}_{s}"] = [r*na + i*3]
    for sd, sg in (("L", 1), ("R", -1)) if part("apron") else ():
        C = curve([(3,-39,606),(12,-53,580),(21,-65,545)], 7)*[sg, 1, 1]; o = len(V); S_ = np.array((1., 0, 0)); B = np.stack([C - S_*6, C, C + S_*6], 1); V = np.vstack([V, B.reshape(-1, 3)]); F += grid_faces(7, 3, False, o); pin = np.append(pin, np.repeat([1, 1, .35, .2, .12, .08, .06], 3)); G["bow_1."+sd] = [o + 3*3 + 1]; G["bow_2."+sd] = [o + 6*3 + 1]
    SIM_SKIRT = proxy("SIM_Skirt_Cloth", V, F, pin, G, "hips"); cloth(SIM_SKIRT, .45, .25, 18, .8, 6, 1.4, 1.1, True)
    SIMS.append(SIM_SKIRT)
# ---- hoodie hem, drawstrings, trouser legs ----
def ring_proxy(name, pt, J, n, bone_name, bn, pins, args):
    zs = [J[0], (J[0]+J[1])/2, J[1], (J[1]+J[2])/2, J[2]]; V = np.array([pt(k*np.pi/n, z) for z in zs for k in range(2*n)]); G = {bone_name(i, s): [2*s*2*n + 2*i] for i in range(n) for s in (1, 2)}
    o = proxy(name, V, grid_faces(5, 2*n, True), np.repeat(pins, 2*n), G, bn); cloth(o, *args); soften(o, SOFT['clothes']); SIMS.append(o)
if N_HEM:
    ring_proxy("SIM_Hoodie_Cloth", hem_pt, HEMJ, N_HEM, lambda i, s: f"hem_{i:02d}_{s}", "hips", [1, .6, .32, .18, .1], (.3, .3, 20, 1., 6, 1.4, 1.2, False))
    if CORDJ:
        V, F, pin, G = [], [], [], {}
        for sd, sg in (("L", 1), ("R", -1)):
            zs = [CORDJ[0] + 8, CORDJ[0], (CORDJ[0]+CORDJ[1])/2, CORDJ[1], (CORDJ[1]+CORDJ[2])/2, CORDJ[2]]; o = len(V)
            for z in zs: c = cord_pt(sg, z) + [0, 4, 0]; V += [c - [3, 0, 0], c, c + [3, 0, 0]]
            F += grid_faces(6, 3, False, o); pin += list(np.repeat([1, 1, .4, .2, .1, .05], 3)); G["cord_1."+sd] = [o + 10]; G["cord_2."+sd] = [o + 16]
        o = proxy("SIM_Drawstrings", np.array(V), F, pin, G, "upper_chest"); cloth(o, .4, .2, 18, .5, 5, 1.2, 1., False); SIMS.append(o)
for sd, sg in (("L", 1), ("R", -1)) if N_CUFF else (): ring_proxy("SIM_Trousers_"+sd, lambda a, z: cuff_pt(sg, a, z), CUFFJ, N_CUFF, lambda i, s: f"cuff_{i:02d}_{s}.{sd}", "shin."+sd, [1, .6, .3, .16, .08], (.3, .3, 20, 1., 6, 1.4, 1.2, False))
# ---- hair shell + bangs ----
azs = np.linspace(HAIR_AZ[0], HAIR_AZ[-1], (len(HAIR_AZ)-1)*2 + 1); azs = np.interp(np.arange(len(azs))/2, np.arange(len(HAIR_AZ)), HAIR_AZ); zz = np.array([HJ[0] + 16, HJ[0], (HJ[0]+HJ[1])/2, HJ[1], (HJ[1]+HJ[2])/2, HJ[2], (HJ[2]+HJ[3])/2, HJ[3]]); n = len(azs)
V = np.array([hair_env(azs, np.full(n, float(hair_z2v(z))), .95) for z in zz]).reshape(-1, 3); F = grid_faces(len(zz), n); pin = np.repeat([1, 1, .60, .38, .24, .17, .12, .09], n); G = {}
for i in range(len(HAIR_AZ)):
    for s in (1, 2, 3): G[f"hair_{i:02d}_{s}"] = [{1: 3, 2: 5, 3: 7}[s]*n + i*2]
for i, x in enumerate(BANG_X):
    J = BJ[abs(x)]; C = np.array([bang_joint(x, z) for z in (J[0]+8, J[0], (J[0]+J[1])/2, J[1], (J[1]+J[2])/2, J[2])]); o = len(V); B = np.stack([C - [4, 0, 0], C, C + [4, 0, 0]], 1); V = np.vstack([V, B.reshape(-1, 3)]); F += grid_faces(6, 3, False, o); pin = np.append(pin, np.repeat([1, 1, .75, .5, .36, .27], 3)); G[f"bang_{i:02d}_1"] = [o + 3*3 + 1]; G[f"bang_{i:02d}_2"] = [o + 5*3 + 1]
h_ = SOFT['hair']; pin = np.where((np.arange(len(pin)) >= n*len(zz)) & (pin < 1), pin*(1 - .5*h_), pin)
SIM_HAIR = proxy("SIM_Hair_Cloth", head_place(V), F, pin, G, "head"); cloth(SIM_HAIR, .25 + (.04 - .25)*h_, .18, 22, 3.0, 5, 1.0, 1.6 + .85*h_, h_ < .5); soften(SIM_HAIR, h_)      # short hair starts so close to the head that collisions only make it shake
SIMS.append(SIM_HAIR)
# ---- colliders (capsules riding on single bones: no dependency cycles) ----
def capsule(name, A, B, ra, rb, bn):
    A, B = np.array(A, float), np.array(B, float); T = norm(B - A); U = norm(np.cross(T, (0.3, 1, 0))); W_ = np.cross(T, U); R = []; th = np.arange(20)*2*np.pi/20
    prof = [(-ra*math.sin(q), ra*math.cos(q), 0) for q in np.linspace(1.45, 0, 5)] + [(rb*math.sin(q), rb*math.cos(q), 1) for q in np.linspace(0, 1.45, 5)]
    for h, r, e in prof: R.append((B if e else A) + T*h + (U*np.cos(th)[:, None] + W_*np.sin(th)[:, None])*r)
    V = np.concatenate(R + [[A - T*ra], [B + T*rb]]); F = grid_faces(10, 20, True) + [((j+1) % 20, j, 200) for j in range(20)] + [(180+j, 180+(j+1) % 20, 201) for j in range(20)]
    ob = new_object(name, V, F, "Char_Physics", m_sim, uv=np.zeros((len(V), 2))); bone_parent(ob, bn); c = ob.modifiers.new("Collision", 'COLLISION'); ob.collision.thickness_outer = .006; ob.collision.cloth_friction = 2; ob.collision.damping = .4; ob.hide_render = True; ob.display_type = 'WIRE'; return ob
def leg_k(z):
    """legs wider than the standard ones need wider colliders; thicker than that crumples the skirt"""
    r = [max(np.interp(z, *np.array(sorted((q[0], q[k]) for q in L), float).T) for k in (3, 4)) for L in (cfg('body.leg_rows'), ST.BASE['body']['leg_rows'])]; return max(1., r[0]/r[1])
for sd, sg in (("L", 1), ("R", -1)):
    M = np.array((sg, 1, 1)); k0, k1, k2 = leg_k(490), leg_k(KNEE[2]), leg_k(170); capsule("COL_Thigh_"+sd, np.array((33,0,500))*M, KNEE*M, 35*k0, 30*k1, "thigh."+sd); capsule("COL_Shin_"+sd, KNEE*M, np.array((29,-18,170))*M, 30*k1, 28*k2, "shin."+sd)
if HJ[3] < -14: capsule("COL_Chest", (0,-6,690), (0,-8,728), 40, 34, "upper_chest")                    # hair that reaches the shoulders also meets chest and back
capsule("COL_Hips", (-24,-6,545), (24,-6,545), 38, 38, "hips"); capsule("COL_Neck", (0,-5,755), (0,-5,CHIN+4), 20, 19, "neck"); capsule("COL_Shoulders", (-52,-8,737), (52,-8,737), 13, 13, "upper_chest")
# ---- bones follow the simulation ----
for src in SIMS:
    for g in src.vertex_groups:
        if g.name == "Pin": continue
        c = PB[g.name].constraints.new('DAMPED_TRACK'); c.name = "Physics"; c.target = src; c.subtarget = g.name; c.track_axis = "TRACK_Y"; add_driver(c, "influence", "Physics", "v*.3" if g.name.startswith("bow") else f"v*{.6 + .2*SOFT['clothes']:.2f}" if g.name.startswith(("hem", "cuff")) else None)       # the bow rides on the skirt and swings a little on top
def set_cache(a, b):
    """a new movement never starts on the stored frames of the one before"""
    for o in SIMS:
        pc = o.modifiers["Cloth"].point_cache
        if pc.is_baked:
            with bpy.context.temp_override(scene=scene, active_object=o, object=o, point_cache=pc): bpy.ops.ptcache.free_bake()
        pc.frame_start = a - 1; pc.frame_end = b; pc.frame_start = a; o.update_tag()

