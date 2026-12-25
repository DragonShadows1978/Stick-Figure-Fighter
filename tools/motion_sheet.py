#!/usr/bin/env python3
"""
Contact sheets of the stick figure animation, straight from the simulation.

    python3 tools/motion_sheet.py OUT.png --char RUSH            every move, frame by frame
    python3 tools/motion_sheet.py OUT.png --char RUSH --moves walk,turn,jump,roll

No display needed (draws with Pillow).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from engine import AttackType, FOOT_OFFSET, FighterState, GameLoop, InputState, Vector2  # noqa: E402
from match_setup import create_game  # noqa: E402
from stick import StickAnimator  # noqa: E402

SS = 2
COL = {"RUSH": (214, 48, 40), "ZONE": (44, 120, 225), "GRAB": (70, 150, 60), "FLEX": (240, 130, 30)}


def draw(d, sk, ox, oy, col):
    k = sk.depth
    far = tuple(int(c * (1 - 0.34 * k)) for c in col)
    w = sk.line * SS

    def stroke(pts, c):
        P = [((x + ox) * SS, (y + oy) * SS) for x, y in pts]
        d.line(P, fill=c, width=int(round(w)), joint="curve")
        for x, y in (P[0], P[-1]):
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=c)
    for r in sk.swooshes:
        poly = [p for p, _ in r] + [q for _, q in reversed(r)]
        d.polygon([((x + ox) * SS, (y + oy) * SS) for x, y in poly], fill=(225, 225, 235))
    for name, pts in sk.chains():
        stroke(pts, far if name.startswith("back") else col)
    hx, hy, r = (sk.head[0] + ox) * SS, (sk.head[1] + oy) * SS, sk.head_r * SS
    if sk.hollow:
        d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=(250, 250, 250), outline=col, width=int(w * .85))
    else:
        d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=col)


S = InputState
SCRIPTS = {
    # name: (inputs by frame, frames to run, first frame shown, step)
    "idle": (lambda i: S(), 60, 0, 5),
    "walk": (lambda i: S(right=i < 44), 64, 0, 3),
    "turn": (lambda i: S(right=i < 26, left=i >= 26), 48, 22, 1),
    "jump": (lambda i: S(jump=i == 6), 64, 4, 3),
    "jump2": (lambda i: S(jump=i in (6, 24), right=i > 4), 70, 20, 3),
    "roll": (lambda i: S(right=True, shield=i == 8) if i < 9 else S(), 52, 6, 2),
    "airdodge": (lambda i: S(jump=i == 6, shield=i == 18), 52, 16, 2),
    "shield": (lambda i: S(shield=3 < i < 30), 44, 2, 3),
}
MOVES = {
    "jab": ("JAB", dict(attack=True)), "ftilt": ("FORWARD_TILT", dict(attack=True, right=True)),
    "utilt": ("UP_TILT", dict(attack=True, up=True)), "dtilt": ("DOWN_TILT", dict(attack=True, down=True)),
    "nb": ("NEUTRAL_SPECIAL", dict(special=True)), "sb": ("SIDE_SPECIAL", dict(special=True, right=True)),
    "ub": ("UP_SPECIAL", dict(special=True, up=True)), "db": ("DOWN_SPECIAL", dict(special=True, down=True)),
    "nair": ("NEUTRAL_AIR", dict(attack=True)), "fair": ("FORWARD_AIR", dict(attack=True, right=True)),
    "bair": ("BACK_AIR", dict(attack=True, left=True)), "uair": ("UP_AIR", dict(attack=True, up=True)),
    "dair": ("DOWN_AIR", dict(attack=True, down=True)),
}


def run(char, name):
    """[(frame, skeleton, x, ground, note)]"""
    g = create_game("final_destination", char, "FLEX")
    loop = GameLoop(g, headless=True)
    f, dummy = g.fighters
    dummy.position = Vector2(1100, 510)
    f.position = Vector2(500, 510)
    anim = StickAnimator()
    out = []
    if name in SCRIPTS:
        fn, n, first, step = SCRIPTS[name]
        for i in range(n):
            f.input = fn(i)
            loop.step()
            sk = anim.skeletons(g)[0]
            if i >= first and (i - first) % step == 0:
                out.append((i, sk, f.position.x, f.position.y + FOOT_OFFSET, f.state.name[:5]))
        return out
    slot, press = MOVES[name]
    air = slot.endswith("AIR")
    atk = f.stats.moveset[AttackType[slot]]
    start = 26 if air else 6
    for i in range(start + atk.total_frames + 8):
        inp = S()
        if air and i == 6:
            inp = S(jump=True)
        if i == start:
            inp = S(**press)
        f.input = inp if name != "bair" or i != start else S()
        loop.step()
        if name == "bair" and i == start:       # holding back turns you round first, so force it
            f.current_attack, f.attack_frame, f.state = atk, 0, FighterState.ATTACKING
        sk = anim.skeletons(g)[0]
        if i >= start - 1:
            out.append((i - start, sk, f.position.x, f.position.y + FOOT_OFFSET,
                        "HIT" if f.active_hitboxes else ""))
    a0 = atk.startup_frames
    keep = {0, 1, a0 // 2, a0 - 1, a0, a0 + 1, a0 + 3}
    n = len(out)
    extra = [int(a0 + 3 + (atk.total_frames - a0) * t) for t in (.12, .22, .32, .42, .55, .7, .85, 1.0)]
    keep |= set(extra)
    return [o for o in out if o[0] in keep][:16] if n else out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--char", default="RUSH")
    ap.add_argument("--moves", default=",".join(list(SCRIPTS) + list(MOVES)))
    ap.add_argument("--cell", type=int, default=128)
    ap.add_argument("--cols", type=int, default=15)
    a = ap.parse_args()
    names = a.moves.split(",")
    rows = [(n, run(a.char, n)[:a.cols]) for n in names]
    cw, ch = a.cell, 172
    cols = max(len(r) for _, r in rows)
    img = Image.new("RGB", (cols * cw * SS, len(rows) * ch * SS), (250, 250, 250))
    d = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=11 * SS)
    for j, (name, cells) in enumerate(rows):
        base = j * ch + 146
        d.line([(0, base * SS), (img.width, base * SS)], fill=(205, 205, 205), width=SS)
        d.text((4 * SS, (j * ch + 2) * SS), f"{a.char} {name}", fill=(90, 90, 90), font=font)
        for i, (fr, sk, x, gy, note) in enumerate(cells):
            cx = i * cw + cw * 0.45
            lift = min(24.0, max(0.0, 550 - gy) * 0.3)
            draw(d, sk, cx - x, base - gy - lift, COL[a.char])
            d.text(((cx - 20) * SS, (base + 5) * SS), f"{fr} {note}", fill=(200, 40, 40) if note == "HIT" else (150, 150, 150),
                   font=font)
    img = img.resize((img.width // SS, img.height // SS), Image.LANCZOS)
    img.save(a.out)
    print(a.out, img.size)


if __name__ == "__main__":
    main()
