"""Levels with green hats through solve(), plan() and after() as the bot uses them. hattest.py <first seed> <count>"""
import os, sys, random; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')]
import sim2, planner as p
a, n = int(sys.argv[1]), int(sys.argv[2]); won = wrong = looks = 0
for seed in range(a, a + n):
    random.seed(seed); L = sim2.Level('hat', seed)
    while L.left() and p.pairs(L.show()):
        b = L.show(); looks += 1
        line = p.solve(b, .15) or [(None, q) for q in p.plan(b)[0]]
        for _, q in line:
            if q not in p.pairs(L.show()): wrong += 1; break
            x = p.after(L.show(), q); L.match(q); y = L.show(); x = [r for r in x if any(r)]
            if len(x) != len(y) or any(u != v and u != -4 and v != u + 10 for r, s in zip(x, y) for u, v in zip(r, s)): wrong += 1; break
            if not L.left(): break
    won += not L.left()
print('hat levels', n, 'won', won, 'looks a level %.1f' % (looks / n), 'model wrong', wrong)
