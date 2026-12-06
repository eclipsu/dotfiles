#!/usr/bin/env bash
# lock screen: gtklock (real password box) if installed, else plain white swaylock
WALL="$HOME/Pictures/wallpapers/wallhaven-kwkkg7.jpg"
pgrep -x gtklock >/dev/null || pgrep -x swaylock >/dev/null && exit 0
if command -v gtklock >/dev/null; then
  exec gtklock -d
fi
exec swaylock -f -i "$WALL" -s fill --indicator-idle-visible \
  --font "GeistMono Nerd Font" --font-size 20 --indicator-radius 110 --indicator-thickness 6 \
  --inside-color 00000088 --ring-color ffffffaa --key-hl-color ffffffff --bs-hl-color 888888ff \
  --line-color 00000000 --separator-color 00000000 --text-color ffffffff \
  --inside-ver-color 00000088 --ring-ver-color ffffffff --text-ver-color ffffffff \
  --inside-wrong-color 00000088 --ring-wrong-color ff8080ff --text-wrong-color ff8080ff \
  --inside-clear-color 00000088 --ring-clear-color ffffffaa --text-clear-color ffffffff
