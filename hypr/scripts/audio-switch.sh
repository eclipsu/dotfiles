#!/usr/bin/env bash
# Cycle the default audio output to the next sink and move playing streams to it.
mapfile -t ids < <(pw-dump | python3 -c '
import json,sys
for o in json.load(sys.stdin):
    p=o.get("info",{}).get("props",{})
    if p.get("media.class")=="Audio/Sink": print(o["id"])')
[ ${#ids[@]} -eq 0 ] && exit 1
cur=$(wpctl inspect @DEFAULT_AUDIO_SINK@ | head -1 | grep -oP 'id \K\d+')
next=${ids[0]}
for i in "${!ids[@]}"; do
  [ "${ids[$i]}" = "$cur" ] && next=${ids[$(( (i+1) % ${#ids[@]} ))]}
done
wpctl set-default "$next"
wpctl set-mute "$next" 0
# move already-playing streams (e.g. Spotify pinned to a sink) to the new output
sink=$(wpctl inspect "$next" | grep -oP 'node.name = "\K[^"]+')
for s in $(pactl list short sink-inputs | cut -f1); do pactl move-sink-input "$s" "$sink"; done
name=$(wpctl inspect "$next" | grep -oP 'node.description = "\K[^"]+')
notify-send -t 2000 "Audio output" "$name" 2>/dev/null
