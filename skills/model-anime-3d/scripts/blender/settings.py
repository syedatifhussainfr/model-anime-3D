"""Loads the settings of one character: settings/base.json (defaults of the skill) + <project>/character.json (what differs).
CHAR_PROJECT = project folder. Every script reads its numbers and colours through cfg(), PAL and part()."""
import colorsys, json, os
HERE = os.path.dirname(os.path.abspath(__file__)); SKILL = os.path.dirname(os.path.dirname(HERE))
PROJECT = os.path.abspath(os.environ.get("CHAR_PROJECT") or os.getcwd())
FILE = os.environ.get("CHAR_SETTINGS") or os.path.join(PROJECT, "character.json")
FREE = ("reference.views", "hair.from_drawing", "shells", "notes", "expressions")                      # free-form parts: not checked against base.json
def load(p):
    with open(p, encoding="utf-8") as f: return json.load(f)
def merge(a, b, path=""):
    out = dict(a)
    for k, v in b.items():
        p = f"{path}{k}"
        if p.startswith("_") or k.startswith("_"): continue         # keys that start with _ are comments
        if k not in a and not p.startswith(FREE) and not path.startswith(FREE): raise SystemExit(f"! ERROR character.json: unknown setting '{p}'. Known here: {', '.join(a)}")
        out[k] = merge(a[k], v, p + ".") if isinstance(v, dict) and isinstance(a.get(k), dict) and p not in FREE else v
    return out
BASE = load(os.path.join(SKILL, "settings", "base.json")); USER = load(FILE) if os.path.exists(FILE) else {}
S = merge(BASE, USER)
HEIGHT = S["height_m"]; S["height_m"] = HEIGHT*942/(782 + 160*S["head"]["scale"])       # everything is measured with the standard head (ground 0, chin 782, crown 942); a smaller or larger head must not change the real height
def rgb(h): h = h.lstrip("#"); return [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
def derive(base0, sub0, base1):
    """shade that belongs to a new main colour: keeps the hue step, saturation ratio and brightness ratio of the default pair"""
    a, b, c = [colorsys.rgb_to_hsv(*rgb(x)) for x in (base0, sub0, base1)]
    dh = (b[0] - a[0] + .5) % 1 - .5 if min(a[1], b[1]) > .08 else 0; s = c[1]*(min(b[1]/a[1], 2.5) if a[1] > .08 else 1.12) if c[1] > .02 else c[1]; v = c[2]*b[2]/max(a[2], .05)
    if b[2] < a[2] and c[2] < .25: v = c[2]*max(b[2]/max(a[2], .05), .55)
    return "#" + "".join(f"{round(min(1, max(0, x))*255):02X}" for x in colorsys.hsv_to_rgb((c[0] + dh) % 1, min(s, 1), min(v, 1)))
def palette():
    """give only the main colours (skin, hair, shirt ...): every shade called <main>_* follows by itself unless you set it"""
    u = USER.get("colors", {}); out = dict(S["colors"])
    for k in BASE["colors"]:
        mains = [m for m in BASE["colors"] if k.startswith(m + "_") and m in u]
        if k not in u and mains: m = max(mains, key=len); out[k] = derive(BASE["colors"][m], BASE["colors"][k], u[m])
    return out
PAL = palette()
def cfg(path):
    v = S
    for k in path.split("."): v = v[k]
    return v
def pairs(path): return {float(k): v for k, v in cfg(path)}       # [[height, value], ...] -> table for table()
def part(name): return bool(S["parts"][name])
NAME = S["name"]; OUT = os.path.join(PROJECT, "out"); LIB = os.path.join(PROJECT, "library")
if part("apron") and not part("skirt"): raise SystemExit("! ERROR character.json: the apron is drawn over the skirt; switch parts.skirt on")
if part("emblem") and not part("cap"): raise SystemExit("! ERROR character.json: the emblem sits on the cap; switch parts.cap on")
