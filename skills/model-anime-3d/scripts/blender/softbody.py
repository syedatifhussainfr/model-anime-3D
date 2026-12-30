"""Hair and skirt of the animation library: a small spring simulation of the bone chains with collision, instead of a fixed delay.
Every joint is pulled back to its modelled place, swings on because of its mass, keeps its bone length and is pushed out of head, neck, shoulders, chest and legs.
A loop is simulated over and over until it repeats by itself, so its first and last frame agree without being forced; a longer scene starts from rest.
Nothing is ever pushed further out than it is in the resting model: hair that is modelled close to the neck stays there and does not tremble."""
import bpy, math
import numpy as np
from mathutils import Matrix, Quaternion, Vector
import settings as ST
SC = ST.cfg('height_m')/1.6014; SUB = 6; SKIN = .002; FPS = 24
#            springs per second at the root and at the tip, damping, sideways coupling, weight (tilting the head lets the hair hang), largest angle per joint, air to the body (m)
KIND = {"hair": (3.2, 1.9, .42, 5., 2.2, 24, .006), "bang": (4.6, 3.4, .55, 3., .8, 12, .004), "skirt": (2.6, 1.7, .48, 7., 0., 42, .014)}
def chains(rig):
    """{kind: [[bones from root to tip], ...]} in the order around the body"""
    out = {}
    for b in rig.data.bones:
        k = b.name.split("_")[0]
        if k in KIND and b.name.endswith("_1"): c = [b.name]; out.setdefault(k, []).append(c)
        elif k in KIND: out[k][-1].append(b.name)
    return out
def radius(names, a, b, group, pct=92):
    """how thick the body is around the line a-b (points of the resting model)"""
    d = b - a; L = float(d @ d); R = []
    for n in names:
        o = bpy.data.objects.get(n)
        if not o: continue
        g = {i.index for i in o.vertex_groups if i.name == group}
        P = np.array([v.co[:] for v in o.data.vertices if sum(e.weight for e in v.groups if e.group in g) > .6])
        if len(P): u = (P - a) @ d/L; m = (u > .1) & (u < .9); R += np.linalg.norm(P[m] - a - u[m, None]*d, axis=1).tolist()
    return float(np.percentile(R, pct)) if len(R) > 20 else 0
class Body:
    """capsules that ride on the bones: (bone, start, end, radius) in the resting model"""
    def __init__(s, rig):
        B = rig.data.bones; v = lambda q: np.array(q[:], float); s.cap = {"hair": [], "bang": [], "skirt": []}; shells = ["Char_" + q["name"] for q in ST.cfg("shells")]; top = ["Char_Body", "Char_Shirt", "Char_Hoodie"] + shells; leg = ["Char_Body", "Char_Stockings", "Char_Trousers"] + shells
        add = lambda kinds, bone, a, b, r: [s.cap[k].append((bone, a, b, r)) for k in kinds] if r > 0 else None
        h0 = v(B["head"].head_local); add(("hair", "bang"), "head", h0 + (0, 0, .03*SC), h0 + (0, 0, .17*SC), 9.)                       # radius 9: hair may swing away from the head as it likes, towards it only as far as SKIN
        n0, n1 = v(B["neck"].head_local), v(B["neck"].tail_local); add(("hair",), "neck", n0, n1, .030*SC); add(("hair",), "upper_chest", v(B["upper_arm.L"].head_local), v(B["upper_arm.R"].head_local), .030*SC); add(("hair",), "chest", v(B["chest"].head_local), v(B["upper_chest"].tail_local), .062*SC)
        for sd in "LR":
            for n in ("thigh.", "shin."): a, b = v(B[n + sd].head_local), v(B[n + sd].tail_local); add(("skirt",), n + sd, a, b, radius(leg, a, b, n + sd))
            a, b = v(B["upper_arm." + sd].head_local), v(B["upper_arm." + sd].tail_local); add(("hair",), "upper_arm." + sd, a, b, radius(top, a, b, "upper_arm." + sd, 70))
        s.bones = {c[0] for k in s.cap.values() for c in k} | {"head", "hips"}
def _near(P, a, b):
    d = b - a; u = np.clip(((P - a) @ d)/(d @ d + 1e-12), 0, 1); q = a + u[..., None]*d; e = P - q; return np.linalg.norm(e, axis=-1), e
def simulate(kind, P0, M, caps, loop, soft=0.):
    """P0 (chains, joints, 3) resting joints; M (frames, 4, 4) movement of the bone they hang on; caps [(moves (frames, 4, 4), a, b, r)] -> joints of every frame"""
    f0, f1, zeta, side, weight, limit, air = KIND[kind]; C, J = P0.shape[:2]; k = np.linspace(0, 1, J); w = 2*math.pi*(f0 + (f1 - f0)*k)*(1 - .3*soft); ring = kind == "skirt"; H = np.concatenate([P0, np.ones((C, J, 1))], -1); LEN = np.linalg.norm(np.diff(P0, axis=1), axis=-1); dt = 1/(FPS*SUB); G = np.array((0, 0, -9.81))*weight*.12; N = len(M)
    keep = [np.minimum(_near(P0, a, b)[0] - (SKIN*SC if r > 1 else 0), r + air*SC) for _, a, b, r in caps]                  # never further out than modelled
    T = np.einsum('fij,cnj->fcni', M[:, :3], H); GR = G - np.einsum('fij,j->fi', M[:, :3, :3], G)
    ends = [(np.einsum('fij,j->fi', m[:, :3], np.append(a, 1)), np.einsum('fij,j->fi', m[:, :3], np.append(b, 1))) for m, a, b, _ in caps]
    x = T[0].copy(); v = np.zeros_like(x); out = np.empty((N, C, J, 3)); steps = [f for _ in range(9) for f in range(N - 1)] if loop else [-1]*12 + list(range(N - 1)); out[0] = x; cosl = math.cos(math.radians(limit)); sinl = math.sin(math.radians(limit)); 
    for n, f in enumerate(steps):
        if loop and f == 0 and n:
            if np.abs(out[0] - x).max() < .0003: break                      # the round ended where it began
            out = np.empty_like(out); out[0] = x
        f_, g_ = max(f, 0), max(f + 1, 0)
        for q in range(SUB):
            u = (q + 1)/SUB; t = T[f_]*(1 - u) + T[g_]*u; vt = (T[g_] - T[f_])*FPS; g = GR[f_]*(1 - u) + GR[g_]*u; old = x.copy(); dev = x - t; near = (np.roll(dev, 1, 0) + np.roll(dev, -1, 0))/2 if ring else np.concatenate([dev[:1], (dev[:-2] + dev[2:])/2, dev[-1:]]) if C > 2 else dev
            aim = t.copy(); aim[:, 1:] += .45*dev[:, :-1]                                                                    # a joint follows the joint above it
            a = -(w**2)[None, :, None]*(x - aim) - (2*zeta*w)[None, :, None]*(v - vt) + (side*2*math.pi)**2*.12*(near - dev) + g*k[None, :, None]
            v = v + a*dt; x = x + v*dt; x[:, 0] = t[:, 0]
            for _ in range(2):
                for (A, B), m in zip(ends, keep):
                    d, e = _near(x, A[f_]*(1 - u) + A[g_]*u, B[f_]*(1 - u) + B[g_]*u); hit = d < m; x = x + np.where(hit[..., None], e*((m - d)/np.maximum(d, 1e-6))[..., None], 0)
                x[:, 0] = t[:, 0]
                for j in range(1, J):                                                                                        # bone length, and no joint bends further than cloth or hair would
                    d = x[:, j] - x[:, j-1]; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; r = t[:, j] - t[:, j-1]; r /= np.linalg.norm(r, axis=1)[:, None]; c = (d*r).sum(1); o = d - c[:, None]*r; o /= np.linalg.norm(o, axis=1)[:, None] + 1e-9; d = np.where((c < cosl)[:, None], cosl*r + sinl*o, d); x[:, j] = x[:, j-1] + d*LEN[:, j-1, None]
            v = (x - old)/dt
        out[g_] = x
    if loop:                                                                                                                # what is left of the difference after the last round is spread over the whole loop
        gap = out[0] - out[-1]; out = out + np.linspace(0, 1, N)[:, None, None, None]*gap; return out, float(np.abs(gap).max()*1000)
    return out, 0.
def solve(rig, frames, loop):
    """swings hair and skirt of the action that is set on the rig right now -> {frame: {bone: rotation in the axes of the resting model}}, rest difference of the loop in mm"""
    sc = bpy.context.scene; CH = chains(rig); body = Body(rig); B = rig.data.bones; soft = {"hair": ST.cfg('physics.soft')['hair'], "bang": ST.cfg('physics.soft')['hair'], "skirt": ST.cfg('physics.soft')['clothes']}; need = {n for n in body.bones if n in B}; mv = {n: [] for n in need}
    hidden = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_viewport]; now = sc.frame_current
    for o in hidden: o.hide_viewport = True                               # only the bones are needed: many times faster
    try:
        inv = {n: B[n].matrix_local.inverted() for n in need}
        for f in frames:
            sc.frame_set(f); p = rig.evaluated_get(bpy.context.evaluated_depsgraph_get()).pose.bones
            for n in need: mv[n].append(np.array(p[n].matrix @ inv[n]))
    finally:
        for o in hidden: o.hide_viewport = False
        sc.frame_set(now)
    mv = {n: np.array(m) for n, m in mv.items()}; out = {f: {} for f in frames}; rest = 0.
    for kind, L in CH.items():
        P0 = np.array([[B[b].head_local[:] for b in c] + [B[c[-1]].tail_local[:]] for c in L]); par = B[L[0][0]].parent.name
        if par not in mv: continue
        X, gap = simulate(kind, P0, mv[par], [(mv[n], a, b, r) for n, a, b, r in body.cap[kind]], loop, soft[kind]); rest = max(rest, gap)
        for i, f in enumerate(frames):
            R0 = Matrix(mv[par][i][:3, :3].tolist()).to_quaternion()
            for c, names in enumerate(L):
                R = R0.copy()
                for j, b in enumerate(names): q = Vector(P0[c, j+1] - P0[c, j]).rotation_difference(R.inverted() @ Vector(X[i, c, j+1] - X[i, c, j])); out[f][b] = q; R = R @ q
    return out, rest
