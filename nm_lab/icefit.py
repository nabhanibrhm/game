"""Fits what the ice and the blue slime do to the tile below them, from kept pictures: tile = A + K * below, pixel by pixel.
    python nm_lab/icefit.py <folder with pictures> ...     writes numice.npz, which nummatch.py reads tiles with (see frozen()).
Below is the plain ground or grass with one of nine digits on it. Only tiles that were read by their color before are used."""
import glob, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..')]
from PIL import Image
import nummatch as n
if hasattr(n, 'MELT'): n.MELT = None  # the old way of reading
rng = np.random.default_rng(1); NUM, ICE, GRASS = {}, {1: [], 2: [], 3: [], 4: []}, []
files = sorted(f for d in sys.argv[1:] for f in glob.glob(os.path.join(d, '*')) if f[-4:] in ('.jpg', '.png') and 'bomb' not in f and 'popup' not in f)
for f in files:
    a = np.asarray(Image.open(f).convert('RGB').resize((540, 1140)), dtype=np.int16)
    if not n.in_level(a): continue
    g = n.grid(a); cold = n.slime_goal(a) and n.planner.COLD[0]; b = n.clear_read(a, g); sel = n.selected(a); crown = n.crowned(a)
    if sel: continue
    for r, row in enumerate(b):
        for c, v in enumerate(row):
            y, x = int((n.Y0 + n.DY * r) / 2) + g, int((n.X0 + n.DX * c) / 2)
            if y > 918: continue
            t = a[y - 20:y + 21, x - 20:x + 21]
            if 0 < v < 6 and sum(map(len, NUM.values())) < 6000:
                m = np.abs(t - n.COLORS[v - 1]).sum(2) < 50
                if m.sum() > 90: NUM.setdefault(n.digit(m, v), []).append(t)
            elif 10 < v < 16 and t[2:5, 2:-2, 1].mean() > 100 and len(GRASS) < 400: GRASS.append((v - 10, t))
            elif -36 < v < -10 and len(ICE[(-v - 1) // 10]) < 900: ICE[(-v - 1) // 10].append(((-v - 1) % 10 + 1, t))
            elif cold and 20 < v < 26: ICE[4].append((v - 20, t))
print({k: len(v) for k, v in ICE.items()}, {k: len(v) for k, v in sorted(NUM.items())}, len(GRASS))
DARK = np.median(np.concatenate([np.stack(v)[:, :4].reshape(-1, 3) for v in NUM.values()]), 0)
M = np.zeros((10, 41, 41))  # how much of each pixel the digit covers
for d, ts in NUM.items():
    e = n.COLORS[min(d, 10 - d) - 1] - DARK
    M[d] = np.clip(((np.median(np.stack(ts), 0) - DARK) * e).sum(2) / (e ** 2).sum(), 0, 1)
G = np.median(np.stack([t for _, t in GRASS]), 0); G[8:33, 8:33] = np.median(G[4:37, 4:8].reshape(-1, 3), 0)
def below(d, ground): return ground + M[d][..., None] * (n.COLORS[min(d, 10 - d) - 1] - ground)
U = np.stack([below(d, np.broadcast_to(DARK, (41, 41, 3))) if d else np.zeros((41, 41, 3)) for d in range(10)])
A, K = np.zeros((5, 41, 41, 3)), np.zeros((5, 41, 41, 3))
def smooth(k):
    p = np.pad(k, ((3, 3), (3, 3), (0, 0)), 'edge'); return sum(p[i:i + 41, j:j + 41] for i in range(7) for j in range(7)) / 49
for L, ts in ICE.items():
    if len(ts) < 12: print('too few tiles for', L); continue
    lab, T = np.array([c for c, _ in ts]), np.stack([t for _, t in ts]).astype(float)
    k = np.full((41, 41, 3), .5); base = np.median(T, 0) - k * DARK
    for turn in range(8):
        fit = np.stack([np.abs(T - base - k * U[d]).clip(0, 60).mean((1, 2, 3)) + 999 * (np.array([0, 1, 2, 3, 4, 5, 4, 3, 2, 1])[d] != lab) for d in range(1, 10)])
        d = fit.argmin(0) + 1; ok = fit.min(0) < np.percentile(fit.min(0), 80)  # snowflakes and splinters fly over some
        u, t = U[d[ok]], T[ok]; mu, mt = u.mean(0), np.median(t, 0)
        w = np.abs(t - base - k * u) < 40; num = (w * (u - mu) * (t - t.mean(0))).sum(0); den = (w * (u - mu) ** 2).sum(0)
        k = np.clip(smooth(num) / np.maximum(smooth(den), 1), .02, 1); base = np.median(t - k * u, 0)
    A[L], K[L] = base, k; print('kind', L, len(ts), 'error %.1f' % fit.min(0)[ok].mean(), 'K', k[10:30, 10:30].mean((0, 1)).round(2), 'digits', np.bincount(d, minlength=10)[1:])
np.savez_compressed(os.path.join(HERE, '..', 'numice.npz'), A=A.astype(np.float32), K=K.astype(np.float32), M=M.astype(np.float32), G=G.astype(np.float32), D=DARK.astype(np.float32))
