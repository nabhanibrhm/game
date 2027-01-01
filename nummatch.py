"""Number Match: Ten Crush player (net.happywit.numberblast). Numbers that can be paired always have the same color
(1-9, 2-8, 3-7, 4-6, 5), so the board is read by color only."""
import faulthandler, io, json, os, random, subprocess, sys, threading, time
import numpy as np
from PIL import Image
from bot import ADB, KEEP, Shell, Video
import planner
from planner import LUCK, RING, after, choose, empties, gain, goals, pairs, plan, regroup, solve

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = 'net.happywit.numberblast'
MAIN = PKG + '/.NumberBlastActivity'
AD_MAX = float(os.environ.get('AD_MAX', '45'))
COLORS = np.array([(66, 210, 180), (243, 188, 100), (244, 100, 180), (86, 196, 244), (244, 124, 100)])  # 1-9 2-8 3-7 4-6 5
DARK, STONE = np.array((68, 12, 74)), np.array((116, 96, 140))
COLS, X0, Y0, DX, DY = 9, 81, 541, 114.4, 115.0
BLANK, ROCK, NONE, ICE, HIDDEN, FACE, WALL = 0, -1, -2, -3, -4, -5, -6  # a digit is 1 to 5, its color, plus 10 when it sits on
# something to collect (grass) or next to a magic hat, plus 20 on a slime, which leaves after 5 matches. A metal box is plus 30 for each lamp still on:
# each match switches off one of its three lamps and brings a new number. Ice locks its number until a match
# is made next to it. NONE is anything unknown, taken for a blocker; HIDDEN is a cell that a planned match opens.
GOAL = int(os.environ.get('GOAL', '2001'))
FLOOR = int(os.environ.get('FLOOR', '15'))  # stop at this battery level
UNTIL = os.environ.get('UNTIL')  # HH:MM: stop after the level being played then, or 4 minutes later
if UNTIL:
    t = time.localtime()
    UNTIL = time.mktime(t[:3] + tuple(map(int, UNTIL.split(':'))) + (0, 0, 0, -1))
    UNTIL += 86400 if UNTIL < time.time() else 0
BATCH = int(os.environ.get('BATCH', '6'))  # most matches tapped per look at the board
DBG = os.environ.get('DBG')
STATE = os.path.join(HERE, 'nummatch.json')  # the level being played
GAP = float(os.environ.get('GAP', '0'))

DIGITS = {1: (1, 9), 2: (2, 8), 3: (3, 7), 4: (4, 6), 5: (5, 5)}  # the numbers of each color
SHAPES = {int(k): np.array([[int(x) for x in row] for row in v]) for k, v in json.load(open(os.path.join(HERE, 'numdigits.json'))).items()} \
    if os.path.exists(os.path.join(HERE, 'numdigits.json')) else {}

def shape(mask):
    """A digit's outline scaled to 12 x 18."""
    ys, xs = np.nonzero(mask)
    y = np.linspace(ys.min(), ys.max(), 18).round().astype(int)
    x = np.linspace(xs.min(), xs.max(), 12).round().astype(int)
    return mask[y][:, x].astype(int)

def digit(mask, color):
    if color == 5:
        return 5
    got = shape(mask)
    return min(DIGITS[color], key=lambda d: np.abs(got - SHAPES[d]).sum())

def shining(cell, k):
    """The color (1 or 4) of a number that shines through a yellow slime, which turns blue into teal: told by its shape."""
    from scipy import ndimage as nd
    lab, n = nd.label((cell[..., 2] > 120) & (cell[..., 1] > 120) & (cell[..., 2] > cell[..., 0] + 15))
    if n:
        part = lab == 1 + np.bincount(lab.ravel())[1:].argmax()
        if part.sum() > 200:
            got = shape(part)
            fit = {q: min(np.abs(got - SHAPES[d]).sum() for d in DIGITS[q]) for q in (1, 4)}
            return min(fit, key=fit.get)
    return k

def crowned(a):
    """The digits to collect (with a crown) that the target box shows and that are not ticked off."""
    from scipy import ndimage as nd
    box = a[172:220, 168:372]
    tick = (np.abs(box - (96, 216, 28)).sum(2) < 60)
    top = a[158:220, 168:372]
    gold = (top[..., 0] > 200) & (top[..., 1] > 130) & (top[..., 2] < 90)  # the crown: a blue slime has none, and was taken for a 4 now and then (550)
    out = set()
    for k, color in enumerate(COLORS):
        lab, n = nd.label(np.abs(box - color).sum(2) < 60)
        for m, (sy, sx) in enumerate(nd.find_objects(lab)):
            part = lab[sy, sx] == m + 1
            if 100 < part.sum() and 17 <= part.shape[0] <= 32 and part.shape[1] <= 26 and tick[:, sx.start:sx.stop + 14].sum() < 40 and \
                    gold[sy.start:sy.start + 18, max(sx.start - 3, 0):sx.stop + 3].sum() >= 20:
                out.add(digit(part, k + 1))
    return out

HATS = [(int(x[0]), np.array(list(x[2:].strip()), dtype=int).reshape(12, 9)) for x in open(os.path.join(HERE, 'numhats.txt'))]  # digits on green hats

def hat_wants(a, y, x):
    """How many numbers next to it a green hat still wants ("3/8": 5), None if it cannot be read. y, x: its middle."""
    t = a[y + 4:y + 28, x - 18:x + 19].min(2) > 165
    if t.shape != (24, 37):
        return None
    rows = np.nonzero(t[:, 4:-4].sum(1) >= 5)[0]
    if len(rows) < 6:
        return None
    run = np.split(rows, np.nonzero(np.diff(rows) > 1)[0] + 1)[-1]  # the hat bounces: its writing gets lower and higher
    t = t[run[0]:run[-1] + 1]
    xs = np.nonzero(t.any(0))[0]
    wide = xs[-1] - xs[0]
    if not 6 <= len(run) <= 15 or not 14 <= wide <= 28:
        return None
    t = t[np.linspace(0, len(t) - 1, 12).round().astype(int)].astype(int)
    have = min((np.abs(k - t[:, xs[0]:xs[0] + 9]).sum(), d) for d, k in HATS)
    if wide < 18 and have[1] != 1:  # only "1/7" and "1/8" are that narrow, and the "/" spoils the comparison then
        thin = [np.ptp(np.nonzero(q)[0]) + 1 if q.any() else 0 for q in t[:, xs[0]:xs[0] + 5]]
        have = (0, 1) if max(thin[3:9]) <= 4 else (99, 1)
    last = t[:, xs[-1] - 6:xs[-1] + 1]  # the second number without the "/": an 8 is wide below, a 7 only a stroke
    spans = [np.ptp(np.nonzero(q)[0]) + 1 if q.any() else 0 for q in last[6:11]]
    full = 8 if np.median(spans) >= 5 else 7 if 0 < np.median(spans) <= 4 and last[0].sum() + last[1].sum() >= 6 else 0
    return full - have[1] if full and have[0] < 28 and have[1] <= full else None

def slime_goal(a):
    """How many slimes the target box still asks for (3 if the number cannot be read)."""
    from scipy import ndimage as nd
    box = a[172:220, 168:372]
    R, G, B = box[..., 0], box[..., 1], box[..., 2]
    planner.COLD[0] = False
    yellow = (((R < 130) & (G > 150) & (B > 215)) | ((R > 235) & (G > 195) & (B < 90)) | ((R > 215) & (G > 105) & (G < 200) & (B > 150) & (B < 235))).sum(0)  # there are pink ones too
    xs = np.nonzero(yellow > 1)[0]
    for run in np.split(xs, np.nonzero(np.diff(xs) > 8)[0] + 1):  # one icon after the other
        if not len(run) or yellow[run].sum() < 120:
            continue
        x = int(run.mean())
        eyes = (box[10:34, max(x - 14, 0):x + 15].sum(2) < 150).sum() > 10  # a magic hat is as yellow, but has none
        if eyes and (np.abs(box - (96, 216, 28)).sum(2) < 60)[:, max(x - 5, 0):x + 32].sum() < 40:
            part = box[8:40, max(x - 12, 0):x + 13]
            planner.COLD[0] = bool(((part[..., 0] < 130) & (part[..., 1] > 150) & (part[..., 2] > 215)).sum() > 150)  # a blue one
            lab, n = nd.label(box.min(2) > 215)
            got = []
            for m, (sy, sx) in enumerate(nd.find_objects(lab)):
                part = lab[sy, sx] == m + 1
                if x <= sx.start < x + 34 and part.sum() > 40 and 14 <= part.shape[0] <= 24 and part.shape[1] <= 18:
                    look = shape(part)
                    fit = {d: np.abs(look - SHAPES[d]).sum() for d in SHAPES}
                    d = min(fit, key=fit.get)
                    got.append((sx.start, 3 if d == 8 and look[9:13, :4].mean() < 0.5 else d))  # a 3 is open at the lower left
            count = int(''.join(str(d) for _, d in sorted(got)) or 3)
            return count if count < 30 else 3
    return 0

def grid(a):
    """How many (half-size) pixels the board's lines sit lower than on a board that is not scrolled."""
    line = (np.abs(a[242:954, 14:526:4] - (100, 22, 108)).sum(2) < 45).mean(1)
    line = np.maximum(line[:-1], line[1:])
    at = (np.arange(12) * DY / 2).round().astype(int)
    fit = [line[np.minimum(at + o, len(line) - 1)].mean() for o in range(57)]
    best = int(np.argmax(fit))
    return best if fit[best] > fit[0] + 0.25 and 3 < best < 55 else 0

def in_level(a):
    """Whether the bright pause button is there. Behind a popup it is dark, and the main page has none: a purchase offer on
    the main page was read as a board, and tapped (levels 313 and 323)."""
    q = a[50:81, 20:51].reshape(-1, 3)
    return ((q[:, 0] > 225) & (q[:, 1] > 160) & (q[:, 1] < 215) & (q[:, 2] < 140)).mean() > 0.4

def empty_view(a):
    """Whether the board is in view, not behind a popup, without a single number."""
    return (np.abs(a[250:946:3, 18:522:3] - DARK).sum(2) < 40).mean() > 0.85

ROUND = np.hypot(*np.mgrid[-20:21, -20:21])
ROUND = (ROUND > 17) & (ROUND < 25)  # where the edge of a ring is

LOTUS = -7  # inside read() only
MAGIC = planner.MAGIC  # MAGIC - n is a blue hat that wants n more
HAT = planner.HAT  # HAT - n is a green hat that wants n more numbers next to it
HOLE = -8  # a blank without a faint old number, where a hat stood: the game lets no match go across it. It seems to forget that when
# it is restarted (levels 230 and 250 were won right after a restart), so HOLES is off after a restart, for the rest of the try.
# Off since level 328: there the hand icon counted a match across a hole without any restart. Level 250 was probably out of step.
HOLES = [False]
CLEAR = {1: (-42, -2), 2: (40, 33), 3: (-6, -39), 4: (-42, -39), 5: (39, -4)}  # the tint of a number under ice: red and green less blue
SNOW = {1: (-108, -22), 2: (-46, -1), 3: (-76, -50), 4: (-111, -43), 5: (-45, -23)}  # under a snow cap, measured in the middle
FROST = {1: (-88, -27), 2: (-12, 1), 3: (-51, -48), 4: (-95, -49), 5: (-7, -28)}

STARS = [False, False]  # may matches go through starfish on a board that scrolls; did the last read() open some

def under(a, y, x):
    """Ice as -10 * layers - number, from the tile around y, x: clear ice has one layer, frosted ice two, ice with a snow cap
    three. None if it is no ice or its number cannot be told."""
    big, q = a[max(y - 28, 0):y + 29, x - 28:x + 29], a[y - 20:y + 21, x - 20:x + 21].reshape(-1, 3)
    white = int(((big[..., 0] > 150) & (big[..., 1] > 190) & (big[..., 2] > 220)).sum())
    if len(q) == 1681 and 700 < white < 900:
        q = a[y - 7:y + 14, x - 12:x + 13].reshape(-1, 3)
        q = q[q.min(1) < 150]
        if len(q) < 400:
            return None
        red, green = (float(np.sort(q[:, k] - q[:, 2])[-60:].mean()) for k in (0, 1))
        far, k = min((((red - u) ** 2 + (green - v) ** 2) ** 0.5, k) for k, (u, v) in SNOW.items())
        return -30 - k if far < 10 else None
    if len(q) < 1681 or not 40 < white < 600 or np.median(q[:, 2]) < np.median(q[:, 0]) + 25:
        return None
    red, green = (float(np.sort(q[:, k] - q[:, 2])[-150:].mean()) for k in (0, 1))
    far, k = min((((red - u) ** 2 + (green - v) ** 2) ** 0.5, k) for k, (u, v) in (CLEAR if white < 200 else FROST).items())
    return (-10 if white < 200 else -20) - k if far < 14 else None

COOL = COLORS * (0.67, 0.67, 0.58) + (25, 75, 91)  # numbers as they shine through a blue slime

def frosty(a, y, x):
    """A blue slime (from level 401) around y, x as 20 + color, FACE while it hides its number, None if it is something else."""
    t = a[y - 20:y + 21, x - 27:x + 28]
    if t.shape[:2] != (41, 55):
        return None
    if np.abs(np.median(t[14:32, [0, 1, 53, 54]].reshape(-1, 3), 0) - DARK).sum() > 45:  # it is narrower than a tile of ice
        return None
    if ((t[..., 2] > 200) & (t[..., 1] > 150) & (t[..., 0] < 170) & (t[..., 2] > t[..., 0] + 60)).sum() > 700:
        return FACE
    side = np.median(np.concatenate([t[14:34, 12:16].reshape(-1, 3), t[14:34, 40:44].reshape(-1, 3)]), 0)
    if np.abs(side - (59, 95, 141)).sum() > 45:
        return None
    ink = t[12:34, 18:38].reshape(-1, 3)
    far = np.abs(ink - side).sum(1)
    ink = np.median(ink[far >= np.percentile(far, 70)], 0)
    fit = np.abs(COOL - ink).sum(1)
    return 21 + int(fit.argmin()) if fit.min() < 70 else FACE

def melts():
    """What each digit looks like below one to three layers of ice and below a blue slime, on the plain ground and on grass: made from
    numice.npz, see nm_lab/icefit.py and icegrass.py. None without that file."""
    try:
        z = np.load(os.path.join(HERE, 'numice.npz'))
    except OSError:
        return None
    looks, codes, digits = [], [], []
    for kind in (1, 2, 3, 4):
        for grass in (0, 1) if kind != 3 else (0,):  # no snow-capped tile on grass was seen yet
            ground = z['G'] if grass else np.broadcast_to(z['D'], (41, 41, 3))
            for d in range(1, 10):
                color = min(d, 10 - d)
                looks.append(z['B'][kind, grass] + z['K'][kind] * z['M'][d][..., None] * (COLORS[color - 1] - ground))
                codes.append(20 + color if kind == 4 else -10 * kind - color - 5 * grass)
                digits.append(d)
    return np.stack(looks)[:, 2:39:3, 2:39:3].astype(np.int16), np.array(codes), np.array(digits)

MELT = melts()

def frozen(a, y, x):
    """The ice or the blue slime around y, x with what is below: -10 * layers - color, 5 less if there is grass under it, 20 + color for the
    slime. None if it looks like none of them."""
    best = None
    for up in (0, -1, 1):
        t = a[y - 18 + up:y + 19 + up:3, x - 18:x + 19:3]
        if t.shape != (13, 13, 3):
            continue
        if up == 0 and np.median(t[..., 2]) < np.median(t[..., 0]) + 8 and np.median(t[..., 1]) < 60:
            return None  # nothing blue or green about it
        fit = np.minimum(np.abs(MELT[0] - t).sum(3), 150).mean((1, 2))
        k = int(fit.argmin())
        if best is None or fit[k] < best[0]:
            best = float(fit[k]), int(MELT[1][k]), float(fit[MELT[1] != MELT[1][k]].min())
        if best[0] < 20 or best[0] > 110:
            break
    if best and best[1] > 0:  # the edge of the slime is known less well
        return best[1] if best[0] < 72 and best[2] > best[0] * 1.15 else None
    return best[1] if best and best[0] < 40 and best[2] > best[0] * 1.08 + 1 else None

def plain_ice(v):
    """Ice with a number below that nobody asked for. No target box wants ice (30 of them looked at), so it is no goal."""
    return HAT < v < -10 and (-v - 1) % 10 < 5

def wanted_ice(a, y, x, v, want):
    """Whether the ice v around y, x covers one of the digits of the target box. In doubt, yes."""
    color = (-v - 1) % 10 + 1
    mine = {color, 10 - color} & want
    if not mine or not MELT or len(mine) == len({color, 10 - color}):
        return bool(mine)
    t = a[y - 18:y + 19:3, x - 18:x + 19:3]
    if t.shape != (13, 13, 3):
        return True
    at = MELT[1] == v
    fit = np.minimum(np.abs(MELT[0][at] - t).sum(3), 150).mean((1, 2))
    other = min(q for q, d in zip(fit, MELT[2][at]) if d not in mine)
    return bool(min(q for q, d in zip(fit, MELT[2][at]) if d in mine) < other * 1.1 + 1)

def read(a, rows=12, whole=False, o=0):
    """The board from a half-size picture (int16 array): rows of cells, ending at the first line that is no cell."""
    if not whole and not in_level(a):
        return []
    ys = np.array([min(int((Y0 + DY * r) / 2) + o, 1119) for r in range(rows)])[:, None] + np.arange(-20, 21)
    xs = np.array([int((X0 + DX * c) / 2) for c in range(COLS)])[:, None] + np.arange(-20, 21)
    cells = a[ys[:, None, :, None], xs[None, :, None, :]]  # row, column, y, x, rgb
    R, G, B = cells[..., 0], cells[..., 1], cells[..., 2]
    def near(color, tol):
        return abs(R - int(color[0])) + abs(G - int(color[1])) + abs(B - int(color[2])) < tol
    ink = [near(k, 50) for k in COLORS]
    hits = np.array([m.sum((2, 3)) for m in ink])
    chosen = near((108, 60, 116), 36).sum((2, 3)) > 700  # a tapped number: paler, on a lighter square
    pale = np.array([near(k * 0.6 + (72, 60, 72), 45).sum((2, 3)) for k in COLORS])
    dark, stone = near(DARK, 40).sum((2, 3)), near(STONE, 90).sum((2, 3))
    face = ((R > 225) & (G > 185) & (B < 90)).sum((2, 3))
    icy = ((B > 110) & (R < 90) & (G > R + 25) & (B > G)).sum((2, 3))
    gold = ((R > 150) & (G > 70) & (G < 200) & (B < 70)).sum((2, 3))
    glow = ((R > 130) & (G > 60) & (B < 80) & (R > G + 15)).sum((2, 3))
    green = ((G > 80) & (R < 60) & (B < 60)).sum((2, 3))
    metal = ((abs(R - G) < 14) & (abs(G - B) < 14) & (R > 60) & (R < 175)).sum((2, 3))
    tan = ((R > 130) & (R < 245) & (G > B + 8) & (R > G + 15) & (B > 75) & (R - B > 35) & (R - B < 115) & ROUND).sum((2, 3))
    band = ((B > 150) & (B > R + 40) & (R > 80) & (G < 110)).sum((2, 3))
    cream, yolk = ((R > 225) & (G > 215) & (B > 150)).sum((2, 3)), ((R > 190) & (G > 140) & (B < 90) & (R > G + 20)).sum((2, 3))
    lime = ((G > 150) & (R < 150) & (B < 90) & (G > R + 70)).sum((2, 3))
    star = ((R > 235) & (G > 85) & (G < 170) & (B > 150) & (B < 225)).sum((2, 3))  # a pink starfish
    pink = ((R > 140) & (B > 105) & (G < 130) & (R > G + 60)).sum((2, 3))  # the body of a slime
    sky, deep = ((R < 110) & (G > 120) & (B > 200)).sum((2, 3)), ((R < 60) & (G > 60) & (G < 170) & (B > 170)).sum((2, 3))  # the two blues of a blue hat
    def beside(r, c):  # background shows on both sides of a hat below its brim; snow on ice has the same blues, but fills its tile
        y, x = ys[r, 20], xs[c, 20]
        return all(((q[..., 1] < 40) & (q[..., 0] < 120)).mean() > 0.5 for q in (a[y + 1:y + 11, x - 28:x - 23], a[y + 1:y + 11, x + 24:x + 29]))
    want = crowned(a)
    dim = {k: near(COLORS[k - 1], 120).sum((2, 3)) for k in (1, 3, 4)}  # a number that shines through a slime
    out, hats, green_hats, blue_hats, on_grass = [], [], [], [], set()
    for r in range(rows):
        line = []
        for c in range(COLS):
            best = int(hits[:, r, c].argmax())
            if sky[r, c] > 650 and deep[r, c] > 520 and beside(r, c):
                v = WALL  # a blue hat ("5/8"), from level 651
                blue_hats.append((r, c))
                line.append(v)
                continue
            if sky[r, c] > 200 and deep[r, c] > 250 and beside(r, c):
                line.append(HIDDEN)  # one that is full, flying away
                continue
            if star[r, c] > 1000:
                v = HIDDEN  # a starfish sits on a cell, blank or not, and is no goal
            elif pink[r, c] > 480 and tan[r, c] <= 140 and metal[r, c] <= 500 and star[r, c] < 600 and not chosen[r, c] and dark[r, c] < 300 and gold[r, c] <= 150:  # a dizzy slime, with stars around its head
                k = max((0, 1, 3, 4), key=lambda k: hits[k, r, c])
                v = 21 + k if hits[k, r, c] > 60 else 23 if hits[2, r, c] > 200 else HIDDEN  # its body has bits in the color of a 3; it may sit on a blank
            elif pink[r, c] > 200 and 80 < green[r, c] < 500 and dark[r, c] < 100 and star[r, c] < 600 and tan[r, c] <= 140 and metal[r, c] <= 500 and hits[best, r, c] > 60:
                v = 21 + best  # a dizzy slime on grass: less of its body shows
                on_grass.add((r, c))
            elif cream[r, c] > 280 and yolk[r, c] > 280:
                v = LOTUS  # a lotus flower: a match next to it opens it, with a number on a pad below
            elif lime[r, c] > 700:
                v = WALL  # a green hat ("5/7"): wants the cells around it cleared too
                green_hats.append((r, c))
            elif chosen[r, c] and pale[:, r, c].max() > 90:
                v = int(pale[:, r, c].argmax()) + 1
            elif tan[r, c] > 140 and hits[best, r, c] > 60:
                v = RING + best + 1
            elif tan[r, c] > 140 and pale[:, r, c].max() > 120:
                v = RING + int(pale[:, r, c].argmax()) + 1  # tapped
            elif face[r, c] > 350 and band[r, c] > 30:
                v = WALL  # a magic hat: it wants the 8 cells around it cleared
                hats.append((r, c))
            elif face[r, c] > 350:
                v = FACE  # a slime that hides its number
            elif icy[r, c] > 700 and dark[r, c] < 300:
                v = ICE
            elif hits[best, r, c] > 90 and metal[r, c] > 500:
                x, y = xs[c, 20], ys[r, 20]
                spot = [a[y - 27:y - 20, x + d - 4:x + d + 5] for d in (-13, 0, 13)]
                lamps = sum(((q[..., 1] > 170) & (q[..., 0] < 130) & (q[..., 2] > 130)).sum() >= 4 for q in spot)
                v = best + 1 + 30 * max(lamps, 1)
            elif hits[best, r, c] > 90 and dark[r, c] < 300 and green[r, c] < 500 and gold[r, c] <= 150:
                v = NONE  # a number's color on an unknown background: a balloon, or something new
            elif hits[best, r, c] > 90:
                goal = dark[r, c] < 300 or (want & set(DIGITS[best + 1]) and digit(ink[best][r, c], best + 1) in want)
                v = best + 1 + (20 if gold[r, c] > 150 else 10 if goal else 0)
            elif dark[r, c] > 900:
                v = BLANK
            elif metal[r, c] > 450:
                v = WALL  # a boulder: it stays
            elif stone[r, c] > 900:
                v = ROCK
            else:
                k = max(dim, key=lambda k: dim[k][r, c])
                v = NONE if glow[r, c] <= 500 else 20 + k if dim[k][r, c] > 120 else FACE
            if v > RING:
                y, x = ys[r, 20], xs[c, 20]
                edge = [np.median(q.reshape(-1, 3), 0) for q in (a[y - 26:y - 20, x - 26:x - 20], a[y - 26:y - 20, x + 21:x + 27], a[y + 21:y + 27, x - 26:x - 20], a[y + 21:y + 27, x + 21:x + 27])]
                if sum(q[1] > 90 and q[2] > 110 and q[1] > q[0] + 10 for q in edge) >= 3:
                    v = -10 - (v - RING)  # a frozen ring: nothing to match until the ice is gone
            if v in (21, 24) and (r, c) not in on_grass:
                v = 20 + shining(cells[r, c], v - 20)
            elif v == 25 and pink[r, c] <= 480 and ((R[r, c] > 200) & (B[r, c] > 95)).sum() > 220:
                v = 23  # pink looks orange on a slime
            if MELT and v in (NONE, ICE, ROCK, FACE):
                v = frozen(a, ys[r, 20], xs[c, 20]) or v
            if v in (NONE, ICE, ROCK, FACE):
                v = frosty(a, ys[r, 20], xs[c, 20]) or v
            if v in (ICE, ROCK):
                v = under(a, ys[r, 20], xs[c, 20]) or v
            if want and plain_ice(v) and wanted_ice(a, ys[r, 20], xs[c, 20], v, want):
                v -= 5
            line.append(ICE if v == LOTUS else v)
        if line.count(NONE) >= 8 and not whole:
            break
        out.append(line)
    if HOLES[0]:
        inner = cells[:, :, 3:38:2, 5:36:2].reshape(rows, COLS, -1, 3)
        plain = (abs(inner - np.median(inner, 2, keepdims=True)).sum(3) > 8).mean(2) < 0.02
        never = [all(v == BLANK and plain[r, c] for c, v in enumerate(row)) for r, row in enumerate(out)]  # below the board there are no numbers either
        for r, row in enumerate(out):
            if int((Y0 + DY * r) / 2) + o < 925 and not never[r]:
                end = COLS
                while r + 1 < len(out) and never[r + 1] and row[end - 1] == BLANK and plain[r, end - 1]:  # the last row was never full
                    end -= 1
                out[r] = [HOLE if v == BLANK and plain[r, c] and c < end else v for c, v in enumerate(row)]
    for r, c in blue_hats:
        if r < len(out):
            n = hat_wants(a, ys[r, 20], xs[c, 20])
            near = sum(out[y][x] not in (BLANK, WALL) for y in range(max(r - 1, 0), min(r + 2, len(out))) for x in range(max(c - 1, 0), min(c + 2, COLS)))
            out[r][c] = MAGIC - max(min(near, 8) if n is None else n, 1)
    for r, c in green_hats:  # the solver fills them first: a full one throws new grass on the board
        near = sum(out[y][x] not in (BLANK, WALL) for y in range(max(r - 1, 0), min(r + 2, len(out))) for x in range(max(c - 1, 0), min(c + 2, COLS))) if r < len(out) else 0
        n = hat_wants(a, ys[r, 20], xs[c, 20])
        if r < len(out):
            out[r][c] = HAT - max(min(near, 8) if n is None else n, 1)
    for r, c in hats:
        for y in range(max(r - 1, 0), min(r + 2, len(out))):
            for x in range(max(c - 1, 0), min(c + 2, COLS)):
                if 0 < out[y][x] < 10:
                    out[y][x] += 10
                elif plain_ice(out[y][x]):
                    out[y][x] -= 5
    STARS[1] = False
    if (star > 1000).any() and (STARS[0] or out and not any(out[-1])) and not pairs(out):  # nothing else left, also not
        # further down: matches go through a starfish if the cell below is blank
        rim = cells[:, :, [0, 1, 39, 40]][:, :, :, [0, 1, 39, 40]].reshape(rows, COLS, -1, 3)
        bare = (((rim[..., 1] < 60) & (rim[..., 2] < 130)).mean(2) > 0.6) & (green < 40)  # no ice and no grass shows around it
        out = [[BLANK if v == HIDDEN and star[r, c] > 1000 and bare[r, c] else v for c, v in enumerate(row)] for r, row in enumerate(out)]
        STARS[1] = bool(pairs(out))
    if not whole and (sum(v == NONE for row in out for v in row) * 2 > len(out) * COLS or not any(v > 0 for row in out for v in row)):
        return []  # an offer or another picture, not a board
    return out

# Buttons that are safe to press, numpop_<tapX>_<tapY>_<x>_<y>.png: a half-size crop with its top-left corner at x,y.
BUTTONS = [(np.asarray(Image.open(os.path.join(HERE, n)).convert('RGB'), dtype=np.int16), list(map(int, n[7:-4].split('_'))))
           for n in sorted(os.listdir(HERE)) if n.startswith('numpop_')]

SKY = (540, 140)  # nothing to press here, whatever pops up
PAY = False  # pay 180 coins for more numbers when a level is nearly won? Off since 2027-01-01: see "Coins" in HANDOFF.md
BOMBS, SPARE = 3, 3  # bombs in one try, and how many always stay in stock
HARD = set()  # levels that may take all bombs but one
PONDER = 1.0  # seconds to think about a board with slimes: in nm_lab/sim2.py 1 s won about 60% of such levels, 0.15 s about 10%
OFFER = 8  # seconds after a level opens in which an offer may still slide in: no taps in PRICE then
PRICE = (130, 1560, 950, 1860)  # price buttons of offers are in here: x, y to x, y

def button(a):
    for ref, (tx, ty, x, y) in BUTTONS:
        got = a[y // 2:y // 2 + ref.shape[0], x // 2:x // 2 + ref.shape[1]]
        if np.abs(got - ref).mean() < 14:
            return tx, ty
    # The band with the level's target: "Tap to play" below it blinks, so look at the band itself.
    if all(np.abs(a[y, x] - (112, 28, 148)).sum() < 40 for x in (30, 510) for y in (420, 500, 560)) and a[800, 30].sum() < 60:
        return SKY

# "Continue?" when no pair is left: 180 game coins bring more numbers. The picture has the price in it, so another price
# never fits. Next to it is a video button, and real-money offers are far below: only ever tap the middle of this one.
REVIVE, REVIVE_AT = np.asarray(Image.open(os.path.join(HERE, 'numrevive_180.png')).convert('RGB'), dtype=np.int16), (90, 570)

def revivable(a):
    (x, y), (h, w) = REVIVE_AT, REVIVE.shape[:2]
    return np.abs(a[y:y + h, x:x + w] - REVIVE).mean() < 10

KERNELS = []
for half, arm in ((13, 2.5), (9, 1.6)):  # the usual X and the small one in a round button
    yy, xx = np.mgrid[-half:half + 1, -half:half + 1]
    aside = np.minimum(abs(yy - xx), abs(yy + xx)) / 2 ** 0.5
    KERNELS.append(np.where((aside < arm) & (np.hypot(yy, xx) < half), 1.0, np.where(aside > arm * 2.4, -1.0, 0.0)))

def cross(im):
    """Where the X in the top right corner of a popup is, if there is one: white, or purple on a light popup. The
    price buttons are far below."""
    from scipy.signal import fftconvolve
    a = np.asarray(im.crop((400, 80, 530, 460)), dtype=np.int16)
    best = (0, 0, 0)
    for mask in (a.min(2) > 215, (a[..., 0] < 150) & (a[..., 1] < 100) & (a[..., 2] > 110) & (a[..., 2] < 225)):
        for k in KERNELS:
            fit = fftconvolve(np.where(mask, 1.0, -1.0), k[::-1, ::-1], mode='same') / np.abs(k).sum()
            h = len(k) // 2
            fit[:h] = fit[-h:] = 0
            fit[:, :h] = fit[:, -h:] = 0
            y, x = np.unravel_index(fit.argmax(), fit.shape)
            best = max(best, (float(fit[y, x]), int(x), int(y)))
    return best[0], (400 + best[1]) * 2, (80 + best[2]) * 2

def lesson(a):
    """The pair to match while a lesson dims the rest of the board. An offer has no lit board cells (dark ones with a
    number), so nothing in it is ever taken for a pair."""
    lit = read(a, whole=True)
    if sum(0 < v < 6 for row in lit for v in row) >= 4 and pairs(lit):
        return max(pairs(lit), key=lambda p: gain(lit, p))

def screencap():
    for _ in range(4):
        try:
            png = subprocess.run(ADB + ['exec-out', 'screencap -p'], stdin=subprocess.DEVNULL, capture_output=True, timeout=30).stdout
            return Image.open(io.BytesIO(png)).convert('RGB').resize((540, 1140))
        except Exception:
            time.sleep(1)
    raise SystemExit('STOPPED: screenshot failed')

def clear_read(a, o):
    """Reads the board, and unclear cells again without the pale tint of a tapped tile."""
    rows = 12 if o < 25 else 11
    b = read(a, o=o, rows=rows)
    opened = STARS[1]
    pale = {(int(round((y - 2 * o - Y0) / DY)), int(round((x - X0) / DX))) for x, y in selected(a)}  # a pale 8 looks like a 5
    if pale or any(v in (ROCK, NONE) for row in b for v in row):
        bare = np.clip((a - np.array((72, 60, 72))) / 0.6, 0, 255).astype(np.int16)
        again = read(bare, rows=rows, whole=True, o=o)
        for row, new in zip(b, again):
            for c, v in enumerate(row):
                if v in (ROCK, NONE) and new[c] > 0:
                    row[c] = new[c]
        for r, c in pale:
            if r < len(b) and 0 < b[r][c] < 20 and 0 < again[r][c] < 20:
                b[r][c] = again[r][c] % 10 + b[r][c] // 10 * 10
    STARS[1] = opened
    return b

def aim(board):
    """No goal in sight, but the level is not won: a hat still wants numbers next to it. Clearing whatever goes makes
    rows vanish, and that brings new ones there. So every number is a goal then."""
    return [[v + 10 if 0 < v < 10 else v for v in row] for row in board] if not goals(board) else board

def starfish(board, slimes, before=False):
    """planner.SLIMES for a board with slimes: how many are to come, plus 100 if the starfish sit diagonal to the slime, 200 if
    above, below and beside it, 300 if there are none now. before: whether starfish were seen in this level. 600: a blue slime."""
    if planner.COLD[0]:
        return slimes
    at = [(r, c) for r, row in enumerate(board) for c, v in enumerate(row) if 20 < v < 30]
    kinds = [0, 0]
    for r, c in at if len(at) == 1 else ():
        for y in range(max(r - 1, 0), min(r + 2, len(board))):
            for x in range(max(c - 1, 0), min(c + 2, COLS)):
                if board[y][x] == HIDDEN:
                    kinds[y == r or x == c] += 1
    return slimes + (100 if kinds[0] > max(kinds[1], 1) else 200 if kinds[1] > 1 else 300 if before else 0)

def bombs_needed(board, slimes):
    """How many bombs would collect all that is left: one for each slime, and for each 3x3 area around a number that covers the
    other goals. 99 if something is left that a bomb is not known to clear: ice, lotus flowers, stone, hats, boxes."""
    left = {(r, c) for r, row in enumerate(board) for c, v in enumerate(row) if 10 < v < 20}
    if any(v in (ROCK, ICE, NONE) or v < -10 and not plain_ice(v) or 30 < v < RING for row in board for v in row):
        return 99
    at = [(r, c) for r, row in enumerate(board) for c, v in enumerate(row) if 0 < v < 30]
    near = lambda q: {p for p in left if abs(p[0] - q[0]) < 2 and abs(p[1] - q[1]) < 2}
    n = slimes
    for r, c in at:
        if slimes and 20 < board[r][c] < 30:
            left -= max((near(q) for q in at if abs(q[0] - r) < 2 and abs(q[1] - c) < 2), key=len)
    while left:
        left -= max((near(q) for q in at), key=len)
        n += 1
    return n

def togo(board, slimes):
    """Goals left. The board shows one slime at a time, the target box how many are wanted."""
    return goals(board) + (slimes - sum(20 < v < 30 for row in board for v in row) if slimes else 0)

def open_holes(board):
    return [[BLANK if v == HOLE else v for v in row] for row in board]

def until_hole(line):
    """The plan up to a match that leaves nothing but a hole in a row: not known whether such a row goes away."""
    bare = lambda b: sum(HOLE in row and not any(v not in (BLANK, HOLE) for v in row) for row in b)
    for i, (b, pair) in enumerate(line):
        if bare(after(b, pair)) > bare(b):
            return line[:i + 1]
    return line

def same(a, b):
    """Whether two pictures show the same board in the same place. The game's own hint (a pair in yellow frames, its
    numbers hop) comes after some idle seconds and changes the picture, but not the board."""
    if (np.abs(a[242:954:2, 14:526:2] - b[242:954:2, 14:526:2]).sum(2) > 90).mean() < 0.0005:  # a third of a digit
        return True
    o, k = grid(a), grid(b)
    if o is None or k is None or abs(o - k) > 1:
        return False
    x, y = clear_read(a, o), clear_read(b, k)
    odd = lambda v: v < 0 or v > 20 and v < 30  # slimes and stars move: what is read there changes, not the board
    return bool(x) and len(x) == len(y) and all(v == w or odd(v) and odd(w) for p, q in zip(x, y) for v, w in zip(p, q))

def calm(d):
    """The mean difference without the worst fifth of the blocks: a selected number, a slime or its stars look different."""
    n = max(len(d) // 29, 1)
    d = np.sort(d[:len(d) // n * n].reshape(n, len(d) // n, 9, 28).mean((1, 3)).ravel())
    return d[:max(len(d) * 4 // 5, 7)].mean()

def join(top, low):
    """The whole board from its top and bottom views (rows, offset, picture), and the row where the bottom view
    starts. Found by comparing the pictures: matched numbers stay faintly visible, so no two rows look alike."""
    (rows, o1, a), (more, o2, b) = top, low
    y0, y1, best = int(Y0 / 2) - 24, 950, []
    for k in range(13):  # 24 rows: only half a row shows in both
        mid = int(round(DY / 2 * k)) + o1 - o2
        fits = [calm(np.abs(a[y0 + d:y1, 18:522:2] - b[y0:y1 - d, 18:522:2]).mean(2)) for d in range(max(mid - 3, 0), mid + 3) if y1 - y0 - d >= 30]
        if fits:
            best.append((min(fits), k))
    best.sort()
    if not rows or not more or best[1][0] < (1.6 if best[0][0] < 1 else 1.4 if best[0][0] < 2 else 2.5) * best[0][0] or best[0][0] > 16:
        return None, 0
    k = best[0][1]
    return rows[:k] + more, k

def place(top, low, px):
    """The row of the top view where the lower one starts, after a slow drag of px (half size). A board that is nearly empty
    gives join() nothing to compare, so the way it went decides, less what the phone loses until it takes it for a drag."""
    (rows, o1, a), (more, o2, b) = top[:3], low[:3]
    y0, y1, best = int(Y0 / 2) - 24, 950, []
    for k in range(16):
        mid = int(round(DY / 2 * k)) + o1 - o2
        if px - 95 <= mid <= px + 12:
            fits = [calm(np.abs(a[y0 + d:y1, 18:522:2] - b[y0:y1 - d, 18:522:2]).mean(2)) for d in range(max(mid - 3, 0), mid + 3) if y1 - y0 - d >= 30]
            best.append(((min(fits) if fits else 5) + abs(mid - px + 40) / 60, k))
    return min(best)[1] if best and min(best)[0] < 18 else None

def strip(a, low=False):
    """The middle row of a 25-row board, from the part that shows below the top view (or above the bottom one). It never
    shows whole. Anything but a number or a blank is NONE."""
    want, out = {min(d, 10 - d) for d in crowned(a)}, []
    for c in range(COLS):
        x = int((X0 + DX * c) / 2)
        q = a[244:262, x - 20:x + 21] if low else a[932:950, x - 20:x + 21]
        ink = [int((np.abs(q - k).sum(2) < 50).sum()) for k in COLORS]
        dark = (np.abs(q - DARK).sum(2) < 40).sum() > 400
        grass = ((q[..., 1] > 80) & (q[..., 0] < 60) & (q[..., 2] < 60)).sum() > 400
        k = int(np.argmax(ink)) + 1
        light = q[q.max(2) > 120]
        blues = (((q[..., 0] < 110) & (q[..., 1] > 120) & (q[..., 2] > 200)) | ((q[..., 0] < 60) & (q[..., 1] > 60) & (q[..., 1] < 170) & (q[..., 2] > 170))).mean()
        rim = [a[250:260, x - 28:x - 23], a[250:260, x + 24:x + 29]] if low else [a[934:938, x - 27:x - 22], a[934:938, x + 23:x + 28]]
        if blues > 0.4 and all(((z[..., 1] < 40) & (z[..., 0] < 120)).mean() > 0.5 for z in rim):
            out.append(MAGIC - 4)  # a blue hat; its number does not show
            continue
        if max(ink) >= 6 and sorted(ink)[-2] * 2 < max(ink) and (dark or grass):  # a 1 shows as little as 6
            out.append(k + (10 if grass or k in want else 0))  # its shape is cut off, so any number of a wanted color counts
        elif dark and max(ink) < 3 and len(light) < 6:
            out.append(BLANK)
        elif len(light) > 8 and max(ink) < 3 and np.median(np.ptp(light, axis=1)) < 25:
            out.append(WALL)
        else:
            q = q.reshape(-1, 3)
            out.append(ICE if np.median(q[:, 2]) > max(np.median(q[:, 0]) + 25, 110) else NONE)
    return out

SPENT = {}  # seconds per level: thinking, tapping, scrolling, batches

def timed(name, f):
    def run(*args, **kw):
        t = time.time()
        try:
            return f(*args, **kw)
        finally:
            SPENT[name] = SPENT.get(name, 0) + time.time() - t
            SPENT[name + ' n'] = SPENT.get(name + ' n', 0) + 1
    return run

plan, solve, join = timed('think', plan), timed('think', solve), timed('join', join)

PID = '/data/local/tmp/nummatch.pid'  # the screenrecord of this bot, to stop only that one
END = ('p=$(cat %s 2>/dev/null); for k in 2 15 9; do [ -n "$p" ] && grep -q screenrecord /proc/$p/cmdline 2>/dev/null && kill -$k $p && sleep 0.4; done; '
       'rm -f %s' % (PID, PID))
RECORD = 'echo $$ > %s; exec screenrecord --output-format=h264 --size 540x1140 --bit-rate 6000000 --time-limit 170 -' % PID

class Eyes(Video):
    blind, since = -1, 0.0  # pictures up to this one are out of date; when the video was restarted
    gap = 10  # seconds until the next restart is allowed: longer each time, a slow phone gets slower with every new one
    def restart(self):
        wait = time.time() - self.since
        if wait > self.gap:  # a new stream takes a while to start: do not stop that one too
            self.gap = min(self.gap * 2, 120) if wait < 180 else 10
            self.blind, self.since = self.seq, time.time()
            for p in self.procs:
                p.kill()
    def run(self):
        """Like Video.run(), but it ends the old screenrecord on the phone before the next one starts (killing adb here ends it
        only when it has its next picture to send), and pauses longer and longer when a stream ends without a picture."""
        size, empty = 540 * 1140 * 3, 0
        while self.alive:
            try:
                subprocess.run(ADB + ['shell', END], stdin=subprocess.DEVNULL, capture_output=True, timeout=15)
            except subprocess.TimeoutExpired:
                empty += 1  # the phone does not answer
                time.sleep(min(2 ** empty, 60))
                continue
            rec = subprocess.Popen(ADB + ['exec-out', RECORD], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
            ff = subprocess.Popen(['ffmpeg', '-loglevel', 'quiet', '-probesize', '32', '-analyzeduration', '0', '-flags', 'low_delay', '-threads', '1',
                                   '-f', 'h264', '-i', 'pipe:0', *KEEP, '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1'],
                                  stdin=rec.stdout, stdout=subprocess.PIPE)
            rec.stdout.close()  # ffmpeg has it
            self.procs, got = [rec, ff], 0
            while self.alive:
                d = ff.stdout.read(size)
                if len(d) < size:
                    break
                got += 1
                with self.cv:
                    self.seq, self.data = self.seq + 1, d
                    self.cv.notify_all()
            for p in (rec, ff):
                p.kill()
                p.wait()
            ff.stdout.close()
            empty = 0 if got else empty + 1
            if empty:
                time.sleep(min(2 ** empty, 60))
    def frame(self, after, timeout=0.05):
        with self.cv:
            self.cv.wait_for(lambda: self.seq > max(after, self.blind), timeout)
            return self.seq, self.seq > self.blind and self.data and Image.frombytes('RGB', (540, 1140), self.data)

def stock(a, x=104):
    """The number of free hammers on the badge of the hammer, None if it is not there."""
    from scipy import ndimage as nd
    box = a[1019:1046, x:x + 30]
    if ((box[..., 0] > 200) & (box[..., 1] < 80) & (box[..., 2] < 80)).sum() < 100:
        return None
    lab, n = nd.label(box.min(2) > 150)
    got = []
    for m, (sy, sx) in enumerate(nd.find_objects(lab)):
        part = lab[sy, sx] == m + 1
        if part.sum() > 12 and 8 <= part.shape[0] <= 16 and part.shape[1] <= 12:
            look = shape(part)
            fit = sorted((np.abs(look - SHAPES[d]).sum(), d) for d in SHAPES)
            if part.shape[1] > 5 and look[7:11, 5:7].any() and fit[1][0] - fit[0][0] < 8:
                left, right, low = look[3:8, :3].mean(), look[3:8, -3:].mean(), look[10:14, :3].mean()  # its open sides tell more
                if 0.5 <= left <= 0.6 or 0.5 <= right <= 0.6:
                    return 35  # not clear
                got.append((sx.start, 3 if left < 0.5 else (6 if low > 0.6 else 5) if right < 0.5 else 8 if low > 0.6 else 9))
                continue
            got.append((sx.start, 1 if part.shape[1] <= 5 else 0 if not look[7:11, 5:7].any() else fit[0][1]))
    return int(''.join(str(d) for _, d in sorted(got))) if got else None

def coins_shown(a):
    """The coins at the top right of a level, None if they cannot be read for sure."""
    from scipy import ndimage as nd
    if not in_level(a):
        return None
    lab, n = nd.label(a[55:82, 448:528].min(2) > 190)
    got = []
    for m, (sy, sx) in enumerate(nd.find_objects(lab)):
        part = lab[sy, sx] == m + 1
        if 15 <= part.shape[0] <= 20 and 4 <= part.shape[1] <= 16:
            look = shape(part)
            fit = sorted((np.abs(look - SHAPES[d]).sum(), d) for d in SHAPES)
            zero = part.shape[1] > 9 and not look[7:11, 5:7].any() and fit[0][1] != 4  # both are empty in the middle
            if not zero and fit[0][0] > 60:
                return None
            got.append((sx.start, 0 if zero else fit[0][1]))
        elif part.sum() > 20:
            return None  # a digit that does not look like one
    got = ''.join(str(d) for _, d in sorted(got))
    return int(got) if len(got) > 1 and got[-1] == '0' and got[0] != '0' else None  # always tens

def selected(a):
    """Screen positions of the numbers that are selected (a lighter tile)."""
    o, out = grid(a), []
    if o is None:
        return out
    for r in range(12):
        for c in range(COLS):
            y, x = int((Y0 + DY * r) / 2) + o, int((X0 + DX * c) / 2)
            t = a[y - 24:y + 25, x - 24:x + 25]
            if y > 925 or t.shape[:2] != (49, 49):
                continue
            rim = np.concatenate([t[:4].reshape(-1, 3), t[-4:].reshape(-1, 3), t[4:-4, :4].reshape(-1, 3), t[4:-4, -4:].reshape(-1, 3)])
            m = np.median(rim, 0)
            t = a[y - 26:y + 27, x - 26:x + 27]
            bare = all(np.abs(np.median(q.reshape(-1, 3), 0) - (105, 62, 114)).sum() < 40 for q in (t[:5, :5], t[:5, -5:], t[-5:, :5], t[-5:, -5:]))  # not three: sparks look light too
            if bare or np.abs(m - (74, 137, 69)).sum() < 20:  # the corners are light: plain or on a lily pad; grass covers them
                out.append((X0 + DX * c, 2 * y))
    return out

class Player:
    lost, paid, synced, reopened = 0, False, 0, 0.0
    vain = 99  # with this many rows or more brief() is not tried again
    low, half = (None, 99), False  # the try and the rows of its board in the last survey(); whether its second view is only half a scroll down
    mate = False  # the next tap is the second number of a match, after a scroll
    locks = ()  # matches of this try that did not go: (the pair, its numbers, rows with numbers then)
    rounds = ()  # the boards of this try on which the same first match was tapped: how often, see finish_huge()
    hunt = False  # whether the goal is a crowned number that only a ring can show
    ranged, unquick = None, 0  # how far the slow scan saw the board scroll, and how often three() failed with that
    bombed, flipped, starry, lost = (None, 0, 0), False, None, 0  # defaults for the tests, which skip __init__

    def __init__(self):
        self.sh, self.eyes, self.ad = Shell(), Eyes(), None
        self.flat = 0  # times that a full board looked the same after scrolling
        self.seen_last = None  # the last picture from look()
        self.seen = None  # the last picture from look(), until the next tap
        self.ended = None, None  # the board before the matches that should have won the level, and the first of them
        self.refused, self.synced, self.restarted = 0, 0, False  # refused matches and restarts for them in this try; a restart just now
        self.purse = []  # the last readings of the coins
        self.starry = None  # the last level in which starfish were seen
        self.bombed = [None, 0, 0]  # level and try, bombs used in it, times that no bomb could be used
        self.flipped = False
        self.slips = 0  # refused matches in this try that a swipe explains
        self.shoot = False  # keep a picture of the next board: what a restart changed
        self.unmeasured = 0  # times that measure() found nothing
        self.reopened = 0.0  # when the game was restarted last
        self.tapped = time.time()
        threading.Thread(target=self.watch, daemon=True).start()
        self.counted = []  # the last numbers read from the badge of the hammer
        self.showing = None  # the view of the last survey() that shows, None if it is the last one
        self.unsure = 0  # times in a row that the board changed before a hammer
        self.nohelp = None  # the last board on which a hammer would not help
        self.coins = json.load(open(STATE)).get('coins', 0) if os.path.exists(STATE) else 0  # at least this many: wins are not added
        if os.path.exists(os.path.join(HERE, 'coins.txt')):  # the number the game shows, put there by hand
            with open(os.path.join(HERE, 'coins.txt')) as f:
                self.coins = int(f.read())
            os.remove(os.path.join(HERE, 'coins.txt'))
            print('coins: %d' % self.coins, flush=True)
        self.hammers, self.struck = json.load(open(STATE)).get('hammers', 0) if os.path.exists(STATE) else 0, 0  # free hammers left, used in this try
        self.left, self.lost, self.paid = 99, 0, False  # goals left when last seen, failed tries of this level, coins spent in this try
        self.huge = False  # the board needs more than two views: finish_huge()
        self.depth = {}  # (rows, offset) that the board of this level scrolls: how often seen

    def tap(self, spots, extra=None):
        """Raw touches one after the other, only while the game itself is in front."""
        self.tapped = time.time()
        parts = [extra] if extra else []
        if spots and self.seen is not None:
            spots = self.cleared(spots)
        for x, y in spots:
            parts += [self.sh.events([(3, 47, 0), (3, 57, int(time.time() * 100 + len(parts)) % 60000), (1, 330, 1), (3, 48, 8), (3, 58, 100),
                                      (3, 53, int(x) * 2 // 3), (3, 54, int(y) * 2 // 3), (0, 0, 0)]),
                      'sleep 0.02', self.sh.events([(3, 57, -1), (1, 330, 0), (0, 0, 0)])] + (['sleep %.3f' % GAP] if GAP else [])
        return 'NOTFRONT' not in self.sh.ask('if dumpsys activity activities | grep mResumedActivity | grep -q %s; then %s; else echo NOTFRONT; fi' % (MAIN, '; '.join(parts)))

    def watch(self):
        """Says so in the log when nothing was tapped for two minutes: the bot hangs somewhere."""
        while True:
            time.sleep(10)
            if time.time() - self.tapped > 120:
                self.tapped = time.time()
                print('Error: nothing tapped for 2 minutes, level %d' % self.level, flush=True)
                faulthandler.dump_traceback(all_threads=True)

    def cleared(self, spots):
        """The taps for a match, if a number is selected already (by a swipe that began on it, or a tap that got lost)."""
        (a, t), self.seen = self.seen, None
        mate, self.mate = self.mate, False
        if mate:  # the first number of this match was tapped in the other view: it is meant to be selected
            return spots
        if time.time() - t > 3 or len(spots) < 2 or not all(500 < y < 1880 for _, y in spots[:2]):
            return spots
        near = lambda p, q: abs(p[0] - q[0]) < 30 and abs(p[1] - q[1]) < 30
        for q in selected(a)[:1]:
            if near(q, spots[0]):
                return spots[1:]  # one more tap would only let it go
            if near(q, spots[1]):
                return spots[:1] + spots[2:]
            if not PRICE[0] < q[0] < PRICE[2]:  # an offer may slide in
                return [q] + list(spots)  # let it go, or it matches with the wrong number
        return spots

    def away(self):
        """True while something else is in front. A full-screen ad inside the game is closed with Back, never by
        tapping in it; one that ignores Back for AD_MAX seconds is closed by restarting the game. Another app is
        left alone."""
        front, now = self.sh.ask('dumpsys activity activities | grep mResumedActivity'), time.time()
        if MAIN in front:
            if self.ad:
                print('AD closed after %.0fs, %s' % (now - self.ad, time.strftime('%H:%M')), flush=True)
            self.ad = None
            return False
        if PKG + '/' not in front:
            if self.ready():  # a phone that hangs shows other things: nothing was touched meanwhile, look again
                return True
            raise SystemExit('STOPPED: another app is in front')
        if not self.ad:
            self.ad = now
            print('AD: ' + front.split('/')[-1].split(' ')[0], flush=True)
        if now - self.ad > AD_MAX:
            print('AD does not close: restarting the game', flush=True)
            self.reopen()
            self.ad = None
        elif now - self.ad > 2:
            self.sh.ask('dumpsys activity activities | grep mResumedActivity | grep %s/ | grep -qv %s && input keyevent 4' % (PKG, MAIN))
        time.sleep(0.7)
        return True

    def stop(self, msg):
        _, im = self.eyes.frame(0)
        if im:
            im.save(os.path.join(HERE, 's.png'))
        raise SystemExit(msg)

    def view(self, low):
        """Scrolls to the top or the bottom of the board and reads it."""
        self.tap([], '; '.join(['input swipe 70 %d 70 %d 200; sleep 0.4' % ((1690, 600) if low else (600, 1690))] * 2))
        a = np.asarray(screencap(), dtype=np.int16)
        o = grid(a)
        return clear_read(a, o), o, a

    def drag(self, y0, y1, steps=5, hold=0):
        """Shell command for a quick swipe, with raw touches: "input swipe" takes a second. It begins on an empty cell of
        an outer column if there is one, since a swipe selects the number it begins on."""
        x, im = 47, self.eyes.frame(-1, 0)[1]
        if im:
            a = np.asarray(im, dtype=np.int16)
            o = grid(a)
            b = clear_read(a, o)
            best = None
            for r, row in enumerate(b):
                y = int(Y0 + DY * r) + 2 * o
                for c in (0, 8, 7) + ((6, 5, 4, 3, 2, 1) if y < 1400 else ()):  # not where the price button of an offer would be
                    if 545 < y < 1890 and abs(y - y0) < 180 and (row[c] in (BLANK, WALL, ROCK, ICE) or row[c] < -10):
                        cost = abs(y - y0) + (0 if row[c] == BLANK else 60)  # stones, ice and flowers cannot be selected either
                        if best is None or cost < best[0]:
                            best = cost, int(X0 + DX * c), y - y0
            if best:
                x, y0, y1 = best[1], y0 + best[2], min(max(y1 + best[2], 440), 1900)
        down = [(3, 47, 0), (3, 57, int(time.time() * 100) % 60000), (1, 330, 1), (3, 48, 8), (3, 58, 100), (3, 53, x * 2 // 3 if x != 47 else 47), (3, 54, y0 * 2 // 3), (0, 0, 0)]
        moves = [[(3, 54, (y0 + (y1 - y0) * k // steps) * 2 // 3), (0, 0, 0)] for k in range(1, steps + 1)]
        up = ('sleep %.2f; ' % hold if hold else '') + self.sh.events([(3, 57, -1), (1, 330, 0), (0, 0, 0)])  # hold: with 0.2 s the board drifts on for 1.7 s, with 0.6 s it stops
        return '; sleep 0.012; '.join([self.sh.events(e) for e in [down] + moves] + [up])

    def look(self, low=None, unlike=None):
        """Scrolls to the top or bottom if asked and reads the board from the video, once two pictures agree. A picture
        that still looks like unlike, the other view, may come from a frozen video: then a screenshot is taken."""
        if low is not None:
            self.tap([], self.drag(*(1780, 560) if low else (560, 1780)))
        time.sleep(0.2)
        seq, last, shown, end, again, why = -1, None, None, time.time() + 1.6, low is not None, []
        blind = 0
        while time.time() < end:
            seq, im = self.eyes.frame(seq, 0.1)
            if not im:
                break
            a = np.asarray(im, dtype=np.int16)
            small, shown = shown, a[242:954:3, 14:526:3]
            if small is None or (np.abs(shown - small).sum(2) > 40).mean() > 0.02:
                why.append('slides' if small is not None else 'first')
                time.sleep(0.04)
                continue  # the board still slides
            o = grid(a)
            b = clear_read(a, o)
            if b and last and last[0] == o and len(last[1]) == len(b) and all(u == v or u == FACE or v == FACE or 20 < u < 30 or 20 < v < 30 for p, q in zip(b, last[1]) for u, v in zip(p, q)):
                b = [[max(u, v) if FACE in (u, v) else u for u, v in zip(p, q)] for p, q in zip(b, last[1])]  # a slime may hide its number in one
                if unlike is not None and np.abs(a[242:954:3, ::3] - unlike[242:954:3, ::3]).mean() < 1:
                    if low is None and time.time() < end - 0.8:  # after a slow drag: the video may be a little late
                        time.sleep(0.05)
                        continue
                    if not again:
                        break
                    self.tap([], self.drag(*(1780, 560) if low else (560, 1780), steps=9))  # it did not scroll
                    last, end, again = None, time.time() + 1.4, False
                    time.sleep(0.2)
                    continue
                self.seen, self.seen_last = (a, time.time()), a
                n = stock(a)
                if n == 35:  # a 3 or a 5: the one it was, else the smaller one
                    n = self.hammers if self.hammers in (3, 5) else 3 if self.hammers < 5 else 5
                k = coins_shown(a)
                self.purse = (self.purse + [k])[-3:]
                if k is not None and k != self.coins and self.purse == [k] * 3:
                    print('  %d coins, not %d' % (k, self.coins), flush=True)
                    self.coins = k
                self.counted = (self.counted + [n])[-3:]
                if n is not None and n != self.hammers and self.counted == [n] * 3:  # used by hand, or won in a chest
                    print('  %d hammers, not %d' % (n, self.hammers), flush=True)
                    self.hammers = n
                return b, o, a
            if not b and last and not last[1] and last[0] == o and empty_view(a) and (unlike is None or np.abs(a[242:954:3, ::3] - unlike[242:954:3, ::3]).mean() >= 1):
                return b, o, a  # nothing but blanks: a screenshot would show the same
            if not b and last and not last[1] and not empty_view(a):
                blind += 1
                if blind == 3:
                    return b, o, a  # a popup or the win page, standing still
            why.append('none' if not b else 'differs %s' % ([(u, v) for p, q in zip(b, last[1]) for u, v in zip(p, q) if u != v][:4] if last else ''))
            last = o, b
            time.sleep(0.05)
        old, a = seq > 0 and im and np.asarray(im, dtype=np.int16), np.asarray(timed('shot', screencap)(), dtype=np.int16)  # slow: 2 s on WSL
        if unlike is not None and old is not False and old is not None and np.abs(old[242:954:3, ::3] - unlike[242:954:3, ::3]).mean() < 1 <= np.abs(a[242:954:3, ::3] - unlike[242:954:3, ::3]).mean() and not same(a, unlike):
            self.behind(a)
        self.seen_last, o = a, grid(a)
        if DBG:
            print('  shot: %s' % (why,), flush=True)
        return clear_read(a, o), o, a

    def behind(self, a):
        """Restarts the video if it does not show what the screenshot a shows, even a moment later."""
        for _ in range(4):
            im = self.eyes.frame(-1, 0)[1]
            if im and same(np.asarray(im, dtype=np.int16), a):
                return False
            time.sleep(0.15)
        print('  the video is behind: restarting it', flush=True)
        self.eyes.restart()
        return True

    def slow(self):
        """Why the phone cannot be used now, or None. Asks through an adb call of its own, which cannot block the bot."""
        t = time.time()
        try:
            out = subprocess.run(ADB + ['shell', 'dumpsys activity activities | grep mResumedActivity; dumpsys window windows | grep mCurrentFocus'], stdin=subprocess.DEVNULL, capture_output=True, timeout=12).stdout.decode(errors='ignore')
        except subprocess.TimeoutExpired:
            return 'no answer in 12 s'
        if 'Not Responding' in out:
            return 'something does not respond'
        if 'mResumedActivity' not in out:
            return 'the system does not answer'
        return None if time.time() - t < 3 else 'an answer took %.1f s' % (time.time() - t)

    def ready(self):
        """Waits, without touching anything, while the phone is slow or hangs. True if it had to wait: then look again
        before restarting anything. Gives up after 10 minutes."""
        why, start, good = self.slow(), time.time(), 0
        if not why:
            return False
        print('SLOW: %s, waiting for the phone, %s' % (why, time.strftime('%H:%M')), flush=True)
        while good < 3:  # three good answers in a row
            if time.time() - start > 600:
                raise SystemExit('STOPPED: the phone hangs (%s)' % why)
            time.sleep(10)
            self.tapped = time.time()  # for watch(): this is no hang of the bot
            now = self.slow()
            why, good = now or why, 0 if now else good + 1
        print('SLOW: over after %.0fs' % (time.time() - start), flush=True)
        return True

    def reopen(self):
        """Restarts the game, but not one restart right after the other. False if the phone was slow: nothing was restarted."""
        if self.ready():
            return False
        if time.time() - self.reopened < 120:
            print('SLOW: the last restart was %.0fs ago, waiting 30 s' % (time.time() - self.reopened), flush=True)
            time.sleep(30)
        self.reopened = self.tapped = time.time()
        self.sh.ask('am force-stop %s; am start -n %s' % (PKG, MAIN))
        time.sleep(6)
        HOLES[0], self.shoot = False, True
        return True

    def fresh(self, v):
        """The view from a screenshot instead of the video, which may have frozen."""
        a = np.asarray(timed('shot', screencap)(), dtype=np.int16)
        if same(a, v[2]):
            return v
        self.behind(a)
        o = grid(a)
        return clear_read(a, o), o, a

    def tall(self):
        """The row where the bottom view starts: 13 or 14 for boards of 25 or 26 rows, where the views do not overlap."""
        return max(self.depth, key=self.depth.get)[0] if self.depth else 0

    def edge(self, view):
        """Completes a view: a board that got shorter can leave it without a single number, which read() takes for no
        board. With 25 or 26 rows, the row cut off at the end of the top view is added, with 26 the one above the bottom view
        too, so that the bottom rows always start at row 13."""
        if not view[0] and empty_view(view[2]) and not button(view[2]):
            view[0].extend([BLANK] * COLS for _ in range(12))
        if len(view[0]) == 12 and self.tall() >= 13:
            if view[1] <= 1:
                view[0].append(strip(view[2]))
            elif self.tall() == 14 and view[1] >= 18:
                view[0].insert(0, strip(view[2], True))
        return view

    def spot(self, r, c, k, down, o):
        """Where to tap for a cell of the whole board. Of a cut-off row only the visible bit can be tapped."""
        y = Y0 + DY * (r - k - (self.tall() == 14) if down else r) + 2 * o
        return X0 + DX * c, max(min(y, 1886), 504)

    def measure(self, top, low, down):
        """Scrolls halfway to find the height of a board whose two views do not overlap."""
        self.tap([], self.drag(900, 1500, steps=8, hold=0.6) if down else self.drag(1500, 900, steps=8, hold=0.6))
        mid = self.look(None, self.seen_last)
        k1, k2 = join(top, mid)[1], join(mid, low)[1]
        self.look(down)
        print('  measured: bottom view starts at row %d (%d + %d)' % (k1 + k2, k1, k2), flush=True)
        if k1 and k2 and k1 + k2 <= 14:  # less than 13: the two views overlap after all, they only failed to join
            self.depth[k1 + k2, low[1]] = 1
        elif not (k1 and k2) and self.unmeasured < 1:
            self.unmeasured += 1  # a late picture, or a board that scrolls 17 rows or more: measure again, then the slow scan tells
        else:
            self.huge = True
            if k1 and k2 and k1 + k2 <= 20:
                self.depth[k1 + k2, low[1]] = 1  # three() can scan it

    def joined(self, top, low, down=True):
        """join(), with what was seen before: how far a board scrolls stays the same for the whole level, also when it
        gets shorter. A bottom view that did not scroll, or not all the way, is refused. down: the view that shows now."""
        blank = not low[0]
        self.edge(low)
        if self.tall() < 13:
            whole, k = join(top, low)
            if not whole and not self.depth and len(top[0]) == len(low[0]) == 12 and top[1] <= 1 and 18 <= low[1] <= 22:
                s, t = strip(top[2]), strip(low[2], True)
                same = all(u == v or NONE in (u, v) for u, v in zip(s, t))
                if blank:  # the height cannot be told
                    self.huge = True
                elif same and sum(u > 0 and u == v for u, v in zip(s, t)) >= 3:  # 25 rows: both views show a bit of the middle one
                    self.depth[13, low[1]] = 1
                else:
                    self.measure(top, low, down)
                if self.depth:
                    print('  %d rows' % (12 + self.tall()), flush=True)
            elif whole and k > 9 and not self.depth and not blank:  # only a strip shows in both views, and it can look alike by chance (level 543)
                self.measure(top, low, down)
                if not self.depth or self.tall() != k:
                    print('  joined at %d, measured %s' % (k, self.tall() or 'nothing'), flush=True)
                    return None, 0
        if self.tall() >= 13:
            o = max(self.depth, key=self.depth.get)[1]
            if not top[0] or not low[0] or top[1] > 1 or abs(low[1] - o) > 1:
                return None, 0
            self.edge(top)
            self.edge(low)
            return top[0] + low[0], 13
        if not top[0] or not low[0]:
            return None, 0
        if self.depth and (max(self.depth.values()) > 1 or not whole or k == 0):
            most, o = max(self.depth, key=self.depth.get)
            if top[1] > 1 or abs(low[1] - o) > 1 or np.abs(top[2][242:954:3, ::3] - low[2][242:954:3, ::3]).mean() < 1:
                return None, 0
            if whole and k and k != most:
                print('  joined at %d instead of %d' % (most, k), flush=True)
            whole = top[0][:most] + low[0]
            if k == most:
                self.depth[most, o] += 1
            return whole, most
        if whole and k == 0 and any(top[0][-1]) and self.flat < 5:  # full to the last row: more likely it did not scroll
            self.flat += 1
            return None, 0
        if whole and k:
            self.depth[k, low[1]] = self.depth.get((k, low[1]), 0) + 1
        return whole, k

    def across(self, slimes):
        """No pair in either view: look for one on the whole board, tap one half of it, scroll, tap the other."""
        if self.huge:
            return self.finish_huge() > 0
        top = self.look(False)
        low = self.look(True, top[2])
        o1, o2 = top[1], low[1]
        whole, k = self.joined(top, low)
        if self.huge:
            return self.finish_huge() > 0
        if whole and not slimes:
            whole = [[v % 10 if 20 < v < 30 else v for v in row] for row in whole]
        found = pairs(whole) if whole else []
        if not found:
            print('no pair on the whole board (%d rows, joined: %s)' % (len(whole or []), bool(whole)), flush=True)
            return False
        line = None if slimes else solve(whole, 0.8)
        pair = line[0][1] if line else choose(whole, found)
        print('ACROSS: %s of %d pairs' % (pair, len(found)), flush=True)
        if len(found) > 4:
            print('  plenty of pairs, slimes %s, views %s' % (slimes, [top[0], low[0]]), flush=True)
        down = True
        for r, c in sorted(pair, reverse=True):  # the lower one first: the bottom view is showing
            if down and r < k:
                self.look(False)
                down = False
            self.tap([self.spot(r, c, k, down, o2 if down else o1)])
        return True

    def finish(self):
        """Plays the end of a board taller than the screen with the solver. Returns the number of matches made."""
        if self.huge:
            return self.finish_huge()
        if not slime_goal(self.look()[2]):  # far fewer scrolls; slimes need a look every few matches anyway
            done = self.finish_huge()
            if done or self.covered:
                return done
        line, done, last, same = [], 0, None, 0
        dead, tried = set(), None  # matches that did not go on this very board, and the first one tapped last time
        age = 3  # matches since the slime came where it is (not known at first)
        hopped = False
        began, down = time.time(), False
        views, moved, k, whole = {False: self.look(False)}, True, 0, None  # moved: rows went away since the last look
        for turn in range(60):
            if turn:
                views[down] = self.edge(self.look())
            if not views[down][0] or button(views[down][2]):
                break  # a popup or the win page: leave it to play()
            slimes = slime_goal(views[down][2])
            if turn and done and not slimes:  # the last slime is gone: fewer scrolls, and hammers
                return done + self.finish_huge()
            planner.SLIMES = slimes or 3
            if not moved:
                # what the matches must have left, with the view that shows put over it
                guess = whole
                whole = whole[:k] + views[True][0] if down else views[False][0] + whole[len(views[False][0]):]
                if len(whole) == len(guess):  # a starfish came to sit on a blank: matches go through it
                    whole = [[BLANK if u == HIDDEN and v == BLANK else u for u, v in zip(p, q)] for p, q in zip(whole, guess)]
                other = whole[:k] if down else whole[len(views[False][0]):]
                odd = sum(u != v and not any(q in (FACE, HIDDEN) or 20 < q < 30 for q in (u, v)) for p, q in zip(guess, whole) for u, v in zip(p, q))
                moved = len(whole) != len(guess) or odd or any(v == HIDDEN for row in other for v in row) or \
                    slimes and sum(v == FACE or 20 < v < 30 for row in whole for v in row) != 1  # it went to the other view
            if moved:
                for _ in range(3):  # a match may still be flying in one of the pictures
                    views[not down] = self.look(not down, views[down][2])
                    down = not down
                    whole, k = self.joined(views[False], views[True], down)
                    if self.huge:
                        return done + self.finish_huge()
                    if whole:
                        break
            top, low = views[False], views[True]
            if not whole:
                print('FINISH: views do not join', flush=True)
                for name, v in (('top', top), ('low', low)):
                    Image.fromarray(v[2].astype(np.uint8)).save(os.path.join(HERE, 'new', 'nojoin%d_%s.png' % (self.level, name)))
                break
            if slimes:
                whole = [[NONE if v == FACE else v for v in row] for row in whole]
            else:
                whole = [[HIDDEN if v == FACE else v % 10 if 20 < v < 30 else v for v in row] for row in whole]
            if slimes:
                at = [(r, c) for r, row in enumerate(whole) for c, v in enumerate(row) if 20 < v < 30]
                if len(at) == 1 and hopped:
                    age = 0
                elif len(at) != 1 or age > 4:
                    age = 3
                hopped = False
            self.left = togo(whole, slimes)
            whole = aim(whole)
            same = same + 1 if whole == last else 0
            last = whole
            if not same:
                dead = self.blocked(whole)
            elif self.fresh((None, None, views[down][2]))[0] is not None:  # not refused: the video had frozen
                last, line, moved = None, [], True
                views[down] = self.edge(self.look(down))
                continue
            elif tried:
                self.refuse(dead, tried, whole, (top[2], low[2]))
                self.block([q for q in (tuple(tried), tuple(tried[::-1])) if q in dead], whole)
                if self.resync():
                    return done
            if same == 6:
                print('FINISH: matches do not go', flush=True)
                break
            if slimes:
                planner.SLIMES = starfish(whole, slimes, self.starry == self.level)
                if planner.SLIMES >= 100:
                    self.starry = self.level
                planner.SLIMES += 1000 * max(0, min(age, 4))
            if self.bomb(whole, down):
                down = down != self.flipped
                tried, last, line, moved, age = None, None, [], True, 0
                continue
            at = next((i for i, (x, _) in enumerate(line) if x == whole), None)
            line = line[at:] if at is not None else (goals(whole) and solve(whole, PONDER if slimes else 0.2)) or []
            if any(pair in dead for _, pair in line):
                line = []
            sure = bool(line)
            if not line and slimes == 1 and self.left <= 5 and self.hammers > 0 and self.struck < 2:  # nearly won: a hammer may help
                return done + self.finish_huge()
            if not line:  # no way to win seen: the best there is
                board = whole
                for pair in plan(whole, dead, 5 - age if slimes else BATCH, seconds=PONDER if slimes else None)[0]:
                    line.append((board, pair))
                    board = after(board, pair)
            hits = [i for i, (x, pair) in enumerate(line) if any(20 < x[r][c] < 30 for r, c in pair)]
            if slimes:  # it leaves after 5 matches, and the next one shows up somewhere else
                line = line[:min(hits[:1] + [4 - age]) + 1]
            if not slimes or not hits or hits[0] >= len(line):
                line = regroup(line, len(top[0]), k, down)
            line = self.saving(until_hole(line), slimes)
            print('FINISH: %.0fs, %d goals, %d rows, %s' % (time.time() - began, goals(whole), len(whole), '%d matches to go' % len(line) if sure else 'no way found'), flush=True)
            if not line:
                break
            if self.again(whole, line):  # two readings of the board that take turns are never the same twice in a row (level 646)
                line, last, tried, moved = [], None, None, True
                if self.resync():
                    return done
                if self.huge:
                    return done + self.finish_huge()
                continue
            tried = line[0][1]
            moved = same > 0 or self.refused > 0  # after a refusal the half out of view is not taken for granted
            spots = []  # taps for the view that shows, sent together: each call takes 0.2 s
            for i, (x, pair) in enumerate(line):
                fits = [d for d in (down, not down) if all(r >= k if d else r < len(top[0]) for r, c in pair)]
                if fits and fits[0] != down:  # both numbers show in the other view
                    if spots:
                        self.tap(spots)
                    spots, down = [], fits[0]
                    self.look(down)
                for second, cell in enumerate(sorted(pair, reverse=down)):
                    if not (cell[0] >= k if down else cell[0] < len(top[0])):
                        if spots:
                            self.tap(spots)
                        spots, down = [], not down
                        self.look(down)
                        self.mate = bool(second)
                    spots.append(self.spot(*cell, k, down, low[1] if down else top[1]))
                if len(spots) >= 12 or empties(x, pair):
                    self.tap(spots)
                    spots = []
                done += 1
                moved = moved or empties(x, pair) or any(x[r][c] > 60 for r, c in pair)  # rings and boxes get a new number
                whole = after(x, pair)
                if slimes:
                    age += 1
                    hopped = i in hits or age > 4
                    if hopped:  # its number stays behind if it was not hit
                        whole = [[v % 10 if 20 < v < 30 else v for v in row] for row in whole]
                elif not goals(after(x, pair)):
                    if spots:
                        self.tap(spots)
                    return done
                if i + 1 == len(line):
                    line = []
                    break
                if len([1 for row in line[i + 1][0] if any(row)]) < len([1 for row in x if any(row)]):
                    line = line[i + 1:]
                    break  # rows move up: look again
            if spots:
                self.tap(spots)
            time.sleep(0.35)
        return done

    def both(self, down):
        """The two views of a board of up to 24 rows, for survey(), with two quick swipes at most. The one named by down last."""
        first = self.look(not down)
        if not first[0] and not empty_view(first[2]):
            self.covered = True  # no use to scroll behind a popup
            return None
        second = self.look(down, first[2])
        top, low = (first, second) if down else (second, first)
        whole, k = self.joined(top, low, down)
        if self.huge or not whole:
            return None
        if self.tall() >= 13:  # rows 12 (and 13) show only in part, at the edges
            more = self.tall() == 14
            return [(0, top[1], top[0] + low[0][:1] if more else top[0], top[2]), (self.tall(), low[1], low[0][1:] if more else low[0], low[2])]
        views = [(0, top[1], top[0], top[2]), (k, low[1], low[0], low[2])]
        return views if k else views[:1]

    def three(self, down):
        """The views of a board of 27 to 32 rows: a quick swipe to one end, half a scroll, a quick swipe to the other end."""
        most, o = max(self.depth, key=self.depth.get)
        first = self.look(not down)
        if not first[0] and not empty_view(first[2]):
            self.covered = True
            return None
        step = min(int(most * DY / 2), 1150)
        self.tap([], self.drag(1700, 1700 - step, steps=8, hold=0.6) if down else self.drag(550, 550 + step, steps=8, hold=0.6))
        mid = self.look(None, first[2])
        last = self.look(down, mid[2])
        views = [first, mid, last] if down else [last, mid, first]
        for v in views:
            if not v[0] and empty_view(v[2]) and not button(v[2]):
                v[0].extend([BLANK] * COLS for _ in range(12))
        top, mid, low = views
        if not all(v[0] for v in views) or top[1] > 1 or abs(low[1] - o) > 5:  # the offset of an empty view is not exact
            return None
        low = low[0], o, low[2]
        k, k2 = join(top, mid)[1], join(mid, low)[1]
        if not k or k + k2 != most:  # nearly empty, or a match was still flying
            way = place(top, mid, step / 2) if down else place(mid, low, step / 2)
            guess = None if way is None else way if down else most - way
            print('  three views: %d and %d, not %d, by the way it scrolled %s' % (k, k2, most, guess), flush=True)
            if not guess or not 0 < guess < most:
                return None
            k = guess
            for (x, y, d) in ((top[0], mid[0], k), (mid[0], low[0], most - k)):  # do the rows that both show agree
                if sum(v > 0 and w > 0 and v != w or (v > 0) != (w > 0) for r, q in zip(x[d:], y) for v, w in zip(r, q)) > 3:
                    print('  their rows do not agree', flush=True)
                    return None
        return [(0, top[1], top[0], top[2]), (k, mid[1], mid[0], mid[2]), (most, low[1], low[0], low[2])]

    def this_try(self):
        return self.level, self.lost, self.paid, self.synced, self.reopened

    def brief(self):
        """The views of a board that has become low: how far it scrolls stays the same for the whole level, but below the last number there is
        nothing to see. One look at the top, and one half a scroll further down if needed. Blank rows below the numbers must show, as rows
        without numbers go away; else None, and the whole board is looked at."""
        rows = self.low[1]
        v = self.look(False, self.seen_last)  # the last picture was often taken here too: an old one from a frozen video must not count
        if not v[0] or v[1] > 1 or len(v[0]) < 12:
            return None
        last = lambda b: max((r for r, row in enumerate(b) if any(row)), default=-1)
        ends = all(q == BLANK for q in strip(v[2]))
        if ends and last(v[0]) < (12 if rows <= 12 else 11):
            return [(0, v[1], v[0], v[2])]
        if not self.huge:
            return None
        step = int(8 * DY)
        self.tap([], self.drag(1700, 1700 - step, steps=8, hold=0.6))
        w = self.look(None, v[2])
        if not w[0]:
            return None
        k = join(v, w)[1] or place(v, w, step / 2) or 0
        if not 5 < k < 10 or last(w[0]) > len(w[0]) - 2:
            return None
        if sum(x > 0 and y > 0 and x != y or (x > 0) != (y > 0) for r, q in zip(v[0][k:], w[0]) for x, y in zip(r, q)) > 2:
            return None
        return [(0, v[1], v[0], v[2]), (k, w[1], w[0], w[2])]

    def home(self):
        """Back to the top: brief() may leave the board half a scroll down, where play() takes it for a low one that does not scroll (550)."""
        if self.half:
            self.look(False)
            self.half = False

    def survey(self, down=True):
        """Pages through a board of any height. Returns the whole board and its views (first row, offset, rows, picture),
        the last one showing, or None."""
        if self.huge and self.ranged and self.unquick < 3:  # the slow scan before this one found how far the board scrolls: use the quick ones
            self.depth, self.huge = {self.ranged: 1}, self.ranged[0] > 14
            print('  it scrolls %d rows: %s views' % (self.ranged[0], 'three' if self.huge else 'two'), flush=True)
        self.ranged, self.half = None, False
        views = self.brief() if self.low[0] == self.this_try() and self.low[1] <= (16 if self.huge else 12) and self.low[1] < self.vain else None
        brief = bool(views)
        self.vain = 99 if brief else min(self.low[1], self.vain) if self.low[0] == self.this_try() and self.low[1] <= 16 else 99
        if brief:
            self.half = len(views) > 1
        else:
            views = self.three(down) if self.huge and self.depth and self.tall() >= 15 else None if self.huge else self.both(down)
        quick, self.showing = bool(views), None
        if self.huge and self.depth and not quick:
            self.unquick += 1
        if quick:
            self.showing = len(views) - 1 if down or brief else 0
        if self.covered or not views and not self.huge:
            return None
        if not views:
            v = self.look(False)
            if not v[0] or v[1] > 1:
                return None
            views = [(0, v[1], v[0], v[2])]
        ended = False
        for _ in range(4 if self.huge and not quick else 0):
            self.tap([], self.drag(1700, 750, steps=8, hold=0.6))
            v = self.look()
            if button(v[2]) or not v[0] and not empty_view(v[2]):
                return None  # a popup
            if not v[0]:
                v = [[BLANK] * COLS for _ in range(11)], v[1], v[2]
            start, o, rows, a = views[-1]
            if abs(v[1] - o) < 2 and np.abs(a[242:954:3, ::3] - v[2][242:954:3, ::3]).mean() < 1:
                if abs(o - 20) < 3 or not any(u > 0 for u in strip(a)):  # the end of a board is always at offset 20
                    ended = abs(o - 20) < 3
                    break  # the end
                v = self.fresh(v)  # the next row shows at the edge, so this is not the end
                if np.abs(a[242:954:3, ::3] - v[2][242:954:3, ::3]).mean() < 1:
                    continue  # the swipe got lost
            whole, k = join((rows, o, a), v)
            if not whole and self.tall() >= 15 and abs(v[1] - 20) < 6 and 0 < self.tall() - start < 13:
                whole, k = True, self.tall() - start  # the end: how far the board scrolls is known
            elif not whole and abs(v[1] - 20) >= 6:
                k = place((rows, o, a), v, 475) or 0
                whole = k > 0
            if not whole or k == 0 and v[1] == o:
                if any(map(any, v[0])):
                    return None
                break  # nothing but blanks from here on
            views.append((start + k, v[1], v[0], v[2]))
        if ended and 0 < views[-1][0] <= 20:
            self.ranged = views[-1][:2]
        board = []
        for start, o, rows, a in views:
            for i, row in enumerate(rows):
                if start + i < len(board):  # in both views: a hat's cells may be marked in one only
                    board[start + i] = [max(u, w) if u > 0 and w > 0 and u % 10 == w % 10 else w for u, w in zip(board[start + i], row)]
                else:
                    board.append(list(row))
        while board and not any(board[-1]):
            board.pop()
        self.low = self.this_try(), len(board)
        return board, views

    def go(self, views, j, at, board):
        """Scrolls from at (first row, offset) to about where view j was taken. Returns the first row and offset there.
        Its numbers tell which rows of the board show. A picture from before the scroll still shows the old place: then
        it looks again, and scrolls from there."""
        for turn in range(4):
            if j == 0 or not self.huge or self.showing is not None and j == len(views) - 1 and not self.half:
                if turn == 1:
                    v = self.look()  # the video was a little late
                else:
                    v = self.look(j > 0, self.seen_last if at[0] != views[j][0] else None)
            else:
                move = int(round((views[j][0] - at[0]) * DY - 2 * (views[j][1] - at[1])))
                before = self.seen_last if abs(move) > 20 and turn != 1 else None  # a picture from before the drag must not count
                while abs(move) > 20 and turn != 1:
                    step = max(min(move, 1150), -1150)
                    self.tap([], self.drag(*((1700, 1700 - step) if step > 0 else (550, 550 - step)), steps=8, hold=0.6))
                    move -= step
                    time.sleep(0.05)
                v = self.look(None, before)
            best = []
            for first in range(len(board)):
                fit = 0
                for r, row in enumerate(v[0]):
                    known = board[first + r] if first + r < len(board) else [BLANK] * COLS
                    fit += sum(0 if not x and not y else 1 if x == y or x % 10 == y % 10 and x > 0 else -1 for x, y in zip(row, known))
                best.append((fit, first))
            best.sort(reverse=True)
            near = [q for q in best if abs(q[1] - views[j][0]) <= 3]
            lead = near[0][0] - (near + [(-99, 0)])[1][0] if near else 0  # a nearly empty board fits little, but clearly better in one place
            if v[0] and near and (near[0][0] >= 4 and lead >= 4 or near[0][0] >= 0 and lead >= 8) and near[0][0] >= best[0][0]:
                return near[0][1], v[1]
            if not v[0] or best[0][0] < 8 or best[0][0] < (best + [(-99, 0)])[1][0] + 6:
                break
            at = best[0][1], v[1]
        print('  view %d not found, from %s, %d rows in it, fits %s' % (j, at, len(v[0]), best[:3]), flush=True)
        if len(os.listdir(os.path.join(HERE, 'new'))) < 300:
            name = os.path.join(HERE, 'new', 'lost%d_%d' % (self.level, time.time()))
            Image.fromarray(v[2].astype(np.uint8)).save(name + '.png')
            json.dump({'board': board, 'views': [w[:2] for w in views], 'j': j, 'at': at, 'rows': v[0], 'o': v[1], 'depth': [[*k, n] for k, n in self.depth.items()]}, open(name + '.json', 'w'), default=int)
        return None

    def finish_huge(self):
        """finish() for boards that need more than two views."""
        line, done, same, dead, (last, tried), self.ended = [], 0, 0, set(), self.ended, (None, None)
        began, misses, self.covered = time.time(), 0, False
        age, hopped = 3, False  # matches since the slime came where it is (not known at first)
        board_of_dead = None  # the board for which dead is meant: it must outlast a round in which last is forgotten
        for turn in range(60):
            seen = self.survey(turn % 2 == 0)
            if self.covered:
                break
            if not seen or not seen[0]:
                misses += 1
                if misses == 3 or button(np.asarray(self.look()[2])):
                    print('HUGE: views do not join', flush=True)
                    if misses == 3 and not self.depth:
                        self.huge, self.unmeasured = False, 0  # try the two quick views again
                    break
                time.sleep(0.3)
                continue
            misses = 0
            whole, views = seen
            slimes = slime_goal(views[-1][3])
            planner.SLIMES = slimes or 3
            whole = [[(NONE if slimes else HIDDEN) if v == FACE else v % 10 if 20 < v < 30 and not slimes else v for v in row] for row in whole]
            if slimes:
                at = sum(20 < v < 30 for row in whole for v in row)
                if at == 1 and hopped:
                    age = 0
                elif at != 1 or age > 4:
                    age = 3
                hopped = False
            self.left = togo(whole, slimes)
            self.hunt, turned = False, None
            if not goals(whole) and not slimes:
                whole, turned = self.crowns(whole, views, dead)
            if not turned:
                whole = aim(whole)
            same = same + 1 if whole == last else 0
            last = whole
            if not same and whole != board_of_dead:
                dead, board_of_dead = self.blocked(whole), whole
            elif same and self.fresh((None, None, views[-1 if self.showing is None else self.showing][3]))[0] is not None:  # not refused: the video had frozen
                last, line = None, []
                continue
            elif same and tried:
                self.refuse(dead, tried, whole, [v[3] for v in views])
                self.block([q for q in (tuple(tried), tuple(tried[::-1])) if q in dead], whole)
                if self.resync():
                    return done
                if not self.huge and self.tall() in (10, 11, 12):  # the two views may have been joined at a wrong row: measure again
                    self.depth, self.unmeasured, last, line = {}, 0, None, []
                    continue
            if same == 6:
                print('HUGE: matches do not go', flush=True)
                break
            if slimes:
                planner.SLIMES = starfish(whole, slimes, self.starry == self.level)
                if planner.SLIMES >= 100:
                    self.starry = self.level
                planner.SLIMES += 1000 * max(0, min(age, 4))
            if self.bomb(whole):
                last, line = None, []
                continue
            at = next((i for i, (x, _) in enumerate(line) if x == whole), None)
            line = line[at:] if at is not None else (goals(whole) and solve(whole, PONDER if slimes else 0.3)) or []
            if any(pair in dead for _, pair in line):
                line = []
            if turned:
                line = [(whole, turned)]
                print('RING: no wanted number shows, turning one', flush=True)
            help = self.hammers > 0 and self.struck < 2 and slimes <= 1
            if line and help and any(v > 60 for row in whole for v in row):  # a ring gets any number: the way to win may need luck
                if goals(whole) <= 5 and 0 < len(pairs(whole)) <= 3:
                    got = planner.SOLVER.ask(whole, 0.2, BATCH)
                    luck = got[1] / max(got[0], 1) if got else 1.0
                    if luck < 0.6 and self.hammer(whole, views, self.showing if self.showing is not None else len(views) - 1, luck) is not False:
                        last, line = None, []
                        continue
                cut = next((i for i, (x, _) in enumerate(line) if i and goals(x) <= 5 and len(pairs(x)) <= 3), None)
                line = line[:cut]  # time to think again, with a match left
            if not line and not slimes and self.across_hole(whole):
                return done
            sure = bool(line)
            if not line:
                near = self.left <= 5 and slimes <= 1
                if near and 0 < len(pairs(whole)) <= 3 and self.hammer(whole, views, self.showing if self.showing is not None else len(views) - 1) is not False:
                    last = None
                    continue
                board = whole
                stop = False
                while not stop:
                    more = plan(board, dead, 5 - age if slimes else BATCH, seconds=PONDER if slimes else None)[0]
                    for pair in more:
                        line.append((board, pair))
                        board = after(board, pair)
                        if slimes <= 1 and self.hammers > 0 and self.struck < 2 and goals(board) <= 5 and len(pairs(board)) <= 3:
                            stop = True  # time to think about a hammer, with a match left
                            if not pairs(board) and goals(board) and len(line) > 1:
                                line.pop()
                            break
                    # plan on in memory while it is sure what the board will look like: a look costs seconds
                    stop = stop or not more or planner.freezes(*line[-1]) or slimes or dead or len(line) >= 10 or not goals(board) or not pairs(board) or \
                        any(v == HIDDEN or v > 60 for row in board for v in row)
            if slimes:  # it hops after 5 matches or when it is hit
                hit = next((i for i, (x, pair) in enumerate(line) if any(20 < x[r][c] < 30 for r, c in pair)), 9)
                line = line[:min(hit, 4 - age) + 1]
            line = self.saving(until_hole(line), slimes)
            print('HUGE: %.0fs, %d goals, %d rows, %d views, %s | %s' % (time.time() - began, self.left, len(whole), len(views),
                  '%d matches to go' % len(line) if sure else 'no way found', ', '.join('%s %.1f' % (k, v) for k, v in sorted(SPENT.items()) if k[:4] in ('look', 'shot', 'tap', 'tap ', 'thin', 'join'))), flush=True)
            if not line:
                break
            if self.again(whole, line):
                dead |= {q for _, pair in line for q in (tuple(pair), tuple(pair[::-1]))}
                line = []
                if self.resync():
                    return done
                continue
            tried = None  # the first match tapped
            j = self.showing if self.showing is not None else len(views) - 1  # the view that shows
            now = views[j][0], views[j][1]
            def shows(r, spot):
                tall = 0 if self.huge else self.tall()  # of 25 and 26 rows, those in the middle are cut off at the edge of a view
                return (-1 if tall == 14 and spot[0] == 14 else 0) <= r - spot[0] and Y0 + DY * (r - spot[0]) + 2 * spot[1] < (1930 if tall >= 13 and not spot[0] else 1860)
            lost, x, steps, queue = False, whole, 0, []
            def send():  # tap what is waiting: one call for many taps, each call takes 0.3 s
                if queue:
                    self.tap(queue)
                    queue.clear()
            while line and not lost:
                # the matches up to the next row that goes away, those in view first: taking numbers away never blocks another match
                n = next((i for i, (b, pair) in enumerate(line) if empties(b, pair)), len(line) - 1) + 1
                part, line = [pair for _, pair in line[:n]], line[n:]
                cells = [q for pair in part for q in pair]
                free = len(set(cells)) == len(cells) and not slimes
                gone = False
                while part and not lost:
                    can = [p for p in part[:-1] if p in pairs(x) and not empties(x, p)] if free else []
                    pair = next((p for p in can if all(shows(r, now) for r, c in p)), None) or part[0]
                    if free and pair not in can and pair is not part[-1]:
                        pair = can[0] if can else part[0]
                    for second, cell in enumerate(sorted(pair, key=lambda q: not shows(q[0], now))):
                        if not shows(cell[0], now):
                            send()
                            fits = [n for n in range(len(views)) if shows(cell[0], views[n][:2])]
                            both = [n for n in fits if all(shows(r, views[n][:2]) for r, c in pair)]
                            j = min(both or fits, key=lambda n: abs(n - j))
                            for n in [j] + sorted(fits, key=lambda n: abs(n - j)) * 2:  # one number may be selected already: do not give up early
                                now = self.go(views, n, now or (0, 0), x)
                                if now and shows(cell[0], now):
                                    j = n
                                    break
                                self.look(False)
                                now = 0, views[0][1]
                            else:
                                print('HUGE: row %d does not show' % cell[0], flush=True)
                                lost, age, hopped = True, 3, False
                                break
                            self.mate = bool(second)
                        queue.append((X0 + DX * cell[1], max(min(Y0 + DY * (cell[0] - now[0]) + 2 * now[1], 1886), 504)))
                        if len(queue) >= 12:
                            send()
                    if lost:
                        break
                    tried = tried or pair
                    done, steps = done + 1, steps + 1
                    if slimes:
                        age += 1
                        hopped = hopped or age > 4 or any(20 < x[r][c] < 30 for r, c in pair)
                    part.remove(pair)
                    gone = empties(x, pair)
                    x = after(x, pair)
                    if not goals(x) and not self.hunt:
                        send()
                        self.ended = whole, tried  # if the same board is there again, the match was refused
                        return done
                send()
                # Go on without looking at the whole board again while the solver's way is sure to be what happens
                if lost or not line or slimes or steps >= 10 or x != line[0][0] or any(v == HIDDEN for row in x for v in row):
                    break
                if gone:
                    time.sleep(0.45)  # the rows below move up
            line = [] if lost else line
            time.sleep(0.35)
        return done

    def crowns(self, board, views, dead=()):
        """No goal in sight, but the target box still wants a crowned number: only a ring can show it (level 398). Returns the board
        with such a ring as a goal, or, if none shows it now, a match that gives a ring a new number."""
        self.hunt = False
        want = crowned(views[-1][3])
        if not want or not any(v > RING for row in board for v in row):
            return board, None
        for start, o, rows, a in views:
            for r in range(len(rows)):
                for c in range(COLS):
                    v, y, x = rows[r][c], int((Y0 + DY * r) / 2) + o, int((X0 + DX * c) / 2)
                    if v > RING and y < 930 and start + r < len(board) and board[start + r][c] == v:
                        ink = np.abs(a[y - 20:y + 21, x - 20:x + 21] - COLORS[v - RING - 1]).sum(2) < 50
                        if ink.sum() > 60 and digit(ink, v - RING) in want:
                            board = [list(row) for row in board]
                            board[start + r][c] = v - RING + 10
                            self.hunt = True
        if self.hunt:
            print('RING: it shows a wanted number, %s' % want, flush=True)
            return board, None
        rings = lambda p: sum(board[r][c] > RING for r, c in p)
        found = [p for p in pairs(board) if rings(p) and p not in dead and p[::-1] not in dead]
        self.hunt = bool(found)
        return board, max(found, key=lambda p: (rings(p), len(pairs(after(board, p))))) if found else None

    def hammer(self, b, views, j, luck=0.0):
        """Takes away one number with a free hammer, if the level can be won then. At most 2 a try. It has to come before
        the last pair is gone: the game covers the board then. luck: how likely a win is without it."""
        if self.hammers < 1 or self.struck >= 2 or not goals(b) or self.hunt:
            return False
        time.sleep(0.8)  # the last match may still be flying, and have won the level
        again = self.look()
        moved = (np.abs(again[2][242:954:2, 14:526:2] - views[j][3][242:954:2, 14:526:2]).sum(2) > 90).mean()
        if not again[0] and not empty_view(again[2]) or not same(again[2], views[j][3]):
            self.unsure += 1
            print('HAMMER: the board changed (%.3f), looking again' % moved, flush=True)
            return None if self.unsure < 4 else False
        self.unsure = 0
        def without(x, *cells):
            x = [[BLANK if (r, c) in cells else v for c, v in enumerate(row)] for r, row in enumerate(x)]
            full = [row for row in x if any(row)]
            return full + [[BLANK] * COLS] * (len(x) - len(full)) if any(not any(x[r]) for r, c in cells) else x
        def rate(x, seconds):
            if not goals(x):
                return 2
            got = planner.SOLVER.ask(x, seconds, BATCH) if pairs(x) else None
            return got[1] / max(got[0], 1) if got else 0
        cells = [(r, c) for r, row in enumerate(b) for c, v in enumerate(row) if 0 < v < 20]  # not a slime: what a hammer does to it is not known
        cells.sort(key=lambda q: b[q[0]][q[1]] < 10)  # goals first
        best = max(((rate(without(b, q), 0.04), *q) for q in cells), default=(0,))
        need = luck + (0.3 if self.hammers >= 10 else 0.5 if self.hammers >= 5 else 0.7)  # few left: only where they help most
        if best[0] < need and self.struck == 0 and self.hammers >= 10:  # two of them?
            end = time.time() + 3
            for q, z in ((q, z) for i, q in enumerate(cells) for z in cells[:i]):
                first = next((k for k in (q, z) if pairs(without(b, k))), None)  # a match must be left after the first one
                if time.time() > end:
                    break
                if first:
                    k = rate(without(b, q, z), 0.005)
                    if k > best[0]:
                        best = k, *first
                        if k > 0.2:
                            break
        best = best if best[0] >= need else None
        if not best:
            print('HAMMER: would not help, %d goals' % self.left, flush=True)
            return False
        r, c = best[1:]
        now = views[j][0], views[j][1]
        def spot(at):
            return Y0 + DY * (r - at[0]) + 2 * at[1]
        if not (r >= now[0] and spot(now) < 1860):
            n = next((n for n, v in enumerate(views) if r >= v[0] and spot(v) < 1860), None)
            now = None if n is None else self.go(views, n, now, b)
            if not now or not (r >= now[0] and spot(now) < 1860):
                return False
        self.struck += 1
        done = self.strike(X0 + DX * c, spot(now))
        print('HAMMER: %s at row %d, column %d, a %s, %d goals, %d hammers left' % ('used' if done else 'NOT used', r, c, b[r][c], self.left, self.hammers), flush=True)
        return done

    def bomb(self, whole, down=None):
        """Finishes a level that is nearly won with free bombs: one collects the slime and the numbers of the marked 3x3 cells
        around a number. Only if the bombs of this try can do what is left, at most with one match in between, and before the
        last match is gone: the game ends the try then. down: which view shows. True if the board may have changed;
        self.flipped says whether the other view shows now."""
        self.flipped = False
        if self.hunt:
            return False
        if self.bombed[0] != (self.level, self.lost):
            self.bombed = [(self.level, self.lost), 0, 0]
        used, vain = self.bombed[1:]
        if used >= BOMBS or vain >= 3 or not 0 < len(pairs(whole)) <= 3:
            return False
        a = self.seen_last
        n = stock(a, 225) if a is not None else None
        if n is None:  # a green plus instead of a number sells some, or shows an ad
            return False
        most = min(BOMBS - used, (3 if n == 35 else n) - (1 if self.level in HARD else SPARE))
        slimes = slime_goal(a)
        need = bombs_needed(whole, slimes)
        if most < 1 or not need or need > most + (len(pairs(whole)) > 1):
            return False
        got = planner.SOLVER.ask(whole, 0.5, BATCH)
        if got and got[1] > 0.5 * got[0]:
            return False  # likely won without
        time.sleep(1.0)  # the last match may still be flying
        for turn in range(2):
            for _ in range(3):  # something may still be flying over the board or the badge
                a = np.asarray(screencap().convert('RGB').resize((540, 1140)), dtype=np.int16)
                o = grid(a)
                b = clear_read(a, o) if in_level(a) and o is not None else []
                blank = not b and in_level(a) and o is not None and empty_view(a)  # the lower end of a board that got shorter
                if (b or blank) and stock(a, 225) is not None:
                    break
                time.sleep(1.0)
            else:
                print('BOMB: level page %s, lines %s, %d rows, badge %s' % (in_level(a), o, len(b), stock(a, 225)), flush=True)
                Image.fromarray(a.astype(np.uint8)).save(os.path.join(HERE, 'new', 'nobomb%d.png' % self.level))
                self.bombed[2] += 1
                return False
            slimes = slime_goal(a)
            def worth(r, c):
                near = {(y, x) for y in range(max(r - 1, 0), min(r + 2, len(b))) for x in range(max(c - 1, 0), min(c + 2, COLS))}
                aims = sum((20 if slimes else 0) if 20 < b[y][x] < 30 else 1 if b[y][x] > 10 or b[y][x] == ICE or b[y][x] < -10 and not plain_ice(b[y][x]) else 0 for y, x in near)
                rest = pairs([[BLANK if (y, x) in near else v for x, v in enumerate(row)] for y, row in enumerate(b)])
                return aims, min(len(rest), 3), -sum(b[y][x] > 0 for y, x in near)  # goals, matches that are left, few other numbers
            spots = [(worth(r, c), r, c) for r, row in enumerate(b) for c, v in enumerate(row) if 0 < v < 30 and 500 < Y0 + DY * r + 2 * o < 1860]
            if spots and max(spots)[0][0] >= (20 if slimes else 1):
                break
            if turn or b and len(whole) <= 12 and not o:
                print('BOMB: no goal in reach', flush=True)
                self.bombed[2] += 1
                return self.flipped
            low = bool(b) and (down is None or not down)  # it is in the other view: up, if this one is empty
            self.look(low, a)
            self.flipped = down is not None and low != down
        _, r, c = max(spots)
        def button():
            q = np.asarray(screencap().convert('RGB').resize((540, 1140)), dtype=np.int16)
            return q[985:992, 235:370].reshape(-1, 3).mean(0)
        self.tap([(410, 1990)])
        time.sleep(0.6)
        k = button()
        if np.ptp(k) > 25 or k.mean() < 90:  # not the gray button: something else came up
            print('BOMB: no gray button, color %s: leaving it' % k.astype(int), flush=True)
            self.bombed[2] += 1
            return True
        self.tap([(X0 + DX * c, Y0 + DY * r + 2 * o)])
        time.sleep(0.4)
        k = button()
        if not (k[0] > 200 and k[2] < 100):  # not the orange button: nothing is chosen
            self.tap([(300, 2014)])  # cancel
            print('BOMB: nothing chosen, color %s: cancelled' % k.astype(int), flush=True)
            self.bombed[2] += 1
            return True
        self.tap([(605, 2014)])
        self.bombed[1] += 1
        time.sleep(4.0)  # the bomb flies, and the next slime lands
        z = np.asarray(screencap().convert('RGB').resize((540, 1140)), dtype=np.int16)
        for name, q in (('before', a), ('after', z)):
            Image.fromarray(q.astype(np.uint8)).save(os.path.join(HERE, 'new', 'bomb%d_%d_%s.png' % (self.level, int(time.time()), name)))
        print('BOMB: number %d of this try, row %d, column %d of the view, a %s, slimes wanted %s, then %s, badge %s' % (
            self.bombed[1], r, c, b[r][c], slimes, slime_goal(z), stock(z, 225)), flush=True)
        self.behind(z)
        return True

    def saving(self, line, slimes):
        """Near the end the plan stops while there are still matches, to think again: a bomb needs one that is left. Not if it surely wins."""
        a = self.seen_last
        if not line or a is None or stock(a, 225) is None or self.bombed[0] == (self.level, self.lost) and self.bombed[1] >= BOMBS:
            return line
        if not slimes and not goals(after(*line[-1])) and not any(v > 60 or v in (ICE, ROCK, HIDDEN) for row in line[0][0] for v in row):
            return line
        return line[:next((i for i, (x, _) in enumerate(line) if i and len(pairs(x)) <= 3 and bombs_needed(x, slimes) <= BOMBS + 1), None)]

    def strike(self, x, y):
        """Hammer, number, confirm. Each step only if the screen shows that the one before worked."""
        def button_color():
            a = np.asarray(screencap().resize((540, 1140)).convert('RGB'), dtype=np.int16)
            return a[985:992, 235:370].reshape(-1, 3).mean(0)
        a = np.asarray(screencap().resize((540, 1140)).convert('RGB'), dtype=np.int16)
        if not in_level(a) or stock(a) is None:
            print('  no number on the hammer: not touching it', flush=True)  # a green plus sells some, or shows an ad
            return False
        self.tap([(180, 1990)])
        time.sleep(0.6)
        k = button_color()
        if np.ptp(k) > 25 or k.mean() < 90:  # not the gray button: something else came up
            print('  no hammer button, color %s' % k.astype(int), flush=True)
            return False
        self.tap([(x, y)])
        time.sleep(0.4)
        k = button_color()
        if not (k[0] > 200 and k[2] < 100):  # not the orange button: nothing is chosen
            self.tap([(300, 2014)])  # cancel
            return False
        self.tap([(605, 2014)])
        time.sleep(1.2)
        shot = np.asarray(screencap().resize((540, 1140)).convert('RGB'), dtype=np.int16)
        left, had = stock(shot), self.hammers
        self.hammers = had - 1 if left in (None, 35) else left  # no number: the win page or a popup is there already
        json.dump({'level': self.level, 'hammers': self.hammers, 'coins': self.coins}, open(STATE, 'w'))
        self.behind(shot)
        return self.hammers < had

    def block(self, pairs, whole, sure=False):
        """Remembers matches that did not go twice, also when the board has changed elsewhere or is read another way in between.
        Once may have been a lost tap or a late picture."""
        rows = sum(any(row) for row in whole)
        new = [(q, tuple(whole[r][c] % 10 for r, c in q), rows) for q in pairs if all(r < len(whole) for r, _ in q)]
        self.locks = list(self.locks) + new * (2 if sure else 1)

    def blocked(self, whole):
        """Those of them that are still there."""
        rows = sum(any(row) for row in whole)
        return {q for q, v, n in set(self.locks) if self.locks.count((q, v, n)) > 1 and n == rows and all(r < len(whole) for r, _ in q) and tuple(whole[r][c] % 10 for r, c in q) == v}

    def again(self, whole, line):
        """True if this board with this first match comes for the third time in a try: whatever the reason is, these matches do not go."""
        key = str(whole), line[0][1]
        self.rounds = [q for q in self.rounds if q != key][-40:] + [q for q in self.rounds if q == key] + [key]
        often = self.rounds.count(key)
        if often > 1:
            print('the same board and match for the %d. time: %s' % (often, [pair for _, pair in line][:6]), flush=True)
        if often < 3:
            return False
        self.rounds = [q for q in self.rounds if q != key]
        self.block([tuple(line[0][1]), tuple(line[0][1][::-1])], whole, True)
        self.depth, self.huge, self.ranged, self.unmeasured, self.refused = {}, False, None, 0, self.refused + 1
        return True

    def refuse(self, dead, pair, whole, pics):
        """Notes a match that was tapped but did not go, so that another one is tried."""
        print('  did not go: %s, a %s and a %s, selected %s' % (pair, *[whole[r][c] for r, c in pair], [selected(a) for a in pics]), flush=True)
        if not dead:
            for i, a in enumerate(pics):
                Image.fromarray(a.astype(np.uint8)).save(os.path.join(HERE, 'new', 'nogo%d_%d.png' % (self.level, i)))
        spot = {(int(x), int(y)) for a in pics for x, y in selected(a)}
        if spot and len(pics) == 2 and self.slips < 4 and any(x < 200 or x > 870 for x, y in spot) and not any(c in (0, 7, 8) for _, c in pair):
            self.slips += 1  # a swipe began on another number and selected it, so the match never came to be: try it again
            self.refused -= 1
            return
        dead |= {tuple(pair), tuple(pair[::-1])}

    def guess(self, b, o):
        """The last pair may be a tile that cannot be read. Taps such a tile with each number it could go with: a wrong
        pair does nothing. True if the board changed."""
        found = []
        for r, row in enumerate(b):
            for c, v in enumerate(row):
                if v in (NONE, HIDDEN):  # also a number under a starfish
                    for k in range(1, 6):
                        x = [list(q) for q in b]
                        x[r][c] = k
                        found += [p for p in pairs(x) if (r, c) in p and p not in found and p[::-1] not in found]
        at = lambda q: (X0 + DX * q[1], Y0 + DY * q[0] + 2 * o)
        found = [p for p in found if not any(PRICE[0] < at(q)[0] < PRICE[2] and PRICE[1] < at(q)[1] < PRICE[3] for q in p)]  # an offer may slide in
        for pair in found[:12]:
            old = np.asarray(screencap(), dtype=np.int16)
            if grid(old) is None or button(old) or not clear_read(old, grid(old)) or abs(grid(old) - o) > 1:
                return False  # something else came up
            self.tap([at(q) for q in pair])
            time.sleep(1)
            new = self.look()
            gone = new[0] and all(new[0][r][c] == BLANK for r, c in pair)
            print('  trying the unread tile %s: %s' % (pair, 'it went' if gone else 'no'), flush=True)
            if gone or not new[0]:
                Image.fromarray(old.astype(np.uint8)).save(os.path.join(HERE, 'new', 'unread%d_%d.png' % (self.level, time.time())))
                return True
        return False

    def across_hole(self, whole):
        """Restarts the game at once if only a match across a hole can still win. True if it did."""
        free = open_holes(whole)
        if not HOLES[0] or free == whole or not (goals(whole) <= 5 or not pairs(whole)) or not solve(free, 0.5) or solve(whole, 1.0):
            return False
        print('HOLE: only a match across a hole can win, restarting the game, %d goals left' % goals(whole), flush=True)
        if not self.reopen():
            return False
        HOLES[0], self.restarted, self.covered, self.depth, self.huge, self.shoot, self.ranged = False, True, True, {}, False, True, None
        return True

    def resync(self):
        """Restarts the game after two refused matches in a try. The picture can differ from what the game has in memory: then
        it refuses a match that looks right, and does not count it, until it is restarted. The same board comes back."""
        self.refused += 1
        if self.refused < 2 or self.synced >= 2 or MAIN not in self.sh.ask('dumpsys activity activities | grep mResumedActivity'):
            return False
        if self.ready():  # the phone hung: the match was not refused
            self.refused = 0
            return False
        self.refused, self.synced, self.restarted, self.covered, self.depth, self.huge, self.ranged = 0, self.synced + 1, True, True, {}, False, None
        self.locks = self.rounds = ()
        print('RESYNC: matches are refused, restarting the game, %d goals left' % self.left, flush=True)
        return self.reopen()

    def rescue(self, im, why):
        """Restart the game when nothing else helps. Progress is kept. Gives up after 3 restarts without a win."""
        if self.ready():
            return  # the phone hung: look again first
        self.rescues += 1
        im.save(os.path.join(HERE, 'new', 'rescue%d_%d.jpg' % (self.level, self.rescues)))
        im.save(os.path.join(HERE, 's.png'))
        if self.rescues > 3 or MAIN not in self.sh.ask('dumpsys activity activities | grep mResumedActivity'):
            raise SystemExit('UNCLEAR: %s at level %d' % (why, self.level))
        print('RESCUE: %s at level %d, restarting the game' % (why, self.level), flush=True)
        self.depth, self.huge, self.ranged = {}, False, None
        self.reopen()

    def won(self, took, moves):
        self.level += 1
        self.unmeasured, self.unquick, self.ranged = 0, 0, None
        self.rescues, self.depth, self.flat, self.huge = 0, {}, 0, False
        self.left, self.lost, self.paid, self.struck, self.refused, self.synced, self.slips = 99, 0, False, 0, 0, 0, 0
        self.rounds = self.locks = ()
        json.dump({'level': self.level, 'counted': True, 'hammers': self.hammers, 'coins': self.coins}, open(STATE, 'w'))
        self.wins += 1
        out = self.sh.ask("dumpsys battery | grep -E 'level|temperature'").split()
        line = 'LEVEL %d reached, %.0fs, %d moves | battery %s%%, %.0f C, %s' % (
            self.level, took, moves, out[1], int(out[3]) / 10, time.strftime('%H:%M'))
        if self.wins % 10 == 0:
            line += ' | %.0fs a level' % ((time.time() - self.start) / self.wins)
        if int(out[1]) <= FLOOR:
            raise SystemExit(line + '\nLOW battery')
        print(line, flush=True)
        print('  spent:', ', '.join('%s %.0f' % x for x in sorted(SPENT.items())), flush=True)
        SPENT.clear()
        if UNTIL and time.time() > UNTIL:
            raise SystemExit('TIME: level %d' % self.level)
        if self.level >= GOAL:
            raise SystemExit('GOAL: level %d' % self.level)

    def play(self):
        state = json.load(open(STATE))
        self.level = state['level']
        self.wins, self.start, self.rescues, backed = 0, time.time(), 0, 0.0
        os.makedirs(os.path.join(HERE, 'new'), exist_ok=True)
        seq, past, known, moves, locked = 0, [], {}, 0, 0
        film, line, offset = [], [], 0
        deep = False  # a look further down was empty: leave the board to finish()
        way, looks = 1, 0  # which way to scroll next, and scrolls since the last match
        pending, fails, banned, hold = {}, {}, {}, 0.0  # cells tapped a moment ago; pairs that did not go
        perch, landed = None, 0  # column and number of the slime on a low board, and the matches made when it came there
        least, worked = None, 0.0  # the fewest goals left in this try, and when that was seen
        begun = alive = time.time()  # alive: when the picture last changed in a way that matters
        won, checked, closed, popups, hints, hinted = state.get('counted', False), 0.0, 0.0, 0, 0, 0.0
        bare = 0  # empty views in a row
        clear = None  # the opening of a level (or the end of an offer) after which a screenshot showed the board free
        steady = None  # a button in the price zone: which, since when, and the picture then
        asked, opened = -1, time.time()  # opened: when the level began
        while True:
            if UNTIL and time.time() > UNTIL + 240:
                raise SystemExit('TIME: level %d, not finished' % self.level)
            seq, im = self.eyes.frame(seq)
            now, still = time.time(), False
            if not im and self.eyes.blind >= 0 and now - self.eyes.since < 30:  # the new video has not started yet
                im, now, still = screencap(), time.time(), True
            if not im:
                if now - alive > 15:
                    if not self.ready():
                        raise SystemExit('UNCLEAR: no video')
                    alive = time.time()
                continue
            if (self.ad or now - alive > 1.5) and now - checked > 0.7:
                checked = now
                if self.away():
                    alive, past, begun = time.time(), [], begun + 0.7
                    continue
                if now - alive > 2.5 and not still:  # nothing happens: the video may be frozen, so look with a screenshot
                    _, im, still = im, screencap(), True
                    time.sleep(0.3)
                    old = self.eyes.frame(-1, 0)[1] or im  # what the video shows by now: it may only have been late
                    gap = np.abs(np.asarray(im, dtype=np.int16) - np.asarray(old, dtype=np.int16)).sum(2)
                    if (gap.mean() > 36 or (gap[242:954, 14:526] > 120).sum() > 1200) and \
                            not same(np.asarray(im, dtype=np.int16), np.asarray(old, dtype=np.int16)):  # more than a tile is out of date, and not only moving stars
                        print('video froze: restarting it', flush=True)
                        self.eyes.restart()
            a = np.asarray(im, dtype=np.int16)
            hit = button(a)
            if hit and PRICE[1] < hit[1] < PRICE[3]:  # an offer may slide in with its price button here: wait until nothing has moved
                calm = a[::6, ::6]
                if steady is None or steady[0] != hit or (np.abs(calm - steady[2]).sum(2) > 60).mean() > 0.03:
                    steady = hit, now, calm
                if now - max(steady[1], closed) < 2.5:
                    continue
            if hit:
                steady = None
                if hit[1] == 1920 and not won:
                    won, LUCK[0] = True, 0.0
                    self.won(now - begun, moves)
                    begun = now
                    moves, asked, fails, banned, opened = 0, -1, {}, {}, now
                elif hit[1] == 1440:
                    if moves:
                        clock, begun = now - begun, now
                        LUCK[0] = min(LUCK[0] + 1, 3)
                        self.lost, self.left, self.paid, self.struck, self.refused, self.synced, self.slips = self.lost + 1, 99, False, 0, 0, 0, 0
                        self.rounds = self.locks = ()
                        self.depth, self.huge, self.ranged, self.unquick = {}, False, None, 0  # after a restart in the middle of a try the board scrolled less far than this one
                        print('FAILED level %d after %d matches, %.0fs: trying again' % (self.level, moves, clock), flush=True)
                        for k, (m, x) in enumerate(film[-24:]):  # what led to it
                            x.save(os.path.join(HERE, 'new', 'fail%d_%02d.jpg' % (self.level, k)))
                        im.save(os.path.join(HERE, 'new', 'fail%d_end.jpg' % self.level))
                        film = []
                    moves, asked, fails, banned, opened = 0, -1, {}, {}, now
                elif hit == SKY:
                    won, begun, opened = False, now, now
                    json.dump({'level': self.level, 'hammers': self.hammers, 'coins': self.coins}, open(STATE, 'w'))
                if not moves:
                    opened = now  # the level is not open before the last of these taps
                self.tap([hit])
                print('  %s button %s' % (time.strftime('%M:%S'), hit), flush=True)
                time.sleep(0.3)
                alive, past, pending, known, hold, hints = time.time(), [], {}, {}, 0.0, 0
                continue
            o = grid(a)
            b = read(a, o=o, rows=12 if o < 25 else 11)
            if b and (not pairs(b) or any(NONE in row for row in b)):
                b = clear_read(a, o)  # a tile left selected may hide the last pair; on grass read() alone does not know it
            if o != offset:
                offset, past, pending, known, banned, fails, line = o, [], {}, {}, {}, {}, []
            if not b:
                past = []
                if empty_view(a) and now - alive > 0.8:  # the board got shorter than where it is scrolled to
                    print('empty view: scrolling %s' % ('down' if bare % 3 == 2 else 'up'), flush=True)
                    self.tap([], self.drag(*(1780, 560) if bare % 3 == 2 else (560, 1780)))
                    bare += 1
                    time.sleep(0.5)
                    if bare < 7:
                        alive, offset = time.time(), -1
                        continue
                if now - alive > 1.2 and now - closed > 1.5 and revivable(a) and not self.paid:
                    pay = PAY and self.coins >= 180 and 0 < self.left <= (5 if self.lost >= 2 else 2 if now - begun > 90 or moves > 70 else 0)  # a short try is cheaper to play again; a restart sets the clock back
                    print('no pairs left, %d goals, %d failed tries: %s' % (self.left, self.lost, 'COINS: paying 180' if pay else 'not paying'), flush=True)
                    self.paid = True  # once a try, also when the tap did nothing
                    if pay:
                        im.save(os.path.join(HERE, 'new', 'revive%d.jpg' % self.level))
                        self.coins -= 180
                        json.dump({'level': self.level, 'hammers': self.hammers, 'coins': self.coins}, open(STATE, 'w'))
                        self.tap([(330, 1194)])
                        alive = closed = opened = time.time()
                        past, pending, known, asked, offset = [], {}, {}, -1, -1
                        continue
                if now - alive > 1.2 and now - closed > 1.5:
                    fit, x, y = cross(im)
                    if fit > 0.92:
                        if popups == 0:
                            im.save(os.path.join(HERE, 'new', 'popup_%d_%d.jpg' % (x, y)))
                        print('popup: closing it at %d,%d (%.2f) %s, %.1f s after the last button' % (x, y, fit, time.strftime('%M:%S'), now - opened), flush=True)
                        self.tap([(x, y)])
                        closed = alive = opened = time.time()  # the next offer may follow
                        popups += 1
                        if popups in (2, 4):  # it may be gone already, with the video frozen on it
                            print('video froze? restarting it', flush=True)
                            self.eyes.restart()
                            time.sleep(2)
                        if popups > 6:
                            self.stop('UNCLEAR: popup does not close')
                        continue
                if now - alive > 1.3 and now - hinted > 1.2:
                    best = lesson(a)
                    if best:
                        spots = [(X0 + DX * c, Y0 + DY * r) for r, c in best]
                    else:
                        spots = [(540, 140)]  # "tap to continue": the empty sky above the board
                    hints += 1
                    if hints == 1:
                        im.save(os.path.join(HERE, 'new', 'level%d.png' % self.level))
                    if hints in (2, 6):
                        print('new screen at level %d: tapping %s' % (self.level, spots), flush=True)
                    self.tap(spots)
                    hinted = time.time()
                if now - alive > 9 and now - backed > 15:
                    backed = now
                    self.sh.ask('dumpsys activity activities | grep mResumedActivity | grep -q %s && input keyevent 4' % MAIN)
                if now - alive > 17:
                    self.rescue(im, 'unknown screen')
                    opened = time.time()
                    alive, begun, past = time.time(), time.time(), []
                continue
            bare = 0
            if self.shoot:
                self.shoot = False
                im.save(os.path.join(HERE, 'new', 'after%d_%d.png' % (self.level, now)))
            slimes = slime_goal(a)  # a slime that is not asked for is only a number
            planner.SLIMES = slimes or 3
            for r, row in enumerate(b):  # a slime hides its number now and then: use what was there before
                for c, v in enumerate(row):
                    if v == FACE:
                        row[c] = (20 if slimes else 0) + known[r, c] if known.get((r, c)) else NONE if slimes else HIDDEN
                    elif v == HIDDEN and known.get((r, c)) == BLANK:
                        row[c] = BLANK  # a starfish came to sit on a blank: matches go through it
                    elif v >= 0:
                        known[r, c] = v % 10
                        if 20 < v < 30 and not slimes:
                            row[c] = v % 10
            if past and past[-1][1] != b:
                alive = now
            past = [x for x in past if now - x[0] < 0.4 and len(x[1]) == len(b)] + [(now, b)]
            recent = [x[1] for x in past if now - x[0] < 0.1] or [b]
            settled = still or (now - past[0][0] > 0.08)
            if settled and hold:  # a row went away: wait until the whole board stands still
                settled = still or (now > hold and now - past[0][0] > 0.15 and
                                    (now > hold + 0.8 or all(sum(u != v for p, q in zip(x[1], b) for u, v in zip(p, q)) < 3 for x in past if now - x[0] < 0.15)))
                if settled:
                    hold, pending, known = 0.0, {}, {}
            if settled:
                see = [[v if v == ICE or v < -10 or all(x[r][c] == v for x in recent) else HIDDEN for c, v in enumerate(row)] for r, row in enumerate(b)]
                stale = False
                for pair, (t, was) in list(pending.items()):
                    if any(r >= len(see) for r, c in pair) or all(b[r][c] == BLANK for r, c in pair):
                        del pending[pair]
                        fails.pop(pair, None)
                    elif now - t < 0.8:
                        for r, c in pair:
                            if see[r][c] != BLANK:  # taps almost always work
                                see[r][c] = HIDDEN if max(was) > 60 else BLANK
                    else:
                        del pending[pair]
                        if [b[r][c] for r, c in pair] == was:
                            fails[pair] = fails.get(pair, 0) + 1
                            if fails[pair] >= 2:
                                fails[pair], banned[pair] = 0, now + (60 if STARS[1] else 8)
                                locked += 1
                                if locked % 10 == 1:
                                    im.save(os.path.join(HERE, 'new', 'locked%d.png' % self.level))
                                print('LOCKED? level %d, %s did not go' % (self.level, pair), flush=True)
                                if self.fresh((None, None, a))[0] is not None or self.ready():  # late, not refused
                                    alive = time.time()
                                    break
                                if not STARS[1]:  # else there is a number below the starfish
                                    stale = stale or self.resync()
                if stale:
                    self.restarted, opened, begun = False, time.time(), time.time()
                    offset, past, pending, known, alive = -1, [], {}, {}, time.time()
                    continue
                if now - max(opened, closed) < OFFER:  # an offer may slide in, its price button passing any cell: no tap on the board at all
                    continue
                if clear != max(opened, closed):  # and before the first tap a screenshot has to show the level without anything over it
                    shot = np.asarray(screencap().convert('RGB').resize((540, 1140)), dtype=np.int16)
                    if not in_level(shot):
                        print('  %s something is over the board: no taps' % time.strftime('%M:%S'), flush=True)
                        self.eyes.restart()
                        past, known, pending = [], {}, {}
                        time.sleep(1)
                        continue
                    clear, alive = max(opened, closed), time.time()  # the wait does not count as a stuck board
                    continue  # with a new picture: the screenshot took a while
                todo = []
                scrolls = o > 0 or any(see[-1])
                self.hunt, turned = False, None
                if not scrolls and not slimes and not hold and not pending and not goals(see) and now - opened > OFFER:
                    see, turned = self.crowns(see, [(0, o, b, a)], {k for k, t in banned.items() if t > now})
                if not scrolls:
                    self.left = togo(see, slimes)
                early = not slimes and now - max(opened, closed) > OFFER  # an offer may still pop up before that
                if scrolls and not hold and moves - asked >= 8 and (goals(see) or early) and \
                        (early or moves >= 55 and sum(v > 0 for row in see for v in row) <= 60) and not any(now - t < 0.8 for t, _ in pending.values()):
                    was = self.left
                    made = self.finish()
                    moves += made
                    self.home()
                    asked, deep = moves, False
                    if made and (self.ended[0] or self.left < was):  # it has stopped with goals left, perhaps after a lost tap: look at the whole
                        asked, deep = -1, True  # board again. Matches from the part that shows lost level 672, which was as good as won
                    if self.restarted:
                        self.restarted, opened, begun = False, time.time(), time.time()
                    offset, past, pending, known, alive = -1, [], {}, {}, time.time()
                    continue
                if (not slimes or slimes == 1 and goals(see) <= 5) and goals(see) and not scrolls and now - opened > OFFER:
                    at = next((k for k, (x, _) in enumerate(line) if x == see), None)
                    line = line[at:] if at is not None else solve(see, 0.3 if any(v > 60 for row in see for v in row) else 0.15) or []
                    if line and not any(p in banned and banned[p] > now for _, p in line[:2 if slimes else BATCH]):
                        gone = False
                        for x, pair in line[:2 if slimes else BATCH]:  # a slime leaves after 5 matches
                            if todo and max(r for r, c in pair) >= 9:
                                break
                            todo.append(pair)
                            if empties(x, pair):
                                gone = True  # a row empties
                                break
                if not scrolls and not hold and not pending and 0 < len(pairs(see)) <= 3 and now - opened > OFFER and self.bomb(see):
                    offset, past, pending, known, alive = -1, [], {}, {}, time.time()
                    continue
                luck = 0.0
                if todo and not scrolls and slimes <= 1 and not hold and not pending and 0 < goals(see) <= 5 and 0 < len(pairs(see)) <= 3 \
                        and self.hammers > 0 and self.struck < 2 and see != self.nohelp and any(v > 20 for row in see for v in row):
                    got = planner.SOLVER.ask(see, 0.2, BATCH)  # a ring gets any number, a slime jumps anywhere: the way to win may need luck
                    luck = got[1] / max(got[0], 1) if got else 1.0
                    if luck < 0.6:
                        todo = []
                if turned:
                    todo, gone = [turned], False
                near = not todo and not scrolls and slimes <= 1 and not hold and 0 < goals(see) <= 5 and self.hammers > 0 and self.struck < 2 \
                    and see != self.nohelp
                if near and 0 < len(pairs(see)) <= 3:  # no way to win and hardly a match left: a free hammer
                    if now - opened <= OFFER:  # just revived or started again: wait, and do not play the last matches
                        alive = now
                        time.sleep(0.2)
                        continue
                    if any(now - t < 0.8 for t, _ in pending.values()):
                        continue  # not before the board stands still
                    if self.hammer(see, [(0, o, b, a)], 0, luck) is False:
                        self.nohelp = see
                    offset, past, pending, known, alive = -1, [], {}, {}, time.time()
                    continue
                if not todo:
                    skip = {k for k, t in banned.items() if t > now}
                    off = {(r, c) for r in range(len(see)) for c in range(COLS)
                           if PRICE[0] < X0 + DX * c < PRICE[2] and PRICE[1] < Y0 + DY * r + 2 * o < PRICE[3]} if now - max(opened, closed) < OFFER else set()
                    if slimes and not scrolls:  # the whole board shows: think as long as finish() does, and count the matches until it hops
                        sits = next(((c, v) for row in see for c, v in enumerate(row) if 20 < v < 30), None)
                        if any(now - t < 0.8 for t, _ in pending.values()) or not sits and now - alive < 1.5:
                            continue  # it may be on its way
                        if sits != perch or moves < landed:
                            perch, landed = sits, moves
                        age = moves - landed if moves - landed < 5 else 3
                        planner.SLIMES = starfish(see, slimes, self.starry == self.level) + 1000 * age
                        if planner.SLIMES % 1000 >= 100:
                            self.starry = self.level
                    todo, gone = plan(see, skip, (min(BATCH, 2) if scrolls else 5 - age) if slimes else BATCH, off, PONDER if slimes and not scrolls else None)  # off: an offer may pop up under the finger  # a slime leaves after 5 matches
                    x = see
                    for k, pair in enumerate(todo if slimes else []):  # hit, it goes at once
                        if any(20 < x[r][c] < 30 for r, c in pair):
                            todo, gone = todo[:k + 1], gone and k + 1 == len(todo)
                            break
                        x = after(x, pair)
                    x = see
                    for k, pair in enumerate(todo if not scrolls and slimes <= 1 and self.hammers > 0 and self.struck < 2 else []):
                        x = after(x, pair)
                        if goals(x) <= 5 and len(pairs(x)) <= 3:
                            todo = todo[:k + 1 if pairs(x) or not k else k]  # time to think about a hammer, with a match left
                            break
                if scrolls and not hold and (not todo or deep) and asked != moves and not any(now - t < 0.8 for t, _ in pending.values()):
                    was, deep = self.left, False
                    made = self.finish()
                    moves += made
                    self.home()
                    deep = bool(made and (self.ended[0] or self.left < was))
                    asked, looks = (-1, 0) if deep else (moves, 4)  # it stops after 60 looks: go on while goals go. Else across() is next
                    if self.restarted:
                        self.restarted, opened, begun = False, time.time(), time.time()
                    offset, past, pending, known, alive = -1, [], {}, {}, time.time()
                    continue
                if scrolls and not hold and not todo and looks == 4 and not any(now - t < 0.8 for t, _ in pending.values()):
                    looks = 0 if self.across(slimes) else 5
                    self.home()
                    if looks and not STARS[0]:  # nothing left on the whole board: try the starfish
                        STARS[0], looks = True, 0
                    time.sleep(0.5)
                    offset, past, pending, known, alive = -1, [], {}, {}, time.time()
                    continue
                if scrolls and not hold and looks < (2 if todo else 4) and not any(now - t < 0.8 for t, _ in pending.values()) and \
                        (not todo or not slimes and not goals(see)):  # more of the board is above or below
                    before = o, b
                    b, o, a = self.look(way > 0, a)
                    if b and not button(a):
                        im = Image.fromarray(a.astype(np.uint8))
                        if (o, b) == before:
                            way = -way
                        looks += 1
                        offset, past, pending, known, alive = -1, [], {}, {}, time.time()
                    elif empty_view(a) and not button(a):  # fewer rows than the level can scroll: this look would be repeated for ever. finish() sees them all
                        looks, deep, asked = looks + 1, True, -1 if asked != moves else asked
                    continue
                if todo and (gain(see, todo[0]) or len(todo) > 1 or not pending or line):
                    film = film[-40:] + [(moves, im)]
                    if DBG:
                        os.path.isdir(DBG) and im.save(os.path.join(DBG, '%d_%03d.png' % (self.level, moves)))
                        print('%.1f' % (now - self.start), todo, flush=True)
                    if now - self.tapped > 1 and not pending:
                        self.seen = a, now  # nothing moves: a number that looks selected is, so tap() reckons with it
                    self.tap([(X0 + DX * c, Y0 + DY * r + 2 * o) for pair in todo for r, c in pair])
                    t = time.time()
                    for pair in todo:
                        pending[pair] = t, [b[r][c] for r, c in pair]
                    moves, past, popups, hints, looks = moves + len(todo), [], 0, 0, 0
                    STARS[0] = False
                    if won and moves > 4:
                        won = False
                        json.dump({'level': self.level, 'hammers': self.hammers, 'coins': self.coins}, open(STATE, 'w'))
                    if gone:
                        hold = t + 0.35
            if (self.level, self.lost) != (least or [0])[0] or self.left < least[1]:
                least, worked = ((self.level, self.lost), self.left), now
            slow = now - max(begun, worked)  # a long level is not stuck while goals go
            if now - alive > 12 or slow > 400:
                shots = [np.asarray(screencap(), dtype=np.int16)]  # still moving, as on the win page? Then wait
                time.sleep(2.5)
                shots.append(np.asarray(screencap(), dtype=np.int16))
                if slow <= 460 and (button(shots[1]) or np.abs(shots[1] - shots[0])[:, 120:].mean() > 3):
                    print('not stuck: the picture still changes', flush=True)
                    self.eyes.restart()  # the video was behind
                    alive, past, pending, hold = time.time(), [], {}, 0.0
                    continue
                there = clear_read(shots[1], grid(shots[1]))
                if slow <= 460 and there and (len(there) != len(b) or sum(u != v for p, q in zip(there, b) for u, v in zip(p, q)) > 3):
                    print('not stuck: the video shows an old board', flush=True)
                    self.eyes.restart()
                    alive, past, pending, known, offset = time.time(), [], {}, {}, -1
                    continue
                print('board', b, flush=True)
                if self.guess(b, o):
                    alive, past, pending, known, offset = time.time(), [], {}, {}, -1
                    continue
                self.rescue(im, 'stuck board')
                opened = time.time()
                alive, begun, past, pending, hold = time.time(), time.time(), [], {}, 0.0

if __name__ == '__main__':
    if sys.argv[1:2] == ['look']:
        b = read(np.asarray(Image.open(sys.argv[2]).convert('RGB').resize((540, 1140)), dtype=np.int16))
        print('\n'.join(' '.join('%2d' % v for v in r) for r in b), pairs(b))
    else:
        if os.name == 'nt':  # keep the laptop awake while this runs
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
        Player.tap, Player.look, Player.finish = timed('tap', Player.tap), timed('look', Player.look), timed('finish', Player.finish)
        p = Player()
        try:
            p.play()
        finally:
            p.eyes.close()
