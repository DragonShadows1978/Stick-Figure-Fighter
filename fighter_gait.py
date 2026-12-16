"""Planted-foot stick-skeleton gait layered on PS3's Animator."""
from dataclasses import dataclass
from math import cos, pi, radians, sin, sqrt

import gait_tuning as T
from fighter_animation import Animator, FEET, Frame, SOLE, STRIKE
from fighter_rig import DEFAULT_POSE, MOVES, sample_track, solve_pose
from game_engine import FighterState
from sprite_system import LAST, SCALE, STATE_TO_MOVE, foot_line

_REST = solve_pose({})
THIGH = abs(_REST['lKnee'] - _REST['lHip']) * SCALE
SHIN = abs(_REST['lAnkle'] - _REST['lKnee']) * SCALE
FOOT = abs(_REST['lToe'] - _REST['lAnkle']) * SCALE
LEG = THIGH + SHIN
IDLE_PERIOD = STATE_TO_MOVE[FighterState.IDLE][2] * LAST
LOCO = (FighterState.IDLE, FighterState.WALKING, FighterState.RUNNING)
ATTACKS = (FighterState.ATTACKING, FighterState.SPECIAL, FighterState.COUNTER, FighterState.REFLECTING)
UPPER = ('torso_tilt', 'head_tilt', 'neck_len', 'squash', 'l_shoulder', 'l_elbow', 'r_shoulder', 'r_elbow')
ARM = ('Shoulder', 'Elbow', 'Wrist')
ARM_PARAMS = ('l_shoulder', 'l_elbow', 'r_shoulder', 'r_elbow')
LEG_KEYS = ('Knee', 'Ankle', 'Toe')
SIDES = ('l', 'r')
OTHER = {'l': 'r', 'r': 'l'}
KICKS = ('kick', 'roundhouse')


def _quintic(t):
    return t*t*t*(10 + t*(-15 + 6*t))


def _smooth(t):
    return t*t*(3 - 2*t)


def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


# Prior art: analytic two-bone inverse kinematics by the law of cosines (e.g. Tolani, Goswami & Badler
# 2000, "Real-time inverse kinematics techniques for anthropomorphic limbs"). PS5_G adds the facing-signed
# bend and the turn foreshortening of the knee offset. Unverified, lead to check "two bone IK law of cosines".
def knee_for(hip, ankle, bend):
    d = ankle - hip
    if abs(d) < 1e-9:
        return hip + 1j*THIGH, ankle
    dist = _clamp(abs(d), abs(THIGH - SHIN) + 1e-6, LEG * T.REACH_HARD)
    u = d / abs(d)
    along = (THIGH*THIGH - SHIN*SHIN + dist*dist) / (2*dist)
    side = sqrt(max(0., THIGH*THIGH - along*along))
    return hip + u*along - 1j*u*side*bend, hip + u*dist


def toe_of(knee, ankle, facing, pitch=None):
    if pitch is None:
        return ankle - 1j * (ankle - knee) / abs(ankle - knee) * FOOT * facing
    a = radians(pitch)
    return ankle + FOOT * complex(facing * cos(a), sin(a))


@dataclass(slots=True)
class Foot:
    x: float
    planted: bool = True
    age: int = 0
    x0: float = 0.
    target: float = 0.
    span: int = 1
    peak: float = 0.
    lift: float = 0.
    pitch: float = 0.
    kind: str = ''


# Prior art: procedural stepping with planted feet and swing targets predicted from body velocity
# (Rosen, GDC 2014 "An Indie Approach to Procedural Animation"; Johansen 2009 "Automated semi-procedural
# animation for character locomotion"), Kovar et al. (2002) stance constraints, inverted-pendulum pelvis
# height over the stance foot (compass-gait walking, McGeer 1990) and the spring-mass run (Blickhan 1989).
# PS5_G's own: layering on PS3's Animator so attack poses and blend windows stay PS3's, the world-anchored
# legs through PS3's facing projection, the profile narrowing of hips and shoulders, and the start/stop/turn
# rules. Unverified, lead to check "procedural foot placement game animation", "semi-procedural locomotion
# Johansen", "compass gait McGeer", "spring mass running Blickhan".
class Gait:
    def __init__(self, fighter):
        self.fighter = fighter
        self.anim = Animator(fighter)
        self.frame = None
        self.x = fighter.position.x
        self.floor = None
        self.grounded = fighter.grounded
        self.params = None
        self.feet = None
        self.legs = None
        self.air = 0
        self.body = fighter.position.x
        self.bv = 0.
        self.push = 0.
        self.v = 0.
        self.acc = 0.
        self.lean = 0.
        self.loco = 0.
        self.rho = 1.
        self.rho_from = 1.
        self.was_loco = False
        self.swing = {'l': 0., 'r': 0.}
        self.clock = 0
        self.still = 0
        self.hold = 0
        self.settles = 0
        self.pelvis_y = None
        self.pivot = None
        self.closed = True
        self.ratio = 0.
        self._offset = {'l': 0., 'r': 0.}
        self.carry = None

    def _upper(self, sign):
        rest = DEFAULT_POSE | sample_track(MOVES['idle']['track'], (self.clock % IDLE_PERIOD) / IDLE_PERIOD)
        q = dict(rest)
        q['torso_tilt'] += self.lean * sign
        q['head_tilt'] -= self.lean * sign * T.HEAD_KEEP
        return q, rest

    def _arms(self, q, rest, speed, reach, freeze):
        amp = min(T.ARM_SWING_MAX, T.ARM_SWING_PER_SPEED * speed)
        spread = max(0., 1 - speed / T.WALK_REF)
        for s in SIDES:
            leg = reach.get(s)
            target = 0. if leg is None else -_clamp(leg, -1., 1.)
            if not freeze:
                self.swing[s] += (target - self.swing[s]) * T.ARM_FOLLOW
            q[s + '_shoulder'] = rest[s + '_shoulder'] * spread - self.swing[s] * amp
            bend = T.ELBOW_WALK * min(1., speed / T.WALK_REF) + T.ELBOW_PER_SPEED*speed + \
                T.ELBOW_SWING*max(0., self.swing[s])
            q[s + '_elbow'] = _clamp(max(rest[s + '_elbow'], bend), 0., T.ELBOW_MAX)

    def _stride(self, speed, running):
        if running:
            return min(T.RUN_STRIDE_MAX, T.RUN_STRIDE_BASE + T.RUN_STRIDE_PER_SPEED*speed)
        return min(T.STRIDE_MAX, T.STRIDE_BASE + T.STRIDE_PER_SPEED*speed)

    def _lift(self, foot, target, span, kind):
        foot.planted = False
        foot.age = 0
        foot.x0 = foot.x
        foot.target = target
        foot.span = max(1, span)
        foot.peak = min(T.LIFT_MAX, T.LIFT_PEAK + T.LIFT_PER_SPEED*abs(self.v))
        foot.kind = kind
        foot.lift = T.CLEAR

    def _swing(self, foot, target):
        foot.age += 1
        if target is not None:
            foot.target = target
        u = min(1., foot.age / foot.span)
        done = _smooth(min(1., (foot.age - 1) / foot.span))
        foot.x += (foot.target - foot.x) * ((_smooth(u) - done) / (1 - done) if done < 1 else 1.)
        if u >= 1.:
            foot.planted = True
            foot.age = 0
            foot.lift = 0.
            foot.pitch = 0.
            foot.x = foot.target
            return True
        foot.lift = max(T.CLEAR, foot.peak * sin(pi*u))
        foot.pitch = T.TOE_PUSH_DEG*(1-u)**3 - T.TOE_UP_DEG*sin(pi*u)*u
        return False

    def _step(self, homes, facing, running, loco, stance=None):
        feet = self.feet
        seat = stance or homes
        shut = stance or {s: homes[s] - self._offset[s] for s in SIDES}
        v = self.v
        speed = abs(v)
        moving = speed > T.MOVING
        stride = self._stride(speed, running)
        ahead = T.AHEAD * stride / 2
        share = T.RUN_SWING_SHARE if running else T.SWING_SHARE
        span = int(_clamp(round(share * stride / speed), T.SWING_MIN, T.SWING_MAX)) if moving else T.SETTLE_SWING
        direction = 1. if v > 0 else -1.
        lags = {s: (homes[s] - feet[s].x) * direction for s in SIDES}
        for s in SIDES:
            foot = feet[s]
            if foot.kind == 'kick':
                continue
            if not foot.planted:
                if moving and foot.kind == 'step' and (foot.target - foot.x0) * direction < 0:
                    foot.span = min(foot.span, foot.age + T.REVERSE_LAND)
                    foot.x0 = foot.x
                other = feet[OTHER[s]]
                if moving and other.planted:
                    room = (T.HOLD_REACH - lags[OTHER[s]]) / speed
                    foot.span = min(foot.span, foot.age + max(1, int(room)))
                rem = foot.span - foot.age
                target = homes[s] + v*rem + direction*ahead if moving and foot.kind == 'step' else None
                if foot.kind == 'close' and moving and 0 < self.ratio < 1:
                    target = shut[s] + v / (1 - self.ratio)
                self._swing(foot, target)
            else:
                foot.age += 1
        turning = self.pivot is not None
        if moving:
            if self.still >= T.STILL_WAIT:
                self.hold = T.START_HOLD
                self.closed = False
                self.settles = 0
            self.still = 0
            if self.hold:
                self.hold -= 1
                if loco:
                    return
            if speed < T.STOP_SPEED and self.acc * direction < 0 and abs(self.push) < T.STOP_SPEED:
                if self.closed:
                    return
                if stance:
                    trail = max(SIDES, key=lambda k: abs(stance[k] - feet[k].x))
                else:
                    trail = max(SIDES, key=lambda k: (homes[k] - feet[k].x) * direction)
                if trail != self.pivot and feet[trail].planted and feet[OTHER[trail]].planted and feet[OTHER[trail]].age >= T.MIN_DOUBLE:
                    self.closed = True
                    rest = v / (1 - self.ratio) if 0 < self.ratio < 1 else 0.
                    self._lift(feet[trail], shut[trail] + rest, T.SETTLE_SWING, 'close')
                    self.settles = 1
                return
            lags = {s: (homes[s] - feet[s].x) * direction for s in SIDES}
            limit = min(stride / 2, T.HOLD_REACH - speed * T.SWING_FAST)
            for s in sorted(SIDES, key=lambda k: -lags[k]):
                foot, other = feet[s], feet[OTHER[s]]
                if not foot.planted or lags[s] <= limit or (turning and self.pivot == s):
                    continue
                if other.planted and other.age >= T.MIN_DOUBLE and lags[OTHER[s]] < lags[s]:
                    room = (T.HOLD_REACH - lags[OTHER[s]]) / speed
                    quick = int(_clamp(min(span, room), T.SWING_FAST, T.SWING_MAX))
                    self._lift(foot, homes[s] + v*quick + direction*ahead, quick, 'step')
                    if not loco:
                        foot.peak *= T.LIFT_ATTACK
                    break
        else:
            self.still += 1
            if self.still >= T.STILL_WAIT and all(f.planted for f in feet.values()):
                tol = T.SETTLE_TOL if self.settles == 0 else T.SETTLE_TOL_SECOND
                worst = max(SIDES, key=lambda k: abs(feet[k].x - seat[k]))
                foot, other = feet[worst], feet[OTHER[worst]]
                if abs(foot.x - seat[worst]) > tol and other.age >= T.MIN_DOUBLE and \
                        not (turning and self.pivot == worst):
                    target = seat[worst]
                    if self.settles:
                        target = other.x + seat[worst] - seat[OTHER[worst]]
                    self._lift(foot, target, T.SETTLE_SWING, 'settle')
                    self.settles += 1

    def _height(self, hips_rel, px, ground, target):
        req = -1e9
        reach = LEG * T.REACH
        for s in SIDES:
            foot = self.feet[s]
            if not foot.planted:
                continue
            dx = px + hips_rel[s].real - foot.x
            if abs(dx) >= reach:
                return None, s
            req = max(req, (ground - SOLE) - hips_rel[s].imag - sqrt(reach*reach - dx*dx))
        if req > ground - SOLE - LEG * T.CROUCH_MIN:
            planted = [s for s in SIDES if self.feet[s].planted]
            return None, max(planted, key=lambda k: abs(px + hips_rel[k].real - self.feet[k].x))
        return max(target, req), None

    def advance(self, sprites, stage, freeze=0):
        f = self.fighter
        anim = self.anim
        if self.params is not None:
            anim.pose = self.params
        base = anim.advance(sprites, stage, freeze)
        x = f.position.x
        grounded = f.grounded
        old = self.frame
        push = 0. if old is None else x - self.x
        if not freeze:
            self.push = push
        if old is None or abs(push) > T.RESET_JUMP:
            self.feet = None
            self.legs = None
            self.body = x
            self.bv = push = 0.
        if not freeze:
            self.clock += 1
            if grounded and self.grounded:
                if abs(push - self.bv) > T.BODY_SNAP:
                    self.bv = push
                else:
                    want = push + T.BODY_PULL * (self.x - self.body)
                    self.bv += _clamp(want - self.bv, -T.BODY_ACCEL, T.BODY_ACCEL)
                body = _clamp(self.body + self.bv, x - T.BODY_LAG, x + T.BODY_LAG)
                raw = body - self.body
                self.body = body
                self.acc += ((raw - self.v) - self.acc) * T.ACCEL_FOLLOW
                self.ratio = raw / self.v if abs(self.v) > T.MOVING and raw * self.v > 0 else 0.
                self.v = raw
            else:
                self.body = x + (self.body - x) * T.AIR_RELEASE
                self.bv = push
                self.acc *= 1 - T.ACCEL_FOLLOW
        facing = base.facing
        sign = 1. if facing > 0 else -1.
        speed = abs(self.v) if grounded else 0.
        running = f.state == FighterState.RUNNING
        loco = grounded and f.state in LOCO
        profile = 1 - (1 - T.PROFILE_WALK) * min(1., speed / T.WALK_REF)
        if loco:
            self.loco = 1. if old is None else min(1., self.loco + T.LOCO_RISE)
            self.rho += (profile - self.rho) * T.PROFILE_FOLLOW
        else:
            if self.was_loco:
                self.rho_from = self.rho
            self.loco = 0.
            if anim.origin is not None and self.rho_from != 1.:
                self.rho = self.rho_from + (1 - self.rho_from) * _quintic(anim.age / anim.length)
            else:
                self.rho = self.rho_from = 1.
        self.was_loco = loco
        if not freeze:
            lean = _clamp(T.LEAN_SPEED*self.v + T.LEAN_ACCEL*self.acc, -T.LEAN_MAX, T.LEAN_MAX) if grounded else 0.
            self.lean += (lean - self.lean) * T.LEAN_FOLLOW
        params = dict(anim.pose)
        if self.loco:
            q, rest = self._upper(sign)
            self._arms(q, rest, speed, {}, True)
            for k in UPPER:
                params[k] = params[k] + (q[k] - params[k]) * self.loco
        joints = solve_pose(params)
        pelvis = joints['pelvis']
        if self.rho != 1.:
            for s in SIDES:
                shift = (joints[s + 'Shoulder'] - joints['shoulderMid']) * (self.rho - 1)
                for k in ARM:
                    joints[s + k] = joints[s + k] + shift
                joints[s + 'Hip'] = pelvis + (joints[s + 'Hip'] - pelvis) * self.rho
        authored = solve_pose(params | {s + '_knee': max(T.KNEE_MIN_DEG, params[s + '_knee']) for s in SIDES})
        px = self.body + base.shake[0]
        if grounded:
            floor = self._ground(f, stage, joints, authored, base, px, facing, profile, loco, running, freeze)
        else:
            floor = self._air(f, stage, joints, authored, px, facing)
        if self.loco:
            reach = {}
            if self.feet and self.legs:
                half = max(1., self._stride(speed, running) / 2)
                for s in SIDES:
                    reach[s] = (self.feet[s].x - self.legs['hips'][s]) * sign / half
            self._arms(q, rest, speed, reach, freeze)
            for k in ARM_PARAMS:
                params[k] = anim.pose[k] + (q[k] - anim.pose[k]) * self.loco
            arms = solve_pose(params)
            for side in SIDES:
                shift = (arms[side + 'Shoulder'] - arms['shoulderMid']) * (self.rho - 1)
                for k in ARM:
                    joints[side + k] = arms[side + k] + shift
        self.params = params
        trail = None
        if old and base.move in STRIKE and old.move == base.move and .12 <= base.phase <= .86:
            trail = old.joints, old.facing, self.x + old.plant + old.shake[0], self.floor + old.shake[1]
        self.x, self.floor, self.grounded = x, floor, grounded
        self.frame = Frame(base.palette, base.move, base.phase, joints, base.blend, facing, base.tint,
                           base.shake, self.body - x, trail)
        return self.frame

    def _ground(self, f, stage, joints, authored, base, px, facing, profile, loco, running, freeze):
        ground = foot_line(f, stage)
        sx = SCALE * facing
        hips_rel = {s: complex(joints[s + 'Hip'].real * sx, joints[s + 'Hip'].imag * SCALE) for s in SIDES}
        if not freeze:
            if f.state not in ATTACKS:
                self.carry = None
            elif abs(self.v) > T.MOVING:
                self.carry = base.move
        if loco:
            homes = {s: px + _REST[s + 'Hip'].real * sx * profile for s in SIDES}
            self._offset = {s: _REST[s + 'Hip'].real * sx * (profile - 1) for s in SIDES}
        else:
            moving = min(1., abs(self.v) / T.WALK_REF)
            homes = {s: px + (authored[s + 'Ankle'].real * (1 - moving) + _REST[s + 'Hip'].real * moving) * sx
                     for s in SIDES}
        if self.feet is None or not self.grounded:
            if self.legs is not None and not self.grounded:
                last = self.legs['ankles']
                low = max(SIDES, key=lambda k: last[k].imag)
                self.feet = {s: Foot(last[s].real) for s in SIDES}
                self._lift(self.feet[OTHER[low]], last[OTHER[low]].real + self.v*T.LAND_SWING, T.LAND_SWING, 'land')
            else:
                self.feet = {s: Foot(homes[s]) for s in SIDES}
            self.still = T.STILL_WAIT
            self.hold = 0
        if not freeze:
            if abs(facing) >= 1. and abs(self.frame.facing if self.frame else facing) >= 1.:
                self.pivot = None
            elif self.pivot is None and abs(facing) < 1.:
                planted = [s for s in SIDES if self.feet[s].planted]
                self.pivot = max(planted, key=lambda k: self.feet[k].age) if planted else None
            # Prior art (PS5_G_A2): none known to me for closing a stop inside a carried attack on the standing stance;
            # unverified, lead to check "procedural stepping stop inside attack animation foot settle".
            stance = None
            if not loco and self.carry == base.move:
                stance = {s: px + _REST[s + 'Hip'].real * sx for s in SIDES}
            self._step(homes, facing, running, loco, stance)
        speed = abs(self.v)
        if loco:
            crouch = (T.RUN_CROUCH if running else T.WALK_CROUCH) * min(2., speed / T.WALK_REF)
            give = 0.
            drop = None
            half = max(1., self._stride(speed, running) / 2)
            for s in SIDES:
                foot = self.feet[s]
                if not foot.planted or speed <= T.MOVING:
                    continue
                if foot.age < T.GIVE_SPAN:
                    give = max(give, LEG * T.STANCE_GIVE * sin(pi * foot.age / T.GIVE_SPAN))
                dx = min(abs(px + hips_rel[s].real - foot.x) / half, 1.)
                sink = T.RUN_SPRING * LEG * cos(pi / 2 * dx) if running else T.BOB * (1 - sqrt(1 - dx*dx))
                drop = sink if drop is None else min(drop, sink)
            target = ground - SOLE - LEG * (T.STANCE_REACH - crouch) + give + (drop or 0.)
        else:
            target = ground - SOLE - SCALE * max(authored['lAnkle'].imag, authored['rAnkle'].imag)
        if self.pelvis_y is not None:
            target = self.pelvis_y if freeze else self.pelvis_y + (target - self.pelvis_y) * T.HEIGHT_FOLLOW
        y = target
        for _ in range(3):
            y, drop = self._height(hips_rel, px, ground, target)
            if drop is None:
                break
            foot = self.feet[drop]
            direction = 1. if self.v >= 0 else -1.
            self._lift(foot, homes[drop] + self.v*T.HOP_SWING + direction*T.AHEAD*self._stride(speed, running)/2,
                       T.HOP_SWING, 'step')
            self._swing(foot, None)
        if y is None:
            y = target
        self.pelvis_y = y
        strike = STRIKE[base.move][0] if base.move in KICKS and f.state != FighterState.HITSTUN else None
        bend = facing
        ankles, toes, hip_x = {}, {}, {}
        for s in SIDES:
            hip = complex(px + hips_rel[s].real, y + hips_rel[s].imag)
            hip_x[s] = hip.real
            foot = self.feet[s]
            if s == strike:
                if foot.kind != 'kick':
                    foot.kind = 'kick'
                    foot.age = 0
                    foot.planted = False
                    foot.x0 = foot.x - px
                    foot.target = foot.lift
                if not freeze:
                    foot.age += 1
                w = _smooth(min(1., foot.age / T.KICK_BLEND))
                aim = complex(authored[s + 'Ankle'].real * sx, authored[s + 'Ankle'].imag * SCALE)
                start = complex(foot.x0, ground - SOLE - foot.target - y)
                ankle = complex(px, y) + start + (aim - start) * w
                ankle = complex(ankle.real, min(ankle.imag, ground - SOLE - T.CLEAR))
                knee, ankle = knee_for(hip, ankle, bend)
                toe = toe_of(knee, ankle, facing)
                low = max(ankle.imag, toe.imag)
                if low > ground - SOLE - T.CLEAR:
                    knee, ankle = knee_for(hip, ankle - 1j*(low - (ground - SOLE - T.CLEAR)), bend)
                    toe = toe_of(knee, ankle, facing)
                    if toe.imag > ground - SOLE - T.CLEAR:
                        toe = ankle + FOOT * facing
                foot.x = ankle.real
                foot.lift = ground - SOLE - ankle.imag
            else:
                if foot.kind == 'kick' and not foot.planted:
                    self._lift(foot, homes[s], T.LAND_SWING, 'settle')
                    foot.lift = max(T.CLEAR, foot.lift)
                ankle = complex(foot.x, ground - SOLE - foot.lift)
                knee, ankle = knee_for(hip, ankle, bend)
                toe = toe_of(knee, ankle, facing, foot.pitch)
                if not foot.planted:
                    low = max(ankle.imag, toe.imag)
                    limit = ground - SOLE - T.CLEAR
                    if low > limit:
                        knee, ankle = knee_for(hip, ankle - 1j*(low - limit), bend)
                        toe = toe_of(knee, ankle, facing, foot.pitch)
            joints[s + 'Hip'] = self._rig(hip, px, y, facing)
            joints[s + 'Knee'] = self._rig(knee, px, y, facing)
            joints[s + 'Ankle'] = self._rig(ankle, px, y, facing)
            joints[s + 'Toe'] = self._rig(toe, px, y, facing)
            ankles[s], toes[s] = ankle, toe
        self.legs = dict(ankles=ankles, hips=hip_x, rel={s: {k: joints[s + k] for k in LEG_KEYS} for s in SIDES})
        self.air = 0
        return max(max(ankles[s].imag, toes[s].imag) for s in SIDES) + SOLE

    def _rig(self, p, px, py, facing):
        return complex((p.real - px) / (SCALE * facing), (p.imag - py) / SCALE)

    def _air(self, f, stage, joints, authored, px, facing):
        self.feet = None
        self.pelvis_y = None
        self.air += 1
        w = _quintic(min(1., self.air / T.AIR_BLEND)) if self.legs else 1.
        for s in SIDES:
            knee, ankle = authored[s + 'Knee'], authored[s + 'Ankle']
            pose = {'Knee': knee, 'Ankle': ankle, 'Toe': toe_of(knee, ankle, 1. / SCALE)}
            for k in LEG_KEYS:
                a = pose[k]
                if self.legs and w < 1.:
                    b = self.legs['rel'][s][k]
                    a = b + (a - b) * w
                joints[s + k] = a
        floor = foot_line(f, stage)
        py = floor - SOLE - SCALE * max(joints[k].imag for k in FEET)
        world = lambda q: complex(px + q.real*SCALE*facing, py + q.imag*SCALE)
        ankles = {s: world(joints[s + 'Ankle']) for s in SIDES}
        hips = {s: world(joints[s + 'Hip']).real for s in SIDES}
        self.legs = dict(ankles=ankles, hips=hips, rel={s: {k: joints[s + k] for k in LEG_KEYS} for s in SIDES})
        return floor
