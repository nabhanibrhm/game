# Handoff, 2026-12-29

## Where things stand

**2248** (`com.oakgames.linked2248.numberpuzzle`)
- Step 126. The goal of step 100 is reached.
- Last run stopped on purpose at 15% battery.
- About 3,000+ gems. None spent, none bought.

**Merge Restaurant** (`com.potatoplay.mergerestaurant`)
- Level 8, goal 10, then keep going. Last seen: coins 190, gems 168.
- Cleaning closet is level 5. Open orders wanted coins, soap and brush, hammer, paint brush,
  bucket and towel, blue bench. Check the screen, this may be out of date.

## For Claude: how to continue 2248

The user says "continue". Then:

1. `adb devices` must show `device`. Run `./n.sh shot`, look at `s.png`, delete it.
2. On the home menu, open the board: `./n.sh do "t 540 1524 4"`.
3. Start the bot as a background task: `python3 -u bot.py 100000 > run.log 2>&1`
4. Watch `run.log` with a monitor on
   `^STEP|^HOT|^COOL|^LOW|^UNCLEAR|^STOPPED|^NO MOVES|^Traceback`.
   Tell the user each new step with the battery level (`adb shell dumpsys battery`).
   Monitors expire after 30 minutes, so re-arm.
5. On "stop", stop the bot task and the monitor at once.

Keep answers short, result first.

## When the bot stops

| Message | What to do |
|---|---|
| `UNCLEAR`, popup in `s.png` | Close it with its X. Never tap Share, Submit, video or purchase buttons. |
| `UNCLEAR`, one tile unread | `python3 bot.py teach row,col,value`. A new record tile is `2 ** (step + 8)`. |
| `LOW battery` | Expected. Charge first, or set `FLOOR` lower. |
| `device offline` | Replug the cable, unlock the phone. |

Popup buttons are learned from files named `pop_<tapX>_<tapY>_<x>_<y>.png`: a half-size crop of the
button, where `x,y` is its top-left corner on the real screen. In `s.png` saved by the bot,
screen `x = 2 * px` and `y = 2 * py + 330`.

## Learned the hard way

- About 2.3 s per move. The game's own animation (about 1.2 s) is the limit.
- `STEP` (seconds per tile in a swipe) below 0.025 skips tiles.
- Windows `adb.exe` cuts binary stdin at byte 0x1A, so touches are sent as text through one shell.
- Swiping before tiles land (`EARLY=1`) gained nothing.
- Phone ran at 41 to 42 C. Battery drained about 1% every 6 minutes on a PC USB port.

## Phone settings

- "Stay awake" (Developer options) is on: the screen stays on while plugged in.
- Private DNS was set to `dns.adguard-dns.com` to block ads. Undo:
  `adb shell settings put global private_dns_mode opportunistic`

## Not tested

The paths were changed for portability after the last run, and none of it has run on the laptop.
`n.sh` and `g.sh` need `bash` and `timeout` (on macOS, install coreutils).
