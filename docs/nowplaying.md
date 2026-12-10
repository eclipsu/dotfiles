# 🎵 Now Playing card: tutorial

A floating, square **"now playing" card** for Hyprland that shows the song, artist,
album art, progress, playback controls and a live **cava** audio visualizer tinted
to match the album cover.

**<kbd>Super</kbd> + <kbd>Shift</kbd> + <kbd>C</kbd>** opens it. Press it again to close it.

```
┌──────────────────────────────────────┐
│ ┌────────┐   NOW PLAYING · Spotify   │  ← blurred album art behind everything
│ │  album │   Song Title              │
│ │  cover │   Artist                  │
│ └────────┘   󰀥 Album                 │
│                                      │
│ ━━━━━━━━━━━━━━━━━━○───────────────   │  ← click anywhere to seek
│ 1:23                          4:12   │
│                                      │
│          󰒮      ( 󰏤 )      󰒭          │  ← prev · play/pause · next
│                                      │
│ ▂▃▅▇█▇▅▃▂▁▂▄▆▇▆▄▂▁▂▃▅▇▅▃▂▁▂▃▅▆▅▃▂▁▂▃  │  ← cava, colour picked from the cover
└──────────────────────────────────────┘
```

---

## 1. Install the dependencies

```sh
sudo apt install playerctl cava python3-gi python3-gi-cairo gir1.2-gtk-3.0
```

| Package | Why |
| --- | --- |
| `playerctl` | Reads song info from Spotify (or any MPRIS player) and sends play/pause/next |
| `cava` | Audio visualizer; runs hidden in raw mode and streams bar heights to the card |
| `python3-gi`, `python3-gi-cairo`, `gir1.2-gtk-3.0` | GTK3 + cairo for drawing the window |

You also want a **Nerd Font** for the icons. These dotfiles use *GeistMono Nerd Font*.

## 2. Copy the script

```sh
mkdir -p ~/.config/hypr/scripts
cp hypr/scripts/nowplaying.py ~/.config/hypr/scripts/
chmod +x ~/.config/hypr/scripts/nowplaying.py
```

Try it straight away:

```sh
~/.config/hypr/scripts/nowplaying.py
```

## 3. Add the keybind and window rules

In `~/.config/hypr/hyprland.conf`:

```ini
# open / close the card
bind = $mod SHIFT, C, exec, ~/.config/hypr/scripts/nowplaying.py

# floating 500×500 square, centred, visible on every workspace
windowrule = float on,     match:class ^(nowplaying)$
windowrule = size 500 500, match:class ^(nowplaying)$
windowrule = center on,    match:class ^(nowplaying)$
windowrule = pin on,       match:class ^(nowplaying)$
```

Reload with `hyprctl reload` (or <kbd>Super</kbd> + <kbd>Shift</kbd> + <kbd>R</kbd>).

## 4. Use it

| Input | Action |
| --- | --- |
| <kbd>Super</kbd> + <kbd>Shift</kbd> + <kbd>C</kbd> | Open / close |
| Click **play** button / <kbd>Space</kbd> | Play / pause |
| Click **󰒮 󰒭** / <kbd>←</kbd> <kbd>→</kbd> | Previous / next track |
| Click the **progress bar** | Seek to that point |
| <kbd>Esc</kbd> / <kbd>q</kbd> | Close |

With nothing playing, the card shows a placeholder: *"Nothing playing: start something on Spotify"*.

---

## 🛠 Customize

Every setting is a constant at the top of `nowplaying.py`:

| Constant | Default | What it does |
| --- | --- | --- |
| `W`, `H` | `500` | Window size (keep it in sync with the `size` window rule) |
| `ART` | `168` | Album cover size in px |
| `BARS` | `40` | Number of visualizer bars |
| `FONT` | `GeistMono Nerd Font Propo` | Font used for text and icons |

**Prefer a different player?** Change `spotify,%any` in the script to e.g.
`firefox,%any` or `mpv,%any`. `playerctl -l` lists the names of running players.

## 🔍 How it works

1. **Toggle:** on launch it checks `$XDG_RUNTIME_DIR/nowplaying.pid`. If a card is already
   open, it closes that one and exits. That's why the same key opens *and* closes it.
2. **Metadata:** once a second it runs `playerctl metadata --format …` and reads
   title, artist, album, art URL, length and position. Between polls the progress
   bar keeps moving on its own, so it stays smooth.
3. **Album art:** it downloads the art once to `~/.cache/nowplaying/`. The *blurred background*
   is the cover shrunk to 14×14 px and scaled back up by cairo. The **accent colour** is the
   most vivid pixel of the cover, brightened so it reads on a dark background.
4. **Visualizer:** it starts a private `cava` with `method = raw` and 8-bit binary output
   to stdout. Every frame is 40 bytes, one per bar, drawn as rounded gradient bars
   with falling peak caps at ~60 fps. That cava process is killed when the card closes.

## ❓ Troubleshooting

| Symptom | Fix |
| --- | --- |
| *"Nothing playing"* while music plays | Run `playerctl -l`. If your player isn't listed, it doesn't expose MPRIS. |
| Bars stay flat | Run `cava` in a terminal. If that's flat too, cava isn't hearing PipeWire/Pulse; check `~/.config/cava/config` → `method = pipewire`. |
| Icons show as boxes | Install a Nerd Font and set `FONT` to its exact name (`fc-list : family \| grep Nerd`). |
| Window isn't floating / wrong size | The window rules must match `class ^(nowplaying)$`; check with `hyprctl clients`. |
| Key does nothing | Run the script from a terminal to see the error. |
