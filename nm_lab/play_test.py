"""play() itself on drawn boards that got lower (see short_test.py), with the whole-board scan ending after <turns> looks instead of 60.
DRIFT=0: a slow drag ends exactly on a row, as on level 550. python nm_lab/play_test.py <code file> <rows> <left> <turns> <count>. Shows whether play() goes on by itself or calls it a stuck board. No phone."""
import os, sys, types
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..')]
import contextlib, io, time, random, numpy as np
from PIL import Image
file, rows, left, turns, count = sys.argv[1], *map(int, sys.argv[2:6])
src = open(file, encoding='utf-8').read(); assert src.count('for turn in range(60)') == 2
n = types.ModuleType('nummatch'); n.__file__ = os.path.join(HERE, '..', 'nummatch.py'); sys.modules['nummatch'] = n
exec(compile(src.replace('for turn in range(60)', 'for turn in range(%d)' % turns), file, 'exec'), n.__dict__)
import tall_cut as t
class Stop(BaseException): pass
if __name__ == '__main__':
    T = t.tiles([os.path.join(HERE, 'tiles_%d_%s.png' % (i, x)) for i in (0, 1) for x in ('low', 'top')])
    frame = np.asarray(Image.open(os.path.join(HERE, 'tiles_0_low.png')).convert('RGB'), dtype=np.int16).copy()
    n.button = lambda a: None; n.slime_goal = lambda a: 0; n.crowned = lambda a: set(); n.OFFER = 0; n.in_level = lambda a: True
    n.json = types.SimpleNamespace(dump=lambda *a, **k: None, load=lambda *a: {'level': 550}, loads=None); n.BATCH = int(os.environ.get("EACH", 2)); n.solve = lambda *a, **k: None
    n.screencap = lambda: Image.fromarray(n.KEEP.picture().astype(np.uint8))
    class Eyes:
        blind, since, k = 0, 0, 0
        def frame(s, seq=-1, t=0):
            time.sleep(.03); s.k += 1
            if not n.goals(n.KEEP.L.show()) or not n.pairs(n.KEEP.L.show()): raise Stop('won' if not n.goals(n.KEEP.L.show()) else 'no pairs')
            if time.time() - n.KEEP.t0 > float(os.environ.get("MOST", 50)): raise Stop('time')
            return s.k, n.screencap()
        def restart(s): pass
    class P(t.Tall):
        def rescue(s, im, why): raise Stop('RESCUE ' + why)
        def away(s): return False
        def resync(s): return False
        def guess(s, *a): return False
        def refuse(s, *a): pass
    for seed in range(count):
        L, rng = t.board(seed, left); p = P(L, T, frame, rng); n.KEEP = p; p.tall0 = rows; p.rng = types.SimpleNamespace(uniform=lambda a, b: float(os.environ['DRIFT'])) if 'DRIFT' in os.environ else rng; p.blank = frame[890:890 + t.H, 200:200 + t.W]
        p.hammers = p.bombs = p.coins = 0; p.eyes = Eyes(); p.ad = None; p.shoot = p.restarted = False; p.seen = None; p.tapped = 0.0; p.struck = 0; p.t0 = time.time(); p.goal = 9999; log = io.StringIO()
        p.level = 550; p.low = (p.this_try(), left); p.huge, p.depth = rows - 12 > 14, {(rows - 12, 20): 1}
        try:
            with contextlib.redirect_stdout(log): p.play()
        except Stop as e: end = e
        if os.environ.get('LOG'): print(log.getvalue()[-2500:])
        print(rows, left, 'seed', seed, 'end:', end, 'goals left', n.goals(L.show()), 'rows', len(L.b), 'scroll %.0f' % p.pos, 'matches', p.m, 'miss', p.miss, 'scans', log.getvalue().count('HUGE: '), '%.0f s' % (time.time() - p.t0))
