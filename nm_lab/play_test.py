"""play() itself on drawn boards that got lower (see short_test.py), with the whole-board scan ending after <turns> looks instead of 60.
DRIFT=0: a slow drag ends exactly on a row, as on level 550. python nm_lab/play_test.py <code file> <rows> <left> <turns> <count>. Shows whether play() goes on by itself or calls it a stuck board. No phone."""
import os, sys, types
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..')]
import contextlib, io, time, random, numpy as np
from PIL import Image
file, rows, left, turns, count = sys.argv[1], *map(int, sys.argv[2:6])
src = open(file, encoding='utf-8').read(); assert src.count('for turn in range(60)') == 2
if os.environ.get('SCAN'):  # start with the scan, as in the middle of a level, not with the 8 matches play() makes first
    assert src.count('asked, opened = -1, time.time()') == 1; src = src.replace('asked, opened = -1, time.time()', 'asked, opened = -20, time.time()')
n = types.ModuleType('nummatch'); n.__file__ = os.path.join(HERE, '..', 'nummatch.py'); sys.modules['nummatch'] = n
exec(compile(src.replace('for turn in range(60)', 'for turn in range(%d)' % turns), file, 'exec'), n.__dict__)
import tall_cut as t
class Stop(BaseException): pass
if __name__ == '__main__':
    T = t.tiles([os.path.join(HERE, 'tiles_%d_%s.png' % (i, x)) for i in (0, 1) for x in ('low', 'top')])
    frame = np.asarray(Image.open(os.path.join(HERE, 'tiles_0_low.png')).convert('RGB'), dtype=np.int16).copy()
    n.button = lambda a: None; n.slime_goal = lambda a: 0; n.crowned = lambda a: set(); n.OFFER = 0; n.in_level = lambda a: True
    n.json = types.SimpleNamespace(dump=lambda *a, **k: None, load=lambda *a: {'level': 550}, loads=None); n.BATCH = int(os.environ.get("EACH", 2))
    if not os.environ.get('SOLVE'): n.solve = lambda *a, **k: None
    n.screencap = lambda: Image.fromarray(n.KEEP.picture().astype(np.uint8))
    def chosen(a):  # the number that is selected, if it shows: drawn boards do not paint it
        p = n.KEEP
        if p.sel is None: return []
        y = (p.sel[0] + .5) * n.DY / 2 + 242 - p.pos
        return [(n.X0 + n.DX * p.sel[1], 2 * y)] if 245 < y < 945 else []
    n.selected = chosen
    G0 = n.grid
    def grid(a):  # on a drawn view that is nearly blank the rows are measured up to 3 pixels wrong: take the true place if it is that near
        o = G0(a); true = int(round(-n.KEEP.pos % (n.DY / 2))) % 57
        return true if o is not None and abs(o - true) in (2, 3, 4) else o
    n.grid = grid
    class Eyes:
        blind, since, k = 0, 0, 0
        def frame(s, seq=-1, t=0):
            time.sleep(.03); s.k += 1
            if not n.goals(n.KEEP.L.show()) or not n.pairs(n.KEEP.L.show()): raise Stop('won' if not n.goals(n.KEEP.L.show()) else 'no pairs')
            if time.time() - n.KEEP.t0 > float(os.environ.get("MOST", 50)): raise Stop('time')
            return s.k, n.screencap()
        def restart(s): pass
    class P(t.Tall):
        def look(s, low=None, unlike=None):
            v = t.Tall.look(s, low, unlike); s.seen = v[2], time.time(); return v
        def tap(s, spots, extra=None):  # DROP=3: in the 3rd call with 4 taps or more the first one gets lost, so none of its matches is made
            if spots and s.seen is not None: spots = s.cleared(spots)
            if len(spots) >= 4:
                s.big = getattr(s, 'big', 0) + 1
                if s.big == int(os.environ.get('DROP', 0)): spots = spots[1:]
            return t.Tall.tap(s, spots, extra)
        def finish(s):  # VOID=1: none of the matches of the first scan is made, and it does not notice
            if os.environ.get('VOID') and not hasattr(s, 'void'):
                s.void = 1; whole = s.L.show(); s.left = n.goals(whole); s.ended = whole, n.pairs(whole)[0]; return 9
            return n.Player.finish(s)
        def rescue(s, im, why): raise Stop('RESCUE ' + why)
        def away(s): return False
        def bomb(s, *a): return False
        def hammer(s, *a, **k): return False
        def resync(s): return False
        def guess(s, *a): return False
        def refuse(s, *a): pass
    for seed in range(int(os.environ.get('FROM', 0)), int(os.environ.get('FROM', 0)) + count):
        L, rng = t.board(seed, left)
        if os.environ.get('B672'):  # the board of level 672 when the scan had stopped (without ice, which is not drawn here); other seeds mirror it and change colors
            B = [[0,5,0,5,1,1,0,0,1],[0,0,1,0,3,3,0,0,0],[0,0,14,0,0,0,3,0,2],[0,0,0,0,0,0,0,0,2],[0,0,0,0,0,0,5,0,0],[5,0,0,3,14,0,0,0,0],[0,-6,5,0,0,0,0,-6,2],[0,0,3,0,0,0,0,0,0],
                 [11,0,3,0,0,4,0,0,0],[3,0,0,0,0,0,0,0,4],[13,0,0,0,0,0,0,0,11],[5,0,0,0,0,0,0,0,0],[14,0,0,0,0,0,1,0,0],[0,1,3,0,3,0,2,0,0],[5,0,0,1,1,0,1,0,1]]
            k = list(range(1, 6)); random.Random(seed // 2).shuffle(k) if seed > 1 else None
            B = [[v if v < 1 else k[v % 10 - 1] + v // 10 * 10 for v in (r[::-1] if seed % 2 else r)] for r in B]
            L.b = [[[v, 0] for v in r] for r in B]
        for row in L.b if os.environ.get('SPARSE') else []:  # SPARSE=0.5: so many cells are blank, as near the end of a level
            for q in row: q[0] = 0 if rng.random() < float(os.environ['SPARSE']) and q[0] != -6 and q is not row[0] else q[0]
        p = P(L, T, frame, rng); n.KEEP = p; p.tall0 = rows; p.rng = types.SimpleNamespace(uniform=lambda a, b: float(os.environ['DRIFT'])) if 'DRIFT' in os.environ else rng; p.blank = frame[890:890 + t.H, 200:200 + t.W]
        p.hammers = p.bombs = p.coins = 0; p.eyes = Eyes(); p.ad = None; p.shoot = p.restarted = False; p.seen = None; p.tapped = 0.0; p.struck = 0; p.t0 = time.time(); p.goal = 9999; log = io.StringIO()
        p.level = 550; p.low = (p.this_try(), left); p.huge, p.depth = rows - 12 > 14, {(rows - 12, 20): 1}
        try:
            with contextlib.redirect_stdout(log): p.play()
        except Stop as e: end = e
        if os.environ.get('LOG'): print(log.getvalue()[-9000:])
        print(rows, left, 'seed', seed, 'end:', end, 'goals left', n.goals(L.show()), 'rows', len(L.b), 'scroll %.0f' % p.pos, 'matches', p.m, 'miss', p.miss, 'scans', log.getvalue().count('HUGE: '), '%.0f s' % (time.time() - p.t0))
