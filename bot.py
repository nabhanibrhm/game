"""2248 player: live video for eyes, one open phone shell for touches. Frames stay in memory."""
import gzip, json, os, struct, subprocess, sys, threading, time
from PIL import Image, ImageChops, ImageStat

HERE = os.path.dirname(os.path.abspath(__file__))
# WSL with Windows adb, or plain `adb` anywhere else.
WIN_ADB = os.environ.get('WIN_ADB', '/mnt/c/src/android-sdk/platform-tools/adb.exe')
ADB = ['/init', WIN_ADB, 'adb.exe'] if os.path.exists(WIN_ADB) else ['adb']
MAIN = 'com.oakgames.linked2248.numberpuzzle/com.unity3d.player.UnityPlayerActivity'
Y0, H = 330, 1560
XS = [140, 340, 540, 740, 940]
YS = [366, 566, 766, 966, 1166, 1366, 1566, 1766]
TPL = os.path.join(HERE, 'tiles.json')
STEP = float(os.environ.get('STEP', '0.030'))
GRAB = 'screencap | tail -c +%d | head -c %d | gzip -1' % (16 + 1080 * Y0 * 4 + 1, 1080 * H * 4)
NB = [[(r + dr) * 5 + c + dc for dr in (-1, 0, 1) for dc in (-1, 0, 1)
       if (dr or dc) and 0 <= r + dr < 8 and 0 <= c + dc < 5] for r in range(8) for c in range(5)]

def stop(msg, im=None):
    if im is not None:
        im.resize((540, H // 2)).save(os.path.join(HERE, 's.png'))
    raise SystemExit(msg)

UNTIL = os.environ.get('UNTIL')  # optional stop time today, 'HH:MM'
GOAL = int(os.environ.get('GOAL', '250'))  # stop on reaching this step

# ---------- phone ----------
class Shell:
    def __init__(self):
        self.p = subprocess.Popen(ADB + ['shell', '-T'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)
        self.send('exec 3>/dev/input/event1')
    def send(self, line):
        self.p.stdin.write((line + '\n').encode())
    def ask(self, cmd):
        self.send(cmd + '; echo END')
        out = []
        while True:
            raw = self.p.stdout.readline()
            if not raw:
                stop('STOPPED: phone shell closed')
            line = raw.decode(errors='ignore').strip()
            if line == 'END':
                return '\n'.join(out)
            out.append(line)
    def require_game(self):
        out = self.ask('dumpsys activity activities | grep mResumedActivity')
        if MAIN not in out:
            stop('STOPPED: game not in front: ' + out)
    @staticmethod
    def events(events):
        """Shell command that writes these touch events in one go."""
        raw = b''.join(struct.pack('<qqHHi', 0, 0, t, c, v) for t, c, v in events)
        return "print -nu3 '%s'" % ''.join('\\0%03o' % x for x in raw)

def keep_frames():
    """ffmpeg option for one output frame per input frame; new versions dropped -vsync, old ones lack -fps_mode."""
    helptext = subprocess.run(['ffmpeg', '-hide_banner', '-h', 'full'], stdin=subprocess.DEVNULL, capture_output=True).stdout
    return ['-fps_mode', 'passthrough'] if b'fps_mode' in helptext else ['-vsync', '0']

KEEP = keep_frames()

class Video:
    def __init__(self):
        self.cv = threading.Condition()
        self.seq, self.data, self.alive, self.procs = 0, None, True, []
        threading.Thread(target=self.run, daemon=True).start()
    def run(self):
        size = 540 * 1140 * 3
        while self.alive:
            rec = subprocess.Popen(ADB + ['exec-out', 'screenrecord --output-format=h264 --size 540x1140 --bit-rate 6000000 --time-limit 170 -'],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
            ff = subprocess.Popen(['ffmpeg', '-loglevel', 'quiet', '-probesize', '32', '-analyzeduration', '0', '-flags', 'low_delay', '-threads', '1',
                                   '-f', 'h264', '-i', 'pipe:0', *KEEP, '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1'],
                                  stdin=rec.stdout, stdout=subprocess.PIPE)
            self.procs = [rec, ff]
            while self.alive:
                d = ff.stdout.read(size)
                if len(d) < size:
                    break
                with self.cv:
                    self.seq, self.data = self.seq + 1, d
                    self.cv.notify_all()
            for p in self.procs:
                p.kill()
    def get(self, after, timeout):
        """Newest frame once one newer than `after` exists (or the screen has been still for `timeout`)."""
        with self.cv:
            self.cv.wait_for(lambda: self.seq > after, timeout)
            seq, d = self.seq, self.data
        if d is None:
            return seq, None
        half = Image.frombytes('RGB', (540, 1140), d).crop((0, Y0 // 2, 540, (Y0 + H) // 2))
        return seq, half.resize((1080, H), Image.BILINEAR)
    def close(self):
        self.alive = False
        for p in self.procs:
            p.kill()

def screencap():
    for _ in range(3):
        out = subprocess.run(ADB + ['exec-out', GRAB], stdin=subprocess.DEVNULL, capture_output=True, timeout=60).stdout
        if out[:2] == b'\x1f\x8b':
            return Image.frombytes('RGBA', (1080, H), gzip.decompress(out)).convert('RGB')
        time.sleep(1)
    stop('STOPPED: screenshot failed')

def drag(sh, path):
    pts = [(XS[i % 5] * 2 // 3, YS[i // 5] * 2 // 3) for i in path]
    sh.require_game()
    wait = 'sleep %.3f' % STEP
    cmds = [sh.events([(3, 47, 0), (3, 57, int(time.time() * 10) % 60000), (1, 330, 1), (3, 48, 8), (3, 58, 100),
                       (3, 53, pts[0][0]), (3, 54, pts[0][1]), (0, 0, 0)]), wait]
    for x, y in pts[1:]:
        cmds += [sh.events([(3, 53, x), (3, 54, y), (0, 0, 0)]), wait]
    cmds.append(sh.events([(3, 57, -1), (1, 330, 0), (0, 0, 0)]))
    sh.ask('; '.join(cmds))  # timed on the phone, so USB cannot bunch the points together

# ---------- eyes ----------
def glyph(im, i):
    cx, cy = XS[i % 5], YS[i // 5] - Y0
    bg = im.getpixel((cx, cy + 66))
    if sum(bg) < 90:
        return None
    crop = im.crop((cx - 72, cy - 26, cx + 72, cy + 26))
    r, g, b = ImageChops.difference(crop, Image.new('RGB', crop.size, bg)).split()
    mask = ImageChops.add(ImageChops.add(r, g), b).point(lambda v: 255 if v > 120 else 0)
    box = mask.getbbox()
    if not box:
        return None
    small = mask.crop(box).resize((24, 16))
    return {'bg': list(bg), 'w': box[2] - box[0], 'h': box[3] - box[1], 'bits': ''.join('1' if v > 110 else '0' for v in small.getdata())}

def match(g, tpls):
    best = None
    for t in tpls:
        if abs(g['w'] - t['w']) > 8 or abs(g['h'] - t['h']) > 8 or sum(abs(a - b) for a, b in zip(g['bg'], t['bg'])) > 30:
            continue
        d = sum(a != b for a, b in zip(g['bits'], t['bits']))
        if d <= 48 and (best is None or d < best[0]):
            best = (d, t['v'])
    return best[1] if best else None

def read(im, tpls):
    gs = [glyph(im, i) for i in range(40)]
    b = [match(g, tpls) if g else None for g in gs]
    # Tiles 40 doublings under the highest are long gone, but their letters look like newer ones ('1o' read as '1g').
    floor = max((v for v in b if v), default=0) >> 40
    if any(v and v < floor for v in b):
        near = [t for t in tpls if t['v'] >= floor]
        b = [match(g, near) if g else None for g in gs]
    return b, gs

def at_rest(im, cells=range(40)):
    """Those tiles sit in their slots: colour just inside the bottom edge, black in the gap below."""
    for i in cells:
        cx, cy = XS[i % 5], YS[i // 5] - Y0
        if sum(im.getpixel((cx, cy + 72))) < 90 or sum(im.getpixel((cx, cy + 90))) > 90:
            return False
    return True

POPUPS = []
for name in os.listdir(HERE):
    if name.startswith('pop_'):
        POPUPS.append((name, Image.open(os.path.join(HERE, name)).convert('RGB'), list(map(int, name[4:-4].split('_')))))

def popup(im):
    for name, ref, (tx, ty, x, y) in POPUPS:
        a = im.crop((x, y - Y0, x + ref.width * 2, y - Y0 + ref.height * 2)).resize(ref.size)
        if sum(ImageStat.Stat(ImageChops.difference(a, ref)).mean) / 3 < 8:
            return tx, ty
    return None

def find_x(im):
    """The close cross of a game popup (white X on the near-black card, right side), in screen coords."""
    px, hits = im.load(), []
    bright = lambda x, y: sum(px[x, y]) > 600
    dark = lambda x, y: max(px[x, y]) < 45
    for y in range(40, 700, 3):
        for x in range(840, 960, 3):
            if (bright(x, y) and all(bright(x + dx, y + dy) for dx in (-15, 15) for dy in (-15, 15))
                    and all(dark(x + dx, y + dy) for dx, dy in ((-19, 0), (19, 0), (0, -19), (0, 19), (-42, 0), (0, -42), (0, 42)))):
                hits.append((x, y))
    if not hits:
        return None
    return sum(h[0] for h in hits) // len(hits), sum(h[1] for h in hits) // len(hits) + Y0

# ---------- brain ----------
def result(total):
    return 1 << (total - 1).bit_length()

def paths(b, percap):
    """Best chains per (end cell, merged value): the longest one and the one using most small tiles."""
    present = [v for v in b if v]
    low = min(present)
    best = {}
    for s in range(40):
        v0 = b[s]
        if v0 is None or not any(b[n] == v0 for n in NB[s]):
            continue
        seen = set()
        path = [s]
        def go(mask, total, lows):
            last = path[-1]
            pv = b[last]
            deep = len(path) > 1
            opts = [n for n in NB[last] if not mask >> n & 1 and b[n] is not None and (b[n] == pv or (deep and b[n] == 2 * pv))]
            opts.sort(key=lambda n: (b[n], sum(1 for m in NB[n] if not mask >> m & 1 and b[m] == b[n])))
            for n in opts:
                if len(seen) > percap:
                    return
                m = mask | 1 << n
                key = m * 64 + n
                if key in seen:
                    continue
                seen.add(key)
                path.append(n)
                t, lw = total + b[n], lows + (b[n] == low)
                res = result(t)
                for kind, rank in ((0, (len(path), t)), (1, (lw, len(path)))):
                    k = (kind, n, res)
                    if k not in best or rank > best[k][0]:
                        best[k] = (rank, path[:], t)
                go(m, t, lw)
                path.pop()
        go(1 << s, v0, v0 == low)
    return [(p, t) for _, p, t in best.values()]

def apply(b, path, total):
    nb = b[:]
    for i in path:
        nb[i] = None
    nb[path[-1]] = result(total)
    for c in range(5):
        col = [v for v in nb[c::5] if v is not None]
        nb[c::5] = [None] * (8 - len(col)) + col
    return nb

def evaluate(b, low, big):
    pairs = lonely = 0
    near = 0.0
    for i, v in enumerate(b):
        if not v:
            continue
        nbrs = [b[n] for n in NB[i]]
        if v in nbrs:
            pairs += 1
            if v * 8 >= big:
                near += 8 * v / big / 4
        elif v <= low * 4 and v * 2 not in nbrs:
            lonely += 1
        elif v * 8 >= big and (v * 2 in nbrs or v // 2 in nbrs):
            near += v / big
    return pairs, lonely, near

def choose(b):
    cand = paths(b, 700)
    if not cand:
        return None
    low = min(v for v in b if v)
    big = max(v for v in b if v)
    info = [(result(t), len(p), sum(1 for i in p if b[i] == low), p, t) for p, t in cand]
    a = sorted(info, key=lambda x: (x[0], x[1], x[3][-1]), reverse=True)[:18]
    c = sorted(info, key=lambda x: (x[2], x[1]), reverse=True)[:12]
    best = None
    for res, n, lows, path, total in a + c:
        nb = apply(b, path, total)
        follow = max((result(t) for _, t in paths(nb, 60)), default=0)
        pairs, lonely, near = evaluate(nb, low, big)
        score = (4 * res / big + 3 * follow / big + 0.6 * lows + 0.25 * n + 0.15 * pairs - 0.5 * lonely
                 + 0.6 * near + 0.05 * (path[-1] // 5) + (6 if res > big else 0))
        if best is None or score > best[0]:
            best = (score, path, total)
    return best[1], best[2]

# ---------- loop ----------
FLOOR = int(os.environ.get('FLOOR', '15'))  # stop for good at this battery percentage

class Game:
    def __init__(self):
        self.tpls = json.load(open(TPL)) if os.path.exists(TPL) else []
        self.sh, self.video = Shell(), Video()
        self.seq = 0
        self.shots = self.misses = 0
        self.temp_at = 0.0
        print('TEMP %.1fC, no temperature pause' % self.temperature(), flush=True)

    def temperature(self):
        out = self.sh.ask('dumpsys battery | grep -E "level|temperature"')
        if UNTIL and time.strftime('%H:%M') >= UNTIL:
            raise SystemExit('TIME %s reached: stopped' % UNTIL)
        values = dict(line.split(':') for line in out.splitlines())
        level = int(values['level'])
        if level <= FLOOR:
            raise SystemExit('LOW battery %d%%: stopped for good' % level)
        return int(values['temperature']) / 10

    def check_limits(self):
        """Every 20 s: stop on low battery or at the UNTIL time."""
        if time.time() - self.temp_at < 20:
            return
        self.temp_at = time.time()
        self.temperature()

    def learn(self, g, v):
        self.tpls.append(dict(g, v=v))
        json.dump(self.tpls, open(TPL, 'w'))

    def calibrate(self):
        """Read one exact screenshot, then teach the same values to the video's softer picture."""
        self.sh.require_game()
        b, _ = read(screencap(), self.tpls)
        self.seq, im = self.video.get(0, 5)
        time.sleep(0.5)
        self.seq, im = self.video.get(self.seq, 0.3)
        if im is None:
            stop('STOPPED: no video')
        vb, gs = read(im, self.tpls)
        for i in range(40):
            if b[i] and gs[i] and vb[i] != b[i]:
                self.learn(gs[i], b[i])

    def fits(self, b, expect):
        if expect is None:
            return all(b)
        return all((b[i] == expect[i] or b[i] is None) if expect[i] else b[i] for i in range(40)) and sum(1 for i in range(40) if not b[i]) <= 2

    def settle(self, expect, early=False, record=None):
        t0 = time.time()
        ok_since, prev_exact, shot_at = None, None, 1.8
        prev_unk = None
        while True:
            self.seq, im = self.video.get(self.seq, 0.1)
            waited = time.time() - t0
            if waited < 0.12 and expect is not None:
                continue
            exact = False
            if waited > shot_at:
                im, exact = screencap(), True
                self.shots += 1
                shot_at = waited + 0.8
            if im is None:
                continue
            b, gs = read(im, self.tpls)
            unk = [i for i in range(40) if not b[i]]
            if exact and record and len(unk) == 1 and gs[unk[0]] and record not in b:
                if unk == prev_unk:  # the one unreadable tile is the new record
                    self.learn(gs[unk[0]], record)
                    b[unk[0]] = record
                prev_unk = unk
            if early and expect and not exact:
                known = [i for i in range(40) if expect[i]]
                if len(known) >= 30 and all(b[i] == expect[i] for i in known) and at_rest(im, known):
                    # Tiles still falling stay unknown; they are not needed for this move.
                    return [expect[i] or (b[i] if at_rest(im, [i]) else None) for i in range(40)], im
            if self.fits(b, expect) and at_rest(im):
                ok_since = ok_since or time.time()
                unseen = [i for i in range(40) if not b[i]]
                if time.time() - ok_since >= (0.4 if unseen else 0.05) or exact:
                    for i in unseen:
                        if gs[i] and expect and expect[i]:
                            self.learn(gs[i], expect[i])
                            b[i] = expect[i]
                    if all(b):
                        return b, im
                continue
            ok_since = None
            hit = popup(im) or (find_x(im) if exact and waited > 1.7 else None)
            if hit:
                print('popup: tap', *hit, flush=True)
                self.sh.require_game()
                self.sh.send('input tap %d %d' % hit)
                time.sleep(1.2)
                t0, shot_at = time.time(), 3.0
                continue
            if exact:
                if all(b) and b == prev_exact and at_rest(im):
                    if expect:
                        self.misses += 1
                        print('note: move did not go as planned at', [(i // 5 + 1, i % 5 + 1, expect[i], b[i]) for i in range(40) if expect[i] and expect[i] != b[i]], flush=True)
                    return b, im
                prev_exact = b
            if waited > 14:
                stop('UNCLEAR: unknown cells %s\n%s' % ([(i // 5 + 1, i % 5 + 1) for i in range(40) if not b[i]], [b[r * 5:r * 5 + 5] for r in range(8)]), screencap())

    def play(self, moves):
        self.calibrate()
        expect, top, done, start, think, early, record = None, 0, 0, None, 0.0, False, None
        while True:
            t_s = time.time()
            b, im = self.settle(expect, early, record)
            waited = time.time() - t_s
            start = start or time.time()
            if max(v for v in b if v) > top:
                top = max(v for v in b if v)
                print('STEP %d (tile %d) after %d moves, %.0fs, screenshots %d, misses %d' % (top.bit_length() - 9, top, done, time.time() - start, self.shots, self.misses), flush=True)
            if top.bit_length() - 9 >= GOAL:
                print('GOAL step %d reached: stopped' % GOAL, flush=True)
                break
            if done >= moves:
                break
            self.check_limits()
            t = time.time()
            pick = choose(b)
            think += time.time() - t
            if not pick:
                stop('NO MOVES after %d moves' % done, im)
            expect = apply(b, *pick)
            record = result(pick[1]) if result(pick[1]) > top else None
            early = os.environ.get('EARLY', '0') == '1' and result(pick[1]) <= top  # a new record opens popups: wait
            t_d = time.time()
            drag(self.sh, pick[0])
            swipe = time.time() - t_d
            if os.environ.get('DBG'):
                print('move %d: %d tiles -> %d, waited %.2f swipe %.2f, unknown %d%s, shots %d' % (done + 1, len(pick[0]), result(pick[1]), waited, swipe, sum(1 for v in b if not v), ' early-next' if early else '', self.shots), flush=True)
            done += 1
            if done % 25 == 0:
                print('%d moves, %.2fs per move, highest %d' % (done, (time.time() - start) / done, top), flush=True)
        secs = time.time() - start
        print('done %d moves in %.0fs (%.2fs per move, thinking %.2fs), highest %d, screenshots %d, misses %d'
              % (done, secs, secs / max(done, 1), think / max(done, 1), top, self.shots, self.misses))

if __name__ == '__main__':
    game = Game()
    try:
        if sys.argv[1] == 'teach':  # teach row,col,value ... (1-based) from the screen as it is
            game.sh.require_game()
            exact = screencap()
            game.seq, soft = game.video.get(0, 5)
            time.sleep(0.5)
            game.seq, soft = game.video.get(game.seq, 0.3)
            for r, c, v in (map(int, a.split(',')) for a in sys.argv[2:]):
                for im in (exact, soft):
                    g = glyph(im, (r - 1) * 5 + c - 1)
                    if g:
                        game.learn(g, v)
            print([b or 0 for b in read(exact, game.tpls)[0]])
        else:
            game.play(int(sys.argv[1]))
    finally:
        game.video.close()
