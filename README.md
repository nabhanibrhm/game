# Phone game bots

Plays Android games over USB with adb. Game progress lives on the phone, so any computer can carry on.

## Setup on a new computer
- Python 3 with Pillow (`pip install pillow`), `ffmpeg`, and Android platform-tools (`adb`).
- On WSL with the Windows adb, set `WIN_ADB=/mnt/c/path/to/adb.exe` if it is not in `C:\\src\\android-sdk`.
- Plug in the phone, unlock it, allow USB debugging. `adb devices` must show `device`.
- Screen layout and touch device (`/dev/input/event1`) are for an ASUS X01BDA, Android 9, 1080x2280.

## 2248 (`com.oakgames.linked2248.numberpuzzle`)
Open the board in the game, then:

    python3 bot.py 100000

- Stops at 15% battery (`FLOOR=10 python3 bot.py 100000` to change). No temperature pause.
- `UNTIL=16:25 python3 bot.py 100000` also stops at that time.
- Stops at step 250 (`GOAL=300 python3 bot.py 100000` to change).
- `Ctrl+C` stops it at once. It also stops on an unknown screen and saves it as `s.png`.
- `python3 bot.py teach row,col,value` teaches it a tile it could not read.
- `n.sh` takes a screenshot or taps by hand: `./n.sh shot`, `./n.sh do "t x y"`.
- Reached step 250 on 2026-12-29.

## X2 Puzzle (`com.unicostudio.x2number`)
Open the board (tap Play), then:

    python3 x2.py

- `python3 x2.py 40` plays only 40 moves. `Ctrl+C` stops it. It stops at step 250 (`GOAL=300` to change).
- It needs `x2value.bin`, the learned table it picks moves with.
- Reached step 100 and step 250 on 2026-12-30.
- It stops on anything it cannot read and saves it as `s.png`. Details are in HANDOFF.md.

## Number Match: Ten Crush (`net.happywit.numberblast`)
Open the game, then:

    python3 nummatch.py

- `UNTIL=05:00 python3 nummatch.py` stops at that time. It stops at level 2001 (`GOAL=...`) and at 15% battery (`FLOOR=...`).
- Needs numpy and scipy (`pip install numpy scipy`), and `gcc` to build its solver `nmsolve` by itself.
- **Read "Payment sheet" in HANDOFF.md before starting it.**

## Arrow Sort Master
`arrow.py`, paused.

## Merge Restaurant (`com.potatoplay.mergerestaurant`)
Played by hand with `g.sh` (see the comments at its top). Goal: level 10, then keep going.
Gems may be used wisely; never top them up.

## Rules
- Never buy anything with real money. Do not start video ads.
- Only touch the game, and only while it is in front.
- Close forced full-screen ads with Back, without tapping inside them.
- Delete screenshots after use. Stop at once when told to.
