"""Arrow Sort Master player (com.hashbytestudio.arrowsortmaster): find the arrows, tap them in an order that never blocks."""
import os, subprocess, sys, time
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.signal import fftconvolve
from bot import ADB, Shell, Video

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = 'com.hashbytestudio.arrowsortmaster'
MAIN = PKG + '/com.google.firebase.MessagingUnityPlayerActivity'
GOAL = int(os.environ.get('GOAL', '10000'))
AD_MAX = float(os.environ.get('AD_MAX', '45'))
GAP = float(os.environ.get('GAP', '0.06'))  # seconds between two arrows

BACK = (0, 10, 39)
MATCH = 0.75  # how well every head must fit; real ones reach 0.8 to 0.9
TOP, BOTTOM = 420, 1780  # board area on the 1080x2280 screen

def head_kernels(line):
    """What a head of an arrow with this line width looks like, for each direction: 1 on it, -1 beside and ahead of it."""
    rows = [w for w, n in ((0, 1), (.25, 3), (.47, 5), (.69, 3), (1, 5)) for _ in range(n)]  # tip to barbs, in widths
    size = line * 3.5
    h, w, edge = int(size * .8), int(size), max(int(size * .08), 1)
    k = np.zeros((h, w + 2 * edge), np.float32)
    mid = (k.shape[1] - 1) / 2
    for y in range(h):
        k[y, np.abs(np.arange(k.shape[1]) - mid) <= rows[y * len(rows) // h] * w / 2] = 1
    k = np.where(k > 0, 1 / k.sum(), -1 / (k == 0).sum())
    return {'U': k, 'D': k[::-1], 'L': k.T, 'R': k.T[:, ::-1]}

def ink(a):
    """Everything that is not background. The grid's dots are included, but they are small."""
    return np.abs(a - np.array(BACK, dtype=np.int16)).sum(axis=2) > 90

def find(im):
    """All arrows on a picture of the whole screen, of any size: list of (label, direction, head x, head y, match),
    and the label map. Both are in picture pixels, from the top of the board."""
    f = im.width / 1080
    a = np.asarray(im.convert('RGB'), dtype=np.int16)[int(TOP * f):int(BOTTOM * f)]
    mask = ink(a)
    lab, n = nd.label(mask, structure=np.ones((3, 3)))
    size = np.bincount(lab.ravel(), minlength=n + 1)
    big = size > 600 * f * f
    big[0] = False
    if not big.any():
        return [], np.zeros_like(lab)
    lab[~big[lab]] = 0
    dt = nd.distance_transform_cdt(lab > 0, 'chessboard')
    line = 2 * (lab > 0).sum() / (dt == 1).sum()
    kernels, r, arrows = head_kernels(line), int(line * 3.5), []
    for i, sl in enumerate(nd.find_objects(lab), 1):
        if sl is None:
            continue
        m = np.pad(lab[sl] == i, 2 * r)
        py, px = np.unravel_index(np.argmax(np.pad(dt[sl], 2 * r) * m), m.shape)
        w = m[py - r:py + r + 1, px - r:px + r + 1].astype(np.float32)
        best = max((float(c.max()), way, np.unravel_index(np.argmax(c), c.shape))
                   for way, k in kernels.items() for c in [fftconvolve(w, k[::-1, ::-1], 'same')])
        score, way, (cy, cx) = best
        arrows.append((i, way, int(px - r + cx - 2 * r + sl[1].start), int(py - r + cy - 2 * r + sl[0].start), round(score, 2)))
    return arrows, lab

def order(arrows, lab):
    """Arrows in an order where each one's way out is free. The second value holds the ones that stay blocked."""
    h, w = lab.shape
    hits = {}
    k = max(w // 270, 1)
    for i, way, x, y, _ in arrows:
        lane = {'U': lab[:y, x - k:x + k + 1], 'D': lab[y:, x - k:x + k + 1], 'L': lab[y - k:y + k + 1, :x], 'R': lab[y - k:y + k + 1, x:]}[way]
        hits[i] = set(np.unique(lane).tolist()) - {0, i}
    left, out = list(arrows), []
    while True:
        gone = {a[0] for a in out}
        free = [a for a in left if hits[a[0]] <= gone]
        if not free:
            return out, left
        out += free
        left = [a for a in left if a not in free]

# ---------- phone ----------
# Buttons that are safe to press, arrowpop_<tapX>_<tapY>_<x>_<y>.png: a half-size crop with its top-left corner at x,y.
BUTTONS = [(np.asarray(Image.open(os.path.join(HERE, n)).convert('RGB'), dtype=np.int16), list(map(int, n[9:-4].split('_'))), n)
           for n in sorted(os.listdir(HERE)) if n.startswith('arrowpop_')]

def button(a):
    """The known button on a half-size picture, as (tap x, tap y)."""
    for ref, (tx, ty, x, y), _ in BUTTONS:
        got = a[y // 2:y // 2 + ref.shape[0], x // 2:x // 2 + ref.shape[1]]
        if np.abs(got - ref).mean() < 14:
            return tx, ty

class Eyes(Video):
    def frame(self, after, timeout=0.05):
        with self.cv:
            self.cv.wait_for(lambda: self.seq > after, timeout)
            return self.seq, self.data and Image.frombytes('RGB', (540, 1140), self.data)

def screencap():
    out = subprocess.run(ADB + ['exec-out', 'screencap'], stdin=subprocess.DEVNULL, capture_output=True, timeout=30).stdout
    return Image.frombytes('RGBA', (1080, 2280), out[-1080 * 2280 * 4:]).convert('RGB')

class Player:
    def __init__(self):
        self.sh, self.eyes, self.levels, self.start, self.ad = Shell(), Eyes(), 0, time.time(), None

    def stop(self, msg):
        if PKG in self.front():
            screencap().resize((540, 1140)).save(os.path.join(HERE, 's.png'))
        raise SystemExit(msg)

    def front(self):
        return self.sh.ask('dumpsys activity activities | grep mResumedActivity')

    def tap(self, spots):
        """Raw touches one after the other, only while the game itself is in front."""
        parts = []
        for x, y in spots:
            parts += [self.sh.events([(3, 47, 0), (3, 57, int(time.time() * 100 + len(parts)) % 60000), (1, 330, 1), (3, 48, 8), (3, 58, 100),
                                      (3, 53, int(x) * 2 // 3), (3, 54, int(y) * 2 // 3), (0, 0, 0)]),
                      'sleep 0.02', self.sh.events([(3, 57, -1), (1, 330, 0), (0, 0, 0)]), 'sleep %.3f' % GAP]
        out = self.sh.ask('if dumpsys activity activities | grep mResumedActivity | grep -q %s; then %s; else echo NOTFRONT; fi' % (MAIN, '; '.join(parts)))
        return 'NOTFRONT' not in out

    def away(self):
        """True while something else is in front. A full-screen ad inside the game is closed with Back, never by
        tapping in it; one that ignores Back for AD_MAX seconds is closed by restarting the game (progress is
        kept). Another app is left alone."""
        front = self.front()
        if MAIN in front:
            self.ad = None
            return False
        if PKG not in front:
            self.stop('STOPPED: another app is in front: ' + front)
        now = time.time()
        if not self.ad:
            self.ad = now
            print('AD: ' + front.split('/')[-1].split(' ')[0], flush=True)
        if now - self.ad > AD_MAX:
            print('AD does not close: restarting the game', flush=True)
            self.sh.ask('am force-stop %s; am start -n %s' % (PKG, MAIN))
            self.ad = None
            time.sleep(5)
        elif now - self.ad > 3:
            self.sh.ask('dumpsys activity activities | grep mResumedActivity | grep %s/ | grep -qv %s && input keyevent 4' % (PKG, MAIN))
        return True

    def play(self, goal):
        seq, last, same, seen, tries, shot = 0, None, 0.0, time.time(), 0, 0
        while self.levels < goal:
            seq, im = self.eyes.frame(seq)
            if im is None:
                continue
            a = np.asarray(im, dtype=np.int16)
            hit = button(a)
            now = time.time()
            if hit:
                if not self.tap([hit]):
                    self.away()
                time.sleep(0.4)
                seen, tries, last = time.time(), 0, None
                continue
            board = ink(a[TOP // 2:BOTTOM // 2])
            level = np.abs(a[60, 250] - (36, 20, 120)).sum() < 60 and board.sum() > 150  # the purple bar above the board
            if last is None or board.shape != last.shape or (board != last).sum() > 30:
                last, same = board, now
            if level and now - same > 0.12:
                arrows, lab = find(im)
                out, left = order(arrows, lab)
                f = 2
                if left or min([x[4] for x in out] or [0]) < MATCH:  # look closer
                    arrows, lab = find(screencap())
                    out, left = order(arrows, lab)
                    f = 1
                if out and min(x[4] for x in arrows) >= MATCH:
                    print('board: %d arrows, %d blocked, try %d' % (len(arrows), len(left), tries), flush=True)
                    if os.environ.get('DBG'):  # keep the pictures of a level that needed a second round
                        if tries:
                            first.save(os.path.join(os.environ['DBG'], 'try_%d_0.png' % self.levels))
                            im.save(os.path.join(os.environ['DBG'], 'try_%d_%d.png' % (self.levels, tries)))
                        else:
                            first = im
                    if not self.tap([(x[2] * f, x[3] * f + TOP) for x in out]):
                        self.away()
                    tries += 1
                    if tries > 4:
                        self.stop('UNCLEAR: arrows stay on the board')
                    time.sleep(0.5)
                    last, seen = None, time.time()
                    if tries == 1:
                        self.levels += 1
                        print('LEVELS %d, %.1fs each' % (self.levels, (time.time() - self.start) / self.levels), flush=True)
                    continue
            if now - seen > 4 and now - shot > 2:
                shot = now
                if self.away():
                    seen, last = time.time() - 4, None
            if now - seen > 25:
                self.stop('UNCLEAR: unknown screen')

if __name__ == '__main__':
    if sys.argv[1:2] == ['look']:
        arrows, lab = find(Image.open(sys.argv[2]))
        out, left = order(arrows, lab)
        print(out, 'blocked', left)
    else:
        player = Player()
        try:
            player.play(int(sys.argv[1]) if len(sys.argv) > 1 else 10 ** 6)
        finally:
            player.eyes.close()
