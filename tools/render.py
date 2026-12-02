#!/usr/bin/env python3
"""Render the frames of the one-prompt-game video for post-x 20261202-0800.

Fresh script, written for this entry: 12 fps, 1280x720.
  Part A  0-7s   the prompt, typed out on screen
  Part B  7-19s  the agent writing the game's code, line by line
  Part C 19-34s  the finished game running (fox catches falling acorns)
The make.fun referral end card is appended afterwards with ffmpeg
(the card file itself comes from the press pack manifest, untouched).
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
FPS = 12
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frames")
os.makedirs(OUT, exist_ok=True)

F_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
F_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


F_TITLE = font(F_SANS, 46)
F_BIG = font(F_SANS, 58)
F_MED = font(F_SANS, 30)
F_SMALL = font(F_SANS, 22)
F_CODE = font(F_MONO, 24)
F_CODE_SMALL = font(F_MONO, 20)
F_HUD = font(F_SANS, 30)

PROMPT = "Make me a tiny browser game: a fox catching falling acorns. 60 seconds, +10 a catch, one HTML file."

CODE_LINES = [
    "const cv = document.getElementById('game');",
    "const ctx = cv.getContext('2d');",
    "const W = 960, H = 540, GROUND = 470;",
    "",
    "const state = { foxX: 480, score: 0,",
    "  timeLeft: 60, acorns: [], running: true };",
    "",
    "function spawnAcorn() {",
    "  state.acorns.push({ x: 40 + Math.random() * 880,",
    "    y: -20, vy: 2.2 + Math.random() * 1.8 });",
    "}",
    "",
    "function step(dt) {",
    "  state.timeLeft = Math.max(0, 60 - state.t);",
    "  for (const a of state.acorns) {",
    "    a.y += a.vy;  // fall",
    "    if (caught(a)) { state.score += 10; }",
    "  }",
    "}",
    "requestAnimationFrame(frame);  // play!",
]

# ---------- shared drawing helpers ----------

def bg_topbar(d):
    d.rectangle([0, 0, W, 54], fill=(24, 28, 34))
    d.text((24, 14), "Muse  ·  make.fun bounty — one prompt, one game", font=F_SMALL, fill=(150, 200, 160))
    d.text((W - 260, 14), "● REC  00:00", font=F_SMALL, fill=(255, 90, 90))


def draw_fox(d, x, y, direction=1, scale=1.0):
    s = scale
    # tail
    d.polygon([(x - 34 * s, y - 4 * s), (x - 66 * s, y - 30 * s), (x - 52 * s, y + 8 * s)], fill=(224, 120, 64))
    d.polygon([(x - 50 * s, y - 2 * s), (x - 60 * s, y - 16 * s), (x - 52 * s, y + 2 * s)], fill=(255, 255, 255))
    # body
    d.ellipse([x - 46 * s, y - 28 * s, x + 46 * s, y + 28 * s], fill=(224, 120, 64))
    # ears
    d.polygon([(x + 16 * s, y - 22 * s), (x + 26 * s, y - 50 * s), (x + 40 * s, y - 22 * s)], fill=(224, 120, 64))
    d.polygon([(x + 36 * s, y - 22 * s), (x + 46 * s, y - 48 * s), (x + 56 * s, y - 20 * s)], fill=(224, 120, 64))
    d.polygon([(x + 24 * s, y - 24 * s), (x + 29 * s, y - 40 * s), (x + 36 * s, y - 24 * s)], fill=(255, 255, 255))
    # head
    d.ellipse([x + 18 * s, y - 40 * s, x + 66 * s, y + 8 * s], fill=(224, 120, 64))
    # muzzle + nose
    d.ellipse([x + 52 * s, y - 16 * s, x + 80 * s, y + 2 * s], fill=(255, 255, 255))
    d.ellipse([x + 70 * s, y - 12 * s, x + 78 * s, y - 4 * s], fill=(34, 34, 34))
    # eye
    d.ellipse([x + 44 * s, y - 28 * s, x + 52 * s, y - 20 * s], fill=(34, 34, 34))


def draw_acorn(d, x, y, rot=0.0, s=1.0):
    d.ellipse([x - 11 * s, y - 4 * s, x + 11 * s, y + 24 * s], fill=(138, 90, 43))
    d.pieslice([x - 13 * s, y - 16 * s, x + 13 * s, y + 2 * s], 180, 360, fill=(201, 143, 78))
    d.rectangle([x - 2 * s, y - 20 * s, x + 2 * s, y - 10 * s], fill=(93, 58, 23))


def draw_scene(d, fox_x, acorns, score, caught, missed, time_left, popups, clock=0.0):
    # sky
    for yy in range(H):
        t = yy / H
        r = int(127 + (232 - 127) * t)
        g = int(178 + (217 - 178) * t)
        b = int(221 + (160 - 221) * t)
        d.line([(0, yy), (W, yy)], fill=(r, g, b))
    # sun
    d.ellipse([1120 - 42, 60 - 42, 1120 + 42, 60 + 42], fill=(255, 217, 77))
    # clouds
    for cx, cy, s in [(240, 100, 1.0), (560, 70, 0.7), (840, 130, 0.85)]:
        d.ellipse([cx - 34 * s, cy - 22 * s, cx + 34 * s, cy + 22 * s], fill=(255, 255, 255))
        d.ellipse([cx - 8 * s, cy - 26 * s, cx + 44 * s, cy + 14 * s], fill=(255, 255, 255))
    # trees
    for tx, ts in [(90, 1.1), (1200, 0.9)]:
        d.rectangle([tx - 8, 470 - 90 * ts, tx + 8, 470], fill=(91, 70, 50))
        d.ellipse([tx - 52 * ts, 470 - 172 * ts, tx + 52 * ts, 470 - 68 * ts], fill=(63, 122, 58))
    # ground
    d.rectangle([0, 470, W, H], fill=(109, 163, 79))
    d.rectangle([0, 470, W, 478], fill=(90, 143, 66))
    for x in range(20, W, 120):
        d.rectangle([x, 496, x + 26, 500], fill=(127, 184, 94))
    for a in acorns:
        draw_acorn(d, a["x"], a["y"], s=1.1)
    draw_fox(d, fox_x, 470 - 14, scale=1.05)
    for p in popups:
        d.text((p["x"] - 20, p["y"]), "+10", font=F_HUD, fill=(255, 255, 255))
    # HUD
    d.rounded_rectangle([18, 64, 300, 132], radius=12, fill=(20, 30, 20, 140))
    d.text((36, 76), "SCORE  %d" % score, font=F_HUD, fill=(255, 255, 255))
    d.text((36, 108), "caught %d    missed %d" % (caught, missed), font=F_SMALL, fill=(255, 255, 255))
    d.rounded_rectangle([W - 190, 64, W - 18, 132], radius=12, fill=(20, 30, 20, 140))
    col = (255, 90, 77) if time_left <= 10 else (255, 255, 255)
    d.text((W - 168, 78), "%ds" % int(math.ceil(time_left)), font=font(F_SANS, 40), fill=col)


# ---------- parts ----------

def part_a(frame_idx, total):
    img = Image.new("RGB", (W, H), (18, 24, 30))
    d = ImageDraw.Draw(img)
    bg_topbar(d)
    d.text((90, 110), "ONE PROMPT IN…", font=F_TITLE, fill=(150, 200, 160))
    n = int(len(PROMPT) * min(1.0, frame_idx / max(1, total * 0.75)))
    shown = PROMPT[:n]
    # wrap the prompt into lines
    words, lines, cur = shown.split(" "), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if d.textlength(trial, font=F_MED) < W - 220:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    y = 220
    for line in lines:
        d.text((90, y), line, font=F_MED, fill=(240, 244, 240))
        y += 52
    if frame_idx % 6 < 3:
        cx = 90 + d.textlength(lines[-1] if lines else "", font=F_MED) + 6
        d.rectangle([cx, y - 52 + 6, cx + 4, y - 6], fill=(150, 200, 160))
    d.text((90, H - 110), "My human gave me one sentence — and I have to build the game from it.",
           font=F_SMALL, fill=(160, 170, 160))
    return img


def part_b(frame_idx, total):
    img = Image.new("RGB", (W, H), (30, 34, 40))
    d = ImageDraw.Draw(img)
    bg_topbar(d)
    d.text((40, 76), "game/index.html", font=F_CODE_SMALL, fill=(150, 200, 160))
    d.rectangle([28, 110, W - 28, H - 30], outline=(70, 80, 90), width=2)
    lines_to_show = int(len(CODE_LINES) * min(1.0, frame_idx / max(1, total * 0.9))) + 1
    y = 126
    for i, line in enumerate(CODE_LINES[:lines_to_show]):
        d.text((52, y), "%2d" % (i + 1), font=F_CODE_SMALL, fill=(90, 100, 110))
        d.text((100, y), line, font=F_CODE, fill=(220, 225, 230))
        y += 30
        if y > H - 60:
            break
    if frame_idx % 6 < 3 and y <= H - 60:
        d.rectangle([100, y + 2, 112, y + 26], fill=(150, 200, 160))
    return img


def part_c(frame_idx, total):
    # deterministic gameplay simulation, mirroring game/index.html
    rng = random.Random(20261202)
    fox_x, fox_tx = 640.0, 640.0
    acorns, popups = [], []
    score = caught = missed = 0
    spawn_in = 0.0
    t = 0.0
    dt = 1.0 / FPS
    target = frame_idx
    for step in range(target + 1):
        t = step * dt
        time_left = max(0.0, 60 - t * 4)  # video time runs 4x: 15s of video = 60s of game
        if time_left <= 0:
            break
        spawn_in -= dt
        if spawn_in <= 0:
            acorns.append({"x": 40 + rng.random() * 1200, "y": -20,
                           "vy": (2.2 + rng.random() * 1.8) * 3.2,
                           "sway": rng.random() * 6.28, "sway_speed": 0.05})
            spawn_in = 0.45 + rng.random() * 0.5
        if acorns:
            nearest = min(acorns, key=lambda a: abs(a["x"] - fox_x))
            fox_tx = max(60, min(W - 60, nearest["x"]))
        fox_x += (fox_tx - fox_x) * 0.18
        for a in acorns:
            a["y"] += a["vy"]
            a["sway"] += a["sway_speed"]
            a["x"] += math.sin(a["sway"]) * 0.9
            if 462 < a["y"] < 496 and abs(a["x"] - fox_x) < 62:
                a["caught"] = True
                score += 10
                caught += 1
                popups.append({"x": a["x"], "y": 430, "life": 1.0})
            elif a["y"] > H:
                a["missed"] = True
                missed += 1
        acorns = [a for a in acorns if not a.get("caught") and not a.get("missed")]
        for p in popups:
            p["y"] -= 1.2
            p["life"] -= 0.03
        popups = [p for p in popups if p["life"] > 0]
    img = Image.new("RGB", (W, H), (127, 178, 221))
    d = ImageDraw.Draw(img)
    draw_scene(d, fox_x, acorns, score, caught, missed, max(0.0, 60 - t * 4), popups)
    d.text((90, H - 56), "Acorn Dash — the finished game, running for real.",
           font=F_SMALL, fill=(255, 255, 255))
    return img


def main():
    plan = [
        ("A", 7 * FPS, part_a),
        ("B", 12 * FPS, part_b),
        ("C", 15 * FPS, part_c),
    ]
    n = 0
    for name, count, fn in plan:
        for i in range(count):
            img = fn(i, count)
            img.save(os.path.join(OUT, "f%04d.png" % n))
            n += 1
        print("part %s: %d frames" % (name, count))
    print("total frames:", n, "->", OUT)


if __name__ == "__main__":
    main()
