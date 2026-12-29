"""Small picture helpers on plain numpy arrays (row 0 = top), so no extra Python packages are needed inside Blender."""
import bpy, os
import numpy as np
def load(p):
    if not os.path.exists(p): raise SystemExit(f"! ERROR picture not found: {p}")
    im = bpy.data.images.load(os.path.abspath(p), check_existing=False); w, h = im.size; a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)[::-1].copy()
def save(A, p):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True); h, w = A.shape[:2]; B = np.ones((h, w, 4), np.float32); B[..., :A.shape[2]] = A; im = bpy.data.images.new("out", w, h, alpha=True); im.pixels.foreach_set(B[::-1].ravel()); im.filepath_raw = os.path.abspath(p); im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
def crop(A, x0, y0, w, h, W, H):
    """bilinear cut-out, resized to W x H"""
    ih, iw = A.shape[:2]; X = np.clip(x0 + (np.arange(W) + .5)*w/W - .5, 0, iw - 1.01); Y = np.clip(y0 + (np.arange(H) + .5)*h/H - .5, 0, ih - 1.01); xi, yi = X.astype(int), Y.astype(int); fx, fy = (X - xi)[None, :, None], (Y - yi)[:, None, None]
    g = lambda a, b: A[np.ix_(yi + a, xi + b)]; return (g(0, 0)*(1 - fx) + g(0, 1)*fx)*(1 - fy) + (g(1, 0)*(1 - fx) + g(1, 1)*fx)*fy
def shrink(A, H): return crop(A, 0, 0, A.shape[1], A.shape[0], max(2, round(A.shape[1]*H/A.shape[0])), H)
def lum(A): return A[..., 0]*.3 + A[..., 1]*.59 + A[..., 2]*.11
def blur(L, r):
    k = np.exp(-.5*(np.arange(-3*r, 3*r + 1)/r)**2) if r >= 1 else np.ones(1); k /= k.sum(); n = len(k)//2
    for ax in (0, 1): P = np.pad(L, [(n, n) if a == ax else (0, 0) for a in (0, 1)], mode='edge'); L = np.apply_along_axis(lambda q: np.convolve(q, k, 'valid'), ax, P)
    return L
def outside(A, bg):
    """background = the area of background colour that is connected to the picture border (bottom border left out: busts are cut there)"""
    if A.shape[2] > 3 and (A[..., 3] < .5).any(): ok = A[..., 3] < .5
    else: ok = (np.abs(A[..., :3] - np.asarray(bg)).max(-1) < .115) & (lum(A) > lum(np.asarray(bg, float)) - .093)
    O = np.zeros_like(ok); O[0] |= ok[0]; O[:, 0] |= ok[:, 0]; O[:, -1] |= ok[:, -1]
    while True:
        n = O.sum()
        for ax, rev in ((0, 0), (0, 1), (1, 0), (1, 1)):
            T, K_ = (O, ok) if ax == 0 else (O.T, ok.T)
            for i in (range(len(T) - 2, -1, -1) if rev else range(1, len(T))): T[i] |= T[i + 1 if rev else i - 1] & K_[i]
        if O.sum() == n: return O
def figure(O, x):
    """only the figure that stands on column x: labels, frame numbers and logos elsewhere in the picture become background"""
    F = ~O; G = np.zeros_like(F); x = int(np.clip(x, 0, F.shape[1] - 1)); w = max(2, F.shape[1]//40); G[:, max(0, x-w):x+w+1] = F[:, max(0, x-w):x+w+1]
    while True:
        n = G.sum()
        for T, K_ in ((G, F), (G.T, F.T)):
            for i in range(1, len(T)): T[i] |= T[i-1] & K_[i]
            for i in range(len(T) - 2, -1, -1): T[i] |= T[i+1] & K_[i]
        if G.sum() == n: return ~G
def lines(A, sc):
    """thin mask of the drawn dark lines"""
    L = blur(lum(A), max(1, int(sc*.45))); d = blur(L, max(1, int(sc*2.2))) - L; gy, gx = np.gradient(L); gyy, _ = np.gradient(gy); gxy, gxx = np.gradient(gx)
    t = np.sqrt(((gxx - gyy)/2)**2 + gxy**2); lam = (gxx + gyy)/2 + t; th = .5*np.arctan2(2*gxy, gxx - gyy); nx, ny = np.cos(th), np.sin(th); off = -(gx*nx + gy*ny)/np.maximum(lam, 1e-6); return (np.abs(off) < .75) & (lam*sc*sc > .045) & (d > .035)
def edge(O):
    F = ~O; E = np.zeros_like(F); E[1:-1, 1:-1] = F[1:-1, 1:-1] & (O[:-2, 1:-1] | O[2:, 1:-1] | O[1:-1, :-2] | O[1:-1, 2:]); return E
def dilate(M, r):
    Y, X = np.nonzero(M); o = np.zeros_like(M)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx*dx + dy*dy <= r*r + .5: o[np.clip(Y + dy, 0, M.shape[0] - 1), np.clip(X + dx, 0, M.shape[1] - 1)] = 1
    return o
def direction_colours(O):
    """hue = direction in which the outline faces; the 2D stand-in for a normal map (a drawing has no real normals)"""
    gy, gx = np.gradient(blur(O.astype(float), 7)); a = np.arctan2(gy, gx); return np.stack([.5 + .5*np.cos(a), .5 - .5*np.sin(a), np.full(a.shape, .55)], -1)
