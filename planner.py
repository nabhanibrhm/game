"""Picks matches for Number Match (board codes as in nummatch.py). The thinking is done by nmsolve, a C program that
plays the level to its end in memory thousands of times. It is started once and answers over a pipe; a library loaded
with ctypes would need a 64-bit compiler, and the one on the Windows laptop (MinGW) is 32-bit. It is built when missing:
    Windows:     gcc -std=gnu99 -O3 -ffast-math -march=core2 -mfpmath=sse -static -o nmsolve.exe nmsolve.c
    Linux, WSL:  gcc -std=gnu99 -O3 -ffast-math -o nmsolve nmsolve.c -lm
Without a compiler the slower planning in Python at the end of this file is used."""
import os, random, shutil, subprocess, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
COLS = 9
BLANK, ROCK, NONE, ICE, HIDDEN, FACE, WALL = 0, -1, -2, -3, -4, -5, -6
# -10 * layers - number: ice with a number that shines through. Each number matched next to it takes a layer away. 5 less: there is
# grass under it, so it stays a goal once it is open.
MAGIC = -110  # MAGIC - n is a blue hat (from level 651) that wants n more. When it is full it goes, and three numbers somewhere freeze
HAT = -100  # HAT - n is a green hat that wants n more numbers next to it. Then it goes, and throws grass on the board
RING = 120  # plus 1 to 5: a number in a ring, which gets a new number each time it is matched
BATCH = int(os.environ.get('BATCH', '6'))
THINK = float(os.environ.get('THINK', '0.15'))  # seconds for one plan
COLD = [False]  # a blue slime is wanted: the ice around it is no goal then
SLIMES = 3  # slimes taken to be still to come: the board shows only one at a time
KNOBS = []  # for tuning, see the P_ values in nmsolve.c

class Solver:
    """The running C program. ok is False when it cannot be used."""
    def __init__(self):
        self.exe = os.environ.get('NMSOLVE') or os.path.join(HERE, 'nmsolve.exe' if os.name == 'nt' else 'nmsolve')
        self.p, self.lock, self.ok = None, threading.Lock(), True
        source = os.path.join(HERE, 'nmsolve.c')
        if not os.path.exists(self.exe) or os.path.exists(source) and os.path.getmtime(source) > os.path.getmtime(self.exe) + 60:
            gcc = shutil.which('gcc')
            extra = ['-march=core2', '-mfpmath=sse', '-static'] if os.name == 'nt' else []
            built = bool(gcc) and subprocess.run([gcc, '-std=gnu99', '-O3', '-ffast-math'] + extra +
                                                   ['-o', self.exe, os.path.join(HERE, 'nmsolve.c'), '-lm']).returncode == 0
            self.ok = built or os.path.exists(self.exe)

    def ask(self, b, seconds, most, skip=()):
        """run(), and once more with the hats as walls and only the numbers next to them as goals if no sure way to fill them is seen."""
        got = self.run(b, seconds, most, skip)
        if got and not got[2] and any(v < HAT for row in b for v in row):
            got = self.run(hats_first(b), seconds, most, skip) or got
            return got[0], 0, False, got[3][:most]  # its wins are not wins
        return got

    def run(self, b, seconds, most, skip=()):
        """(playouts, wins, whether the matches surely finish the level, matches), or None if the program fails."""
        ask = [int(seconds * 1000), most, SLIMES, random.randrange(1, 1 << 30), len(b), len(skip)]
        ask += [x for pair in skip for cell in pair for x in cell] + [v for row in b for v in row]
        with self.lock:
            for _ in range(2):  # start it again once if it died
                try:
                    if not self.p or self.p.poll() is not None:
                        self.p = subprocess.Popen([self.exe] + [str(k) for k in KNOBS], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                                  creationflags=0x08000000 if os.name == 'nt' else 0)  # no window
                    self.p.stdin.write((' '.join(map(str, ask)) + '\n').encode())
                    self.p.stdin.flush()
                    got = list(map(int, self.p.stdout.readline().split()))
                    games, wins, sure, n = got[:4]
                    return games, wins, bool(sure), [((got[i], got[i + 1]), (got[i + 2], got[i + 3])) for i in range(4, 4 + 4 * n, 4)]
                except (OSError, ValueError):
                    if self.p:
                        self.p.kill()
                    self.p = None
        self.ok = False

def hats_first(b):
    b, hats = [row[:] for row in b], [(r, c) for r, row in enumerate(b) for c, v in enumerate(row) if v < HAT]
    b = [[v - 10 if 10 < v < 20 else v for v in row] for row in b]
    for r, c in hats:
        b[r][c] = WALL
        for y in range(max(r - 1, 0), min(r + 2, len(b))):
            for x in range(max(c - 1, 0), min(c + 2, COLS)):
                if 0 < b[y][x] < 10:
                    b[y][x] += 10
    return b if goals(b) else [[v + 10 if 0 < v < 10 else v for v in row] for row in b]

SOLVER = Solver()
LUCK = [0.0]  # only without the C program: rises with each lost try, so that the next one differs
LAST = []  # the last board for which solve() saw no win, and the answer for it

def pairs(b):
    """Every pair that can be matched: straight or diagonal with only blanks between, or next in reading order."""
    flat, n, found = [v for row in b for v in row], len(b) * COLS, []
    for i, v in enumerate(flat):
        if v < 1:
            continue
        c = i % COLS
        for step, room in ((1, n), (COLS, n), (COLS + 1, COLS - 1 - c), (COLS - 1, c)):
            j = i + step
            while room and j < n and not flat[j]:
                j += step
                room -= 1
            if room > 0 and j < n and flat[j] > 0 and flat[j] % 10 == v % 10:
                found.append(((i // COLS, c), (j // COLS, j % COLS)))
    return found

def around(b, pair):
    return {(y, x) for r, c in pair for y in range(max(r - 1, 0), min(r + 2, len(b))) for x in range(max(c - 1, 0), min(c + 2, COLS))}

def after(b, pair):
    """The board once this pair is gone, with empty rows closed up."""
    b = [row[:] for row in b]
    cells = around(b, pair)
    for r, c in cells:
        if b[r][c] in (ROCK, ICE):
            b[r][c] = HIDDEN
        elif b[r][c] == NONE:
            b[r][c] = BLANK
        elif b[r][c] < MAGIC:
            b[r][c] += sum(max(abs(y - r), abs(x - c)) < 2 for y, x in pair)
            if b[r][c] >= MAGIC:
                b[r][c] = BLANK
        elif b[r][c] < HAT:
            b[r][c] += sum(max(abs(y - r), abs(x - c)) < 2 for y, x in pair)
            if b[r][c] >= HAT:
                b[r][c] = BLANK
        elif b[r][c] < -10:
            for y, x in pair:
                if max(abs(y - r), abs(x - c)) < 2 and b[r][c] < -10:
                    b[r][c] = b[r][c] + 10 if b[r][c] < -20 else -10 - b[r][c] if b[r][c] > -16 else -5 - b[r][c]
    for r, c in pair:
        b[r][c] = (RING if b[r][c] > RING else b[r][c] // 30 * 30 - 30) + random.choice((1, 1, 2, 2, 3, 3, 4, 4, 5)) if b[r][c] > 60 else BLANK
    gone = {r for r, c in cells if not any(b[r])}
    return [row for r, row in enumerate(b) if r not in gone] + [[BLANK] * COLS for _ in gone]

def goals(b):
    return sum(10 < v < RING or v in (ROCK, ICE, NONE) or v < HAT or HAT < v < -10 and -v % 10 in (6, 7, 8, 9, 0) for row in b for v in row)

def empties(b, pair):
    """Whether a row may go away with this pair: those below move up then."""
    cells = around(b, pair)
    goes = {(r, c) for r, c in cells if b[r][c] == NONE or HAT - 3 < b[r][c] < HAT or MAGIC - 3 < b[r][c] < MAGIC} | {(r, c) for r, c in pair if b[r][c] < 60}
    return any(any(b[r]) and all((r, c) in goes or not b[r][c] for c in range(COLS)) for r in {r for r, c in cells})

def freezes(b, pair):
    """Whether this pair fills a blue hat: then some numbers freeze, and the board has to be looked at again."""
    return any(b[r][c] < MAGIC and b[r][c] + sum(max(abs(y - r), abs(x - c)) < 2 for y, x in pair) >= MAGIC for r, c in around(b, pair))

def plan(b, skip=(), most=BATCH, keep_off=frozenset(), seconds=None):
    """Matches that can be tapped one after the other without looking again, and whether a row goes away with the last."""
    if keep_off:  # cells not to tap now
        skip = set(skip) | {p for p in pairs(b) if keep_off & set(p)}
    if not skip and most <= BATCH and LAST[:1] == [b]:
        got = LAST[1]  # solve() has just thought about this board and seen no win: do not think twice
    else:
        got = SOLVER.ask(b, THINK if seconds is None else seconds, most, skip) if SOLVER.ok and goals(b) and len(b) <= 30 else None
    if not got:
        return greedy_plan(b, skip, most, keep_off)
    out = []
    for pair in got[3][:most]:
        if keep_off & set(pair) or out and max(r for r, c in pair) >= 9:
            break  # late taps must not land where the "watch video" button shows up after a win
        out.append(pair)
        if empties(b, pair):
            return out, True
        if freezes(b, pair):
            break
        b = after(b, pair)
    return (out, False) if out else greedy_plan(b, skip, most, keep_off)

def solve(b, seconds):
    """The best matches found, as [(board, pair), ...]: all that finish the level if nothing is left to luck, else those
    before the next look at the board. None if no way to win was seen."""
    if not SOLVER.ok or len(b) > 30:
        return python_solve(b, seconds)
    got = SOLVER.ask(b, seconds, BATCH)
    LAST[:] = [b, got] if got and not got[1] and not got[2] else []
    if not got or not got[1] and not got[2]:  # got[2]: with green hats it is the way to fill them
        return None
    line = []
    for pair in got[3]:
        line.append((b, pair))
        if freezes(b, pair):
            break
        b = after(b, pair)
    return line

def turns(pair, top, k, down):
    """(scrolls, view after it) for a pair on a board of which rows < top show in the top view and rows >= k in the bottom one."""
    for d in (down, not down):
        if all(r >= k if d else r < top for r, c in pair):
            return int(d != down), d
    return (1, not down) if any(r >= k if down else r < top for r, c in pair) else (2, down)

def regroup(line, top, k, down):
    """The same matches in the order that scrolls least, up to the first that may empty a row (rows move up then)."""
    n = next((i for i, (b, pair) in enumerate(line) if empties(b, pair)), len(line))
    cells = [q for _, pair in line[:n] for q in pair]
    if n < 2 or len(set(cells)) < len(cells):  # a number used twice: keep the order
        return line
    best, steps = [None, None], [0]
    def go(b, left, cost, view, out):
        steps[0] += 1
        if steps[0] > 400 or best[0] is not None and cost >= best[0]:  # a long line has too many orders to try them all
            return
        if not left:
            if n < len(line):
                if line[n][1] not in pairs(b) or b != line[n][0]:
                    return
                cost += turns(line[n][1], top, k, view)[0]
            if best[0] is None or cost < best[0]:
                best[:] = cost, out
            return
        can = set(pairs(b))
        for t, i in sorted((turns(line[i][1], top, k, view), i) for i in left):
            if line[i][1] in can and not empties(b, line[i][1]):
                go(after(b, line[i][1]), [j for j in left if j != i], cost + t[0], t[1], out + [(b, line[i][1])])
    go(line[0][0], list(range(n)), 0, down, [])
    return best[1] + line[n:] if best[1] else line

# Planning in Python only, as it was in nummatch.py

def freed(b, pair):
    """Blockers that open when this pair goes: all around both numbers."""
    near = {(r + i, c + j) for r, c in pair for i in (-1, 0, 1) for j in (-1, 0, 1) if 0 <= r + i < len(b) and 0 <= c + j < COLS}
    return sum({ROCK: 1, ICE: 0.8, NONE: 1.5}.get(b[r][c], 0.8 if b[r][c] < -10 else 0) for r, c in near)

def gain(b, pair):
    return freed(b, pair) + sum(0 if b[r][c] > RING else 9 if b[r][c] > 30 else 15 if b[r][c] > 20 else 3 if b[r][c] > 10 else 0 for r, c in pair)

def choose(b, found):
    """The pair that collects most, counting the best pair it leaves for the next move."""
    def worth(pair):
        after = [row[:] for row in b]
        for r, c in pair:
            after[r][c] = BLANK
        return gain(b, pair) + 0.9 * max((gain(after, p) for p in pairs(after)), default=-1) + LUCK[0] * random.random()
    best = max(found, key=lambda p: gain(b, p) + LUCK[0] * random.random())
    slime = any(20 < v < 30 for row in b for v in row)
    return best if gain(b, best) > (14 if slime else 0) else max(found, key=worth)

DIRS = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if (i, j) != (0, 0) and i] + [(0, 1), (0, -1)]

def route(b, found, targets):
    """The shortest list of matches that ends with one on a target cell: first those that clear its way to a partner."""
    of = {}
    for p in found:
        for cell in p:
            of.setdefault(cell, []).append(p)
    best, rows = None, len(b)
    for t in targets:
        for dr, dc in DIRS:
            r, c = t
            block = []
            while len(block) <= 2:
                r, c = r + dr, c + dc
                if not dr:  # reading order goes on in the next row
                    r, c = r + (c == COLS) - (c < 0), c % COLS
                if not (0 <= r < rows and 0 <= c < COLS) or b[r][c] < 0:
                    break
                if b[r][c] == BLANK:
                    continue
                if b[r][c] % 10 == b[t[0]][t[1]] % 10:
                    ends = {t, (r, c)}
                    steps, used = [], set()
                    for x in block:
                        if x in used:
                            continue
                        free = [p for p in of.get(x, []) if not ends & set(p) and not used & set(p)]
                        if not free:
                            break
                        q = max(free, key=lambda p: (sum(y in block for y in p), gain(b, p)))
                        steps.append(q)
                        used |= set(q)
                    else:
                        if best is None or len(steps) + 1 < len(best):
                            best = steps + [tuple(sorted(ends))]
                block.append((r, c))
    return best

def greedy_plan(b, skip=(), most=BATCH, keep_off=frozenset()):
    """Matches that can be tapped one after the other without looking again."""
    b, out, todo = [row[:] for row in b], [], []
    aim = any(10 < v < RING or v in (ROCK, ICE, NONE) for row in b for v in row)  # False if the goal is unknown
    while len(out) < most:
        found = [p for p in pairs(b) if p not in skip and not keep_off & set(p)]
        if out:  # late taps must not land where the "watch video" button shows up after a win
            found = [p for p in found if max(r for r, c in p) < 9]
        cells = [(r, c) for r in range(len(b)) for c in range(COLS)]
        left = [(r, c) for r, c in cells if 10 < b[r][c] < RING or b[r][c] in (ROCK, ICE, NONE)]
        if not found or (aim and not left and not todo):
            break
        slimes = [(r, c) for r, c in left if 20 < b[r][c] < 30] or [(r, c) for r, c in left if b[r][c] > 30]
        if todo and todo[0] in found:
            best = todo.pop(0)
        else:
            best = max(found, key=lambda p: gain(b, p) + LUCK[0] * random.random())
            need = slimes if slimes and gain(b, best) < 9 else [] if gain(b, best) else \
                [(r, c) for r, c in left if b[r][c] > 0] or \
                [(r, c) for r, c in cells if b[r][c] > 0 and any(b[y][x] in (ROCK, ICE, NONE) for y in range(max(r - 1, 0), min(r + 2, len(b)))
                                                                 for x in range(max(c - 1, 0), min(c + 2, COLS)))]
            todo = route(b, found, need) or []
            if todo and todo[0] in found:
                best = todo.pop(0)
            else:
                todo = []
                best = choose(b, found)
        out.append(best)
        for r, c in best:
            for i in range(max(r - 1, 0), min(r + 2, len(b))):
                for j in range(max(c - 1, 0), min(c + 2, COLS)):
                    if b[i][j] in (ROCK, ICE, NONE):
                        b[i][j] = HIDDEN
        for r, c in best:
            b[r][c] = HIDDEN if b[r][c] > 60 else BLANK
        if any(not any(b[r]) for r, c in best):
            return out, True  # an empty row goes away and moves the rows below: look again
    return out, False

def python_solve(b, seconds):
    """solve without the C program. Plays the rest of the level in memory, over and over with some luck, and returns the shortest line that
    collects everything as [(board, pair), ...], or None."""
    end, best = time.time() + seconds, None
    luck = any(v > 60 for row in b for v in row)  # boxes bring numbers nobody knows yet
    tally = {}
    while time.time() < end:
        now, line, todo = b, [], []
        while goals(now):
            if best and not luck and len(line) + 1 >= len(best):
                break
            found = pairs(now)
            if not found:
                break
            if todo and todo[0] in found:
                pick = todo.pop(0)
            else:
                todo = []
                worth = [(gain(now, p) * random.uniform(0.6, 1.4), p) for p in found]
                top, pick = max(worth)
                if top <= 0 or random.random() < 0.1:
                    cells = [(r, c) for r, row in enumerate(now) for c, v in enumerate(row) if 10 < v < RING]
                    random.shuffle(cells)
                    todo = route(now, found, cells[:4]) or []
                    pick = todo.pop(0) if todo and todo[0] in found else random.choice(found)
            line.append((now, pick))
            new = after(now, pick)
            if new[pick[0][0]] != now[pick[0][0]] and todo and any(not any(new[r]) for r, c in pick):
                todo = []
            now = new
        won = not goals(now)
        if luck and line:
            t = tally.setdefault(line[0][1], [0, 0, line])
            t[0], t[1] = t[0] + won, t[1] + 1
            if won:
                t[2] = line
        elif won and (best is None or len(line) < len(best)):
            best = line
    if luck and tally:
        t = max(tally.values(), key=lambda t: (t[0] + 0.3) / (t[1] + 1.5))
        return t[2][:1] if t[0] else None  # one match, then look at the new numbers
    return best
