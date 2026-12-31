"""Levels with blue slimes (like 401): each one freezes the numbers beside or diagonal to it when it lands.
    python nm_lab/coldsim.py <first> <count> <how> <think> [rows] [slimes]
how: old = 2 matches a look, nothing known about hopping; plain = as the bot plays; new needs a solver that models the ice (stars 4 to 6), not in the repo."""
import os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..')]
from concurrent.futures import ProcessPoolExecutor
import planner as p
from sim import digit
def freeze(b, g):
    f = [(r, c) for r, row in enumerate(b) for c, v in enumerate(row) if 0 < v < 10]
    if not f: return
    r, c = g.choice(f); b[r][c] += 20; cross = g.random() < .5
    for y in range(max(r - 1, 0), min(r + 2, len(b))):
        for x in range(max(c - 1, 0), min(c + 2, 9)):
            if (y != r and x != c if cross else (y != r) != (x != c)) and 0 < b[y][x] < 10: b[y][x] = -10 - b[y][x]
def play(job):
    seed, how, think, rows, slimes = job; g = random.Random(seed); random.seed(seed)
    b = [[digit(g) for _ in range(9)] for _ in range(rows)]
    for r, c in g.sample([(r, c) for r in range(rows) for c in range(9)], rows): b[r][c] += 10
    freeze(b, g); age = moves = 0; grass = lambda: sum(10 < v < 20 for row in b for v in row)
    p.COLD[0] = how[:3] == 'new'
    code = {'new': 600, 'new2': 600, 'plain': 0, 'old': 0}[how]; most = 2 if how in ('old', 'new2') else 5; aged = how != 'old'
    while slimes > 0 or grass():
        if not p.pairs(b): break
        p.SLIMES = max(slimes, 0) + (code + 1000 * age * aged) if slimes > 0 else 0
        if slimes <= 0: p.COLD[0] = False; b = [[v % 10 if 20 < v < 30 else v for v in row] for row in b]
        got = p.SOLVER.ask(b, think, max(1, min(most, 5 - age))); todo = got[3] if got and got[3] else p.pairs(b)[:1]
        for q in todo:
            if q not in p.pairs(b): break
            hit = slimes > 0 and any(20 < b[r][c] < 30 for r, c in q); n = sum(any(r) for r in b)
            b = [r for r in p.after(b, q) if any(r)]; moves += 1; age += 1
            if slimes > 0 and (hit or age >= 5):
                b = [[v % 10 if 20 < v < 30 else v for v in row] for row in b]; age = 0; slimes -= hit
                if slimes: freeze(b, g)
                break
            if len(b) < n: break
            if slimes <= 0 and not grass(): break
    return slimes <= 0 and not grass(), moves, slimes
if __name__ == '__main__':
    a, n, how, think = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], float(sys.argv[4]); rows, slimes = (list(map(int, sys.argv[5:])) + [9, 3][len(sys.argv) - 5:])[:2]
    with ProcessPoolExecutor(4) as ex: r = list(ex.map(play, [(s, how, think, rows, slimes) for s in range(a, a + n)]))
    print(how, think, rows, 'rows', slimes, 'slimes: won %d of %d, matches %.0f, slimes left when lost %.1f' % (sum(x[0] for x in r), n, sum(x[1] for x in r) / n, sum(x[2] for x in r if not x[0]) / max(1, sum(not x[0] for x in r))), flush=True)
