#!/bin/bash
# Guarded helper for 2248. do "t x y [wait]" | "s x1 y1 x2 y2 [ms]"; back | shot
# The game activity must be in front before every tap/swipe, checked on the phone itself.
WIN_ADB=${WIN_ADB:-/mnt/c/src/android-sdk/platform-tools/adb.exe}
DIR=$(dirname "$(readlink -f "$0")")
GAME=com.oakgames.linked2248.numberpuzzle
MAIN=$GAME/com.unity3d.player.UnityPlayerActivity
a(){ if [ -f "$WIN_ADB" ]; then timeout 90 /init "$WIN_ADB" adb.exe "$@"; else timeout 90 adb "$@"; fi; }
front(){ a shell dumpsys activity activities | grep mResumedActivity | tr -d '\r' | sed 's/.*u0 //; s/ t[0-9]*}.*//'; }
shot(){ local f; f=$(front); echo "front: $f"
  case "$f" in $GAME/*) ;; *) echo "not the game, no screenshot"; return 1;; esac
  a exec-out screencap -p > "$DIR/s_full.png"
  (cd / && python3 -c "from PIL import Image; import sys; d=sys.argv[1]; Image.open(d+'/s_full.png').convert('RGB').resize((540,1140)).save(d+'/s.png')" "$DIR")
  rm -f "$DIR/s_full.png"; }
case "$1" in
  do) shift
    s="ok(){ dumpsys activity activities | grep mResumedActivity | grep -q $MAIN || { echo STOPPED_game_not_in_front; exit 1; }; }"
    for m in "$@"; do set -- $m
      case $1 in
        t) s+="; ok; input tap $2 $3; sleep ${4:-1}" ;;
        s) s+="; ok; input swipe $2 $3 $4 $5 ${6:-800}; sleep 1.2" ;;
      esac
    done
    a shell "$s"; shot ;;
  back) f=$(front); case "$f" in $MAIN) echo "game main screen, no Back";; $GAME/*) a shell input keyevent 4; sleep 3 ;; esac; shot ;;
  shot) shot ;;
esac
