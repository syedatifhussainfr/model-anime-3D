"""Do hair and skirt cut into the body while the character moves?  Used by check_physics.py, clip_check.py and talk.py.
Many styles already touch the collar or the neck as modelled, so every point is compared with its own depth in the resting model: only what the MOVEMENT pushes in counts."""
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O = bpy.data.objects; LIMIT = 4.                                        # mm; less is hidden by the ink outline
HAIR = ("Char_Hair_Back", "Char_Hair_Sides", "Char_Hair_Bangs", "Char_Hair_Volume", "Char_Hair_Locks"); SKIRT = ("Char_Skirt", "Char_Apron_Skirt")
UPPER = ("Char_Head", "Char_Body", "Char_Shirt", "Char_Shirt_Collar", "Char_Hoodie", "Char_Hood", "Char_Apron_Bib_Straps")
def flat():
    """thickness, rounding and ink outline only slow the measurement down"""
    for o in O:
        for m in o.modifiers:
            if m.type in ('SOLIDIFY', 'SUBSURF'): m.show_viewport = False
def coords(o, dg):
    e = o.evaluated_get(dg); me = e.to_mesh(); c = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", c); e.to_mesh_clear(); return c.reshape(-1, 3)
class Soft:
    """call rest() once in the resting pose, then depth() on every frame"""
    def __init__(s, shells=()):
        s.F = {}; shells = tuple("Char_" + n for n in shells); up = [n for n in dict.fromkeys(UPPER + shells) if n in O]; leg = [n for n in ("Char_Body", "Char_Stockings") + shells if n in O]
        s.pairs = [(a, b, 1) for a in HAIR if a in O for b in up] + [(b, a, -1) for a in SKIRT[:1] if a in O for b in leg]          # (points, surface, side that is forbidden)
        s.names = {n for p in s.pairs for n in p[:2]}; s.base = {}; s.pick = {}
        for a, b, sg in s.pairs:
            o = O[a]; n = len(o.data.vertices); k = np.arange(0, n, max(1, n//4000))
            if sg < 0:                                                  # only legs and hips can come through a skirt, not hands
                g = {i.index for i in o.vertex_groups if i.name.startswith(("thigh.", "shin.", "hips"))}; w = np.array([sum(e.weight for e in o.data.vertices[i].groups if e.group in g) for i in k]); k = k[w > .6]
            s.pick[(a, b)] = k
    def faces(s, n):
        if n not in s.F:
            me = O[n].data; P = me.polygons
            if n in SKIRT:                                              # a skirt has a lining: only its outer side tells inside from outside
                c = np.array([v.co[:] for v in me.vertices]).mean(0); P = [p for p in P if (p.center.x - c[0])*p.normal.x + (p.center.y - c[1])*p.normal.y > 0]
                z = min(v.co.z for v in me.vertices) + .008; s.hem = {k for k, p in enumerate(P) if any(me.vertices[i].co.z < z for i in p.vertices)}
            s.F[n] = [tuple(p.vertices) for p in P]
        return s.F[n]
    def raw(s):
        dg = bpy.context.evaluated_depsgraph_get(); C = {n: coords(O[n], dg) for n in s.names}; T = {n: BVHTree.FromPolygons([tuple(x) for x in C[n]], s.faces(n)) for n in {p[1] for p in s.pairs}}; out = {}
        for a, b, sg in s.pairs:
            t, P, d = T[b], C[a][s.pick[(a, b)]], []
            z0 = C[b][:, 2].min() + .004 if sg < 0 else -9.
            for p in P:
                h = t.find_nearest(Vector(p.tolist()), .05) if p[2] > z0 else (None,)
                if sg < 0 and h[0] is not None and h[2] in s.hem: h = (None,)      # bare leg below a lifted hem is not a leg that cuts through
                d.append(-sg*(Vector(p.tolist()) - h[0]).dot(h[1]) if h[0] is not None and abs((Vector(p.tolist()) - h[0]).dot(h[1])) > .5*h[3] else -.05)      # points beside an open edge have no inside
            out[(a, b)] = np.array(d)
        return out
    def rest(s): s.base = s.raw(); return s
    def depth(s):
        """deepest NEW penetration per pair, in mm"""
        return {f"{a[5:]}>{b[5:]}": round(float(np.where(d > 0, d - np.maximum(s.base[(a, b)], 0), 0).max(initial=0))*1000, 1) for (a, b), d in s.raw().items()}
