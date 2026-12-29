#!/bin/bash
# do "t x y [wait]" | "c RC [wait]" (tap cell) | "d RC RC" (drag cell to cell); rows 1-9, cols 1-7.
# The game must be in front before every tap/drag, checked on the phone itself.
WIN_ADB=${WIN_ADB:-/mnt/c/src/android-sdk/platform-tools/adb.exe}
DIR=$(dirname "$(readlink -f "$0")")
GAME=com.potatoplay.mergerestaurant
a(){ if [ -f "$WIN_ADB" ]; then timeout 90 /init "$WIN_ADB" adb.exe "$@"; else timeout 90 adb "$@"; fi; }
front(){ a shell dumpsys activity activities | grep mResumedActivity | tr -d '\r' | sed 's/.*u0 //; s/ t[0-9]*}.*//'; }
X=(0 156 284 412 540 668 796 924)
Y=(0 783 911 1039 1167 1295 1423 1551 1679 1807)
px(){ echo "${X[${1:1:1}]} ${Y[${1:0:1}]}"; }
shot(){ local f; f=$(front); echo "front: $f"
  case "$f" in $GAME/*) ;; *) echo "not the game, no screenshot"; return 1;; esac
  a exec-out screencap -p > "$DIR/s_full.png"
  (cd / && python3 -c "from PIL import Image; import sys; d=sys.argv[1]; Image.open(d+'/s_full.png').convert('RGB').resize((540,1140)).save(d+'/s.png')" "$DIR")
  rm -f "$DIR/s_full.png"; }
case "$1" in
  do) shift
    s="ok(){ dumpsys activity activities | grep mResumedActivity | grep -q $GAME/com.potatoplay.unitysdk.MainActivity || { echo STOPPED_game_not_in_front; exit 1; }; }"
    for m in "$@"; do set -- $m
      case $1 in
        t) s+="; ok; input tap $2 $3; sleep ${4:-0.7}" ;;
        c) s+="; ok; input tap $(px $2); sleep ${3:-0.7}" ;;
        s) s+="; ok; input swipe $2 $3 $4 $5 800; sleep 0.8" ;;
        b) s+="; ok; input keyevent 4; sleep 2" ;;
        d) s+="; ok; input swipe $(px $2) $(px $3) 350; sleep 0.4" ;;
      esac
    done
    a shell "$s"; shot ;;
  adback) case "$(front)" in *com.google.android.gms.ads.AdActivity*|*com.applovin.adview.AppLovinFullscreenActivity*|*fullscreen.FullscreenWebviewActivity*) a shell input keyevent 4; sleep 3 ;; esac; shot ;;
  launch) a shell monkey -p $GAME -c android.intent.category.LAUNCHER 1 >/dev/null; sleep 15; shot ;;
  shot) shot ;;
esac
