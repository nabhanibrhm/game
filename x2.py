"""X2 Puzzle player (com.unicostudio.x2number): read the board from a screenshot, tap one column.

    python x2.py [moves]     plays the game on screen until something it cannot read appears

Stops (saving s.png) on a game over screen, a popup or a new tile color.
`python x2.py color R G B value` teaches it a color.
"""
import gzip, json, math, os, subprocess, sys, time
from PIL import Image
from bot import ADB, Shell

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = 'com.unicostudio.x2number/com.unity3d.player.UnityPlayerActivity'
COLORS = os.path.join(HERE, 'x2.json')
Y0, H = 250, 1550
GRAB = 'screencap | tail -c +%d | head -c %d | gzip -1' % (16 + 1080 * Y0 * 4 + 1, 1080 * H * 4)
XS = [174, 356, 540, 724, 910]
YS = [344 + 184 * r for r in range(7)]
ROWS = len(YS)
EMPTY = (50, 56, 92)
CURRENT, NEXT = (488, 1616), (682, 1602)
SPAWN = [(2, .25), (4, .25), (8, .2), (16, .15), (32, .1), (64, .05)]  # guess, only for looking ahead

def dist(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))

# ---------- rules ----------
def merge_at(cols, c, r):
    """Merge the equal neighbours into the tile at (c, r). Returns points, or 0 if it has none."""
    v = cols[c][r]
    near = [(i, j) for i, j in ((c, r - 1), (c - 1, r), (c + 1, r), (c, r + 1))
            if 0 <= i < 5 and 0 <= j < len(cols[i]) and cols[i][j] == v]
    if not near:
        return 0
    new = v << len(near)
    cols[c][r] = new
    for i, j in sorted(near, key=lambda p: -p[1]):
        del cols[i][j]
    return new

def shoot(cols, c, v):
    """Board and points after shooting v into column c, or None if the column has no room."""
    if len(cols[c]) >= ROWS and cols[c][-1] != v:
        return None
    cols = [col[:] for col in cols]
    cols[c].append(v)
    r = len(cols[c]) - 1
    gained = merge_at(cols, c, r)
    if gained:
        if r and r - 1 < len(cols[c]) and cols[c][r - 1] == gained:
            r -= 1
        while True:
            for i in [c] + [i for i in range(5) if i != c]:
                got = next((g for g in (merge_at(cols, i, j) for j in range(len(cols[i])) if j < len(cols[i])) if g), 0)
                if got:
                    gained += got
                    break
            else:
                break
    return cols, gained

def value(cols):
    """How good a board is to play on."""
    s = 0.0
    for c, col in enumerate(cols):
        s -= 3 * len(col) + 0.35 * len(col) ** 2
        if len(col) >= ROWS:
            s -= 25
        elif len(col) == ROWS - 1:
            s -= 8
        for r in range(1, len(col)):  # a bigger tile under a smaller one buries it
            d = math.log2(col[r]) - math.log2(col[r - 1])
            if d > 0:
                s -= 3 + 1.2 * d
            elif d == -1:
                s += 1.5
    for a, b in zip(cols, cols[1:]):
        for x, y in zip(a, b):
            if x == 2 * y or y == 2 * x:
                s += 0.6
    return s

def best_after(cols, v):
    return max((value(n) + 0.02 * g for n, g in filter(None, (shoot(cols, c, v) for c in range(5)))), default=-500.0)

def choose(cols, cur, nxt):
    best = None
    for c in range(5):
        first = shoot(cols, c, cur)
        if not first:
            continue
        b1, g1 = first
        second = []
        for d in range(5):
            res = shoot(b1, d, nxt)
            if res:
                second.append((value(res[0]) + 0.02 * res[1], res))
        second.sort(key=lambda x: x[0], reverse=True)
        top = max(max(x) for x in cols + b1 if x)
        third = max((sum(p * best_after(res[0], w) for w, p in SPAWN if w <= max(top, 8))
                     + 0.02 * res[1] for _, res in second[:3]), default=-1000.0)
        score = third + 0.02 * g1 + 0.3 * value(b1)
        if best is None or score > best[0]:
            best = (score, c, b1)
    return best and (best[1], best[2])

# ---------- eyes ----------
def screencap():
    for _ in range(3):
        out = subprocess.run(ADB + ['exec-out', GRAB], stdin=subprocess.DEVNULL, capture_output=True, timeout=60).stdout
        if out[:2] == b'\x1f\x8b':
            return Image.frombytes('RGBA', (1080, H), gzip.decompress(out)).convert('RGB')
        time.sleep(1)
    raise SystemExit('STOPPED: screenshot failed')

def read(im, colors):
    """Columns, current and next tile. A tile with an unknown color is its (r, g, b); None if not a board."""
    def cell(x, y):
        p = im.getpixel((x, y - Y0))
        if dist(p, EMPTY) < 10:
            return 0
        d, v = min(((dist(p, rgb), v) for v, rgb in colors.items()), default=(999, 0))
        return v if d < 16 else p
    cols = []
    for x in XS:
        col = [cell(x - 60, y - 60) for y in YS]
        n = next((i for i, v in enumerate(col) if v == 0), ROWS)
        if any(col[n:]):
            return None
        cols.append(col[:n])
    cur, nxt = cell(*CURRENT), cell(*NEXT)
    return (cols, cur, nxt) if cur and nxt else None

def load():
    if os.path.exists(COLORS):
        return {int(k): tuple(v) for k, v in json.load(open(COLORS)).items()}
    return {2: (45, 163, 224), 4: (121, 189, 77), 8: (214, 77, 77)}

def save(colors):
    json.dump({str(k): list(v) for k, v in sorted(colors.items())}, open(COLORS, 'w'))

def unknowns(state):
    cols, cur, nxt = state
    return [v for v in [x for col in cols for x in col] + [cur, nxt] if isinstance(v, tuple)]

def learn(state, expect, colors):
    """Name new colors from what the last move should have produced."""
    cols = state[0]
    if expect is None or [len(c) for c in cols] != [len(c) for c in expect]:
        return False
    pairs = [(a, b) for col, ecol in zip(cols, expect) for a, b in zip(col, ecol)]
    if any(not isinstance(a, tuple) and a != b for a, b in pairs):
        return False
    found = False
    for a, b in pairs:
        if isinstance(a, tuple) and b not in colors:
            colors[b] = a
            found = True
            print('COLOR %d is %s' % (b, a), flush=True)
    if found:
        save(colors)
    return found

# ---------- loop ----------
def stop(msg, im):
    if im is not None:
        im.resize((540, H // 2)).save(os.path.join(HERE, 's.png'))
    raise SystemExit(msg)

def play(moves):
    sh, colors = Shell(), load()
    expect, top, done, surprises, start = None, 0, 0, 0, time.time()
    while done < moves:
        last, t0 = None, time.time()
        while True:
            im = screencap()
            state = read(im, colors)
            if state and state == last:
                if not unknowns(state):
                    break
                if learn(state, expect, colors):
                    last = None
                    continue
            last = state
            if time.time() - t0 > 12:
                stop('UNCLEAR: %s' % ('unknown colors %s' % sorted(set(unknowns(state))) if state else 'no board on screen'), im)
        cols, cur, nxt = state
        if expect is not None and cols != expect:
            surprises += 1
            if os.environ.get('DBG'):
                print('surprise: expected %s got %s' % (expect, cols), flush=True)
        high = max([x for c in cols for x in c] + [cur])
        if high > top:
            top = high
            print('MAX %d after %d moves' % (top, done), flush=True)
        pick = choose(cols, cur, nxt)
        if not pick:
            stop('NO MOVES after %d moves, highest %d' % (done, top), im)
        col, expect = pick
        out = sh.ask('if dumpsys activity activities | grep mResumedActivity | grep -q %s; then input tap %d 1000; else echo NOTFRONT; fi' % (GAME, XS[col]))
        if 'NOTFRONT' in out:
            stop('STOPPED: game not in front', None)
        done += 1
        if done % 50 == 0:
            level = sh.ask('dumpsys battery | grep level').split()[-1]
            print('%d moves, %.1fs per move, highest %d, tiles %d, surprises %d, battery %s%%'
                  % (done, (time.time() - start) / done, top, sum(map(len, cols)), surprises, level), flush=True)
            if int(level) <= 15:
                raise SystemExit('LOW battery %s%%: stopped' % level)
    print('done %d moves, highest %d' % (done, top), flush=True)

if __name__ == '__main__':
    if sys.argv[1:2] == ['color']:
        r, g, b, v = map(int, sys.argv[2:6])
        colors = load()
        colors[v] = (r, g, b)
        save(colors)
    else:
        play(int(sys.argv[1]) if len(sys.argv) > 1 else 100000)
