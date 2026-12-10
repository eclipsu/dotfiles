#!/usr/bin/env bash
# spotify_player as the UI, the official Spotify client as the (hidden) speaker.
#
# Spotify no longer hands audio keys to librespot for newer accounts
# (librespot-org/librespot#1649), so spotify_player can't play audio itself.
# Instead: run the official client tucked away on special:spotify and let
# spotify_player drive it over Spotify Connect.
#
# Super+Shift+M  → this script        Super+Ctrl+M → peek at the official app

set -u

hide_spotify() {
    hyprctl dispatch movetoworkspacesilent "special:spotify,class:^(Spotify|spotify)$" >/dev/null 2>&1
}

has_window() {
    hyprctl clients -j | jq -e 'any(.[]; .class == "Spotify" or .class == "spotify")' >/dev/null
}

# 1. Start the official client if it isn't running, then hide its window.
if ! pgrep -x spotify >/dev/null; then
    setsid -f spotify >/dev/null 2>&1
    for _ in $(seq 1 80); do          # ≤ 20 s for the window to map
        has_window && break
        sleep 0.25
    done
fi
hide_spotify

# 2. Wait until it shows up as a Connect device (anything but spotify_player's own).
printf '\e[38;2;136;192;208m  waiting for Spotify…\e[0m\n'
for _ in $(seq 1 20); do
    if spotify_player get key devices 2>/dev/null \
        | jq -e 'any(.[]; .name != "spotify-player")' >/dev/null 2>&1; then
        break
    fi
    sleep 1
done
hide_spotify                          # in case the window remapped while logging in

# 3. The TUI. With enable_streaming = "Never" it connects to the first available
#    device; press D to pick a different one.
exec spotify_player
