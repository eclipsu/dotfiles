#!/usr/bin/env python3
"""nowplaying — a square "now playing" card with a live cava visualizer.

  ┌──────────────────────────────┐
  │ ┌──────┐  Title              │   blurred album-art background
  │ │ art  │  Artist             │   cover + track info
  │ └──────┘  Album              │
  │ ━━━━━━━━━━━━━━━━○──────────  │   click to seek
  │ 1:23                  4:12   │
  │        ⏮     ⏯     ⏭        │   prev / play-pause / next
  │ ▁▃▅▇▅▃▂▁▃▅▇█▇▅▃▁▂▄▆▇▆▄▂▁▂▃▅  │   cava, tinted from the cover
  └──────────────────────────────┘

Running it again closes the open window (toggle). Keys: Space play/pause,
←/→ prev/next, Esc/q close. Needs: playerctl, cava, python3-gi (GTK3).
"""
import colorsys
import hashlib
import math
import os
import signal
import subprocess
import sys
import threading
import time
import urllib.request

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, Pango, PangoCairo  # noqa: E402

W = H = 500
PAD = 32
ART = 168
BARS = 40
FONT = "GeistMono Nerd Font Propo"
CACHE = os.path.expanduser("~/.cache/nowplaying")
PIDFILE = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "nowplaying.pid")
FMT = "\t".join(["{{status}}", "{{title}}", "{{artist}}", "{{album}}",
                 "{{mpris:artUrl}}", "{{mpris:length}}", "{{position}}",
                 "{{playerName}}"])


# ── toggle: a second launch closes the first ────────────────────────────────
def toggle_existing():
    try:
        pid = int(open(PIDFILE).read())
        if b"nowplaying" not in open(f"/proc/{pid}/cmdline", "rb").read():
            return False
        os.kill(pid, signal.SIGTERM)
        return True
    except (OSError, ValueError):
        return False


def fmt_time(us):
    s = max(0, int(us // 1_000_000))
    return f"{s // 60}:{s % 60:02d}"


def rounded(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def accent_from(pixbuf):
    """Pick the most vivid colour of the cover, brightened for dark bg."""
    small = pixbuf.scale_simple(12, 12, GdkPixbuf.InterpType.BILINEAR)
    px, n, stride = small.get_pixels(), small.get_n_channels(), small.get_rowstride()
    best, score = (0.85, 0.85, 0.85), -1
    for y in range(12):
        for x in range(12):
            i = y * stride + x * n
            r, g, b = px[i] / 255, px[i + 1] / 255, px[i + 2] / 255
            h, l, s = colorsys.rgb_to_hls(r, g, b)
            sc = s * (1 - abs(l - 0.5) * 1.6)
            if sc > score:
                score, best = sc, (h, l, s)
    if score < 0.08:
        return (0.88, 0.88, 0.88)
    h, l, s = best
    return colorsys.hls_to_rgb(h, max(0.62, l), min(1.0, s * 1.1 + 0.15))


class NowPlaying(Gtk.Window):
    def __init__(self):
        super().__init__(title="Now Playing")
        self.set_default_size(W, H)
        self.set_resizable(False)
        self.set_decorated(False)

        self.meta = {}
        self.pos_us, self.pos_at = 0, time.monotonic()
        self.art_url, self.art, self.bg = None, None, None
        self.accent = (0.88, 0.88, 0.88)
        self.levels = [0.0] * BARS
        self.peaks = [0.0] * BARS
        self.hover = None
        self.regions = {}

        self.area = Gtk.DrawingArea()
        self.area.add_events(Gdk.EventMask.BUTTON_PRESS_MASK
                             | Gdk.EventMask.POINTER_MOTION_MASK)
        self.area.connect("draw", self.draw)
        self.area.connect("button-press-event", self.on_click)
        self.area.connect("motion-notify-event", self.on_motion)
        self.add(self.area)
        self.connect("key-press-event", self.on_key)
        self.connect("destroy", self.quit)

        os.makedirs(CACHE, exist_ok=True)
        self.start_cava()
        self.poll()
        GLib.timeout_add(1000, self.poll)
        GLib.timeout_add(16, self.tick)
        self.show_all()

    # ── data ────────────────────────────────────────────────────────────────
    def poll(self):
        def work():
            try:
                out = subprocess.run(
                    ["playerctl", "-p", "spotify,%any", "metadata", "--format", FMT],
                    capture_output=True, text=True, timeout=2).stdout.strip()
            except Exception:
                out = ""
            GLib.idle_add(self.apply_meta, out)
        threading.Thread(target=work, daemon=True).start()
        return True

    def apply_meta(self, out):
        parts = out.split("\t")
        if len(parts) < 8:
            self.meta = {}
            return False
        status, title, artist, album, url, length, pos, player = parts[:8]
        self.meta = dict(status=status, title=title, artist=artist,
                         album=album, length=int(length or 0), player=player)
        self.pos_us, self.pos_at = int(pos or 0), time.monotonic()
        if url != self.art_url:
            self.art_url = url
            self.load_art(url)
        return False

    def load_art(self, url):
        def work():
            path = None
            try:
                if url.startswith("file://"):
                    path = urllib.request.url2pathname(url[7:])
                elif url.startswith("http"):
                    path = os.path.join(CACHE, hashlib.md5(url.encode()).hexdigest())
                    if not os.path.exists(path):
                        urllib.request.urlretrieve(url, path)
            except Exception:
                path = None
            GLib.idle_add(self.set_art, path, url)
        threading.Thread(target=work, daemon=True).start()

    def set_art(self, path, url):
        if url != self.art_url:
            return False
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file(path) if path else None
        except Exception:
            pb = None
        if pb:
            self.art = pb.scale_simple(ART * 2, ART * 2, GdkPixbuf.InterpType.HYPER)
            # cheap blur: shrink a lot, then let cairo scale it back up smoothly
            self.bg = pb.scale_simple(14, 14, GdkPixbuf.InterpType.BILINEAR)
            self.accent = accent_from(pb)
        else:
            self.art = self.bg = None
            self.accent = (0.88, 0.88, 0.88)
        return False

    def position(self):
        p = self.pos_us
        if self.meta.get("status") == "Playing":
            p += (time.monotonic() - self.pos_at) * 1_000_000
        return min(p, self.meta.get("length", 0) or p)

    # ── cava (raw 8-bit frames on stdout) ───────────────────────────────────
    def start_cava(self):
        conf = os.path.join(CACHE, "cava.conf")
        with open(conf, "w") as f:
            f.write(f"[general]\nbars = {BARS}\nframerate = 60\n"
                    "[smoothing]\nnoise_reduction = 66\n"
                    "[output]\nmethod = raw\nraw_target = /dev/stdout\n"
                    "data_format = binary\nbit_format = 8bit\n")
        try:
            self.cava = subprocess.Popen(["cava", "-p", conf], stdout=subprocess.PIPE,
                                         stderr=subprocess.DEVNULL)
        except FileNotFoundError:
            self.cava = None
            return

        def reader():
            while True:
                frame = self.cava.stdout.read(BARS)
                if not frame or len(frame) < BARS:
                    break
                self.levels = [b / 255 for b in frame]
        threading.Thread(target=reader, daemon=True).start()

    def tick(self):
        for i, v in enumerate(self.levels):
            self.peaks[i] = max(v, self.peaks[i] - 0.012)
        self.area.queue_draw()
        return True

    # ── drawing ─────────────────────────────────────────────────────────────
    def text(self, cr, s, x, y, w, size, weight="Bold", rgba=(1, 1, 1, 1),
             align=Pango.Alignment.LEFT, lines=1):
        layout = PangoCairo.create_layout(cr)
        layout.set_font_description(Pango.FontDescription(f"{FONT} {weight} {size}"))
        layout.set_text(s or "", -1)
        layout.set_width(int(w * Pango.SCALE))
        layout.set_ellipsize(Pango.EllipsizeMode.END)
        layout.set_wrap(Pango.WrapMode.WORD_CHAR)
        layout.set_height(-lines)
        layout.set_alignment(align)
        cr.set_source_rgba(*rgba)
        cr.move_to(x, y)
        PangoCairo.show_layout(cr, layout)
        return layout.get_pixel_size()[1]

    def draw(self, _w, cr):
        ar, ag, ab = self.accent
        # background: blurred cover + dark gradient
        cr.set_source_rgb(0.04, 0.04, 0.045)
        cr.paint()
        if self.bg:
            cr.save()
            cr.scale(W / 14 * 1.25, H / 14 * 1.25)
            cr.translate(-1.4, -1.4)
            Gdk.cairo_set_source_pixbuf(cr, self.bg, 0, 0)
            cr.get_source().set_filter(cairo.FILTER_BILINEAR)
            cr.paint_with_alpha(0.75)
            cr.restore()
        g = cairo.LinearGradient(0, 0, 0, H)
        g.add_color_stop_rgba(0, 0.02, 0.02, 0.025, 0.35)
        g.add_color_stop_rgba(0.55, 0.02, 0.02, 0.025, 0.70)
        g.add_color_stop_rgba(1, 0.02, 0.02, 0.025, 0.95)
        cr.set_source(g)
        cr.paint()

        m = self.meta
        # cover art
        ax, ay = PAD, PAD
        cr.save()
        rounded(cr, ax + 2, ay + 6, ART, ART, 16)  # shadow
        cr.set_source_rgba(0, 0, 0, 0.45)
        cr.fill()
        rounded(cr, ax, ay, ART, ART, 16)
        cr.clip()
        if self.art:
            cr.scale(0.5, 0.5)
            Gdk.cairo_set_source_pixbuf(cr, self.art, ax * 2, ay * 2)
            cr.paint()
        else:
            cr.set_source_rgba(1, 1, 1, 0.06)
            cr.paint()
            self.text(cr, "󰎆", ax, ay + ART / 2 - 34, ART, 44, rgba=(1, 1, 1, 0.35),
                      align=Pango.Alignment.CENTER)
        cr.restore()

        # track info
        tx, tw = ax + ART + 22, W - (ax + ART + 22) - PAD
        player = (m.get("player") or "").capitalize()
        icon = "\uf1bc" if m.get("player") == "spotify" else "\U000f075a"
        status = {"Playing": "NOW PLAYING", "Paused": "PAUSED"}.get(m.get("status"), "IDLE")
        y = ay + 6
        y += self.text(cr, f"{icon}  {status}" + (f" · {player}" if player else ""),
                       tx, y, tw, 9, rgba=(ar, ag, ab, 0.95)) + 10
        y += self.text(cr, m.get("title") or "Nothing playing", tx, y, tw, 17,
                       weight="ExtraBold", lines=3) + 6
        y += self.text(cr, m.get("artist") or "Start something on Spotify",
                       tx, y, tw, 11, weight="SemiBold", rgba=(1, 1, 1, 0.78), lines=2) + 4
        if m.get("album"):
            self.text(cr, "󰀥  " + m["album"], tx, y, tw, 9, weight="Medium",
                      rgba=(1, 1, 1, 0.45), lines=2)

        # progress
        py = ay + ART + 34
        length = m.get("length") or 0
        frac = (self.position() / length) if length else 0
        px0, pw = PAD, W - 2 * PAD
        rounded(cr, px0, py, pw, 5, 2.5)
        cr.set_source_rgba(1, 1, 1, 0.14)
        cr.fill()
        if frac > 0:
            rounded(cr, px0, py, max(5, pw * frac), 5, 2.5)
            cr.set_source_rgba(ar, ag, ab, 1)
            cr.fill()
            cr.arc(px0 + pw * frac, py + 2.5, 7 if self.hover == "seek" else 5.5, 0, 2 * math.pi)
            cr.set_source_rgb(1, 1, 1)
            cr.fill()
        self.regions["seek"] = (px0, py - 10, pw, 25)
        self.text(cr, fmt_time(self.position()), px0, py + 14, 100, 9,
                  weight="SemiBold", rgba=(1, 1, 1, 0.55))
        self.text(cr, fmt_time(length) if length else "--:--", W - PAD - 100, py + 14,
                  100, 9, weight="SemiBold", rgba=(1, 1, 1, 0.55),
                  align=Pango.Alignment.RIGHT)

        # controls
        cy = py + 62
        playing = m.get("status") == "Playing"
        btns = [("prev", W / 2 - 78, "󰒮", 18), ("play", W / 2, "󰏤" if playing else "󰐊", 24),
                ("next", W / 2 + 78, "󰒭", 18)]
        for name, cx, glyph, size in btns:
            r = 27 if name == "play" else 20
            if name == "play":
                cr.arc(cx, cy, r, 0, 2 * math.pi)
                cr.set_source_rgba(1, 1, 1, 1 if self.hover == name else 0.92)
                cr.fill()
                col = (0.05, 0.05, 0.05, 1)
            else:
                if self.hover == name:
                    cr.arc(cx, cy, r, 0, 2 * math.pi)
                    cr.set_source_rgba(1, 1, 1, 0.10)
                    cr.fill()
                col = (1, 1, 1, 0.9)
            self.text(cr, glyph, cx - 30, cy - size * 0.78, 60, size, rgba=col,
                      align=Pango.Alignment.CENTER)
            self.regions[name] = (cx - r, cy - r, 2 * r, 2 * r)

        # visualizer
        vy1, vh = H - 22, H - 22 - (cy + 44)
        gap = 3
        bw = (W - 2 * PAD - gap * (BARS - 1)) / BARS
        vg = cairo.LinearGradient(0, vy1 - vh, 0, vy1)
        vg.add_color_stop_rgba(0, ar, ag, ab, 1.0)
        vg.add_color_stop_rgba(1, ar, ag, ab, 0.25)
        for i, v in enumerate(self.levels):
            x = PAD + i * (bw + gap)
            h = max(3, v * vh)
            rounded(cr, x, vy1 - h, bw, h, min(bw / 2, 3))
            cr.set_source(vg)
            cr.fill()
            pk = self.peaks[i] * vh
            if pk > 6:
                rounded(cr, x, vy1 - pk - 5, bw, 2.5, 1.2)
                cr.set_source_rgba(1, 1, 1, 0.55)
                cr.fill()

    # ── input ───────────────────────────────────────────────────────────────
    def hit(self, x, y):
        for name, (rx, ry, rw, rh) in self.regions.items():
            if rx <= x <= rx + rw and ry <= y <= ry + rh:
                return name
        return None

    def on_motion(self, _w, ev):
        self.hover = self.hit(ev.x, ev.y)
        win = self.get_window()
        if win:
            cur = "pointer" if self.hover else "default"
            win.set_cursor(Gdk.Cursor.new_from_name(self.get_display(), cur))

    def ctl(self, *args):
        subprocess.Popen(["playerctl", "-p", self.meta.get("player") or "spotify,%any",
                          *args], stderr=subprocess.DEVNULL)
        GLib.timeout_add(250, lambda: self.poll() and False)

    def on_click(self, _w, ev):
        name = self.hit(ev.x, ev.y)
        if name == "play":
            self.ctl("play-pause")
        elif name in ("prev", "next"):
            self.ctl("previous" if name == "prev" else "next")
        elif name == "seek" and self.meta.get("length"):
            rx, _, rw, _ = self.regions["seek"]
            secs = max(0, min(1, (ev.x - rx) / rw)) * self.meta["length"] / 1e6
            self.pos_us, self.pos_at = int(secs * 1e6), time.monotonic()
            self.ctl("position", f"{secs:.1f}")

    def on_key(self, _w, ev):
        k = ev.keyval
        if k in (Gdk.KEY_Escape, Gdk.KEY_q):
            self.destroy()
        elif k == Gdk.KEY_space:
            self.ctl("play-pause")
        elif k == Gdk.KEY_Right:
            self.ctl("next")
        elif k == Gdk.KEY_Left:
            self.ctl("previous")

    def quit(self, *_):
        if getattr(self, "cava", None):
            self.cava.terminate()
        try:
            os.remove(PIDFILE)
        except OSError:
            pass
        Gtk.main_quit()


def main():
    if toggle_existing():
        return
    with open(PIDFILE, "w") as f:
        f.write(str(os.getpid()))
    GLib.set_prgname("nowplaying")
    win = NowPlaying()
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda: win.destroy() or False)
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, lambda: win.destroy() or False)
    Gtk.main()


if __name__ == "__main__":
    main()
