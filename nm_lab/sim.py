"""Plays made-up levels like the 30s and 40s of Number Match.  python sim.py old|new|open first count [procs]
old: nummatch.py's planning and its way of calling it. new: planner.py called the same way. open: planner.py asked for
every batch with the whole board (as if the caller remembered the rows out of view); taps stay within the 12 rows in view."""
import os, random, sys, time, statistics
sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # planner.py is one folder up
from concurrent.futures import ProcessPoolExecutor
import planner, planner_old
COLS = 9

def digit(rng): return rng.choice((1, 1, 2, 2, 3, 3, 4, 4, 5))

class Level:
    def __init__(self, seed):
        rng = self.rng = random.Random(seed)
        self.rows = rng.choice((12, 12, 13, 14, 15, 16, 18, 20))
        n = self.rows * COLS
        cells = [[digit(rng), 0] for _ in range(n)]  # what shows, and the number under stone or ice
        spots = rng.sample(range(n), n)
        size = self.rows / 14
        def some(k): return [spots.pop() for _ in range(int(round(k)))]
        for i in some(rng.randint(3, 5) * size): cells[i][0] = -6
        for i in some(rng.choice((0, 14, 20)) * size): cells[i][0] = -2
        for code, k in ((-3, rng.choice((0, 8, 12))), (-1, rng.choice((0, 0, 8)))):
            for i in some(k * size): cells[i] = [code, digit(rng)]
        self.slimes = 0
        if rng.random() < 0.6:
            for i in some(5): cells[i][0] += 90
        else:
            self.slimes = 5
        for i in some(rng.randint(28, 40) * min(size, 1.1)): cells[i][0] += 10
        self.b = [cells[r * COLS:r * COLS + COLS] for r in range(self.rows)]
        self.age = 0
        if self.slimes: self.slime()
    def slime(self):
        free = [q for row in self.b for q in row if 0 < q[0] < 10]
        if free: self.rng.choice(free)[0] += 20
        self.age = 0
        return bool(free)
    def show(self, first=0, rows=None):
        out = [[q[0] for q in row] for row in self.b[first:first + rows if rows else None]]
        return out + [[0] * COLS for _ in range((rows or 0) - len(out))]
    def match(self, pair):
        """Takes the pair away, True if rows moved."""
        b, hit = self.b, False
        for r, c in pair:
            for y in range(max(r - 1, 0), min(r + 2, len(b))):
                for x in range(max(c - 1, 0), min(c + 2, COLS)):
                    q = b[y][x]
                    if q[0] in (-1, -3): q[0] = q[1]
                    elif q[0] == -2: q[0] = 0
        for r, c in pair:
            q = b[r][c]
            hit |= 20 < q[0] < 30
            q[0] = q[0] // 30 * 30 - 30 + digit(self.rng) if q[0] > 60 else 0
        self.b = [row for row in b if any(q[0] for q in row)]
        if self.slimes:
            self.age += 1
            if hit:
                self.slimes -= 1
                if self.slimes: self.slime()
            elif self.age >= 5:
                for row in self.b:
                    for q in row:
                        if 20 < q[0] < 30: q[0] -= 20; self.slime(); break
                    else: continue
                    break
        return len(self.b) < len(b)
    def left(self): return self.slimes + sum(planner_old.goals([[v]]) for row in self.show() for v in row if not 20 < v < 30)

def play(job):
    kind, seed = job
    p = planner_old if kind == 'old' else planner
    random.seed(seed)
    L = Level(seed)
    first, moves, looks, scrolls, line, think = 0, 0, 0, 0, [], []
    tried = 0  # views without a match
    while L.left():
        whole = L.show()
        if not planner.pairs(whole): break
        first = max(0, min(first, len(L.b) - 12))
        t, looks = time.perf_counter(), looks + 1
        todo = []
        if kind == 'open':
            see = L.show()
            at = next((k for k, (x, _) in enumerate(line) if x == see), None)
            line = line[at:] if at is not None else planner.solve(see, planner.THINK) or []
            chain = [q for _, q in line[:2 if L.slimes else 6]] or planner.plan(see, (), 2 if L.slimes else 6)[0]
            think.append(time.perf_counter() - t)
            lo, hi = min(r for r, c in chain[0]), max(r for r, c in chain[0])
            for off in (first, max(0, min(lo, len(L.b) - 12)), 0):  # scroll only if the first pair is out of view
                if off <= lo and hi < off + 12: break
            scrolls += (off != first) + (hi - lo >= 12)
            first = off
            for k, q in enumerate(chain):
                if k and not all(off <= r < off + 9 for r, c in q): break
                todo.append(q)
        else:
            see = L.show(first, 12)
            over = first > 0 or any(see[-1])
            if not L.slimes and p.goals(see) and not over and sum(v > 0 for row in see for v in row) <= 75:
                at = next((k for k, (x, _) in enumerate(line) if x == see), None)
                line = line[at:] if at is not None else p.solve(see, 0.3 if any(v > 60 for row in see for v in row) else 0.15) or []
                for x, q in line[:6]:
                    if todo and max(r for r, c in q) >= 9: break
                    todo.append(q)
                    if planner.empties(x, q): break
            if not todo: todo = p.plan(see, (), 2 if L.slimes else 6)[0]
            think.append(time.perf_counter() - t)
            if over and (not todo or not L.slimes and not p.goals(see)) and tried < 2:
                first = 0 if first else 99
                tried += 1; scrolls += 1
                continue
            if not todo:  # the pair spans both views
                step = None if L.slimes else p.solve(whole, 0.3)
                todo = [step[0][1] if step else planner_old.choose(whole, planner.pairs(whole))]
                scrolls += 2
            else:
                todo = [((a + first, c), (d + first, e)) for (a, c), (d, e) in todo]
        tried = 0
        for q in todo:
            if q not in planner.pairs(L.show()): continue  # a tap that does nothing
            moves += 1
            if L.match(q) or not L.left(): break
    return not L.left(), moves, looks, scrolls, sum(think), max(think or [0]), L.left(), L.rows, seed

def report(name, res):
    won = [r for r in res if r[0]]
    m = lambda k, rs: sum(r[k] for r in rs) / max(len(rs), 1)
    print('%s: won %d of %d (%.0f%%), %.1f matches and %.1f looks a win, %.1f scrolls, %.0f ms a look, slowest %.0f ms, goals left when lost %s' % (
        name, len(won), len(res), 100 * len(won) / len(res), m(1, won), m(2, won), m(3, won), 1000 * sum(r[4] for r in res) / sum(r[2] for r in res),
        1000 * max(r[5] for r in res), sorted(r[6] for r in res if not r[0])), flush=True)

if __name__ == '__main__':
    kind, a, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    planner.KNOBS += [x for x in sys.argv[5:] if x != '-v']
    with ProcessPoolExecutor(int(sys.argv[4]) if len(sys.argv) > 4 else 3) as ex:
        res = list(ex.map(play, [(kind, s) for s in range(a, a + n)]))
    report(kind, res)
    if '-v' in sys.argv: print(res)
    import json
    with open('res_%s_%d.json' % (kind, a), 'w') as f: json.dump(res, f)
