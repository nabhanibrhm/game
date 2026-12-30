"""The planning functions of nummatch.py as they were on 2026-12-31, used when nmsolve cannot run."""
import os, random, time
COLS = 9
BLANK, ROCK, NONE, ICE, HIDDEN, FACE, WALL = 0, -1, -2, -3, -4, -5, -6
BATCH = int(os.environ.get('BATCH', '6'))

def pairs(b):
    """Every pair that can be matched: straight or diagonal with only blanks between, or next in reading order."""
    found, rows = [], len(b)
    for r in range(rows):
        for c in range(COLS):
            if b[r][c] < 1:
                continue
            i = r * COLS + c + 1  # reading order: a row's end is next to the start of the row below
            while i < rows * COLS and b[i // COLS][i % COLS] == BLANK:
                i += 1
            if i < rows * COLS and b[i // COLS][i % COLS] % 10 == b[r][c] % 10 and b[i // COLS][i % COLS] > 0:
                found.append(((r, c), (i // COLS, i % COLS)))
            for dr, dc in ((1, 0), (1, 1), (1, -1)):
                y, x = r + dr, c + dc
                while 0 <= x < COLS and y < rows and b[y][x] == BLANK:
                    y, x = y + dr, x + dc
                if 0 <= x < COLS and y < rows and b[y][x] > 0 and b[y][x] % 10 == b[r][c] % 10:
                    found.append(((r, c), (y, x)))
    return found

def freed(b, pair):
    """Blockers that open when this pair goes: all around both numbers."""
    near = {(r + i, c + j) for r, c in pair for i in (-1, 0, 1) for j in (-1, 0, 1) if 0 <= r + i < len(b) and 0 <= c + j < COLS}
    return sum({ROCK: 1, ICE: 0.8, NONE: 1.5}.get(b[r][c], 0) for r, c in near)

def gain(b, pair):
    return freed(b, pair) + sum(9 if b[r][c] > 30 else 15 if b[r][c] > 20 else 3 if b[r][c] > 10 else 0 for r, c in pair)

def choose(b, found):
    """The pair that collects most, counting the best pair it leaves for the next move."""
    def worth(pair):
        after = [row[:] for row in b]
        for r, c in pair:
            after[r][c] = BLANK
        return gain(b, pair) + 0.9 * max((gain(after, p) for p in pairs(after)), default=-1)
    best = max(found, key=lambda p: gain(b, p))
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

def plan(b, skip=(), most=BATCH):
    """Matches that can be tapped one after the other without looking again."""
    b, out, todo = [row[:] for row in b], [], []
    aim = any(v > 10 or v in (ROCK, ICE, NONE) for row in b for v in row)  # False if the goal is unknown
    while len(out) < most:
        found = [p for p in pairs(b) if p not in skip]
        if out:  # late taps must not land where the "watch video" button shows up after a win
            found = [p for p in found if max(r for r, c in p) < 9]
        cells = [(r, c) for r in range(len(b)) for c in range(COLS)]
        left = [(r, c) for r, c in cells if b[r][c] > 10 or b[r][c] in (ROCK, ICE, NONE)]
        if not found or (aim and not left and not todo):
            break
        slimes = [(r, c) for r, c in left if 20 < b[r][c] < 30] or [(r, c) for r, c in left if b[r][c] > 30]
        if todo and todo[0] in found:
            best = todo.pop(0)
        else:
            best = max(found, key=lambda p: gain(b, p))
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

def after(b, pair):
    """The board once this pair is gone, with empty rows closed up."""
    b = [row[:] for row in b]
    for r, c in pair:
        for i in range(max(r - 1, 0), min(r + 2, len(b))):
            for j in range(max(c - 1, 0), min(c + 2, COLS)):
                if b[i][j] in (ROCK, ICE):
                    b[i][j] = HIDDEN
                elif b[i][j] == NONE:
                    b[i][j] = BLANK
    for r, c in pair:
        b[r][c] = b[r][c] // 30 * 30 - 30 + random.choice((1, 1, 2, 2, 3, 3, 4, 4, 5)) if b[r][c] > 60 else BLANK
    if any(not any(b[r]) for r, c in pair):
        full = [row for row in b if any(row)]
        b = full + [[BLANK] * COLS for _ in range(len(b) - len(full))]
    return b

def goals(b):
    return sum(v > 10 or v in (ROCK, ICE, NONE) for row in b for v in row)

def solve(b, seconds):
    """Plays the rest of the level in memory, over and over with some luck, and returns the shortest line that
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
                    cells = [(r, c) for r, row in enumerate(now) for c, v in enumerate(row) if v > 10]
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
