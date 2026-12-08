#!/usr/bin/env bash
# Rofi Bluetooth menu: toggle power, scan, connect/disconnect devices.
# Requires: bluetoothctl, rofi

menu() { rofi -dmenu -i -p "󰂯 Bluetooth" "$@"; }

powered() { bluetoothctl show | grep -q "Powered: yes"; }

device_line() {
  local mac=$1 name=$2
  if bluetoothctl info "$mac" | grep -q "Connected: yes"; then
    echo "󰂱  $name  [connected]|$mac"
  else
    echo "󰂯  $name|$mac"
  fi
}

main() {
  if ! powered; then
    choice=$(printf "󰂯  Power on\n" | menu) || exit 0
    [[ $choice == *"Power on"* ]] && rfkill unblock bluetooth && bluetoothctl power on >/dev/null
    exit 0
  fi

  local entries=() macs=()
  while read -r _ mac name; do
    [[ -z $mac ]] && continue
    line=$(device_line "$mac" "$name")
    entries+=("${line%|*}")
    macs+=("${line##*|}")
  done < <(bluetoothctl devices)

  choice=$(
    { printf '%s\n' "${entries[@]}"
      printf '󰑐  Scan for devices (10s)\n󰂲  Power off\n'
    } | menu -format i
  ) || exit 0

  local n=${#entries[@]}
  if (( choice < n )); then
    mac=${macs[$choice]}
    if bluetoothctl info "$mac" | grep -q "Connected: yes"; then
      bluetoothctl disconnect "$mac" >/dev/null
    else
      bluetoothctl trust "$mac" >/dev/null
      bluetoothctl connect "$mac" >/dev/null || notify-send "Bluetooth" "Failed to connect" 2>/dev/null
    fi
  elif (( choice == n )); then
    notify-send "Bluetooth" "Scanning for 10s…" 2>/dev/null
    bluetoothctl --timeout 10 scan on >/dev/null
    exec "$0"
  else
    bluetoothctl power off >/dev/null
  fi
}

main
