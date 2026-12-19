#!/usr/bin/env python3
"""Draw a 600x800 grayscale calendar + weather picture for a Kindle Basic (KT2).

Weather: Open-Meteo (free, no API key).
Calendar: any iCal/ICS link (Google, Apple, Outlook all offer one).

Usage:
    python generate.py --out site/dashboard.png          # real data
    python generate.py --demo --out preview.png          # fake data, no network
"""
import argparse
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

W, H = 600, 800
FONT_DIR_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu",
    "/usr/share/fonts/dejavu",
    "/Library/Fonts",
    "C:/Windows/Fonts",
]

WEATHER_CODES = {
    0: ("Clear", "sun"), 1: ("Mostly clear", "sun"), 2: ("Partly cloudy", "partly"),
    3: ("Overcast", "cloud"), 45: ("Fog", "cloud"), 48: ("Fog", "cloud"),
    51: ("Light drizzle", "rain"), 53: ("Drizzle", "rain"), 55: ("Heavy drizzle", "rain"),
    61: ("Light rain", "rain"), 63: ("Rain", "rain"), 65: ("Heavy rain", "rain"),
    66: ("Freezing rain", "rain"), 67: ("Freezing rain", "rain"),
    71: ("Light snow", "snow"), 73: ("Snow", "snow"), 75: ("Heavy snow", "snow"),
    77: ("Snow grains", "snow"), 80: ("Showers", "rain"), 81: ("Showers", "rain"),
    82: ("Heavy showers", "rain"), 85: ("Snow showers", "snow"), 86: ("Snow showers", "snow"),
    95: ("Thunderstorm", "storm"), 96: ("Thunderstorm", "storm"), 99: ("Thunderstorm", "storm"),
}


def load_font(name, size):
    for d in FONT_DIR_CANDIDATES:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


# ---------- icons (simple shapes so they stay crisp on e-ink) ----------
def draw_cloud(d, x, y, s, fill=0):
    d.ellipse([x + 0.10 * s, y + 0.40 * s, x + 0.50 * s, y + 0.80 * s], fill=fill)
    d.ellipse([x + 0.30 * s, y + 0.20 * s, x + 0.75 * s, y + 0.70 * s], fill=fill)
    d.ellipse([x + 0.55 * s, y + 0.40 * s, x + 0.95 * s, y + 0.80 * s], fill=fill)
    d.rectangle([x + 0.30 * s, y + 0.50 * s, x + 0.75 * s, y + 0.80 * s], fill=fill)


def draw_sun(d, cx, cy, r, fill=0):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)
    import math
    for i in range(8):
        a = i * math.pi / 4
        d.line([cx + math.cos(a) * r * 1.35, cy + math.sin(a) * r * 1.35,
                cx + math.cos(a) * r * 1.85, cy + math.sin(a) * r * 1.85], fill=fill, width=max(2, int(r / 6)))


def draw_icon(d, kind, x, y, s):
    if kind == "sun":
        draw_sun(d, x + s / 2, y + s / 2, s * 0.22)
    elif kind == "partly":
        draw_sun(d, x + s * 0.32, y + s * 0.34, s * 0.14)
        draw_cloud(d, x + s * 0.12, y + s * 0.22, s * 0.9, fill=255)
        draw_cloud(d, x + s * 0.18, y + s * 0.28, s * 0.8, fill=0)
    elif kind == "cloud":
        draw_cloud(d, x, y + s * 0.1, s)
    elif kind == "rain":
        draw_cloud(d, x, y, s * 0.9)
        for i in range(3):
            xx = x + s * (0.25 + 0.22 * i)
            d.line([xx, y + s * 0.78, xx - s * 0.06, y + s * 0.98], fill=0, width=max(2, int(s / 20)))
    elif kind == "snow":
        draw_cloud(d, x, y, s * 0.9)
        for i in range(3):
            xx = x + s * (0.25 + 0.22 * i)
            d.ellipse([xx - 3, y + s * 0.85, xx + 3, y + s * 0.85 + 6], fill=0)
    elif kind == "storm":
        draw_cloud(d, x, y, s * 0.9)
        pts = [(x + s * 0.5, y + s * 0.70), (x + s * 0.38, y + s * 0.88), (x + s * 0.5, y + s * 0.88),
               (x + s * 0.42, y + s * 1.02)]
        d.line(pts, fill=0, width=max(3, int(s / 16)))


# ---------- data ----------
def fetch_weather(loc, cfg):
    import requests
    r = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": loc["latitude"], "longitude": loc["longitude"],
            "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m,relative_humidity_2m",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "timezone": loc["timezone"], "forecast_days": 4,
            "temperature_unit": "fahrenheit" if cfg.get("units") == "imperial" else "celsius",
            "wind_speed_unit": "mph" if cfg.get("units") == "imperial" else "kmh",
        },
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


CALENDAR_ENV_VARS = ["OUTLOOK_ICS_URL", "APPLE_ICS_URL", "CALENDAR_ICS_URL"]


def fetch_events(cfg, now, days=7):
    import requests
    import icalendar
    import recurring_ical_events
    tz = now.tzinfo
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + dt.timedelta(days=days)
    out, seen = [], set()
    for var in CALENDAR_ENV_VARS:
        url = os.environ.get(var, "").strip()
        if not url:
            continue
        url = url.replace("webcal://", "https://")  # Apple gives webcal:// links
        try:
            r = requests.get(url, timeout=30)
            r.raise_for_status()
            cal = icalendar.Calendar.from_ical(r.content)
            events = recurring_ical_events.of(cal).between(start, end)
        except Exception as ex:  # one broken calendar must not blank the others
            print(f"{var}: calendar error: {ex}", file=sys.stderr)
            continue
        for ev in events:
            s = ev.get("DTSTART").dt
            e = ev.get("DTEND").dt if ev.get("DTEND") else s
            all_day = not isinstance(s, dt.datetime)
            if not all_day:
                s = s.astimezone(tz)
                e = e.astimezone(tz)
            title = str(ev.get("SUMMARY", "(no title)"))
            key = (title, str(s))
            if key in seen:  # same event on both calendars
                continue
            seen.add(key)
            out.append({"start": s, "end": e, "all_day": all_day, "title": title})
    out.sort(key=lambda x: (x["start"] if not x["all_day"] else dt.datetime.combine(x["start"], dt.time(), tz)))
    return out


def demo_data(now):
    def block(t, feels, code, wind, hum, codes, hi, lo, rain):
        return {"current": {"temperature_2m": t, "apparent_temperature": feels, "weather_code": code,
                            "wind_speed_10m": wind, "relative_humidity_2m": hum},
                "daily": {"weather_code": codes, "temperature_2m_max": hi, "temperature_2m_min": lo,
                          "precipitation_probability_max": rain,
                          "time": [(now + dt.timedelta(days=i)).strftime("%Y-%m-%d") for i in range(4)]}}
    weather = [
        block(9.2, 6.0, 3, 14, 81, [3, 61, 2, 1], [11, 8, 10, 12], [4, 3, 2, 3], [20, 70, 10, 5]),
        block(31.4, 36.0, 2, 11, 68, [2, 63, 95, 1], [33, 30, 29, 34], [26, 25, 25, 26], [10, 70, 85, 5]),
    ]
    base = now.replace(hour=0, minute=0, second=0, microsecond=0)
    events = [
        {"start": base.replace(hour=9), "end": base.replace(hour=10), "all_day": False, "title": "Team stand-up"},
        {"start": base.replace(hour=13, minute=30), "end": base.replace(hour=14, minute=30), "all_day": False, "title": "Lunch with Anna"},
        {"start": (base + dt.timedelta(days=1)).date(), "end": (base + dt.timedelta(days=2)).date(), "all_day": True, "title": "Public holiday"},
        {"start": (base + dt.timedelta(days=1)).replace(hour=10), "end": (base + dt.timedelta(days=1)).replace(hour=11), "all_day": False, "title": "Dentist appointment"},
        {"start": (base + dt.timedelta(days=3)).replace(hour=18), "end": (base + dt.timedelta(days=3)).replace(hour=19), "all_day": False, "title": "Dinner reservation"},
    ]
    return weather, events


# ---------- drawing ----------
def hm(now, tzname):
    return now.astimezone(ZoneInfo(tzname)).strftime("%H:%M")


def render(cfg, weather_list, events, now):
    img = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(img)
    f_huge = load_font("DejaVuSans-Bold.ttf", 50)
    f_temp = load_font("DejaVuSans-Bold.ttf", 44)
    f_big = load_font("DejaVuSans-Bold.ttf", 30)
    f_med = load_font("DejaVuSans-Bold.ttf", 20)
    f_txt = load_font("DejaVuSans.ttf", 19)
    f_small = load_font("DejaVuSans.ttf", 15)
    unit = "°F" if cfg.get("units") == "imperial" else "°C"
    speed = "mph" if cfg.get("units") == "imperial" else "km/h"
    locs = cfg["locations"]

    # header: date + a clock per place
    d.text((24, 10), now.strftime("%A"), font=f_huge, fill=0)
    d.text((26, 70), now.strftime("%-d %B %Y") if os.name != "nt" else now.strftime("%d %B %Y"), font=f_med, fill=0)
    for i, loc in enumerate(locs[:2]):
        d.text((W - 24, 16 + i * 32), f"{loc['place']}  {hm(now, loc['timezone'])}", font=f_med, fill=0, anchor="ra")
    d.line([24, 104, W - 24, 104], fill=0, width=3)

    # two weather columns
    colw = (W - 48 - 24) // 2
    for i, (loc, wx) in enumerate(zip(locs[:2], weather_list[:2])):
        x0 = 24 + i * (colw + 24)
        cur = wx["current"]
        label, kind = WEATHER_CODES.get(cur["weather_code"], ("", "cloud"))
        d.text((x0, 114), loc["place"], font=f_med, fill=0)
        draw_icon(d, kind, x0, 144, 70)
        d.text((x0 + 84, 142), f"{round(cur['temperature_2m'])}{unit}", font=f_temp, fill=0)
        d.text((x0 + 84, 194), label, font=f_txt, fill=0)
        d.text((x0, 224), f"Feels {round(cur['apparent_temperature'])}°  Wind {round(cur['wind_speed_10m'])} {speed}", font=f_small, fill=60)
        d.line([x0, 250, x0 + colw, 250], fill=170, width=1)
        day = wx["daily"]
        for r in range(3):
            j = r + 1
            yy = 258 + r * 38
            date = dt.datetime.strptime(day["time"][j], "%Y-%m-%d")
            d.text((x0, yy + 4), date.strftime("%a"), font=f_med, fill=0)
            _, k = WEATHER_CODES.get(day["weather_code"][j], ("", "cloud"))
            draw_icon(d, k, x0 + 52, yy, 32)
            d.text((x0 + 100, yy + 4), f"{round(day['temperature_2m_max'][j])}°/{round(day['temperature_2m_min'][j])}°", font=f_txt, fill=0)
            d.text((x0 + colw, yy + 6), f"{day['precipitation_probability_max'][j]}%", font=f_small, fill=60, anchor="ra")
    # divider between the two columns
    d.line([24 + colw + 12, 114, 24 + colw + 12, 366], fill=170, width=1)
    d.line([24, 378, W - 24, 378], fill=0, width=3)

    # calendar
    d.text((24, 386), "Coming up", font=f_big, fill=0)
    y = 428
    show_titles = cfg.get("show_event_titles", True)
    last_day = None
    shown = 0
    for ev in events:
        s = ev["start"]
        dday = s if ev["all_day"] else s.date()
        if y > H - 60:
            break
        if dday != last_day:
            if dday == now.date():
                head = "Today"
            elif dday == now.date() + dt.timedelta(days=1):
                head = "Tomorrow"
            else:
                head = dday.strftime("%A %-d %b") if os.name != "nt" else dday.strftime("%A %d %b")
            d.text((24, y), head, font=f_med, fill=0)
            d.line([24, y + 26, W - 24, y + 26], fill=140, width=1)
            y += 33
            last_day = dday
        if y > H - 44:
            break
        when = "All day" if ev["all_day"] else s.strftime("%H:%M")
        title = ev["title"] if show_titles else "Busy"
        maxw = W - 48 - 100
        if d.textlength(title, font=f_txt) > maxw:
            while len(title) > 3 and d.textlength(title + "…", font=f_txt) > maxw:
                title = title[:-1]
            title += "…"
        d.text((24, y), when, font=f_txt, fill=60)
        d.text((124, y), title, font=f_txt, fill=0)
        y += 28
        shown += 1
    if shown == 0:
        d.text((24, 432), "Nothing scheduled this week", font=f_txt, fill=80)

    d.text((W - 24, H - 24), f"Updated {now.strftime('%H:%M')}", font=f_small, fill=120, anchor="ra")
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="site/dashboard.png")
    ap.add_argument("--config", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json"))
    ap.add_argument("--demo", action="store_true", help="use fake data (no network)")
    args = ap.parse_args()

    with open(args.config) as f:
        cfg = json.load(f)
    now = dt.datetime.now(ZoneInfo(cfg["timezone"]))

    if args.demo:
        weather, events = demo_data(now)
    else:
        weather = [fetch_weather(loc, cfg) for loc in cfg["locations"][:2]]
        try:
            events = fetch_events(cfg, now)
        except Exception as ex:  # calendar problems shouldn't blank the whole screen
            print(f"calendar error: {ex}", file=sys.stderr)
            events = []

    img = render(cfg, weather, events, now)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    img.save(args.out, optimize=True)
    print(f"wrote {args.out} ({img.size[0]}x{img.size[1]})")


if __name__ == "__main__":
    main()
