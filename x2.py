"""X2 Puzzle player (com.unicostudio.x2number): read the board from live video, tap one column.

    python x2.py [moves]     plays the game on screen until something it cannot read appears

Stops (saving s.png) on a game over screen, a popup or a new tile color.
`python x2.py color R G B value` teaches it a color.
"""
import array, gzip, json, math, os, subprocess, sys, time, zlib
from PIL import Image, ImageChops, ImageStat
from bot import ADB, Shell, Video

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = 'com.unicostudio.x2number/com.unity3d.player.UnityPlayerActivity'
COLORS = os.path.join(HERE, 'x2.json')
Y0, H = 250, 1750
GOAL = int(os.environ.get('GOAL', '250'))  # step s is the 2 ** (s + 8) tile
GRAB = 'screencap | tail -c +%d | head -c %d | gzip -1' % (16 + 1080 * Y0 * 4 + 1, 1080 * H * 4)
XS = [174, 356, 540, 724, 910]
YS = [344 + 184 * r for r in range(7)]
ROWS = len(YS)
EMPTY = (50, 56, 92)
HIDDEN = (71, 73, 70)  # the next tile is sometimes shown as "?"
CURRENT, NEXT = (488, 1616), (682, 1602)
TOL = 22  # video colors are up to about 12 off the screenshot ones

# Popup close buttons, x2pop_<tapX>_<tapY>_<x>_<y>.png: a half-size crop whose top-left corner is at x,y.
POPUPS = [(Image.open(os.path.join(HERE, n)).convert('RGB'), list(map(int, n[6:-4].split('_'))))
          for n in os.listdir(HERE) if n.startswith('x2pop_')]

def popup(im):
    for ref, (tx, ty, x, y) in POPUPS:
        a = im.crop((x, y - Y0, x + ref.width * 2, y - Y0 + ref.height * 2)).resize(ref.size)
        if sum(ImageStat.Stat(ImageChops.difference(a, ref)).mean) / 3 < 10:
            return tx, ty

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
    gained, spots = 0, [(c, len(cols[c]) - 1)]
    while True:
        for i, j in spots:
            up = j > 0 and cols[i][j - 1] == cols[i][j]
            got = merge_at(cols, i, j)
            if got:
                break
        else:
            return cols, gained
        gained += got
        if up:  # the merged tile moved up one row
            j -= 1
        # The merged tile merges on from its new place before any other tile does.
        spots = ([(i, j)] if j < len(cols[i]) else []) + [(k, r) for k in [i] + [k for k in (4, 3, 2, 1, 0) if k != i] for r in range(len(cols[k]))]

# How good a board is, learned by playing billions of simulated moves (points: a step is worth 100, a game over -600).
# Sums of table entries for each 2x2 square, three tiles in a column, three in a row, and the column heights.
LEARNED = array.array('h', zlib.decompress(open(os.path.join(HERE, 'x2value.bin'), 'rb').read()))
STEP_POINTS, DEAD = 10000, -60000  # the table is in hundredths of a point

def levels(cols, base):
    """The board as levels, 1 for the smallest tile dealt (base) up to 11 for the record."""
    low = base.bit_length() - 1
    return [[max(1, v.bit_length() - low) for v in col] for col in cols]

def value(cols):
    """How good a board of levels is to play on."""
    t, s = LEARNED, 0
    n = [len(col) for col in cols]
    L = [col + [0] * (9 - len(col)) for col in cols]
    for c in range(4):
        x, y = L[c], L[c + 1]
        for r in range(min(6, max(1, n[c] - 1, n[c + 1] - 1))):
            p, q = x[r] * 12 + x[r + 1], y[r] * 12 + y[r + 1]
            s += t[(r * 144 + p) * 144 + q] if p < q else t[(r * 144 + q) * 144 + p]
    for x, m in zip(L, n):
        for r in range(min(5, max(1, m - 2))):
            s += t[124416 + ((r * 12 + x[r]) * 12 + x[r + 1]) * 12 + x[r + 2]]
    for c in range(3):
        x, y, z = L[c], L[c + 1], L[c + 2]
        for r in range(min(7, max(n[c], n[c + 1], n[c + 2]))):
            a, b = (x[r], z[r]) if x[r] < z[r] else (z[r], x[r])
            s += t[133056 + ((r * 12 + a) * 12 + y[r]) * 12 + b]
    a, b, c, d, e = n
    return s + t[145152 + min((((a * 8 + b) * 8 + c) * 8 + d) * 8 + e, (((e * 8 + d) * 8 + c) * 8 + b) * 8 + a)]

def resting(cols):
    """No two equal neighbours: a board that still has some is in the middle of merging."""
    return not any(merge_at([col[:] for col in cols], c, r) for c in range(5) for r in range(len(cols[c])))

def slide(cols, c, v):
    """shoot() on a board of levels, where a merge adds one level per neighbour."""
    if len(cols[c]) >= ROWS and cols[c][-1] != v:
        return None
    if (not cols[c] or cols[c][-1] != v) and not any(len(cols[i]) > len(cols[c]) and cols[i][len(cols[c])] == v
                                                     for i in (c - 1, c + 1) if 0 <= i < 5):
        return cols[:c] + [cols[c] + [v]] + cols[c + 1:]  # nothing merges
    return [[v.bit_length() for v in col] for col in shoot([[1 << v - 1 for v in col] for col in cols], c, 1 << v - 1)[0]]

def place(cols, c, v):
    """Board and points for its steps after shooting v into column c. A new record drops the outgrown tiles."""
    cols = slide(cols, c, v)
    if not cols:
        return None
    up = max([v for col in cols for v in col] + [11]) - 11
    return ([[v - up for v in col if v > up] for col in cols] if up else cols), STEP_POINTS * up

def best_after(cols, v):
    return max((value(b) + p for b, p in filter(None, (place(cols, c, v) for c in range(5)))), default=DEAD)

def choose(cols, cur, nxt, base=2):
    """Best column for cur. nxt is the next tile, or 0 when it is hidden: then every one the game deals is weighed."""
    best, lev, now = None, levels(cols, base), levels([[cur]], base)[0][0]
    likely = levels([[nxt]], base)[0] if nxt else range(1, 6)  # the game deals five sizes, equally often
    for c in range(5):
        first = place(lev, c, now)
        if first:
            score = first[1] + sum(best_after(first[0], v) for v in likely) / len(likely)
            if best is None or score > best[0]:
                best = (score, c)
    return best and (best[1], shoot(cols, best[1], cur)[0])

# ---------- eyes ----------
def screencap():
    for _ in range(3):
        out = subprocess.run(ADB + ['exec-out', GRAB], stdin=subprocess.DEVNULL, capture_output=True, timeout=60).stdout
        if out[:2] == b'\x1f\x8b':
            return Image.frombytes('RGBA', (1080, H), gzip.decompress(out)).convert('RGB')
        time.sleep(1)
    raise SystemExit('STOPPED: screenshot failed')

class Eyes(Video):
    """bot.py's video stream, cropped to this game's board. The record tile always sparkles, so new frames
    keep coming; when they stop, the stream has frozen and its last picture must not be trusted."""
    frame, at = 0, time.time()
    def age(self):
        """Seconds since the newest frame came in. Restarts a frozen stream."""
        now = time.time()
        if self.seq != self.frame:
            self.frame, self.at = self.seq, now
        elif now - self.at > 4:
            print('video froze: restarting it', flush=True)
            self.at = now
            for p in self.procs:
                p.kill()
        return now - self.at
    def get(self, after, timeout):
        with self.cv:
            self.cv.wait_for(lambda: self.seq > after, timeout)
            seq, d = self.seq, self.data
        if d is None:
            return seq, None
        half = Image.frombytes('RGB', (540, 1140), d).crop((0, Y0 // 2, 540, (Y0 + H) // 2))
        return seq, half.resize((1080, H), Image.NEAREST)

def read(im, colors, expect=None, cur=None, top=0):
    """Columns, current and next tile. A tile with an unknown color is its (r, g, b); None if not a board.
    Colors repeat every 16 doublings, so the expected value wins, then the one in reach of the record: a
    step can jump by two, and tiles below record / 1024 are gone."""
    colors, record = dict(colors), max(top, max(colors))
    for v in [record * 4 >> k for k in range(14)]:  # name the colors of values not seen yet
        w = v
        while w not in colors and w >= 1 << 16:
            w >>= 16
        if w in colors:
            colors[v] = colors[w]
    def cell(x, y, hint=None):
        p = im.getpixel((x, y - Y0))
        if dist(p, EMPTY) < 10:
            return 0
        # A shine or a star can cover one spot of a tile, so try other spots until a color is known.
        spots = [im.getpixel((x + dx, y - Y0 + dy)) for dx, dy in ((0, 0), (16, 70), (136, 70), (152, 0))]
        for q in spots:
            same = [v for v, rgb in colors.items() if record >> 11 <= v <= record * 4 and dist(q, rgb) < TOL]
            if same:
                break
        if hint in same or (hint and top > 8 and hint >= top and hint in colors and min(dist(q, colors[hint]) for q in spots) < 70):
            return hint  # the record tile glows, which shifts its color in the video
        if not same or (hint and hint not in colors):
            return p
        return max(same)
    cols = []
    for i, x in enumerate(XS):
        col = [cell(x - 76, y - 20, expect[i][r] if expect and r < len(expect[i]) else None) for r, y in enumerate(YS)]
        n = next((k for k, v in enumerate(col) if v == 0), ROWS)
        if any(col[n:]):
            return None
        cols.append(col[:n])
    now, nxt = cell(*CURRENT, cur), cell(*NEXT)
    if isinstance(nxt, tuple) and dist(nxt, HIDDEN) < TOL:
        nxt = -1
    return (cols, now, nxt) if now and nxt else None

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

def tap(sh, x, y):
    """A raw touch (much faster than `input tap`), only while the game is in front."""
    down = sh.events([(3, 47, 0), (3, 57, int(time.time() * 10) % 60000), (1, 330, 1), (3, 48, 8), (3, 58, 100),
                      (3, 53, x * 2 // 3), (3, 54, y * 2 // 3), (0, 0, 0)])
    up = sh.events([(3, 57, -1), (1, 330, 0), (0, 0, 0)])
    out = sh.ask('if dumpsys window windows | grep mCurrentFocus | grep -q %s; then %s; sleep 0.03; %s; else echo NOTFRONT; fi'
                 % (GAME, down, up))
    if 'NOTFRONT' in out:
        stop('STOPPED: game not in front', None)

class Game:
    def __init__(self):
        self.sh, self.video, self.colors = Shell(), Eyes(), load()
        self.seq, self.top, self.predicted = 0, 0, None

    def settle(self, expect, cur):
        """The board once it stands still: from video, or from an exact screenshot when that stalls."""
        t0, last, since, shot_at = time.time(), None, 0.0, 1.5
        while True:
            self.seq, im = self.video.get(self.seq, 0.05)
            old = self.video.age() > 0.4
            waited = time.time() - t0
            exact = waited > shot_at
            if exact:
                im, shot_at = screencap(), waited + 1.0
            if im is None or (old and not exact):
                continue
            hit = popup(im) if exact else None
            if hit:
                print('popup: tap %d %d' % hit, flush=True)
                tap(self.sh, *hit)
                time.sleep(1)
                t0, shot_at, last = time.time(), 1.5, None
                continue
            if waited > 3:
                expect, cur = None, None  # the move went otherwise: read by color alone
            state = read(im, self.colors, expect, cur, self.top)
            if state != last:
                last, since = state, time.time()
            still = time.time() - since
            if state and not unknowns(state):
                if expect is not None and state[0] == expect and cur in (None, state[1]) and (exact or still >= (0.08 if cur is None else 0.04)):
                    return state
                # A tile smaller than any the game deals, or a record the move should not have made, is
                # most likely a flash: wait for it to go away.
                seen = [v for c in state[0] for v in c] + [state[1]]
                real = min(seen) >= self.top >> 10 and (not self.top or max(seen) <= self.top)
                if ((exact and waited > 1.5) or still >= 0.6) and (waited > 4 or (real and resting(state[0]))):
                    return state
            elif state and exact and learn(state, expect, self.colors):
                last = None
                continue
            elif state and exact and waited > 4 and self.new_record(state):
                last = None
                continue
            if waited > 12:
                stop('UNCLEAR: %s' % ('unknown colors %s' % sorted(set(unknowns(state))) if state else 'no board on screen'),
                     screencap())

    def new_record(self, state):
        """Name a new record tile by what the last move should have made there. Three or more tiles can
        merge at once, so it may be several doublings above the old record: never guess it."""
        found = {(state[0][i][r], col[r]) for i, col in enumerate(self.predicted or []) for r in range(len(col))
                 if r < len(state[0][i]) and isinstance(state[0][i][r], tuple)}
        if len(found) != 1:
            return False
        p, v = found.pop()
        if v <= self.top or v in self.colors or any(dist(p, rgb) < 60 for rgb in self.colors.values()):
            return False
        self.colors[v] = p
        save(self.colors)
        print('COLOR %d is %s' % (v, p), flush=True)
        return True

    def play(self, moves):
        expect, cur, done, surprises, start = None, None, 0, 0, time.time()
        while done < moves:
            cols, now, nxt = self.settle(expect, cur)
            if expect is not None and cols != expect:
                surprises += 1
                if os.environ.get('DBG'):
                    print('surprise: expected %s got %s' % (expect, cols), flush=True)
            high = max([x for c in cols for x in c] + [now])
            if high > self.top:
                self.top = high
                w = high
                while w not in self.colors and w >= 1 << 16:
                    w >>= 16
                if high not in self.colors and w in self.colors:  # remembered for the next start
                    self.colors[high] = self.colors[w]
                    save(self.colors)
                print('STEP %d, MAX %d after %d moves' % (high.bit_length() - 9, high, done), flush=True)
            if self.top >= 2 ** (GOAL + 8):
                print('GOAL step %d reached: stopped' % GOAL, flush=True)
                break
            pick = choose(cols, now, max(nxt, 0), max(2, self.top >> 10))  # the smallest new tile is record / 1024
            if not pick:
                stop('NO MOVES after %d moves, highest %d' % (done, self.top), screencap())
            col, expect = pick
            if os.environ.get('DBG'):
                print('move %d: %s next %s to column %d on %s' % (done, now, nxt, col, cols), flush=True)
            self.predicted = expect
            tap(self.sh, XS[col], 1000)
            cur, done = nxt if nxt > 0 else None, done + 1
            if done % 50 == 0:
                level = self.sh.ask('dumpsys battery | grep level').split()[-1]
                print('%d moves, %.2fs per move, highest %d, tiles %d, surprises %d, battery %s%%'
                      % (done, (time.time() - start) / done, self.top, sum(map(len, cols)), surprises, level), flush=True)
                if int(level) <= 15:
                    raise SystemExit('LOW battery %s%%: stopped' % level)
        print('done %d moves in %.0fs, highest %d, surprises %d' % (done, time.time() - start, self.top, surprises), flush=True)

if __name__ == '__main__':
    if sys.argv[1:2] == ['color']:
        r, g, b, v = map(int, sys.argv[2:6])
        colors = load()
        colors[v] = (r, g, b)
        save(colors)
    else:
        game = Game()
        try:
            game.play(int(sys.argv[1]) if len(sys.argv) > 1 else 100000)
        finally:
            game.video.close()
