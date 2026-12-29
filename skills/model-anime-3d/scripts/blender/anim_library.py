"""Animation library: pick, combine, retime and export animations.
In Blender: 3D View > N panel > "Character".      In Python:  import anim_library as A; A.combine(body="E09", face="E02", eyes="Natural_Blink", frames=48)
Command line:
  blender -b Animation_Master.blend --python anim_library.py -- --body E09 --face E02 --eyes Natural_Blink --say "hello, how are you" --frames 72 --hold --out new_scene.blend [--mp4 new.mp4]
Layers use separate channels: BODY (bones), HAND (fingers of one hand), FACE (expression), EYES (blink, gaze), VISEME (speech mouth shapes)."""
import bpy, json, os, sys
RIG = "Char_Armature"; KEEP = ("Physics", "Leg_IK", "Arm_IK", "Speech_Active"); TAG = "LIB_"
VIS = {"S01": "Vis_Rest", "S02": "Vis_AH", "S03": "Vis_EE", "S04": "Vis_OH", "S05": "Vis_OO", "S06": "Vis_MBP", "S07": "Vis_FV", "S08": "Vis_L", "S09": "Vis_SZ", "S10": "Vis_SHCH"}
rig = lambda: bpy.data.objects[RIG]
def find(layer, key):
    """'E08', 'E08_Signature_Wink' or the complete action name"""
    if not key or key == "NONE": return None
    A = bpy.data.actions; p = layer + "_"; k = key if key.startswith(p) else p + key
    if k in A: return A[k]
    m = [a for a in A if a.name.startswith(k + "_")] or [a for a in A if a.name.startswith(p) and key.lower() in a.name.lower()]
    if not m: raise ValueError(f"No {layer} action called {key}")
    return m[0]
def names(layer): return sorted(a.name for a in bpy.data.actions if a.name.startswith(layer + "_") and a.name != "VISEME_Speech")
def reset():
    """back to a clean neutral character: no action, no strips of this tool, every control at zero"""
    ob = rig(); ad = ob.animation_data or ob.animation_data_create(); ad.action = None
    for t in [t for t in ad.nla_tracks if t.name.startswith(TAG)]: ad.nla_tracks.remove(t)
    for b in ob.pose.bones: b.rotation_mode = 'QUATERNION'; b.location = (0, 0, 0); b.rotation_quaternion = (1, 0, 0, 0); b.scale = (1, 1, 1)
    for k in list(ob.keys()):
        if isinstance(ob[k], float) and k not in KEEP: ob[k] = 0.0
    for s in "LR": ob.pose.bones["shin." + s].rotation_quaternion = (.99144, -.13053, 0, 0)      # knees forward
    ob["Leg_IK"] = 1.0; ob["Arm_IK"] = 0.0; ob["Physics"] = 0.0; ob.update_tag()
def _range(n): sc = bpy.context.scene; sc.render.fps = 24; sc.render.fps_base = 1; sc.frame_start, sc.frame_end = 1, max(2, int(n)); sc.frame_set(1)
def play(key):
    """one finished 23 frame demonstration as the active, directly editable action"""
    reset(); a = find("FULL", key); ad = rig().animation_data; ad.action = a; ad.action_slot = a.slots[0]; _range(23); return a
def _strip(track, act, start, end, a0=1, a1=23, fade=0):
    s = track.strips.new(act.name, int(start), act); s.action_slot = act.slots[0]; s.use_sync_length = False; s.action_frame_start, s.action_frame_end = a0, a1; s.repeat = 1; s.scale = max(.01, (end - start)/(a1 - a0)); s.frame_start_ui = start; s.extrapolation = 'HOLD'; s.blend_type = 'REPLACE'
    if fade: s.use_auto_blend = False; s.blend_in = s.blend_out = min(fade, (end - start)/3)
    return s
def _track(name): t = rig().animation_data.nla_tracks.new(); t.name = TAG + name; return t
def combine(body=None, face=None, eyes=None, viseme=None, hand_l=None, hand_r=None, speech=None, frames=23, hold=False):
    """mix independent layers. frames = new length. hold=True keeps the gesture's strongest pose in the middle instead of slowing it down.
    speech = list of (viseme id, first frame, last frame, strength), see text_to_visemes / rhubarb_to_visemes"""
    n = max(8, int(frames)); acts = dict(BODY=find("BODY", body or names("BODY")[0]), HAND_L=find("HAND", hand_l and hand_l.replace("_Left", "") + "_Left"), HAND_R=find("HAND", hand_r and hand_r.replace("_Right", "") + "_Right"), FACE=find("FACE", face), EYES=find("EYES", eyes), VISEME=speech_action(speech, n) if speech else find("VISEME", viseme)); reset()
    for l, a in acts.items():
        if not a: continue
        t = _track(l)
        if l == "BODY" and hold and n > 26: _strip(t, a, 1, 13, 1, 13); _strip(t, a, n - 10, n, 13, 23)
        elif l == "BODY": _strip(t, a, 1, n)
        elif a.name == "VISEME_Speech": _strip(t, a, 1, n, 1, n)
        elif l == "EYES" and a.name in ("EYES_Natural_Blink", "EYES_Wink_Left", "EYES_Wink_Right"):           # a blink always keeps its natural speed; it repeats in long shots
            s = 1
            while s + 22 <= n or s == 1: _strip(t, a, s, s + 22); s += 62
        else: _strip(t, a, 1, n, fade=4)
    _range(n); return acts
def play_all():
    """all demonstrations in order on one track, with a marker for each"""
    reset(); sc = bpy.context.scene; t = _track("ALL"); f = 1; [sc.timeline_markers.remove(m) for m in list(sc.timeline_markers)]
    for n in names("FULL"): _strip(t, bpy.data.actions[n], f, f + 22); sc.timeline_markers.new(n[5:], frame=f); f += 23
    _range(f - 1)
# ------------------------------------------------------------ speech: Hindi, English, Hinglish
def speech_action(cues, n):
    from bpy_extras import anim_utils
    old = bpy.data.actions.get("VISEME_Speech"); 
    if old: bpy.data.actions.remove(old)
    v = {p: [0.]*(n + 2) for p in VIS.values()}
    for i, a, b, s in cues:
        for f in range(max(1, int(round(a))), min(n, int(round(b))) + 1): v[VIS[i[:3]]][f] = max(v[VIS[i[:3]]][f], s)
    act = bpy.data.actions.new("VISEME_Speech"); act.use_fake_user = True; slot = act.slots.new('OBJECT', RIG); cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)
    for p, x in v.items():
        y = [.0] + [.22*x[f-1] + .56*x[f] + .22*x[f+1] for f in range(1, n + 1)]; y[1] = y[n] = 0; fc = cb.fcurves.new(f'["{p}"]')                 # soft hand-over between sounds
        for f in range(1, n + 1):
            if f in (1, n) or abs(y[f] - y[f-1]) > 1e-4 or abs(y[min(n, f+1)] - y[f]) > 1e-4: k = fc.keyframe_points.insert(f, y[f]); k.interpolation = 'BEZIER'; k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
    return act
L2 = {"sh": "S10", "ch": "S10", "zh": "S10", "ph": "S07", "th": "S08", "aa": "S02", "ee": "S03", "ii": "S03", "ea": "S03", "ai": "S03", "ay": "S03", "oo": "S05", "uu": "S05", "ou": "S04", "au": "S04", "ow": "S04", "kh": None, "gh": None, "dh": "S08", "bh": "S06"}
L1 = {**dict.fromkeys("a", "S02"), **dict.fromkeys("eiy", "S03"), "o": "S04", "u": "S05", "w": "S05", "q": "S05", **dict.fromkeys("mbp", "S06"), **dict.fromkeys("fv", "S07"), **dict.fromkeys("lnrtd", "S08"), **dict.fromkeys("szcx", "S09"), "j": "S10"}
DEV = {**dict.fromkeys("अआाऑॉ", "S02"), **dict.fromkeys("इईिीएऐेैय", "S03"), **dict.fromkeys("ओऔोौ", "S04"), **dict.fromkeys("उऊुूव", "S05"), **dict.fromkeys("मपबफभ", "S06"), **dict.fromkeys("लळनणरतथदधटठडढ", "S08"), **dict.fromkeys("सज़", "S09"), **dict.fromkeys("शषचछजझ", "S10")}
def text_to_visemes(text, start=2, end=22):
    """rough mouth timing from written text (Latin or Devanagari letters). For exact timing use rhubarb_to_visemes."""
    out, t, i = [], text.lower(), 0; cons = set("कखगघङचछजझञटठडढणतथदधनपफबभमयरलळवशषसह")
    while i < len(t):
        c = t[i]; step = 1
        if t[i:i+2] in L2: v = L2[t[i:i+2]]; step = 2
        elif c in " ,.!?;:-\n।": v = "S01"
        else: v = L1.get(c) or DEV.get(c)
        if v and not (out and out[-1][0] == v): out.append((v, 1.5 if v in ("S02", "S03", "S04", "S05") else 1.))
        elif v: out[-1] = (v, out[-1][1] + .5)
        if c in cons and not (i + 1 < len(t) and (t[i+1] in "ािीुूेैोौ्ॉ")): out.append(("S02", .8))                    # the inherent "a"
        i += step
    w = sum(x[1] for x in out) or 1; f = start; cues = []
    for v, k in out: d = k/w*(end - start + 1); cues.append((v, f, f + d - .01, .55 if v in ("S08", "S09") else .8 if v != "S06" else 1.)); f += d
    return cues
def rhubarb_to_visemes(path, fps=24, offset=1):
    """timed mouth cues from a Rhubarb Lip Sync JSON file, made from a voice recording"""
    m = dict(A="S06", B="S09", C="S03", D="S02", E="S04", F="S05", G="S07", H="S08", X="S01"); return [(m[c["value"]], c["start"]*fps + offset, c["end"]*fps + offset, .85) for c in json.load(open(path))["mouthCues"]]
def export_scene(path): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), copy=True, compress=True)
# ------------------------------------------------------------ panel
CACHE = {}
def items(layer, cut=0):
    def f(self, ctx): CACHE[layer] = [("NONE", "None", "Leave this layer empty")]*(layer not in ("FULL", "BODY")) + [(n, n[len(layer)+1:].replace("_", " "), n) for n in names(layer) if not cut or n.endswith("_Left")]; return CACHE[layer] or [("NONE", "None", "")]
    return f
def hands(self, ctx): CACHE["H"] = [("NONE", "From the body action", "")] + [(n[5:-5], n[5:-5], n) for n in names("HAND") if n.endswith("_Left")]; return CACHE["H"]
class CharLibSettings(bpy.types.PropertyGroup):
    full: bpy.props.EnumProperty(name="Animation", items=items("FULL")); body: bpy.props.EnumProperty(name="Body", items=items("BODY")); face: bpy.props.EnumProperty(name="Face", items=items("FACE")); eyes: bpy.props.EnumProperty(name="Eyes", items=items("EYES")); vis: bpy.props.EnumProperty(name="Mouth shape", items=items("VISEME"))
    hl: bpy.props.EnumProperty(name="Left hand", items=hands); hr: bpy.props.EnumProperty(name="Right hand", items=hands); say: bpy.props.StringProperty(name="Say", description="Hindi, English or Hinglish text; makes simple mouth movement"); frames: bpy.props.IntProperty(name="Frames", default=23, min=8, max=2000); hold: bpy.props.BoolProperty(name="Hold the gesture in long shots", default=True)
    path: bpy.props.StringProperty(name="Save as", subtype='FILE_PATH', default="//new_scene.blend")
class CHARLIB_OT_do(bpy.types.Operator):
    bl_idname = "charlib.do"; bl_label = "Character"; bl_options = {'REGISTER', 'UNDO'}; what: bpy.props.StringProperty()
    def execute(self, ctx):
        s = ctx.scene.charlib; none = lambda v: None if v == "NONE" else v
        if self.what == "play": play(s.full)
        elif self.what == "all": play_all()
        elif self.what == "reset": reset(); ctx.scene.frame_set(1)
        elif self.what == "save": export_scene(bpy.path.abspath(s.path)); self.report({'INFO'}, "Saved a copy")
        else: combine(none(s.body), none(s.face), none(s.eyes), none(s.vis), none(s.hl), none(s.hr), text_to_visemes(s.say, 3, s.frames - 3) if s.say.strip() else None, s.frames, s.hold)
        return {'FINISHED'}
class CHARLIB_PT_panel(bpy.types.Panel):
    bl_label = "Animations"; bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = "Character"
    def draw(self, ctx):
        s = ctx.scene.charlib; l = self.layout; b = l.box(); b.label(text="Ready-made (23 frames)"); b.prop(s, "full", text=""); b.operator("charlib.do", text="Use this animation", icon='PLAY').what = "play"; b.operator("charlib.do", text="Put all in a row", icon='SEQUENCE').what = "all"
        b = l.box(); b.label(text="Mix your own")
        for p in ("body", "face", "eyes", "vis", "hl", "hr", "say", "frames", "hold"): b.prop(s, p)
        b.operator("charlib.do", text="Combine", icon='NLA').what = "combine"; b = l.box(); b.operator("charlib.do", text="Reset to neutral", icon='LOOP_BACK').what = "reset"; b.prop(s, "path", text=""); b.operator("charlib.do", text="Save as new scene", icon='FILE_TICK').what = "save"
def register():
    for c in (CharLibSettings, CHARLIB_OT_do, CHARLIB_PT_panel):
        old = getattr(bpy.types, c.__name__, None)
        if old:
            try: bpy.utils.unregister_class(old)
            except RuntimeError: pass
        bpy.utils.register_class(c)
    bpy.types.Scene.charlib = bpy.props.PointerProperty(type=CharLibSettings)
def main(argv):
    import argparse; p = argparse.ArgumentParser(prog="anim_library"); [p.add_argument("--" + n) for n in ("full", "body", "face", "eyes", "viseme", "hand_l", "hand_r", "say", "cues", "out", "mp4")]; p.add_argument("--frames", type=int, default=23); p.add_argument("--hold", action="store_true"); p.add_argument("--list", action="store_true"); a = p.parse_args(argv)
    if a.list: print("\n".join(n for l in ("FULL", "BODY", "FACE", "EYES", "VISEME", "HAND") for n in names(l))); return
    if a.full: play(a.full)
    else: combine(a.body, a.face, a.eyes, a.viseme, a.hand_l, a.hand_r, rhubarb_to_visemes(a.cues) if a.cues else text_to_visemes(a.say, 3, a.frames - 3) if a.say else None, a.frames, a.hold)
    if a.out: export_scene(a.out); print("Saved", a.out)
    if a.mp4: r = bpy.context.scene.render; r.image_settings.media_type = 'VIDEO'; r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'; r.ffmpeg.constant_rate_factor = 'HIGH'; r.filepath = os.path.abspath(a.mp4); bpy.ops.render.render(animation=True); print("Rendered", a.mp4)
if __name__ == "__main__":
    register()
    if bpy.app.background and "--" in sys.argv: main(sys.argv[sys.argv.index("--")+1:])
