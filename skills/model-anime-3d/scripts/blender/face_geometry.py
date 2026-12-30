"""Pure maths of the head: surface, profile, jaw, eye opening. Shared by the build and the face rig, so both always agree.
Units are model units: x = the character's left, f = forward, z = up, feet at 0, chin at CHIN. Multiply by K for metres."""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from settings import cfg, PAL, part, pairs
CHIN = 782.0                                       # chin height; every sheet is scaled so that the chin lands here
K = cfg('height_m') / 942.0                        # metres per unit (942 = crown of the hair)
def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def cspline(Y, t):
    """natural cubic spline through rows Y (uniform knots 0..n-1), evaluated at t"""
    Y = np.asarray(Y, float); n = len(Y); t = np.asarray(t, float)
    A = np.eye(n); B = np.zeros_like(Y)
    for i in range(1, n - 1):
        A[i, i-1:i+2] = (1, 4, 1); B[i] = 6 * (Y[i+1] - 2 * Y[i] + Y[i-1])
    M = np.linalg.solve(A, B)
    i = np.clip(np.floor(t).astype(int), 0, n - 2); u = (t - i)
    if Y.ndim > 1: u = u[..., None]
    return ((1-u)**3 * M[i] + u**3 * M[i+1]) / 6 + (Y[i] - M[i]/6) * (1-u) + (Y[i+1] - M[i+1]/6) * u
def curve(pts, n, closed=False):
    """resample a spline through pts, evenly by arc length"""
    P = np.asarray(pts, float)
    if closed:
        m = len(P); Q = np.concatenate([P[-3:], P, P[:4]])
        d = cspline(Q, np.linspace(3, 3 + m, 40 * m + 1))
    else:
        d = cspline(P, np.linspace(0, len(P) - 1, 40 * len(P)))
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(d, axis=0), axis=1))])
    q = np.linspace(0, s[-1], n + 1)[:-1] if closed else np.linspace(0, s[-1], n)
    return np.stack([np.interp(q, s, d[:, c]) for c in range(d.shape[1])], 1)
def table(keys, x):
    """smooth interpolation of a {x: value} table (pchip-like, no overshoot)"""
    ks = sorted(keys); ys = np.array([keys[q] for q in ks], float); ks = np.array(ks, float)
    x = np.clip(np.asarray(x, float), ks[0], ks[-1])
    d = np.diff(ys, axis=0) / np.diff(ks).reshape((-1,) + (1,) * (ys.ndim - 1))
    m = np.zeros_like(ys); m[0] = d[0]; m[-1] = d[-1]
    a, b = d[:-1], d[1:]
    with np.errstate(divide='ignore', invalid='ignore'):
        h = np.where(a * b > 0, 2 * a * b / (a + b), 0)
    m[1:-1] = h
    i = np.clip(np.searchsorted(ks, x, side='right') - 1, 0, len(ks) - 2)
    w = ks[i+1] - ks[i]; t = (x - ks[i]) / w
    if ys.ndim > 1: w = w[..., None]; t = t[..., None]
    return ((2*t**3-3*t**2+1)*ys[i] + (t**3-2*t**2+t)*w*m[i] + (-2*t**3+3*t**2)*ys[i+1] + (t**3-t**2)*w*m[i+1])
def ring(a, w, yf, yc, yb, nf=2.0, nb=2.0):
    """super-elliptic horizontal section; a = 0 front, pi/2 = +x side, pi = back"""
    s, c = np.sin(a), np.cos(a)
    n = np.where(c >= 0, nf, nb)
    r = (np.abs(s)**n + np.abs(c)**n) ** (-1.0 / n)
    return w * r * s, yc + np.where(c >= 0, yf - yc, yc - yb) * r * c
def to_m(P):
    P = np.asarray(P, float)
    return np.stack([P[..., 0] * K, -P[..., 1] * K, P[..., 2] * K], -1)
def norm(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)

# ---------- mesh helpers ----------------------------------------------
def grid_faces(nr, nc, closed=False, off=0, flip=False):
    F = []
    for r in range(nr - 1):
        for c in range(nc if closed else nc - 1):
            q = (off + r*nc + c, off + r*nc + (c+1) % nc, off + (r+1)*nc + (c+1) % nc, off + (r+1)*nc + c)
            F.append(q[::-1] if flip else q)
    return F
# =====================================================================
#  HEAD  -  meridian net, sculpted features, cut eye openings & lips
# =====================================================================
# rows: zf zs zb (height at front / side / back, relative to chin)  yf yc yb  w  nf
HEAD_ROWS = np.array(cfg('head.rows'))
MOUTH_Z, MOUTH_W = cfg('face.mouth_height'), cfg('face.mouth_half_width')
# centre-line profile (height, forward) traced from the side drawing : bridge, nose, lips, chin
PROFILE = np.array(cfg('head.profile'))
_pz = np.linspace(0, 80, 801); _pk = np.exp(-np.linspace(-2.5, 2.5, 41)**2/2); _pk /= _pk.sum()
_pf = np.convolve(np.pad(np.interp(_pz, PROFILE[::-1, 0], PROFILE[::-1, 1]), 20, mode='edge'), _pk, 'valid')     # rounded, so the curve has no corners
NOSE_Z = float(max((p for p in PROFILE if MOUTH_Z + 4 < p[0] < MOUTH_Z + 34), key=lambda p: p[1])[0])       # tip of the nose
def EY(P, part=None):
    """eye curves of the settings, moved and sized by face.eye_move / face.eye_size (about the middle of the default eye)"""
    P = np.asarray(P, float); (mx, mz), (sx, sz) = cfg('face.eye_move'), cfg('face.eye_size'); return (P - (27.1, 60.))*(sx, sz) + (27.1 + mx, 60. + mz)
IRIS_C = tuple(EY(cfg('face.iris_centre'))); IRIS_W, IRIS_H = cfg('face.iris_half_size')[0]*cfg('face.eye_size')[0], cfg('face.iris_half_size')[1]*cfg('face.eye_size')[1]
def canon(z): return np.interp(z, [-60, 0, MOUTH_Z, NOSE_Z, IRIS_C[1], 148, 200], [-60, 0, 21.6, 40, 60, 148, 200])
def centre_f(z): return np.interp(z, _pz, _pf)
def head_features(x, z):
    """forward displacement for nose, lips and sockets (front of face only)"""
    ax = np.abs(x); z = canon(z)
    wing = .9 * np.exp(-((z - 39.5) / 3.2)**2) * np.exp(-((ax - 3.6) / 2.4)**2)
    muzzle = -2.4 * np.exp(-((z - 21) / 8)**2) * np.exp(-((ax - 10.5) / np.where(ax < 10.5, 6.0, 9.))**2)             # mouth corners turn back, as the drawn mouth line shows
    socket = -3.2 * np.exp(-((z - 61) / 11)**2) * np.exp(-((ax - 16) / 7.5)**2)
    cheek = .9 * np.exp(-((z - 38) / 9)**2) * np.exp(-((ax - 24) / 9)**2)
    return wing + muzzle + socket + cheek
_jk = curve(cfg('head.jaw'), 400)
JAW = _jk[np.argsort(_jk[:, 0])]                # one smooth curve from cheek to rounded chin, so the jaw has no bumps
def jaw_z(x): return np.interp(np.abs(x), JAW[:, 0], JAW[:, 1])
_ja = np.linspace(0, np.pi*.62, 400); _jr = HEAD_ROWS[13]; _jx = ring(_ja, _jr[6], _jr[3], _jr[4], _jr[5], _jr[7], 2.1)[0]
_jd = (jaw_z(_jx) - np.where(np.cos(_ja) >= 0, lerp(_jr[1], _jr[0], np.abs(np.cos(_ja))**2.7), _jr[1]))*smooth(np.pi*.62, np.pi*.5, _ja)
TUCK = None
def head_surf(a, v, features=True):
    """a = azimuth (rad, 0 front, + = character's left), v = row coordinate"""
    R = cspline(HEAD_ROWS, v); s = np.abs(np.cos(a)) ** 2.7
    x, f = ring(a, np.maximum(R[..., 6], .01), R[..., 3], R[..., 4], R[..., 5], R[..., 7], 2.1)
    if cfg('head.chin_radius'): 
        g = R[..., 3] - x**2/(2*cfg('head.chin_radius')); h = cfg('head.chin_blend'); m = np.maximum(f, g) + h/4*np.maximum(1 - np.abs(f - g)/h, 0)**2 - h/4*np.exp(-(x/(.9*h))**2)      # soft, so no crease crosses the jaw
        f = np.where(np.cos(a) > 0, lerp(f, m, smooth(10.6, 12.6, v)*smooth(14.6, 13.4, v)), f)       # a narrow jaw still ends in a round chin
    z = np.where(np.cos(a) >= 0, lerp(R[..., 1], R[..., 0], s), lerp(R[..., 1], R[..., 2], s))
    z = z + np.interp(np.abs(np.arctan2(np.sin(a), np.cos(a))), _ja, _jd, right=0.)*smooth(10.6, 13, v)*smooth(15.2, 13.2, v)
    z = z + cfg('head.jaw_climb')*smooth(1.12, 2.15, np.abs(np.arctan2(np.sin(a), np.cos(a))))*smooth(9.3, 13.2, v)*smooth(17, 14, v)       # jaw line climbs gently towards the ear
    if TUCK is not None:                    # the skin under the jaw stays behind the drawn edge, so the edge itself is the silhouette from every side
        i, j = np.clip(f + 60, 0, 114.99), np.clip(x + 46, 0, 91.99); p, q = i.astype(int), j.astype(int); i, j = i - p, j - q; up = (TUCK[p, q]*(1-j) + TUCK[p, q+1]*j)*(1-i) + (TUCK[p+1, q]*(1-j) + TUCK[p+1, q+1]*j)*i
        z = z + np.maximum(up - z, 0)*smooth(13., 13.06, v)*smooth(16.95, 16.1, v)
    if features:
        fr = smooth(0.05, .5, np.cos(a)) * smooth(14.6, 12.5, v) * smooth(2, 4, v)
        z0 = R[..., 0]; wd = np.interp(canon(z0), [0, 14, 22, 30, 34, 42, 48, 54, 60, 70], [13, 13, 12, 9, 5.4, 4.4, 5.6, 11, 14, 14])
        f = f + (head_features(x, z) + (centre_f(z0) - R[..., 3])*np.exp(-(x/wd)**2)*smooth(80, 70, z0)*smooth(13.7, 13.0, v)) * fr
    return np.stack([x, f, z + CHIN], -1)
def u_to_a(u):   # u in 0..1, front of the face gets most of the texture
    d = (np.asarray(u, float) - .5) * 2; return np.pi * (.45 * d + .55 * d**3)
def jaw_tuck():
    """lowest height on a 1-unit grid [forward -60.., sideways -46..] that no horizontal view sees below the jaw edge"""
    a = np.linspace(-np.pi, np.pi, 601); E = head_surf(a, np.full(601, 13.), False); E[:, 2] -= CHIN; E[np.abs(a) > np.pi*.62, 2] = 60; f, x = np.mgrid[-60:56, -46:47].astype(float); P = np.stack([x.ravel(), f.ravel()], 1); up = np.full(len(P), -99.)
    for d in np.linspace(0, np.pi, 25)[:-1]:
        c, s = np.cos(d), np.sin(d); g = (E[:, 0]*s - E[:, 1]*c)[None] - (P[:, 0]*s - P[:, 1]*c)[:, None]; h = (E[:, 0]*c + E[:, 1]*s)[None] - (P[:, 0]*c + P[:, 1]*s)[:, None]; X = g[:, :-1]*g[:, 1:] <= 0; k = np.abs(g[:, :-1])/np.maximum(np.abs(g[:, :-1]) + np.abs(g[:, 1:]), 1e-9); hh = h[:, :-1]*(1-k) + h[:, 1:]*k; zz = E[None, :-1, 2]*(1-k) + E[None, 1:, 2]*k
        A, B = [np.where(X & m, zz, 99.).min(1) for m in (hh >= 0, hh < 0)]; lo = np.minimum(A, B); up = np.where((A < 99) & (B < 99), np.maximum(up, lo), up)
    out = up < -50; D = np.linalg.norm(P[out][:, None] - E[None, :, :2], axis=-1); up[out] = np.minimum(E[:, 2], 46)[D.argmin(1)]          # outside the edge: the height of the nearest edge point, so that nothing wrong is mixed in along the edge
    G = np.minimum(up + 1., 46).reshape(f.shape); Q = np.pad(G, 1, mode='edge'); return np.maximum(G, (Q[:-2, 1:-1] + Q[2:, 1:-1] + Q[1:-1, :-2] + Q[1:-1, 2:])/4)
if cfg('head.tuck_under'): TUCK = jaw_tuck()
NHR, NHC = 180, 160
NV = len(HEAD_ROWS) - 1

# projection helper: forward depth of the face at (x, z)
_u, _v = np.meshgrid(np.linspace(0, 1, 401), np.linspace(0, NV, 500))
_D = head_surf(u_to_a(_u), _v)
HEAD_BVH = BVHTree.FromPolygons([Vector(p) for p in _D.reshape(-1, 3)], grid_faces(500, 401, False, 0, True))
def face_f(x, z):
    """x, z arrays (z relative to chin) -> forward depth on the face"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); o = np.empty(x.size)
    for i, (p, q) in enumerate(zip(x.ravel(), z.ravel())):
        h = HEAD_BVH.ray_cast(Vector((p, 200, q + CHIN)), Vector((0, -1, 0)))
        if h[0] is None: h = HEAD_BVH.find_nearest(Vector((p, 5, q + CHIN)))
        o[i] = h[0].y
    return o.reshape(x.shape)
def face_n(x, z):
    o = []
    for p, q in zip(np.ravel(x), np.ravel(z)):
        h = HEAD_BVH.find_nearest(Vector((p, float(face_f(p, q)), q + CHIN))); n = np.array(h[1]); c = np.array((p, 60., 0.))
        o.append(n if n[1] > 0 or n[0]*p > 0 else -n)
    return np.array(o)
def on_face(x, z, off=0.):
    x = np.asarray(x, float); z = np.asarray(z, float); P = np.stack([x, face_f(x, z), z + CHIN], -1)
    return P + face_n(x, z).reshape(P.shape) * np.asarray(off)[..., None] if np.any(off) else P
def head_clearance(P):
    """signed distance of points to the head surface (+ outside) and outward normals"""
    d, n = np.empty(len(P)), np.empty((len(P), 3))
    for i, p in enumerate(P):
        h = HEAD_BVH.find_nearest(Vector(p)); q = np.array(h[0]); nn = np.array(h[1])
        c = np.array((0, -8, min(max(p[2], CHIN - 40), CHIN + 90)))
        if ((q - c) * nn).sum() < 0: nn = -nn
        d[i] = ((p - q) * nn).sum(); n[i] = nn
    return d, n

# ---------- eye opening curve (character's left eye, x > 0) ------------
EYE_PTS = EY(cfg('face.eye_outline'))
EYE_CURVE = curve(EYE_PTS, 200, True)
EYE_IN, EYE_OUT = EYE_CURVE[:, 0].min(), EYE_CURVE[:, 0].max()
ECX, ECZ = (EYE_IN + EYE_OUT)/2, IRIS_C[1]; ESX, ESZ = (EYE_OUT - EYE_IN)/25., np.ptp(EYE_CURVE[:, 1])/20.5; EW = max(1., ESZ)     # eye landmarks and size against the default eye
BROW_Z = max(p[1] for p in cfg('face.brow_lower')) + cfg('face.brow_move')
_i0, _i1 = EYE_CURVE[:, 0].argmin(), EYE_CURVE[:, 0].argmax()
_r = np.roll(EYE_CURVE, -_i0, 0); _k = (_i1 - _i0) % 200
_lo, _up = _r[:_k+1], _r[_k:][::-1]
_lo = _lo[np.argsort(_lo[:, 0])]; _up = _up[np.argsort(_up[:, 0])]
def eye_lo(x): return np.interp(np.abs(x), _lo[:, 0], _lo[:, 1])
def eye_up(x): return np.interp(np.abs(x), _up[:, 0], _up[:, 1])
def eye_phi(x, z):
    """signed distance to the eye outline (negative inside)"""
    P = np.stack([np.abs(x), z], -1).reshape(-1, 2); C = EYE_CURVE; D = np.roll(C, -1, 0) - C
    w = P[:, None] - C[None]; t = np.clip((w * D).sum(-1) / (D * D).sum(-1), 0, 1); d = np.linalg.norm(w - t[..., None] * D, axis=-1).min(1)
    c1, c2 = C[:, 1][None], np.roll(C[:, 1], -1)[None]; X1, X2 = C[:, 0][None], np.roll(C[:, 0], -1)[None]; px, pz = P[:, :1], P[:, 1:]
    with np.errstate(divide='ignore', invalid='ignore'):
        cr = ((c1 > pz) != (c2 > pz)) & (px < (X2 - X1) * (pz - c1) / (c2 - c1) + X1)
    ins = cr.sum(1) % 2 == 1
    return np.where(ins, -d, d).reshape(np.shape(x))
def eye_surface(x, z):
    """eyeball front follows the face, sunk behind the lids, with a concave iris"""
    e = np.hypot((np.abs(x) - IRIS_C[0]) / IRIS_W, (z - IRIS_C[1]) / IRIS_H)
    f = face_f(x, z); f0 = face_f(np.sign(x)*(ECX + 6.4*ESX), z); f = np.where(f > f0, f0 + .74*(f - f0), f)          # flatter than the face: the iris is a narrow oval from the side
    return f - 1.6 - .3 * smooth(1.0, .2, e)
