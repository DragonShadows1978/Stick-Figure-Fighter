"""Cairo fighter artwork."""
from dataclasses import dataclass

from fighter_animation import Animator, FEET, SOLE, STRIKE, project
from fighter_gait import Gait
from fighter_rig import HEAD_R
from sprite_system import FX_COLORS, SCALE


def _mix(a, b, t):
    return tuple(x + (y-x)*t for x, y in zip(a, b))


def _unit(v):
    return v / abs(v) if v else 1+0j


# Prior art — SFF rig.js (2026) depth colors, Porter & Duff (1984) compositing.
# PS3 derives an ink ramp and mixes three event colors. Unverified — lead to check "compositing digital images".
@dataclass(frozen=True, slots=True)
class Inks:
    edge: tuple
    shade: tuple
    far: tuple
    base: tuple
    light: tuple
    flare: tuple
    white: tuple

    def lit(self, tint):
        w, g, b = tint
        remain = 1-w-g-b
        glow = (255*(w+g)+100*b, 255*w+200*g+150*b, 255*(w+b)+50*g)

        def tint_color(ink):
            return tuple(c*remain+d for c, d in zip(ink, glow))

        return Inks(self.edge, _mix(self.shade, tint_color(self.shade), .65),
                    *(tint_color(c) for c in (self.far, self.base, self.light, self.flare, self.white)))


def _inks(sprites, palette):
    pose = sprites.cache.pose(palette, 'idle', 0)
    back, color = pose.inks[0], pose.inks[-1]
    flare = FX_COLORS[palette]
    return Inks(_mix((9, 6, 20), back, .13), _mix((14, 9, 23), back, .55), back, color,
                _mix(color, (255, 255, 255), .44), flare, _mix(flare, (255, 255, 255), .84))


# Prior art — SFF rig.js and app.jsx (2026) bone ordering and facing mark, Cairo (Worth & Packard 2005).
# PS3 adds faceted limbs, joint caps, cuffs, boots, chest, visor and shadow. No prior art known to me
# for this exact design. Unverified — lead to check "Cairo CPU image antialias".
class Figure:
    __slots__ = 'c', 'ink', 'p', 'facing'

    def __init__(self, canvas, inks, points, facing):
        self.c = canvas
        self.ink = inks
        self.p = points
        self.facing = facing

    def dot(self, center, radius, ink):
        self.c.color(ink)
        self.c.circle(center.real, center.imag, radius, True)

    def bar(self, a, b, ra, rb, ink):
        self.c.color(ink)
        self.c.taper(a, b, ra, rb)

    def shadow(self, x, y, floor):
        height = max(0., floor-y)
        fade = 1/(1+height/70)
        center = sum(self.p[k].real for k in FEET)/4
        for w, h, alpha in ((42, 4, .17), (33, 2.8, .26), (24, 1.7, .44)):
            self.c.color((5, 3, 13), alpha*fade)
            self.c.ellipse(.72*center+.28*x, floor+.35, w*(.6+.4*fade), h)
        for side in 'lr':
            a, b = self.p[side+'Ankle'], self.p[side+'Toe']
            gap = floor - max(a.imag, b.imag) - SOLE
            if gap < 8:
                self.c.color((5, 3, 10), .78*(1-gap/8))
                self.c.ellipse((a.real+b.real)/2, floor, 12, 1.4)

    # Prior art — Lambert (1760) light projection. PS3 places the highlight on the lit edge.
    # Unverified — lead to check "Lambert cosine law".
    def limb(self, a, b, ra, rb, near):
        m = self.ink
        self.bar(a, b, ra+1.75, rb+1.75, m.edge)
        self.bar(a, b, ra, rb, m.far if near else m.shade)
        normal = _unit(b-a)*1j
        lit = normal * (-.6*normal.real - .8*normal.imag)
        self.bar(a+lit*ra*.22, b+lit*rb*.22, ra*.74, rb*.74, m.base if near else m.far)
        self.c.color(m.light if near else m.base, abs(lit))
        self.c.taper(a+lit*ra*.68, a+(b-a)*.76+lit*rb*.68, .8, .32)

    def joint(self, point, r, near):
        m = self.ink
        self.dot(point, r+1.55, m.edge)
        self.dot(point, r, m.far if near else m.shade)
        self.dot(point-.65-.75j, r*.7, m.base if near else m.far)
        self.dot(point-1.15-1.4j, 1., m.light if near else m.base)

    def leg(self, side):
        near = side == 'r'
        m = self.ink
        hip, knee, ankle, toe = (self.p[side+k] for k in ('Hip', 'Knee', 'Ankle', 'Toe'))
        width = 1. if near else .88
        self.limb(hip, knee, 5.8*width, 3.1*width, near)
        self.limb(knee, ankle, 4.9*width, 2.8*width, near)
        self.joint(knee, 3.7*width, near)
        self.bar(ankle, toe, SOLE, SOLE, m.edge)
        self.bar(ankle-.6j, toe-.6j, 3.5, 3.35, m.base if near else m.far)
        self.bar(ankle-2j, toe-2j, 1.15, .72, m.light if near else m.base)

    def arm(self, side):
        near = side == 'r'
        m = self.ink
        shoulder, elbow, wrist = (self.p[side+k] for k in ('Shoulder', 'Elbow', 'Wrist'))
        width = 1. if near else .86
        self.limb(shoulder, elbow, 4.6*width, 2.7*width, near)
        self.limb(elbow, wrist, 3.3*width, 4.6*width, near)
        self.joint(shoulder, 4.8*width, near)
        self.joint(elbow, 3.15*width, near)
        axis = _unit(wrist-elbow)
        cuff = wrist-axis*7
        self.bar(cuff-4j*axis, cuff+4j*axis, 1.4, 1.4, m.flare if near else m.base)
        self.dot(wrist, 7*width, m.edge)
        self.dot(wrist, 5.45*width, m.far if near else m.shade)
        self.dot(wrist-.4-1j, 4.3*width, m.base if near else m.far)
        self.bar(wrist-2-2j, wrist+1-2.8j, 1, .7, m.white if near else m.light)

    def torso(self):
        m, p = self.ink, self.p
        waist, neck = p['pelvis'], p['shoulderMid']
        up = _unit(neck-waist)
        right = up*1j
        chest = neck-up*3.6
        self.bar(neck, p['neckEnd'], 5.1, 4.3, m.edge)
        self.bar(neck, p['neckEnd'], 3.2, 2.7, m.far)
        for joint, r in (('Hip', 4.6), ('Shoulder', 5.3)):
            a, b = p['l'+joint], p['r'+joint]
            self.bar(a, b, r+1.5, r+1.5, m.edge)
            self.bar(a, b, r, r, m.far)
            self.bar(a+up, b+up, r*.66, r*.66, m.base)
        self.bar(waist, chest, 6.9, 11.4, m.edge)
        self.bar(waist, chest, 5.1, 9.6, m.far)
        self.bar(waist-right*1.3+up*4, chest-right*1.4, 3.45, 7.9, m.base)
        self.bar(waist-right*4+up*5, chest-right*6, .55, 1.25, m.light)
        for d in (-1, 1):
            self.bar(chest+d*right*7.4+up*2, chest-up*2.4, 1, 1.7, m.flare)
        self.bar(waist-5*right, waist+5*right, 2.4, 2.4, m.shade)
        self.dot(waist, 2.15, m.light)

    # Prior art — SFF rig.js (2026) neck and head axis. PS3 rotates a visor across the round head.
    def head(self):
        m = self.ink
        h = self.p['headCenter']
        r = HEAD_R*SCALE
        f = self.facing
        up = _unit(h-self.p['neckEnd'])
        side = up*1j
        self.dot(h, r+2.6, m.edge)
        self.dot(h, r+.65, m.far)
        self.dot(h-1.35j, r-.85, m.base)
        self.bar(h-6-6j, h-1-8j, 1.3, .75, m.light)
        center = h + side*(3.2*f) + up*.2
        rim = side*(5.9-abs(f)) + up*(f*.9)
        self.bar(center-rim, center+rim, 4.2, 4.2, m.edge)
        lamp = center + side*(.9*f)
        self.bar(lamp-rim*.76, lamp+rim*.76, 1.55, 1.55, m.flare)
        self.bar(lamp+rim*(.25*f), lamp+rim*(.76*f), 1., 1.18, m.white)

    # Prior art — Jones (1942) animated smears, Bézier (1960s) curves.
    # PS3 sweeps the prior game's strike along its projected arc.
    # Unverified — lead to check "Dover Boys smear", "Bezier curves Renault".
    def streak(self, frame, camera):
        joints, facing, x, floor = frame.trail
        previous = project(joints, facing, x+camera[0], floor+camera[1])
        end = STRIKE[frame.move]
        base = end[0] + ('Shoulder' if end.endswith('Wrist') else 'Hip')
        a, b = previous[end], self.p[end]
        speed = abs(b-a)
        if speed < 7 or speed > 120:
            return
        outward = _unit(a+b-previous[base]-self.p[base])
        bow = outward * min(20., speed*.32)
        width = _unit(b-a)*1j
        strength = min(1., (speed-7)/17)
        for ink, w, alpha, shift in ((self.ink.base, 10, .38, 0), (self.ink.flare, 5, .7, 0),
                                    (self.ink.white, 1.4, .9, 0), (self.ink.light, .8, .7, 9)):
            self.c.color(ink, strength*alpha)
            self.c.ribbon(a+shift*outward, b+shift*outward, bow, w*width)

    def ghost(self, color, alpha):
        p = self.p
        self.c.color(color, alpha)
        for side in 'lr':
            chain = [p[side+k] for k in ('Wrist', 'Elbow', 'Shoulder', 'Hip', 'Knee', 'Ankle', 'Toe')]
            for i in (0, 1, 3, 4, 5):
                self.c.taper(chain[i], chain[i+1], 4., 3.)
        for a, b in (('pelvis', 'neckEnd'), ('lHip', 'rHip'), ('lShoulder', 'rShoulder')):
            self.c.taper(p[a], p[b], 4., 5.)
        h = p['headCenter']
        self.c.circle(h.real, h.imag, 11, True)


# Prior art — SFF PS1 X11Renderer (2026). PS3 owns one presentation history per fighter instance.
class FighterArt:
    def __init__(self, sprites, source='gait'):
        self.sprites = sprites
        self.source = {'gait': Gait, 'animator': Animator}[source]
        self.inks = {key:_inks(sprites, key) for key in FX_COLORS}
        self.players = {}
        self.paused = False

    def begin(self, game_state):
        self.paused = game_state.paused

    def sample(self, f, stage, freeze, ghost=False):
        actor = self.players.get(f.player_id)
        if actor is None or actor.fighter is not f:
            actor = self.players[f.player_id] = self.source(f)
        if (self.paused or ghost) and actor.frame is not None:
            return actor.frame
        return actor.advance(self.sprites, stage, freeze)

    def paint(self, canvas, f, stage, freeze, camera, dx, dy, alpha, ghost, color):
        frame = self.sample(f, stage, freeze, ghost)
        actor = self.players[f.player_id]
        x = f.position.x + dx + frame.plant
        y = actor.floor + dy
        floor = None
        if stage and not ghost:
            floor = min((p.y+camera[1] for p in (stage.main_platform, *stage.platforms)
                         if p.x <= f.position.x <= p.x+p.width and p.y >= actor.floor-.01), default=None)
        if not ghost:
            x += frame.shake[0]
            y += frame.shake[1]
        return self.draw(canvas, frame, x, y, floor=floor, camera=camera, alpha=alpha,
                         is_afterimage=ghost, color=color)

    def draw(self, canvas, frame, x, y, *, floor, camera, alpha=1., is_afterimage=False, color=None):
        inks = self.inks[frame.palette]
        if any(frame.tint):
            inks = inks.lit(frame.tint)
        points = project(frame.joints, frame.facing, x, y)
        body = Figure(canvas, inks, points, frame.facing)
        canvas.save()
        if is_afterimage:
            body.ghost(color, alpha)
        else:
            if floor is not None:
                body.shadow(x, y, floor)
            if frame.trail:
                body.streak(frame, camera)
            body.leg('l')
            body.arm('l')
            body.leg('r')
            body.torso()
            body.head()
            body.arm('r')
        canvas.restore()
        head = points['headCenter']
        return head.real, head.imag
