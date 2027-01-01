"""Rendered boards that got lower: the level scrolls as if it had <rows> rows, but only <left> are there. python nm_lab/short_test.py <rows> <left> [count] [slimy]
slimy: 5 matches a look at most, as with slimes. Prints what it cost; WHOLE=1 switches brief() off."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..')]
import contextlib, io, time, random, numpy as np
from PIL import Image
import tall_cut as t, nummatch as n
if __name__ == '__main__':
    rows, left, count = map(int, sys.argv[1:4]); T = t.tiles([os.path.join(HERE, 'tiles_%d_%s.png' % (i, x)) for i in (0, 1) for x in ('low', 'top')])
    frame = np.asarray(Image.open(os.path.join(HERE, 'tiles_0_low.png')).convert('RGB'), dtype=np.int16).copy()
    n.time = type('T', (), {'time': staticmethod(time.time), 'sleep': staticmethod(lambda x: None), 'strftime': staticmethod(lambda *a: '')})
    n.button = lambda a: None; n.slime_goal = lambda a: 0; n.crowned = lambda a: set()
    n.screencap = lambda: Image.fromarray(n.KEEP.picture().astype(np.uint8))
    if len(sys.argv) > 4: n.BATCH = 4; n.solve = lambda *a, **k: None
    for seed in range(count):
        L, rng = t.board(seed, left); p = t.Tall(L, T, frame, rng); n.KEEP = p; p.tall0 = rows; p.blank = frame[890:890 + t.H, 200:200 + t.W]
        p.lost, p.paid, p.depth, p.huge = 0, False, {(rows - 12, 20): 1}, rows - 12 > 14; log = io.StringIO()
        if os.environ.get('WHOLE'): n.Player.brief = lambda s: None; p.this_try = lambda: random.random()
        with contextlib.redirect_stdout(log):
            for _ in range(8):
                if not n.goals(L.show()) or not n.pairs(L.show()): break
                p.finish_huge()
        g = n.goals(L.show()); w = log.getvalue()
        if os.environ.get('LOG'): print(w)
        print(rows, left, 'won' if not g else 'left %d, pairs %d' % (g, len(n.pairs(L.show()))), 'matches', p.m, 'miss', p.miss, 'scans', w.count('HUGE: '), 'of 1/2/3+ views', [w.count(', %d views' % k) for k in (1, 2, 3)], 'looks', p.looks, 'scrolls', p.scrolls, 'about %.0f s' % (p.looks * .65 + p.calls * .23 + p.held * .8), flush=True)
