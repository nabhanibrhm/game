"""Checks planner.py: its rules against the old code and the simulator, and its answers. python check.py"""
import random, time, planner as p, planner_old as o, sim
n = same = 0
for s in range(150):  # pairs() and after() on boards from start to end
    L = sim.Level(s); random.seed(s)
    while True:
        b = L.show(); q = p.pairs(b)
        assert sorted(q) == sorted(o.pairs(b))
        if not q: break
        x = random.choice(q); a = p.after(b, x); rows = len(L.b)
        L.slimes = 0  # no moving slimes here
        L.match(x)
        t = L.show(0, len(a))
        assert all(u == v or u == -4 or (u > 30 and v > 30) or (u < 40 and v < 40 and u > 30) for m, k in zip(a, t) for u, v in zip(m, k)), (s, x)
        if p.empties(b, x) != (len(L.b) < rows): same += 1
        n += 1
print(n, 'matches agree; row-goes-away flag differed', same, 'times')
full = won = 0
for s in range(120):  # late boards without luck: the line must finish the level
    rng = random.Random(s)
    b = [[0 if rng.random() < .5 else sim.digit(rng) + 10 * (rng.random() < .2) for _ in range(9)] for _ in range(9)]
    b = [r for r in b if any(r)]
    b += [[0] * 9] * (12 - len(b))
    line = p.solve(b, .03); full += 1
    if line:
        won += 1
        for x, q in line:
            assert x == b and q in p.pairs(b)
            b = p.after(b, q)
        assert p.goals(b) == 0
print(full, 'lucky-free boards,', won, 'solved, every line valid to the end')
for s in range(200):  # plan(): each pair valid when its turn comes, skip respected
    b = sim.Level(s).show(0, 12); skip = p.pairs(b)[::3]
    out, gone = p.plan(b, skip, 6, .01)
    for q in out:
        assert q in p.pairs(b) and q not in skip; b = p.after(b, q)
print('plan ok')
b = [[int(x) for x in open('case42.txt').read().split()[6:]][i * 9:i * 9 + 9] for i in range(12)]
print('level 42 board: playouts, wins in 3 s:', p.SOLVER.ask(b, 3, 6)[:2])
