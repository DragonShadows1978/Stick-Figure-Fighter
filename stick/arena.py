"""
Stick figures for the arena look, painted on its Cairo canvas.

Cel shaded: a dark outline, one flat color, a lighter stripe on the lit side,
and the far arm and leg a shade darker. StickArt has the same interface as
fighter_art.FighterArt, so the renderer can use either.
"""
import art_surface as cairo

from . import paint
from .motion import StickAnimator

EDGE = (10, 8, 20)
LIGHT = (-0.55, -0.83)      # toward the light
WHITE = (255, 255, 255)


def _mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


class StickArt:
    def __init__(self):
        self.anim = StickAnimator()
        self.figures = {}
        self.flash = {}
        self.paused = False

    def begin(self, game_state):
        """Advance the animation for this frame. Call once per rendered frame."""
        self.paused = game_state.paused
        self.figures = self.anim.skeletons(game_state)
        if self.paused:
            return
        for f in game_state.fighters:
            left = getattr(f, '_damage_flash_frames', 0)
            f._damage_flash_frames = max(0, left - 1)
            was = self.flash.get(f.player_id, 0.0)
            self.flash[f.player_id] = was + max(-.25, min(.25, min(1.0, left / 4) - was))

    def center(self, fighter):
        return self.figures[fighter.player_id].center

    def head(self, fighter):
        sk = self.figures[fighter.player_id]
        return sk.head[0], sk.head[1], sk.head_r

    def paint(self, canvas, f, stage, freeze, camera, dx, dy, alpha, ghost, color):
        sk = self.figures[f.player_id].transformed(dx=dx, dy=dy)
        canvas.save()
        if ghost:
            self._ghost(canvas, sk, color, alpha)
        else:
            if stage:
                self._shadow(canvas, sk, f, stage, camera)
            for ribbon in sk.swooshes:
                self._swoosh(canvas, ribbon, color)
            self._figure(canvas, sk, _mix(color, WHITE, .75 * self.flash.get(f.player_id, 0.0)), alpha)
        canvas.restore()
        return sk.head

    # ------------------------------------------------------------------ drawing

    @staticmethod
    def _stroke(c, curves, width, dx=0.0, dy=0.0):
        c.width(width)
        for pts in curves:
            cairo._move(c.ctx, pts[0][0] + dx, pts[0][1] + dy)
            for x, y in pts[1:]:
                cairo._line(c.ctx, x + dx, y + dy)
        cairo._stroke(c.ctx)

    def _figure(self, c, sk, color, alpha):
        w = sk.line
        k = w / 8.6
        edge = _mix(EDGE, color, .10)
        far = _mix(color, (14, 8, 34), .46 * sk.depth)
        lit = _mix(color, WHITE, .5)
        hx, hy = sk.head
        ox, oy = LIGHT[0] * w * .19, LIGHT[1] * w * .19

        def limbs(names, base, shine, head=False):
            curves = [sk.curves[n] for n in names]
            c.color(edge, alpha)
            self._stroke(c, curves, w + 4.4 * k)
            if head:
                self._head(c, sk, w * paint.RING + 4.4 * k, sk.head_r + 2.2 * k)
            c.color(base, alpha)
            self._stroke(c, curves, w)
            if head:
                self._head(c, sk, w * paint.RING, sk.head_r)
            c.color(shine, alpha * .8)
            self._stroke(c, curves, w * .2, ox, oy)

        limbs(paint.FAR, far, _mix(far, color, .75))
        limbs(paint.BODY, color, lit, head=True)
        r = sk.head_r
        if sk.hollow:
            c.color(lit, alpha * .85)
            c.width(w * .2)
            ring = r - w * paint.RING / 2
            cairo._new(c.ctx)
            cairo._arc(c.ctx, hx + ox * .6, hy + oy * .6, ring, 2.6, 5.4)
            cairo._stroke(c.ctx)
        else:
            c.color(_mix(color, WHITE, .16), alpha)
            c.circle(hx + LIGHT[0] * r * .16, hy + LIGHT[1] * r * .16, r * .76, True)
            c.color(_mix(color, WHITE, .72), alpha * .9)
            c.circle(hx + LIGHT[0] * r * .56, hy + LIGHT[1] * r * .52, r * .17, True)
        limbs(paint.ARM, color, lit)
        # the near arm grows out of the body: cover its outline at the shoulder
        c.color(color, alpha)
        top = sk.curves['spine'][:max(2, len(sk.curves['spine']) // 4)]
        self._stroke(c, [top], w)

    def _head(self, c, sk, ring, r):
        hx, hy = sk.head
        cairo._new(c.ctx)
        if sk.hollow:
            c.width(ring)
            c.circle(hx, hy, sk.head_r - sk.line * paint.RING / 2)
        else:
            c.circle(hx, hy, r, True)

    def _ghost(self, c, sk, color, alpha):
        c.color(color, alpha)
        self._stroke(c, [sk.curves[n] for n in paint.FAR + paint.BODY + paint.ARM], sk.line)
        self._head(c, sk, sk.line * paint.RING, sk.head_r)

    def _shadow(self, c, sk, f, stage, camera):
        foot = max(sk.back_foot[1], sk.front_foot[1]) - camera[1]
        floors = [p.y for p in (stage.main_platform, *stage.platforms)
                  if p.x <= f.position.x <= p.x + p.width and p.y >= foot - 6]
        if not floors:
            return
        floor = min(floors)
        lift = max(0.0, floor - foot)
        fade = max(0.0, 1 - lift / 260)
        if fade > 0:
            xs = [p[0] for p in (sk.back_foot, sk.front_foot, sk.hip)]
            c.color((0, 0, 0), .34 * fade)
            c.ellipse(sum(xs) / 3, floor + camera[1] + 2, (18 + (max(xs) - min(xs)) * .55) * (.6 + .4 * fade), 3.2)

    def _swoosh(self, c, ribbon, color):
        for depth, ink, a in ((1.0, color, .30), (.5, _mix(color, WHITE, .35), .34)):
            outer = paint.smooth([o for o, _ in ribbon])
            inner = paint.smooth([(o[0] + (i[0] - o[0]) * depth, o[1] + (i[1] - o[1]) * depth) for o, i in ribbon])
            c.color(ink, a)
            c.polygon(outer + inner[::-1])
        pts = paint.smooth([o for o, _ in ribbon])
        c.color(_mix(color, WHITE, .8), .9)
        n = len(pts) - 1
        for i in range(n):
            self._stroke(c, [pts[i:i + 2]], .4 + 2.4 * i / n)
