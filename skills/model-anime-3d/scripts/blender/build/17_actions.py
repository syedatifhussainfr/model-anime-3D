# =====================================================================
#  ANIMATION  (30 fps, a few readable key poses per action)
# =====================================================================
scene.render.fps = 30
PRE = 20          # settle-in frames before frame 1
RIG.animation_data_create()
FACE_PROPS = list(KEYS) + list(LOOK)
def new_action(name):
    for b in PB: b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0)
    for k in FACE_PROPS: RIG[k] = 0.0
    act = bpy.data.actions.new(name); act.use_fake_user = True; RIG.animation_data.action = act; return act
X_, Y_, Z_ = (1, 0, 0), (0, 1, 0), (0, 0, 1)     # armature-space axes: x = character's left, y = back, z = up
def key(bn, frame, *rots, loc=None):
    """rots: (axis, degrees) applied in armature space, first = innermost"""
    p = PB[bn]; B = p.bone.matrix_local.to_quaternion(); q = Quaternion()
    for ax, d in rots: q = Quaternion(ax, math.radians(d)) @ q
    q = B.inverted() @ q @ B
    if q.dot(LASTQ.get(bn, q)) < 0: q.negate()
    LASTQ[bn] = q.copy(); p.rotation_quaternion = q; p.keyframe_insert("rotation_quaternion", frame=frame, group=bn)
    if loc is not None: p.location = p.bone.matrix_local.to_3x3().inverted() @ Vector((loc[0]*K, -loc[1]*K, loc[2]*K)); p.keyframe_insert("location", frame=frame, group=bn)
LASTQ = {}
def fkey(prop, seq):
    for f, v in seq: RIG[prop] = float(v); RIG.keyframe_insert(f'["{prop}"]', frame=f)
def blink(*frames):
    seq = []
    for f in frames: seq += [(f-3, 0), (f, 1), (f+1, 1), (f+5, 0)]
    for p in ("Blink_L", "Blink_R"): fkey(p, [(1-PRE, 0)] + seq)
def relaxed_hands(f, amt=1.):
    amt *= .4          # the modelled hand already carries the relaxed curl of the reference
    for sd, s in (("L", 1), ("R", -1)):
        for j, fn in enumerate(("index", "middle", "ring", "pinky")): key(f"{fn}_1.{sd}", f, (Y_, s*(5 + 2.5*j)*amt)); key(f"{fn}_2.{sd}", f, (Y_, s*(9 + 3*j)*amt))
def arms_rest(f, d=0.):
    for sd, s in (("L", 1), ("R", -1)): key("shoulder."+sd, f, (Y_, -s*d*.8)); key("upper_arm."+sd, f, (Y_, -s*(1.0 + d)), (X_, -2)); key("forearm."+sd, f, (X_, -6 - d)); key("hand."+sd, f, (X_, -2))
def fist(sd, f, deg):
    s = 1 if sd == "L" else -1
    for fn in ("index", "middle", "ring", "pinky"):
        for i in (1, 2, 3): key(f"{fn}_{i}.{sd}", f, (Y_, s*deg))
# --- Idle : breathing loop, 120 f ---
def idle_keys(f0, n=120, loops=1):
    for c in range(loops*2 + 1):
        f = f0 + c*n//2; u = c % 2
        key("hips", f, (Y_, 0), loc=(0, 0, -.8*u)); key("spine", f, (X_, .8*u)); key("chest", f, (X_, -1.8*u)); key("upper_chest", f, (X_, -1.0*u)); key("neck", f, (X_, 1.0*u)); arms_rest(f, 1.6*u); relaxed_hands(f, 1 + .2*u)
        key("head", f, (X_, .8*u), (Y_, 1.2 - 2.4*u))
A_IDLE = new_action("Idle"); idle_keys(1 - 0); blink(34, 92); fkey("Smile", [(1, .25), (61, .4), (121, .25)])
# --- Walk : in-place loop, 32 f ---
A_WALK = new_action("Walk"); LASTQ.clear()
def walk_keys(f0, cycles, n=32):
    legs = [(0, -24, 6, 16), (4, -20, 16, -2), (8, -9, 12, -3), (16, 17, 10, 4), (20, 14, 34, 20), (24, -10, 46, 10), (28, -26, 28, 2), (32, -24, 6, 16)]       # frame, thigh, knee, foot pitch
    for cyc in range(cycles):
        for sd, off in (("L", 0), ("R", 16)):
            for (f, th, kn, ft) in legs[:-1] if cyc < cycles - 1 else legs:
                fr = f0 + cyc*n + f + off
                key("thigh."+sd, fr, (X_, th)); key("shin."+sd, fr, (X_, kn)); key("foot."+sd, fr, (X_, -(ft) if f in (0, 32) else (ft if f in (16, 20) else 0))); key("toe."+sd, fr, (X_, -20 if f == 16 else 0))
        for q, f in enumerate(range(0, n + 1, 8)):
            fr = f0 + cyc*n + f; ph = 2*math.pi*f/n; c, s = math.cos(ph), math.sin(ph)
            key("hips", fr, (Z_, 5*c), (Y_, 1.8*s), loc=(1.5*s, 0, -5.5 if q % 2 == 0 else -1.2)); key("spine", fr, (Z_, -5*c), (X_, 2)); key("chest", fr, (Z_, -4*c)); key("neck", fr, (Z_, 2*c)); key("head", fr, (Z_, 2*c), (X_, 1.2 if q % 2 == 0 else -1.2))
            for sd, sg in (("L", 1), ("R", -1)): key("upper_arm."+sd, fr, (X_, 20*c*sg), (Y_, -sg*3)); key("forearm."+sd, fr, (X_, -16 - 9*(1 - c*sg))); key("hand."+sd, fr, (X_, 4*c*sg)); key("shoulder."+sd, fr, (Y_, 0))
            relaxed_hands(fr, 1.4)
walk_keys(1 - 64, 4); fkey("Smile", [(1, .35)]); 
for fc_ in ("Blink_L", "Blink_R"): fkey(fc_, [(1, 0), (15, 0), (18, 1), (19, 1), (23, 0), (33, 0)])
# --- Showcase : idle -> friendly wave -> twirl -> settle, 300 f ---
A_SHOW = new_action("Showcase"); LASTQ.clear()
idle_keys(1 - PRE, 60, 1)
def wave(f, sway): key("upper_arm.R", f, (Y_, 36 + sway*.12), (X_, -16)); key("forearm.R", f, (Z_, -38), (Y_, 112 + sway*.8)); key("hand.R", f, (Z_, -48), (Y_, sway*.7)); key("shoulder.R", f, (Y_, 6))
key("upper_arm.R", 45, (Y_, 1), (X_, -2)); key("forearm.R", 45, (X_, -6)); key("hand.R", 45, (X_, -2)); key("shoulder.R", 45, (Y_, 0))
for i, f in enumerate(range(68, 125, 8)): wave(f, 16 if i % 2 else -14)
for f, hd, ch in ((45, 0, 0), (68, 7, 3), (96, 9, 3), (124, 7, 2)): key("head", f, (Y_, hd), (Z_, -hd*.6)); key("chest", f, (Y_, -ch)); key("spine", f, (Y_, -ch*.5)); key("hips", f, (Y_, ch*.7), loc=(ch*1.5, 0, -.8)); key("upper_chest", f, (X_, 0)); key("neck", f, (X_, 0))
fist("R", 45, 6); fist("R", 66, -3); fist("R", 124, -3)
arms_rest(148, 0); relaxed_hands(148)
for f in (45, 124): key("upper_arm.L", f, (Y_, -2), (X_, -2)); key("forearm.L", f, (X_, -8)); key("hand.L", f, (X_, -2)); key("shoulder.L", f, (Y_, 0))
for f, tw in ((148, 0), (162, 16), (178, -150), (194, -330), (206, -372), (222, -360)): key("root", f, (Z_, tw))
for f, o in ((162, 6), (178, 34), (196, 36), (222, 4), (250, 1)):
    for sd, s in (("L", 1), ("R", -1)): key("upper_arm."+sd, f, (Y_, -s*o), (X_, -2)); key("forearm."+sd, f, (X_, -8 - o*.25)); key("shoulder."+sd, f, (Y_, -s*o*.1)); key("hand."+sd, f, (Y_, -s*o*.4))
for f, hd, hz in ((148, 0, 0), (162, -2, 8), (178, 0, -22), (194, 0, -14), (212, 4, 0), (250, 0, 0)): key("head", f, (Y_, hd), (Z_, hz)); key("neck", f, (Z_, hz*.4)); key("chest", f, (Z_, hz*.3)); key("spine", f, (Z_, hz*.2)); key("upper_chest", f, (X_, 0))
for f, z in ((148, -.5), (162, -7), (178, 3), (196, 3), (208, -5), (222, -.5)): key("hips", f, (Y_, 0), loc=(0, 0, z))
for f, t, kn in ((148, 0, 0), (162, -13, 25), (178, 0, 0)):           # small anticipation dip, then up on the balls of the feet
    for sd in "LR": key("thigh."+sd, f, (X_, t)); key("shin."+sd, f, (X_, kn)); key("foot."+sd, f, (X_, -(t+kn)*1.0))
for f, t, kn in ((185, -34, 62), (199, -10, 24), (208, -11, 21), (222, 0, 0)): key("thigh.R", f, (X_, t)); key("shin.R", f, (X_, kn)); key("foot.R", f, (X_, 24 if f == 185 else -(t+kn)))
for f, t, kn in ((196, 0, 0), (208, -11, 21), (222, 0, 0)): key("thigh.L", f, (X_, t)); key("shin.L", f, (X_, kn)); key("foot.L", f, (X_, -(t+kn)))
for f in (250, 280, 300): u = (f == 280); key("chest", f, (X_, -1.6*u)); arms_rest(f, 1.4*u); relaxed_hands(f); key("head", f, (Y_, 5*u + 1), (X_, .5*u))
blink(22, 58, 134, 208, 262); fkey("Smile", [(1, .2), (45, .25), (62, 1), (130, .9), (150, .7), (230, .9), (300, .5)]); fkey("Mouth_A", [(60, 0), (68, .55), (84, .15), (92, .5), (108, .1), (124, 0)]); fkey("Brow_Up", [(45, 0), (66, .7), (124, .4), (150, 0)])
RANGES = {"Idle": (1, 121), "Walk": (1, 33), "Showcase": (1, 300)}; CLIPS = [n for n in RANGES if n in cfg('physics.clips')]; RANGES = {n: RANGES[n] for n in CLIPS}
for n_ in ("Idle", "Walk", "Showcase"):
    if n_ not in CLIPS: bpy.data.actions.remove(bpy.data.actions[n_])
if not CLIPS:                                  # no animation wanted: only a short turn left and right that shows the cloth and hair moving; it is not exported
    new_action("Physics_Test"); LASTQ.clear(); RANGES["Physics_Test"] = (1, 120)
    for f, a, z in ((1 - PRE, 0, 0), (1, 0, 0), (14, 40, 0), (30, -40, 0), (46, 25, 0), (60, 0, 0), (68, 0, -14), (76, 0, 0), (120, 0, 0)):
        key("root", f, (Z_, a)); key("hips", f, (X_, 0), loc=(0, 0, z))
        for sd in "LR": key("thigh."+sd, f, (X_, 1.6*z)); key("shin."+sd, f, (X_, -3.2*z)); key("foot."+sd, f, (X_, 1.6*z))
MAIN_CLIP = "Showcase" if "Showcase" in CLIPS else list(RANGES)[-1]
def use_action(name):
    RIG.animation_data.action = bpy.data.actions[name]
    a_ = bpy.data.actions[name]
    if len(a_.slots): RIG.animation_data.action_slot = a_.slots[0]
    f0, f1 = RANGES[name]; scene.frame_start, scene.frame_end = f0, f1; set_cache(1 - PRE - 30, f1)
    for p_ in FACE_PROPS: RIG[p_] = 0.0
for n_ in [n for n in ("Idle", "Walk") if n in CLIPS]:                                    # endless loops in the editor
    for lay in bpy.data.actions[n_].layers:
        for st in lay.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves: fc.modifiers.new('CYCLES')
use_action(MAIN_CLIP); scene.frame_set(1)
