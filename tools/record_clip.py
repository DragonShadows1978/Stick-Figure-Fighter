"""
Record a fight from the real renderer as a 60 fps mp4 (needs ffmpeg and an X display).

    python3 tools/record_clip.py out.mp4 --theme neon --p1 RUSH --p2 GRAB --seconds 6
    python3 tools/record_clip.py out.mp4 --theme sketch --follow          # camera stays close
    python3 tools/record_clip.py out.mp4 --theme neon --screen title      # a menu instead
"""
import argparse
import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engine import FighterState, GameLoop, InputState  # noqa: E402
from gfx.capture import read_rgb  # noqa: E402
from match_setup import create_game  # noqa: E402
from renderer import X11Renderer, _x11  # noqa: E402
from theme_shot import wire_effects  # noqa: E402


class Showboat:
    """Plays to the camera: closes in, mixes up its moves by range, jumps, rolls and blocks."""

    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.plan, self.left = "approach", 20
        self.press = None

    def __call__(self, me, opp):
        rng, inp = self.rng, InputState()
        dx = opp.position.x - me.position.x
        gap, toward = abs(dx), 1 if dx > 0 else -1
        self.left -= 1
        if self.left <= 0:
            if gap > 170:
                self.plan = rng.choice(("approach", "approach", "approach", "leap", "shoot"))
            elif gap > 85:
                self.plan = rng.choice(("approach", "leap", "poke", "poke", "roll"))
            else:
                self.plan = rng.choice(("poke", "poke", "poke", "low", "high", "block", "leap", "retreat", "slam"))
            self.left = {"approach": 16, "leap": 34, "retreat": 16, "block": 16}.get(self.plan, 14)
            self.t = 0
        self.t = getattr(self, "t", 0) + 1
        t, go = self.t, 0
        if self.plan == "approach":
            go = toward if gap > 60 else 0
        elif self.plan == "retreat":
            go = -toward
        elif self.plan == "leap":
            go = toward if gap > 30 else 0
            inp.jump = t in (2, 3, 4) or (gap > 140 and t in (18, 19))
            inp.attack = t == (24 if gap > 140 else 14)
        elif self.plan == "poke":
            go = toward if t < 4 else 0
            inp.attack = t in (3, 11)
        elif self.plan == "low":
            inp.down, inp.attack = t < 6, t == 3
        elif self.plan == "high":
            inp.up, inp.attack = t < 6, t == 3
        elif self.plan == "slam":
            inp.down, inp.special = t < 6, t == 3
        elif self.plan == "shoot":
            inp.special = t == 3
        elif self.plan == "roll":
            inp.shield = t < 6
            go = toward if t in (3, 4, 5) else 0
        elif self.plan == "block":
            inp.shield = True
        if me.position.x < 260 or me.position.x > 1020:     # never wander off the stage
            go = 1 if me.position.x < 640 else -1
            inp.jump = inp.jump or (not me.grounded and me.velocity.y > 4 and self.rng.random() < .2)
        inp.left, inp.right = go < 0, go > 0
        return inp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--theme", default="neon")
    ap.add_argument("--stage", default="battlefield")
    ap.add_argument("--p1", default="RUSH")
    ap.add_argument("--p2", default="GRAB")
    ap.add_argument("--seconds", type=float, default=6)
    ap.add_argument("--skip", type=float, default=0, help="seconds to play before recording")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--damage", type=float, default=30)
    ap.add_argument("--follow", action="store_true", help="crop in on the fighters")
    ap.add_argument("--screen", help="record a menu screen (see tools/menu_shot.py)")
    args = ap.parse_args()

    r = X11Renderer(display_name=os.environ.get("DISPLAY", ":99"), theme=args.theme)
    w, h = r.width, r.height
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", "880x494" if args.follow else f"{w}x{h}", "-r", "60", "-i", "-", "-vf", f"scale={w}:{h}:flags=lanczos",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", args.out],
        stdin=subprocess.PIPE)
    total = int(args.seconds * 60)

    def grab(cx=None, cy=None):
        _x11.XSync(r.display, 0)
        rgb = read_rgb(r.display, r.buffer, w, h)
        if args.follow:
            x = int(max(0, min(w - 880, cx - 440)))
            y = int(max(0, min(h - 494, cy - 398)))
            rgb = rgb[y:y + 494, x:x + 880]
        enc.stdin.write(rgb.tobytes())

    if args.screen:
        import themes
        from menu_shot import SCREENS
        from menu_system import MenuRenderer, MenuSystem
        m = MenuSystem()
        m.available_themes = themes.available()
        SCREENS[args.screen](m)
        mr = MenuRenderer(r)
        mr.set_menu(m)
        for f in range(1, total + 1):
            mr.render(f)
            grab()
    else:
        game = create_game(args.stage, args.p1, args.p2, stock_count=3)
        for f in game.fighters:
            f.damage_percent = args.damage
        loop = GameLoop(game, headless=True)
        wire_effects(loop, r)
        bots = [Showboat(args.seed), Showboat(args.seed + 100)]
        skip = int(args.skip * 60)
        cam = None
        for t in range(skip + total):
            a, b = game.fighters
            a.input, b.input = bots[0](a, b), bots[1](b, a)
            loop.step()
            r.render(game)
            up = [f for f in (a, b) if f.state != FighterState.HITSTUN or 0 < f.position.x < w] or [a, b]
            want = (sum(f.position.x for f in up) / len(up), sum(f.position.y for f in up) / len(up))
            cam = want if cam is None else tuple(c + (x - c) * 0.07 for c, x in zip(cam, want))
            if t >= skip:
                grab(*cam)
    enc.stdin.close()
    enc.wait()
    r.close()
    print("wrote", args.out)


if __name__ == "__main__":
    main()
