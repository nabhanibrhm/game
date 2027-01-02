# Handoff, 2027-01-02 00:40

## Where things stand

**Number Match: Ten Crush** (`net.happywit.numberblast`) - **the current game**, against friends' AI
- Goal: first to reach **level 2001**. Now on **level 700** (`nummatch.json`), at the start of the second try. **The user said stop at 00:39 on
  2027-01-02**; the bot is off, the level is open in the game, the screen is off and locked (**the user has to unlock it**). The user's rule before
  that: keep going until 15% battery. Do not buy anything.
- Battery 39%, 43 C at 00:39. It loses a bit over 5% an hour while playing. **The laptop's USB port does not charge the phone while the game is
  open** (44% at 15:27 and at 18:14, with the bot off); use a wall charger.
- "Stay awake" (Developer options) was found off at 19:14 on 2027-01-01, not by the bot. Taps keep the screen on while the bot plays; before it
  starts the phone can lock itself, and then the log says `SLOW: the system does not answer`.
- 12 hammers, 4 bombs, 1630 coins. Paying coins is off (`PAY`). Nothing was bought.
- Levels 551 to 599 took 91 minutes (3 lost tries), 600 to 650 93 minutes (4), 650 to 700 103 minutes (7, at least 4 of them before the bot knew blue
  hats). About 110 to 120 s a level, so about 45 hours of play are left, and about 3 charging breaks.
- **Level 700**: 27 rows, 9 yellow slimes, 7 blue hats, much grass and ice. First try lost after 485 s with 4 goals left. No new tile, read correctly in the
  pictures looked at: a hard one like 550.
- Levels 538 to 546 took 58 minutes: 540 (18 minutes, won at the 4th try), 543 (a loop, 10 minutes) and 545 (23 minutes, 2nd try), see below.
- Levels 500 to 538 took 58 minutes, with two lost tries (510, 525). Bombs took the last slime on 515 and 520 and both levels were won.
- Levels 463 to 500 took 73 minutes, with one lost try (491). 464 to 483 about 86 s each, 496 to 499 about 195 s each.
- Levels 400 to 450 took 88 minutes with the last one and its lost try, 451 to 462 about 55 s each. From 407 (the new version) to 462 only one try
  was lost (on 450). Levels just after a multiple of 50 are easy, those before the next one slow. The rest would take about 45 hours of play
  and about 3 charging breaks.
- Pace, lost tries included: levels 243 to 248 about 190 s each. Levels 248 to 250 (27 rows) took hours with repairs and the crash
  below; the last lost try on 250 alone took 278 s. Levels 251 to 268 took about 48 s each and none was lost, but **their boards are
  lower** (mostly 12 to 19 rows), so this does not show how much faster the bot itself is. Expect it to slow down again on tall boards.
- Level 346 alone took from 02:05 to 03:09, see "Slimes and starfish".
- Levels 270 to 295 took about 83 s each with no lost try; 296 took 15 minutes, see "Level 296".
- At 48 s a level the rest would take 23 hours, at 190 s 91 hours.
- The phone hung at 21:03, see "The phone hung".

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

It opened a **fourth time on 2027-01-01 at 04:13** (Rp 16.000, "First Purchase Offer"), when level 375 had just opened (score 0, no match
made). **Nothing was bought.** One Back closed the sheet; Google Play then showed "Rp 6.000 Play discount" with "No thanks" and
"Continue", which was left alone. The bot stayed off. The guard of 8 s after a level opens (`OFFER`) did not prevent it. The log shows
only taps at 540,1920 (13:00 to 13:02) and 540,140 (13:03) just before; match taps are not logged. Which tap hit the price is not known.
A guess: `PRICE` covers the button where it comes to rest, not while the offer slides in. Also, the bot had tapped inside the offer page
at 00:40 and 01:01 without opening the sheet.
The user then said: reload the game and continue, do not buy anything. Since 04:39 `play()` does not tap the board at all for 8 s (`OFFER`)
after a level opens or an offer is closed, and then taps only once a screenshot shows the level with nothing over it (`in_level()`; else the
log says `something is over the board`). Costs about 9 s a level. `popup:` lines tell how long after the last button an offer was closed.

Before that, the user decided on 2026-12-31: the bot may go on, and purchase authentication stays **off**. So "Slide to buy" is the
only barrier. ~~If the sheet opens again: one Back, leave the bot off, commit and push, and ask.~~ **New rule from the user, 2027-01-03 01:21: if the sheet opens, close it (one Back, nothing tapped
inside it), reopen the game and go on. Never buy anything.** Report it each time.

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

### The phone hung

At 21:03 on 2026-12-31 the phone hung: "not responding" for the game, the system's own screens and others, then system services were
gone. The bot had stopped at 21:02 with "another app is in front". It was not rebooted; it ran again from 22:54.

- **Not known: what caused it.** Phone up for 10 days, load not recorded before it.
- **Possible part of it: the bot.** Between 20:22 and 21:02 it asked for 41 video restarts and restarted the game 8 times (8 and 3 in the
  45 minutes before). A restart only ended adb on the computer, so an old `screenrecord` could go on for up to 170 s next to the
  new one. When `screenrecord` ended at once, the next one was started without a pause (487 times in 20 s against a pretend dead phone).
- **Many of these freezes were not real.** Moving stars and slimes alone changed 2805 pixels between two pictures of the same board,
  and more than 1200 counted as a frozen video. Tiles are compared now (`same()`).
- Now: the old `screenrecord` on the phone is ended first (its id is in `/data/local/tmp/nummatch.pid`), the time between restarts grows
  from 10 to 120 s, and two game restarts within 2 minutes get 30 s more between them.
- `ready()` checks the phone before a restart of the game. If it is slow or something does not respond, the log says `SLOW` and nothing is
  touched until three good answers came, for 10 minutes at most. It has not happened on the phone yet, only in tests.
- Load since then: about 7 (8 cores), steady, one `screenrecord`. Check now and then:
  `adb shell 'uptime; ps -A -o ARGS | grep "[s]creenrecord --"'`. If load climbs and the video freezes in a row, stop the bot.
- `video froze: restarting it` is also printed when the time between restarts does not allow one yet.

### Coins

**Paying is switched off since 01:15 on 2027-01-01** (`PAY = False` in `nummatch.py`), until it is clear that a revived board is played well.
Eight payments in `num.log`: 3 won the level (194, 200, the second on 296), 5 did not (198, twice 201, the first on 296, 326).
The one on 326 was lost by a reading error: a starfish came to sit on a cell that had been blank, the bot took it for blocked, and so did
not see that four matches would win (checked in the solver, no hammer needed). Now a starfish on a cell that was blank just before counts as blank.
It also took a way that needs a lucky slime jump for a sure one, and did not think about a hammer (now it does), and counted 1 goal left where
the target box wanted 2 slimes (`togo()` counts them now).

The user allowed game coins on 2026-12-31: "if we have enough coin when no number left, you can use it but use it wisely".
When no pair is left, "Continue?" sells more numbers for 180 coins. `play()` pays only if the button shows exactly 180
(`numrevive_180.png`), once a try, with 2 goals or fewer left in a try longer than 90 s or 70 matches, or 5 or fewer after two failed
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
  one (`python nm_lab/ringham.py . 0 24 9`, the last number is the stock).
- The fewer are left, the clearer the gain must be: 0.3 more with 10 or more, 0.5 with 5 to 9, 0.7 below. Two in one plan only with 10 or
  more. In made-up endgames: 32 of 34 won with 7 hammers (stock 9), 25 of 34 without any. The older rule used 38 hammers for 65 of 68.
  One hard test board that a hammer used to win is lost now. In 18 real levels (250 to 267) one hammer was used.
- With two or more slimes still wanted no hammer is used.

### Bombs

A bomb works like the hammer: icon (410,1990), a number, then the orange button at 605,2014. It clears the numbers in the marked 3x3 cells and
**counts for the slime and the grass in them** (target
went from 3 slimes to 2; on level 348 the last grass went and the level was won). One trial seemed to clear only the centre number, in a picture
taken after 3 s. `bomb()` uses up to 3 a try (`BOMBS`), keeps 3 in stock (`SPARE`), and only when bombs can do
what is left, with 3 matches or fewer on the board and a win unlikely without. A tool is never tapped when its badge shows a green plus.
`python nm_lab/bombtest.py <picture with a slime>` tests the steps without a phone.

- `bombs_needed()` counts the areas that would collect all that is left (ice, flowers, stone and hats: no bombs). `saving()` stops a plan while
  there are still matches, so that a bomb can come before the last one is gone.
- The badge 9 was read as "3 or 5", so no bomb was ever used on 350. 3, 5 and 9 are told apart now by their open sides (`stock()`).
- An empty view (the lower end of a board that got shorter) made `bomb()` give up. It scrolls up now.

### Green hats

The solver knows hats as `HAT - n` (n numbers still wanted, read from "3/8" by `hat_wants()` with `numhats.txt`). It looks for the whole way to
fill them, using only numbers that are known, and only then plans for the rest: a full hat throws about 5 new grass tiles. Until level 348 it saw
only the numbers next to hats as goals and the hats as walls. In `sim2.py`: hats 25 to 38% won before, 50 to 68% now; hats with rings 7 of 40
before, 23 of 40 now (17 of 40 with 1 s instead of 0.3 s, so more time does not help there). With many lotus flowers (350) there is often no sure way
to fill the hats; then `Solver.ask()` asks again with the old view (`hats_first()`): 10 of 40, against 5 of 40 without that. Level 350 was lost 8
times and won at the first try with all this. `python nm_lab/hattest.py 7000 15` plays such levels through `solve()` and `after()`.

Lost tries on 330 to 349 (44 on 20 levels, 31 of them on 346) had two main causes: slimes with starfish (336, 341, 346) and green hats
(330, 340, 348 and 349). 334 was lost on lotus and ice; counting a lotus as two goals made that worse in simulation, so it was not done.
More weight on slimes changed nothing (60 boards).

### Blue slime (from level 401)

- A pale blue block, stars above it, its number shining through. It hops like the pink one (after 5 matches is assumed, not confirmed) and is taken by matching its number.
  When it lands, the numbers beside it or diagonal to it (both kinds were seen) freeze: one layer of ice. That ice **stays when the slime goes**
  and breaks from a match next to it. It is no goal (`planner.COLD`).
- Until 05:57 on 2027-01-01 the bot did not know it: 401 was lost three times and 405 at least three times, both were won by luck. `frosty()` reads it now (every standing
  one in the pictures of 401 and 405), `slime_goal()` counts it in the target box. Not yet seen in a real level with the new code.
- On a board without scrolling, `play()` now thinks 1 s for slimes and counts the matches until the hop.
- A solver that also models the new ice needed 29 matches instead of 31 in `nm_lab/coldsim.py` and won no more levels: not installed.
- `python nm_lab/playtest.py <picture> 11` shows what `play()` would tap first on a picture.

### Levels 540 to 545 (2027-01-01)

- **Endless loop on 543**: the two halves of the board had been joined at row 12 instead of 15, so the bot tapped matches that were not there.
  The refusals were not noticed, as `fresh()` compared with a view that was not showing. Live since 12:21: a first join at rows 10 to 12 is
  measured again, a refusal with such a join too, and the same match on the same board for the third time in a try counts as refused (`HUGE: the
  same board and match`). That last one has not been seen in action.
- **540 and 545**: 46 to 52 grass, 4 to 8 blue slimes, 3 or 4 green hats, much ice. Blue slimes on grass and ice over grass were not read. Live since
  12:31: `frozen()` compares such tiles with `numice.npz` (made by `nm_lab/icefit.py`, then `icegrass.py`). Ice over grass is 5 less than
  plain ice (-16 to -20, -26 to -30). **`nummatch.py`, `planner.py`, `nmsolve.c` and `numice.npz` belong together**, and `nmsolve` must be rebuilt.
  On 26 pictures of 545 unread tiles went from 111 to 50, mostly explosions and hopping slimes.
- In simulation that won no more levels (`nm_lab/sim540.py`: 22 of 36, 23 before). First sign only: 1.5 s thinking won 16 of 18, 0.5 s 10 to 12.
- **Slow looks on a board that got shorter** (545 took 720 and 642 s): the slow scan went on over the level's whole scroll range of 17 rows with 11
  to 15 rows left. `brief()` now looks at the top only, and half a scroll further down if needed, once 16 rows or fewer are left. In simulation
  about half the time at 11 to 16 rows. Installed at 15:34 on 2027-01-01; seen on 549: 2 views with 15 rows left.
- **Ice is no goal**: the C solver counted every ice tile as one, but no target box asks for ice (about 30 to 60 boxes of levels 248 to 545 looked at, in two partly equal samples). Since
  15:56 only ice with grass or a wanted number below, ice that touches a yellow hat and ice that cannot be read count. A wanted number below ice is
  5 less, like grass. Made-up levels like 540: 75 of 96 won instead of 62. Four levels (546 to 549) were won with it, no sign of trouble. "0 goals" or a very low number in
  the log while the target box still wants something would be the sign that it is wrong.
- **Thinking time**: stays at 1 s (`PONDER`). In 60 made-up levels 1 s won 45 and 2 s won 49, which is within chance. Idea, not built: 2 s from the
  second try on.

### Blue hats (from level 651)

A blue hat with a snowflake and a counter ("7/8"), also in the target box. It fills as numbers in the 8 cells around it go; a full one flies off, the
target drops by 1 and ice lands on three tiles elsewhere, rings included (three each time is assumed). Until 23:18 on 2027-01-01 the bot took it for a
slime that hides its number: "0 goals" while the target still wanted hats, first tries lost on 658, 662, 663 and twice on 667.

- Code: `MAGIC - n` (-110 - n) wants n more; the solver fills them first and the bot looks again after each full one. `nummatch.py` and `planner.py` belong together.
- `nm_lab/simblue.py`, 96 made-up levels: fill first 92 won, last 84, as any goal 88, before 40.
- The count in the target box is not read: every hat on the board is a goal.
- Rings with ice on them count as ice now.

### Levels 646 and 672 (2027-01-02)

- **646**: `finish()` went round for over 2 minutes. The game refused a match of two 9s on lily pads and one stayed selected, which `selected()` did not see
  on a pad. Now it does; a match refused twice is blocked for the try (`locks`), and the same board with the same match for the third time too
  (`again()`, log: `the same board and match for the N. time`). Test: `nm_lab/lock646.py`.
- **672**: lost although 11 matches would have won it. They had not gone, probably one lost tap (not proven); `play()` then tapped its own matches and
  asked for a new scan only after 8. Now it scans again at once. In drawn variants 16 of 16 won, 8 before.
- Hammers: still 2 a try at most. In 40 stuck endgames one was enough in 17, two in 3, three in 1.
- Live since 00:21 (level 697). 697 to 699 were won with it; the guards themselves have not been seen at work on the phone.

### Level 550 (2027-01-01)

58 grass, 7 blue slimes, 5 green hats, much ice, 25 rows. Lost three times, won on the 4th try with a hammer (19:46). In simulation such levels are
won in 27 to 48% of the tries, and nothing tried so far is clearly better.

- **False "stuck board"**: the whole-board scan ends after 60 looks, and `brief()` had left the board half a scroll down, where it looked like a low
  board without a match. Now `play()` goes back to the top and scans on while goals go. A second loop (empty look below, scroll up, again) is ended too.
  `python nm_lab/play_test.py nummatch.py <rows> <left> <turns> <count>`: 5 of 11 drawn boards stalled before, 0 of 12 now.
- Green hat counters were hardly ever read (4 of 302), now 269 of 302. A slime in the target box was sometimes taken for a wanted number (341, 346,
  401, 520, 525); `crowned()` asks for the crown now. That is probably why the goal count jumped by 9 to 13 for a look or two.
- No clear gain: 2 s of thinking (43 of 96 won, 36 with 1 s), hitting slimes last (16 of 48, 13 without).
- Live since 20:05 (level 567).
- **Open**: joins fail late in a try ("view 1 not found", 14 to 19 s each). Pictures of it (`new/lost*`) are only saved while `new/` holds fewer than 300
  files, so old ones were moved to `new/old` at about 20:41.

### Levels 395 and 398

- **A selected number on grass** was read as unknown by `play()`, which used plain `read()` while there were pairs. Now it uses `clear_read()` when a cell is unknown, and
  `tap()` reckons with a selected number there too.
- **"measured: bottom view starts at row 4 (0 + 4)" is no error**: a board that scrolls 17 rows or more shows a gap after one half scroll. How far it scrolls stays the
  same when rows go, so 22 rows can need 4 views. The slow scan now notes how far the board scrolls, and the next look uses `three()` or the two quick views.
  `nm_lab/tall_cut.py 30`: about 115 s, all won; before 187 to 337 s, not won. In the slow scan with 22 rows: 37 s instead of 60 s.
- "stuck board" also came after 400 s on a level, even while it went on well. The time counts from the last goal now.
- **"0 goals" while the level is not won** (398): a crowned 2 was still wanted and no plain 2 was left, only a ring showed one. `crowns()` makes such a ring the goal, or
  matches rings until one shows it (`RING:` in the log). Not confirmed yet that a number in a ring counts for the target.

### Slimes and starfish

- The four starfish sit either diagonal to the slime or above, below and beside it, about half and half. The second kind can hardly ever be hit
  at once (3 of 22 pictures, against 9 of 25). They go when the slime goes. The solver knows both now (`starfish()`, `stars` in `nmsolve.c`).
- **Thinking time matters most**: `PONDER` = 1 s for boards with slimes. In `nm_lab/sim2.py star` (8 slimes, like level 346) 0.15 s won
  12 of 120, 1 s with the old solver 15 of 40, with the starfish 22 of 40. Level 346 was lost 31 times, and won at the fifth
  try with all of it.
- The slime count in the target box read a 3 as an 8. Fixed.
- Swipes that begin on a number select it, and the next match is then refused. They now begin on blanks, stones or ice.
- Refused matches on 336 and 346 shared one cell each time (such as (4,5) on 346) with nothing in the way: that cell seems locked in the game.
  A restart mends it.

### Ice

The number shines through the ice, and comes out as it looks. Clear ice (teal edge) has one layer, frosted ice (white edge) two.
Each of the two numbers of a match next to it takes one layer away, so a match can take both. In the code ice is `-10 * layers - color`;
`-3` is ice that could not be read. Checked with 11 recorded pairs of scans. In simulation it takes
4.5 looks a level instead of 23. Asking the solver for 12 matches a look instead of 6 did not help (154 simulated boards).

### Refused matches

- A tap that got lost, or a swipe that began on a number, leaves that number selected (a lighter tile). `selected()` sees it and
  `cleared()` taps only what is missing. Swipes now begin on an empty cell if they can.
- The picture can differ from what the game has in memory: two 7s stayed on the board of level 230 and were refused for minutes, and
  after a restart of the game the level was won. `resync()` restarts the game after two refused matches, twice a try at most (`RESYNC`).
- A wrong join looks the same. `joined at 6 instead of 11` in the log means a wrong height was remembered; it is forgotten after each lost try now.
- "HUGE: row N does not show" came from old pictures: taken before a scroll had begun, or from a video that had frozen. `go()` now finds out
  from the numbers which rows show, and scrolls again from there. The cases are saved as `new/lost<level>_*`.
- `LOCKED?` is often a late picture too: 6 of 9 on level 250 were followed by a screenshot that differed from the video.
- A number that is still selected looks paler, and a pale 8 was read as a 5. It is read right now. The game's own hint (yellow frames, hopping
  numbers) came after some idle seconds and was taken for a changed board.
- `DESYNC=1 python nm_lab/finish_test.py slime 8` simulates a game that refuses matches.

### Holes

A cell where a hat stood is blank **without a faint old number**. Matches go across it like across any blank. From level 250 to 328 the bot
took such cells for blocked (`HOLE`, -8), because on level 250 the game refused a match across one and its hand icon (how many matches there
are, up to 5) counted 2 where the bot saw 3; the level was won right after a restart. Against it: on level 328 the hand icon counted 1, no
restart had been made, and the only match there was went across a hole. On 318 and 323 such matches were counted and went after a restart. So 250
was probably out of step with its picture, which a restart mends. The rule is off (`HOLES = [False]`), its code is still there.
The hand icon is a good check of what the bot reads: compare it with `pairs()`.

### Tall boards

12 rows show at once. How `finish()` handles a board depends on its height, which it finds by itself:

- Up to 24 rows: the top and bottom views overlap and are joined by comparing the pictures.
- 25 or 26 rows: they do not overlap. The rows that are cut off at the edges are read from the bit that shows (`strip()`, 319 of 324 right,
  5 unknown, none wrong) and tapped there. `measure()` scrolls halfway once to tell the height.
- Both now go through the whole-board scan `finish_huge()`, which follows the solver's way without looking at everything again. For 25 and 26
  rows that won 15 of 16 simulated boards against 3 of 10 before.
- 27 rows or more: `three()` scans with a quick swipe, half a scroll and a quick swipe. About 25% faster in simulation than the old scan
  (`survey()`), which is still used when the height is not known. The solver takes up to 30 rows.
- With slimes, boards of up to 26 rows use `finish()`: it looks only at the half that shows and works out the other half. Taller ones use the whole-board
  scan, which counts the matches since the slime last moved (a third fewer scrolls in simulation; before, it looked again after every 2).
- `place()` joins nearly empty views by how far they were scrolled, and checks that the rows both show agree.
- One failed `measure()` put level 259 into the slow scan, where it was stuck for over two minutes. Now it measures again, and leaves the slow scan
  if that cannot join either.
- Restarting the game brings back the same board, so a restart alone does not free a stuck one.
- Hold the finger still for 0.6 s at the end of a drag. With 0.2 s the board drifts on for 1.7 s.
- `python nm_lab/tall_test.py 28 3` plays rendered boards of 28 rows through the real reading, scrolling and joining, with a video that
  freezes at every 9th look. `HUGE=1 python nm_lab/finish_test.py slime 8` plays slime levels in the whole-board scan.
- **Keep adb off the PATH for tests.** On 2026-12-31 two tests asked the real phone for its state while it was hanging.

### Rules of the game

- Match equal numbers or numbers adding to 10, with only blanks between: straight, diagonal or in reading order. Empty rows go away.
- Grass and crowned digits: match the number. Balloon, stone, ice: make a match next to it. Metal box: 3 matches, one per lamp.
- Slime: match its number; it moves after 5 matches. Boulders stay for ever.
- **Green hat** ("5/7"): fills like a magic hat, then throws new grass on the board. The bot fills these first.
- **Magic hat** ("6/8"): fills as the cells around it are cleared. **Ring**: never used up, each match gives it a new number.
- Lily pads count like grass. **Lotus flower** on a pad: a match next to it opens it, there is a number on a pad below.
- **Pink slime** (from level 201): sits dizzy, with stars around its head, between two **starfish**. A starfish covers a cell, which
  may be blank or not. Matches go through it if the cell is blank; the bot tries that only when no other match is left on the
  whole board, and never through one with ice or grass showing around it. Before 2027-01-01 it tried them as soon as the view that
  showed had no match, was refused, and restarted the game for it (level 296, twice).
- **Snow-capped ice** has three layers: snow, frost, clear. The number under the snow is read by its color (`SNOW`, from 64 tiles).
  The slime can sit on grass; its number was not read then (level 250), it is now.
- A lost level starts again from the same board. Boards of up to 27 rows were seen.

### Level 296 (2027-01-01)

Lost 8 times before it was won at 00:15. No new tile: a hard board (20 rows, 6 pink slimes, much snow-capped ice), made worse by errors:

- The number under a snow cap was not read, so the solver did not know it.
- Hammers were never considered in `finish()`, the mode for slimes. Now it hands over to `finish_huge()` when one slime and 5 goals
  or fewer are left and no way to win is seen. A hammer is never aimed at a slime (what it does to one is not known).
- After a paid revival no hammer was allowed for 8 s (`OFFER`), and the bot played its last matches in that time. The board had a way
  to win: 180 coins lost. Now it waits, and it uses the solver on a low board when only one slime is left.
- `nummatch.json` said 150 coins where the game showed 410, so two tries that ended 2 goals short were not revived.
  To correct the coins, write the number into `coins.txt` next to `nummatch.py`: the bot takes it over at its next start.

Boards with many lotus flowers or much ice are slow (294: 186 s, 298: 231 s): a match that uncovers a number ends the planning, so there is
often one match per look of 3.5 s. Planning on past it won 46 to 49 of 60 simulated levels instead of 54, with no fewer looks: not done.

### Level 323 and offers read as a board (2027-01-01)

- **After a restart of the game the bot took the "First purchase offer" page for a board and tapped inside it** (levels 313 and 323, on
  the rabbit; the price button was not hit, nothing was bought). Now nothing is a board without the bright pause button at the top left
  (`in_level()`): true for every kept picture of a level, false for all kept offers and popups.
- Level 323 was lost 4 times and won at 01:07. No new tile: rings that give any number, so luck decides at the end. No hammer was right: none
  would have reached the 0.7 that is asked with few left. The rule stays: the three used on 310, 313 and 315 all won their level.
- The hidden restarts on 313, 318 and 323 came from the hole rule (`HOLE:` in the log), and **that rule was wrong**: on level 328, without any
  restart, the hand icon counted one match and the only one there was went across a hole; the bot did not see it and got stuck. Holes are
  plain blanks (`HOLES` is off). On level 250 the game was probably out of step. Restarts set the clock back, so the seconds in `LEVEL`
  and `FAILED` lines are too low then.
- "1 goals" beside a target of 20 is no misreading: with a green hat only the numbers next to it count, because it is filled first.
- Hammers and coins drifted because a 3 and a 5 on the badge look alike (then the smaller one is taken now) and coins were never read.
  Now `look()` reads both and takes a number over after three equal readings.
- `play()` also thinks about a hammer when the only way to win needs luck with rings (level 318: a hammer would have won it by the
  simulation). With fewer than 5 hammers it asks for a gain of 0.7, so it will be rare.

### Learned while playing

- Level 242 hung for 4 minutes: `regroup()` tried every order of a plan of 17 matches. It stops after 400 steps now. If nothing is
  tapped for 2 minutes, the log gets a line `Error: nothing tapped` with the place in the code.
- Two fails on one level usually meant a reading error, not bad luck. Compare `new/fail<level>_*.jpg` with what
  `python nummatch.py look <picture>` reads. Fixed so far: numbers shining through slimes, slimes in the target box, tapped rings.
- A scroll sometimes does not register. How far a board scrolls stays the same for the whole level, so `joined()`
  remembers it and refuses other results. The scroll range stays even when the board gets shorter (`empty view` in the log).
- `finish()` plays tall boards with both halves known. `python nm_lab/finish_test.py slime 16` tests it without a phone.
- While a green hat is not full, the bot aims only at the numbers next to it. With none there it counted 0 goals and stood still (levels 248, 250).
  Now it goes for the other goals then, and if there are none at all it clears whatever goes (`aim()`), as that brings new numbers next to the hat.
- Before a restart for a stuck board, the bot tries tiles it cannot read with each number they could go with (`guess()`).
- Lost tries on 238: the bot trusted a lucky way with two rings instead of using a hammer. On 244 (26 rows): probably the weaker handling of
  that height then; the pictures were deleted, so this is not sure.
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
