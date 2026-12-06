#!/usr/bin/env bash
# Win+D style toggle: hide all windows on the current workspace, press again to restore.
ws=$(hyprctl activeworkspace -j | jq -r '.id')
state="${XDG_RUNTIME_DIR:-/tmp}/hypr-showdesktop-$ws"
if [ -s "$state" ]; then
  while read -r addr; do
    hyprctl dispatch movetoworkspacesilent "$ws,address:$addr" >/dev/null
  done < "$state"
  rm -f "$state"
else
  hyprctl clients -j | jq -r --argjson ws "$ws" '.[] | select(.workspace.id == $ws) | .address' > "$state"
  while read -r addr; do
    hyprctl dispatch movetoworkspacesilent "special:desktop,address:$addr" >/dev/null
  done < "$state"
  [ -s "$state" ] || rm -f "$state"
fi
