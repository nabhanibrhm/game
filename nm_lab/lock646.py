"""The board of level 646 (25 rows of scroll range, 14 with numbers) with one match that the game refuses until it is restarted, played by the
real finish(). python nm_lab/lock646.py [count] [kinds of locked cell]. Variants of the board are made by swapping numbers."""
import os, sys, random, io, contextlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..')]
import finish_test as t, sim, nummatch as n, planner as p
B = [[2,2,4,0,0,0,0,5,2],[3,0,0,5,3,0,0,0,0],[1,0,4,0,0,0,0,0,0],[2,-6,0,0,0,0,0,-6,11],[-3,4,0,0,0,0,0,0,0],[3,11,0,0,0,0,0,0,5],[-6,11,0,0,0,0,0,0,-6],[0,0,2,0,0,0,0,0,0],
     [11,0,0,0,0,0,0,4,0],[3,0,0,-6,0,-6,0,0,1],[12,0,0,0,12,0,5,0,0],[13,1,0,0,0,0,0,0,0],[11,0,13,0,14,0,15,5,15],[0,0,2,25,0,4,2,5,0]]
FLICKER = int(os.environ.get('FLICKER', 0))  # every so many looks the top view is read a little differently
HUGE = bool(os.environ.get('HUGE'))  # the whole-board scan instead of the two views
class F(t.Fake):
    def look(s, low=None, unlike=None):
        s.looks += 1
        if low is not None: f = 13 if low else 0; s.scrolls += f != s.first; s.first = f
        rows = s.L.show(s.first, 13 if not s.first else 12)
        if FLICKER and not s.first and len(rows) > 12 and s.looks % FLICKER == 0:  # row 12 shows only in part: pads there are read one time and not the next
            rows[12] = [-2 if 10 < v < 20 else v for v in rows[12]]
            i = next((c for c, v in enumerate(rows[11]) if 10 < v < 20), None)
            if i is not None: rows[11][i] -= 10
        return ([] if not s.L.left() else rows), 0, t.Pic(s.L, s.first)
    def tap(s, spots, extra=None):
        for x, y in spots:
            c = int(round((y - n.Y0) / n.DY)) + s.first, int(round((x - n.X0) / n.DX))
            if s.sel is None: s.sel = c; continue
            if s.sel == c: s.sel = None; continue
            q = s.sel, c
            ok = {frozenset(z) for z in p.pairs(s.L.show())}
            if not s.synced and any(r < len(s.L.b) and id(s.L.b[r][k]) in s.lock for r, k in q): s.miss += 1; s.sel = None; continue
            s.sel = None
            if frozenset(q) in ok: s.L.match(q); s.m += 1
            else: s.miss += 1
    def spot(s, r, c, k, down, o): return n.X0 + n.DX * c, n.Y0 + n.DY * (r - k if down else r)
    def tall(s): return 13
    def finish_huge(s): return n.Player.finish_huge(s) if HUGE else print('handed over') or 0
def survey(s, down=True):
    got = t.survey(s, down)
    if got and FLICKER and s.SC % FLICKER == 0:
        rows = got[0]; i = next(((r, c) for r in range(10, len(rows)) for c, v in enumerate(rows[r]) if 10 < v < 20), None)
        if i: rows[i[0]][i[1]] -= 10
    return got
def joined(s, top, low, down=True):
    return ((top[0][:13] + low[0], 13) if top[0] and low[0] and top[2].first == 0 and low[2].first == 13 else (None, 0))
if __name__ == '__main__':
    if HUGE: n.Player.survey = survey; n.Player.go = t.go; F.tall = n.Player.tall
    n.Player.joined = joined; n.Player.edge = lambda s, v: v; n.OFFER = 0
    count = int(sys.argv[1]); tot = []
    for seed in range(count):
        rng = random.Random(seed); L = sim.Level(seed); b = [list(r) for r in B]
        if seed:
            at = [(r, c) for r in range(14) for c in range(9) if 0 < b[r][c] < 20 and (r, c) not in ((5, 1), (6, 1))]; v = [b[r][c] for r, c in at]; rng.shuffle(v)
            for (r, c), x in zip(at, v): b[r][c] = x
        L.b = [[[x, rng.randrange(1, 5)] for x in r] for r in b]; L.slimes = 1; L.age = 0
        f = F(L); f.huge = HUGE; f.lock = [id(q) for r, c in ((5, 1), (6, 1)) for q in [L.b[r][c]]] + ([id(q) for r in L.b for q in r] if os.environ.get('ALL') else []); f.keep = [q for r in L.b for q in r]; log = io.StringIO(); d = 0
        with contextlib.redirect_stdout(log): d = f.finish()
        w = log.getvalue()
        if os.environ.get('LOG'): print(w[:int(os.environ['LOG'])])
        tot.append(w.count('HUGE: ' if HUGE else 'FINISH: ')); print('seed', seed, 'looks', w.count('HUGE: ' if HUGE else 'FINISH: '), 'matches', f.m, 'refused', f.miss, 'restarts', f.synced, 'end:', 'handed over' if 'handed over' in w and L.left() else 'won' if not L.left() else '%d goals, %d pairs' % (L.left(), len(p.pairs(L.show()))))
    print('looks over 30:', sum(x > 30 for x in tot), 'of', count)
