#!/usr/bin/env bash
# usage: weather.sh [location] [u|m] [timezone]
#   u = °F, m = °C; empty location = auto by IP; timezone used for day/night (default: system)
loc="${1:-}"; unit="${2:-u}"; tz="${3:-}"
raw=$(curl -sf -m 10 "https://wttr.in/${loc}?format=%C|%t|%S|%s|%l&${unit}")
if [ -z "$raw" ] || [[ "$raw" == *"Unknown"* && "$raw" != *"|"* ]]; then
  echo '{"text":"󰼯  --","tooltip":"weather unavailable"}'; exit 0
fi
IFS='|' read -r cond temp sunrise sunset place <<<"$raw"
temp=${temp//+/}; short=${temp%[FC]}

# day or night at the location
now=$( [ -n "$tz" ] && TZ="$tz" date +%H%M%S || date +%H%M%S )
sr=${sunrise//:/}; ss=${sunset//:/}
if [ "$((10#$now))" -ge "$((10#$sr))" ] && [ "$((10#$now))" -lt "$((10#$ss))" ]; then day=1; else day=0; fi

c=$(tr '[:upper:]' '[:lower:]' <<<"$cond")
case "$c" in
  *thunder*)                                  icon="󰙾" ;;   # thunderstorm
  *snow*|*sleet*|*blizzard*|*ice*)            icon="󰖘" ;;   # snow
  *heavy*rain*|*torrential*)                  icon="󰖖" ;;   # pouring
  *rain*|*drizzle*|*shower*)                  icon="󰖗" ;;   # rain
  *fog*|*mist*|*haze*|*smoke*)                icon="󰖑" ;;   # fog/haze
  *partly*)        [ $day = 1 ] && icon="󰖕" || icon="󰼱" ;;  # sun/moon + cloud
  *overcast*|*cloud*)                         icon="󰖐" ;;   # cloudy
  *)               [ $day = 1 ] && icon="󰖙" || icon="󰖔" ;;  # sun / moon
esac

printf '{"text":"%s %s","tooltip":"%s\\n%s, %s\\nSunrise %s  Sunset %s"}\n' \
  "$icon" "$short" "$place" "$cond" "$temp" "${sunrise%:*}" "${sunset%:*}"
