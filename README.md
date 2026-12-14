<div align="center">

# ✦ dotfiles ✦

**Hyprland · Waybar · fuzzel · mako · kitty** — a quiet, monochrome Wayland desktop
<br>
<sub>with older bspwm + polybar configs kept around for nostalgia</sub>

<br>

![Hyprland](https://img.shields.io/badge/Hyprland-wayland-58E1FF?style=flat-square&logo=wayland&logoColor=white)
![Ubuntu](https://img.shields.io/badge/Ubuntu-25.10-E95420?style=flat-square&logo=ubuntu&logoColor=white)
![Waybar](https://img.shields.io/badge/bar-Waybar-1e1e1e?style=flat-square)
![Font](https://img.shields.io/badge/font-GeistMono%20Nerd-1e1e1e?style=flat-square)

<sub>Thanks for checking these out :3</sub>

</div>

---

## 📑 Contents

- [What's inside](#-whats-inside)
- [Install](#-install)
- [Keybinds](#️-keybinds)
- [🖱️ Shake to find the cursor](#️-shake-to-find-the-cursor)
- [🎵 Now Playing card](#-now-playing-card)
- [🔋 Battery guard — warn, then sleep (never die)](#-battery-guard--warn-then-sleep-never-die)
- [📶 Wi-Fi that survives sleep & reboot (rtw88)](#-wi-fi-that-survives-sleep--reboot-rtl8821ce--rtw88)
- [🎧 Waybar Bluetooth](#-waybar-bluetooth)
- [🎶 Spotify in the terminal (spotify_player)](#-spotify-in-the-terminal-spotify_player)

---

## 📦 What's inside

```
dotfiles/
├── hypr/
│   ├── hyprland.conf          # main compositor config
│   ├── hyprpaper.conf         # wallpaper
│   └── scripts/
│       ├── battery-guard.py   # 🔋 low-battery popup → suspend
│       ├── nowplaying.py      # 🎵 Spotify card + cava visualizer
│       ├── shake-cursor.py    # 🖱️ shake the mouse to make the cursor big
│       ├── audio-switch.sh    # 🔊 SUPER+Shift+A cycle speaker / monitor
│       ├── spotify-tui.sh     # 🎶 spotify_player + hidden official client
│       ├── lock.sh            # gtklock / swaylock
│       ├── powermenu.sh       # SUPER+Shift+E
│       ├── keybinds.sh        # SUPER+/  cheat-sheet
│       └── …
├── waybar/                    # bar: workspaces · spotify · dual clocks + weather · system pill
│   └── scripts/               # bluetooth-menu.sh · spotify.sh · weather.py/.sh
├── system/                    # files that go in /etc (need sudo)
│   ├── UPower/UPower.conf
│   ├── NetworkManager/conf.d/wifi-powersave-off.conf
│   └── modprobe.d/rtw88-fix.conf
├── spotify-player/           # 🎶 terminal Spotify: app.toml + "frost" theme
├── cava/                      # visualizer (frost #88c0d0)
├── fastfetch/                 # minimal monochrome fastfetch (config.jsonc)
├── bspwm/ sxhkd/ polybar/     # legacy X11 setup
├── Wallpapers/
└── docs/                      # screenshots + tutorials
```

## 🚀 Install

```sh
git clone https://github.com/eclipsu/dotfiles ~/WorkSpace/dotfiles
cd ~/WorkSpace/dotfiles

# user configs
cp -r hypr/*   ~/.config/hypr/
cp -r waybar/* ~/.config/waybar/

# dependencies (Ubuntu)
sudo apt install hyprland hyprpaper waybar mako-notifier fuzzel swayidle \
                 grim slurp wl-clipboard cliphist python3-gi gir1.2-gtk-3.0
```

Fastfetch (works on Linux and macOS):

```sh
ln -s ~/WorkSpace/dotfiles/fastfetch ~/.config/fastfetch
```

Then apply whichever `system/` fixes you want (sections below) and log back in.

## ⌨️ Keybinds

| Keys | Action |
| --- | --- |
| <kbd>Super</kbd> + <kbd>Enter</kbd> | Terminal (kitty) |
| <kbd>Super</kbd> + <kbd>Space</kbd> | Launcher (fuzzel) |
| <kbd>Super</kbd> + <kbd>B</kbd> / <kbd>E</kbd> | Browser / file manager |
| <kbd>Super</kbd> + <kbd>Q</kbd> | Close window |
| <kbd>Super</kbd> + <kbd>F</kbd> / <kbd>M</kbd> / <kbd>V</kbd> | Fullscreen / maximize / float |
| <kbd>Super</kbd> + <kbd>C</kbd> | Clipboard history |
| <kbd>Super</kbd> + <kbd>Shift</kbd> + <kbd>C</kbd> | Now-playing card (Spotify) + cava visualizer |
| <kbd>Super</kbd> + <kbd>Shift</kbd> + <kbd>A</kbd> | Switch audio output (laptop speaker ↔ monitor) |
| <kbd>Super</kbd> + <kbd>Esc</kbd> | Lock |
| <kbd>Super</kbd> + <kbd>Shift</kbd> + <kbd>E</kbd> | Power menu |
| <kbd>Super</kbd> + <kbd>/</kbd> | Show all keybinds |
| <kbd>Print</kbd> / <kbd>Shift</kbd>+<kbd>Print</kbd> | Screenshot region / screen |
| <kbd>Super</kbd> + <kbd>H J K L</kbd> | Move focus (add <kbd>Shift</kbd> to move window) |

---

## 🖱️ Shake to find the cursor

Like macOS: shake the mouse quickly left and right and the cursor grows. It
shrinks back as soon as you stop. Hyprland has no built-in option for this, so
`hypr/scripts/shake-cursor.py` reads the cursor position over Hyprland's IPC
socket and calls `setcursor` to animate the size (24 → 96 px and back).

It starts with `exec-once` in `hyprland.conf`. To tune it, change the constants
at the top of the script: `MIN_TRAVEL` / `MIN_REVERSALS` (how hard you must
shake), `HOLD` (how long it stays big) and `STEPS` (sizes for the animation).

## 🔊 Audio output switch

<kbd>Super</kbd> + <kbd>Shift</kbd> + <kbd>A</kbd> runs `hypr/scripts/audio-switch.sh`,
which moves the default PipeWire output to the next sink (laptop speaker → HDMI
monitor → …), unmutes it and shows a notification. Playing apps follow along.

---

## 🎵 Now Playing card

**<kbd>Super</kbd> + <kbd>Shift</kbd> + <kbd>C</kbd>** toggles a floating 500×500 card with:
- album art on a blurred-cover background
- song, artist and album, plus a progress bar you can click to seek
- prev / play-pause / next buttons
- a live **cava** visualizer tinted to match the album colours

It follows Spotify first, then any MPRIS player.

```sh
sudo apt install playerctl cava python3-gi python3-gi-cairo
cp hypr/scripts/nowplaying.py ~/.config/hypr/scripts/
```

📖 **Full step-by-step tutorial:** [docs/nowplaying.md](docs/nowplaying.md)

---

## 🔋 Battery guard — warn, then sleep (never die)

<table>
<tr>
<td align="center"><img src="docs/popup-low.png" width="360"><br><sub><b>15 %</b> — heads-up</sub></td>
<td align="center"><img src="docs/popup-critical.png" width="420"><br><sub><b>8 %</b> — 60 s countdown, then suspend</sub></td>
</tr>
</table>

### The problem

The laptop would **just power off** at low battery: no warning, unsaved work gone.
The journal showed why:

```
kernel: Lockdown: systemd-logind: hibernation is restricted; see man kernel_lockdown.7
systemd-logind: The system will power off now!
```

1. UPower's critical action was `HybridSleep`. That needs hibernation, which
   **Secure Boot lockdown blocks**, so logind fell back to **power off**.
2. Hyprland has no desktop shell watching the battery, so **nothing ever warned you**.

### The fix

| Layer | What it does |
| --- | --- |
| `hypr/scripts/battery-guard.py` | Small GTK3 daemon started with `exec-once`. Shows a themed popup and suspends **before** UPower would act. |
| `system/UPower/UPower.conf` | Safety net: `CriticalPowerAction=Suspend` (+ `AllowRiskyCriticalPowerAction=true`, which UPower ≥ 1.90 needs to allow `Suspend`). |

| Battery | Behaviour |
| --- | --- |
| **≤ 15 %** | 🟡 Popup *"Battery low"*: **Got it** / **Suspend**. Closes itself after 45 s. Shown once per discharge. |
| **≤ 8 %** | 🔴 Popup *"Battery critical"*: **60 s countdown → suspend**. <kbd>Esc</kbd> / **Snooze 5 min** postpones it, <kbd>Enter</kbd> suspends now. |
| **≤ 4 %** | ⛔ Suspends immediately (90 s grace right after a resume, so you can plug in). |
| **≤ 2 %** | UPower's own fallback suspends (if the daemon is somehow dead). |
| 🔌 plugged in | Popup closes, a *"Charging"* notification appears, all warnings reset. |

Swayidle's `before-sleep` hook locks the screen, so you wake up to the lock screen.

### Install

```sh
# 1. user daemon (already wired into hyprland.conf via exec-once)
cp hypr/scripts/battery-guard.py ~/.config/hypr/scripts/
chmod +x ~/.config/hypr/scripts/battery-guard.py

# 2. system safety net
sudo cp system/UPower/UPower.conf /etc/UPower/UPower.conf
sudo systemctl restart upower
```

Preview the popups without draining your battery:

```sh
~/.config/hypr/scripts/battery-guard.py --test            # low
~/.config/hypr/scripts/battery-guard.py --test critical   # critical (won't actually suspend)
```

Tune the thresholds with env vars in the `exec-once` line:

```ini
exec-once = env BG_LOW=20 BG_CRITICAL=10 BG_EMERGENCY=5 BG_COUNTDOWN=90 ~/.config/hypr/scripts/battery-guard.py
```

> [!NOTE]
> **Why suspend and not hibernate?** With Secure Boot on, the kernel refuses to
> hibernate. Suspend keeps everything in RAM and uses very little power, so a
> few % of battery lasts hours asleep. Plug in, open the lid, and you're back
> where you left off.

---

## 📶 Wi-Fi survives sleep & reboot (RTL8821CE / rtw88)

System files live in `system/` (install with sudo):

```sh
sudo cp system/modprobe.d/rtw88-fix.conf /etc/modprobe.d/          # disable ASPM + deep LPS
sudo cp system/NetworkManager/conf.d/wifi-powersave-off.conf /etc/NetworkManager/conf.d/
```

**Key fix:** store the Wi-Fi password system-wide, so NetworkManager can reconnect
before login or right after resume (no secret agent needed):

```sh
PSK=$(nmcli -s -g 802-11-wireless-security.psk c show <SSID>)
nmcli c modify <SSID> connection.permissions "" \
  802-11-wireless-security.psk-flags 0 802-11-wireless-security.psk "$PSK" \
  connection.autoconnect-retries 0
```

---

## 🎧 Waybar Bluetooth

`bluetooth` module in the system group.

- **Left-click:** `blueman-manager`
- **Right-click:** toggle power
- `blueman-applet` runs in the tray next to `nm-applet` for a quick native connect menu (`sudo apt install blueman`)
- The old rofi menu still lives in `waybar/scripts/bluetooth-menu.sh`

---

## 🎶 Spotify in the terminal (spotify_player)

[`spotify_player`](https://github.com/aome510/spotify-player) as the UI, with a **"frost"** theme that matches cava's
`#88c0d0`: monochrome Nord greys, a frost accent, rounded borders, a thin line progress bar, Nerd Font icons,
and no background so kitty's transparency still shows through.

> **Why the official app is involved:** spotify_player's built-in player (librespot) can't play audio on
> newer accounts, Premium included. Spotify refuses its audio keys (`error audio key 0 1`), and Spotify has said
> these devices are being phased out ([librespot#1649](https://github.com/librespot-org/librespot/issues/1649)).
> So `enable_streaming = "Never"`: the **official client makes the sound**, tucked away on a special workspace,
> and spotify_player **drives it over Spotify Connect**.

| Keys | Action |
| --- | --- |
| <kbd>Super</kbd> + <kbd>Shift</kbd> + <kbd>M</kbd> | Start the hidden official client, then open spotify_player in kitty (`hypr/scripts/spotify-tui.sh`) |
| <kbd>Super</kbd> + <kbd>Ctrl</kbd> + <kbd>M</kbd> | Peek at or hide the official app (`special:spotify`) |

### 1. Install

```sh
sudo apt install libssl-dev libasound2-dev libdbus-1-dev libxcb-shape0-dev libxcb-xfixes0-dev
cargo install spotify_player --locked
sudo snap install spotify     # the official client, which plays the audio. Sign in once.
```

### 2. Make your own Spotify app (required)

spotify_player needs a Client ID from an app **you own**. Borrowed IDs fail with
`redirect_uri: Not matching configuration`, because you can't add your redirect URI to someone else's app.

1. Open <https://developer.spotify.com/dashboard> and click **Create app**
2. Fill in the name and description however you like
3. **Redirect URI:** `http://127.0.0.1:8989/login`, exactly as written: `127.0.0.1` (not `localhost`), `http`, no trailing `/`
4. Under **APIs used**, tick **Web API**, then **Save**
5. Copy the **Client ID** from *Settings*

### 3. Drop in the configs

```sh
mkdir -p ~/.config/spotify-player ~/.config/cava
cp spotify-player/*.toml ~/.config/spotify-player/
cp cava/config ~/.config/cava/config
sed -i 's/YOUR_SPOTIFY_CLIENT_ID/<your client id>/' ~/.config/spotify-player/app.toml

spotify_player authenticate   # log in with the account that owns the app
spotify_player
```

New apps start in *development mode*: only the owner, plus anyone added under **User Management**, can log in.

### Troubleshooting: it connects but there's no sound

- **Check the log first:** press <kbd>g</kbd> <kbd>o</kbd> in the app, or read `~/.cache/spotify-player/*.log`
- `audio key error 0 1` / `Unable to load key` / `Skipping to next track` means spotify_player is trying to play
  through librespot itself. Spotify blocks this, and **Premium, updates and deleting credentials don't help**.
  Keep `enable_streaming = "Never"` and launch with <kbd>Super</kbd>+<kbd>Shift</kbd>+<kbd>M</kbd>.
- Nothing plays at all? Press <kbd>D</kbd> and pick your computer's name, which is the official client.
  The `spotify-player` device only shows up if streaming is turned back on.
- Check the routing with `wpctl status`. You should see a **Spotify** stream pointing at your default sink.

---

<div align="center"><sub>made with ☕ and too many <code>.bak</code> files</sub></div>
