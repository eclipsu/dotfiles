#!/usr/bin/env bash
# toggle maximize (bar stays visible) with no gaps/border/rounding on that workspace
read -r ws fs < <(hyprctl activewindow -j | jq -r '"\(.workspace.id) \(.fullscreen)"')
[ -z "$ws" ] || [ "$ws" = "null" ] && exit 0   # no focused window
if [ "$fs" != "0" ] && [ "$fs" != "false" ]; then
  hyprctl dispatch fullscreen 1 >/dev/null
  hyprctl keyword workspace "$ws, gapsout:12, gapsin:5, border:true, rounding:true" >/dev/null
else
  hyprctl keyword workspace "$ws, gapsout:0, gapsin:0, border:false, rounding:false" >/dev/null
  hyprctl dispatch fullscreen 1 >/dev/null
fi
