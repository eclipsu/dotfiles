#!/usr/bin/env bash
# SUPER+/ — searchable cheat sheet of the keybinds
cat <<'K' | fuzzel --dmenu --prompt '  ' --width 50 --lines 18 >/dev/null
SUPER + Enter          terminal (kitty)
SUPER + D              app launcher
SUPER + Q              close window
SUPER + F / M          fullscreen / maximise
SUPER + V              toggle floating
SUPER + T              toggle split direction
SUPER + arrows / hjkl  move focus
SUPER + SHIFT + arrows move window
SUPER + CTRL + arrows  resize window
SUPER + 1..0           switch workspace
SUPER + SHIFT + 1..0   send window to workspace
SUPER + S              scratchpad
SUPER + C              clipboard history
SUPER + SHIFT + C      now playing + visualizer
SUPER + SHIFT + A      switch audio output (speaker / monitor)
SUPER + E / B          files / browser
SUPER + SHIFT + S      screenshot region → clipboard
Print / SHIFT+Print    screenshot region / screen (saved)
SUPER + Escape         lock
SUPER + SHIFT + E      power menu
SUPER + SHIFT + R      reload config
K
