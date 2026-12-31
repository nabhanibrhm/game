# Handoff, 2026-12-31 20:15

## Where things stand

**Number Match: Ten Crush** (`net.happywit.numberblast`) - **the current game**, against friends' AI
- Goal: first to reach **level 2001**. Now playing **level 248** (`nummatch.json`), at 20:15 on 2026-12-31.
- Battery 85%, 41 C. On the laptop's USB port it lost about 4% an hour before, 4% in 42 minutes now. The user said: keep going until 15%.
- 150 game coins, 9 hammers, 10 bombs. 180 coins each went to levels 194, 198, 200 and twice to 201 (198 and 201 were lost anyway).
- Level 224 to 230 took about 90 s each. Level 230 took 18 minutes and many tries, see "Refused matches".
  Since then: winning tries took 69 to 161 s, about 110 s on average (levels 236 to 248; boards now have 22 to 26 rows). With lost tries
  and repairs it was about 190 s a level. At 110 to 190 s a level the rest takes 54 to 92 hours.

**X2 Puzzle** (`com.unicostudio.x2number`) - finished
- **Step 250 reached**, the goal, at 22:33 (checked in the game's own popup). Record tile 512v,
  score 20,760,120. Step 111 to 250 took about 4 hours.
- No new goal yet. The player stops at once unless `GOAL` is set higher.
- The board is open in the game with the "step 250" popup on it, screen turned off. `x2.py` closes
  that popup by itself.
- Battery 73%, 42 C. 34,163 game coins; a hammer costs 2,350.
- Tell the user each new step with the time, and the battery and temperature now and then.

**2248** (`com.oakgames.linked2248.numberpuzzle`)
- **Step 250 reached**, the goal (checked in the game's pause menu). Crown tile 512v, score 10,266 K.
- 32,062 gems. The bot spent none and bought nothing.
- Battery 57%, 43 C. The board is open in the game, screen turned off.
- No new goal yet. The bot stops at once unless `GOAL` is set higher.

**Merge Restaurant** (`com.potatoplay.mergerestaurant`)
- Level 8, goal 10, then keep going. Last seen: coins 190, gems 168.
- Cleaning closet is level 5. Open orders wanted coins, soap and brush, hammer, paint brush,
  bucket and towel, blue bench. Check the screen, this may be out of date.

## Number Match

### Payment sheet

The bot opened Google Play's payment sheet twice on 2026-12-31 (00:47, Rp 16.000, and 01:57, probably Rp 93.000).
**Nothing was bought**: paying needs "Slide to buy". Offers slide in just when the bot taps, with their price button
around x 170 to 780, y 1600 to 1750. Now "Tap to play" is a tap on the empty sky, PLAY is tapped at 540,1845, and
buttons in the price zone (`PRICE`) are pressed only after 2.5 s without movement.

It opened a **third time at 16:51** (Rp 16.000, "First purchase offer", level 224). Again nothing was bought; one Back closed it.
Most likely cause: the bot stays away from the price zone for some seconds after a level opens, but counted them from the
win, not from the last "Next Level" tap. Changed after that: it counts from the last button and waits 8 s (`OFFER`).

After it the user said: go on, and always close an offer with its X.

Before that, the user decided on 2026-12-31: the bot may go on, and purchase authentication stays **off**. So "Slide to buy" is the
only barrier. **If the sheet opens again: one Back, leave the bot off, commit and push, and ask.**

### Running it

`UNTIL=HH:MM python3 -u nummatch.py > num.log 2>&1` as a background task (`python` on the Windows laptop). On WSL:
`pip install numpy scipy`, and `gcc` must be there, else the solver falls back to slow, much weaker Python planning.
It ran on WSL all morning, from its own environment: `~/.venvs/game/bin/python -u nummatch.py` (the system's scipy does
not fit its numpy there). Watch `num.log` for `^LEVEL|^FAILED|^RESCUE|^UNCLEAR|^STOPPED|^TIME|^LOW|COINS|Traceback|Error`.
The user wants each new level with battery, temperature and time. If the game was played by hand, set the level in `nummatch.json`.

- `nummatch.py` reads the screen and taps. `planner.py` picks matches with `nmsolve.c`, which plays the level to its end in
  memory. `python nm_lab/sim.py new 70000 15 3` measures it on simulated levels: 62% won against 22% for the old planning.
- `new/` collects pictures of new screens, failed tries and restarts. Look there when it is stuck, and delete them after.
- Another app in front stops it at once. Three restarts without a win stop it with `UNCLEAR`.

### Coins

The user allowed game coins on 2026-12-31: "if we have enough coin when no number left, you can use it but use it wisely".
When no pair is left, "Continue?" sells more numbers for 180 coins. `play()` pays only if the button shows exactly 180
(`numrevive_180.png`), once a try, with 2 goals or fewer left in a try longer than 90 s, or 5 or fewer after two failed
tries (a restart of the bot forgets those). Report each use. Never tap "FREE" (a video ad), "Try Free" (a subscription)
or the Rp offers on the same popup.

`nummatch.json` holds `coins`, at least what is there: wins are not added, so correct it by hand now and then. The bot pays
only when it has 180, and only with 1 goal or more left (0 means that something was misread).

### Hammers

The user allowed free hammers and bombs on 2026-12-31, when a level is nearly won. Bombs are not built in: what they clear is
not known. `hammer()` uses at most 2 hammers a try, with 5 goals or fewer and 3 matches or fewer left, when the solver sees
no way to win without, and sees one with it. It must come before the last match is gone: the game ends the try then.
Tap the hammer, the number, then the orange "Hammer" button; the X cancels. It takes away one number and nothing around it.
It worked in real levels (230 twice, 235, 238, 240 to 242). It is also allowed with one last slime left. Not known: whether it hits a slime.

- The bot reads the count from the badge on the hammer (`stock()`), so chests and hammers used by hand are counted. A 3 and a 5 look
  alike there; such a number is skipped. A hammer counts as used when that number goes down.
- With rings left, a way to win may need luck. Near the end the bot compares the odds and takes a hammer if they are clearly better with
  one: 65 of 68 made-up endgames won against 49, with 38 hammers instead of 10 (`python nm_lab/ringham.py . 0 24`).

### Ice

The number shines through the ice, and comes out as it looks. Clear ice (teal edge) has one layer, frosted ice (white edge) two.
Each of the two numbers of a match next to it takes one layer away, so a match can take both. In the code ice is `-10 * layers - color`;
`-3` is ice that could not be read (a snow cap, not seen melting yet). Checked with 11 recorded pairs of scans. In simulation it takes
4.5 looks a level instead of 23. Asking the solver for 12 matches a look instead of 6 did not help (154 simulated boards).

### Refused matches

- A tap that got lost, or a swipe that began on a number, leaves that number selected (a lighter tile). `selected()` sees it and
  `cleared()` taps only what is missing. Swipes now begin on an empty cell if they can.
- The picture can differ from what the game has in memory: two 7s stayed on the board of level 230 and were refused for minutes, and
  after a restart of the game the level was won. `resync()` restarts the game after two refused matches, twice a try at most (`RESYNC`).
- A wrong join looks the same. `joined at 6 instead of 11` in the log means a wrong height was remembered; it is forgotten after each lost try now.
- "HUGE: row N does not show" costs about 10 s, some levels have one. The cause is not known yet.
- `DESYNC=1 python nm_lab/finish_test.py slime 8` simulates a game that refuses matches.

### Tall boards

12 rows show at once. How `finish()` handles a board depends on its height, which it finds by itself:

- Up to 24 rows: the top and bottom views overlap and are joined by comparing the pictures.
- 25 or 26 rows: they do not overlap. The rows that are cut off at the edges are read from the bit that shows (`strip()`)
  and tapped there. `measure()` scrolls halfway once to tell the height.
- 27 rows or more, or when the bottom is blank: `finish_huge()` pages through the board (`survey()`) and follows the
  solver's way without looking at everything again. The solver takes up to 30 rows. It needs far fewer scrolls, so it may
  be worth using for lower boards too (not tried).
- Boards of up to 24 rows without slimes now go through `finish_huge()` too, from the start of the level, with two quick swipes a scan.
- With slimes, `finish()` looks only at the half that shows and works out the other half (40% fewer scrolls in simulation).
- Restarting the game brings back the same board, so a restart alone does not free a stuck one.
- Hold the finger still for 0.6 s at the end of a drag. With 0.2 s the board drifts on for 1.7 s.
- `python nm_lab/tall_test.py 28 3` plays rendered boards of 28 rows through the real reading, scrolling and joining.

### Rules of the game

- Match equal numbers or numbers adding to 10, with only blanks between: straight, diagonal or in reading order. Empty rows go away.
- Grass and crowned digits: match the number. Balloon, stone, ice: make a match next to it. Metal box: 3 matches, one per lamp.
- Slime: match its number; it moves after 5 matches. Boulders stay for ever.
- **Green hat** ("5/7"): fills like a magic hat, then throws new grass on the board. The bot fills these first.
- **Magic hat** ("6/8"): fills as the cells around it are cleared. **Ring**: never used up, each match gives it a new number.
- Lily pads count like grass. **Lotus flower** on a pad: a match next to it opens it, there is a number on a pad below.
- **Pink slime** (from level 201): sits dizzy, with stars around its head, between two **starfish**. A starfish covers a cell, which
  may be blank or not. Matches go through it if the cell is blank; the bot tries that only when no other match is left.
- A lost level starts again from the same board. Boards of up to 27 rows were seen.

### Learned while playing

- Level 242 hung for 4 minutes: `regroup()` tried every order of a plan of 17 matches. It stops after 400 steps now. If nothing is
  tapped for 2 minutes, the log gets a line `Error: nothing tapped` with the place in the code.
- Two fails on one level usually meant a reading error, not bad luck. Compare `new/fail<level>_*.jpg` with what
  `python nummatch.py look <picture>` reads. Fixed so far: numbers shining through slimes, slimes in the target box, tapped rings.
- A scroll sometimes does not register. How far a board scrolls stays the same for the whole level, so `joined()`
  remembers it and refuses other results. The scroll range stays even when the board gets shorter (`empty view` in the log).
- `finish()` plays tall boards with both halves known. `python nm_lab/finish_test.py slime 16` tests it without a phone.
- A magic hat can still want a match when the bot counts 0 goals (level 183).
- The same match was tapped for 100 s on level 184 without going. It is now skipped, and pictures are saved as `new/nogo*`.
- A new video stream takes a while to start. Until it does, `play()` uses screenshots and never the old picture.
- The video can freeze on a popup that is already closed. After two tries to close one, the video is restarted.
- Screenshots take 2.3 s on WSL, so `look()` uses the video and falls back to them only when it must (`shot` in `spent:`).
- Each `LEVEL` line is followed by `spent:`, the seconds that went into thinking, tapping and scrolling. Scrolling is
  still the largest part of a slow level.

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
- **Moves are picked with `x2value.bin`**, a table of how good boards are, learned from simulated
  self-play (67 moves per step against 194 before, and about 65 on the phone). `x2.py` does not start
  without it.
- The game deals five tile sizes, equally often: record / 1024 times 1, 2, 4, 8 and 16. Smaller tiles
  are removed. After a merge, the merged tile merges again from its new place before anything else.
- `DBG=1` in front of the command also logs every move and every surprise (a board other than expected).
- A few surprises per 100 moves are normal. A brief blue flash can be read as a tile: it once gave a
  false step 97, so a record the last move should not have made must now stay for 4 s to count.
- Tiles are read by color. **Colors repeat every 16 doublings** (128K looks like 2). `x2.json`
  holds every value reached, and `x2.py` works out the colors up to two doublings past the record.
- At the start, the largest entry in `x2.json` counts as the record. **It must be within two
  doublings of the real one**, or tiles are misread. If someone played by hand past that, add the
  record: `python3 -c "import json;c=json.load(open('x2.json'));[c.setdefault(str(1<<e),c[str(1<<(e-16))]) for e in range(17,N+1)];json.dump(c,open('x2.json','w'))"`
  where `N` is the record's exponent (step + 8). In a new game, or if a false record was saved,
  delete the entries above the real record.
- When the step jumps or stays put unusually long, compare a screenshot with the log.
- It taps only while the game is in front (an open notification panel also blocks it), and stops with `s.png` when it cannot read the board.

### When it stops

| Message | What to do |
|---|---|
| `UNCLEAR: no board on screen` | A new popup. Add its close button, see below, and restart. |
| `UNCLEAR: unknown colors` | Look at `s.png`. It is often a popup, or "Out of moves" (below). |
| `STOPPED: game not in front` or `UNCLEAR` with another app | The user is using the phone. Do not touch it; wait. Delete the screenshot. |
| `OSError` / `no devices` | The USB link dropped. Check `adb devices` and restart. |
| `GOAL` | Goal step reached. Tell the user. |

Popups seen and handled: Happy Hour and Score Rush (X), "Double it" and step reached
("No Thanks"), "Preview" (X), record share (X), block eliminated (OK), "Rate Us" (X, never rate).

### Out of moves

The "Keep Playing?" popup offers a hammer or a swap for game coins, "No Thanks" (ends the game) and
a real-money coin offer (never). **The user said "hammer whenever stuck" on 2026-12-30**: use one
without asking and report it (game coins only; swaps were not approved). Tap the hammer, close any
popup, then tap the block to remove. Look first for a block whose removal brings equal big tiles
together (at step 58 that joined three record tiles and gave two steps), else simulate each removal.
With the new strategy it ran out only once, at step 228, after the video froze (below).

### Frozen video

The video stream sometimes stops sending pictures without ending. The player used to keep tapping
from the old picture, which filled the board. Now it ignores a picture older than 0.4 s, uses
screenshots, and restarts the stream after 4 s (`video froze: restarting it` in the log). This
happened about every 3 minutes and needs no action. `bot.py` (2248) does not have this fix.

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
