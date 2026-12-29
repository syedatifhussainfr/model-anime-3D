"""First step of the animation library: adds speech, expression, lid and brow controls to the finished character.
The meshes and colours stay as they are. Run by run.py library:  blender -b <Character>.blend --python rig_face.py"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import settings as ST
from face_geometry import *
OUT = os.path.join(ST.LIB, "Animation_Master.blend"); os.makedirs(ST.LIB, exist_ok=True); SC = K/.0017
RIG = bpy.data.objects["Char_Armature"]; O = bpy.data.objects
MZ, SW, MD = MOUTH_Z, MOUTH_W + .8, MOUTH_Z - 21.6                      # height of the closed lips, half width of the lip cut

# ------------------------------------------------------------------ controls
FACE_CTRL = ["Smile", "Mouth_A", "Mouth_O", "Brow_Up", "Brow_Worried", "Open_Smile", "Mouth_Round", "Frown", "Mouth_Parted", "Jaw_Open", "Lip_Wide", "Lip_Narrow", "Lip_Press",
    "Lip_Upper_Up", "Lip_Lower_Down", "Lip_Pucker", "Corner_Up_L", "Corner_Up_R", "Teeth_Show", "Tongue_Up", "Brow_Raise_L", "Brow_Raise_R", "Brow_InnerUp_L", "Brow_InnerUp_R",
    "Brow_Down_L", "Brow_Down_R", "Lid_Happy_L", "Lid_Happy_R", "Lid_Wide_L", "Lid_Wide_R", "Lid_Squint_L", "Lid_Squint_R", "Lid_Lower", "Cheek_Raise", "Blush", "Gaze_X", "Gaze_Y"]
EYE_CTRL = ["Blink_L", "Blink_R", "Look_Left", "Look_Right", "Look_Up", "Look_Down"]
VIS_CTRL = ["Vis_Rest", "Vis_AH", "Vis_EE", "Vis_OH", "Vis_OO", "Vis_MBP", "Vis_FV", "Vis_L", "Vis_SZ", "Vis_SHCH"]
for k in FACE_CTRL + EYE_CTRL + VIS_CTRL:
    if k not in RIG: RIG[k] = 0.0
    lo = -1. if k.startswith("Gaze") else 0.
    RIG.id_properties_ui(k).update(min=lo, max=1., soft_min=lo, soft_max=1., default=0., description={"F": "Expression", "E": "Eyes", "V": "Speech"}["F" if k in FACE_CTRL else "E" if k in EYE_CTRL else "V"] + " control")
    RIG.property_overridable_library_set(f'["{k}"]', True)
RIG["Speech_Active"] = 0.0; RIG.id_properties_ui("Speech_Active").update(min=0., max=1., description="Driven: total speech weight. Fades the expression's own mouth opening so the jaw never opens twice")
def drive(owner, path, expr, **props):
    try: owner.driver_remove(path)
    except TypeError: pass
    d = owner.driver_add(path).driver; d.type = 'SCRIPTED'
    for n, p in props.items(): v = d.variables.new(); v.name = n; v.targets[0].id = RIG; v.targets[0].data_path = f'["{p}"]'
    d.expression = expr
drive(RIG, '["Speech_Active"]', "min(1," + "+".join(f"v{i}" for i in range(len(VIS_CTRL))) + ")", **{f"v{i}": k for i, k in enumerate(VIS_CTRL)})

# ------------------------------------------------------------------ mouth shapes
def spec(W=SW, up=0., op=0., c=0., jaw=0., pro=0., k=2.2, tu=None, tl=None, tg=None, cl=None, cr=None, flat=.55):
    """W half width, up/op lift of the upper / drop of the lower lip, c corner height, jaw chin drop, pro forward push,
    tu/tl upper/lower teeth (edge height, visible height, half width), tg tongue (centre height, half width, half height)"""
    return dict(W=W, up=up, op=op, cl=c if cl is None else cl, cr=c if cr is None else cr, jaw=jaw, pro=pro, k=k, tu=tu, tl=tl, tg=tg, flat=flat)
MOUTHS = {
 "Open_Smile": spec(12, .8, 13, 2.8, 3.2, k=2.3, tg=(11.0, 8.8, 5.6), flat=.55),
 "Mouth_Parted": spec(7.6, 1.8, 3.6, -1.6, .8, tu=(22.0, 2.4, 6.6), tg=(17.0, 5, 1.6)),
 "Jaw_Open": spec(8.7, .8, 9.5, 0, 4.2, tg=(12.5, 6, 3.2)),
 "Lip_Wide": spec(12.6), "Lip_Narrow": spec(5.0), "Lip_Press": spec(8.3, 0, 0, -.1, 0, -.9),
 "Lip_Upper_Up": spec(8.7, 3.0, 0, 0, 0, tu=(22.6, 2.6, 7.4)), "Lip_Lower_Down": spec(8.7, 0, 4.0, 0, .8, tl=(20.6, 2.6, 7.0)),
 "Lip_Pucker": spec(2.4, .8, .7, -.6, 0, 2.0, k=2.0, flat=.5), "Frown": spec(7.6, 0, 0, -2.6),
 "Corner_Up_L": spec(cl=3.0, cr=0.), "Corner_Up_R": spec(cl=0., cr=3.0),
 "Mouth_Round": spec(4.4, 2.4, 6.4, -2.0, 1.6, .6, k=2.0, tg=(16.4, 3.6, 2.6), flat=.5),
 "Vis_AH": spec(9.2, 5.2, 14.0, -4.6, 5.4, k=2.0, tu=(23.6, 4.0, 6.4), tg=(11.4, 7.2, 7.0), flat=.5),
 "Vis_EE": spec(13.2, 2.6, 5.4, 1.8, 1.0, k=3.2, tu=(19.7, 6.5, 13.2), tl=(19.7, 5.6, 12.6)),
 "Vis_OH": spec(6.4, 4.2, 10.0, -3.4, 3.8, 1.2, k=2.0, tg=(13.2, 5.4, 5.4), flat=.5),
 "Vis_OO": spec(2.6, 1.3, 1.9, -.4, .3, 2.4, k=2.0, flat=.5),
 "Vis_FV": spec(9.8, 1.7, 2.9, -1.2, .4, k=3.0, tu=(19.1, 5.0, 9.6)),
 "Vis_L": spec(11.0, 2.6, 9.0, .8, 2.4, k=2.4, tu=(21.4, 4.6, 10.2), tg=(15.6, 7.4, 5.2)),
 "Vis_SZ": spec(11.2, 2.4, 4.4, .3, .8, k=3.4, tu=(19.9, 6.0, 11.2), tl=(19.9, 5.0, 10.8)),
 "Vis_SHCH": spec(7.0, 2.6, 4.6, -.8, .8, 2.2, k=2.0, flat=.5, tu=(20.4, 5.0, 6.8), tl=(20.2, 4.4, 6.4)),
}
def seam(s, m, lower):
    c = np.where(s > 0, m['cl'], m['cr'])*np.abs(s)**1.8; h = np.maximum(1 - np.abs(s)**m['k'], 0)**m['flat']
    return c + (-m['op'] if lower else m['up'])*h
def mouth_field(P, lip, m, cavity):
    """move points of the skin and mouth bag for one mouth shape"""
    Q = P.copy(); x, f, z = P[:, 0], P[:, 1], P[:, 2] - CHIN; ax = np.abs(x); s = np.clip(x/SW, -1, 1); low = lip < 0; front = smooth(14, 34, f)
    side = np.exp(-(np.maximum(ax - SW, 0)/7.5)**2); dU, dL = seam(s, m, False), seam(s, m, True); jw = m['jaw']*np.exp(-(ax/25)**4)*smooth(12, 40, f)*smooth(-15, -2, z)
    gu = np.exp(-(np.maximum(z - MZ, 0)/6.5)**2)*side*front; t = np.clip((MZ - z)/MZ, 0, 1)
    dzl = dL*side*front*(1 - t)**1.15 - jw*(1 - (1 - t)**1.6)
    dz = np.where(low, dzl, dU*gu); gx = np.exp(-((z - MZ)/9.5)**2)*side*front; dx = s*(m['W'] - SW)*gx
    if cavity is not None: dz = np.where(cavity, np.where(low, dL, dU), dz); dx = np.where(cavity, s*(m['W'] - SW), dx)
    Q[:, 0] += dx; Q[:, 2] += dz; mv = (np.abs(dx) + np.abs(dz) > 1e-3) & (z < MZ + 23.4) & (f > 14)
    zr = np.where(cavity, MZ, z) if cavity is not None else z; z1 = zr + dz + np.where(low, jw*(1 - (1 - t)**1.6), 0)
    if mv.any():
        f0 = face_f(x[mv], np.maximum(zr[mv], .5)); on = smooth(7, 4, np.abs(f[mv] - f0)) if cavity is None else np.where(cavity[mv], 1., smooth(7, 4, np.abs(f[mv] - f0))*smooth(1.5, 7, z[mv] - jaw_z(x[mv])))
        Q[mv, 1] += np.clip(face_f(Q[mv, 0], np.maximum(z1[mv], .5)) - f0, -9, 6)*on
    Q[:, 1] += m['pro']*np.exp(-((z - MZ)/6)**2)*np.exp(-(x/8)**2)*front - .16*jw
    return Q
def teeth_field(P, m, mat):
    """teeth and tongue get explicit places; what a shape does not use stays tucked behind the lips"""
    Q = P.copy(); x, f, z = P[:, 0], P[:, 1], P[:, 2] - CHIN; W = m['W']; cv = lambda q: np.where(q > 0, m['cl'], m['cr'])*np.clip(np.abs(q)/W, 0, 1.1)**1.8
    z = z - MD; cz = CHIN + MD; U, L, T = (mat == 0) & (z > 21), (mat == 0) & (z <= 21), mat == 1     # z: as if the mouth were at the default height
    arch = lambda M: face_f(Q[M, 0], np.full(M.sum(), MZ)) - 1.7 + (f[M] - 38 - 11*np.sqrt(np.maximum(1 - (x[M]/8.2)**2, 0)))*.6 - .35*m['jaw'] + m['pro']*np.exp(-(Q[M, 0]/8)**2)      # rows sit just behind the lips
    if m['tu']:
        e, h, w = m['tu']; Q[U, 0] = x[U]*w/8.2; Q[U, 2] = cz + e + (z[U] - 23.9)/2.8*h + cv(Q[U, 0])*.8; Q[U, 1] = arch(U)
    else: Q[U, 2] += m['up'] + 1.5
    if m['tl']:
        e, h, w = m['tl']; Q[L, 0] = x[L]*w/8.2; Q[L, 2] = cz + e - .12 - (17.2 - z[L])/2.8*h + cv(Q[L, 0])*.8; Q[L, 1] = arch(L) - .3
    else: Q[L, 2] -= m['op'] + 1.5
    if m['tg']:
        e, w, h = m['tg']; Q[T, 0] = x[T]*w/5.4; Q[T, 2] = cz + e + (z[T] - 17.2)/1.7*h; Q[T, 1] = f[T] + 3.4
    else: Q[T, 2] -= m['op']*.8
    return Q

# ------------------------------------------------------------------ lids, brows, cheeks
def lids(sg, mode):
    def fn(P, kind):
        Q = P.copy(); x, z = P[:, 0]*sg, P[:, 2] - CHIN; m = (x > 4) & (x < EYE_OUT + 11.4) & (P[:, 1] > 5) & (z > ECZ - 29*EW) & (z < BROW_Z - 1.7); xc = np.clip(x, EYE_IN, EYE_OUT); zu, zl = eye_up(xc), eye_lo(xc)
        fade = smooth(9, 0, np.abs(x - xc)); upper = z > (zu + zl)/2; ku = (1 - np.clip((z - zu)/(BROW_Z - 2.2 - zu), 0, 1))**2; kl = (1 - np.clip((zl - z)/15, 0, 1))**2
        if mode == 'happy': zc = ECZ + ESZ*(.6 - 5.6*((xc - ECX)/(12.6*ESX))**2); du, dl = zc - zu, zc - zl
        elif mode == 'wide': b = np.clip(1 - ((xc - ECX)/(13*ESX))**2, 0, 1); du, dl = 2.6*b, -1.0*b
        else: b = np.clip(1 - ((xc - ECX)/(14*ESX))**2, 0, 1); du, dl = -3.0*np.clip(b + .35, 0, 1), 1.7*b
        if kind == 'lash':
            o_ = z - zu
            dz = zc + np.where(o_ > 0, 5.0*np.tanh(o_/5.5), 1.9*np.tanh(o_/5.5)) - z if mode == 'happy' else du
        elif kind == 'lashlow': dz = dl - (.4 if mode == 'happy' else 0)
        elif kind == 'crease': dz = du*.30
        elif kind == 'head': dz = np.where(upper, du*ku, dl*kl)*fade
        else: return Q
        Q[:, 2] += np.where(m, dz, 0); R = slide(P, Q)
        if mode == 'happy': R[:, 1] += np.where(m, {'head': np.where(upper, 1.1*np.clip(-dz/14, 0, 1), 0), 'lash': .8, 'crease': .9, 'lashlow': 0}[kind], 0)
        return R
    return fn
def slide(P, Q):
    m = np.abs(P - Q).max(1) > 1e-4; Q = Q.copy()
    if m.any(): f0 = face_f(P[m, 0], P[m, 2] - CHIN); Q[m, 1] += np.clip(face_f(Q[m, 0], Q[m, 2] - CHIN) - f0, -5, 5)*(np.abs(P[m, 1] - f0) < 6)*smooth(3, 9, P[m, 2] - CHIN)
    return Q
def brow(sg, kind_):
    def fn(P, kind):
        Q = P.copy(); m = P[:, 0]*sg > 0; t = np.clip((np.abs(P[:, 0]) - 13.6)/32.8, 0, 1)
        if kind == 'brow':
            if kind_ == 'raise': dz = 3.4 + 1.2*np.sin(np.pi*t)
            elif kind_ == 'inner': dz = lerp(-2.6, -9.5, t**.85) + 1.2*np.sin(np.pi*t)
            else: dz = lerp(-13.0, -3.2, t**.9) - .8*np.sin(np.pi*t); Q[:, 0] -= m*sg*1.6*(1 - t)
            base = BROW_Z + .2 - 5.2*t**2.2; thick = 1.0 if kind_ == 'raise' else 1.7
            Q[:, 2] += m*(dz + (P[:, 2] - CHIN - base)*(thick - 1)); Q = slide(P, Q); Q[:, 1] += m*(.5 if kind_ == 'down' else 0); return Q
        if kind == 'crease': Q[:, 2] += m*{'raise': .8, 'inner': -.6, 'down': -2.6}[kind_]; return slide(P, Q)
        return Q
    return fn
def cheek(P, kind):
    Q = P.copy(); x, z = P[:, 0], P[:, 2] - CHIN
    if kind == 'head': g = np.exp(-((z - NOSE_Z + 1)/8)**2 - ((np.abs(x) - 25)/9)**2)*(P[:, 1] > 12); Q[:, 2] += 1.8*g; Q[:, 1] += .8*g
    return Q

def co_px(ob): a = np.empty(len(ob.data.vertices)*3); (ob.data.shape_keys.reference_key.data if ob.data.shape_keys else ob.data.vertices).foreach_get("co", a); a = a.reshape(-1, 3)/K; a[:, 1] *= -1; return a
def add_key(ob, name, P, Q):
    if np.abs(Q - P).max() < 1e-3: return None
    if not ob.data.shape_keys: ob.shape_key_add(name="Basis", from_mix=False)
    sk = ob.data.shape_keys.key_blocks.get(name) or ob.shape_key_add(name=name, from_mix=False); sk.data.foreach_set("co", to_m(Q).astype(np.float32).ravel()); sk.slider_min = 0; sk.slider_max = 1.; return sk
HEAD, TEETH, LINE = O["Char_Head"], O["Char_Teeth_Tongue"], O["Char_Mouth_Line"]
# a second ink line for the lower lip; hidden behind the first one while the mouth is closed
if "Char_Mouth_Line_Lower" not in O:
    n = LINE.copy(); n.data = LINE.data.copy(); n.name = n.data.name = "Char_Mouth_Line_Lower"
    for c in LINE.users_collection: c.objects.link(n)
    if n.data.shape_keys: n.shape_key_clear()
    P = co_px(n); P[:, 2] = CHIN + MZ + (P[:, 2] - CHIN - MZ - .3)*.55 + .05; P[:, 0] *= .985; P[:, 1] -= .35; n.data.vertices.foreach_set("co", to_m(P).astype(np.float32).ravel()); n.data.update()
LOWL = O["Char_Mouth_Line_Lower"]
lipa = np.zeros(len(HEAD.data.vertices), np.int32); HEAD.data.attributes["lip_side"].data.foreach_get("value", lipa)
PH = co_px(HEAD); inmouth = np.zeros(len(PH), bool)
for p in HEAD.data.polygons:
    if HEAD.material_slots[p.material_index].name.startswith("Mouth"): inmouth[list(p.vertices)] = True
tm = np.zeros(len(TEETH.data.vertices), int)
for p in TEETH.data.polygons: tm[list(p.vertices)] = p.material_index
opening = {"Open_Smile", "Mouth_Parted", "Jaw_Open", "Lip_Lower_Down", "Lip_Upper_Up", "Lip_Pucker"}
for name, m in MOUTHS.items():
    cav = inmouth.copy(); add_key(HEAD, name, PH, mouth_field(PH, lipa, m, cav))
    for ob, low in ((LINE, False), (LOWL, True)):
        P = co_px(ob); d = P[:, 2] - CHIN - MZ; s = np.clip(P[:, 0]/SW, -1, 1); base = P.copy(); base[:, 2] = CHIN + MZ; h = seam(s, m, low); Q = P.copy()
        opened = m['up'] + m['op'] > .4; Q[:, 0] += s*(m['W'] - SW); Q[:, 2] = CHIN + MZ + h + (np.where(d > .05, .15, -.65) if opened and low else d*(1. if not opened else .9))
        z1 = Q[:, 2] - CHIN; Q[:, 1] += np.clip(face_f(Q[:, 0], z1) - face_f(P[:, 0], P[:, 2] - CHIN), -9, 6) + m['pro']*np.exp(-(P[:, 0]/8)**2) + ((1.15 if low else .45) if opened else 0) - (.16*m['jaw'] if low else 0); add_key(ob, name, P, Q)
    P = co_px(TEETH); add_key(TEETH, name, P, teeth_field(P, m, tm))
# the older shapes also need the lower ink line
for name, m in (("Smile", None), ("Mouth_A", spec(8.7, 1.1, 8.5, 0, 3)), ("Mouth_O", spec(5.9, 1.1, 6.5, 0, 2.3))):
    P = co_px(LOWL); Q = P.copy(); s = P[:, 0]/8.0
    if m: s = np.clip(P[:, 0]/SW, -1, 1); Q[:, 0] += s*(m['W'] - SW); Q[:, 2] += seam(s, m, True); Q[:, 1] += face_f(Q[:, 0], Q[:, 2] - CHIN) - face_f(P[:, 0], P[:, 2] - CHIN) + .3
    else: e = np.clip(np.abs(P[:, 0])/8.0, 0, 1.4); g = np.exp(-(np.abs(P[:, 0])/15)**4); Q[:, 0] += P[:, 0]*.16*g; Q[:, 2] += (3.0*e**1.8 - .7)*g
    add_key(LOWL, name, P, Q)
# tongue and teeth on their own
P = co_px(TEETH); z = P[:, 2] - CHIN; Q = P.copy(); T = tm == 1; Q[T, 2] += 5.2*smooth(34, 48, P[T, 1]); Q[T, 1] += 1.5; add_key(TEETH, "Tongue_Up", P, Q)
Q = P.copy(); T = (tm == 0) & (z > 21 + MD); Q[T, 2] -= 3.2; Q[T, 1] += 4.5; add_key(TEETH, "Teeth_Show", P, Q)
KIND = {"Char_Head": 'head', "Char_Eyelashes_Upper": 'lash', "Char_Eyelashes_Lower": 'lashlow', "Char_Eyelid_Crease": 'crease', "Char_Eyebrows": 'brow'}
FN = {"Cheek_Raise": cheek}
for sd, sg in (("L", 1), ("R", -1)):
    for k, md in (("Lid_Happy_", 'happy'), ("Lid_Wide_", 'wide'), ("Lid_Squint_", 'squint')): FN[k + sd] = lids(sg, md)
    for k, md in (("Brow_Raise_", 'raise'), ("Brow_InnerUp_", 'inner'), ("Brow_Down_", 'down')): FN[k + sd] = brow(sg, md)
for on, kind in KIND.items():
    for name, fn in FN.items(): P = co_px(O[on]); add_key(O[on], name, P, fn(P, kind))

# ------------------------------------------------------------------ drivers: one mixing rule per shape
EXPR_MOUTH = {"Open_Smile", "Mouth_Round", "Mouth_Parted", "Jaw_Open", "Mouth_A", "Mouth_O", "Lip_Upper_Up", "Lip_Lower_Down", "Lip_Pucker", "Lip_Narrow", "Lip_Wide"}
for ob in [o for o in O if o.type == 'MESH' and o.data.shape_keys and o.name.startswith("Char_")]:
    ob.data.shape_keys.name = ob.name + "_Keys"
    for kb in ob.data.shape_keys.key_blocks[1:]:
        n = kb.name; path = f'key_blocks["{n}"].value'; ow = ob.data.shape_keys; ow_ = lambda e, **p: drive(ow, path, e, **p)
        if n in EXPR_MOUTH: ow_("v*(1-s)", v=n, s="Speech_Active")                         # speech owns the jaw
        elif n == "Smile": ow_("max(v,o*s*.6)*(1-o*(1-s))", v=n, o="Open_Smile", s="Speech_Active")
        elif n in ("Frown",): ow_("v*(1-.55*s)", v=n, s="Speech_Active")
        elif n == "Lip_Press": ow_("max(v*(1-s),b)", v=n, s="Speech_Active", b="Vis_MBP")
        elif n.startswith("Blink_"): ow_("max(v,.5*l)*(1-h)", v=n, l="Lid_Lower", h="Lid_Happy_" + n[-1])
        elif n.startswith(("Lid_Wide", "Lid_Squint")): ow_("v*(1-b)*(1-h)", v=n, b="Blink_" + n[-1], h="Lid_Happy_" + n[-1])
        elif n in ("Look_Left", "Look_Right"): ow_(f"min(1,max(0,v{'+' if n == 'Look_Left' else '-'}g))", v=n, g="Gaze_X")
        elif n in ("Look_Up", "Look_Down"): ow_(f"min(1,max(0,v{'+' if n == 'Look_Up' else '-'}g))", v=n, g="Gaze_Y")
        else: ow_("v", v=n)
# blush: a soft tint over her existing cheek colour
mt = bpy.data.materials["Skin_Face"]; nt = mt.node_tree
if "Blush_Mix" not in nt.nodes:
    P = PH; g = np.exp(-((np.abs(P[:, 0]) - 29)/9.5)**2 - ((P[:, 2] - CHIN - NOSE_Z)/6.0)**2)*(P[:, 1] > 5); at = HEAD.data.attributes.new("Blush_Mask", 'FLOAT', 'POINT'); at.data.foreach_set("value", g.astype(np.float32))
    N, L = nt.nodes, nt.links; a = N.new('ShaderNodeAttribute'); a.attribute_name = "Blush_Mask"; v = N.new('ShaderNodeValue'); v.name = "Blush_Amount"; mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.name = "Blush_Mix"
    img = N["Image Texture"].outputs[0]; dst = [l.to_socket for l in img.links]; L.new(a.outputs["Fac"], mu.inputs[0]); L.new(v.outputs[0], mu.inputs[1]); L.new(mu.outputs[0], mx.inputs[0]); L.new(img, mx.inputs[6]); mx.inputs[7].default_value = (.93, .30, .27, 1)
    for d in dst: L.new(mx.outputs[2], d)
    drive(nt, 'nodes["Blush_Amount"].outputs[0].default_value', "v*.42", v="Blush")

# her teeth were never visible before: keep them white inside the mouth. Loose hair no longer throws a hard shadow across the jaw
for n_ in bpy.data.materials["Teeth"].node_tree.nodes:
    if n_.type == 'GROUP':
        for i_ in n_.inputs:
            if i_.type == 'RGBA' and 'hadow' in i_.name: i_.default_value = (.93, .88, .87, 1)
for n_ in ("Char_Hair_Sides", "Char_Hair_Bangs", "Char_Hair_Back", "Char_Hair_InnerVolume", "Char_Mouth_Line_Lower", "Char_Mouth_Line"): O[n_].visible_shadow = False
for n_ in bpy.data.materials["Skin_Face"].node_tree.nodes:
    if n_.type == 'GROUP':
        for i_ in n_.inputs:
            if 'osition' in i_.name or i_.name in ('Pos', 'Threshold', 'Shadow Position'): i_.default_value = .10        # the face stays clean down to the jaw line, as drawn
# ------------------------------------------------------------------ bone groups, cameras, frame rate
arm = RIG.data; BC = {c.name: c for c in arm.collections_all}
sc = bpy.context.scene; sc.render.fps = 24; sc.frame_start, sc.frame_end = 1, 23; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; RIG["Physics"] = 0.0
st = bpy.data.collections["Studio"]
def cam(name, ang, zc, h, lens=85, elev=2.):
    c = bpy.data.cameras.get(name) or bpy.data.cameras.new(name); c.lens = lens; o = O.get(name) or O.new(name, c)
    if not o.users_collection: st.objects.link(o)
    d = h*lens/(36*9/16); a, e = math.radians(ang), math.radians(elev); t = Vector((0, 0, zc*SC)); d *= SC; o.location = t + Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e)))*d; o.rotation_euler = (t - o.location).to_track_quat('-Z', 'Y').to_euler(); return o
sc.camera = cam("CAM_FullBody", 0, .815, 1.80); cam("CAM_WaistUp", 0, 1.27, .98); cam("CAM_CloseUp", 0, 1.43, .56, 100); cam("CAM_ThreeQuarter", 35, .815, 1.80)
RIG.update_tag()
for o in O:                                                       # the simulated cloth belongs to the showcase; library clips carry their own hair and skirt motion
    for m in o.modifiers:
        if m.type == 'CLOTH':
            pc = m.point_cache
            if pc.is_baked:
                with bpy.context.temp_override(scene=sc, active_object=o, object=o, point_cache=pc): bpy.ops.ptcache.free_bake()
            m.show_viewport = m.show_render = False
RIG.animation_data.action = None
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT), compress=True); print("! saved", os.path.abspath(OUT), {o.name: len(o.data.shape_keys.key_blocks) for o in O if o.type == 'MESH' and o.data.shape_keys})
