#!/usr/bin/env bash
choice=$(printf '󰌾  Lock\n󰍃  Logout\n󰤄  Suspend\n󰜉  Reboot\n󰐥  Shutdown' | fuzzel --dmenu --prompt '  ' --lines 5 --width 18)
case "$choice" in
  *Lock)     ~/.config/hypr/scripts/lock.sh ;;
  *Logout)   hyprctl dispatch exit ;;
  *Suspend)  systemctl suspend ;;
  *Reboot)   systemctl reboot ;;
  *Shutdown) systemctl poweroff ;;
esac
