#!/usr/bin/env bash
# SUPER+B: un-hide anything left in the show-desktop stash, then focus/launch the browser
cur=$(hyprctl activeworkspace -j | jq -r '.id')
for addr in $(hyprctl clients -j | jq -r '.[] | select(.workspace.name == "special:desktop") | .address'); do
  hyprctl dispatch movetoworkspacesilent "$cur,address:$addr" >/dev/null
done
rm -f "${XDG_RUNTIME_DIR:-/tmp}"/hypr-showdesktop-*
exec google-chrome
