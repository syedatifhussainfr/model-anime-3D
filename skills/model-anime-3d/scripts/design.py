"""An own design for every character: hairstyle, face and the way it shows feelings.  Needs only Python.
A sheet or another character may INSPIRE a new one, it is never copied: `run.py design` writes a hairstyle, face proportions and expressions that no other character has,
`run.py unique` measures the distance to the skill's standard character and to every other character folder nearby."""
import json, math, os, random, shutil
SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BASE = json.load(open(os.path.join(SKILL, "settings", "base.json"), encoding="utf-8")); CLIPS = {c["id"]: c for c in json.load(open(os.path.join(SKILL, "settings", "animations.json"), encoding="utf-8"))["clips"] if c["kind"] == "expression"}
LEAST = {"hair": .30, "face": .10, "expressions": .18}                     # smallest allowed distance; two seeds of `design` usually lie at twice that or more
HAIR_KEYS = ("rows", "inner_hem", "bone_heights", "tiers", "fringe", "front_locks", "side_locks", "loose_locks", "diagonal_fullness", "traced", "curls", "from_drawing")
lerp = lambda a, b, t: a + (b - a)*t
r1 = lambda v: round(v, 1)
# ------------------------------------------------------------ make
FRINGES = ("side_swept", "curtain", "choppy", "blunt", "asymmetric", "wispy")
def fringe(R, kind):
    """locks [x at the crown, x at the forehead, x of the tip, height of the tip, half width, thickness, distance to the face]; eyes lie at heights 49 to 71 and x 14 to 40, so locks over them end above"""
    out = []; side = R.choice((-1, 1)); part = side*R.uniform(14, 28) if kind in ("side_swept", "asymmetric") else R.uniform(-5, 5); n = {"wispy": R.choice((8, 9)), "blunt": 7, "choppy": R.choice((6, 7))}.get(kind, R.choice((5, 6))); low = R.uniform(70, 76)
    for i in range(n):
        x = lerp(-41, 41, (i + .5)/n) + R.uniform(-1.5, 1.5); away = 1 if x > part else -1; d = abs(x - part)
        if kind == "side_swept": xt, z = x - side*R.uniform(13, 19), low + 16*math.exp(-(d/14)**2) + R.uniform(-1, 3)
        elif kind == "curtain": xt, z = x + away*R.uniform(11, 16), 92 - .95*d + R.uniform(-2, 2)
        elif kind == "choppy": xt, z = x + R.uniform(-8, 8), low + R.choice((-1, 5, 12)) + R.uniform(-1, 2)
        elif kind == "blunt": xt, z = x*.97 + R.uniform(-1, 1), low + 2 + R.uniform(-1, 1)
        elif kind == "asymmetric": xt, z = x - side*R.uniform(7, 12), low + 22*(.5 + side*x/92) - 3 + R.uniform(-2, 2)
        else: xt, z = x + R.uniform(-5, 5), low + 3 + R.uniform(0, 9)
        if abs(xt) < 11 and kind not in ("curtain", "blunt"): z -= R.uniform(2, 9)                   # a lock between the eyes may hang lower
        elif abs(xt) < 40: z = max(z, 71)
        w = {"wispy": 6.2, "blunt": 10.5, "choppy": 9.6}.get(kind, 11.2)*R.uniform(.9, 1.15); out.append([r1(x*.55), r1(x), r1(xt), r1(z), r1(w), r1(R.uniform(3.8, 5.2)), r1(R.uniform(7.5, 10))])
    out += [[r1(s*22), r1(s*40), r1(s*R.uniform(42, 45)), r1(R.uniform(71, 80)), 9.5, 4.6, 6.] for s in (1, -1)]      # closes the slit between fringe and temple that only the side view shows
    R.shuffle(out); return out
def hair(R, taken=()):
    """one hairstyle: volume, length, fringe, layers"""
    kind = R.choice([k for k in FRINGES if k not in taken] or FRINGES); cut = R.choice(("short", "bob", "long")); low = R.uniform(*{"short": (18, 28), "bob": (-6, 8), "long": (-24, -15)}[cut]); wide, deep = R.uniform(.92, 1.12), R.uniform(.93, 1.09); belly = R.uniform(-.13, .13); at = R.uniform(25, 80); rows = []
    for z, w, f, m, b in BASE["hair"]["rows"]:
        z2 = z if z > 100 else lerp(low, 100, (z + 14)/114); g = 1 + belly*math.exp(-((z2 - at)/28)**2); k = lerp(1, wide, min(1, max(0, (157.5 - z)/30))); q = lerp(1, deep, min(1, max(0, (157.5 - z)/30))); rows.append([r1(z2), r1(w*k*g), r1(f), m, r1(b*q*g)])
    up = low + 14; h = {"rows": rows, "inner_hem": [r1(v + max(0, up*t)) for v, t in zip(BASE["hair"]["inner_hem"], (0, 0, 0, .4, .8, 1, 1))], "bone_heights": [96, r1(lerp(96, low + 6, .33)), r1(lerp(96, low + 6, .67)), r1(low + 6)]}
    slant = R.uniform(-9, 9); nape = R.uniform(-2, 12); tip = lambda off: [[70, r1(low + 3 + off + slant)], [110, r1(low + 5 + off + slant*.5)], [180, r1(low + 3 + off + nape)], [250, r1(low + 5 + off - slant*.5)], [290, r1(low + 3 + off - slant)]]
    n = R.choice((9, 11, 13, 15)); width = 176/n; hook = R.choice((R.uniform(0, 2), R.uniform(5, 8), R.uniform(10, 15))); swing = R.uniform(2, 14); seed = R.randrange(1000); T = []
    for t in range(R.choice((2, 3))):                                                 # rings from the lowest to the top: every upper ring is shorter
        T.append({"n": n - t, "from": 62 + 3*t, "to": 298 - 3*t, "root": [104, 128, 152][t], "tip": tip([0, 24, 46][t]*R.uniform(.8, 1.1)), "width": r1(width*1.12), "thick": r1(R.uniform(4, 5.6)), "k0": round(.95 + .01*t, 3), "k1": round(.99 + .015*t, 3), "hook": r1(hook*(1 + .3*t)), "lift": r1(R.uniform(0, 3) + max(0, hook - 8)*.8), "swing": r1(swing), "jitter": r1(R.uniform(2, 6)), "point": round(R.uniform(1.6, 2.6), 2), "seed": seed + t})
    T.append({"n": 11, "from": 66, "to": 294, "root": 157, "tip": tip(8), "width": 24, "thick": 3.4, "k0": .93, "k1": .95, "hook": 0, "swing": 2, "jitter": 2, "seed": seed + 9})      # quiet inner ring: no gaps between the layers
    h["tiers"] = T[::-1]; h["fringe"] = fringe(R, kind); h["loose_locks"] = []; h["diagonal_fullness"] = [0.0, round(R.uniform(0, .05), 3)]
    most = (74 - low)/78; kl = R.uniform(.5, 1)*most; kr = min(most, max(.45*most, kl*R.uniform(.6, 1.5))) if R.random() < .5 else kl       # locks in front of the ears, left and right of different length in half of all styles; never longer than the back
    def cut_(q, sg, k):
        """a lock of the standard hair with another length: everything below the brow is stretched or shortened evenly, so the tip keeps its shape"""
        p = {a: b for a, b in q.items() if a != "mirror"}
        for e in "LR": p[e] = [[r1(x*sg*lerp(1, wide, .6)), f, r1(z if z > 74 else 74 - (74 - z)*k)] for x, f, z in q[e]]
        return p
    L = [cut_(q, sg, k) for q in BASE["hair"]["side_locks"] for sg, k in ((1, kl), (-1, kr))]; te = [R.uniform(.35, 1.) for _ in range(2)]; h["front_locks"] = [cut_(BASE["hair"]["front_locks"][0], sg, min(k*1.1, v)) for sg, k, v in ((1, kl, te[0]), (-1, kr, te[1]))] + [cut_(BASE["hair"]["front_locks"][1], sg, R.uniform(.3, .9)) for sg in (1, -1)]      # temples: without them the skull shows from the side
    h["side_locks"] = L; return h, kind
TEMPER = {                                                              # how a character shows feelings: factors for whole groups of face controls, and a habit of its own
 "sunny": ({"Smile": 1.1, "Open_Smile": 1.05, "Brow_Raise": 1.3, "Cheek": 1.4, "Blush": 1.2}, {"Cheek_Raise": .35}), "reserved": ({"Smile": .62, "Open_Smile": .6, "Brow_Raise": .6, "Brow_InnerUp": .7, "Lid_Wide": .7}, {"Lip_Press": .22, "Lid_Lower": .12}),
 "wry": ({"Smile": .6, "Open_Smile": .8, "Brow_Down": .8}, {"Corner_Up_%s": .55, "Brow_Raise_%s": .3}), "dreamy": ({"Smile": .8, "Open_Smile": .7, "Lid_Wide": .75, "Brow_InnerUp": 1.1}, {"Lid_Lower": .26, "Brow_InnerUp_%s": .25}),
 "fiery": ({"Open_Smile": 1.1, "Brow_Down": 1.2, "Frown": 1.2, "Lid_Squint": 1.2}, {"Brow_Down_%s": .3, "Teeth_Show": .2}), "earnest": ({"Smile": .75, "Brow_InnerUp": 1.2, "Brow_Raise": .8}, {"Brow_InnerUp_L": .3, "Brow_InnerUp_R": .3, "Lip_Narrow": .15}),
 "playful": ({"Smile": 1., "Brow_Raise": 1.2, "Blush": 1.4}, {"Lid_Squint_%s": .4, "Corner_Up_%s": .35}), "shy": ({"Smile": .7, "Open_Smile": .55, "Lid_Wide": .8, "Blush": 1.5}, {"Lip_Narrow": .3, "Blush": .3, "Gaze_Y": -.15})}
MOUTH = {"wide": {"Lip_Wide": .55}, "small": {"Lip_Narrow": .7}, "toothy": {"Teeth_Show": .7, "Lip_Upper_Up": .3}, "lopsided": {"Corner_Up_%s": .9}, "soft": {"Lip_Press": .25, "Cheek_Raise": .5}}
FIGHT = [("Brow_Down", "Brow_InnerUp"), ("Brow_Down", "Brow_Raise"), ("Lid_Wide", "Lid_Squint"), ("Lid_Happy", "Lid_Squint"), ("Lid_Wide", "Lid_Lower"), ("Lid_Happy", "Lid_Lower"), ("Frown", "Corner_Up"), ("Mouth_Round", "Lip_Press"), ("Mouth_Round", "Teeth_Show"), ("Open_Smile", "Lip_Press"), ("Open_Smile", "Lip_Narrow"), ("Mouth_Parted", "Lip_Press"), ("Frown", "Teeth_Show")]
def expressions(R):
    """the ready-made feelings in this character's own handwriting; the main sign of a feeling always stays readable"""
    a, b = R.sample(sorted(TEMPER), 2); mix = R.uniform(.62, .85); strong = R.choice("LR"); tilt = R.uniform(.12, .38); out = {}; smile = R.choice(sorted(MOUTH))
    for i, c in CLIPS.items():
        f = {}
        for k, v in c.get("face", {}).items():
            g = 1.
            for t, w in ((a, mix), (b, 1 - mix)): g += w*(next((x for n, x in TEMPER[t][0].items() if k.startswith(n)), 1) - 1)
            if k.startswith("Lid_Happy"): f[k] = v; continue            # a laughing eye is closed or it is not: anything between looks broken
            if k[-2:] in ("_L", "_R"): g *= 1 + (tilt if k[-1] == strong else -tilt)
            f[k] = v*g*R.uniform(.92, 1.08)
        for t, w in ((a, 1.), (b, .45)):
            for k, v in TEMPER[t][1].items():
                k = k % strong if "%s" in k else k
                if any((k.startswith(p) and any(q.startswith(o) for q in f)) or (k.startswith(o) and any(q.startswith(p) for q in f)) for p, o in FIGHT): continue      # two controls that pull against each other tear the face
                f[k] = f.get(k, 0) + v*w*(.5 if i == "E01" else 1.35)
        if any(k in f for k in ("Smile", "Open_Smile")):               # everyone smiles with another mouth
            for k, v in MOUTH[smile].items(): k = k % strong if "%s" in k else k; f[k] = f.get(k, 0) + v
        for k in c.get("face", {}): f[k] = math.copysign(max(abs(f[k]), .55*abs(c["face"][k])), c["face"][k])
        out[i] = {k: round(max(-1., min(1., v)), 2) for k, v in f.items() if abs(v) > .04}
    return out, (a, b, smile)
def face(R): return {"eye_size": [round(R.uniform(.92, 1.08), 3), round(R.uniform(.88, 1.10), 3)], "eye_move": [r1(R.uniform(-1.2, 1.4)), r1(R.uniform(-2, 1.6))], "brow_move": r1(R.uniform(-2.2, 2.6)), "mouth_half_width": r1(R.uniform(6.8, 9.2)), "mouth_height": r1(R.uniform(20.4, 22.6))}
# ------------------------------------------------------------ measure
def full(d):
    h = {**BASE["hair"], **d.get("hair", {})}; f = {**BASE["face"], **d.get("face", {})}; x = {i: dict(c.get("face", {})) for i, c in CLIPS.items()}; x.update({k: v for k, v in d.get("expressions", {}).items() if k in x}); return h, f, x
def traits(d):
    """what one sees first, as numbers of about the same weight"""
    h, f, x = full(d); T = []                                                            # tips of the fringe: (x, height)
    for q in h["front_locks"]: T += [(q["L"][-1][0]*s, q["L"][-1][2]) for s in ((1, -1) if q.get("mirror") else (1,))]
    T += [(q[2], q[3]) for q in h["fringe"]] + [((q["L"][-1][0]), q["L"][-1][1]) for q in h["traced"] if q.get("view") == "front"]
    line = [min([z + abs(a - p)*.9 for a, z in T] or [130])/22 for p in range(-42, 43, 12)]; low = min(r[0] for r in h["rows"]); at = lambda z, c: sum(sorted((abs(r[0] - z), r[c]) for r in h["rows"])[k][1] for k in (0, 1))/2
    side = [0, 0]
    for q in h["side_locks"]:
        for s in ((1, -1) if q.get("mirror") else (1,)): i = q["L"][-1][0]*s > 0; side[i] = min(side[i], q["L"][-1][2] - 40)
    tip = lambda t, a: t["tip"] if not isinstance(t["tip"], list) else min(t["tip"], key=lambda p: abs(p[0] - a))[1]; O = [t for t in h["tiers"] if t.get("k1", 1) > .96]
    back = [min([tip(t, a) for t in O] or [low])/30 for a in (110, 180, 250)] + [len(O)/2, (O[0]["n"] if O else 0)/14, (O[0].get("hook", 5) if O else 2)/10, (O[0].get("swing", 8) if O else 0)/14]
    H = line + [low/22, side[0]/30, side[1]/30] + [at(z, c)/14 for z in (110, 60) for c in (1, 4)] + back; e = f["eye_size"] + [v/10 for v in f["eye_move"]]
    F = [e[0]*2, e[1]*2, e[2], e[3], f["brow_move"]/10, f["mouth_half_width"]/8, f["mouth_height"]/9]
    return {"hair": H, "face": F, "expressions": x, "drawn": bool(h["from_drawing"])}
def apart(a, b):
    rms = lambda p, q: math.sqrt(sum((u - v)**2 for u, v in zip(p, q))/len(p)); X = []
    for i in CLIPS:
        p, q = a["expressions"][i], b["expressions"][i]; k = set(p) | set(q)
        if k: X.append(math.sqrt(sum((p.get(n, 0) - q.get(n, 0))**2 for n in k)/len(k)))
    return {"hair": round(rms(a["hair"], b["hair"]), 3), "face": round(rms(a["face"], b["face"]), 3), "expressions": round(sum(X)/len(X), 3)}
def others(project, more=()):
    """the standard character, the characters beside this one, and folders named by the user"""
    out = {"the skill's standard character": {}}; up = os.path.dirname(project); D = [os.path.join(up, d) for d in sorted(os.listdir(up))] + [os.path.abspath(m) for m in more]
    for d in D:
        f = os.path.join(d, "character.json")
        if os.path.realpath(d) == os.path.realpath(project) or not os.path.isfile(f): continue
        try: out[os.path.basename(d)] = json.load(open(f, encoding="utf-8"))
        except ValueError: print(f"NOTE {f} is not valid JSON and was left out")
    return out
def compare(project, d, more=()):
    """-> [(other, part, distance, ok)], the closest first"""
    me = traits(d); return sorted(((n, k, v, v >= LEAST[k]) for n, o in others(project, more).items() for k, v in apart(me, traits(o)).items()), key=lambda r: r[2]/LEAST[r[1]])
def make(project, seed=None, only=None, more=()):
    p = os.path.join(project, "character.json"); d = json.load(open(p, encoding="utf-8")); parts = only or ["hair", "face", "expressions"]
    if d.get("hair", {}).get("from_drawing") and "hair" in parts: raise SystemExit("character.json takes the hair from the drawing (hair.from_drawing). Remove that block first if the character shall get a hairstyle of its own.")
    if d.get("parts", {}).get("cap") and "hair" in parts: raise SystemExit("The cap is built on the standard hair volume. Switch parts.cap off, or design only: run.py design face expressions")
    taken = {o.get("design", {}).get("fringe") for o in others(project, more).values()}; first = int(seed) if seed is not None else random.SystemRandom().randrange(1, 10000)
    for s in range(first, first + 200):                                 # the next seed is taken when a style comes too close to an existing character
        R = random.Random(s); h, kind = hair(R, taken); x, temper = expressions(R); f = face(R); n = json.loads(json.dumps(d))
        if "hair" in parts: n["hair"] = {**{k: v for k, v in d.get("hair", {}).items() if k not in HAIR_KEYS}, **h}
        if "face" in parts: n["face"] = {**d.get("face", {}), **f}
        if "expressions" in parts: n["expressions"] = x
        if all(ok for _, k, _, ok in compare(project, n, more) if k in parts): break
    else: raise SystemExit("No design was far enough from the existing characters after 200 tries. Compare with fewer characters or design by hand.")
    n["design"] = {**d.get("design", {}), "mode": "inspired", "seed": s, **({"fringe": kind} if "hair" in parts else {})}; k = 1
    while os.path.exists(f"{p[:-5]}.before_design_{k}.json"): k += 1
    shutil.copy(p, f"{p[:-5]}.before_design_{k}.json"); open(p, "w", encoding="utf-8").write(pretty(n)); print(f"Design {s}: {', '.join(([f'{kind.replace(chr(95), chr(32))} fringe'] if 'hair' in parts else []) + ([f'{temper[0]} temper with a {temper[1]} side, {temper[2]} smile'] if 'expressions' in parts else []))}. The settings before are kept in {os.path.basename(p)[:-5]}.before_design_{k}.json"); return s
def pretty(d):
    """one line per short list, so that the file stays readable"""
    import re; return re.sub(r"\[[^\[\]{}]*\]", lambda m: re.sub(r"\s+", " ", m.group()).replace("[ ", "[").replace(" ]", "]"), json.dumps(d, indent=1, ensure_ascii=False)) + "\n"
def check(project, more=()):
    p = os.path.join(project, "character.json"); d = json.load(open(p, encoding="utf-8")); mode = d.get("design", {}).get("mode", "own"); out = {}
    if mode not in ("inspired", "own"): raise SystemExit(f"character.json: design.mode must be \"inspired\" or \"own\", not \"{mode}\"")
    if mode == "own": out["design"] = {"ok": True, "text": "design.mode is \"own\": the drawing is the user's own character and may be matched exactly" if "design" in d else "project from before version 1.2 without a design block: not checked. For a new character add \"design\": {\"mode\": \"inspired\"}"}
    else:
        R = compare(project, d, more)
        for k in LEAST: n, _, v, ok = next(r for r in R if r[1] == k); out[f"own {k}"] = {"ok": ok, "text": f"closest is {n}: distance {v}, at least {LEAST[k]}" + ("" if ok else f" -> run.py design {k}")}
        if traits(d)["drawn"]: out["own hair"] = {"ok": False, "text": "hair.from_drawing copies the hair of the sheet: use run.py design hair"}
    os.makedirs(os.path.join(project, "compare"), exist_ok=True); json.dump(out, open(os.path.join(project, "compare", "design_check.json"), "w", encoding="utf-8"), indent=1)
    for k, v in out.items(): print("PASS" if v["ok"] else "FAIL", k, "-", v["text"])
    return all(v["ok"] for v in out.values())
