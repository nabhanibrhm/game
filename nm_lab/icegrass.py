"""Second step after icefit.py: measures the ground below each kind of ice and below the blue slime once for plain tiles and once for grass.
    python nm_lab/icegrass.py <folder with pictures> ...     adds B to numice.npz. Prints how clearly the two kinds of ground differ."""
import glob, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..')]
from PIL import Image
import nummatch as n
path = os.path.join(HERE, '..', 'numice.npz'); z = dict(np.load(path)); z.pop('B', None)
A, K, M, G, D = (z[k].astype(float) for k in 'AKMGD'); flat = np.broadcast_to(D, (41, 41, 3))
got = {(k, g): [] for k in (1, 2, 3, 4) for g in (0, 1)}; shares = {k: [] for k in (1, 2, 3, 4)}
def paint(k, d, ground): return K[k] * M[d][..., None] * (n.COLORS[min(d, 10 - d) - 1] - ground)
looks = np.stack([[A[k] + K[k] * g + paint(k, d, g) for g in (flat, G)] for k in (1, 2, 3, 4) for d in range(1, 10)])
for f in sorted(f for q in sys.argv[1:] for f in glob.glob(os.path.join(q, '*'))):
    if f[-4:] not in ('.jpg', '.png') or 'bomb' in f or 'popup' in f: continue
    a = np.asarray(Image.open(f).convert('RGB').resize((540, 1140)), dtype=np.int16)
    if not n.in_level(a): continue
    g = n.grid(a); b = n.read(a, o=g)
    for r, row in enumerate(b):
        for c, v in enumerate(row):
            y, x = int((n.Y0 + n.DY * r) / 2) + g, int((n.X0 + n.DX * c) / 2)
            if y > 918 or not (v in (-2, -3, -1, -5) or -41 < v < -10 or 20 < v < 30): continue
            t = a[y - 20:y + 21, x - 20:x + 21]
            if np.median(t[..., 2]) < np.median(t[..., 0]) + 8 and np.median(t[..., 1]) < 60: continue
            part = np.minimum(np.abs(looks[:, :, 2::3, 2::3] - t[2::3, 2::3]).sum(4), 150).mean((2, 3))
            q, s = np.unravel_index(part.argmin(), part.shape); k, d = q // 9 + 1, q % 9 + 1
            if part[q, s] > (75 if k == 4 else 45): continue
            w = (M[d] < .05)[..., None] * (looks[q, 1] - looks[q, 0]); share = ((t - looks[q, 0]) * w).sum() / (w * w).sum()
            shares[k].append(share)
            low = .1 if k == 2 else .18  # frosted ice lets less of the grass through: 0.2 to 0.4 there, 0.5 to 0.8 else
            if abs(share) < low: got[k, 0].append((d, t))
            elif (.18 if k == 2 else .4) < share < 1.5: got[k, 1].append((d, t))
B = np.zeros((5, 2, 41, 41, 3), np.float32)
for (k, s), ts in got.items():
    ground = G if s else flat; model = A[k] + K[k] * ground
    if len(ts) > 7:
        ts = ts[::max(1, len(ts) // 300)]; one = np.stack([t - paint(k, d, ground) for d, t in ts]); cover = np.stack([M[d] for d, _ in ts]) > .05
        one = np.where(cover[..., None], np.nan, one); import warnings; warnings.simplefilter('ignore'); mid = np.nanmedian(one, 0)
        few = (~cover).sum(0) < 4; mid = np.where(few[..., None] | np.isnan(mid), model + np.median((mid - model)[~few], 0) if (~few).any() else model, mid); model = mid
    B[k, s] = model; print('kind', k, 'grass' if s else 'plain', len(ts))
for k in shares: print(k, np.histogram(shares[k], np.arange(-.5, 1.6, .1))[0].tolist())
z['B'] = B; np.savez_compressed(path, **{k: v.astype(np.float32) for k, v in z.items()})
