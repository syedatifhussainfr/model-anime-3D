"""A talking scene: the character says its lines and behaves like a person while doing so.   blender -b library/Animation_Master.blend --python talk.py -- ID
Input  <project>/talks/ID.json (references/talking.md), output <project>/library/talks/ID.blend with one long action FULL_ID_<name>.
Words decide the timing: stressed words get the nod, the brow and the stroke of the hand, commas get a breath, full stops a blink, questions a tilted head.
Between the lines the character breathes, shifts its weight, looks away and back.  Every curve starts and ends with zero speed, so nothing snaps."""
import bpy, json, math, os, random, re, sys, wave
import numpy as np
from mathutils import Quaternion, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import motion as M, anim_library as L, softbody
ST = M.ST; FPS = 24; X, Y, Z = M.X, M.Y, M.Z; rad = math.radians
VOW = "aeiouyäöüáéíóúàèìòùâêîôû\u0905\u0906\u0907\u0908\u0909\u090a\u090f\u0910\u0913\u0914\u093e\u093f\u0940\u0941\u0942\u0947\u0948\u094b\u094c"
SMALL = set("a an the and or but of to in on at is am are was were be been it its i me my you your he she we they them this that with for from as so if do does did have has had will would can could just not no hai hain ho hoon ka ki ke ko se me mein aur to ye yeh wo woh kya".split())
NO, YES = {"no", "not", "never", "don't", "can't", "won't", "nothing", "nahi", "nahin", "mat"}, {"yes", "yeah", "sure", "okay", "ok", "right", "exactly", "haan", "han", "ji", "bilkul"}
def fail(t): raise SystemExit("! ERROR talk: " + t)
def ease(u): u = np.clip(u, 0, 1); return u*u*u*(u*(6*u - 15) + 10)                    # starts and ends without speed and without a jerk
def pulse(t, at, rise, fall, hold=0.): return ease((t - at + rise)/rise)*ease((at + hold + fall - t)/fall)
def glide(t, keys):
    """[(frame, value, frames the move takes)]: rests between the moves"""
    v = np.full(len(t), float(keys[0][1])); last = keys[0][1]
    for f, x, d in keys[1:]: v += (x - last)*ease((t - f)/max(d, 1)); last = x
    return v
# ------------------------------------------------------------ the words
def read(q, f0):
    """one line -> words with first and last frame, stress and punctuation"""
    raw = re.findall(r"\S+", q["text"]); W = []
    for n, w in enumerate(raw):
        c = re.sub(r"[^\w'\u0900-\u097f]", "", w.lower().replace("’", "'"))
        if not c: continue
        syl = max(1, len(re.findall(f"[{VOW}]+", c)) - (1 if c.endswith("e") and len(c) > 3 else 0)); W.append(dict(word=c, syl=syl, strong="*" in w, stop=next((p for p in (",", ";", ":", "...", "…", ".", "!", "?", "।") if w.rstrip('*"\')').endswith(p)), "")))
    if not W: fail(f"a line without words: {q}")
    if not any(w["strong"] for w in W):                               # nothing marked with *stars*: long words carry the sentence, the last one most of all
        c = [w for w in W if w["word"] not in SMALL] or W[-1:]; k = c[::2] if len(c) > 4 else c
        for w in k + c[-1:]: w["strong"] = True
    cost = [w["syl"]*(1.15 if w["strong"] else .9) + .35 for w in W]; rest = [0 if n == len(W) - 1 else 1.1 if w["stop"] in (",", ";", ":") else 2. if w["stop"] else 0 for n, w in enumerate(W)]
    sec = q.get("seconds") or sum(cost + rest)/5.2/q.get("speed", 1.); k = sec*FPS/sum(cost + rest); f = f0
    for w, c, r in zip(W, cost, rest): w["a"], w["b"] = f, f + c*k; f += (c + r)*k
    return W, f0 + sec*FPS
def mood(q, W):
    s = {w["word"] for w in W}; t = q["text"]
    if q.get("face"): return q["face"]
    if "?" in t: return "E05"
    if s & {"sorry", "sad", "lost", "miss", "alone"}: return "E11"
    if s & {"worry", "scared", "afraid", "hurts", "careful", "problem"}: return "E10"
    if s & {"think", "maybe", "perhaps", "hmm", "wonder"}: return "E06"
    if "!" in t: return "E03"
    return "E02"
def gesture(q, W, used):
    if "gesture" in q: return q["gesture"] or None
    best = {"E05": ["E05", "E09"], "E06": ["E06"], "E10": ["E09", "E10"], "E11": ["E11", "E09"], "E03": ["E03", "S02", "S04"], "E02": ["S03", "S02", "S08", "E02"]}.get(mood(q, W), ["S02", "S03"]); free = [g for g in best if g not in used[-2:]]; return free[0] if free and len(W) > 2 else None
# ------------------------------------------------------------ the body
class Clip:
    """a finished body action of the library, read at any moment"""
    def __init__(s, rig, i):
        n = "BODY_" + M.full(i)
        if n not in bpy.data.actions: fail(f"the animation {i} is not in the library yet: run.py library")
        s.b, s.l = {}, {}
        for fc in bpy.data.actions[n].layers[0].strips[0].channelbags[0].fcurves:
            m = re.fullmatch(r'pose\.bones\["(.+)"\]\.(rotation_quaternion|location)', fc.data_path)
            if m and not m.group(1).startswith(("hair_", "bang_", "skirt_")): (s.b if m.group(2)[0] == "r" else s.l).setdefault(m.group(1), {})[fc.array_index] = fc
    def at(s, u): return {b: Quaternion([c[k].evaluate(u) for k in range(4)]).normalized() for b, c in s.b.items()}, {b: Vector([c[k].evaluate(u) for k in range(3)]) for b, c in s.l.items()}
ARM = lambda b: b.split("_")[0].split(".")[0] in ("upper", "forearm", "hand", "shoulder", "thumb", "index", "middle", "ring", "pinky") and b != "upper_chest"
def scene(d, rig, size=1., without=()):
    """the whole performance as numbers per frame"""
    R = random.Random(d.get("seed", d["id"])); f = d.get("start", .8)*FPS; LN = []
    for n, q in enumerate(d["lines"]):
        if q.get("audio"):
            p = os.path.join(ST.PROJECT, q["audio"])
            if not os.path.exists(p): fail(f"sound file not found: {q['audio']}")
            with wave.open(p) as w_: q = {**q, "seconds": q.get("seconds") or w_.getnframes()/w_.getframerate()}
        a = q["at"]*FPS + 1 if "at" in q else f
        if LN and a < LN[-1]["b"]: fail(f"line {n + 1} starts at {a/FPS:.1f} s, before line {n} has ended ({LN[-1]['b']/FPS:.1f} s)")
        W, b = read(q, a); LN.append(dict(q=q, W=W, a=a, b=b)); f = b + q.get("pause", .7)*FPS
    N = int(round(max(d.get("seconds", 0)*FPS, LN[-1]["b"] + d.get("end", 1.2)*FPS))); t = np.arange(1, N + 1, dtype=float); O = np.zeros(N); talk = np.max([pulse(t, q["a"], 5, 6, q["b"] - q["a"]) for q in LN], 0); r = lambda a, b: R.uniform(a, b)
    walk = d.get("move"); V = {k: O.copy() for k in ("breath", "sway", "turn", "nod", "yaw", "roll", "lean", "gx", "gy", "blink", "shrug")}; F = {}
    # breathing: in before a line, slowly out while speaking, calm waves while listening
    keys = [(1, .3, 1)]; g = 1.
    for q in LN + [dict(a=N + 60, b=N + 60)]:
        while g + 84 < q["a"] - 14: keys += [(g, 1., 34), (g + 36, .15, 44)]; g += r(82, 98)
        keys += [(q["a"] - 13, 1.25, 12), (q["a"] + 2, 0., max(12, q["b"] - q["a"]))]; g = q["b"] + 4
    V["breath"] = glide(t, sorted(keys))
    # weight from leg to leg, the head never quite still
    k = [(1, 0, 1)]; g = r(20, 45); side = R.choice((-1, 1))
    while g < N - 40: k.append((g, side*r(.45, 1.), r(26, 38))); side *= -1; g += r(62, 130)
    V["sway"] = glide(t, k + [(N - 26, 0, 24)]) if not walk else O.copy()
    for n, (a, w) in {"yaw": (2.6, 22), "roll": (1.7, 24), "nod": (1.2, 24), "turn": (1.8, 34)}.items():
        k = [(1, 0, 1)]; g = r(8, 30)
        while g < N - 40: k.append((g, r(-a, a), r(w*.8, w*1.3))); g += r(w*1.5, w*2.8)
        V[n] += glide(t, k + [(N - 24, 0, 22)])
    brow = [O.copy(), O.copy()]; ends = []; cues = []; G = []; used = []; X_ = {}
    for q in LN:
        W = q["W"]; beats = [w for w in W if w["strong"]]; last = -99
        for w in beats:
            m = w["a"] + .35*(w["b"] - w["a"])
            if m - last < 9: continue                                                         # two strokes this close would look like a tremble
            s = r(.7, 1.15); last = m; V["nod"] += s*(3.6*pulse(t, m, 5, 9) - 1.3*pulse(t, m - 7, 5, 5)); V["lean"] += s*1.1*pulse(t, m, 6, 11); w["beat"] = m
            if R.random() < .5: [np.copyto(b_, np.maximum(b_, .42*s*pulse(t, m, 4, 8, 3))) for b_ in brow]
        for w in W:
            if w["word"] in NO: V["yaw"] += 4.2*np.sin((t - w["a"])*2*math.pi/11)*pulse(t, w["a"], 4, 6, 14)
            if w["word"] in YES: V["nod"] += 3.4*np.sin((t - w["a"])*2*math.pi/12)*pulse(t, w["a"], 4, 6, 15)
            if w["stop"]: ends.append((w["b"], w["stop"]))
        if "?" in q["q"]["text"]: s = R.choice((-1, 1)); e = W[-1]["a"]; V["roll"] += s*4.5*pulse(t, e + 4, 12, 20, 14); V["nod"] -= 2.2*pulse(t, e + 4, 12, 18, 10); [np.copyto(b_, np.maximum(b_, .55*pulse(t, e, 8, 14, 14))) for b_ in brow]
        for w in W: cues += L.text_to_visemes(w["word"], w["a"], max(w["a"] + 1.6, w["b"] - 1))
        i = mood(q["q"], W); p = pulse(t, q["a"] - 2, 9, 16, q["b"] - q["a"] + 5)
        if i not in M.CLIPS or M.CLIPS[i]["kind"] != "expression": fail(f"face '{i}' is not one of the expressions E01 to E12")
        for c, v in M.CLIPS[i].get("face", {}).items():
            if c not in ("Gaze_X", "Gaze_Y"): X_[c] = X_.get(c, 0) + v*.8*p
        i = gesture(q["q"], W, used); at = next((w["beat"] for w in beats if "beat" in w and w["beat"] > q["a"] + 4), q["a"] + 8)
        if i and i not in M.CLIPS: fail(f"gesture '{i}' is unknown. There are: {', '.join(M.CLIPS)}")
        used.append(i)
        if i and LN.index(q) not in without: G.append(dict(i=i, at=max(at, 14), end=max(at + 8, q["b"] - r(4, 10)), beats=[w["beat"] for w in beats if w.get("beat", 0) > at + 9], amp=r(.88, 1.), line=LN.index(q)))
    for n, g_ in enumerate(G):                                          # a hand comes down before it goes up again
        nx = G[n + 1]["at"] - 15 if n + 1 < len(G) else N - 3; g_["end"] = min(g_["end"], nx - 15)
        if g_["end"] < g_["at"] + 2: g_["skip"] = True
    G = [g_ for g_ in G if not g_.get("skip")]
    # eyes: on the listener, away for a thought, always back; the head follows a moment later
    k = [(1, 0, 0, 1)]; g = r(26, 60)
    while g < N - 45:
        gx, gy = R.choice((-1, 1))*r(.25, .6), r(-.35, .3); h = r(12, 26); k += [(g, gx, gy, 3), (g + h, 0, 0, 3)]; g += h + r(38, 95)
    V["gx"] = glide(t, [(a, x, w) for a, x, _, w in k]); V["gy"] = glide(t, [(a, y, w) for a, _, y, w in k]); V["yaw"] += 5*glide(t, [(a + 3, x, 12) for a, x, _, _ in k]); V["nod"] -= 2.5*glide(t, [(a + 3, y, 12) for a, _, y, _ in k])
    # blinks: after a sentence, with a large look, and never longer than five seconds without one
    B = [e + 2 for e, s in ends if s not in (",", ";", ":")] + [a for a, x, _, _ in k if x]; B = sorted(b for b in B if 4 < b < N - 7); done = []; g = -9
    for b in B + [N + 200]:
        while b - g > 118: g += r(58, 104); done.append(g) if g < N - 7 else None
        if b - g > 22 and b < N - 7: done.append(b); g = b
    for b in done: V["blink"] = np.maximum(V["blink"], pulse(t, b, 3, 4, 1))
    # ---- bones
    rest = Clip(rig, "E01"); base = Clip(rig, walk) if walk else rest; CL = {g_["i"]: Clip(rig, g_["i"]) for g_ in G}; Q, LOC = [], []; r0 = rest.at(1.); S = size
    for n in range(N):
        T = n + 1.; q, l = base.at(1 + n % 22) if walk else r0; q, l = dict(q), dict(l)
        for g_ in G:
            up = ease((T - g_["at"] + 14)/14); dn = ease((g_["end"] + 14 - T)/14)
            if up <= 0 or dn <= 0: continue
            hold = sum(1.6*pulse(np.array([T]), b, 5, 7)[0] for b in g_["beats"]); u = 1 + (12 - hold)*up if T < g_["end"] else 23 - 10*dn; p, pl = CL[g_["i"]].at(u); a = g_["amp"]*S; w = min(up, dn)
            for b in p:
                if walk and not ARM(b): continue                       # the step stays as it is, only arms and hands talk
                z = q.get(b, Quaternion()); c = p[b] if p[b].dot(z) >= 0 else -p[b]; q[b] = z.slerp(c, w*a if walk else a)
            if not walk:
                for b in pl: l[b] = l.get(b, Vector()).lerp(pl[b], a)
        v = {k_: float(x[n])*S for k_, x in V.items()}; w = v["sway"]; br = v["breath"]
        add = {"hips": [(Y, 1.3*w), (Z, .8*w)], "spine": [(Y, -1.7*w), (X, .4*v["lean"])], "chest": [(X, -1.3*br + .6*v["lean"]), (Z, .5*v["turn"]), (Y, -.5*w)], "upper_chest": [(X, -.6*br), (Z, .5*v["turn"])],
               "neck": [(X, .9*br + .4*v["nod"]), (Z, .4*v["yaw"]), (Y, .4*v["roll"] + .4*w)], "head": [(X, .9*br + .6*v["nod"]), (Z, .6*v["yaw"]), (Y, .6*v["roll"] + .5*w)], "shoulder.L": [(Y, -.9*br)], "shoulder.R": [(Y, .9*br)]}
        for b, L_ in add.items():
            o = Quaternion()
            for ax, deg in L_: o = o @ Quaternion(ax, rad(deg))
            B_ = rig.q[b]; q[b] = q.get(b, Quaternion()) @ (B_.inverted() @ o @ B_)
        l["hips"] = l.get("hips", Vector()) + rig.q["hips"].inverted() @ Vector((8*M.UN*w, 0, (-.9*abs(w) + .5*br)*M.UN))*M.SC; Q.append(q); LOC.append(l)
    # ---- face
    face = {c: v for c, v in X_.items()}
    for s, b_ in zip("LR", brow): c = "Brow_Raise_" + s; down = np.maximum(X_.get("Brow_Down_" + s, O), X_.get("Brow_InnerUp_" + s, O)); face[c] = np.maximum(face.get(c, O), b_*(1 - .8*np.clip(down, 0, 1))*(1. if s == "L" else .85))
    face["Blink_L"] = face["Blink_R"] = V["blink"]; face["Gaze_X"], face["Gaze_Y"] = V["gx"], V["gy"]; vis = {p: np.zeros(N + 2) for p in L.VIS.values()}
    for i, a, b, s in cues:
        x = vis[L.VIS[i]]
        for f_ in range(max(1, int(round(a))), min(N, max(int(round(b)), int(round(a)))) + 1): x[f_] = max(x[f_], s*.85)
    for p, x in vis.items(): y = np.zeros(N); y[:] = .22*x[:-2] + .56*x[1:-1] + .22*x[2:]; y[0] = y[-1] = 0; face[p] = y*np.clip(talk*1.6, 0, 1)
    tot = np.sum([face[p] for p in vis], 0)
    for p in vis: face[p] = face[p]/np.maximum(tot, 1)                                                                                                             # never two full mouth shapes on top of each other
    return dict(N=N, Q=Q, LOC=LOC, face={c: np.clip(v, -1, 1) for c, v in face.items()}, lines=LN, gestures=G, blinks=done, steps=bool(walk), talk=talk)
def write(d, rig, P):
    ob, N = rig.ob, P["N"]; fr = list(range(1, N + 1)); C = {}; bones = set().union(*P["Q"])
    for b in sorted(bones):
        last, S = None, []
        for q in P["Q"]:
            v = q.get(b, Quaternion()).copy()
            if last and last.dot(v) < 0: v.negate()
            last = v; S.append(v)
        for k in range(4): C[(f'pose.bones["{b}"].rotation_quaternion', k, b)] = [(f, v[k]) for f, v in zip(fr, S)]
    for b in sorted(set().union(*P["LOC"])):
        for k in range(3): C[(f'pose.bones["{b}"].location', k, b)] = [(f, l.get(b, Vector())[k]) for f, l in zip(fr, P["LOC"])]
    for p, v in {"Leg_IK": 1., "Physics": 0.}.items(): C[(f'["{p}"]', 0, "IK")] = [(1, v), (N, v)]
    for p in M.all_props(rig):
        v = P["face"].get(p); C[(f'["{p}"]', 0, M.layer(p))] = [(1, 0.), (N, 0.)] if v is None else [(f, float(x)) for f, x in zip(fr, v)]
    name = f"FULL_{d['id']}_{d.get('name', 'Talk')}"
    for _ in range(2):                                                  # first the body, then hair and skirt that follow it
        a = M.write_action(name, ob, C, interp='LINEAR'); a.frame_end = N; a["steps"] = P["steps"]; sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, N
        if _ == 0: C.update(M.swing(rig, name, False, fr))
    M.use(name); return name
def sound(P):
    A = [q for q in P["lines"] if q["q"].get("audio")]
    if not A: return
    sc = bpy.context.scene; ed = sc.sequence_editor or sc.sequence_editor_create()
    for s in list(ed.strips): ed.strips.remove(s)
    for n, q in enumerate(A): s = ed.strips.new_sound(f"Line_{n + 1}", os.path.join(ST.PROJECT, q["q"]["audio"]), 1 + n % 2, int(round(q["a"]))); s.sound.pack()
def behaves(P):
    """does it look alive?  what the clipping check cannot see"""
    N, F = P["N"], P["face"]; bad = []; vis = np.sum([F[p] for p in L.VIS.values() if p != "Vis_Rest"], 0); quiet = P["talk"] < .01
    if quiet.any() and vis[quiet].max() > .05: bad.append("the mouth moves although nothing is said")
    for n, q in enumerate(P["lines"]):
        x = vis[int(q["a"]):int(q["b"])]
        if len(x) > 6 and (x > .2).mean() < .35: bad.append(f"line {n + 1}: the mouth hardly moves")
    g = np.diff([0] + P["blinks"] + [N]).max()
    if g > 150: bad.append(f"{g/FPS:.1f} seconds without a blink")
    H = np.array([(q["head"].rotation_difference(P["Q"][max(0, n - 1)]["head"])).angle for n, q in enumerate(P["Q"])]); H = np.degrees(np.minimum(H, 2*np.pi - H)) + np.array([0] + [(a["hips"] - b["hips"]).length*1000 for a, b in zip(P["LOC"][1:], P["LOC"])]); still = best = 0
    for m in H[1:]: still = still + 1 if m < .002 else 0; best = max(best, still)
    if best > 30: bad.append(f"the character freezes for {best} frames")
    return bad
def main(i):
    p = os.path.join(ST.PROJECT, "talks", i + ".json")
    if not os.path.exists(p): fail(f"{p} does not exist. Format: references/talking.md")
    try: d = {"id": i, **ST.load(p)}
    except json.JSONDecodeError as e: fail(f"talks/{i}.json is not valid JSON: {e}")
    if d["id"] != i or not i.isalnum(): fail("the id must be letters and digits and equal the file name")
    if i in M.CLIPS: fail(f"{i} is already the name of an animation")
    if not d.get("lines"): fail("'lines' is missing")
    if not d.get("name", "Talk").replace("_", "").isalnum(): fail("name: letters, digits and _ only")
    if d.get("move") and (d["move"] not in M.CLIPS or not M.CLIPS[d["move"]].get("loop", True)): fail(f"move '{d['move']}' must be a looping animation of the library")
    f = os.path.join(ST.LIB, "talks", i + "_room.json"); room = ST.load(f) if os.path.exists(f) else {}; rig = M.Rig(); P = scene(d, rig, room.get("size", 1.), room.get("without", ())); name = write(d, rig, P); sound(P); bpy.context.scene.camera = bpy.data.objects["CAM_WaistUp" if not d.get("move") else "CAM_FullBody"]
    os.makedirs(os.path.join(ST.LIB, "talks"), exist_ok=True); out = os.path.join(ST.LIB, "talks", i + ".blend"); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    json.dump(dict(frames=P["N"], problems=behaves(P), gestures=[dict(line=g["line"], id=g["i"], a=int(g["at"] - 15), b=int(g["end"] + 15)) for g in P["gestures"]], lines=[dict(text=q["q"]["text"], start=round((q["a"] - 1)/FPS, 2), end=round((q["b"] - 1)/FPS, 2)) for q in P["lines"]]), open(os.path.join(ST.LIB, "talks", i + "_info.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False); print(f"! {name}: {P['N']} frames, {len(P['gestures'])} gestures, {len(P['blinks'])} blinks")
def pictures(i, a, b):
    """frames a to b as pictures, 1280 x 720"""
    sc = bpy.context.scene; r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent, r.use_sequencer = 1280, 720, 100, False, False; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.use_persistent_data = True; sc.eevee.taa_render_samples = 16; d = os.path.join(ST.LIB, "talks", i + "_frames")
    for f in range(a, b + 1): sc.frame_set(f); r.filepath = os.path.join(d, f"{f:05d}.png"); bpy.ops.render.render(write_still=True)
def film(i):
    """pictures and voice become one MP4"""
    d = os.path.join(ST.LIB, "talks", i + "_frames"); P = sorted(f for f in os.listdir(d) if f.endswith(".png")); sc = bpy.context.scene; r = sc.render; ed = sc.sequence_editor or sc.sequence_editor_create(); voice = any(s.type == 'SOUND' for s in ed.strips); s = ed.strips.new_image("Pictures", os.path.join(d, P[0]), 9, 1)
    for f in P[1:]: s.elements.append(f)
    s.frame_final_duration = len(P); sc.frame_start, sc.frame_end = 1, len(P); r.use_sequencer = True; r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100; sc.view_settings.view_transform = 'Standard'; r.image_settings.media_type = 'VIDEO'; r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'; r.ffmpeg.constant_rate_factor = 'HIGH'
    if voice: r.ffmpeg.audio_codec = 'AAC'; r.ffmpeg.audio_bitrate = 192
    r.filepath = os.path.join(ST.LIB, "talks", i + ".mp4"); bpy.ops.render.render(animation=True); print("! film", r.filepath)
if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:]
    if A[0] == "PICTURES": pictures(A[1], int(A[2]), int(A[3]))
    elif A[0] == "FILM": film(A[1])
    else: main(A[0])
