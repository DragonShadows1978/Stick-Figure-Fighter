"""Presentation state for one live fighter."""
from dataclasses import dataclass
from math import cos, pi

from fighter_rig import DEFAULT_POSE, HEAD_R, MOVES, pose_at, sample_track, solve_pose
from sprite_system import LAST, SCALE, foot_line


# Prior art — SFF rig.js and SpriteSystem (2026), Kovar, Schreiner & Gleicher (2002) foot contacts.
# PS3 uses opposed ankle sweeps and bounded root translation. Unverified — lead to check "footskate cleanup 2002".
def _stride():
    a, b = pose_at('run', 0), pose_at('run', .5)
    return sum(abs(a[j].real - b[j].real) for j in ('lAnkle', 'rAnkle')) * SCALE


STRIDE = _stride()
FEET = ('lAnkle', 'lToe', 'rAnkle', 'rToe')
BLEND_TICKS = {'idle': 8, 'run': 8, 'hit': 3, 'stance': 5, 'block': 5, 'jump': 5}
STRIKE = {'jab': 'lWrist', 'hook': 'rWrist', 'uppercut': 'rWrist', 'kick': 'rAnkle', 'roundhouse': 'rAnkle'}
CLEAR = (0., 0., 0.)


@dataclass(slots=True)
class Frame:
    palette: str
    move: str
    phase: float
    joints: dict
    blend: int
    facing: float
    tint: tuple
    shake: tuple
    plant: float
    trail: tuple | None


# Prior art — SFF PS1 Pose.draw (2026). PS3 uses the boot contour and signed turn projection.
SOLE = 5.


def project(joints, facing, x, floor):
    root = floor - SOLE - SCALE * max(joints[k].imag for k in FEET)
    return {k:complex(x + p.real * SCALE * facing, root + p.imag * SCALE)
            for k, p in joints.items() if k != 'headR'}


# Prior art — Thomas & Johnston (1981) follow-through. PS3 uses finite recoil and a limited color mix.
# Unverified — lead to check "Illusion of Life follow through".
def _tint(f, old):
    if getattr(f, '_damage_flash_frames', 0):
        f._damage_flash_frames -= 1
        target = (1., 0., 0.)
    elif f.super_armor_active:
        target = (0., 1., 0.)
    elif f.counter_active:
        target = (0., 0., 1.)
    elif f.invincible_frames:
        target = (.55 + .3*cos(pi*f.invincible_frames/10), 0., 0.)
    else:
        target = CLEAR
    if old == target:
        return old
    delta = tuple(b-a for a, b in zip(old, target))
    span = sum(map(abs, delta))
    if span <= .25:
        return target
    return tuple(a + .25*d/span for a, d in zip(old, delta))


class Animator:
    def __init__(self, fighter):
        self.fighter = fighter
        self.frame = None
        self.turn = [1 if fighter.facing_right else -1] * 6
        self.x = fighter.position.x
        self.floor = None
        self.gait = 0.
        self.state = None
        self.grounded = fighter.grounded
        self.pose = None
        self.origin = None
        self.freeze = 0
        self.recoil = 0

    # Prior art — Oppenheim & Schafer (1975) FIR. PS3's six weights smooth successive signed facings.
    # Unverified — lead to check "digital signal processing FIR".
    def _facing(self, right):
        self.turn.pop(0)
        self.turn.append(1 if right else -1)
        a, b, c, d, e, f = self.turn
        return (2*a + 3*b + 4*c + 3*d + 2*e + f)/15

    # Prior art — Gregory (2018) pose cross-fades and Perlin (2002) quintic easing.
    # PS3 retargets the current FK angles within one bounded window. Unverified — lead to check
    # "Game Engine Architecture animation blending", "Perlin improving noise".
    def _sample(self, state, move, phase):
        track = MOVES[move]
        target = DEFAULT_POSE | sample_track(track['track'], phase, track['loop'])
        old = self.frame
        if old and (self.state != state or old.move != move or move == 'jump' and old.phase > phase+.2):
            self.origin = self.pose
            self.age = 0
            self.length = min(BLEND_TICKS.get(move, 4), 8 - old.blend)
        self.state = state
        if self.origin is not None:
            self.age += 1
            if self.age < self.length:
                t = self.age / self.length
                w = t*t*t*(10+t*(-15+6*t))
                for k, a in self.origin.items():
                    target[k] = a + (target[k]-a)*w
                self.pose = target
                return solve_pose(target), old.blend+1
            self.origin = None
        self.pose = target
        return solve_pose(target), 0

    def _shake(self, freeze, grounded):
        new_hit = freeze and not self.freeze
        if new_hit:
            self.recoil = 0
        self.freeze = freeze
        if freeze:
            amount = (3., 1.5, -1.5, -3., -1.5, 1.5)[self.recoil % 6]
            if not new_hit and self.grounded != grounded:
                amount = 0.
            self.recoil += 1
        else:
            self.recoil = 0
            amount = 0.
        return (amount, 0.) if grounded else (0., amount)

    # Prior art — Kovar et al. (2002) stance constraints. PS3 preserves the authored bone geometry.
    # Unverified — lead to check "footskate cleanup".
    def _plant(self, move, joints, facing, x, grounded, blend):
        old = self.frame
        if not old:
            return 0.
        if move != 'run' or not self.grounded or not grounded:
            return old.plant*.7 if abs(old.plant) > .1 else 0.
        foot = max(FEET, key=lambda k: joints[k].imag)
        prev = max(FEET, key=lambda k: old.joints[k].imag)
        travel = x - self.x
        held = foot[0] == prev[0]
        if held:
            shift = SCALE * (old.facing*old.joints[foot].real - facing*joints[foot].real)
            delta = shift - travel
        else:
            delta = -.5*old.plant
        if old.move == 'run' and not (old.blend or blend) and old.facing == facing and abs(facing) == 1:
            step = abs(travel)
            forward = step*1.5 if held else step
            sign = 1 if travel >= 0 else -1
            delta = sign * max(-step, min(forward, sign*delta))
        limit = self.fighter.stats.width / 2
        radius = HEAD_R * SCALE
        return max(-limit, min(limit, old.plant + max(-radius, min(radius, delta))))

    def advance(self, sprites, stage, freeze=0):
        f = self.fighter
        x = f.position.x
        floor = foot_line(f, stage)
        move = sprites._resolve_state(f)[0]
        if move == 'run':
            if f.grounded and self.grounded:
                self.gait = (self.gait + abs(x-self.x)/STRIDE) % 1.
            phase = self.gait
        else:
            phase = sprites._phase(f, stage) / LAST
        joints, blend = self._sample(f.state, move, phase)
        facing = self._facing(f.facing_right)
        old = self.frame
        tint = _tint(f, old.tint if old else CLEAR)
        shake = self._shake(freeze, f.grounded)
        plant = self._plant(move, joints, facing, x, f.grounded, blend)
        trail = None
        if old and move in STRIKE and old.move == move and .12 <= phase <= .86:
            trail = old.joints, old.facing, self.x+old.plant+old.shake[0], self.floor+old.shake[1]
        self.x, self.floor, self.grounded = x, floor, f.grounded
        palette = sprites._resolve_palette(f) or ('rush' if f.player_id == 0 else 'zone')
        self.frame = Frame(palette, move, phase, joints, blend, facing, tint, shake, plant, trail)
        return self.frame
