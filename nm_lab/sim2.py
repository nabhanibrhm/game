"""Made-up levels like 330 to 348, played on the whole board without hammers and bombs.
    python nm_lab/sim2.py <kind> <first> <count> <how> [think] [P_ values of nmsolve.c, in order]
kind: hat (4 to 6 green hats), ring (the same with 6 rings), flower (with 34 lotus flowers, like level 350), slime (6 or 7 without starfish), star (8 slimes with starfish), lotus.
how: old = hats as walls, no word about starfish (as until level 346; NMSOLVE=<an old solver>), new = as now.
UNDER=0: the numbers under starfish are hidden, as on the phone. AGE=1: tells the solver how long the slime has been there.
Knobs go to the worker processes through KNOBS. If a run is cut off by a time limit, it ends with BrokenProcessPool."""
import os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..')]
from concurrent.futures import ProcessPoolExecutor
import planner as p
from sim import digit
p.KNOBS += os.environ.get('KNOBS', '').split()
C = 9
class Level:
    def __init__(self, kind, seed):
        g = self.g = random.Random(seed); self.kind = kind
        self.first = kind
        if kind == 'ring': kind = 'hat'; ring = 1
        else: ring = 0
        many = kind == 'flower'; kind = 'hat' if many else kind
        self.rows = {'hat': g.randint(17, 20), 'slime': g.randint(19, 21), 'star': 20, 'lotus': g.randint(21, 24)}[kind]
        n = self.rows * C; self.stars = kind == 'star'; kind = 'slime' if self.stars else kind
        self.b = [[[digit(g), 0, 0] for _ in range(C)] for _ in range(self.rows)]  # number, layers of ice (or 9: a lotus), kind of goal
        spots = g.sample([(r, c) for r in range(self.rows) for c in range(C)], n); low = [q for q in spots if q[0] >= 3]
        def some(k, where=None):
            out = []
            for q in list(where or spots):
                if len(out) < k and q in free: out.append(q); free.discard(q)
            return out
        free = set(spots); self.slimes = 0
        for r, c in some(g.randint(4, 7), low): self.b[r][c] = [-6, 0, 0]
        if kind == 'hat':
            for r, c in some(g.randint(4, 6), [q for q in low if 0 < q[1] < 8 and q[0] < self.rows - 1]):
                k = sum(self.b[y][x][0] > 0 for y in range(r - 1, r + 2) for x in range(c - 1, c + 2)) - 1
                self.b[r][c] = [-108 if k > 7 else -100 - max(k, 3), 0, 0]
        for r, c in some(6 if ring else 0): self.b[r][c][2] = 3  # rings
        for r, c in some({'hat': 20, 'slime': 20, 'lotus': 26}[kind], low): self.b[r][c][1] = g.choice((1, 2, 2, 3))
        for r, c in some({'hat': 34 if many else 0, 'slime': g.choice((0, 25)), 'lotus': 36}[kind], low): self.b[r][c][1:] = [9, 1]
        for r, c in some({'hat': 30 if many else 45, 'slime': 32, 'lotus': 36}[kind], low): self.b[r][c][2] = 1
        for r, c in some(g.choice((8, 14))): self.b[r][c][2] = 1  # crowned
        self.age = 0
        if kind == 'slime': self.slimes = 8 if self.stars else g.randint(6, 7); self.slime()
    def slime(self):
        f = [q for row in self.b for q in row if 0 < q[0] < 10 and not q[1] and not q[2]]
        self.age = 0; self.pattern = g.randint(1, 2) if (g := self.g) and self.stars else 0  # starfish: 1 diagonal, 2 straight
        if f: self.g.choice(f)[2] = 2
    def code(self, q):
        v, ice, goal = q
        return -3 if ice == 9 else -10 * ice - v if ice else 120 + v if goal == 3 else v + 10 * goal if v > 0 else v
    def show(self, true=False):
        s = [[self.code(q) for q in row] for row in self.b]
        for r, row in enumerate(self.b) if self.stars and not true else ():
            for c, q in enumerate(row):
                if q[2] == 2:
                    for y in (r - 1, r, r + 1):
                        for x in (c - 1, c, c + 1):
                            if (y != r and x != c if self.pattern == 1 else (y != r) != (x != c)) and 0 <= y < len(s) and 0 <= x < C: s[y][x] = -4
        return s
    def left(self): return max(self.slimes, 0) + sum(q[2] == 1 or q[1] > 0 or q[0] < -99 for row in self.b for q in row)
    def match(self, pair):
        b, hit = self.b, False
        for r, c in pair:
            for y in range(max(r - 1, 0), min(r + 2, len(b))):
                for x in range(max(c - 1, 0), min(c + 2, C)):
                    q = b[y][x]
                    if q[1]: q[1] = 0 if q[1] == 9 else q[1] - 1
                    elif q[0] < -99:
                        q[0] += 1
                        if q[0] == -100:
                            q[0] = 0
                            f = [z for row in b for z in row if z[0] > 0 and not z[1] and not z[2] and not any(z is b[i][j] for i, j in pair)]
                            for z in self.g.sample(f, min(5, len(f))): z[2] = 1
        for r, c in pair: hit |= b[r][c][2] == 2; b[r][c][:] = [digit(self.g), 0, 3] if b[r][c][2] == 3 else [0, 0, 0]
        self.b = [row for row in b if any(q[0] or q[1] for q in row)]; self.age += 1
        if self.slimes:
            if hit:
                self.slimes -= 1
                if self.slimes: self.slime()
            elif self.age >= 5:
                for row in self.b:
                    for q in row:
                        if q[2] == 2: q[2] = 0
                self.slime()
        return len(self.b) < len(b)
def old_view(s):  # as read() did: only what is next to a green hat is a goal, the hats are walls
    hats = [(r, c) for r, row in enumerate(s) for c, v in enumerate(row) if v < -99]
    if hats:
        s = [[v - 10 if 10 < v < 20 else v for v in row] for row in s]
        for r, c in hats:
            s[r][c] = -6
            for y in range(max(r - 1, 0), min(r + 2, len(s))):
                for x in range(max(c - 1, 0), min(c + 2, C)):
                    if 0 < s[y][x] < 10: s[y][x] += 10
        if not p.goals(s): s = [[v + 10 if 0 < v < 10 else v for v in row] for row in s]
    return s
def play(job):
    kind, seed, how, think, note = job; random.seed(seed); L = Level(kind, seed); looks = moves = bad = 0; odds = []
    while L.left():
        see = L.show() if how == 'new' else old_view(L.show())
        if not p.pairs(see) or bad > 30: break
        p.SLIMES = (L.slimes or 3) + (100 * L.pattern + (1000 * min(L.age, 4) if os.environ.get('AGE') else 0) if how == 'new' and L.stars else 0); looks += 1
        got = p.SOLVER.ask(L.show(os.environ.get('UNDER') != '0') if how == 'new' and L.stars else see, think, 6)
        if note: odds.append((moves, got[1] / max(got[0], 1)))
        got = got or (1, 0, False, []); todo = got[3] or p.pairs(see)[:1]
        if L.slimes: todo = todo[:max(1, min(5 - L.age, next((i for i, q in enumerate(todo) if any(see[r][c] > 20 for r, c in q)), 9) + 1))]
        for q in todo[:6 if not got[2] else 99]:
            if q not in p.pairs(L.show()): bad += 1; break  # the game refuses it: look again
            moves += 1
            if L.match(q) or not L.left(): break
    return not L.left(), looks, moves, L.left(), odds, bad
def run(kind, a, n, how, think, note=False, procs=4):
    with ProcessPoolExecutor(procs) as ex: return list(ex.map(play, [(kind, s, how, think, note) for s in range(a, a + n)]))
if __name__ == '__main__':
    kind, a, n, how = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; think = float(sys.argv[5]) if len(sys.argv) > 5 else 0.15
    os.environ['KNOBS'] = ' '.join(sys.argv[6:])  # for the worker processes, which start afresh
    t = time.time(); r = run(kind, a, n, how, think); w = [x for x in r if x[0]]; m = lambda k, q: sum(x[k] for x in q) / max(len(q), 1)
    print('%-5s %s think %.2f %s: won %d of %d (%.0f%%), looks %.1f, matches %.0f, left when lost %.1f, refused %.1f, %.0f s' % (kind, how, think, ' '.join(sys.argv[6:]), len(w), n, 100 * len(w) / n, m(1, r), m(2, r), m(3, [x for x in r if not x[0]]), m(5, r), time.time() - t), flush=True)
