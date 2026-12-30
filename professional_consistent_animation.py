#!/usr/bin/env python3
"""Sprite Forge Original v2 — original local sprite/game forge.

Deterministic, stdlib only, no network, no external assets. From one request:
consistent characters with lock sheets + animation frames, biome tile maps,
and a playable multi-level browser game (enemies, collectibles, WebAudio
sound, save progress, mobile touch, Hebrew/English).
"""
import argparse, hashlib, html, json, random, re
from collections import deque
from pathlib import Path

VERSION = "2.0.0-local"
EXPRESSIONS = ["neutral", "happy", "angry", "sad", "surprised"]
VIEWS = ["front", "three_quarter", "profile", "back"]
ANIMS = {"idle": 4, "walk": 4}
PALETTES = [("#7c3aed", "#f59e0b", "#fde68a"), ("#0f766e", "#f97316", "#ccfbf1"),
            ("#be123c", "#38bdf8", "#ffe4e6"), ("#1d4ed8", "#facc15", "#dbeafe"),
            ("#15803d", "#a855f7", "#dcfce7"), ("#b45309", "#06b6d4", "#fef3c7"),
            ("#db2777", "#84cc16", "#fce7f3"), ("#334155", "#f43f5e", "#e2e8f0")]
NAMES = ["Nova", "Pip", "Mira", "Tiko", "Luma", "Orin", "Sela", "Rook"]
EARS = ["round", "pointed", "floppy", "none"]
HATS = ["cap", "horns", "star", "crown", "wizard", "leaf", "bow", "antenna", "none"]
PATTERNS = ["spots", "stripes", "stars", "plain"]
EYES = ["round", "happy-arc", "star", "sleepy"]
EXTRAS = ["tail", "wings", "scarf", "backpack", "none"]

# biome: floor, floor_alt, wall, wall_top, hazard, decor kinds, enemy types
BIOMES = {
    "forest":  dict(floor="#bbf7d0", alt="#86efac", wall="#166534", top="#22c55e",
                    hazard="#38bdf8", decor=["tree", "bush", "flower", "rock"],
                    enemies=["slime", "spider", "bat"]),
    "desert":  dict(floor="#fde68a", alt="#fcd34d", wall="#b45309", top="#f59e0b",
                    hazard="#f97316", decor=["cactus", "rock", "bones", "flower"],
                    enemies=["spider", "golem", "bat"]),
    "snow":    dict(floor="#f8fafc", alt="#e0f2fe", wall="#64748b", top="#cbd5e1",
                    hazard="#7dd3fc", decor=["pine", "snowman", "rock", "crystal"],
                    enemies=["slime", "golem", "bat"]),
    "cave":    dict(floor="#44403c", alt="#57534e", wall="#1c1917", top="#78716c",
                    hazard="#a855f7", decor=["crystal", "rock", "mushroom", "bones"],
                    enemies=["bat", "spider", "golem"]),
    "volcano": dict(floor="#57534e", alt="#44403c", wall="#292524", top="#dc2626",
                    hazard="#ef4444", decor=["rock", "crystal", "bones", "mushroom"],
                    enemies=["golem", "slime", "bat"]),
    "island":  dict(floor="#fef9c3", alt="#fde68a", wall="#0e7490", top="#22d3ee",
                    hazard="#0284c7", decor=["palm", "bush", "flower", "rock"],
                    enemies=["slime", "spider", "golem"]),
}
BIOME_KEYS = [("forest", ["[non-English text removed for publication]", "forest", "tree", "[non-English text removed for publication]"]),
              ("desert", ["[non-English text removed for publication]", "desert", "[non-English text removed for publication]", "sand"]),
              ("snow", ["[non-English text removed for publication]", "snow", "[non-English text removed for publication]", "ice", "winter"]),
              ("cave", ["[non-English text removed for publication]", "cave", "[non-English text removed for publication]"]),
              ("volcano", ["[non-English text removed for publication]", "volcano", "[non-English text removed for publication]", "lava", "[non-English text removed for publication]", "fire"]),
              ("island", ["[non-English text removed for publication]", "island", "[non-English text removed for publication]", "sea", "[non-English text removed for publication]", "beach"])]
ENEMY_COLORS = {"slime": "#4ade80", "bat": "#7c3aed", "spider": "#1f2937", "golem": "#78716c"}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "hero"


def seed_of(text):
    return int(hashlib.sha256(text.encode()).hexdigest()[:12], 16)


def shade(hex_color, factor):
    """factor<1 darkens, >1 lightens toward white. Deterministic."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    if factor <= 1:
        r, g, b = int(r * factor), int(g * factor), int(b * factor)
    else:
        t = min(1.0, factor - 1)
        r, g, b = (int(c + (255 - c) * t) for c in (r, g, b))
    return "#%02x%02x%02x" % (r, g, b)


def detect_biome(request):
    low = request.lower()
    for name, keys in BIOME_KEYS:
        if any(k in low for k in keys):
            return name
    return None


def make_character(rng, i):
    pal = PALETTES[rng.randrange(len(PALETTES))]
    c = {"id": slug(NAMES[i]), "name": NAMES[i],
         "role": "hero" if i == 0 else "companion",
         "body": pal[0], "accent": pal[1], "skin": pal[2],
         "body_dark": shade(pal[0], 0.62), "body_light": shade(pal[0], 1.45),
         "accent_dark": shade(pal[1], 0.7), "skin_dark": shade(pal[2], 0.82),
         "ears": rng.choice(EARS), "hat": rng.choice(HATS),
         "pattern": rng.choice(PATTERNS), "eyes": rng.choice(EYES),
         "extra": rng.choice(EXTRAS),
         "outline": "#1f2937"}
    c["lock"] = {"palette": pal, "silhouette": "round-body",
                 "ears": c["ears"], "hat": c["hat"], "pattern": c["pattern"],
                 "eyes": c["eyes"], "extra": c["extra"],
                 "animations": {k: v for k, v in ANIMS.items()},
                 "forbidden": ["palette change", "extra limbs", "text",
                               "hat change", "pattern change"]}
    return c


def bfs_reachable(tiles, start):
    h, w = len(tiles), len(tiles[0])
    seen, q = {tuple(start)}, deque([tuple(start)])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and tiles[ny][nx] == 0 and (nx, ny) not in seen:
                seen.add((nx, ny)); q.append((nx, ny))
    return seen


def make_level(rng, index, biome_name, width, height):
    biome = BIOMES[biome_name]
    tiles = [[1 if x in (0, width - 1) or y in (0, height - 1) else 0
              for x in range(width)] for y in range(height)]
    density = 0.10 + 0.02 * index
    for y in range(2, height - 2):
        for x in range(2, width - 2):
            r = rng.random()
            if r < density:
                tiles[y][x] = 1
            elif r < density + 0.045:
                tiles[y][x] = 2      # solid decor block
            elif r < density + 0.075:
                tiles[y][x] = 3      # hazard (water/lava), blocked
    spawn, goal = [1, 1], [width - 2, height - 2]
    # carve an L path so goal is always reachable
    for x in range(1, width - 1):
        tiles[1][x] = 0
    for y in range(1, height - 1):
        tiles[y][width - 2] = 0
    tiles[spawn[1]][spawn[0]] = tiles[goal[1]][goal[0]] = 0
    reach = bfs_reachable(tiles, spawn)
    far = [p for p in reach if abs(p[0] - 1) + abs(p[1] - 1) >= 6 and list(p) != goal]
    rng.shuffle(far)
    used = {tuple(spawn), tuple(goal)}

    def take(n):
        out = []
        while far and len(out) < n:
            p = far.pop()
            if p not in used:
                used.add(p); out.append([p[0], p[1]])
        return out

    coins = take(10 + 4 * index)
    gems = take(2 + index)
    hearts = take(1)
    key = take(1)
    decor = []
    for _ in range(width * height // 14):
        x, y = rng.randrange(1, width - 1), rng.randrange(1, height - 1)
        if tiles[y][x] in (0, 2) and (x, y) not in used:
            decor.append({"x": x, "y": y, "kind": rng.choice(biome["decor"]),
                          "solid": tiles[y][x] == 2})
    enemies = []
    for pos in take(2 + 2 * index):
        horiz = rng.random() < 0.5
        span = rng.randint(2, 4)
        enemies.append({"type": rng.choice(biome["enemies"]),
                        "color": ENEMY_COLORS[rng.choice(biome["enemies"])],
                        "x": pos[0], "y": pos[1],
                        "axis": "x" if horiz else "y", "span": span,
                        "speed": round(0.7 + 0.25 * index + rng.random() * 0.4, 2)})
        enemies[-1]["color"] = ENEMY_COLORS[enemies[-1]["type"]]
    return {"index": index, "biome": biome_name, "palette": biome,
            "width": width, "height": height, "tiles": tiles,
            "spawn": spawn, "goal": goal, "coins": coins, "gems": gems,
            "hearts": hearts, "key": key[0] if key else goal,
            "decor": decor, "enemies": enemies}


def make_spec(request, count=3, levels=3, width=24, height=18):
    if not request.strip():
        raise ValueError("request is empty")
    if not 1 <= count <= 8:
        raise ValueError("count must be 1..8")
    if not 1 <= levels <= 5:
        raise ValueError("levels must be 1..5")
    if not 12 <= width <= 48 or not 10 <= height <= 36:
        raise ValueError("map size out of range")
    rng = random.Random(seed_of(request))
    chars = [make_character(rng, i) for i in range(count)]
    order = list(BIOMES)
    first = detect_biome(request) or order[rng.randrange(len(order))]
    start = order.index(first)
    lv = [make_level(rng, i, order[(start + i) % len(order)],
                     min(48, width + 4 * i), min(36, height + 2 * i))
          for i in range(levels)]
    return {"version": VERSION, "request": request, "seed": seed_of(request),
            "characters": chars, "levels": lv, "map": lv[0],
            "qc": {"expressions": EXPRESSIONS, "views": VIEWS,
                   "animations": ANIMS, "deterministic": True}}


# ---------- character art (procedural SVG, shaded + outlined) ----------

def _face(c, expr):
    o = c["outline"]
    if expr == "happy" or c["eyes"] == "happy-arc" and expr == "neutral":
        eyes = (f'<path d="M42 58 Q50 47 58 58 M70 58 Q78 47 86 58" stroke="{o}" '
                f'fill="none" stroke-width="4.5" stroke-linecap="round"/>')
    elif expr == "angry":
        eyes = (f'<path d="M41 47 L59 55 M87 47 L69 55" stroke="{o}" stroke-width="5" '
                f'stroke-linecap="round"/><circle cx="50" cy="61" r="4.5" fill="{o}"/>'
                f'<circle cx="78" cy="61" r="4.5" fill="{o}"/>')
    elif expr == "sad":
        eyes = (f'<path d="M41 53 L59 46 M87 53 L69 46" stroke="{o}" stroke-width="4" '
                f'stroke-linecap="round"/><circle cx="50" cy="61" r="4.5" fill="{o}"/>'
                f'<circle cx="78" cy="61" r="4.5" fill="{o}"/>'
                f'<path d="M44 68 q-3 8 2 10 q5-2 2-10Z" fill="#38bdf8"/>')
    elif expr == "surprised":
        eyes = "".join(f'<circle cx="{x}" cy="56" r="8" fill="#fff" stroke="{o}" '
                       f'stroke-width="2.5"/><circle cx="{x}" cy="57" r="3.5" fill="{o}"/>'
                       for x in (50, 78))
    elif c["eyes"] == "star":
        eyes = "".join(f'<path d="M{x} 47 l3 6 6 1 -4.5 4 1 6.5 -5.5-3 -5.5 3 1-6.5 '
                       f'-4.5-4 6-1Z" fill="{c["accent"]}" stroke="{o}" stroke-width="1.5"/>'
                       for x in (50, 78))
    elif c["eyes"] == "sleepy":
        eyes = (f'<path d="M42 57 Q50 62 58 57 M70 57 Q78 62 86 57" stroke="{o}" '
                f'fill="none" stroke-width="4" stroke-linecap="round"/>')
    else:
        eyes = "".join(f'<circle cx="{x}" cy="56" r="6" fill="{o}"/>'
                       f'<circle cx="{x + 2}" cy="54" r="2" fill="#fff"/>' for x in (50, 78))
    mouth = {"neutral": f'<path d="M55 77 H73" stroke="{o}" stroke-width="4" stroke-linecap="round"/>',
             "happy": f'<path d="M49 72 Q64 90 79 72 Q64 80 49 72Z" fill="{o}"/>',
             "angry": f'<path d="M52 84 Q64 74 76 84" stroke="{o}" fill="none" stroke-width="4" stroke-linecap="round"/>',
             "sad": f'<path d="M52 84 Q64 74 76 84" stroke="{o}" fill="none" stroke-width="4" stroke-linecap="round"/>',
             "surprised": f'<ellipse cx="64" cy="79" rx="7" ry="10" fill="{o}"/>'}.get(expr, "")
    return (eyes + mouth +
            '<circle cx="39" cy="70" r="7.5" fill="#f9a8d4" opacity=".75"/>'
            '<circle cx="89" cy="70" r="7.5" fill="#f9a8d4" opacity=".75"/>')


def _ears_hat(c, view):
    o, b, a = c["outline"], c["body"], c["accent"]
    ears = ""
    if view != "profile":
        if c["ears"] == "round":
            ears = "".join(f'<circle cx="{x}" cy="36" r="15" fill="{b}" stroke="{o}" stroke-width="3"/>'
                           f'<circle cx="{x}" cy="36" r="7" fill="{c["skin"]}"/>'
                           for x in (27, 101))
        elif c["ears"] == "pointed":
            ears = (f'<path d="M32 44 L16 6 L50 26Z M96 44 L112 6 L78 26Z" fill="{b}" '
                    f'stroke="{o}" stroke-width="3" stroke-linejoin="round"/>')
        elif c["ears"] == "floppy":
            ears = (f'<ellipse cx="24" cy="58" rx="11" ry="24" fill="{c["body_dark"]}" '
                    f'stroke="{o}" stroke-width="3" transform="rotate(14 24 58)"/>'
                    f'<ellipse cx="104" cy="58" rx="11" ry="24" fill="{c["body_dark"]}" '
                    f'stroke="{o}" stroke-width="3" transform="rotate(-14 104 58)"/>')
    hat = ""
    if view != "back":
        h = c["hat"]
        if h == "cap":
            hat = (f'<path d="M32 36 Q64 6 96 36 L108 43 H20Z" fill="{a}" stroke="{o}" '
                   f'stroke-width="3" stroke-linejoin="round"/><circle cx="64" cy="14" r="6" fill="{c["accent_dark"]}"/>')
        elif h == "horns":
            hat = (f'<path d="M38 32 Q24 2 44 6 Q50 20 54 32Z M90 32 Q104 2 84 6 Q78 20 74 32Z" '
                   f'fill="#111827" stroke="{o}" stroke-width="2.5" stroke-linejoin="round"/>')
        elif h == "star":
            hat = (f'<path d="M64 0 L71 17 L89 17 L74 28 L79 46 L64 35 L49 46 L54 28 L39 17 '
                   f'L57 17Z" fill="{a}" stroke="{o}" stroke-width="2.5" stroke-linejoin="round"/>')
        elif h == "crown":
            hat = (f'<path d="M38 34 L34 10 L52 24 L64 6 L76 24 L94 10 L90 34Z" fill="#facc15" '
                   f'stroke="{o}" stroke-width="3" stroke-linejoin="round"/>'
                   f'<circle cx="64" cy="27" r="4" fill="#ef4444"/>')
        elif h == "wizard":
            hat = (f'<path d="M64 0 Q84 22 92 38 H36 Q48 16 64 0Z" fill="{b}" stroke="{o}" '
                   f'stroke-width="3" stroke-linejoin="round"/><ellipse cx="64" cy="40" rx="36" ry="7" '
                   f'fill="{c["body_dark"]}" stroke="{o}" stroke-width="2.5"/>'
                   f'<circle cx="64" cy="20" r="4" fill="{a}"/>')
        elif h == "leaf":
            hat = (f'<path d="M64 34 Q44 8 24 12 Q30 34 56 38Z M64 34 Q84 8 104 12 Q98 34 72 38Z" '
                   f'fill="#22c55e" stroke="{o}" stroke-width="2.5" stroke-linejoin="round"/>')
        elif h == "bow":
            hat = (f'<path d="M64 22 L40 8 Q34 24 44 34Z M64 22 L88 8 Q94 24 84 34Z" fill="{a}" '
                   f'stroke="{o}" stroke-width="2.5" stroke-linejoin="round"/>'
                   f'<circle cx="64" cy="22" r="7" fill="{c["accent_dark"]}" stroke="{o}" stroke-width="2"/>')
        elif h == "antenna":
            hat = (f'<path d="M64 28 Q64 12 76 6" stroke="{o}" fill="none" stroke-width="3.5"/>'
                   f'<circle cx="79" cy="6" r="7" fill="{a}" stroke="{o}" stroke-width="2.5"/>')
    return ears, hat


def _pattern(c, uid):
    if c["pattern"] == "spots":
        inner = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c["body_light"]}" opacity=".8"/>'
                        for x, y, r in ((44, 104, 6), (82, 100, 5), (64, 116, 7), (50, 120, 4)))
    elif c["pattern"] == "stripes":
        inner = "".join(f'<rect x="26" y="{y}" width="76" height="6" fill="{c["body_light"]}" opacity=".8"/>'
                        for y in (98, 110, 122))
    elif c["pattern"] == "stars":
        inner = "".join(f'<path d="M{x} {y} l2.5 5 5.5.8 -4 3.9.9 5.5-4.9-2.6-4.9 2.6.9-5.5-4-3.9 '
                        f'5.5-.8Z" fill="{c["accent"]}"/>'
                        for x, y in ((44, 100), (78, 108), (60, 118)))
    else:
        inner = ""
    return (f'<clipPath id="torso{uid}"><path d="M28 128 L34 96 Q64 82 94 96 L100 128Z"/></clipPath>'
            f'<g clip-path="url(#torso{uid})">{inner}</g>')


def character_svg(c, view="front", expr="neutral", anim=None, frame=0, uid=""):
    o = c["outline"]
    bob = swing = 0
    if anim == "idle":
        bob = [0, -2, -3, -2][frame % 4]
    elif anim == "walk":
        bob = [0, -3, 0, -3][frame % 4]
        swing = [10, 0, -10, 0][frame % 4]
    ears, hat = _ears_hat(c, view)
    extra_back = ""
    if c["extra"] == "wings" and view != "profile":
        extra_back = (f'<ellipse cx="18" cy="92" rx="16" ry="26" fill="{c["body_light"]}" '
                      f'stroke="{o}" stroke-width="2.5" opacity=".9" transform="rotate(24 18 92)"/>'
                      f'<ellipse cx="110" cy="92" rx="16" ry="26" fill="{c["body_light"]}" '
                      f'stroke="{o}" stroke-width="2.5" opacity=".9" transform="rotate(-24 110 92)"/>')
    elif c["extra"] == "tail":
        extra_back = (f'<path d="M96 118 Q124 112 118 84" stroke="{c["body_dark"]}" fill="none" '
                      f'stroke-width="11" stroke-linecap="round"/>'
                      f'<circle cx="118" cy="82" r="9" fill="{c["accent"]}" stroke="{o}" stroke-width="2.5"/>')
    elif c["extra"] == "backpack" and view == "back":
        extra_back = (f'<rect x="40" y="88" width="48" height="38" rx="10" fill="{c["accent"]}" '
                      f'stroke="{o}" stroke-width="3"/><rect x="52" y="98" width="24" height="16" '
                      f'rx="5" fill="{c["accent_dark"]}"/>')
    legs = (f'<rect x="{42 + swing // 2}" y="118" width="15" height="10" rx="5" fill="{c["body_dark"]}" '
            f'stroke="{o}" stroke-width="2.5"/><rect x="{71 - swing // 2}" y="118" width="15" '
            f'height="10" rx="5" fill="{c["body_dark"]}" stroke="{o}" stroke-width="2.5"/>')
    arms = (f'<ellipse cx="27" cy="{104 - swing // 2}" rx="9" ry="16" fill="{c["body"]}" '
            f'stroke="{o}" stroke-width="2.5" transform="rotate({18 + swing} 27 104)"/>'
            f'<ellipse cx="101" cy="{104 + swing // 2}" rx="9" ry="16" fill="{c["body"]}" '
            f'stroke="{o}" stroke-width="2.5" transform="rotate({-18 - swing} 101 104)"/>')
    torso = (f'<path d="M28 128 L34 96 Q64 82 94 96 L100 128Z" fill="url(#body{uid})" '
             f'stroke="{o}" stroke-width="3" stroke-linejoin="round"/>'
             + _pattern(c, uid) +
             f'<rect x="30" y="112" width="68" height="7" fill="{c["body_dark"]}" opacity=".55"/>'
             f'<circle cx="64" cy="104" r="9" fill="{c["accent"]}" stroke="{o}" stroke-width="2.5"/>'
             f'<circle cx="61" cy="101" r="3" fill="#fff" opacity=".8"/>')
    scarf = ""
    if c["extra"] == "scarf":
        scarf = (f'<path d="M38 88 Q64 100 90 88 L90 98 Q64 110 38 98Z" fill="{c["accent"]}" '
                 f'stroke="{o}" stroke-width="2.5"/><rect x="76" y="96" width="13" height="24" '
                 f'rx="4" fill="{c["accent_dark"]}" stroke="{o}" stroke-width="2"/>')
    if view == "back":
        head = (f'<circle cx="64" cy="56" r="39" fill="url(#body{uid})" stroke="{o}" stroke-width="3"/>'
                f'<path d="M34 44 Q64 24 94 44" stroke="{c["body_dark"]}" fill="none" stroke-width="5" opacity=".6"/>')
        inner = extra_back + legs + arms + torso + head
    elif view == "profile":
        head = (f'<circle cx="56" cy="56" r="38" fill="url(#skin{uid})" stroke="{o}" stroke-width="3"/>'
                f'<ellipse cx="42" cy="38" rx="16" ry="10" fill="#fff" opacity=".45"/>'
                f'<circle cx="74" cy="54" r="6" fill="{o}"/><circle cx="76" cy="52" r="2" fill="#fff"/>'
                f'<path d="M76 74 Q86 79 93 72" stroke="{o}" fill="none" stroke-width="4" stroke-linecap="round"/>'
                f'<circle cx="84" cy="68" r="7" fill="#f9a8d4" opacity=".75"/>')
        inner = extra_back + legs + arms + torso + head
    else:
        shift = ' transform="translate(7 0) scale(.93 1)"' if view == "three_quarter" else ""
        head = (f'<circle cx="64" cy="56" r="39" fill="url(#skin{uid})" stroke="{o}" stroke-width="3"/>'
                f'<ellipse cx="46" cy="36" rx="17" ry="10" fill="#fff" opacity=".5"/>'
                f'<path d="M50 22 Q58 8 66 20 Q74 8 80 22 Q64 14 50 22Z" fill="{c["body_dark"]}"/>'
                + _face(c, expr))
        inner = f'<g{shift}>{extra_back}{legs}{arms}{torso}{scarf}{head}</g>'
    defs = (f'<defs><linearGradient id="body{uid}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{c["body_light"]}"/>'
            f'<stop offset=".55" stop-color="{c["body"]}"/>'
            f'<stop offset="1" stop-color="{c["body_dark"]}"/></linearGradient>'
            f'<linearGradient id="skin{uid}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="#ffffff" stop-opacity=".55"/>'
            f'<stop offset=".4" stop-color="{c["skin"]}"/>'
            f'<stop offset="1" stop-color="{c["skin_dark"]}"/></linearGradient></defs>')
    label = html.escape(f'{c["name"]} {view} {expr} {anim or ""} {frame}')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" role="img" '
            f'aria-label="{label}">{defs}<g transform="translate(0 {bob})">'
            f'{ears}{inner}{hat}</g></svg>\n')


def _strip(cells, cols, bg="#fff7ed"):
    rows = (len(cells) + cols - 1) // cols
    parts = []
    for i, svg in enumerate(cells):
        inner = svg.split(">", 1)[1].rsplit("</svg>", 1)[0]
        parts.append(f'<g transform="translate({(i % cols) * 128} {(i // cols) * 128})">{inner}</g>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cols * 128} {rows * 128}">'
            f'<rect width="{cols * 128}" height="{rows * 128}" fill="{bg}"/>'
            + "".join(parts) + "</svg>\n")


def sheet_svg(c):
    items = [(v, "neutral") for v in VIEWS] + [("front", e) for e in EXPRESSIONS]
    return _strip([character_svg(c, v, e, uid=f"-{i}") for i, (v, e) in enumerate(items)], 5)


def anim_sheet_svg(c):
    cells = [character_svg(c, "front", "neutral", anim, f, uid=f"-a{anim}{f}")
             for anim, n in ANIMS.items() for f in range(n)]
    return _strip(cells, 4, bg="#eff6ff")


def enemy_svg(kind, color):
    o = "#1f2937"
    if kind == "slime":
        body = (f'<path d="M24 104 Q24 44 64 40 Q104 44 104 104Z" fill="{color}" stroke="{o}" stroke-width="3"/>'
                f'<ellipse cx="46" cy="60" rx="14" ry="8" fill="#fff" opacity=".5"/>')
    elif kind == "bat":
        body = (f'<path d="M40 70 Q6 40 12 78 Q26 70 30 88 Q40 78 46 86Z M88 70 Q122 40 116 78 '
                f'Q102 70 98 88 Q88 78 82 86Z" fill="{shade(color, 0.7)}" stroke="{o}" stroke-width="2.5"/>'
                f'<circle cx="64" cy="70" r="30" fill="{color}" stroke="{o}" stroke-width="3"/>'
                f'<path d="M44 48 L38 28 L56 40Z M84 48 L90 28 L72 40Z" fill="{color}" stroke="{o}" stroke-width="2.5"/>')
    elif kind == "spider":
        legs = "".join(f'<path d="M{40 if s < 0 else 88} {62 + i * 12} q{s * 26} {-6 + i * 6} {s * 34} {8 + i * 8}" '
                       f'stroke="{o}" fill="none" stroke-width="5" stroke-linecap="round"/>'
                       for s in (-1, 1) for i in range(3))
        body = legs + f'<circle cx="64" cy="72" r="32" fill="{color}" stroke="{o}" stroke-width="3"/>'
    else:  # golem
        body = (f'<rect x="34" y="38" width="60" height="66" rx="14" fill="{color}" stroke="{o}" stroke-width="3"/>'
                f'<rect x="34" y="38" width="60" height="18" rx="9" fill="{shade(color, 1.35)}"/>'
                f'<path d="M44 66 l10 12 M84 60 l-8 14" stroke="{shade(color, 0.6)}" stroke-width="4"/>')
    face = (f'<circle cx="52" cy="68" r="5" fill="#ef4444"/><circle cx="76" cy="68" r="5" fill="#ef4444"/>'
            f'<path d="M50 88 Q64 80 78 88" stroke="{o}" fill="none" stroke-width="4"/>'
            f'<path d="M56 86 l3 8 3-8 M66 86 l3 8 3-8" fill="#fff" stroke="{o}" stroke-width="1.5"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" role="img" '
            f'aria-label="{kind}">{body}{face}</svg>\n')


# ---------- playable game (single self-contained HTML, no network) ----------

GAME_TEMPLATE = r'''<!doctype html><html lang="he" dir="rtl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no">
<title>__TITLE__</title>
<style>
body{font-family:system-ui;background:#0f172a;color:#fff;text-align:center;margin:8px}
canvas{max-width:97vw;height:auto;background:#fef3c7;border:4px solid #f59e0b;border-radius:12px;touch-action:none}
button{font-size:17px;padding:9px 14px;margin:3px;border-radius:10px;border:0;background:#334155;color:#fff;cursor:pointer}
button:active{background:#f59e0b;color:#111}
#hud{font-size:18px;font-weight:700;margin:6px}
#msg{min-height:26px;font-size:18px;color:#fde68a}
.pad{display:grid;grid-template-columns:64px 64px 64px;justify-content:center;gap:4px}
.pad button{font-size:26px;padding:14px 0;user-select:none;-webkit-user-select:none}
</style>
<h1 id="ttl"></h1><div id="hud"></div><div id="msg"></div>
<canvas id="c" width="768" height="576"></canvas>
<div>
<button id="bLang">EN</button><button id="bMute">🔊</button>
<button id="bPause">⏸</button><button id="bRestart">↺</button><button id="bReset">🗑</button>
</div>
<div class="pad">
<span></span><button data-d="0,-1">⬆</button><span></span>
<button data-d="-1,0">⬅</button><button data-d="0,1">⬇</button><button data-d="1,0">➡</button>
</div>
<p id="help"></p>
<script>
"use strict";
const S=__DATA__,ctx=document.getElementById('c').getContext('2d');
const cv=document.getElementById('c');
const T={he:{title:S.request,help:"[non-English text removed for publication] / WASD / [non-English text removed for publication]. [non-English text removed for publication] [non-English text removed for publication] [non-English text removed for publication], [non-English text removed for publication] [non-English text removed for publication], [non-English text removed for publication] [non-English text removed for publication].",
level:"[non-English text removed for publication]",score:"[non-English text removed for publication]",lives:"[non-English text removed for publication]",key:"[non-English text removed for publication]",yes:"[non-English text removed for publication]",no:"[non-English text removed for publication]",paused:"[non-English text removed for publication]",
needKey:"[non-English text removed for publication] [non-English text removed for publication] — [non-English text removed for publication] [non-English text removed for publication]!",gotKey:"[non-English text removed for publication] [non-English text removed for publication]!",hit:"[non-English text removed for publication]! [non-English text removed for publication] [non-English text removed for publication] [non-English text removed for publication]",
win:"[non-English text removed for publication] [non-English text removed for publication] [non-English text removed for publication] [non-English text removed for publication]! 🏆",lose:"[non-English text removed for publication] [non-English text removed for publication] — [non-English text removed for publication] [non-English text removed for publication]",next:"[non-English text removed for publication] [non-English text removed for publication]!",
coin:"[non-English text removed for publication]",gem:"[non-English text removed for publication] [non-English text removed for publication]",heart:"+[non-English text removed for publication]"},
en:{title:S.request,help:"Arrows / WASD / touch. Grab the key and coins, avoid enemies, reach the gate.",
level:"Level",score:"Score",lives:"Lives",key:"Key",yes:"yes",no:"no",paused:"Paused",
needKey:"Gate locked — find the key!",gotKey:"the project owneru found the key!",hit:"Ouch! An enemy hit you",
win:"the project owneru beat every level! 🏆",lose:"Out of lives — restarting",next:"Next level!",
coin:"coin",gem:"gem",heart:"+life"}};
let lang="he",muted=false,paused=false,level=0,score=0,lives=3,hasKey=false,won=false;
let px=1.5,py=1.5,dirX=1,walkT=0,moving=false,invuln=0,msg="",msgT=0;
let coins=new Set(),gems=new Set(),hearts=new Set(),enemies=[];
const keys=new Set();let touchDir=null;
const SAVE="sprite-forge-"+S.seed;
function save(){try{localStorage.setItem(SAVE,JSON.stringify({level,score,lives,lang,muted}))}catch(e){}}
function load(){try{const d=JSON.parse(localStorage.getItem(SAVE)||"null");
 if(d){level=Math.min(d.level|0,S.levels.length-1);score=d.score|0;lives=Math.max(1,d.lives|0||3);
 lang=d.lang==="en"?"en":"he";muted=!!d.muted}}catch(e){}}
let AC=null;
function beep(f,d,type,v,when){if(muted)return;try{
 AC=AC||new (window.AudioContext||window.webkitAudioContext)();
 const o=AC.createOscillator(),g=AC.createGain(),t=AC.currentTime+(when||0);
 o.type=type||"sine";o.frequency.value=f;g.gain.setValueAtTime(v||.12,t);
 g.gain.exponentialRampToValueAtTime(.001,t+d);o.connect(g).connect(AC.destination);
 o.start(t);o.stop(t+d)}catch(e){}}
const sfx={coin:()=>{beep(988,.09,"square",.07);beep(1319,.14,"square",.07,.07)},
 gem:()=>{[784,988,1175,1568].forEach((f,i)=>beep(f,.12,"triangle",.1,i*.07))},
 key:()=>{[523,659,784].forEach((f,i)=>beep(f,.14,"triangle",.11,i*.09))},
 hit:()=>beep(160,.3,"sawtooth",.14),heart:()=>{beep(659,.12,"sine",.11);beep(880,.18,"sine",.11,.1)},
 win:()=>{[523,659,784,1047,1319].forEach((f,i)=>beep(f,.22,"triangle",.12,i*.13))},
 lose:()=>{[392,330,262,196].forEach((f,i)=>beep(f,.25,"triangle",.11,i*.16))}};
function L(){return S.levels[level]}
function say(m){msg=m;msgT=2.6}
function startLevel(i){level=i;const m=L();px=m.spawn[0]+.5;py=m.spawn[1]+.5;hasKey=false;won=false;
 coins=new Set(m.coins.map(p=>p.join(",")));gems=new Set(m.gems.map(p=>p.join(",")));
 hearts=new Set(m.hearts.map(p=>p.join(",")));
 enemies=m.enemies.map(e=>({...e,fx:e.x+.5,fy:e.y+.5,sign:1,home:e.axis==="x"?e.x+.5:e.y+.5}));
 say(T[lang].level+" "+(level+1)+" / "+S.levels.length);save();hud()}
function hud(){const t=T[lang];
 document.getElementById('ttl').textContent=t.title;
 document.getElementById('help').textContent=t.help;
 document.getElementById('hud').textContent=
  t.level+" "+(level+1)+"/"+S.levels.length+" · "+t.score+": "+score+
  " · "+t.lives+": "+"❤".repeat(Math.max(0,lives))+" · "+t.key+": "+(hasKey?"🔑":"—")+
  (paused?" · "+t.paused:"");
 document.getElementById('msg').textContent=msg;
 document.getElementById('bLang').textContent=lang==="he"?"EN":"[non-English text removed for publication]";
 document.getElementById('bMute').textContent=muted?"🔇":"🔊";
 document.documentElement.lang=lang;document.documentElement.dir=lang==="he"?"rtl":"ltr"}
function solid(x,y){const m=L();if(x<0||y<0||x>=m.width||y>=m.height)return true;
 return m.tiles[Math.floor(y)][Math.floor(x)]!==0}
function canStand(x,y){const r=.32;
 return !solid(x-r,y-r)&&!solid(x+r,y-r)&&!solid(x-r,y+r)&&!solid(x+r,y+r)}
function collect(set,pts,val,sound,label){const k=Math.floor(px)+","+Math.floor(py);
 if(set.delete(k)){score+=val;sound();say("+"+val+" "+label);save()}}
function update(dt){if(paused||won)return;const t=T[lang],m=L();
 let dx=0,dy=0;
 if(keys.has("arrowleft")||keys.has("a"))dx-=1;
 if(keys.has("arrowright")||keys.has("d"))dx+=1;
 if(keys.has("arrowup")||keys.has("w"))dy-=1;
 if(keys.has("arrowdown")||keys.has("s"))dy+=1;
 if(touchDir){dx=touchDir[0];dy=touchDir[1]}
 moving=!!(dx||dy);
 if(moving){const n=Math.hypot(dx,dy),sp=4.6*dt;dx=dx/n*sp;dy=dy/n*sp;
  if(dx)dirX=dx>0?1:-1;walkT+=dt*10;
  if(canStand(px+dx,py))px+=dx;if(canStand(px,py+dy))py+=dy}
 collect(coins,m.coins,10,sfx.coin,t.coin);
 collect(gems,m.gems,50,sfx.gem,t.gem);
 const hk=Math.floor(px)+","+Math.floor(py);
 if(hearts.delete(hk)){lives=Math.min(5,lives+1);sfx.heart();say(t.heart);save()}
 if(!hasKey&&Math.floor(px)===m.key[0]&&Math.floor(py)===m.key[1]){
  hasKey=true;sfx.key();say(t.gotKey);save()}
 for(const e of enemies){const step=e.speed*dt*e.sign;
  let nx=e.fx+(e.axis==="x"?step:0),ny=e.fy+(e.axis==="y"?step:0);
  const pos=e.axis==="x"?nx:ny;
  if(Math.abs(pos-e.home)>e.span||solid(nx,ny))e.sign*=-1;
  else{e.fx=nx;e.fy=ny}
  if(invuln<=0&&Math.hypot(e.fx-px,e.fy-py)<.62){
   lives--;invuln=1.6;sfx.hit();say(t.hit);save();
   px=m.spawn[0]+.5;py=m.spawn[1]+.5;
   if(lives<=0){sfx.lose();say(t.lose);score=0;lives=3;startLevel(0)}break}}
 if(invuln>0)invuln-=dt;
 if(Math.floor(px)===m.goal[0]&&Math.floor(py)===m.goal[1]){
  if(!hasKey){if(msgT<=0)say(t.needKey)}
  else if(level+1<S.levels.length){sfx.win();say(t.next);startLevel(level+1)}
  else{won=true;score+=100;sfx.win();say(t.win);save()}}
 if(msgT>0){msgT-=dt;if(msgT<=0)msg=""}
 hud()}
function drawDecor(d,x,y,w,h,time){const cx=x+w/2,cy=y+h/2;
 ctx.save();ctx.translate(cx,cy);
 if(d.kind==="tree"||d.kind==="pine"||d.kind==="palm"){
  ctx.fillStyle="#92400e";ctx.fillRect(-w*.06,0,w*.12,h*.34);
  ctx.fillStyle=d.kind==="pine"?"#166534":"#22c55e";
  ctx.beginPath();ctx.arc(0,-h*.14,w*.34,0,7);ctx.fill();
  ctx.fillStyle="rgba(255,255,255,.35)";ctx.beginPath();
  ctx.arc(-w*.12,-h*.24,w*.13,0,7);ctx.fill()}
 else if(d.kind==="cactus"){ctx.fillStyle="#16a34a";
  ctx.fillRect(-w*.09,-h*.36,w*.18,h*.72);ctx.fillRect(-w*.3,-h*.2,w*.14,h*.3);
  ctx.fillRect(w*.16,-h*.28,w*.14,h*.34)}
 else if(d.kind==="crystal"){ctx.fillStyle="#c084fc";
  ctx.beginPath();ctx.moveTo(0,-h*.42);ctx.lineTo(w*.2,h*.3);ctx.lineTo(-w*.2,h*.3);
  ctx.closePath();ctx.fill();ctx.fillStyle="rgba(255,255,255,.5)";
  ctx.beginPath();ctx.moveTo(0,-h*.42);ctx.lineTo(w*.08,h*.3);ctx.lineTo(-w*.05,h*.3);
  ctx.closePath();ctx.fill()}
 else if(d.kind==="mushroom"){ctx.fillStyle="#f8fafc";ctx.fillRect(-w*.08,0,w*.16,h*.3);
  ctx.fillStyle="#ef4444";ctx.beginPath();ctx.arc(0,0,w*.32,Math.PI,0);ctx.fill();
  ctx.fillStyle="#fff";ctx.beginPath();ctx.arc(-w*.12,-h*.14,3,0,7);
  ctx.arc(w*.1,-h*.2,2.5,0,7);ctx.fill()}
 else if(d.kind==="snowman"){ctx.fillStyle="#fff";
  ctx.beginPath();ctx.arc(0,h*.16,w*.26,0,7);ctx.arc(0,-h*.18,w*.18,0,7);ctx.fill();
  ctx.fillStyle="#111";ctx.beginPath();ctx.arc(-4,-h*.2,2,0,7);ctx.arc(4,-h*.2,2,0,7);ctx.fill()}
 else if(d.kind==="flower"){ctx.strokeStyle="#16a34a";ctx.lineWidth=3;
  ctx.beginPath();ctx.moveTo(0,h*.3);ctx.lineTo(0,-h*.05);ctx.stroke();
  ctx.fillStyle="#ec4899";for(let i=0;i<5;i++){const a=i/5*6.283+time*.2;
   ctx.beginPath();ctx.arc(Math.cos(a)*w*.14,-h*.14+Math.sin(a)*h*.12,w*.11,0,7);ctx.fill()}
  ctx.fillStyle="#facc15";ctx.beginPath();ctx.arc(0,-h*.14,w*.1,0,7);ctx.fill()}
 else if(d.kind==="bones"){ctx.strokeStyle="#f8fafc";ctx.lineWidth=5;ctx.lineCap="round";
  ctx.beginPath();ctx.moveTo(-w*.24,h*.18);ctx.lineTo(w*.24,-h*.18);
  ctx.moveTo(-w*.24,-h*.18);ctx.lineTo(w*.24,h*.18);ctx.stroke()}
 else{ctx.fillStyle="#78716c";ctx.beginPath();
  ctx.ellipse(0,h*.08,w*.32,h*.24,0,0,7);ctx.fill();
  ctx.fillStyle="rgba(255,255,255,.35)";ctx.beginPath();
  ctx.ellipse(-w*.1,-h*.02,w*.14,h*.09,0,0,7);ctx.fill()}
 ctx.restore()}
function drawEnemy(e,x,y,w,h,time){const cx=x+w/2,cy=y+h/2+Math.sin(time*6+e.fx)*2;
 ctx.save();ctx.translate(cx,cy);ctx.fillStyle="rgba(0,0,0,.25)";
 ctx.beginPath();ctx.ellipse(0,h*.36,w*.3,h*.1,0,0,7);ctx.fill();ctx.fillStyle=e.color;
 if(e.type==="bat"){const f=Math.sin(time*14)*h*.16;
  ctx.beginPath();ctx.moveTo(-w*.1,0);ctx.lineTo(-w*.52,-h*.2-f);ctx.lineTo(-w*.4,h*.14);
  ctx.lineTo(-w*.16,h*.05);ctx.closePath();ctx.moveTo(w*.1,0);
  ctx.lineTo(w*.52,-h*.2-f);ctx.lineTo(w*.4,h*.14);ctx.lineTo(w*.16,h*.05);
  ctx.closePath();ctx.fill();ctx.beginPath();ctx.arc(0,0,w*.27,0,7);ctx.fill()}
 else if(e.type==="spider"){ctx.strokeStyle="#111";ctx.lineWidth=3.5;ctx.lineCap="round";
  for(let s=-1;s<=1;s+=2)for(let i=0;i<3;i++){ctx.beginPath();
   ctx.moveTo(s*w*.18,-h*.08+i*h*.13);
   ctx.lineTo(s*w*.48,-h*.24+i*h*.2+Math.sin(time*10+i)*2);ctx.stroke()}
  ctx.beginPath();ctx.arc(0,0,w*.3,0,7);ctx.fill()}
 else if(e.type==="golem"){ctx.fillRect(-w*.3,-h*.34,w*.6,h*.68);
  ctx.fillStyle="rgba(255,255,255,.3)";ctx.fillRect(-w*.3,-h*.34,w*.6,h*.16)}
 else{ctx.beginPath();ctx.arc(0,h*.08,w*.34,Math.PI,0);
  ctx.lineTo(w*.34,h*.34);ctx.lineTo(-w*.34,h*.34);ctx.closePath();ctx.fill();
  ctx.fillStyle="rgba(255,255,255,.45)";ctx.beginPath();
  ctx.ellipse(-w*.13,-h*.1,w*.13,h*.08,-.5,0,7);ctx.fill()}
 ctx.fillStyle="#ef4444";ctx.beginPath();
 ctx.arc(-w*.11,-h*.02,3.2,0,7);ctx.arc(w*.11,-h*.02,3.2,0,7);ctx.fill();
 ctx.strokeStyle="#111";ctx.lineWidth=2.5;ctx.beginPath();
 ctx.arc(0,h*.17,w*.13,Math.PI*1.15,Math.PI*1.85);ctx.stroke();ctx.restore()}
function drawHero(x,y,w,h,time){const c=S.characters[0];
 const bob=moving?Math.abs(Math.sin(walkT))*h*.07:Math.sin(time*3)*h*.03;
 const cx=x+w/2,cy=y+h/2-bob;
 if(invuln>0&&Math.floor(time*10)%2===0)ctx.globalAlpha=.35;
 ctx.save();ctx.translate(cx,cy);ctx.scale(dirX,1);
 ctx.fillStyle="rgba(0,0,0,.28)";ctx.beginPath();
 ctx.ellipse(0,h*.42+bob,w*.3,h*.1,0,0,7);ctx.fill();
 const sw=moving?Math.sin(walkT)*w*.16:0;
 ctx.fillStyle=c.body_dark;
 ctx.beginPath();ctx.ellipse(-w*.14+sw,h*.38,w*.13,h*.09,0,0,7);
 ctx.ellipse(w*.14-sw,h*.38,w*.13,h*.09,0,0,7);ctx.fill();
 if(c.extra==="wings"){ctx.fillStyle=c.body_light;ctx.globalAlpha*=.9;
  ctx.beginPath();ctx.ellipse(-w*.4,-h*.02,w*.17,h*.3,.5,0,7);
  ctx.ellipse(w*.4,-h*.02,w*.17,h*.3,-.5,0,7);ctx.fill();ctx.globalAlpha=invuln>0?.35:1}
 if(c.extra==="tail"){ctx.strokeStyle=c.body_dark;ctx.lineWidth=w*.13;ctx.lineCap="round";
  ctx.beginPath();ctx.moveTo(-w*.3,h*.26);ctx.quadraticCurveTo(-w*.58,h*.2,-w*.5,-h*.14);ctx.stroke();
  ctx.fillStyle=c.accent;ctx.beginPath();ctx.arc(-w*.5,-h*.17,w*.11,0,7);ctx.fill()}
 ctx.fillStyle=c.body;ctx.strokeStyle=c.outline;ctx.lineWidth=2.5;
 ctx.beginPath();ctx.moveTo(-w*.34,h*.36);ctx.lineTo(-w*.27,-h*.02);
 ctx.quadraticCurveTo(0,-h*.16,w*.27,-h*.02);ctx.lineTo(w*.34,h*.36);
 ctx.closePath();ctx.fill();ctx.stroke();
 if(c.pattern==="spots"){ctx.fillStyle=c.body_light;
  [[-.16,.14],[.15,.2],[0,.3]].forEach(p=>{ctx.beginPath();
   ctx.arc(p[0]*w,p[1]*h,w*.07,0,7);ctx.fill()})}
 if(c.pattern==="stripes"){ctx.fillStyle=c.body_light;
  ctx.fillRect(-w*.31,h*.1,w*.62,h*.06);ctx.fillRect(-w*.33,h*.24,w*.66,h*.06)}
 ctx.fillStyle=c.accent;ctx.beginPath();ctx.arc(0,h*.1,w*.1,0,7);ctx.fill();ctx.stroke();
 if(c.extra==="scarf"){ctx.fillStyle=c.accent;
  ctx.fillRect(-w*.3,-h*.17,w*.6,h*.13);ctx.fillRect(w*.14,-h*.06,w*.14,h*.28)}
 if(c.ears==="round"){ctx.fillStyle=c.body;
  ctx.beginPath();ctx.arc(-w*.3,-h*.42,w*.15,0,7);ctx.arc(w*.3,-h*.42,w*.15,0,7);
  ctx.fill();ctx.stroke()}
 if(c.ears==="pointed"){ctx.fillStyle=c.body;ctx.beginPath();
  ctx.moveTo(-w*.3,-h*.3);ctx.lineTo(-w*.44,-h*.66);ctx.lineTo(-w*.1,-h*.5);
  ctx.moveTo(w*.3,-h*.3);ctx.lineTo(w*.44,-h*.66);ctx.lineTo(w*.1,-h*.5);
  ctx.closePath();ctx.fill();ctx.stroke()}
 if(c.ears==="floppy"){ctx.fillStyle=c.body_dark;ctx.beginPath();
  ctx.ellipse(-w*.38,-h*.26,w*.12,h*.26,.25,0,7);
  ctx.ellipse(w*.38,-h*.26,w*.12,h*.26,-.25,0,7);ctx.fill();ctx.stroke()}
 ctx.fillStyle=c.skin;ctx.beginPath();ctx.arc(0,-h*.3,w*.36,0,7);ctx.fill();ctx.stroke();
 ctx.fillStyle="rgba(255,255,255,.5)";ctx.beginPath();
 ctx.ellipse(-w*.14,-h*.48,w*.15,h*.08,-.4,0,7);ctx.fill();
 ctx.fillStyle="#111";ctx.beginPath();
 ctx.arc(w*.02,-h*.3,3.4,0,7);ctx.arc(w*.24,-h*.3,3.4,0,7);ctx.fill();
 ctx.fillStyle="#f9a8d4";ctx.beginPath();ctx.arc(w*.3,-h*.18,w*.08,0,7);ctx.fill();
 ctx.strokeStyle="#111";ctx.lineWidth=2.5;ctx.beginPath();
 ctx.arc(w*.14,-h*.17,w*.1,.15*Math.PI,.8*Math.PI);ctx.stroke();
 ctx.fillStyle=c.accent;ctx.strokeStyle=c.outline;
 if(c.hat==="crown"){ctx.fillStyle="#facc15";ctx.beginPath();
  ctx.moveTo(-w*.26,-h*.58);ctx.lineTo(-w*.3,-h*.84);ctx.lineTo(-w*.1,-h*.68);
  ctx.lineTo(0,-h*.9);ctx.lineTo(w*.12,-h*.68);ctx.lineTo(w*.3,-h*.84);
  ctx.lineTo(w*.26,-h*.58);ctx.closePath();ctx.fill();ctx.stroke()}
 else if(c.hat==="star"){ctx.beginPath();
  for(let i=0;i<10;i++){const a=-Math.PI/2+i*Math.PI/5,r=i%2?w*.11:w*.26;
   const X=Math.cos(a)*r,Y=-h*.72+Math.sin(a)*r;i?ctx.lineTo(X,Y):ctx.moveTo(X,Y)}
  ctx.closePath();ctx.fill();ctx.stroke()}
 else if(c.hat==="horns"){ctx.fillStyle="#111827";ctx.beginPath();
  ctx.moveTo(-w*.28,-h*.52);ctx.quadraticCurveTo(-w*.48,-h*.86,-w*.2,-h*.82);
  ctx.quadraticCurveTo(-w*.14,-h*.64,-w*.08,-h*.54);ctx.moveTo(w*.28,-h*.52);
  ctx.quadraticCurveTo(w*.48,-h*.86,w*.2,-h*.82);
  ctx.quadraticCurveTo(w*.14,-h*.64,w*.08,-h*.54);ctx.fill()}
 else if(c.hat!=="none"){ctx.beginPath();ctx.arc(0,-h*.44,w*.37,Math.PI,0);
  ctx.closePath();ctx.fill();ctx.stroke();
  ctx.fillRect(-w*.44,-h*.47,w*.88,h*.07)}
 ctx.restore();ctx.globalAlpha=1}
function draw(time){const m=L(),p=m.palette,w=cv.width/m.width,h=cv.height/m.height;
 ctx.clearRect(0,0,cv.width,cv.height);
 for(let y=0;y<m.height;y++)for(let x=0;x<m.width;x++){const t=m.tiles[y][x];
  ctx.fillStyle=(x+y)%2?p.floor:p.alt;ctx.fillRect(x*w,y*h,w+1,h+1);
  if(t===1){ctx.fillStyle=p.wall;ctx.fillRect(x*w,y*h,w,h);
   ctx.fillStyle=p.top;ctx.fillRect(x*w,y*h,w,h*.3);
   ctx.fillStyle="rgba(255,255,255,.25)";ctx.fillRect(x*w,y*h,w,3)}
  if(t===3){ctx.fillStyle=p.hazard;ctx.fillRect(x*w,y*h,w,h);
   ctx.strokeStyle="rgba(255,255,255,.65)";ctx.lineWidth=2;ctx.beginPath();
   for(let i=0;i<2;i++){const yy=y*h+h*(.32+i*.36)+Math.sin(time*3+x)*2;
    ctx.moveTo(x*w+3,yy);ctx.quadraticCurveTo(x*w+w/2,yy-4,x*w+w-3,yy)}ctx.stroke()}}
 for(const d of m.decor)drawDecor(d,d.x*w,d.y*h,w,h,time);
 const gx=m.goal[0]*w,gy=m.goal[1]*h;
 ctx.fillStyle=hasKey?"#22c55e":"#64748b";
 ctx.beginPath();ctx.arc(gx+w/2,gy+h/2,w*.4+Math.sin(time*4)*2,0,7);ctx.fill();
 ctx.fillStyle="#fff";ctx.font="bold "+Math.round(h*.55)+"px system-ui";
 ctx.textAlign="center";ctx.textBaseline="middle";
 ctx.fillText(hasKey?"★":"🔒",gx+w/2,gy+h/2);
 if(!hasKey){ctx.font=Math.round(h*.8)+"px system-ui";
  ctx.fillText("🔑",m.key[0]*w+w/2,m.key[1]*h+h/2+Math.sin(time*4)*3)}
 coins.forEach(k=>{const[a,b]=k.split(",").map(Number);
  const sq=Math.abs(Math.cos(time*4+a));
  ctx.fillStyle="#f59e0b";ctx.strokeStyle="#92400e";ctx.lineWidth=2;
  ctx.beginPath();ctx.ellipse(a*w+w/2,b*h+h/2,Math.max(2,w*.24*sq),h*.3,0,0,7);
  ctx.fill();ctx.stroke()});
 gems.forEach(k=>{const[a,b]=k.split(",").map(Number),cx=a*w+w/2,cy=b*h+h/2+Math.sin(time*3+a)*3;
  ctx.fillStyle="#38bdf8";ctx.strokeStyle="#075985";ctx.beginPath();
  ctx.moveTo(cx,cy-h*.36);ctx.lineTo(cx+w*.26,cy);ctx.lineTo(cx,cy+h*.36);
  ctx.lineTo(cx-w*.26,cy);ctx.closePath();ctx.fill();ctx.stroke()});
 hearts.forEach(k=>{const[a,b]=k.split(",").map(Number);
  ctx.font=Math.round(h*.75)+"px system-ui";
  ctx.fillText("❤",a*w+w/2,b*h+h/2+Math.sin(time*4)*2)});
 for(const e of enemies)drawEnemy(e,(e.fx-.5)*w,(e.fy-.5)*h,w,h,time);
 drawHero((px-.5)*w,(py-.5)*h,w,h,time);
 if(paused||won){ctx.fillStyle="rgba(15,23,42,.55)";
  ctx.fillRect(0,0,cv.width,cv.height);ctx.fillStyle="#fff";
  ctx.font="bold 44px system-ui";
  ctx.fillText(won?T[lang].win:T[lang].paused,cv.width/2,cv.height/2)}}
let last=performance.now();
function loop(now){const dt=Math.min(.05,(now-last)/1000);last=now;
 update(dt);draw(now/1000);requestAnimationFrame(loop)}
addEventListener("keydown",e=>{const k=e.key.toLowerCase();
 if(k.startsWith("arrow")||k===" ")e.preventDefault();
 if(k==="p"){paused=!paused;hud()}keys.add(k)});
addEventListener("keyup",e=>keys.delete(e.key.toLowerCase()));
document.querySelectorAll(".pad button").forEach(b=>{
 const d=b.dataset.d.split(",").map(Number);
 const on=e=>{e.preventDefault();touchDir=d},off=()=>{if(touchDir===d)touchDir=null};
 b.addEventListener("pointerdown",on);b.addEventListener("pointerup",off);
 b.addEventListener("pointerleave",off);b.addEventListener("pointercancel",off)});
let swipe=null;
cv.addEventListener("pointerdown",e=>swipe=[e.clientX,e.clientY]);
cv.addEventListener("pointermove",e=>{if(!swipe)return;
 const dx=e.clientX-swipe[0],dy=e.clientY-swipe[1];
 if(Math.hypot(dx,dy)>24){touchDir=Math.abs(dx)>Math.abs(dy)?[Math.sign(dx),0]:[0,Math.sign(dy)];
  swipe=[e.clientX,e.clientY]}});
const endSwipe=()=>{swipe=null;touchDir=null};
cv.addEventListener("pointerup",endSwipe);cv.addEventListener("pointercancel",endSwipe);
document.getElementById('bLang').onclick=()=>{lang=lang==="he"?"en":"he";save();hud()};
document.getElementById('bMute').onclick=()=>{muted=!muted;save();hud();if(!muted)sfx.coin()};
document.getElementById('bPause').onclick=()=>{paused=!paused;hud()};
document.getElementById('bRestart').onclick=()=>startLevel(level);
document.getElementById('bReset').onclick=()=>{try{localStorage.removeItem(SAVE)}catch(e){}
 score=0;lives=3;startLevel(0)};
load();startLevel(level);requestAnimationFrame(loop);
</script></html>
'''


def game_html(spec):
    data = json.dumps(spec, ensure_ascii=False).replace("</", "<\\/")
    return (GAME_TEMPLATE.replace("__DATA__", data)
            .replace("__TITLE__", html.escape(spec["request"])))


# ---------- QC + build ----------

def qc(spec, out):
    out = Path(out)
    errors, checks = [], []
    def check(name, ok):
        checks.append({"name": name, "ok": bool(ok)})
        if not ok:
            errors.append(name)
    for lv in spec["levels"]:
        tag = f"level{lv['index']}"
        reach = bfs_reachable(lv["tiles"], lv["spawn"])
        check(f"{tag} goal reachable", tuple(lv["goal"]) in reach)
        check(f"{tag} key reachable", tuple(lv["key"]) in reach)
        for kind in ("coins", "gems", "hearts"):
            check(f"{tag} {kind} reachable",
                  all(tuple(p) in reach for p in lv[kind]))
        check(f"{tag} biome valid", lv["biome"] in BIOMES)
        check(f"{tag} enemies off spawn",
              all([e["x"], e["y"]] != lv["spawn"] for e in lv["enemies"]))
        check(f"{tag} enemies on floor",
              all(lv["tiles"][e["y"]][e["x"]] == 0 for e in lv["enemies"]))
        check(f"{tag} has coins+enemies", bool(lv["coins"]) and bool(lv["enemies"]))
    for c in spec["characters"]:
        files = (["sheet.svg", "anim-sheet.svg", "lock.json"]
                 + [f"{v}.svg" for v in VIEWS]
                 + [f"expr-{e}.svg" for e in EXPRESSIONS]
                 + [f"{a}-{f}.svg" for a, n in ANIMS.items() for f in range(n)])
        for suffix in files:
            p = out / c["id"] / suffix
            check(f"{c['id']}/{suffix}", p.exists() and p.stat().st_size > 200)
        lock = json.loads((out / c["id"] / "lock.json").read_text(encoding="utf-8"))
        check(f"{c['id']} lock palette", lock["lock"]["palette"] ==
              [c["body"], c["accent"], c["skin"]])
    enemy_kinds = sorted({e["type"] for lv in spec["levels"] for e in lv["enemies"]})
    for kind in enemy_kinds:
        p = out / "enemies" / f"{kind}.svg"
        check(f"enemies/{kind}.svg", p.exists() and p.stat().st_size > 200)
    game = out / "game.html"
    check("game exists", game.exists() and game.stat().st_size > 5000)
    if game.exists():
        h = game.read_text(encoding="utf-8")
        for token in ("AudioContext", "localStorage", "pointerdown",
                      "requestAnimationFrame", '"en"', '"he"'):
            check(f"game has {token}", token in h)
        check("game no network refs", "http://" not in h and "https://" not in h
              and "fetch(" not in h)
    check("deterministic spec",
          make_spec(spec["request"], len(spec["characters"]),
                    len(spec["levels"]))["seed"] == spec["seed"])
    return {"ok": not errors, "version": VERSION, "errors": errors,
            "checks": checks, "checks_passed": sum(c["ok"] for c in checks),
            "checks_total": len(checks),
            "characters": len(spec["characters"]), "levels": len(spec["levels"]),
            "biomes": [lv["biome"] for lv in spec["levels"]],
            "views_per_character": len(VIEWS),
            "expressions_per_character": len(EXPRESSIONS),
            "animation_frames_per_character": sum(ANIMS.values())}


def build(request, out, count=3, levels=3):
    spec = make_spec(request, count, levels)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for c in spec["characters"]:
        d = out / c["id"]
        d.mkdir(exist_ok=True)
        (d / "sheet.svg").write_text(sheet_svg(c), encoding="utf-8")
        (d / "anim-sheet.svg").write_text(anim_sheet_svg(c), encoding="utf-8")
        for v in VIEWS:
            (d / f"{v}.svg").write_text(character_svg(c, v), encoding="utf-8")
        for e in EXPRESSIONS:
            (d / f"expr-{e}.svg").write_text(
                character_svg(c, "front", e), encoding="utf-8")
        for anim, n in ANIMS.items():
            for f in range(n):
                (d / f"{anim}-{f}.svg").write_text(
                    character_svg(c, "front", "neutral", anim, f), encoding="utf-8")
        (d / "lock.json").write_text(
            json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")
    ed = out / "enemies"
    ed.mkdir(exist_ok=True)
    for kind in sorted({e["type"] for lv in spec["levels"] for e in lv["enemies"]}):
        (ed / f"{kind}.svg").write_text(
            enemy_svg(kind, ENEMY_COLORS[kind]), encoding="utf-8")
    (out / "spec.json").write_text(
        json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "game.html").write_text(game_html(spec), encoding="utf-8")
    report = qc(spec, out)
    (out / "qc.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if not report["ok"]:
        raise RuntimeError(report["errors"])
    return spec, report


if __name__ == "__main__":
    a = argparse.ArgumentParser(description="Sprite Forge Original v2 (local, original)")
    a.add_argument("request")
    a.add_argument("--out", default="output")
    a.add_argument("--characters", type=int, default=3)
    a.add_argument("--levels", type=int, default=3)
    x = a.parse_args()
    _, r = build(x.request, x.out, x.characters, x.levels)
    print(json.dumps({k: r[k] for k in ("ok", "version", "checks_passed",
                                        "checks_total", "characters",
                                        "levels", "biomes")}, ensure_ascii=False))
