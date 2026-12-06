#!/usr/bin/env python3
"""Waybar weather: weather.py LAT LON f|c [nws]
Shows icon + temp; when raining, when it should stop; upcoming rain/storms;
active NWS alerts (US only, pass 'nws')."""
import json, sys, urllib.request
from datetime import datetime

lat, lon, unit = sys.argv[1], sys.argv[2], sys.argv[3]
use_nws = len(sys.argv) > 4 and sys.argv[4] == "nws"

def get(url, ua=None):
    req = urllib.request.Request(url, headers={"User-Agent": ua or "waybar-weather"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)

def out(text, tip, cls=""):
    print(json.dumps({"text": text, "tooltip": tip, "class": cls}, ensure_ascii=False))
    sys.exit(0)

try:
    d = get("https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}&longitude={lon}&timezone=auto&forecast_hours=12"
            "&current=temperature_2m,weather_code,is_day"
            "&hourly=precipitation,precipitation_probability,weather_code,wind_gusts_10m"
            f"&temperature_unit={'fahrenheit' if unit == 'f' else 'celsius'}"
            f"&wind_speed_unit={'mph' if unit == 'f' else 'kmh'}")
except Exception:
    out("󰼯 --", "weather unavailable")

cur = d["current"]; code = cur["weather_code"]; day = cur["is_day"]
temp = round(cur["temperature_2m"])
wet = lambda c: 51 <= c <= 67 or 80 <= c <= 82 or c >= 95

ICON = [((95, 99), "󰙾", "Thunderstorm"), ((71, 77), "󰖘", "Snow"), ((85, 86), "󰖘", "Snow showers"),
        ((65, 65), "󰖖", "Heavy rain"), ((82, 82), "󰖖", "Heavy showers"), ((66, 67), "󰖖", "Freezing rain"),
        ((61, 63), "󰖗", "Rain"), ((80, 81), "󰖗", "Showers"), ((51, 57), "󰖗", "Drizzle"),
        ((45, 48), "󰖑", "Fog"), ((3, 3), "󰖐", "Overcast")]
icon, desc = None, None
for (a, b), i, t in ICON:
    if a <= code <= b: icon, desc = i, t; break
if icon is None:
    if code in (1, 2): icon, desc = ("󰖕" if day else "󰼱"), "Partly cloudy"
    else:              icon, desc = ("󰖙" if day else "󰖔"), "Clear"

fmt = lambda t: datetime.fromisoformat(t).strftime("%I %p").lstrip("0")
h = d["hourly"]
hours = list(zip(h["time"], h["precipitation"], h["precipitation_probability"],
                 h["weather_code"], h["wind_gusts_10m"]))[1:]  # skip the current hour

note, tips, cls = "", [], ""
if wet(code):
    stop = next((t for t, p, pp, c, g in hours if p == 0 and not wet(c)), None)
    note = f"stops ~{fmt(stop)}" if stop else "rain 12h+"
    tips.append(f"Rain should stop around {fmt(stop)}" if stop else "Rain for the next 12h+")
else:
    soon = next(((t, c) for t, p, pp, c, g in hours[:3] if wet(c) and pp >= 50), None)
    if soon:
        what = "storm" if soon[1] >= 95 else "rain"
        note = f"{what} ~{fmt(soon[0])}"
        tips.append(f"{what.capitalize()} likely around {fmt(soon[0])}")

storm = next((t for t, p, pp, c, g in hours[:6] if c >= 95), None)
if storm and code < 95:
    tips.append(f"Thunderstorms possible around {fmt(storm)}")
gust_lim = 40 if unit == "f" else 60
gust = max(hours[:6], key=lambda x: x[4], default=None)
if gust and gust[4] >= gust_lim:
    tips.append(f"Wind gusts up to {round(gust[4])} {'mph' if unit == 'f' else 'km/h'} around {fmt(gust[0])}")
    cls = "warn"

alerts = []
if use_nws:
    try:
        a = get(f"https://api.weather.gov/alerts/active?point={lat},{lon}")
        alerts = [f["properties"] for f in a.get("features", [])]
    except Exception:
        pass
for al in alerts:
    tips.insert(0, f"󰀪 {al['event']}" + (f" until {datetime.fromisoformat(al['ends']).strftime('%a %I %p')}" if al.get("ends") else ""))

text = f"{icon} {temp}°"
if note: text += f" · {note}"
if alerts:
    text = f"󰀪 {alerts[0]['event']} · " + text
    cls = "alert"

tip = f"{desc}, {temp}°{unit.upper()}" + ("\n" + "\n".join(tips) if tips else "")
out(text, tip, cls)
