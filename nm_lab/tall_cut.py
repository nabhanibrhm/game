"""tall_test.py with 5 matches a look, as with slimes: shows what each look costs. WAY=huge starts in the slow scan.
python tall_test.py <rows> [count]. The tiles come from nm_lab/tiles_*.png.
The video freezes at every 9th look. HAM=9 gives hammers. No adb: ready() and slow() are replaced."""
import contextlib, io, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.environ.get('CODE', '.'), HERE, os.path.join(HERE, '..')]
import numpy as np
from PIL import Image
import sim, nummatch as n
if hasattr(n, 'HOLES'): n.HOLES[0] = False  # drawn blanks have no faint numbers
W, H = 57, 58
def tiles(files):
    """Real cells, by what read() takes them for."""
    out = {}
    for f in files:
        a = np.asarray(Image.open(f).convert('RGB'), dtype=np.int16)
        if a.shape != (1140, 540, 3): continue
        o = n.grid(a)
        for r, row in enumerate(n.read(a, o=o)):
            for c, v in enumerate(row):
                y, x = int((n.Y0 + n.DY * r) / 2) + o - 29, int((n.X0 + n.DX * c) / 2) - 28
                if v > 0:  # read() leaves grass out while there are green hats
                    t = a[y:y + H, x:x + W]; grass = ((t[..., 1] > 80) & (t[..., 0] < 60) & (t[..., 2] < 60)).sum() > 900
                    v = v % 10 + 10 * grass if v < 20 else v
                if v == -6 and np.ptp(a[y + 24:y + 34, x + 20:x + 36], axis=2).mean() > 30: continue  # a hat, not a boulder
                if y > 242 and y + H < 950 and (v in (0, -6) or 0 < v < 6 or 10 < v < 16):
                    out.setdefault(v, []).append(a[y:y + H, x:x + W])
    return out
class Tall(n.Player):
    def __init__(s, L, T, frame, rng):
        s.L, s.T, s.f, s.rng = L, T, frame, rng
        s.level, s.depth, s.flat, s.huge, s.left, s.pos, s.sel = 0, {}, 0, os.environ.get('WAY', 'two') == 'huge', 99, 0.0, None
        s.miss = s.m = s.scrolls = s.held = s.looks = 0; s.ended = None, None; s.seen_last = None; s.showing = None; s.reopened = 0.0; s.unmeasured = 0; s.ready = lambda: False; s.slow = lambda: None; s.calls = 0; s.sh = type('H', (), {'ask': staticmethod(lambda c: n.MAIN)})(); s.ice = None; s.nlook = s.shots = s.froze = 0; s.eyes = type('E', (), {'restart': lambda e: setattr(s, 'ice', None), 'frame': lambda e, *k: (0, Image.fromarray(s.picture().astype(np.uint8)))})(); s.hammers = s.struck = 0; s.refused = s.synced = 0; s.covered = False
        s.tall0 = len(L.b)
        for row in L.b:
            for q in row: q.append(rng.randrange(1 << 30))
    def picture(s):
        a = s.f.copy()
        big = np.zeros((int(s.tall0 * n.DY / 2) + 90, 540, 3), dtype=np.int16) + a[600:601, 20:21]
        for r in range(s.tall0):
            for c in range(9):
                v = s.L.b[r][c][0] if r < len(s.L.b) else 0
                pool = s.T[v]; k = s.L.b[r][c][2] if r < len(s.L.b) else 0
                t = pool[k % len(pool)] if r < len(s.L.b) else s.blank
                y, x = int(n.DY / 2 * r), int((n.X0 + n.DX * c) / 2) - 28
                big[y:y + H, x:x + W] = t
        p = int(round(s.pos)); a[242:952] = big[p:p + 710]
        return a
    def drag(s, y0, y1, steps=5, hold=0): return ('drag', y0, y1, hold)
    def tap(s, spots, extra=None):
        s.calls += 1
        if extra:
            _, y0, y1, hold = extra
            end = s.tall0 * n.DY / 2 - 710
            s.pos += (y0 - y1) / 2 * (1 if hold else 9) + (s.rng.uniform(-8, 8) if hold else 0)
            s.pos = min(max(s.pos, 0), end); s.scrolls += 1; s.held += bool(hold)
        for x, y in spots:
            assert 484 < y < 1903, y
            c = int((y / 2 - 242 + s.pos) // (n.DY / 2)), int(round((x - n.X0) / n.DX))
            if s.sel is None: s.sel = c; continue
            q, s.sel = (s.sel, c), None
            if frozenset(q) in {frozenset(z) for z in n.pairs(s.L.show())}:
                s.L.match(q); s.m += 1
            else:
                s.miss += 1
                s.sel = q[1] if q[0] != q[1] and q[1][0] < len(s.L.b) and s.L.b[q[1][0]][q[1][1]][0] > 0 else None  # the second number stays selected, as on level 646
                if os.environ.get('DBG') and s.miss < 4: print('MISS', q, [s.L.b[r][c][0] if r < len(s.L.b) else None for r, c in q], 'pos %.0f' % s.pos, file=sys.stderr)
    def look(s, low=None, unlike=None):
        if low is not None: s.tap([], s.drag(*((1780, 560) if low else (560, 1780))))
        s.looks += 1; s.nlook += 1
        if s.ice is None and s.nlook % 9 == 0: s.ice = s.picture(); s.froze += 1
        a = s.picture() if s.ice is None else s.ice.copy()
        if s.ice is not None and unlike is not None and np.abs(a[242:954:3, ::3] - unlike[242:954:3, ::3]).mean() < 1: a = s.picture(); s.shots += 1; s.ice = None
        o = n.grid(a); s.seen_last = a
        return n.clear_read(a, o), o, a
def board(seed, rows):
    L = sim.Level(seed); rng = random.Random(seed)
    L.b = [[[rng.randrange(1, 6) + (10 if rng.random() < .2 else 0), 0] for _ in range(9)] for _ in range(rows)]
    for _ in range(rows // 5): L.b[rng.randrange(rows)][rng.randrange(9)][0] = -6
    L.slimes = 0
    return L, rng
if __name__ == '__main__':
    files = [os.path.join(HERE, 'tiles_%d_%s.png' % (i, x)) for i in (0, 1) for x in ('low', 'top')]; rows = int(sys.argv[1])
    T = tiles(files); frame = np.asarray(Image.open(files[0]).convert('RGB'), dtype=np.int16).copy()
    n.time = type('T', (), {'time': staticmethod(time.time), 'sleep': staticmethod(lambda x: None), 'strftime': staticmethod(lambda *a: '')})
    n.button = lambda a: None; n.slime_goal = lambda a: 0; n.crowned = lambda a: set()
    n.screencap = lambda: (setattr(n.KEEP, 'shots', n.KEEP.shots + 1), Image.fromarray(n.KEEP.picture().astype(np.uint8)))[1]
    n.Player.saving = lambda s, line, slimes: line[:5]
    for seed in range(int(sys.argv[2]) if len(sys.argv) > 2 else 1):
        L, rng = board(seed, rows); p = Tall(L, T, frame, rng); n.KEEP = p; p.blank = frame[890:890 + H, 200:200 + W]
        t, log = time.time(), io.StringIO()
        with contextlib.redirect_stdout(log):
            for _ in range(9):
                if not n.goals(L.show()) or not n.pairs(L.show()): break
                p.finish()
        left = n.goals(L.show())
        print(os.environ.get('WAY', 'two'), rows, 'won' if not left else 'left %d' % left, 'matches', p.m, 'miss', p.miss, 'quick', p.scrolls - p.held, 'held', p.held, 'looks', p.looks, 'froze', p.froze, 'shots', p.shots, 'taps', p.calls, 'about %.0f s' % (p.looks * .65 + p.calls * .23 + p.held * .8), flush=True)
