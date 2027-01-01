"""Levels like 658 to 663: grass, a wanted number, 2 or 3 blue hats, rings and ice, no slimes, played with solve(), plan() and after() like finish_huge().
python nm_lab/simblue.py <first seed> <count> <old|new|last> [rows]. old: hats unknown, as before level 663. new: as the bot reads them. last: hats are walls
until nothing else is left. CODE=<folder> takes planner.py and the solver from there. A full hat freezes 3 numbers."""
import os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.environ.get('CODE') or os.path.join(HERE, '..'), HERE]
from concurrent.futures import ProcessPoolExecutor
import planner as p
col = lambda d: min(d, 10 - d)
class L:  # a cell: [digit, layers of ice, goal, ring], ['hat', wants] or ['rock']
    def __init__(s, seed, rows):
        g = s.g = random.Random(seed); k = s.k = g.randint(1, 9); s.b = [[[g.randint(1, 9), 0, 0, 0] for _ in range(9)] for _ in range(rows)]
        at = [(r, c) for r in range(rows) for c in range(9)]; g.shuffle(at); pop = lambda ok=lambda q: True: at.pop(next(i for i, q in enumerate(at) if ok(q)))
        for _ in range(g.choice((2, 3, 3))): r, c = pop(lambda q: 0 < q[1] < 8 and 1 < q[0] < rows - 1); s.b[r][c] = ['hat', 8]
        for _ in range(g.choice((0, 4, 6))): r, c = pop(); s.b[r][c][3] = 1
        for r, c in at[:36]: s.b[r][c][2] = 1
        for r, c in g.sample(at, 16): s.b[r][c][1] = g.choice((1, 1, 2))
        for q in s.b:
            for x in q:
                if x[0] == k and not x[3]: x[2] = 1
    def show(s, view='new'):
        other = any(len(x) == 4 and x[0] and x[2] for q in s.b for x in q)
        def v(x):
            if x[0] == 'hat': return -4 if view == 'old' else -6 if view == 'last' and other else -110 - x[1]
            if not x[0]: return 0
            if x[1]: return -10 * x[1] - col(x[0]) - 5 * x[2]
            return 120 + col(x[0]) if x[3] else col(x[0]) + 10 * x[2]
        return [[v(x) for x in q] for q in s.b]
    def left(s): return sum(x[0] == 'hat' or bool(x[0]) and bool(x[2]) for q in s.b for x in q)
    def match(s, pair):
        """Takes the pair away. True if the board has to be looked at again."""
        b, full = s.b, 0
        for r, c in pair:
            for y in range(max(r - 1, 0), min(r + 2, len(b))):
                for x in range(max(c - 1, 0), min(c + 2, 9)):
                    q = b[y][x]
                    if q[0] == 'hat':
                        q[1] -= 1
                        if not q[1]: q[:] = [0, 0, 0, 0]; full += 1
                    elif q[1]: q[1] -= 1
        ring = False
        for r, c in pair:
            if b[r][c][3]: b[r][c][0] = s.g.randint(1, 9); ring = True
            else: b[r][c][:] = [0, 0, 0, 0]
        f = [x for q in b for x in q if len(x) == 4 and x[0] and not x[1]]
        for x in s.g.sample(f, min(3 * full, len(f))): x[1] = 1
        n = len(b); s.b = [q for q in b if any(x[0] for x in q)]
        return full or ring or len(s.b) < n
def play(job):
    seed, view, rows = job; random.seed(seed); s = L(seed, rows); looks = moves = bad = 0
    while s.left() and looks < 300:
        true = p.pairs(s.show())
        if not true: break
        b = s.show(view); looks += 1; x = b if p.goals(b) else [[v + 10 if 0 < v < 10 else v for v in q] for q in b]
        line = [q for _, q in p.solve(x, .3) or []] or p.plan(x)[0]
        if not line: line = [random.choice(true)]
        for q in line:
            t = p.pairs(s.show())
            if q not in t and q[::-1] not in t: bad += 1; break
            moves += 1
            if s.match(q) or not s.left(): break
    return not s.left(), looks, moves, s.left(), sum(x[0] == 'hat' for q in s.b for x in q), bad
if __name__ == '__main__':
    a, n, view = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; rows = int(sys.argv[4]) if len(sys.argv) > 4 else 18
    with ProcessPoolExecutor(int(os.environ.get('JOBS', 3))) as ex: r = list(ex.map(play, [(k, view, rows) for k in range(a, a + n)]))
    print('%s%s %d rows: won %d of %d, looks %.1f, matches %.1f, lost tries: goals left %.1f, hats left %.1f, refused %d |' % (view, ' ' + os.environ['CODE'] if os.environ.get('CODE') else '', rows, sum(x[0] for x in r), n,
          sum(x[1] for x in r) / n, sum(x[2] for x in r) / n, sum(x[3] for x in r if not x[0]) / max(1, sum(not x[0] for x in r)), sum(x[4] for x in r if not x[0]) / max(1, sum(not x[0] for x in r)), sum(x[5] for x in r)), ''.join('01'[x[0]] for x in r))
