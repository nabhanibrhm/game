# Handoff, 2026-12-30 10:45

## Where things stand

**X2 Puzzle** (`com.unicostudio.x2number`) - **the current game**, against friends' AI
- **Goal: step 250.** Now at **step 39** (record tile 128a). Stopped on the user's "stop" at 10:38.
- 1.1 s per move and about 230 moves per step, so roughly 15 hours of play are left.
- The board is open in the game, on the work computer (WSL). Battery 71%, 39 C.
- About 5,000 game coins. One hammer was bought today (575), with the user's OK.

**2248** (`com.oakgames.linked2248.numberpuzzle`)
- **Step 250 reached**, the goal (checked in the game's pause menu). Crown tile 512v, score 10,266 K.
- 32,062 gems. The bot spent none and bought nothing.
- Battery 57%, 43 C. The board is open in the game, screen turned off.
- No new goal yet. The bot stops at once unless `GOAL` is set higher.

**Merge Restaurant** (`com.potatoplay.mergerestaurant`)
- Level 8, goal 10, then keep going. Last seen: coins 190, gems 168.
- Cleaning closet is level 5. Open orders wanted coins, soap and brush, hammer, paint brush,
  bucket and towel, blue bench. Check the screen, this may be out of date.

## X2 Puzzle

To continue: `git pull`, open the game on the phone, tap Play so the board shows, then start
`python3 -u x2.py > x2.log 2>&1` as a background task (`python` on the Windows laptop).
`python3 x2.py 40` plays 40 moves only. `GOAL=300` changes the goal step (default 250).

- One tap on a column shoots the current tile up. Equal neighbours merge into it (value times 2
  for each neighbour, so three equal tiles jump two steps), columns close up, and merges chain.
  5 columns, 7 rows. The next tile is sometimes hidden as "?".
- Step `s` is the `2 ** (s + 8)` tile: 512 is step 1, 64K is step 8.
- Watch `x2.log` with a monitor on
  `^STEP|^GOAL|^COLOR|^UNCLEAR|^STOPPED|^NO MOVES|^LOW|^Traceback|^done|00 moves,|Error`.
  Monitors expire after 30 minutes, so re-arm. On "stop", stop the player and the monitor at once.
- Tiles are read by color. **Colors repeat every 16 doublings** (128K looks like 2). `x2.json`
  holds every value reached, and `x2.py` works out the colors up to two doublings past the record.
- If someone played by hand and the record moved two or more doublings past the last entry in
  `x2.json`, add the colors before starting, or big tiles read as small ones:
  `python3 -c "import json;c=json.load(open('x2.json'));[c.setdefault(str(1<<e),c[str(1<<(e-16))]) for e in range(17,N+1)];json.dump(c,open('x2.json','w'))"`
  where `N` is the record's exponent (step + 8).
- When the step jumps or stays put unusually long, compare a screenshot with the log.
- It taps only while the game is in front, and stops with `s.png` when it cannot read the board.

### When it stops

| Message | What to do |
|---|---|
| `UNCLEAR: no board on screen` | A new popup. Add its close button, see below, and restart. |
| `UNCLEAR: unknown colors` | Look at `s.png`. It is often a popup, or "Out of moves" (below). |
| `STOPPED: game not in front` or `UNCLEAR` with another app | The user is using the phone. Do not touch it; wait. Delete the screenshot. |
| `OSError` / `no devices` | The USB link dropped. Check `adb devices` and restart. |
| `GOAL` | Goal step reached. Tell the user. |

Popups seen and handled: Happy Hour and Score Rush (X), "Double it" and step reached
("No Thanks"), record share (X), block eliminated (OK), "Rate Us" (X, never rate).

### Out of moves

The "Keep Playing?" popup offers a hammer or a swap for game coins, "No Thanks" (ends the game) and
a real-money coin offer (never). **Ask the user before spending coins**, unless they say to use a
hammer whenever stuck. To use one: tap the hammer, then the block to remove. Simulate each removal
with `x2.choose` first; on 2026-12-30 removing one 128M set off a chain from step 21 to 23.

A popup button is a file `x2pop_<tapX>_<tapY>_<x>_<y>.png`: a half-size crop of the button, where
`x,y` is its top-left corner on the screen. In the `s.png` saved by `x2.py`, screen `x = 2 * px`
and `y = 2 * py + 250`.

Never tap the video button, "Claim", "Share", the coin "+" or price buttons, or the banner ad.
Hammer and swap cost coins.

`x2.py` now runs on both the Windows laptop and the work computer (WSL).

### Playing on an iPhone (asked 2026-12-30, nothing built or tested)

The move logic carries over; screen capture and touch need replacing. The user has Windows or Linux
only, so the suggestion is [SideTap](https://github.com/ucsandman/sidetap) on the Windows laptop
(free Apple ID, re-signed every 7 days, Developer Mode, iOS 17+). Waiting for the iPhone model and
iOS version. X2 only needs taps; 2248 needs a multi-point drag that may not be possible.

## For Claude: how to continue 2248

Only if the user asks for 2248; "continue" on its own now most likely means X2.

The user says "continue". Ask for the new goal step first. Then:

1. `adb devices` must show `device`. Run `./n.sh shot`, look at `s.png`, delete it.
2. On the home menu, open the board: `./n.sh do "t 540 1524 4"`.
3. Start the bot as a background task: `GOAL=300 python3 -u bot.py 100000 > run.log 2>&1`
   (put `UNTIL=HH:MM` in front to stop at a set time).
4. Watch `run.log` with a monitor on
   `^STEP|^GOAL|^LOW|^TIME|^UNCLEAR|^STOPPED|^NO MOVES|^Traceback`.
   Tell the user each new step with the battery level (`adb shell dumpsys battery`).
   Monitors expire after 30 minutes, so re-arm.
5. On "stop", stop the bot task and the monitor at once.

Keep answers short, result first.

## When the bot stops

| Message | What to do |
|---|---|
| `UNCLEAR`, popup in `s.png` | Close it with its X. Never tap Share, Submit, video or purchase buttons. |
| `UNCLEAR`, tiles unread | `python3 bot.py teach row,col,value ...`. Work out the value from the tile color, see below. |
| `LOW battery` | Expected. Charge first, or set `FLOOR` lower. |
| `TIME` | Expected, the `UNTIL` time was reached. |
| `GOAL` | Goal step reached. Tell the user. |
| `device offline` | Replug the cable, unlock the phone. |

Popup buttons are learned from files named `pop_<tapX>_<tapY>_<x>_<y>.png`: a half-size crop of the
button, where `x,y` is its top-left corner on the real screen. In `s.png` saved by the bot,
screen `x = 2 * px` and `y = 2 * py + 330`.

## Tile values

- The record tile at step `s` is `2 ** (s + 8)`. The pause button shows the true step.
- **Do not work values out from the labels.** They jump (`16o` is followed by `64o`, there is a
  `1024o` before `1p`). Teaching from labels made about half the moves miss.
- Tile colors repeat every 16 doublings, and the board spans less than that, so color gives the
  value. Take the color to exponent mapping from templates in `tiles.json` that already work.
- A high miss count in `run.log` (`note: move did not go as planned`) usually means a wrong template.
  Remove the templates for the doubtful values and teach them again.

## Learned the hard way

- About 2.5 s per move. The game's own animation (about 1.2 s) is the limit.
- `STEP` (seconds per tile in a swipe) below 0.025 skips tiles.
- Windows `adb.exe` cuts binary stdin at byte 0x1A, so touches are sent as text through one shell.
- Swiping before tiles land (`EARLY=1`) gained nothing.
- Killing the bot mid-swipe can leave a finger held down on the board. Lift it before restarting:
  `python -c "import bot; s=bot.Shell(); s.require_game(); s.ask(s.events([(3,47,0),(3,57,-1),(1,330,0),(0,0,0)]))"`
- The temperature pause was removed at the user's request. Phone ran at 43 to 44 C.
- Battery drained about 3% an hour while playing, on the laptop's USB port.

## Phone settings

- "Stay awake" (Developer options) is on: the screen stays on while plugged in.
  `adb shell input keyevent 223` turns it off.
- Private DNS was set to `dns.adguard-dns.com` to block ads. Undo:
  `adb shell settings put global private_dns_mode opportunistic`

## Computers

- The bot ran on the WSL work computer and on the Windows laptop (Git Bash, plain `adb`).
- On the laptop `python3` is a Microsoft Store stub: use `python`. `n.sh` calls `python3`, so put a
  small `python3` script that runs `python` on `PATH` first.
- `g.sh` has not run since the paths changed. `n.sh` and `g.sh` need `bash` and `timeout`
  (on macOS, install coreutils).
