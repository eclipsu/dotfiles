#!/usr/bin/env bash
# prints "<icon> artist - title" while Spotify is open; prints nothing (module hides) otherwise
playerctl -p spotify metadata --follow --format '{{status}}|{{artist}} - {{title}}' 2>/dev/null |
while IFS='|' read -r status text; do
  case "$status" in
    Playing) icon="󰓇" ;;
    Paused)  icon="󰏤" ;;
    *)       echo ""; continue ;;
  esac
  [ ${#text} -gt 40 ] && text="${text:0:39}…"
  echo "$icon  $text"
done
