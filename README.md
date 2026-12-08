Hello! 

These are my configs, Thanks for checking out :3 

## Wi-Fi (RTL8821CE / rtw88) staying connected across sleep & reboot

System files live in `system/` (install with sudo):

```sh
sudo cp system/modprobe.d/rtw88-fix.conf /etc/modprobe.d/          # disable ASPM + deep LPS
sudo cp system/NetworkManager/conf.d/wifi-powersave-off.conf /etc/NetworkManager/conf.d/
```

Key fix: store the Wi-Fi password system-wide so NetworkManager can reconnect
before login / right after resume (no secret agent needed):

```sh
PSK=$(nmcli -s -g 802-11-wireless-security.psk c show <SSID>)
nmcli c modify <SSID> connection.permissions "" \
  802-11-wireless-security.psk-flags 0 802-11-wireless-security.psk "$PSK" \
  connection.autoconnect-retries 0
```

## Waybar Bluetooth

`bluetooth` module in the system group. Left-click: `blueman-manager`.
Right-click: toggle power. `blueman-applet` runs in the tray (next to `nm-applet`)
for a quick native connect menu, matching the Wi-Fi one. Requires `sudo apt install blueman`.
The old rofi menu is still in `waybar/scripts/bluetooth-menu.sh`.
