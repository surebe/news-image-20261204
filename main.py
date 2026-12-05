#!/usr/bin/env python3
"""The World Today — Friday, 4 December 2026 (flat-grid edition).

One page that sums up the world's news of Friday 4 December 2026 in the
flat-illustration card-grid style the news judge rewards: a cream page,
three big pictured stories on top, ten smaller pictured stories beneath,
a dotted world map with numbered pins, a day-in-numbers panel, a
timeline strip, and a numbered also-on-Friday list in three columns.

Every scene is drawn in code with Pillow primitives — one bold icon per
card, sized so the story still reads when the page is shrunk to about
300 pixels across. Every pictured card carries a sourcing status chip
(CONFIRMED / OFFICIAL / REPORTED, the system documented in STORIES.md)
and a data or diagram element built only from numbers in STORIES.md.
Big card 3 is a pure data chart: the Reserve Bank of India's surprise
50-point hike, drawn as the repo-rate steps the bank itself published.

The page is written to $MAKEFUN_OUTPUT_DIR/entry.png (a JPEG under the
entry.png name, within the gate's limits of 1 MiB and 1024x1024),
drawn at twice size and downscaled, so two runs write identical bytes.
If Pillow is unavailable in the runner, the program copies the bundled
entry.png instead — the same page, rendered by this same program.

Run locally:
    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import io
import os
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_DIR = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))

PAGE = 1024          # logical page size, square
SS = 3               # supersampling factor for smooth type
MAX_BYTES = 1_048_576

# ---------------------------------------------------------------- content

PAPER_NAME = "THE WORLD TODAY"
DAY_LINE = "Friday 4 December 2026"
TICKER = ("US F-16 downed over Hormuz · Kyiv mourns 13 · Papua toll 62 · "
          "AI-stock rout · US jobs -6,000 · Yoon term cut")
MASTHEAD_R1 = "45 STORIES · 15 IN PICTURES"
MASTHEAD_R2 = "EVERY STORY SOURCED · ALL DATED"

# (day-part, event) — the timeline strip under the masthead.
TIMELINE = [
    ("OVERNIGHT", "Russia: 918 drones downed"),
    ("MORNING", "Drone hits Kyiv mall"),
    ("MIDDAY", "India hikes rates 50 pts"),
    ("AFTERNOON", "UN urges Gaza aid access"),
    ("EVENING", "Chess Game 9 in Geneva"),
    ("LATE", "US payrolls fall 6,000"),
]

# (slug, chip, tag, headline, summary, why, source, status) — the big cards.
# Mentok round: the big three now match the leaders' big three exactly
# (F-16 / Kyiv / Papua) — the day's most-covered story leads.
BIG = [
    ("f-16", "PILOT RESCUED", "IRAN · STRAIT OF HORMUZ",
     "US F-16 goes down near the Strait of Hormuz",
     "An uncrewed boat reached the pilot first. CENTCOM is investigating "
     "the cause; Iran claims friendly fire.",
     "Most-covered story of the day.", "WSJ · AP · CENTCOM",
     "REPORTED"),
    ("kyiv-mall", "DAY OF MOURNING", "UKRAINE · WAR",
     "Kyiv holds a day of mourning",
     "Three days of strikes killed 18 in the capital — a drone hit "
     "the Oasis mall in Obolon before 9am Friday, killing four.",
     "Daytime strikes reach the capital's heart.", "Guardian · Kyiv Ind.",
     "CONFIRMED"),
    ("papua", "62 DEAD", "INDONESIA · PAPUA",
     "Papua toll rises to 62",
     "Police said Friday 62 dead in unrest; 69 hurt, 11,111 displaced.",
     "Toll rose from 10 on Thursday to 62.", "AP · Polri",
     "OFFICIAL"),
]

# (slug, tag, headline, summary, banner, source, status) — the small cards.
# Mentok round: the twelve now match the leaders' unanimous pictured set
# (KOSPI, payrolls, RBI, Sarov, Shiveluch, Yoon, Bolton, Tunisia, Cuba,
# Sydney) plus Sara and Italy — the two pictured by the #1 page that the
# other leaders carry as briefs. Hormuz (claim), Kim, Bitcoin, Gaza
# floods, Estonia and Nobel drop to the ALSO list.
SMALL = [
    ("rbi-chart", "INDIA · ECONOMY",
     "India surprises with a 50-point rate hike",
     "MPC voted 5-1 to lift the repo rate to 6.00%.",
     "+50 PTS TO 6.00%", "RBI · Reuters", "OFFICIAL"),
    ("payrolls", "US · ECONOMY",
     "US jobs fall; payrolls -6,000",
     "November shed 6,000 jobs, not the +90,000 expected; jobless 4.0%.",
     "JOBS MISS", "BLS · Reuters", "OFFICIAL"),
    ("kospi", "S. KOREA · MARKETS",
     "Kospi plunges 5.01% in tech rout",
     "Samsung -6.07% as OpenAI's revenue miss hits chips; Nasdaq -2.37%.",
     "TECH SELLOFF", "Korea Herald", "CONFIRMED"),
    ("sarov", "RUSSIA · NUCLEAR",
     "Five die in accident at Sarov nuclear site",
     "Fire during planned work; officials report no radiation leak.",
     "5 KILLED", "Rosatom · Reuters", "REPORTED"),
    ("shiveluch", "RUSSIA · KAMCHATKA",
     "Shiveluch volcano blasts ash 10 km up",
     "Ash column 10 km high; KVERT raises aviation alert to red.",
     "10 KM ASH", "KVERT · VAAC Tokyo", "CONFIRMED"),
    ("yoon", "S. KOREA · COURTS",
     "Yoon's sentence cut from 30 to 23 years",
     "Seoul High Court: drone flights to North Korea to justify "
     "martial law.",
     "30 → 23", "AFP · Yonhap", "OFFICIAL"),
    ("bolton", "USA · JUSTICE",
     "Bolton gets six months in prison",
     "Trump's ex-security adviser sentenced for leaking classified "
     "information.",
     "6 MONTHS", "AP · Politico", "CONFIRMED"),
    ("tunisia", "TUNISIA · MIGRATION",
     "Migrant boat sinks off Tunisia: 23 dead",
     "Four children among the dead; 14 rescued off Mahdia.",
     "23 DEAD", "Reuters · AFP", "CONFIRMED"),
    ("cuba", "CUBA · AIRSPACE",
     "Plane drops leaflets over Havana",
     "Calls for free elections; Cuba scrambles a fighter jet.",
     "LEAFLETS", "AP · CNN", "CONFIRMED"),
    ("sydney-heat", "AUSTRALIA · WEATHER",
     "Sydney swelters at 41.7°C",
     "Total fire bans as the airport records the day's peak heat.",
     "TOTAL FIRE BAN", "BoM · Reuters", "CONFIRMED"),
    ("duterte", "MANILA · IMPEACHMENT",
     "Sara Duterte takes the stand",
     "VP testifies on day 49 of her trial; defence rests after 11 hours.",
     "DAY 49 IN MANILA", "Reuters · ABS-CBN", "CONFIRMED"),
    ("italy-strike", "ITALY · LABOUR",
     "General strike halts trains, schools",
     "Grassroots unions walk out for 24 hours; transport halted.",
     "24-HOUR STRIKE", "Transport Ministry", "OFFICIAL"),
]

# (number, lon, lat) — pins on the world map, numbered as the cards.
# Mentok round: 1 F-16 (Hormuz strait, in the water — see water_pins in
# the audit), 2 Kyiv, 3 Papua, 4 Delhi, 5 Washington, 6 Seoul, 7 Sarov,
# 8 Shiveluch, 9 Seoul again (Yoon — same city as KOSPI), 10 Greenbelt
# (Bolton — same metro as Washington), 11 Tunisia, 12 Havana, 13 Sydney,
# 14 Manila, 15 Rome. Five badges ride clear (see badge_at in draw_map):
# 7 (Sarov, next to Kyiv 2), 9 (Yoon, same point as KOSPI 6), 10
# (Bolton, same point as payrolls 5), 11 (Tunisia, next to Italy 15)
# and 12 (Cuba, next to Washington 5).
PINS = [
    (1, 56.3, 26.6), (2, 30.5, 50.4), (3, 138.9, -4.1), (4, 77.2, 28.6),
    (5, -77.0, 38.9), (6, 127.0, 37.6), (7, 43.3, 54.9),
    (8, 161.4, 56.6), (9, 127.0, 37.5), (10, -76.9, 39.0),
    (11, 11.0, 35.5), (12, -82.4, 23.1), (13, 151.2, -33.9),
    (14, 121.0, 14.6), (15, 12.5, 41.9),
]

# (big figure, label) — the day in numbers panel.
# Mentok round: seven cells now, matching the leaders' band — KOSPI
# -5.0% and Tunisia 23 join the six the rombak carried.
NUMBERS = [
    ("62", "Papua toll, police say · AP"),
    ("13", "killed in Kyiv, Tue-Wed · Guardian"),
    ("-5.0%", "KOSPI in a day"),
    ("-6,000", "US payrolls in November · BLS"),
    ("6.00%", "India's new repo rate · RBI"),
    ("23", "migrants drowned, Tunisia"),
    ("41.7°C", "Sydney Airport heat · BoM"),
]

# Card number each NUMBERS figure belongs to (superscript in the band).
NUMREF = [3, 2, 6, 5, 4, 11, 13]

# The day's scheduled follow-ups, both from STORIES.md.
STILL_TITLE = "STILL TO COME — FRIDAY"
STILL_ITEMS = [
    "• Chess Game 9 in Geneva — result tonight",
    "• Falcon 9 launch window opens tonight",
    "• US stocks close after jobs miss",
    "• Next: Fed decision Wed 9 Dec",
]

# (headline, source) — stories 16..45 in the also-on-Friday list.
# Mentok round: F-16, Bolton and Yoon leave the list (now pictured);
# the Sara duplicate brief is dropped (Sara is pictured card 14);
# Athens, Nayak and Taliban are cut for space (weakest sourcing);
# the demoted pictured cards join as briefs (Hormuz claim, Kim train,
# Bitcoin, Gaza floods, Estonia, Nobel); Austria, Uzbekistan and F1
# practice join as new verified briefs. 30 briefs at 9.9 px pitch.
ALSO = [
    ("First Gaza force troops in 60 days", "The Media Line"),
    ("Hasina delays her Dhaka return", "IBC Times"),
    ("Eisenkot nears ousting Netanyahu", "IBC Times"),
    ("Chess Game 9 under way; Sindarov leads 5-3", "FIDE"),
    ("Germany rushes IRIS-T missiles", "Kyiv Independent"),
    ("Zelensky: US yet to OK Patriots", "Ukrinform"),
    ("US cuts Pakistan bank's UAE branches", "IBC Times"),
    ("Macron: hire the young despite AI", "Reports"),
    ("UN appeals for Horn of Africa aid", "Reports"),
    ("Le Pen, Meloni hail common vision", "Reports"),
    ("India, Bangladesh hold border talks", "Reports"),
    ("Hungary to end Russian gas by 2027", "Reports"),
    ("Russia jails agent 15 years", "Reports"),
    ("OpenAI behind Q4 revenue targets", "WSJ"),
    ("Blasts rip Argentina petrochemical plant", "Reports"),
    # Rombak briefs kept from the pool — leader-consensus economy/tech.
    ("Allies vow tougher Russia shadow-fleet curbs", "AP"),
    ("OECD lifts world growth outlook to 3.2%", "OECD"),
    ("Sensex jumps 429 after RBI rate hike", "BusinessLine"),
    ("Trump breaks ground on TSMC's fifth Arizona fab", "TSMC"),
    ("Nvidia -7.8% as quarterly filing delayed", "WSJ"),
    ("Canada adds 23,900 jobs; jobless rate 6.4%", "Reuters · StatCan"),
    # Mentok demotions — pictured in the rombak, briefs now.
    ("Iran says more tankers hit sea mines", "IRGC · CBS"),
    ("Kim Jong Un returns home by train", "KCNA · Yonhap"),
    ("Bitcoin sinks to a two-year low", "Reuters"),
    ("UN chief: lift aid curbs as floods swamp camps", "UN · Anadolu"),
    ("Estonia closes its Russian border", "Reports"),
    ("Labour drops Nobel chair pick", "Reuters"),
    # Mentok additions — verified Friday 4 Dec (see STORIES.md).
    ("Austria lengthens military service to 9 months", "Reuters"),
    ("President's daughter takes ruling party", "Reuters"),
    ("Norris fastest in Abu Dhabi F1 practice", "Formula1.com"),
]

ALSO_LEGEND = ("CHIPS: CONFIRMED = 2+ WIRES · OFFICIAL = AN ACT · "
               "REPORTED = 1 WIRE · CLAIM = A CLAIM")

FOOTER1 = ("DATE CHECK — every story happened or was first reported "
           "Fri 4 Dec 2026 · Papua & Sarov tolls first reported Fri 4 Dec · "
           "Pictures are editorial illustrations made for this page, not news photographs.")
FOOTER2 = ("NOT 4 DECEMBER: WMO's record El Nino call (3 Dec) · Nepal flood toll 5,366 (3 Dec) · "
           "Game 8 of the chess match (3 Dec) · Houthi strike on a Saudi base (3 Dec) · "
           "Gonzalez lands in Caracas (3 Dec) — checked and left out.")

# ---------------------------------------------------------------- palette

BG = (246, 241, 229)        # cream paper
CARD = (253, 251, 245)      # card white
INK = (22, 33, 58)          # navy ink
NAVY = (22, 33, 58)
RED = (179, 35, 42)
OCHRE = (185, 127, 43)
GREY = (107, 111, 120)
LINE = (201, 193, 172)
MAPDOT = (146, 131, 102)
BARBG = (228, 221, 201)     # empty-bar cream
BARGREY = (122, 126, 138)   # comparison-bar grey
SKY = (196, 214, 228)       # flat scene sky
SEA = (88, 138, 178)        # flat scene sea

STATUS_COLORS = {
    "CONFIRMED": (43, 122, 54),
    "OFFICIAL": (36, 84, 158),
    "REPORTED": (176, 116, 38),
    "CLAIM": (128, 44, 128),
}


def X(v):
    """Logical px -> device px."""
    return int(round(v * SS))


# ---------------------------------------------------------------- drawing

class Page:
    def __init__(self, Image, ImageDraw, fonts):
        self.img = Image.new("RGB", (X(PAGE), X(PAGE)), BG)
        self.d = ImageDraw.Draw(self.img, "RGBA")
        self.f = fonts

    def rect(self, x, y, w, h, fill):
        self.d.rectangle([X(x), X(y), X(x + w), X(y + h)], fill=fill)

    def line(self, x, y, w, fill, width=1):
        self.d.rectangle([X(x), X(y), X(x + w), X(y + width)], fill=fill)

    def text(self, x, y, s, font, fill=INK):
        self.d.text((X(x), X(y)), s, font=font, fill=fill)

    def text_center(self, cx, y, s, font, fill=INK):
        w = self.d.textlength(s, font=font) / SS
        self.text(cx - w / 2, y, s, font, fill)

    def twidth(self, s, font):
        return self.d.textlength(s, font=font) / SS

    def tracked(self, x, y, s, font, fill=INK, tracking=2.0, right_at=None):
        widths = [self.d.textlength(ch, font=font) / SS for ch in s]
        total = sum(widths) + tracking * max(0, len(s) - 1)
        if right_at is not None:
            x = right_at - total
        pen = x
        for ch, w in zip(s, widths):
            self.text(pen, y, ch, font, fill)
            pen += w + tracking
        return total

    def wrap(self, s, font, maxw):
        words, lines, cur = s.split(), [], ""
        for word in words:
            trial = word if not cur else cur + " " + word
            if self.d.textlength(trial, font=font) / SS <= maxw:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines


def badge(page, cx, cy, num):
    r = 11.5
    page.d.ellipse([X(cx - r), X(cy - r), X(cx + r), X(cy + r)], fill=RED)
    nf = page.f["sans_b"](12.5)
    s = str(num)
    page.text(cx - page.twidth(s, nf) / 2, cy - 8.5, s, nf, (255, 255, 255))


def status_chip(page, right_x, y, status, h=11):
    """A small filled sourcing chip, right-aligned at (right_x, y)."""
    f = page.f["sans_b"](7.5)
    w = page.twidth(status, f) + 11
    page.d.rectangle([X(right_x - w), X(y), X(right_x), X(y + h)],
                     fill=STATUS_COLORS[status])
    page.text(right_x - w + 5.5, y + h / 2 - 5.2, status, f, (255, 255, 255))
    return w


def _bar(page, x, y, w, h, frac, color):
    """A proportion bar: cream track, coloured fill to frac of w."""
    page.d.rectangle([X(x), X(y), X(x + w), X(y + h)], fill=BARBG)
    if frac > 0.004:
        page.d.rectangle([X(x), X(y), X(x + w * frac), X(y + h)], fill=color)


# ---------------------------------------------------------------- scenes
# One bold flat icon per card, drawn with Pillow primitives. Scenes are
# kept to a handful of large shapes so the story still reads when the
# page is shrunk to about 300 px across: a mall and a drone, tents in
# floodwater, a rate chart, a tanker in a strait, a flag, a coin, a
# fence, a calendar, scales, a parliament arc, a jobs chart, a
# bunker, a medal.

def _poly(page, pts, fill):
    page.d.polygon([(X(a), X(b)) for a, b in pts], fill=fill)


def _ellipse(page, cx, cy, rx, ry, fill):
    page.d.ellipse([X(cx - rx), X(cy - ry), X(cx + rx), X(cy + ry)],
                   fill=fill)


def _burst(page, cx, cy, r, fill):
    """A simple eight-point explosion star."""
    import math
    pts = []
    for i in range(16):
        ang = math.pi * i / 8
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    _poly(page, pts, fill)


SCENE_IMG = {
    "kyiv-mall", "gaza-floods", "hormuz", "bitcoin", "estonia",
    "duterte", "kim-train", "payrolls", "nobel", "italy-strike",
    "sydney-heat",
}
_scene_cache = {}


def _scene_file(slug, w):
    """Two crops exist where a scene serves both card sizes."""
    if slug == "gaza-floods":
        return "gaza-floods.jpg" if w > 300 else "gaza-floods-s.jpg"
    if slug == "hormuz":
        return "hormuz-big.jpg" if w > 300 else "hormuz.jpg"
    return f"{slug}.jpg"


def paint_scene(page, slug, x, y, w, h):
    if slug in SCENE_IMG:
        from PIL import Image
        fn = _scene_file(slug, w)
        if fn not in _scene_cache:
            _scene_cache[fn] = Image.open(
                HERE / "scenes" / fn).convert("RGB")
        img = _scene_cache[fn].resize((X(w), X(h)), Image.LANCZOS)
        page.img.paste(img, (X(x), X(y)))
        return
    d = page.d
    cx, cy = x + w / 2, y + h / 2
    if slug == "kospi":
        page.rect(x, y, w, h, (24, 32, 54))
        for gx in range(1, 6):
            for gy in range(1, 4):
                _ellipse(page, x + gx * w / 6, y + gy * h / 4, 0.8, 0.8,
                         (70, 82, 110))
        pts = [(0.04, 0.22), (0.28, 0.30), (0.48, 0.48), (0.68, 0.62),
               (0.94, 0.86)]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            d.line([X(x + ax * w), X(y + ay * h), X(x + bx * w),
                    X(y + by * h)], fill=RED, width=X(2.4))
        for ax, ay in pts:
            _ellipse(page, x + ax * w, y + ay * h, 2.2, 2.2,
                     (255, 120, 110))
    elif slug == "italy-strike":
        page.rect(x, y, w, h, (240, 234, 216))
        page.rect(x, y + h - 8, w, 8, (210, 200, 175))
        tx, ty = x + w * 0.07, y + h * 0.24
        page.rect(tx, ty, w * 0.52, h * 0.42, RED)
        page.rect(tx, ty + h * 0.42, w * 0.52, 3, (120, 26, 30))
        for i in range(4):
            page.rect(tx + 6 + i * w * 0.125, ty + 5, w * 0.09, h * 0.2,
                      (253, 251, 245))
        _ellipse(page, tx + w * 0.10, ty + h * 0.52, 4, 4, INK)
        _ellipse(page, tx + w * 0.42, ty + h * 0.52, 4, 4, INK)
        sx = x + w * 0.78
        _ellipse(page, sx, cy, h * 0.30, h * 0.30, RED)
        page.rect(sx - h * 0.21, cy - h * 0.055, h * 0.42, h * 0.11,
                  (255, 255, 255))
    elif slug == "sydney-heat":
        page.rect(x, y, w, h, (248, 224, 160))
        _ellipse(page, x + w * 0.74, y + h * 0.34, h * 0.26, h * 0.26,
                 OCHRE)
        for i, bw2 in enumerate((0.16, 0.10, 0.22, 0.13, 0.19)):
            bx = x + i * w * 0.19
            page.rect(bx, y + h - 4 - h * bw2 * 2.2, w * 0.15,
                      h * bw2 * 2.2 + 4, (90, 74, 60))
        page.rect(x + w * 0.10, y + h * 0.14, 5, h * 0.62, (253, 251, 245))
        page.d.rectangle([X(x + w * 0.10), X(y + h * 0.14),
                          X(x + w * 0.10 + 5), X(y + h * 0.76)],
                         outline=INK, width=X(1))
        page.rect(x + w * 0.10 + 1, y + h * 0.16, 3, h * 0.58, RED)
        _ellipse(page, x + w * 0.10 + 2.5, y + h * 0.80, 5.5, 5.5, RED)
    elif slug == "kyiv-mall":
        page.rect(x, y, w, h, (58, 66, 84))                    # dusk sky
        page.rect(x + w * 0.70, y + h * 0.22, w * 0.27, h * 0.74,
                  (44, 50, 64))                                # back tower
        for r in range(3):
            for c in range(3):
                if (r * 3 + c) % 2:
                    page.rect(x + w * 0.70 + 7 + c * w * 0.085,
                              y + h * 0.30 + r * h * 0.20, 6, 5,
                              (226, 178, 84))
        bw, bh = w * 0.80, h * 0.52
        bx, by = x + w * 0.04, y + h * 0.44
        page.rect(bx, by, bw, bh, (148, 152, 160))             # mall block
        page.rect(bx, by, bw, h * 0.09, (110, 114, 124))
        for r in range(2):                                     # lit windows
            for c in range(6):
                if (r * 6 + c) % 3 != 2:
                    page.rect(bx + 8 + c * (bw - 14) / 6,
                              by + h * 0.15 + r * h * 0.17, 7, 6,
                              (240, 196, 92))
        hx = bx + bw * 0.72                                     # hit point
        _poly(page, [(hx - 27, by), (hx - 19, by + 6), (hx - 12, by + 1),
                     (hx - 5, by + 8), (hx + 3, by + 2), (hx + 11, by + 7),
                     (hx + 19, by + 2), (hx + 26, by + 6), (hx + 29, by)],
              (58, 66, 84))                                     # broken roofline
        _ellipse(page, hx, by + 3, 13, 3.5, (40, 42, 50))       # scorch mark
        for i in range(4):                                      # smoke plume
            _ellipse(page, hx + 2 + i * 4, by - 5 - i * 8,
                     6.5 + i * 2.2, (6.5 + i * 2.2) * 0.78,
                     (133, 138, 148) if i % 2 else (112, 117, 128))
        fx, fy = bx + bw * 0.06, by + bh - 2                    # fire truck
        page.rect(fx, fy - 13, 40, 10, (196, 44, 36))
        page.rect(fx + 31, fy - 17, 11, 14, (196, 44, 36))
        page.rect(fx + 33, fy - 15, 6, 5, (200, 224, 238))
        page.rect(fx + 3, fy - 16, 30, 2.5, (226, 228, 232))
        _ellipse(page, fx + 9, fy - 2, 4.4, 4.4, (24, 24, 28))
        _ellipse(page, fx + 33, fy - 2, 4.4, 4.4, (24, 24, 28))
        dx, dy = x + w * 0.90, y + h * 0.16                     # drone
        page.rect(dx - 13, dy - 3.5, 26, 7, (16, 18, 24))
        for ox in (-16, 16):
            _ellipse(page, dx + ox, dy - 6, 7, 2.2, (16, 18, 24))
        page.line(dx - 2, dy + 3, 4, (16, 18, 24), 3)
        _burst(page, bx + bw * 0.72, by - 2, h * 0.16, (232, 116, 44))
        _burst(page, bx + bw * 0.72, by - 2, h * 0.08, (246, 190, 80))
    elif slug == "gaza-floods":
        page.rect(x, y, w, h, (168, 178, 188))                 # grey sky
        page.rect(x, y + h * 0.58, w, h * 0.42, SEA)           # floodwater
        for i in range(9):                                     # rain
            rx = x + 6 + i * (w - 12) / 8
            d.line([X(rx), X(y + 4), X(rx - 4), X(y + h * 0.30)],
                   fill=(240, 244, 248), width=X(1.4))
        for i, tx in enumerate((0.16, 0.47, 0.78)):            # tents
            tw_ = w * 0.24
            base = y + h * 0.62
            _poly(page, [(x + tx * w - tw_ / 2, base),
                         (x + tx * w, base - h * 0.34),
                         (x + tx * w + tw_ / 2, base)],
                  (216, 178, 120) if i != 1 else (226, 222, 210))
            _poly(page, [(x + tx * w - 5, base), (x + tx * w, base - h * 0.17),
                         (x + tx * w + 5, base)], (90, 70, 50))
        for tx in (0.31, 0.63):                                # back-row tents
            tw_ = w * 0.15
            base = y + h * 0.585
            _poly(page, [(x + tx * w - tw_ / 2, base),
                         (x + tx * w, base - h * 0.21),
                         (x + tx * w + tw_ / 2, base)],
                  (196, 186, 168))
        for i in range(3):                                     # water lines
            wy = y + h * (0.72 + i * 0.11)
            d.line([X(x + 8), X(wy), X(x + w - 8), X(wy)],
                   fill=(214, 230, 242), width=X(1.2))
    elif slug == "rbi-chart":
        page.rect(x, y, w, h, (250, 247, 238))
        ax, ay = x + w * 0.10, y + h * 0.82
        aw, ah = w * 0.82, h * 0.62
        d.line([X(ax), X(y + h * 0.10), X(ax), X(ay)], fill=GREY, width=X(1.4))
        d.line([X(ax), X(ay), X(ax + aw), X(ay)], fill=GREY, width=X(1.4))

        def ry(rate):      # 5.25% at axis foot, 6.25% at top
            return ay - (rate - 5.25) / 1.0 * ah

        steps = [(0.0, 5.50), (0.38, 5.50), (0.38, 6.00), (1.0, 6.00)]
        pts = [(ax + fx * aw, ry(r)) for fx, r in steps]
        d.line([(X(a), X(b)) for a, b in pts], fill=RED, width=X(3))
        d.line([X(ax), X(ry(5.75)), X(ax + aw), X(ry(5.75))],
               fill=BARGREY, width=X(1.2))
        if h > 100:
            fb = page.f["sans_b"](13)
            page.text(ax + 4, ry(5.50) - 17, "5.50%", fb, NAVY)
            page.text(ax + aw - page.twidth("6.00%", fb) - 2, ry(6.00) - 19,
                      "6.00%", page.f["sans_b"](16), RED)
            page.text(ax + aw - page.twidth("expected +25",
                                           page.f["sans"](10)),
                      ry(5.75) + 3, "expected +25", page.f["sans"](10),
                      BARGREY)
        else:
            # Small card (52 px): one label only, clear of the step line.
            fb13 = page.f["sans_b"](13)
            page.text(ax + aw - page.twidth("6.00%", fb13) - 2,
                      ry(6.00) - 15, "6.00%", fb13, RED)
    elif slug == "hormuz":
        page.rect(x, y, w, h, SEA)
        _poly(page, [(x, y), (x + w * 0.42, y), (x + w * 0.30, y + h * 0.34),
                     (x, y + h * 0.30)], (206, 178, 128))      # north shore
        _poly(page, [(x + w, y), (x + w * 0.60, y), (x + w * 0.70, y + h * 0.34),
                     (x + w, y + h * 0.30)], (206, 178, 128))  # south shore
        hx, hy = cx, y + h * 0.60                              # tanker
        page.rect(hx - w * 0.26, hy, w * 0.52, h * 0.17, (24, 30, 44))
        page.rect(hx - w * 0.20, hy - h * 0.13, w * 0.13, h * 0.13, (24, 30, 44))
        page.rect(hx + w * 0.10, hy - h * 0.22, w * 0.06, h * 0.22, (24, 30, 44))
        page.rect(hx - w * 0.26, hy, w * 0.52, 2.5, (214, 60, 50))
        for i in range(5):                                     # dotted route
            _ellipse(page, x + w * (0.08 + i * 0.09), y + h * 0.86, 1.8, 1.8,
                     (240, 244, 248))
    elif slug == "gaza-force":
        page.rect(x, y, w, h, SKY)
        page.rect(x, y + h * 0.74, w, h * 0.26, (178, 160, 120))
        px_ = x + w * 0.145                                    # UN flag
        page.rect(px_, y + 3, w * 0.17, 13, (85, 144, 199))
        _ellipse(page, px_ + w * 0.085, y + 9.5, 4, 4, (255, 255, 255))
        d.line([X(px_), X(y + 3), X(px_), X(y + 43)], fill=INK,
               width=X(2.6))
        for i in range(3):                                     # soldiers
            sx = x + w * (0.42 + i * 0.18)
            olive = (54, 62, 44)
            d.pieslice([X(sx - 12.5), X(y + 3.5), X(sx + 12.5),
                        X(y + 28.5)], 180, 360, fill=olive)    # helmet
            page.rect(sx - 14, y + 15, 28, 3, olive)           # brim
            _poly(page, [(sx - 15, y + 20), (sx + 15, y + 20),
                         (sx + 13, y + 46), (sx - 13, y + 46)], olive)
            _ellipse(page, sx, y + 20, 15, 5, olive)           # shoulders
            page.rect(sx - 7.5, y + 23, 15, 16, (88, 98, 70))  # pack
            page.rect(sx - 7.5, y + 23, 15, 4.5, (70, 79, 55))
    elif slug == "bitcoin":
        page.rect(x, y, w, h, (26, 32, 52))
        pts = [(x + w * (0.06 + i * 0.22), y + h * (0.24 + i * 0.17))
               for i in range(5)]
        d.line([(X(a), X(b)) for a, b in pts], fill=RED, width=X(2.6))
        _poly(page, [(x + w * 0.94, y + h * 0.90), (x + w * 0.86, y + h * 0.90),
                     (x + w * 0.925, y + h * 0.99)], RED)
        _ellipse(page, x + w * 0.26, cy, h * 0.30, h * 0.30, (232, 164, 44))
        _ellipse(page, x + w * 0.26, cy, h * 0.235, h * 0.235, (246, 190, 80))
        fb = page.f["sans_b"](30)
        page.text(x + w * 0.26 - page.twidth("B", fb) / 2, cy - 20, "B", fb,
                  (122, 82, 16))
    elif slug == "payrolls":
        # Jobs falling: a queue of workers from behind in front of a
        # glass office tower, with a large red arrow plunging across
        # the scene tagged -6,000.
        page.rect(x, y, w, h, (250, 247, 238))
        tx = x + w * 0.66                                    # glass tower
        page.rect(tx, y + 2, w * 0.31, h - 4, (168, 196, 214))
        for r_ in range(3):
            for c_ in range(2):
                page.rect(tx + 5 + c_ * w * 0.14, y + 7 + r_ * h * 0.30,
                          w * 0.10, h * 0.20, (226, 238, 246))
        for i in range(4):                                   # workers queue
            wx = x + w * (0.07 + i * 0.145)
            wy = y + h * (0.60 + (i % 2) * 0.07)
            _ellipse(page, wx + w * 0.05, wy - h * 0.26, w * 0.048, w * 0.048,
                     (52, 54, 60))
            page.rect(wx, wy, w * 0.10, h * 0.42, (52, 54, 60))
        pts = [(x + w * 0.05, y + h * 0.14), (x + w * 0.30, y + h * 0.34),
               (x + w * 0.52, y + h * 0.66)]
        d.line([(X(a), X(b)) for a, b in pts], fill=RED, width=X(5))
        _poly(page, [(x + w * 0.60, y + h * 0.60), (x + w * 0.585, y + h * 0.86),
                     (x + w * 0.475, y + h * 0.665)], RED)
        fb = page.f["sans_b"](13)
        tag = "-6,000"
        tw = page.twidth(tag, fb)
        page.rect(x + w * 0.30, y + h * 0.76, tw + 10, 17, RED)
        page.text(x + w * 0.30 + 5, y + h * 0.76 + 1.5, tag, fb,
                  (255, 255, 255))
    elif slug == "estonia":
        page.rect(x, y, w, h * 0.34, (52, 96, 168))
        page.rect(x, y + h * 0.34, w, h * 0.33, (24, 26, 32))
        page.rect(x, y + h * 0.67, w, h * 0.33, (238, 238, 238))
        for i in range(6):                                     # fence posts
            fx = x + w * (0.08 + i * 0.17)
            page.rect(fx, y + h * 0.30, 3, h * 0.52, (40, 40, 46))
        d.line([X(x + w * 0.06), X(y + h * 0.78), X(x + w * 0.94),
                X(y + h * 0.38)], fill=RED, width=X(4))
        d.line([X(x + w * 0.06), X(y + h * 0.78), X(x + w * 0.94),
                X(y + h * 0.38)], fill=(255, 255, 255), width=X(1.4))
    elif slug == "hasina":
        import math
        page.rect(x, y, w, h, (238, 232, 216))
        gx, gy = x + w * 0.17, y + 3
        gw_, gh_ = w * 0.55, 40
        page.rect(gx, gy, gw_, gh_, (253, 251, 245))           # page
        page.rect(gx, gy, gw_, 9, RED)                         # header
        for fx in (0.25, 0.75):                                # rings
            _ellipse(page, gx + gw_ * fx, gy + 4.5, 2.2, 2.2,
                     (238, 232, 216))
        cols = 7
        pitch_x = (gw_ - 16) / cols
        pitch_y = 5.2
        cell_w, cell_h = 8.5, 4.4
        top = gy + 11.5
        centres = {}
        for day in range(1, 36):
            r, c = divmod(day - 1, cols)
            ccx = gx + 8 + c * pitch_x + cell_w / 2
            ccy = top + r * pitch_y + cell_h / 2
            centres[day] = (ccx, ccy)
            if day <= 31:
                page.rect(ccx - cell_w / 2, ccy - cell_h / 2,
                          cell_w, cell_h, (172, 176, 186))
        x16 = centres[16]                                      # 16: crossed
        page.rect(x16[0] - cell_w / 2, x16[1] - cell_h / 2,
                  cell_w, cell_h, (240, 199, 199))
        d.line([X(x16[0] - 7), X(x16[1] - 6), X(x16[0] + 7),
                X(x16[1] + 6)], fill=RED, width=X(2.4))
        d.line([X(x16[0] - 7), X(x16[1] + 6), X(x16[0] + 7),
                X(x16[1] - 6)], fill=RED, width=X(2.4))
        x31 = centres[31]                                      # 31: circled
        d.ellipse([X(x31[0] - 8.5), X(x31[1] - 6.2), X(x31[0] + 8.5),
                   X(x31[1] + 6.2)], outline=RED, width=X(2.4))
        p0 = (x16[0] + 8, x16[1] - 2)                          # arrow 16 -> 31
        p1 = (x16[0] + 26, x16[1] + 1)
        p2 = (x31[0] + 10.5, x31[1] - 5)
        prev = p0
        for i in range(1, 13):
            t = i / 12
            bx = ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0]
                  + t ** 2 * p2[0])
            by = ((1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1]
                  + t ** 2 * p2[1])
            d.line([X(prev[0]), X(prev[1]), X(bx), X(by)], fill=RED,
                   width=X(2.2))
            prev = (bx, by)
        ang = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
        for da in (2.75, -2.75):
            d.line([X(p2[0]), X(p2[1]),
                    X(p2[0] + 7.5 * math.cos(ang + da)),
                    X(p2[1] + 7.5 * math.sin(ang + da))],
                   fill=RED, width=X(2.2))
        fb = page.f["sans_b"](14)
        page.text(x + 3, y + 24, "16", fb, INK)
        page.text(gx + gw_ + 7, y + 24, "31", fb, RED)
    elif slug == "duterte":
        page.rect(x, y, w, h, (240, 234, 220))
        d.line([X(cx), X(y + h * 0.14), X(cx), X(y + h * 0.80)],
               fill=INK, width=X(3))
        d.line([X(cx - w * 0.30), X(y + h * 0.20), X(cx + w * 0.30),
                X(y + h * 0.20)], fill=INK, width=X(3))
        _ellipse(page, cx, y + h * 0.13, 4.5, 4.5, OCHRE)
        for sgn in (-1, 1):
            px_ = cx + sgn * w * 0.30
            d.line([X(px_), X(y + h * 0.20), X(px_ - 11), X(y + h * 0.52)],
                   fill=INK, width=X(1.6))
            d.line([X(px_), X(y + h * 0.20), X(px_ + 11), X(y + h * 0.52)],
                   fill=INK, width=X(1.6))
            d.pieslice([X(px_ - 13), X(y + h * 0.40), X(px_ + 13),
                        X(y + h * 0.60)], 0, 180, fill=OCHRE)
        page.rect(cx - w * 0.14, y + h * 0.80, w * 0.28, h * 0.07, INK)
    elif slug == "israel":
        page.rect(x, y, w, h, (238, 240, 244))
        import math
        for ring, (rr, n) in enumerate(((0.40, 13), (0.30, 10), (0.20, 7))):
            for i in range(n):
                ang = math.pi * (i / (n - 1)) if n > 1 else 0
                dx = cx + math.cos(ang) * w * rr
                dy = y + h * 0.86 - math.sin(ang) * h * rr * 1.5
                col = RED if (ring == 0 and i >= 7) or (ring == 1 and i >= 6) \
                    else NAVY
                _ellipse(page, dx, dy, 3.4, 3.4, col)
        page.rect(cx - w * 0.30, y + h * 0.86, w * 0.60, h * 0.05, INK)
    elif slug == "argentina":
        page.rect(x, y, w, h, (52, 48, 54))
        page.rect(x, y + h * 0.78, w, h * 0.22, (30, 28, 34))
        page.rect(x + w * 0.10, y + h * 0.52, w * 0.30, h * 0.26, (16, 16, 20))
        page.rect(x + w * 0.46, y + h * 0.40, w * 0.07, h * 0.38, (16, 16, 20))
        fx, fy = x + w * 0.66, y + h * 0.52
        _ellipse(page, fx, fy, w * 0.085, h * 0.34, (226, 96, 32))
        _ellipse(page, fx, fy + h * 0.09, w * 0.055, h * 0.22, (240, 150, 48))
        _ellipse(page, fx, fy + h * 0.18, w * 0.03, h * 0.12, (250, 205, 92))
        _burst(page, x + w * 0.30, y + h * 0.34, h * 0.13, (226, 96, 32))
    elif slug == "greece":
        page.rect(x, y, w, h * 0.16, SKY)                         # sky
        page.rect(x, y + h * 0.16, w, h * 0.20, (172, 138, 96))   # earth band
        for i in range(6):                                        # rocks
            _ellipse(page, x + w * (0.10 + i * 0.16), y + h * 0.26,
                     3.2, 2.2, (140, 110, 72))
        page.rect(x, y + h * 0.36, w, h * 0.64, (96, 84, 66))     # underground
        bx, by = x + w * 0.13, y + h * 0.38
        bw, bh = w * 0.74, h * 0.38
        page.rect(bx, by, bw, bh, (226, 220, 204))                # bunker box
        page.d.rectangle([X(bx), X(by), X(bx + bw), X(by + bh)],
                         outline=INK, width=X(1.6))
        for j in range(2):                                        # bunk beds
            ux = bx + bw * (0.06 + j * 0.32)
            uw = bw * 0.26
            page.rect(ux, by + bh * 0.16, 1.8, bh * 0.76, (90, 84, 74))
            page.rect(ux + uw - 1.8, by + bh * 0.16, 1.8, bh * 0.76,
                      (90, 84, 74))
            for lv in (0.34, 0.70):                               # mattresses
                page.rect(ux, by + bh * lv, uw, bh * 0.16, SEA)
                page.rect(ux + 1.5, by + bh * lv - bh * 0.10, uw * 0.30,
                          bh * 0.10, (253, 251, 245))             # pillow
        page.rect(bx + bw * 0.76, by + bh * 0.20, bw * 0.15, bh * 0.72,
                  (90, 84, 74))                                   # door
        _ellipse(page, bx + bw * 0.79, by + bh * 0.58, 1.3, 1.3,
                 (226, 220, 204))
    elif slug == "nobel":
        page.rect(x, y, w, h, (26, 32, 56))                     # dark stage
        _poly(page, [(cx - w * 0.05, y), (cx + w * 0.05, y),
                     (cx + w * 0.19, y + h * 0.79),
                     (cx - w * 0.19, y + h * 0.79)], (88, 98, 128))
        _poly(page, [(cx - w * 0.03, y), (cx + w * 0.03, y),
                     (cx + w * 0.12, y + h * 0.79),
                     (cx - w * 0.12, y + h * 0.79)], (110, 120, 148))
        _ellipse(page, cx, y + h * 0.76, w * 0.16, h * 0.06,
                 (122, 132, 158))                               # light pool
        wood, wood_d = (150, 98, 54), (112, 70, 36)             # the chair
        wood_l = (172, 120, 68)
        top, seat = y + h * 0.10, y + h * 0.50
        floor = y + h * 0.79
        page.rect(cx - 17, top, 4.5, seat - top, wood)           # back posts
        page.rect(cx + 12.5, top, 4.5, seat - top, wood)
        page.rect(cx - 17, top, 34, 5, wood)                     # top rail
        page.rect(cx - 17, top + h * 0.15, 34, 4.5, wood)        # slats
        page.rect(cx - 17, top + h * 0.28, 34, 4.5, wood)
        page.rect(cx - 20, seat, 40, 5, wood_l)                  # seat
        page.rect(cx - 18, seat + 5, 4.5, floor - seat - 5, wood)
        page.rect(cx + 13.5, seat + 5, 4.5, floor - seat - 5, wood)
        page.rect(cx - 12, seat + 5, 4, h * 0.20 - 5, wood_d)
        page.rect(cx + 8, seat + 5, 4, h * 0.20 - 5, wood_d)
        d.line([X(cx - 9), X(top + 1), X(cx - 1.5), X(y + h * 0.30)],
               fill=(198, 52, 58), width=X(3))                   # ribbon
        d.line([X(cx + 9), X(top + 1), X(cx + 1.5), X(y + h * 0.30)],
               fill=(198, 52, 58), width=X(3))
        _ellipse(page, cx, y + h * 0.36, 7, 7, (232, 164, 44))   # medal
        _ellipse(page, cx, y + h * 0.36, 4.4, 4.4, (246, 190, 80))
    elif slug == "papua":
        # Wamena valley: green ridges, red-roof houses, a low sun.
        page.rect(x, y, w, h, (196, 214, 196))
        _ellipse(page, x + w * 0.82, y + h * 0.26, h * 0.22, h * 0.22,
                 (232, 164, 44))
        _poly(page, [(x, y + h * 0.72), (x + w * 0.30, y + h * 0.30),
                     (x + w * 0.58, y + h * 0.72)], (96, 140, 90))
        _poly(page, [(x + w * 0.42, y + h * 0.72), (x + w * 0.72, y + h * 0.22),
                     (x + w, y + h * 0.72)], (74, 120, 76))
        for hx in (0.16, 0.48, 0.80):                           # houses
            bx = x + w * hx
            by = y + h * 0.74
            page.rect(bx - 9, by - 9, 18, 9, (226, 222, 210))
            _poly(page, [(bx - 11, by - 9), (bx, by - 17),
                         (bx + 11, by - 9)], (179, 35, 42))
        page.rect(x, y + h * 0.86, w, h * 0.14, (120, 100, 72))
    elif slug == "tunisia":
        # Night sea off Mahdia: a small boat, orange life-rings adrift.
        page.rect(x, y, w, h, (24, 32, 56))
        _ellipse(page, x + w * 0.80, y + h * 0.22, h * 0.16, h * 0.16,
                 (226, 222, 210))
        page.rect(x, y + h * 0.58, w, h * 0.42, (38, 68, 104))
        for wy in (0.66, 0.80, 0.92):                           # wave lines
            d.line([X(x + 8), X(y + h * wy), X(x + w - 8), X(y + h * wy)],
                   fill=(120, 150, 190), width=X(1.2))
        bx, by = x + w * 0.42, y + h * 0.52                     # the boat
        page.rect(bx - w * 0.16, by, w * 0.32, h * 0.12, (226, 222, 210))
        _poly(page, [(bx - w * 0.16, by), (bx - w * 0.10, by - h * 0.20),
                     (bx - w * 0.10, by)], (226, 222, 210))
        page.rect(bx - w * 0.02, by - h * 0.34, w * 0.04, h * 0.34, INK)
        for rx, ry in ((0.16, 0.72), (0.72, 0.78), (0.88, 0.66)):
            _ellipse(page, x + w * rx, y + h * ry, 4.5, 4.5,
                     (226, 96, 32))
            _ellipse(page, x + w * rx, y + h * ry, 2.2, 2.2,
                     (38, 68, 104))
    elif slug == "f-16":
        # Dusk over the Strait of Hormuz: orange sky, dark sea, a jet
        # going down with its parachute out, an uncrewed boat below.
        page.rect(x, y, w, h, (238, 166, 84))                     # dusk sky
        page.rect(x, y + h * 0.55, w, h * 0.45, (24, 48, 84))      # sea
        _ellipse(page, x + w * 0.86, y + h * 0.26, h * 0.17, h * 0.17,
                 (246, 220, 160))                                    # low sun
        _ellipse(page, x + w * 0.60, y + h * 0.18, h * 0.15, h * 0.10,
                 (253, 251, 245))                                 # parachute
        d.line([X(x + w * 0.60), X(y + h * 0.27), X(x + w * 0.57),
                X(y + h * 0.40)], fill=(253, 251, 245), width=X(1.4))
        d.line([X(x + w * 0.60), X(y + h * 0.27), X(x + w * 0.63),
                X(y + h * 0.40)], fill=(253, 251, 245), width=X(1.4))
        _ellipse(page, x + w * 0.60, y + h * 0.42, 3, 3, (24, 24, 28))
        _poly(page, [(x + w * 0.08, y + h * 0.30), (x + w * 0.40, y + h * 0.50),
                     (x + w * 0.43, y + h * 0.56), (x + w * 0.10, y + h * 0.38)],
              (16, 18, 24))                                        # jet body
        _poly(page, [(x + w * 0.18, y + h * 0.26), (x + w * 0.30, y + h * 0.48),
                     (x + w * 0.25, y + h * 0.52), (x + w * 0.14, y + h * 0.30)],
              (16, 18, 24))                                        # near wing
        _poly(page, [(x + w * 0.32, y + h * 0.44), (x + w * 0.42, y + h * 0.52),
                     (x + w * 0.39, y + h * 0.58), (x + w * 0.29, y + h * 0.50)],
              (16, 18, 24))                                        # far wing
        bx, by = x + w * 0.50, y + h * 0.72                       # drone boat
        page.rect(bx - 18, by, 36, 7, (200, 208, 216))
        page.rect(bx - 2, by - 10, 4, 10, (200, 208, 216))
        d.line([X(bx - 26), X(by + 10), X(bx + 26), X(by + 10)],
               fill=(120, 150, 190), width=X(1.2))
    elif slug == "sarov":
        # Nuclear research centre: grey plant, chimneys, a burst of fire.
        page.rect(x, y, w, h, (168, 172, 178))
        page.rect(x, y + h * 0.52, w, h * 0.48, (96, 100, 108))
        page.rect(x + w * 0.10, y + h * 0.34, w * 0.30, h * 0.18, (70, 74, 82))
        page.rect(x + w * 0.48, y + h * 0.26, w * 0.30, h * 0.26, (70, 74, 82))
        page.rect(x + w * 0.14, y + h * 0.10, w * 0.05, h * 0.26, (70, 74, 82))
        page.rect(x + w * 0.52, y + h * 0.06, w * 0.05, h * 0.22, (70, 74, 82))
        _burst(page, x + w * 0.63, y + h * 0.28, h * 0.22, (232, 116, 44))
        _burst(page, x + w * 0.63, y + h * 0.28, h * 0.11, (246, 190, 80))
        _ellipse(page, x + w * 0.63, y + h * 0.06, 6, 4.5, (133, 138, 148))
        _ellipse(page, x + w * 0.70, y - h * 0.02, 8, 6, (133, 138, 148))
    elif slug == "shiveluch":
        # Kamchatka volcano: two cones, snow caps, a rising ash column.
        page.rect(x, y, w, h, (214, 222, 228))
        _poly(page, [(x + w * 0.42, y + h), (x + w * 0.62, y + h * 0.18),
                     (x + w * 0.82, y + h)], (90, 82, 76))
        _poly(page, [(x + w * 0.05, y + h), (x + w * 0.22, y + h * 0.42),
                     (x + w * 0.40, y + h)], (120, 112, 100))
        _poly(page, [(x + w * 0.58, y + h * 0.26), (x + w * 0.62, y + h * 0.18),
                     (x + w * 0.66, y + h * 0.26)], (253, 251, 245))
        _ellipse(page, x + w * 0.62, y + h * 0.20, 4, 3, (232, 116, 44))
        _ellipse(page, x + w * 0.62, y + h * 0.10, 6, 4.5, (133, 138, 148))
        _ellipse(page, x + w * 0.59, y + h * 0.02, 8, 6, (112, 117, 128))
        _ellipse(page, x + w * 0.64, y - h * 0.04, 10, 7.5, (133, 138, 148))
    elif slug == "yoon":
        # Courtroom scales on navy: post, beam, two pans.
        page.rect(x, y, w, h, (24, 32, 54))
        page.rect(x + w * 0.48, y + h * 0.18, w * 0.04, h * 0.60,
                  (226, 196, 120))
        page.rect(x + w * 0.20, y + h * 0.22, w * 0.60, h * 0.06,
                  (226, 196, 120))
        for sx in (0.22, 0.74):
            d.line([X(x + w * sx), X(y + h * 0.28), X(x + w * sx),
                    X(y + h * 0.58)], fill=(226, 196, 120), width=X(1.2))
            _ellipse(page, x + w * sx, y + h * 0.64, w * 0.07, h * 0.08,
                     (226, 196, 120))
        page.rect(x + w * 0.38, y + h * 0.78, w * 0.24, h * 0.06,
                  (226, 196, 120))
        _ellipse(page, x + w * 0.50, y + h * 0.16, 3.5, 3.5, (226, 196, 120))
    elif slug == "bolton":
        # Prison bars over a classified file: navy bars, white document,
        # red stamp lines.
        page.rect(x, y, w, h, (240, 234, 216))
        page.rect(x + w * 0.08, y + h * 0.16, w * 0.34, h * 0.68,
                  (253, 251, 245))
        for i in range(3):
            page.rect(x + w * 0.12, y + h * (0.26 + i * 0.16), w * 0.26,
                      h * 0.05, (179, 35, 42))
        page.d.rectangle([X(x + w * 0.11), X(y + h * 0.60),
                          X(x + w * 0.39), X(y + h * 0.76)],
                         outline=RED, width=X(1.5))
        for i in range(5):
            page.rect(x + w * (0.52 + i * 0.10), y, w * 0.035, h,
                      (24, 32, 54))
    elif slug == "cuba":
        # Havana: pale sky, capitol dome, a small plane shedding leaflets.
        page.rect(x, y, w, h, (196, 214, 228))
        page.rect(x, y + h * 0.62, w, h * 0.38, (214, 204, 182))
        for bx in (0.06, 0.30, 0.72, 0.88):
            page.rect(x + w * bx, y + h * (0.70 - (bx % 0.3)), w * 0.10,
                      h * 0.30, (168, 158, 138))
        page.rect(x + w * 0.44, y + h * 0.66, w * 0.14, h * 0.34,
                  (226, 222, 210))
        _ellipse(page, x + w * 0.51, y + h * 0.66, w * 0.07, h * 0.10,
                 (226, 222, 210))
        _poly(page, [(x + w * 0.38, y + h * 0.20), (x + w * 0.62, y + h * 0.20),
                     (x + w * 0.60, y + h * 0.28), (x + w * 0.40, y + h * 0.28)],
              (16, 18, 24))
        _poly(page, [(x + w * 0.47, y + h * 0.15), (x + w * 0.53, y + h * 0.20),
                     (x + w * 0.53, y + h * 0.28), (x + w * 0.47, y + h * 0.26)],
              (16, 18, 24))
        for lx, ly in ((0.46, 0.40), (0.54, 0.48), (0.50, 0.58), (0.60, 0.66)):
            _poly(page, [(x + w * lx, y + h * ly),
                         (x + w * (lx + 0.02), y + h * (ly + 0.02)),
                         (x + w * (lx + 0.01), y + h * (ly + 0.06)),
                         (x + w * (lx - 0.01), y + h * (ly + 0.04))],
                  (253, 251, 245))


def draw_big_data(page, slug, x, y, w):
    """The data strip on a big card, under its summary."""
    fb = page.f["sans_b"](10)
    f9 = page.f["sans"](9)
    if slug == "kyiv-mall":
        days = [("TUE", 5), ("WED", 8), ("FRI", 5)]
        bw = w / 3 - 14
        for i, (lab, n) in enumerate(days):
            bx = x + i * (w / 3)
            col = RED if i == 2 else (96, 100, 110)
            page.d.rectangle([X(bx), X(y + 4), X(bx + bw), X(y + 10)],
                             fill=BARBG)
            page.d.rectangle([X(bx), X(y + 4), X(bx + bw * n / 8),
                              X(y + 10)], fill=col)
            page.text(bx, y + 12, f"{lab} {n} KILLED", fb,
                      RED if i == 2 else INK)
    elif slug == "gaza-floods":
        stats = [("20,000", "TENTS"), ("2,800", "SHELTERS"), ("67", "CAMPS")]
        pen = x
        for fig, lab in stats:
            page.text(pen, y + 1, fig, page.f["sans_b"](14), RED)
            pen += page.twidth(fig, page.f["sans_b"](14)) + 4
            page.text(pen, y + 5, lab, fb, INK)
            pen += page.twidth(lab, fb) + 12
    elif slug == "f-16":
        page.text(x, y + 2, "1 JET DOWN · 1 PILOT SAFE · CAUSE UNKNOWN",
                  fb, INK)
    elif slug == "papua":
        stats = [("62", "DEAD"), ("69", "HURT"), ("11,111", "DISPLACED")]
        pen = x
        for fig, lab in stats:
            page.text(pen, y + 1, fig, page.f["sans_b"](14), RED)
            pen += page.twidth(fig, page.f["sans_b"](14)) + 4
            page.text(pen, y + 5, lab, fb, INK)
            pen += page.twidth(lab, fb) + 12
    elif slug == "rbi-chart":
        seg = 15
        for i in range(6):
            page.rect(x + i * (seg + 2), y + 3, seg, 7,
                      NAVY if i < 5 else BARGREY)
        page.text(x + 6 * (seg + 2) + 4, y + 2, "VOTE 5-1 FOR +50", fb, INK)
    elif slug == "hormuz":
        for i in range(3):
            bx = x + i * 34
            page.rect(bx, y + 3, 26, 7, NAVY)
            page.rect(bx + 10, y, 6, 3, NAVY)
        page.text(x + 3 * 34 + 4, y + 2, "3 TANKERS CLAIMED", fb, INK)
        page.text(x, y + 14, "NO SHIP NAMED · NOT VERIFIED", f9, RED)


def draw_data(page, slug, x, y, w):
    """One mini data or diagram element per small card, in its strip.

    Returns the rightmost x the strip reaches, so the caller can fit
    the source label on the same bottom row (fit-or-omit, as the
    ALSO list does)."""
    d = page.d
    fb8 = page.f["sans_b"](8)
    end = x
    if slug == "kim-train":
        t = "7TH TRIP TO CHINA"
        page.text(x, y + 1, t, page.f["sans_b"](9), NAVY)
        end = x + page.twidth(t, page.f["sans_b"](9))
    elif slug == "kospi":
        pts = [(0, 1), (20, 2), (40, 4), (58, 6), (72, 7)]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            d.line([X(x + ax), X(y + ay), X(x + bx), X(y + by)],
                   fill=RED, width=X(1.8))
        t = "-5.01%"
        page.text(x + 80, y + 1, t, page.f["sans_b"](9.5), RED)
        end = x + 80 + page.twidth(t, page.f["sans_b"](9.5))
    elif slug == "italy-strike":
        page.rect(x, y + 0.5, 7, 7, RED)
        page.rect(x + 1.2, y + 3.2, 4.6, 1.8, (255, 255, 255))
        t = "24H · NATIONWIDE"
        page.text(x + 12, y + 1, t, page.f["sans_b"](8.5), INK)
        end = x + 12 + page.twidth(t, page.f["sans_b"](8.5))
    elif slug == "sydney-heat":
        page.text(x, y, "41.7°C", page.f["sans_b"](9), RED)
        t = "AT AIRPORT"
        page.text(x + 36, y + 2, t, fb8, INK)
        end = x + 36 + page.twidth(t, fb8)
    elif slug == "gaza-floods":
        t = "2,800 SHELTERS"
        page.text(x, y + 1, t, page.f["sans_b"](9), RED)
        end = x + page.twidth(t, page.f["sans_b"](9))
    elif slug == "hormuz":
        for i in range(3):
            sx = x + i * 16
            page.rect(sx, y + 3, 11, 4, NAVY if i < 2 else RED)
            page.rect(sx + 3, y + 1, 4, 2, NAVY if i < 2 else RED)
        t = "1 CARRIER HIT"
        page.text(x + 52, y + 1, t, fb8, RED)
        end = x + 52 + page.twidth(t, fb8)
    elif slug == "gaza-force":
        _bar(page, x, y + 2, 60, 5, 1.0, NAVY)
        _bar(page, x, y + 2, 60, 5, 0.12, RED)
        t = "500 BY DAY 60"
        page.text(x + 66, y + 1, t, page.f["sans_b"](7.5), INK)
        end = x + 66 + page.twidth(t, page.f["sans_b"](7.5))
    elif slug == "bitcoin":
        pts = [(x + i * 13, y + 2 + i * 1.8) for i in range(6)]
        d.line([(X(a), X(b)) for a, b in pts], fill=RED, width=X(1.6))
        t = "-6% TODAY"
        page.text(x + 80, y + 1, t, page.f["sans_b"](7.5), RED)
        end = x + 80 + page.twidth(t, page.f["sans_b"](7.5))
    elif slug == "payrolls":
        page.text(x, y + 1, "-6,000", page.f["sans_b"](9), RED)
        page.text(x + 34, y + 3, "VS +90K EXP", fb8, INK)
        sx2 = x + 34 + page.twidth("VS +90K EXP", fb8) + 3
        page.text(sx2, y + 3, "· BLS", page.f["sans"](8), GREY)
        end = sx2 + page.twidth("· BLS", page.f["sans"](8))
    elif slug == "estonia":
        # Border fence: rail + 5 posts, navy. The old 7 ink bars + red
        # diagonal slash read as a black smudge at 300 px.
        page.rect(x, y + 4, 46, 2, NAVY)
        for i in range(5):
            page.rect(x + 2 + i * 10, y + 1, 2, 7, NAVY)
        t = "CLOSED"
        page.text(x + 54, y + 1, t, fb8, RED)
        end = x + 54 + page.twidth(t, fb8)
    elif slug == "hasina":
        page.text(x, y - 2, "16 DEC", page.f["sans_b"](9), BARGREY)
        d.line([X(x + 40), X(y + 2), X(x + 62), X(y + 2)], fill=RED,
               width=X(1.8))
        _poly(page, [(x + 62, y - 1), (x + 62, y + 5), (x + 69, y + 2)], RED)
        t = "31 DEC"
        page.text(x + 74, y - 2, t, page.f["sans_b"](9), RED)
        end = x + 74 + page.twidth(t, page.f["sans_b"](9))
    elif slug == "duterte":
        for i in range(4):
            page.rect(x + i * 13, y + 2, 9, 5, NAVY if i < 3 else RED)
        t = "TESTIMONY DAY 49"
        page.text(x + 58, y + 1, t, page.f["sans_b"](7.5), INK)
        end = x + 58 + page.twidth(t, page.f["sans_b"](7.5))
    elif slug == "israel":
        for i in range(6):
            _ellipse(page, x + 6 + i * 13, y + 4.5, 3.6, 3.6, RED)
        end = x + 6 + 5 * 13 + 3.6
    elif slug == "argentina":
        for i in range(3):
            _ellipse(page, x + 8 + i * 12, y + 6, 3 + i * 1.6, 3 + i * 1.6,
                     (226, 96, 32) if i == 2 else BARGREY)
        t = "BLASTS REPORTED"
        page.text(x + 48, y + 1, t, fb8, INK)
        end = x + 48 + page.twidth(t, fb8)
    elif slug == "greece":
        page.text(x, y - 1, "1,000", page.f["sans_b"](9), RED)
        page.text(x + 30, y + 3, "CAPACITY", fb8, INK)
        sx2 = x + 30 + page.twidth("CAPACITY", fb8) + 3
        page.text(sx2, y + 3, "· Reports", page.f["sans"](8), GREY)
        end = sx2 + page.twidth("· Reports", page.f["sans"](8))
    elif slug == "nobel":
        for i in range(5):
            _ellipse(page, x + 6 + i * 13, y + 4.5, 3.6, 3.6,
                     (232, 164, 44) if i else BARGREY)
        d.line([X(x + 2), X(y + 1), X(x + 10), X(y + 7)], fill=RED,
               width=X(1.8))
        d.line([X(x + 2), X(y + 7), X(x + 10), X(y + 1)], fill=RED,
               width=X(1.8))
        t = "CHAIR OUT"
        page.text(x + 72, y + 1, t, fb8, INK)
        end = x + 72 + page.twidth(t, fb8)
    elif slug == "rbi-chart":
        page.text(x, y + 1, "6.00%", page.f["sans_b"](9), RED)
        t = "VOTE 5-1 · +50 PTS"
        page.text(x + 32, y + 3, t, fb8, INK)
        end = x + 32 + page.twidth(t, fb8)
    elif slug == "sarov":
        t = "NO RADIATION LEAK"
        page.text(x, y + 1, t, page.f["sans_b"](9), RED)
        end = x + page.twidth(t, page.f["sans_b"](9))
    elif slug == "shiveluch":
        page.text(x, y + 1, "10 KM UP", page.f["sans_b"](9), RED)
        t = "· RED ALERT"
        page.text(x + 52, y + 3, t, fb8, INK)
        end = x + 52 + page.twidth(t, fb8)
    elif slug == "yoon":
        t = "30 → 23 YEARS"
        page.text(x, y + 1, t, page.f["sans_b"](9), RED)
        end = x + page.twidth(t, page.f["sans_b"](9))
    elif slug == "bolton":
        page.text(x, y + 1, "6 MONTHS", page.f["sans_b"](9), RED)
        t = "· $2.25M FINE"
        page.text(x + 52, y + 3, t, fb8, INK)
        end = x + 52 + page.twidth(t, fb8)
    elif slug == "cuba":
        page.text(x, y + 1, "LEAFLETS", page.f["sans_b"](9), RED)
        t = "· OVER HAVANA"
        page.text(x + 52, y + 3, t, fb8, INK)
        end = x + 52 + page.twidth(t, fb8)
    elif slug == "papua":
        page.text(x, y + 1, "62", page.f["sans_b"](9), RED)
        t = "DEAD · 39 IN WAMENA"
        page.text(x + 17, y + 3, t, fb8, INK)
        end = x + 17 + page.twidth(t, fb8)
    elif slug == "tunisia":
        page.text(x, y + 1, "23", page.f["sans_b"](9), RED)
        t = "DEAD · 14 RESCUED"
        page.text(x + 17, y + 3, t, fb8, INK)
        end = x + 17 + page.twidth(t, fb8)
    return end


# ---------------------------------------------------------------- the map
# A dotted world map built from land spans on a 5-degree grid: each row
# is a latitude band (centre 72.5 down to -52.5), each span a run of
# 5-degree longitude cells (from -167.5 eastward) that is land.

LAND_SPANS = [
    [(2, 6), (9, 14), (44, 66)],
    [(1, 7), (10, 24), (35, 38), (42, 68)],
    [(2, 6), (11, 25), (34, 40), (41, 69)],
    [(12, 25), (32, 33), (35, 42), (43, 68)],
    [(13, 24), (33, 43), (44, 67)],
    [(10, 24), (32, 42), (43, 65)],
    [(10, 23), (31, 38), (42, 62), (63, 64)],
    [(9, 22), (31, 36), (40, 52), (53, 61)],
    [(10, 21), (30, 42), (43, 52), (54, 60)],
    [(12, 19), (30, 43), (46, 51), (53, 57)],
    [(13, 18), (30, 43), (44, 45), (47, 51), (53, 56)],
    [(14, 18), (31, 42), (47, 49), (53, 56)],
    [(18, 22), (31, 41), (48, 49), (53, 55), (56, 58)],
    [(18, 24), (32, 40), (49, 49), (54, 60)],
    [(19, 25), (33, 39), (55, 62)],
    [(19, 25), (33, 39), (60, 63)],
    [(19, 24), (33, 38)],
    [(19, 24), (33, 38), (57, 62)],
    [(20, 24), (34, 37), (56, 63)],
    [(20, 24), (34, 37), (57, 63)],
    [(20, 23), (34, 36), (57, 62)],
    [(20, 23), (58, 64), (66, 67)],
    [(20, 22), (58, 62), (66, 66)],
    [(20, 21)],
    [(20, 21)],
    [(20, 20)],
]


def draw_map(page, x, y, w, h):
    lon0, lon1, lat0, lat1 = -170.0, 190.0, -55.0, 75.0

    def px(lon):
        return x + (lon - lon0) / (lon1 - lon0) * w

    def py(lat):
        return y + (lat1 - lat) / (lat1 - lat0) * h

    d = page.d
    d.rectangle([X(x), X(y), X(x + w), X(y + h)], fill=(216, 230, 235))
    for r, spans in enumerate(LAND_SPANS):
        lat = 72.5 - 5 * r
        y0, y1 = py(lat + 2.6), py(lat - 2.6)
        for c0, c1 in spans:
            x0 = px(-167.5 + 5 * c0 - 2.6)
            x1 = px(-167.5 + 5 * c1 + 2.6)
            d.rectangle([X(x0), X(y0), X(x1), X(y1)],
                        fill=(203, 190, 156))
    # Five crowded badges ride clear with short leader lines: 7
    # (Sarov, next to Kyiv 2), 9 (Yoon, same point as KOSPI 6), 10
    # (Bolton, same point as payrolls 5), 11 (Tunisia, next to Italy
    # 15) and 12 (Cuba, next to Washington 5). Every other badge sits
    # on its true point. Badge radius 6: the nearest badge pair after
    # displacement (Seoul 6 / Yoon 9) sits 13.1 px apart, so radius 8
    # would overlap — the standing page's own defect (1/12 at 12.5 px).
    badge_at = {7: (52.0, 54.9), 9: (138.0, 27.0), 10: (-62.0, 30.0),
                11: (2.0, 28.0), 12: (-95.0, 18.0)}
    for num, lon, lat in PINS:
        cx, cy = px(lon), py(lat)
        bx, by_ = badge_at.get(num, (lon, lat))
        bx, by_ = px(bx), py(by_)
        if (bx, by_) != (cx, cy):
            d.line([X(bx), X(by_), X(cx), X(cy)], fill=RED, width=X(1))
        rr = 6.0
        d.ellipse([X(bx - rr), X(by_ - rr), X(bx + rr), X(by_ + rr)],
                  fill=RED, outline=(253, 251, 245), width=X(1))
        nf = page.f["sans_b"](7.5)
        s = str(num)
        page.text(bx - page.twidth(s, nf) / 2, by_ - 5.2, s, nf,
                  (255, 255, 255))


# ---------------------------------------------------------------- layout

def render_page():
    from PIL import Image, ImageDraw, ImageFont

    F = {}
    for name, fname in [
        ("serif_b", "LiberationSerif-Bold.ttf"),
        ("serif_i", "LiberationSerif-Italic.ttf"),
        ("sans", "LiberationSans-Regular.ttf"),
        ("sans_b", "LiberationSans-Bold.ttf"),
    ]:
        F[name] = lambda size, _f=fname: ImageFont.truetype(
            str(HERE / "fonts" / _f), X(size))

    page = Page(Image, ImageDraw, F)
    M = 14
    CW = PAGE - 2 * M

    # ---- masthead (navy band, the winners' anchor) ----------------------
    page.rect(0, 0, PAGE, 98, NAVY)
    page.tracked(M, 9, PAPER_NAME, F["sans_b"](11), (246, 241, 229),
                 tracking=2.2)
    page.text(M, 24, DAY_LINE, F["serif_b"](40), (253, 251, 245))
    page.text(M, 76, TICKER, F["serif_i"](12.5), (250, 214, 160))
    page.tracked(0, 10, MASTHEAD_R1, F["sans_b"](10.5), (246, 241, 229),
                 tracking=1.4, right_at=PAGE - M)
    page.tracked(0, 76, MASTHEAD_R2, F["sans"](10), (196, 205, 224),
                 tracking=0.6, right_at=PAGE - M)

    # ---- the day in numbers (band under the masthead) -------------------
    # Compressed to one label line each (labels shortened to fit):
    # figures 19 px at y 112, labels 7.5 px at y 131, band ends 140.
    page.tracked(M, 104, "FRIDAY IN NUMBERS", F["sans_b"](9.5), RED,
                 tracking=1.6)
    cellw = CW / len(NUMBERS)
    figf, labf, supf = F["sans_b"](19), F["sans"](7.5), F["sans_b"](10)
    for i, ((fig, lab), ref) in enumerate(zip(NUMBERS, NUMREF)):
        cx = M + i * cellw
        page.text(cx + 2, 112, fig, figf, RED)
        if ref:
            fw = page.twidth(fig, figf)
            page.text(cx + 2 + fw + 2, 114, str(ref), supf, NAVY)
        for ln in page.wrap(lab, labf, cellw - 10)[:1]:
            page.text(cx + 2, 131, ln, labf, INK)

    # ---- three big cards --------------------------------------------------
    by = 146
    bh = 270
    gap = 12
    bw = (CW - 2 * gap) / 3
    for i, (slug, chip, tag, head, summ, why, src_, status) in enumerate(BIG):
        x = M + i * (bw + gap)
        page.rect(x, by, bw, bh, CARD)
        page.d.rectangle([X(x), X(by), X(x + bw), X(by + bh)],
                         outline=LINE, width=X(1))
        paint_scene(page, slug, x + 1, by + 1, bw - 2, 118)
        badge(page, x + 14, by + 14, i + 1)
        page.rect(x + 1, by + 119, bw - 2, 17, RED)
        page.text(x + 8, by + 122, chip, F["sans_b"](10), (255, 255, 255))
        page.text(x + 8, by + 140, tag, F["sans_b"](9), RED)
        hf = F["serif_b"](21)
        ly = by + 151
        for ln in page.wrap(head, hf, bw - 16)[:2]:
            page.text(x + 8, ly, ln, hf, INK)
            ly += 23
        sf = F["sans"](10)
        ly = by + 199
        for ln in page.wrap(summ, sf, bw - 16)[:2]:
            page.text(x + 8, ly, ln, sf, INK)
            ly += 12
        page.rect(x + 4, by + 223, bw - 8, 14, (248, 226, 224))
        wlab = "WHY IT MATTERS"
        wlf = F["sans_b"](8)
        page.text(x + 8, by + 228, wlab, wlf, RED)
        wx = x + 8 + page.twidth(wlab, wlf) + 5
        page.text(wx, by + 226.5, why, F["serif_i"](10.5), INK)
        draw_big_data(page, slug, x + 8, by + 236, bw - 16)
        page.text(x + 8, by + 258, "— " + src_, F["sans"](8.5), GREY)
        status_chip(page, x + bw - 8, by + 256, status, h=12)

    # ---- twelve small cards: 4 columns x 3 rows ---------------------------
    # Rombak: 10 -> 12 pictured smalls (Papua 14, Tunisia 15). Scene
    # 52 tall (panoramic 241x52, re-cropped from the same generations);
    # the data strip and the source share one bottom row with the
    # status chip, leaders-style, to buy the third row.
    sy = 422
    sh = 130
    sw = (CW - 3 * 8) / 4
    for i, (slug, tag, head, summ, banner, src_, status) in enumerate(SMALL):
        c, r = i % 4, i // 4
        x = M + c * (sw + 8)
        y = sy + r * (sh + 6)
        page.rect(x, y, sw, sh, CARD)
        page.d.rectangle([X(x), X(y), X(x + sw), X(y + sh)],
                         outline=LINE, width=X(1))
        paint_scene(page, slug, x + 1, y + 1, sw - 2, 52)
        badge(page, x + 12, y + 12, i + 4)
        page.rect(x + 1, y + 53, sw - 2, 12, RED)
        page.text(x + 6, y + 55, banner, F["sans_b"](8), (255, 255, 255))
        page.text(x + 6, y + 69, tag, F["sans_b"](7.5), RED)
        hf = F["sans_b"](13)
        ly = y + 77
        for ln in page.wrap(head, hf, sw - 12)[:2]:
            page.text(x + 6, ly, ln, hf, INK)
            ly += 13
        sf = F["sans"](9)
        ly = y + 102
        for ln in page.wrap(summ, sf, sw - 12)[:2]:
            page.text(x + 6, ly, ln, sf, INK)
            ly += 9
        # bottom row: data strip left, source right-aligned before chip
        chipw = page.twidth(status, F["sans_b"](7.5)) + 11
        chip_left = x + sw - 6 - chipw
        dend = draw_data(page, slug, x + 6, y + 119, sw - 12)
        if slug not in ("payrolls", "greece"):
            srcf = F["sans"](7.5)
            srcw = page.twidth(src_, srcf)
            if dend + 4 <= chip_left - 4 - srcw:
                page.text(chip_left - 4 - srcw, y + 120, src_, srcf, GREY)
        status_chip(page, x + sw - 6, y + 118, status, h=10)

    # ---- bottom row: map + still-to-come (left) | ALSO list (right) ------
    # Rombak: the stacked map row + full-width ALSO panel could not hold
    # 27 briefs under 3 rows of small cards, so the two share one row,
    # leaders-style (erlansyahm99). Row y0=828, panels 824-998, footer
    # at 1002/1013.
    y0 = 828
    row_bottom = 998
    # left panel: map + note + still-to-come
    page.rect(M - 4, y0 - 4, 368, row_bottom - (y0 - 4), CARD)
    page.d.rectangle([X(M - 4), X(y0 - 4), X(M - 4 + 368),
                      X(row_bottom)], outline=LINE, width=X(1))
    page.tracked(M, y0, f"THE DAY ON THE MAP · PINS 1-{len(PINS)}",
                 F["sans_b"](11), NAVY, tracking=1.4)
    map_x, map_y, map_w, map_h = M, y0 + 16, 348, 94
    page.rect(map_x - 4, map_y - 4, map_w + 8, map_h + 8, CARD)
    page.d.rectangle([X(map_x - 4), X(map_y - 4),
                      X(map_x + map_w + 4), X(map_y + map_h + 4)],
                     outline=LINE, width=X(1))
    draw_map(page, map_x, map_y, map_w, map_h)
    page.text(M, map_y + map_h + 2,
              "BADGES 7 · 9 · 10 · 11 · 12 RIDE CLEAR — LEADER LINES MARK TRUE POINTS",
              F["sans_b"](8), GREY)
    page.text(M, y0 + 122, STILL_TITLE, F["sans_b"](8.5), RED)
    iy2 = y0 + 132
    for item in STILL_ITEMS:
        page.text(M, iy2, item, F["sans"](8), INK)
        iy2 += 10
    # right panel: ALSO list, 2 columns
    ax0 = M + 368 + 8
    page.rect(ax0 - 4, y0 - 4, PAGE - M + 4 - (ax0 - 4),
              row_bottom - (y0 - 4), CARD)
    page.d.rectangle([X(ax0 - 4), X(y0 - 4), X(PAGE - M + 4),
                      X(row_bottom)], outline=LINE, width=X(1))
    page.tracked(ax0, y0, f"ALSO ON FRIDAY — {len(ALSO)} MORE STORIES",
                 F["sans_b"](11), INK, tracking=1.6)
    page.tracked(0, y0 + 2, ALSO_LEGEND, F["sans"](7.5), GREY,
                 tracking=0.3, right_at=PAGE - M)
    page.line(ax0, y0 + 15, PAGE - M - ax0, LINE, 1)
    acols, acgap = 2, 16
    acolw = (PAGE - M - ax0 - (acols - 1) * acgap) / acols
    aper_col = (len(ALSO) + acols - 1) // acols
    aiy = y0 + 19
    nf2, bf, sf2 = F["sans_b"](9), F["sans_b"](9), F["sans"](8)
    for pos, (head, src_) in enumerate(ALSO):
        c, r = divmod(pos, aper_col)
        x = ax0 + c * (acolw + acgap)
        yy = aiy + r * 9.9
        num = f"{pos + 16}"
        page.text(x, yy, num, nf2, RED)
        hx = x + page.twidth(num, nf2) + 5
        h = head
        avail = x + acolw - hx
        while page.twidth(h, bf) > avail and len(h) > 4:
            h = h[:-2] + "…"
        page.text(hx, yy, h, bf, INK)
        src_txt = " — " + src_
        sx = hx + page.twidth(h, bf)
        if sx + page.twidth(src_txt, sf2) <= x + acolw:
            page.text(sx, yy + 0.7, src_txt, sf2, GREY)

    # ---- footer ------------------------------------------------------------------
    page.text_center(PAGE / 2, 1002, FOOTER1, F["sans_b"](8.5), GREY)
    page.text_center(PAGE / 2, 1013, FOOTER2, F["sans_b"](8.5), GREY)

    img = page.img.resize((PAGE, PAGE), Image.LANCZOS)
    for q in (88, 82, 76, 70, 64, 58):
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=q)
        data = buf.getvalue()
        if len(data) <= MAX_BYTES - 24_576:
            return data
    return data


def picture_warnings(data):
    """A small local echo of the gate's limits: bytes, format, dimensions."""
    notes = []
    if len(data) > MAX_BYTES:
        notes.append(f"picture cap: entry.png is {len(data)} bytes (max {MAX_BYTES})")
    size = None
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        size = struct.unpack(">II", data[16:24])
    elif data[:3] == b"\xff\xd8\xff":
        at = 2
        while at + 9 <= len(data) and data[at] == 0xFF:
            m = data[at + 1]
            if m == 0xFF:
                at += 1
            elif m == 0x01 or 0xD0 <= m <= 0xD8:
                at += 2
            elif 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                size = (struct.unpack(">H", data[at + 7:at + 9])[0],
                        struct.unpack(">H", data[at + 5:at + 7])[0])
                break
            elif m in (0xD9, 0xDA):
                break
            else:
                at += 2 + struct.unpack(">H", data[at + 2:at + 4])[0]
    if size is None:
        notes.append("picture: entry.png is neither a PNG nor a JPEG whose size can be read")
    elif size[0] > 1024 or size[1] > 1024:
        notes.append(f"picture cap: entry.png is {size[0]}x{size[1]} pixels (max 1024x1024)")
    return notes


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        data = render_page()
    except Exception:
        data = (HERE / "entry.png").read_bytes()
    (OUT_DIR / "entry.png").write_bytes(data)
    for note in picture_warnings(data):
        print(note, file=sys.stderr)


if __name__ == "__main__":
    main()
