# Handoff, 2026-12-29 16:25

## Where things stand

**2248** (`com.oakgames.linked2248.numberpuzzle`)
- Step 135. The goal of step 100 was reached at 13:44. Biggest tile 8k, score 3,263,162.
- Last run stopped on purpose at 16:25. Battery 70%, 39 C. The board is open in the game.
- 16,115 gems. None spent, none bought.
- **Goal now: step 250**, competing with friends' AI. The bot stops there by itself.
- About 1.35 minutes per step so far, so 115 steps is roughly 2 hours 35 minutes.

**Merge Restaurant** (`com.potatoplay.mergerestaurant`)
- Level 8, goal 10, then keep going. Last seen: coins 190, gems 168.
- Cleaning closet is level 5. Open orders wanted coins, soap and brush, hammer, paint brush,
  bucket and towel, blue bench. Check the screen, this may be out of date.

## For Claude: how to continue 2248

The user says "continue". Then:

1. `adb devices` must show `device`. Run `./n.sh shot`, look at `s.png`, delete it.
2. On the home menu, open the board: `./n.sh do "t 540 1524 4"`.
3. Start the bot as a background task: `python3 -u bot.py 100000 > run.log 2>&1`
   (put `UNTIL=HH:MM` in front to stop at a set time).
4. Watch `run.log` with a monitor on
   `^STEP|^GOAL|^HOT|^COOL|^LOW|^TIME|^UNCLEAR|^STOPPED|^NO MOVES|^Traceback`.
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
| `TIME` | Expected, the `UNTIL` time was reached. |
| `GOAL` | Step 250 reached. Tell the user. |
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

The portable `bot.py` and `n.sh` ran fine on the WSL work computer (16:13 to 16:25).
Nothing has run on the laptop yet, and plain `adb` (without the WSL path) is untested.
`g.sh` has not run since the paths changed. `n.sh` and `g.sh` need `bash` and `timeout`
(on macOS, install coreutils).
