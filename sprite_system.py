"""Stick Figure Fighter - Sprite System"""
from __future__ import annotations

from bisect import bisect_right
import cmath
from dataclasses import dataclass
from xml.etree import ElementTree
import sys
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np

from art_surface import Surface
from characters import CharacterType
from game_engine import AttackType, CONFIG, Fighter, FighterState, FOOT_OFFSET

SPRITE_ROOT = Path(__file__).parent / "Full_Assets" / "sprites"
SPRITE_WIDTH = 180
SPRITE_HEIGHT = 260
SPRITE_FRAME_COUNT = 8

FEET_X = 90
FEET_Y = 230

CHARACTER_TO_PALETTE: Dict[CharacterType, str] = {
    CharacterType.RUSH: 'rush',
    CharacterType.ZONE: 'zone',
    CharacterType.GRAB: 'pyre',
    CharacterType.FLEX: 'ivy',
}

STATE_TO_MOVE: Dict[FighterState, Tuple[str, bool, int]] = {
    FighterState.IDLE:        ('idle',       True, 20),
    FighterState.ENTERING:    ('idle',       True, 20),
    FighterState.WALKING:     ('run',        True,  3),
    FighterState.RUNNING:     ('run',        True,  2),
    FighterState.JUMPING:     ('jump',       False, 3),
    FighterState.FALLING:     ('jump',       False, 4),
    FighterState.LANDING:     ('jump',       False, 2),
    FighterState.ATTACKING:   ('jab',        False, 3),
    FighterState.SPECIAL:     ('roundhouse', False, 3),
    FighterState.HITSTUN:     ('hit',        False, 3),
    FighterState.SHIELDING:   ('block',      False, 3),
    FighterState.DODGING:     ('stance',     True,  3),
    FighterState.DODGE:       ('stance',     True,  3),
    FighterState.COUNTER:     ('stance',     True,  3),
    FighterState.REFLECTING:  ('stance',     True,  3),
    FighterState.SHIELD_STUN: ('hit',        False, 4),
    FighterState.CROUCH:      ('stance',     True, 15),
    FighterState.GRABBING:    ('stance',     True,  3),
    FighterState.GRABBED:     ('hit',        False, 4),
    FighterState.LEDGE:       ('stance',     True, 15),
}


# Prior art — SFF Full_Assets/animations.js, rig.js and app.jsx (2026). Authored moves and FX colors.
# PS1 associates existing directional attacks with those tracks. No prior art known to me for the exact mapping.
ATTACK_TO_MOVE = {
    AttackType.FORWARD_TILT: 'hook',
    AttackType.UP_TILT: 'uppercut',
    AttackType.DOWN_TILT: 'kick',
    AttackType.NEUTRAL_AIR: 'hook',
    AttackType.FORWARD_AIR: 'kick',
    AttackType.BACK_AIR: 'roundhouse',
    AttackType.UP_AIR: 'uppercut',
    AttackType.DOWN_AIR: 'kick',
}

FX_COLORS = {
    'rush': (255, 179, 71),
    'zone': (127, 212, 255),
    'ivy': (200, 240, 127),
    'pyre': (255, 210, 61),
}
SCALE = .75
LAST = SPRITE_FRAME_COUNT - 1


# Prior art — SFF animations.js (2026), strike and recovery keys.
# PS1 uses the existing attack windows. No prior art known to me for the exact key allocation.
def attack_key_ticks(attack):
    last = attack.total_frames - 1
    contact = attack.startup_frames
    if attack.hitboxes:
        start, end = attack.hitboxes[0].active_frames
        contact = (start + end) // 2
    peak = max(4, min(last - 3, contact))
    return tuple(round(i * peak / 4) if i <= 4 else peak + round((i-4) * (last-peak) / 3)
                 for i in range(SPRITE_FRAME_COUNT))


def _color(value):
    return tuple(bytes.fromhex(value[1:]))


# Prior art — SFF rig.js (2026) bone hierarchy, Shoemake (1985) spherical interpolation.
# PS1 uses 2D shortest-arc rotation of SVG bone directions, preserving lengths and reconnecting endpoints.
# Unverified — lead to check "Shoemake animating rotation quaternion curves 1985".
def _rotate(a, b, t):
    angle = cmath.phase(a) + t * cmath.phase(b / a)
    return cmath.rect(abs(a) * (1-t) + abs(b) * t, angle)


@dataclass(frozen=True, slots=True)
class Pose:
    lines: tuple
    widths: tuple
    inks: tuple
    head: complex
    eye: complex
    radius: float
    pupil: float

    @classmethod
    def load(cls, path):
        root = ElementTree.parse(path).getroot()
        bones = root.findall('{http://www.w3.org/2000/svg}line')
        head, eye = root.findall('{http://www.w3.org/2000/svg}circle')
        if len(bones) != 14:
            raise ValueError('Unexpected Full_Assets skeleton')

        def point(node, x, y):
            return complex(float(node.attrib[x]), float(node.attrib[y]))

        lines = tuple((point(b, 'x1', 'y1'), point(b, 'x2', 'y2')) for b in bones)
        widths = tuple(float(b.attrib['stroke-width']) for b in (*bones, head))
        inks = tuple(_color(b.attrib['stroke']) for b in (*bones, head))
        return cls(lines, widths, inks, point(head, 'cx', 'cy'), point(eye, 'cx', 'cy'),
                   float(head.attrib['r']), float(eye.attrib['r']))

    def tween(self, other, t):
        if t <= 0:
            return self
        if t >= 1:
            return other
        vectors = [_rotate(b-a, d-c, t) for (a, b), (c, d) in zip(self.lines, other.lines)]
        lines = [None] * len(vectors)
        lines[5] = 0j, vectors[5]
        lines[6] = vectors[5] - vectors[6]/2, vectors[5] + vectors[6]/2
        lines[7] = -vectors[7]/2, vectors[7]/2

        def chain(origin, *indices):
            for i in indices:
                lines[i] = origin, origin + vectors[i]
                origin += vectors[i]
            return origin

        chain(lines[7][0], 0, 1, 2)
        chain(lines[7][1], 8, 9, 10)
        chain(lines[6][0], 3, 4)
        chain(lines[6][1], 11, 12)
        neck = chain(vectors[5], 13)
        head = neck + _rotate(self.head-self.lines[13][1], other.head-other.lines[13][1], t)
        eye = head + (self.eye-self.head)*(1-t) + (other.eye-other.head)*t
        return Pose(tuple(lines), self.widths, self.inks, head, eye, self.radius, self.pupil)

    @property
    def sole(self):
        return max(point.imag + self.widths[i]/2 for i in (2, 10) for point in self.lines[i])

    def draw(self, canvas, x, y, right=True, tint=None, alpha=1.0, outline=False):
        dx = SCALE if right else -SCALE
        top = y - SCALE * self.sole
        hx = x + self.head.real * dx
        hy = top + self.head.imag * SCALE
        canvas.save()
        for edge in ((True, False) if outline else (False,)):
            if edge:
                canvas.color((12, 9, 17), alpha * .68)
            extra = 2.5 if edge else 0
            for i, (a, b) in enumerate(self.lines):
                if not edge:
                    canvas.color(tint or self.inks[i], alpha)
                canvas.width(self.widths[i] * SCALE + extra)
                canvas.line(x + a.real*dx, top + a.imag*SCALE, x + b.real*dx, top + b.imag*SCALE)
            canvas.width(self.widths[-1] * SCALE + extra)
            canvas.circle(hx, hy, self.radius*SCALE)
        canvas.circle(x + self.eye.real*dx, top + self.eye.imag*SCALE, self.pupil*SCALE, True)
        canvas.restore()
        return hx, hy


# Prior art — SFF SpriteCache (2026) keyed per-move preload and lazy mirrors.
# PS1 retains the original vector geometry alongside on-demand RGBA exports.
class SpriteCache:
    def __init__(self, root: Path = SPRITE_ROOT):
        self.root = root
        self._poses = {}
        self._cache = {}
        self._missing = set()
        self._loaded_moves = set()

    def pose(self, palette, move, frame):
        if (palette, move) not in self._loaded_moves:
            self._load_move(palette, move)
        return self._poses.get((palette, move, frame))

    def get(self, palette: str, move: str, frame: int, flipped: bool) -> Optional[np.ndarray]:
        key = palette, move, frame, flipped
        if key not in self._cache:
            pose = self.pose(palette, move, frame)
            if pose is None:
                return None
            if flipped:
                original = self.get(palette, move, frame, False)
                self._cache[key] = np.ascontiguousarray(original[:, ::-1])
            else:
                surface = Surface(SPRITE_WIDTH, SPRITE_HEIGHT)
                pose.draw(surface, FEET_X, FEET_Y)
                self._cache[key] = surface.rgba()
        return self._cache[key]

    def _load_move(self, palette: str, move: str) -> None:
        folder = self.root / palette / 'frames'
        failed = False
        found = False
        for i in range(SPRITE_FRAME_COUNT):
            path = folder / f'{move}_f{i+1:02d}.svg'
            if not path.is_file():
                continue
            try:
                self._poses[palette, move, i] = Pose.load(path)
                found = True
            except (OSError, ElementTree.ParseError, ValueError, KeyError) as error:
                print(f'[sprite_system] {path}: {error}', file=sys.stderr)
                failed = True
        if not failed:
            self._loaded_moves.add((palette, move))
        if not found:
            self._missing.add((palette, move))
        else:
            self._missing.discard((palette, move))

    def preload_palette(self, palette: str, moves=None) -> int:
        if moves is None:
            moves = {v[0] for v in STATE_TO_MOVE.values()} | set(ATTACK_TO_MOVE.values()) | {'ko'}
        before = len(self._poses)
        for move in sorted(moves):
            if (palette, move) not in self._loaded_moves:
                self._load_move(palette, move)
        return len(self._poses) - before

    def stats(self) -> dict:
        return dict(cached_sprites=len(self._poses) + sum(k[-1] for k in self._cache),
                    loaded_moves=len(self._loaded_moves), missing_moves=len(self._missing))


class SpriteSystem:
    def __init__(self, root: Path = SPRITE_ROOT, preload: bool = True):
        self.root = root
        self.cache = SpriteCache(root)
        self.enabled = self.root.is_dir()
        if self.enabled and preload:
            for palette in CHARACTER_TO_PALETTE.values():
                self.cache.preload_palette(palette)

    def has_sprite(self, fighter: Fighter) -> bool:
        palette = self._resolve_palette(fighter)
        move = self._resolve_state(fighter)[0]
        frame = self._resolve_frame_index(fighter, move)
        return bool(self.enabled and palette and self.cache.pose(palette, move, frame) is not None)

    def get_sprite(self, fighter: Fighter) -> Optional[np.ndarray]:
        palette = self._resolve_palette(fighter)
        if not self.enabled or palette is None:
            return None
        move = self._resolve_state(fighter)[0]
        index = self._resolve_frame_index(fighter, move)
        sprite = self.cache.get(palette, move, index, not fighter.facing_right)
        if sprite is None:
            sprite = self.cache.get(palette, 'idle', 0, not fighter.facing_right)
        return sprite

    def _resolve_palette(self, fighter: Fighter) -> Optional[str]:
        name = getattr(getattr(fighter, 'stats', None), 'character_type', None)
        if isinstance(name, str):
            name = CharacterType.__members__.get(name)
        return CHARACTER_TO_PALETTE.get(name or getattr(fighter, 'character_type', None))

    def _resolve_state(self, fighter: Fighter) -> Tuple[str, bool, int]:
        move, loop, ticks = STATE_TO_MOVE.get(fighter.state, ('idle', True, 20))
        attack = getattr(fighter, 'current_attack', None)
        if fighter.state == FighterState.ATTACKING and attack is not None:
            move = ATTACK_TO_MOVE.get(attack.attack_type, move)
        if fighter.state == FighterState.LANDING and fighter.state_frame > 8:
            return STATE_TO_MOVE[FighterState.IDLE]
        return move, loop, ticks

    # Prior art — SFF rig.js sampleTrack (2026) and animations.js keys.
    # PS1 phases strikes on the live attack clock and jumps on normalized vertical velocity.
    # No prior art known to me for these phase rules on this engine.
    def _phase(self, fighter, stage=None):
        move, looping, ticks = self._resolve_state(fighter)
        frame = getattr(fighter, 'state_frame', 0)
        attack = getattr(fighter, 'current_attack', None)
        if fighter.state in (FighterState.ATTACKING, FighterState.SPECIAL) and attack:
            keys = attack_key_ticks(attack)
            elapsed = fighter.attack_frame
            i = bisect_right(keys, elapsed) - 1
            if i >= LAST:
                return LAST
            return i + (elapsed - keys[i]) / (keys[i+1] - keys[i])
        if move == 'jump' and not getattr(fighter, 'grounded', True):
            velocity = fighter.velocity.y
            speed = fighter.stats.jump_force if fighter.can_double_jump else fighter.stats.double_jump_force
            if stage and velocity > 0:
                floor = _next_floor(fighter, stage, fighter.position.y)
                if floor:
                    g = CONFIG.gravity
                    gap = floor.contact_zone_y - fighter.position.y
                    speed = min(speed, g/2 + ((velocity-g/2)**2 + 2*g*gap)**.5)
            progress = .5 + .5 * velocity / speed
            return LAST * min(1., max(0., progress))
        if fighter.state == FighterState.LANDING:
            if frame <= 8:
                return LAST
            frame -= 8
        # Prior art — SFF SpriteSystem (2026), Euclid VII (c. 300 BCE) integer remainder.
        # PS1 wraps the seven intervals in ticks. Unverified — lead to check "Euclid VII division remainder".
        if looping and frame:
            frame = (frame - 1) % (ticks * LAST) + 1
        return min(frame / ticks, LAST)

    def _resolve_frame_index(self, fighter: Fighter, move: str) -> int:
        return int(self._phase(fighter))

    def pose(self, fighter, stage=None):
        palette = self._resolve_palette(fighter)
        if not self.enabled or not palette:
            return None
        move = self._resolve_state(fighter)[0]
        phase = self._phase(fighter, stage)
        i = int(phase)
        a = self.cache.pose(palette, move, i)
        if not a:
            return self.cache.pose(palette, 'idle', 0)
        if fighter.state == FighterState.LANDING and fighter.state_frame <= 8:
            return a.tween(self.cache.pose(palette, 'idle', 0) or a, fighter.state_frame/8)
        if phase == i:
            return a
        b = self.cache.pose(palette, move, i+1)
        return a.tween(b, phase-i) if b else a

    def stats(self) -> dict:
        return {'enabled': self.enabled, **self.cache.stats()}


# Prior art — SFF GameLoop._check_platform_landing (2026), rig.js (2026) pelvis origin.
# PS1 selects the nearest supporting contact for animation. No prior art known to me for this exact rule.
def _next_floor(fighter, stage, y):
    x = fighter.position.x
    half = fighter.stats.width / 2
    return min((p for p in (stage.main_platform, *stage.platforms)
                if p.contact_zone_y >= y and p.x-half <= x <= p.x+p.width+half
                and not (p.passthrough and fighter.input.down)), key=lambda p: p.contact_zone_y, default=None)


# Prior art — SFF GameLoop._apply_physics (2026), Newton (1687), Gauss (c. 1786, disputed attribution).
# PS1 joins rendered soles across takeoff, apex and contact with a quadratic offset on the discrete arc.
# Unverified — lead to check "Newton uniform acceleration", "Gauss arithmetic series attribution".
def foot_line(fighter, stage):
    y = fighter.position.y
    foot = y + FOOT_OFFSET
    if stage is None:
        return foot
    if fighter.state == FighterState.ENTERING:
        return y + stage.main_platform.y - stage.spawn_points[fighter.player_id].y
    platforms = stage.main_platform, *stage.platforms
    if fighter.grounded:
        return next((p.y for p in platforms if abs(p.y - foot) <= FOOT_OFFSET / 2), foot)

    velocity = fighter.velocity.y
    g = CONFIG.gravity
    steps = int(max(0, -velocity/g))
    rise = -steps * (velocity + (steps+1)*g/2)
    if velocity < 0 and fighter.state == FighterState.JUMPING and fighter.can_double_jump:
        speed = fighter.stats.jump_force
        elapsed = round((velocity + speed)/g)
        start = foot + elapsed * (speed - (elapsed+1)*g/2)
        if abs(stage.main_platform.y - start) <= FOOT_OFFSET / 2:
            foot += (stage.main_platform.y - start) * (velocity/speed)**2
    floor = _next_floor(fighter, stage, y-rise)
    if floor:
        clearance = FOOT_OFFSET - floor.contact_offset
        gap = floor.contact_zone_y - (y-rise)
        if clearance > 0 and gap < 2 * clearance:
            lift = (2*clearance - gap)**2 / (4*clearance)
            foot -= lift * max(0, 1-rise/(2*clearance))**2
    return foot
