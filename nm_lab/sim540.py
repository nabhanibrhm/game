"""Levels like 540: grass, blue slimes, green hats and ice mixed. python nm_lab/sim540.py <first> <count> <old|new> <think> [rows] [slimes] [hats] [grass]
old = as the bot read it until level 540 (slimes on grass and ice over grass unknown, a frosted 2 taken for a lotus), new = all read.
CODE=<folder> takes planner.py and the solver from there."""
import os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.environ.get('CODE') or os.path.join(HERE, '..'), HERE]
from concurrent.futures import ProcessPoolExecutor
import planner as p
DIG = (1, 2, 3, 4, 5, 6, 7, 8, 9); col = lambda d: min(d, 10 - d)
class L:
    def __init__(s, seed, rows, slimes, hats, grass):  # cell: [digit, layers of ice, grass, slime] or ['hat', wants] or ['rock']
        g = s.g = random.Random(seed); s.b = [[[g.choice(DIG), 0, 0, 0] for _ in range(9)] for _ in range(rows)]; s.slimes, s.age = slimes, 0
        at = [(r, c) for r in range(rows) for c in range(9)]; g.shuffle(at)
        for _ in range(hats): r, c = next(q for q in at if 0 < q[1] < 8 and 1 < q[0] < rows - 1); at.remove((r, c)); s.b[r][c] = ['hat', 8]
        for _ in range(6): r, c = at.pop(0); s.b[r][c] = ['rock']
        for r, c in at[:grass]: s.b[r][c][2] = 1
        for r, c in g.sample(at, 14): s.b[r][c][1] = g.choice((1, 2))
        if slimes: s.land()
    def land(s):
        b, g = s.b, s.g; f = [(r, c) for r, q in enumerate(b) for c, x in enumerate(q) if len(x) == 4 and x[0] and not x[1]]; s.age = 0
        if not f: return
        r, c = g.choice(f); b[r][c][3] = 1; cross = g.random() < .5
        for y in range(max(r - 1, 0), min(r + 2, len(b))):
            for x in range(max(c - 1, 0), min(c + 2, 9)):
                q = b[y][x]
                if (y != r and x != c if cross else (y != r) != (x != c)) and len(q) == 4 and q[0] and not q[1]: q[1] = g.choice((1, 2))
    def show(s, view):
        out = []
        for q in s.b:
            row = []
            for x in q:
                if x[0] == 'hat': v = p.HAT - x[1]
                elif x[0] == 'rock': v = -6
                elif not x[0]: v = 0
                elif x[3]: v = -2 if view == 'old' and x[2] else 20 + col(x[0])
                elif x[1]:
                    v = -10 * x[1] - col(x[0]) - 5 * x[2]
                    if view == 'old' and x[2]: v = -2 if x[1] == 1 else -20 - col(x[0]) if x[0] in (5, 8) else -3
                    elif view == 'old' and x[1] == 2 and x[0] == 2: v = -3
                else: v = col(x[0]) + 10 * x[2]
                row.append(v)
            out.append(row)
        return out
    def left(s): return s.slimes + sum(x[0] == 'hat' or len(x) == 4 and bool(x[0]) and x[2] for q in s.b for x in q)
    def match(s, pair):
        b, hit, full = s.b, False, 0
        for r, c in pair:
            for y in range(max(r - 1, 0), min(r + 2, len(b))):
                for x in range(max(c - 1, 0), min(c + 2, 9)):
                    q = b[y][x]
                    if q[0] == 'hat':
                        q[1] -= 1
                        if not q[1]: q[:] = [0, 0, 0, 0]; full += 1
                    elif len(q) == 4 and q[1]: q[1] -= 1
        for r, c in pair: hit |= bool(b[r][c][3]); b[r][c][:] = [0, 0, 0, 0]
        f = [x for q in b for x in q if len(x) == 4 and x[0] and not x[1] and not x[2]]
        for x in s.g.sample(f, min(5 * full, len(f))): x[2] = 1
        s.b = [q for q in b if any(x[0] for x in q)]; s.age += 1
        if s.slimes > 0 and (hit or s.age > 4):
            for q in s.b:
                for x in q:
                    if len(x) == 4: x[3] = 0
            s.slimes -= hit
            if s.slimes: s.land()
def play(job):
    seed, view, think, *size = job; random.seed(seed); s = L(seed, *size); looks = moves = 0; why = ''
    while s.left():
        b, true = s.show(view), p.pairs(s.show('new')); cold = s.slimes > 0
        if not true: why = 'no pairs'; break
        p.COLD[0] = cold; seen = any(20 < v < 30 for q in b for v in q); age = s.age if seen else 3; p.SLIMES = (s.slimes + 1000 * age) if cold else 3; looks += 1
        x = b if p.goals(b) else [[v + 10 if 0 < v < 10 else v for v in q] for q in b]
        got = p.SOLVER.ask(x, think if cold else min(think, float(os.environ.get('AFTER', .3))), max(1, 5 - age) if cold else 6); todo = got[3] if got and got[3] else p.pairs(b)[:1]
        if not todo: why = 'unread'; todo = true[:1]  # the bot would try around
        for q in todo:
            q = tuple(map(tuple, q))
            if q not in (t := p.pairs(s.show('new'))) and q[::-1] not in t: break
            n, k = len(s.b), s.slimes; s.match(q); moves += 1
            if len(s.b) < n or s.slimes < k or not s.left() or cold and not s.age: break
        else: continue
        if looks > 400: why = 'endless'; break
    return not s.left(), looks, moves, s.left(), why
if __name__ == '__main__':
    a, n, view, think = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], float(sys.argv[4]); size = list(map(int, sys.argv[5:])); size += [25, 4, 3, 46][len(size):]
    with ProcessPoolExecutor(3) as ex: r = list(ex.map(play, [(k, view, think, *size) for k in range(a, a + n)]))
    lost = [x[3] for x in r if not x[0]]; print('%s %s %s: won %d of %d, looks %.0f, matches %.0f, goals left when lost %.1f' % (view, think, size, sum(x[0] for x in r), n, sum(x[1] for x in r) / n, sum(x[2] for x in r) / n, sum(lost) / max(1, len(lost))), {w: sum(x[4] == w for x in r) for w in {x[4] for x in r}}, flush=True)
