#!/usr/bin/env python3
"""battery-guard — friendly low-battery warnings + suspend (never power off).

  LOW       (<= 15%)  popup warning, dismissable, shown once per discharge
  CRITICAL  (<=  8%)  popup with a 60 s countdown, then suspend
                      ("Snooze 5 min" postpones; plugging in cancels)
  EMERGENCY (<=  4%)  suspend immediately, no questions asked

Runs inside the Hyprland session (exec-once). Pure GTK3 via python3-gi.
Tune with env vars: BG_LOW, BG_CRITICAL, BG_EMERGENCY, BG_COUNTDOWN, BG_POLL.
"""
import glob
import os
import subprocess
import sys
import time

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

LOW = int(os.environ.get("BG_LOW", 15))
CRITICAL = int(os.environ.get("BG_CRITICAL", 8))
EMERGENCY = int(os.environ.get("BG_EMERGENCY", 4))
COUNTDOWN = int(os.environ.get("BG_COUNTDOWN", 60))
POLL = int(os.environ.get("BG_POLL", 15))
SNOOZE = 300

CSS = b"""
window.bg { background: transparent; }
.card {
  background: rgba(10, 10, 10, 0.94);
  border: 1px solid rgba(255, 255, 255, 0.10);
  border-radius: 18px;
  padding: 28px 32px 24px 32px;
}
.card.critical { border-color: rgba(255, 128, 128, 0.55); }
* { font-family: "GeistMono Nerd Font", "JetBrainsMono Nerd Font", monospace; color: #e6e6e6; }
.icon    { font-size: 54px; color: #f0f0f0; }
.critical .icon { color: #ff8080; }
.title   { font-size: 22px; font-weight: 800; }
.pct     { font-size: 40px; font-weight: 800; }
.critical .pct { color: #ff8080; }
.sub     { font-size: 14px; color: #9a9a9a; }
.count   { font-size: 15px; font-weight: 700; color: #ffb3b3; }
progressbar trough { min-height: 6px; border-radius: 6px; background: #262626; border: none; }
progressbar progress { min-height: 6px; border-radius: 6px; background: #e0e0e0; border: none; }
.critical progressbar progress { background: #ff8080; }
button {
  background: #1e1e1e; border: 1px solid #2e2e2e; border-radius: 10px;
  padding: 8px 18px; font-weight: 700; box-shadow: none; text-shadow: none;
}
button:hover { background: #2a2a2a; }
button.primary { background: #e0e0e0; border-color: #e0e0e0; }
button.primary label { color: #000000; }
button.primary:hover { background: #ffffff; }
"""


# ── battery reading ─────────────────────────────────────────────────────────
def _read(path, default=""):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return default


BATS = sorted(glob.glob("/sys/class/power_supply/BAT*"))
ACS = [p for p in glob.glob("/sys/class/power_supply/*")
       if _read(p + "/type") == "Mains"]


def battery():
    """-> (percent, on_ac). Averages multiple batteries by energy if possible."""
    if not BATS:
        return 100, True
    pcts = [int(_read(b + "/capacity", "100") or 100) for b in BATS]
    pct = round(sum(pcts) / len(pcts))
    on_ac = any(_read(a + "/online") == "1" for a in ACS) or all(
        _read(b + "/status") in ("Charging", "Full", "Not charging") for b in BATS)
    return pct, on_ac


def time_left():
    """Rough minutes remaining, or None."""
    b = BATS[0] if BATS else None
    if not b:
        return None
    now = _read(b + "/energy_now") or _read(b + "/charge_now")
    rate = _read(b + "/power_now") or _read(b + "/current_now")
    try:
        now, rate = int(now), int(rate)
        return int(now / rate * 60) if rate > 0 else None
    except ValueError:
        return None


def suspend():
    subprocess.Popen(["systemctl", "suspend"])


def notify(summary, body, urgency="normal"):
    subprocess.Popen(["notify-send", "-a", "battery-guard", "-u", urgency,
                      "-i", "battery-caution", summary, body],
                     stderr=subprocess.DEVNULL)


# ── popup ───────────────────────────────────────────────────────────────────
class Popup(Gtk.Window):
    def __init__(self, guard, critical):
        super().__init__(title="Battery low")
        self.guard, self.critical = guard, critical
        self.remaining = COUNTDOWN
        self.get_style_context().add_class("bg")
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_resizable(False)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_default_size(440, -1)
        screen = self.get_screen()
        if screen.get_rgba_visual():
            self.set_visual(screen.get_rgba_visual())
            self.set_app_paintable(True)

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        card.get_style_context().add_class("card")
        if critical:
            card.get_style_context().add_class("critical")
        self.add(card)

        top = Gtk.Box(spacing=18)
        icon = Gtk.Label(label="󰂃" if critical else "󰁻")
        icon.get_style_context().add_class("icon")
        top.pack_start(icon, False, False, 0)
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        title = Gtk.Label(label="Battery critical" if critical else "Battery low",
                          xalign=0)
        title.get_style_context().add_class("title")
        self.pct = Gtk.Label(xalign=0)
        self.pct.get_style_context().add_class("pct")
        col.pack_start(title, False, False, 0)
        col.pack_start(self.pct, False, False, 0)
        top.pack_start(col, True, True, 0)
        card.pack_start(top, False, False, 0)

        self.sub = Gtk.Label(xalign=0, wrap=True, max_width_chars=46)
        self.sub.get_style_context().add_class("sub")
        card.pack_start(self.sub, False, False, 0)

        self.bar = Gtk.ProgressBar()
        card.pack_start(self.bar, False, False, 4)

        if critical:
            self.count = Gtk.Label(xalign=0)
            self.count.get_style_context().add_class("count")
            card.pack_start(self.count, False, False, 0)

        btns = Gtk.Box(spacing=10, halign=Gtk.Align.END, margin_top=8)
        if critical:
            snooze = Gtk.Button(label="Snooze 5 min")
            snooze.connect("clicked", lambda *_: self.guard.snooze())
            now = Gtk.Button(label="󰒲  Suspend now")
            now.get_style_context().add_class("primary")
            now.connect("clicked", lambda *_: self.guard.do_suspend())
            btns.pack_start(snooze, False, False, 0)
            btns.pack_start(now, False, False, 0)
        else:
            sus = Gtk.Button(label="󰒲  Suspend")
            sus.connect("clicked", lambda *_: self.guard.do_suspend())
            ok = Gtk.Button(label="Got it")
            ok.get_style_context().add_class("primary")
            ok.connect("clicked", lambda *_: self.guard.close_popup())
            btns.pack_start(sus, False, False, 0)
            btns.pack_start(ok, False, False, 0)
            GLib.timeout_add_seconds(45, self._autoclose)
        card.pack_start(btns, False, False, 0)

        self.connect("key-press-event", self._on_key)
        self.refresh()
        if critical:
            GLib.timeout_add_seconds(1, self._tick)
        self.show_all()
        self.present()

    def _on_key(self, _w, ev):
        if ev.keyval == Gdk.KEY_Escape:
            self.guard.snooze() if self.critical else self.guard.close_popup()
        elif ev.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and self.critical:
            self.guard.do_suspend()

    def _autoclose(self):
        if self.guard.popup is self:
            self.guard.close_popup()
        return False

    def refresh(self):
        pct, _ = battery()
        self.pct.set_text(f"{pct}%")
        self.bar.set_fraction(max(0.0, min(1.0, pct / 100)))
        mins = time_left()
        left = f"About {mins} min left. " if mins else ""
        if self.critical:
            self.sub.set_text(left + "Plug in now — your session will be "
                              "suspended (not shut down) to keep your work safe.")
        else:
            self.sub.set_text(left + "Time to find a charger.")

    def _tick(self):
        if self.guard.popup is not self:
            return False
        self.remaining -= 1
        self.count.set_text(f"Suspending in {self.remaining}s  ·  Esc to snooze")
        if self.remaining <= 0:
            self.guard.do_suspend()
            return False
        return True


# ── state machine ───────────────────────────────────────────────────────────
class Guard:
    def __init__(self):
        self.popup = None
        self.warned_low = False
        self.warned_crit = False
        self.snooze_until = 0.0
        self.last_suspend = 0.0
        GLib.timeout_add_seconds(POLL, self.check)
        GLib.idle_add(lambda: self.check() and False)

    def close_popup(self):
        if self.popup:
            self.popup.destroy()
            self.popup = None

    def show(self, critical):
        self.close_popup()
        self.popup = Popup(self, critical)

    def snooze(self):
        self.snooze_until = time.monotonic() + SNOOZE
        self.warned_crit = False
        self.close_popup()
        notify("Battery critical", "Snoozed for 5 minutes. Plug in soon.", "critical")

    def do_suspend(self):
        self.close_popup()
        self.last_suspend = time.monotonic()
        # re-arm so we warn again if they wake up on battery
        self.warned_crit = False
        self.snooze_until = 0.0
        suspend()

    def check(self):
        pct, on_ac = battery()
        now = time.monotonic()

        if on_ac:
            if self.popup:
                self.close_popup()
                notify("Charging", f"Battery at {pct}% — you're safe.")
            self.warned_low = self.warned_crit = False
            self.snooze_until = 0.0
            return True

        if self.popup:
            self.popup.refresh()

        # grace period right after resume so the user can plug in
        recently_woke = now - self.last_suspend < 90

        if pct <= EMERGENCY and not recently_woke:
            notify("Battery empty", f"{pct}% — suspending now.", "critical")
            self.do_suspend()
        elif pct <= CRITICAL and not self.warned_crit and now >= self.snooze_until:
            self.warned_crit = self.warned_low = True
            self.show(critical=True)
        elif pct <= LOW and not self.warned_low:
            self.warned_low = True
            self.show(critical=False)
        return True


def main():
    GLib.set_prgname("battery-guard")
    provider = Gtk.CssProvider()
    provider.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(), provider,
        Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    if "--test" in sys.argv:  # preview: --test [critical]
        g = Guard.__new__(Guard)
        g.popup, g.last_suspend = None, 0.0
        g.warned_crit = g.warned_low = True
        g.snooze_until = 0.0
        g.do_suspend = lambda: (print("(test) would suspend"), Gtk.main_quit())
        g.snooze = g.close_popup = Gtk.main_quit
        g.popup = Popup(g, "critical" in sys.argv)
    else:
        Guard()
    Gtk.main()


if __name__ == "__main__":
    main()
