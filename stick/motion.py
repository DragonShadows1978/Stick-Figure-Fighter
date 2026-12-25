"""
What plays when.

One Actor per fighter turns simulation state into a posed Skeleton every frame:

  * picks the target pose: a move clip, the gait, the air pose, a hit reaction
  * melts out of whatever the body was doing before, carrying its momentum
    (inertialised blending), so nothing ever pops
  * keeps feet planted in the world and takes steps to move them
  * adds follow-through: heads, arms and hips lag, overshoot and settle
"""
import math
from collections import deque
from types import SimpleNamespace
from typing import Dict, List, Optional, Tuple

from engine import AttackType, FOOT_OFFSET, FighterState

from .body import ANGLES, INDEX, N, Skeleton, build_for, solve
from . import moves
from .moves import AIR_ATTACKS, Clip

S = FighterState
_ATTACKING = (S.ATTACKING, S.SPECIAL, S.COUNTER, S.REFLECTING)
_I = INDEX
_FEET = ((_I["fx"], _I["fy"]), (_I["bx"], _I["by"]))
_LN2 = 0.6931472
# Fields that never carry momentum into the next pose
_NO_MOMENTUM = frozenset(_I[k] for k in ("st", "xf", "xb", "fx", "fy", "bx", "by"))
_LIMB = {"fh": ("front_hand", "front_elbow"), "bh": ("back_hand", "back_elbow"),
         "ff": ("front_foot", "front_knee"), "bf": ("back_foot", "back_knee"),
         "fk": ("front_knee", "hip"), "fe": ("front_elbow", "neck"), "be": ("back_elbow", "neck"),
         "hd": ("head", "neck")}


def _wrap(d: float) -> float:
    return (d + 180.0) % 360.0 - 180.0


def _smooth(t: float) -> float:
    return t * t * (3 - 2 * t)


class _Spring:
    """Damped spring at rest on zero; kick it and it swings back."""
    __slots__ = ("x", "v", "k", "c", "limit")

    def __init__(self, k: float, c: float, limit: float):
        self.x = self.v = 0.0
        self.k, self.c, self.limit = k, c, limit

    def step(self, kick: float = 0.0) -> float:
        self.v += kick - self.k * self.x - self.c * self.v
        self.x = max(-self.limit, min(self.limit, self.x + self.v))
        return self.x


class _Foot:
    """One foot's relationship with the floor."""
    __slots__ = ("x", "lift", "mode", "x0", "lift0", "t", "dur", "land")
    FREE, DOWN, SWING = "free", "down", "swing"

    def __init__(self):
        self.x = self.lift = self.x0 = self.lift0 = self.t = 0.0
        self.dur = 1.0
        self.land = 0.0            # gait: how far behind the front of the step it ends, in strides
        self.mode = self.FREE

    def plant(self, x: float):
        self.x, self.lift, self.mode = x, 0.0, self.DOWN

    def start_swing(self, dur: float = 6.0):
        self.x0, self.lift0, self.t, self.dur, self.mode = self.x, self.lift, 0.0, max(1.0, dur), self.SWING


class Actor:
    def __init__(self, character_type: Optional[str] = None):
        self.char = character_type
        self.build = build_for(character_type)
        self.style = moves.style_for(character_type)
        self.reset()

    def reset(self):
        self.clock = 0.0
        self.v: List[float] = list(self.style.stance)      # displayed pose
        self.vel = [0.0] * N
        self.off = [0.0] * N                               # leftover from the previous motion
        self.offv = [0.0] * N
        self.blend = 2.0
        self.key = None
        self.theta: Optional[float] = None                 # heading, degrees: 0 right, 180 left
        self.feet = [_Foot(), _Foot()]                     # near, far
        self.phase = 0.0
        self.walking = False
        self.prev = None
        self.jump2 = None
        self.spin = 0.0
        self.spin_v = 0.0
        self.hit = (0.0, 0.0)
        self.hit_t = 0.0
        self.hip = _Spring(0.105, 0.36, 20)
        self.head = _Spring(0.16, 0.42, 26)
        self.arms = _Spring(0.075, 0.26, 40)
        self.trails: Dict[str, deque] = {}
        self.sk: Optional[Skeleton] = None

    # ------------------------------------------------------------------ which pose

    @staticmethod
    def timing(attack) -> Tuple[float, float, float]:
        if attack.hitboxes:
            a0 = min(h.active_frames[0] for h in attack.hitboxes)
            a1 = max(h.active_frames[1] for h in attack.hitboxes)
        else:
            a0 = attack.startup_frames
            a1 = a0 + max(4, (attack.total_frames - a0) // 2)
        a0 = max(1.0, a0)
        a1 = max(a0 + 1.0, a1)
        return a0, a1, max(a1 + 1.0, attack.total_frames)

    def _plan(self, f, face: float, landed: bool, took_off: bool):
        """-> (key, target pose, blend half-life, clip info or None, feet mode)"""
        st, style = f.state, self.style
        clip = getattr(f, "clip", None)
        if clip is not None:                                # puppets for menus
            t = f.clip_frame
            return ("clip", id(clip)), clip.sample(t, style.stance), clip.blend, None, "clip"

        attack = f.current_attack
        if st in _ATTACKING and attack is not None:
            clip = moves.clip_for(self.char, attack.attack_type)
            timing = self.timing(attack)
            t = float(f.attack_frame)
            airborne = attack.attack_type in AIR_ATTACKS
            base = style.air if (airborne or not f.grounded) else style.stance
            v = clip.sample(t, base, timing)
            key = ("attack", id(attack), f.grounded, self._attack_serial(f))
            info = (clip, t, timing, base)
            if airborne and f.grounded:
                # Touched down mid-swing: the arms finish the move, the legs take the landing
                s = style.stance
                for name in ("fx", "fy", "bx", "by", "tf", "tb", "rot", "yaw"):
                    v[_I[name]] = s[_I[name]]
                v[_I["hy"]] = s[_I["hy"]] + 7
                return key, v, 1.6, info, "plant"
            if f.grounded and clip.hop:
                span = max(0.0, min(1.0, (t - timing[0] * 0.8) / (timing[2] * 0.72)))
                v[_I["hy"]] -= clip.hop * 4 * span * (1 - span)
                lift = clip.hop * 4 * span * (1 - span)
                v[_I["fy"]] += lift
                v[_I["by"]] += lift
            return key, v, clip.blend, info, "slide" if clip.slide or not f.grounded else "clip"

        if st == S.HITSTUN:
            push, power = self.hit
            v = moves.hit_pose(style, push, power, self.hit_t, f.grounded)
            if not f.grounded:
                v[_I["rot"]] = self.spin
            return ("hit", f.grounded), v, 1.0, None, "plant" if f.grounded else "air"

        if st == S.DODGING and f.dodge_type is not None:
            clip = moves.DODGES[f.dodge_type]
            v = clip.sample(float(f.state_frame), style.stance if f.grounded else style.air)
            return ("dodge", f.dodge_type), v, clip.blend, None, "slide" if clip.slide or not f.grounded else "clip"

        if not f.grounded:
            if self.jump2 is not None:
                clip = moves.JUMP2.get(self.char or "", moves.JUMP2["FLEX"])
                self.jump2 += 1
                if self.jump2 < clip.length:
                    return ("jump2",), clip.sample(self.jump2, style.air), clip.blend, None, "air"
                self.jump2 = None
            v = moves.air_pose(style, f.velocity.y, f.velocity.x * (1 if face >= 0 else -1))
            return ("air",), v, 3.2, None, "air"

        if st in (S.WALKING, S.RUNNING):
            return ("walk",), moves.gait_pose(style, self.phase), 2.6, None, "walk"
        if st in (S.SHIELDING, S.GRABBING):
            v = moves.vec(style.stance, **moves.GUARD)
            return ("guard",), list(v), 1.6, None, "plant"
        if st == S.CROUCH:
            return ("crouch",), list(moves.vec(style.stance, **moves.CROUCH)), 2.0, None, "plant"
        if st == S.SHIELD_STUN:
            return ("dizzy",), moves.dizzy_pose(style, self.clock), 4.0, None, "plant"
        v = list(style.stance)
        style.idle(self.clock, v)
        return ("idle",), v, 3.0, None, "plant"

    def _attack_serial(self, f) -> int:
        # The same move started again is a new motion
        if self.prev and f.attack_frame < self.prev.attack_frame:
            self._serial = getattr(self, "_serial", 0) + 1
        return getattr(self, "_serial", 0)

    # ------------------------------------------------------------------ per frame

    def update(self, f, x: Optional[float] = None, ground: Optional[float] = None) -> Skeleton:
        """Advance one frame and return the posed figure. f is an engine Fighter (or a puppet)."""
        x = f.position.x if x is None else x
        ground = f.position.y + FOOT_OFFSET if ground is None else ground
        self.clock += 1
        prev = self.prev
        if prev is None or abs(x - prev.x) > 70 or abs(ground - prev.ground) > 90:
            fresh = prev is None or f.stocks != prev.stocks or abs(x - prev.x) > 260
            if fresh:
                clock = self.clock
                self.reset()
                self.clock = clock
            prev = SimpleNamespace(x=x, ground=ground, vx=f.velocity.x, vy=f.velocity.y, grounded=f.grounded,
                                   attack_frame=0, state=f.state, state_frame=0, stocks=f.stocks,
                                   hitstun=0, damage=f.damage_percent)
            if fresh:
                side = 1 if f.facing_right else -1
                for foot, (ix, _) in zip(self.feet, _FEET):
                    foot.x = x + self.style.stance[ix] * side
                    if f.grounded:
                        foot.plant(foot.x)
            else:                                          # a blink (teleport): bring the feet along
                for foot in self.feet:
                    foot.x += x - self.prev.x
            self.prev = prev
        dx = x - prev.x

        # --- heading
        want = 0.0 if f.facing_right else 180.0
        if self.theta is None:
            self.theta = want
        rate = 60.0 if f.state in _ATTACKING else 45.0 if f.grounded else 32.0
        old = self.theta
        self.theta += max(-rate, min(rate, want - self.theta))
        if (old < 90) != (self.theta < 90):                # edge-on: near and far legs trade places
            self.feet.reverse()
            if self.walking:
                self.key = None                            # the arms ease over to their new partners
            self.phase = (self.phase + 0.5) % 1.0
            for a, b in (("fx", "bx"), ("fy", "by"), ("tf", "tb")):
                for arr in (self.v, self.vel, self.off, self.offv):
                    arr[_I[a]], arr[_I[b]] = arr[_I[b]], arr[_I[a]]
        side = 1 if self.theta < 90 else -1
        face = side * max(1e-4, abs(math.cos(math.radians(self.theta))))
        turning = abs(self.theta - want) > 1

        # --- events
        landed = f.grounded and not prev.grounded
        took_off = prev.grounded and not f.grounded
        if landed:
            self.hip.v += min(7.5, max(1.5, prev.vy * 0.5))
            self.arms.v -= min(12.0, max(2.0, prev.vy * 0.8))
            self.jump2 = None
            self.spin = self.spin_v = 0.0
        if f.state == S.HITSTUN and (prev.state != S.HITSTUN or f.hitstun_frames > prev.hitstun):
            power = math.hypot(f.velocity.x, f.velocity.y)
            push = f.velocity.x * side
            self.hit = (-1.0 if push <= 0.3 else 1.0, power)
            self.hit_t = 0.0
            self.key = None                                # each hit is its own jolt
            self.head.v += (1 if push > 0 else -1) * -min(16.0, 5 + power)
            self.spin = _wrap(self.v[_I["rot"]])
            self.spin_v = (1 if push > 0 else -1) * (max(0.0, power - 5.5) * 1.9)
            self.spin_v = max(-26.0, min(26.0, self.spin_v))
        if f.state == S.HITSTUN:
            self.hit_t += 1
            self.spin += self.spin_v
            self.spin_v *= 0.985
        if (not f.grounded and not prev.grounded and f.state == S.JUMPING
                and f.velocity.y < prev.vy - 4 and prev.state != S.HITSTUN):
            self.jump2 = 0
        if f.state in _ATTACKING or f.state in (S.HITSTUN, S.DODGING):
            self.jump2 = None

        if f.grounded and f.state in (S.WALKING, S.RUNNING):
            self._gait_start(f, x)
        # --- target pose, blended from whatever came before
        key, target, blend, info, feet_mode = self._plan(f, face, landed, took_off)
        if key != self.key:
            for i in range(N):                             # carry on from the displayed pose, at its speed
                d, m = self.v[i] - target[i], 0.0 if i in _NO_MOMENTUM else self.vel[i]
                if i in ANGLES:
                    d, m = _wrap(d), max(-22.0, min(22.0, m))
                self.off[i], self.offv[i] = d, m
            if took_off and f.state != S.HITSTUN:
                self.off[_I["hy"]] += 11                    # legs drive off the floor before they leave it
            self.key = key
            self.blend = blend
        # The leftover dies away like a critically damped spring
        y = 2 * _LN2 / self.blend
        e = math.exp(-y)
        for i in range(N):
            o, ov = self.off[i], self.offv[i]
            j = ov + o * y
            self.off[i] = e * (o + j)
            self.offv[i] = e * (ov - j * y)
        v = [t + o for t, o in zip(target, self.off)]

        # --- follow-through
        ax = (f.velocity.x - prev.vx) * side
        ax = max(-9.0, min(9.0, ax))
        hip = self.hip.step()
        head = self.head.step(-ax * 1.5)
        arms = self.arms.step(-ax * 2.0)
        soft = 0.35 if info is not None else 1.0            # attacks stay crisp
        v[_I["hy"]] += hip * soft
        v[_I["sp"]] += (hip * 0.9 + head * 0.25) * soft
        v[_I["hd"]] += (head * 0.9 - hip * 0.6) * soft
        v[_I["af"]] += arms * soft
        v[_I["ab"]] += arms * 0.85 * soft
        v[_I["ef"]] = max(0.0, min(150.0, v[_I["ef"]] - arms * 0.5 * soft))
        v[_I["eb"]] = max(0.0, min(150.0, v[_I["eb"]] - arms * 0.4 * soft))
        v[_I["st"]] = max(0.8, min(1.3, v[_I["st"]] - hip * 0.004 * soft))

        # --- feet
        if feet_mode == "walk":
            self._walk(f, x, dx, v)
        else:
            if self.walking:
                self.walking = False
                for foot in self.feet:                     # caught mid-step: finish it from here
                    if foot.mode == _Foot.SWING:
                        foot.start_swing(5.0)
            self._stand(feet_mode, target, v, x, face, f, info, turning)
        self._write_feet(v, x, face)
        self._drop_hip(v, x, face)

        feet = tuple(None if ft.mode == _Foot.FREE else (ft.x - x, ft.lift) for ft in self.feet)
        sk = solve(v, self.build, x, ground, face, 1.0, feet, f.grounded)
        tipped = abs(_wrap(v[_I["rot"]]))
        if f.grounded and tipped > 4:
            sk = self._rest_on_floor(sk, ground, _smooth(max(0.0, min(1.0, (tipped - 15) / 60))))
        for ft, pt in zip(self.feet, (sk.front_foot, sk.back_foot)):
            if ft.mode == _Foot.FREE:
                ft.x, ft.lift = pt[0], max(0.0, ground - pt[1] - self.build.line / 2)

        self._swoosh(sk, info, v, x, ground, face, feet, f.grounded)

        self.vel = [(_wrap(a - b) if i in ANGLES else a - b) for i, (a, b) in enumerate(zip(v, self.v))]
        self.v = v
        self.prev = SimpleNamespace(x=x, ground=ground, vx=f.velocity.x, vy=f.velocity.y, grounded=f.grounded,
                                    attack_frame=f.attack_frame, state=f.state, state_frame=f.state_frame,
                                    stocks=f.stocks, hitstun=f.hitstun_frames, damage=f.damage_percent)
        self.sk = sk
        return sk

    def _rest_on_floor(self, sk, ground, weight):
        """A body that is rolling or flipping on the ground touches it, and never sinks in."""
        half = sk.line / 2
        low = max(max(p[1] for p in sk.joints()[1:]) + half, sk.head[1] + sk.head_r)
        gap = ground - low
        return sk.transformed(dy=gap if gap < 0 else gap * weight)

    # ------------------------------------------------------------------ feet

    def _write_feet(self, v, x, face):
        """Planted and stepping feet belong to the floor; mirror them into the pose for later blends."""
        k = face if abs(face) > 0.35 else math.copysign(0.35, face)
        for foot, (ix, iy) in zip(self.feet, _FEET):
            if foot.mode != _Foot.FREE:
                v[ix], v[iy] = (foot.x - x) / k, foot.lift

    def _drop_hip(self, v, x, face):
        """Lower the hips just enough for every planted leg to reach the floor."""
        B = self.build
        reach = (B.thigh + B.shin) * (1 + (v[_I["st"]] - 1) * 0.6) * 0.992
        hipx = v[_I["hx"]] * face * math.cos(math.radians(v[_I["yaw"]]))
        top = B.leg - v[_I["hy"]]
        for foot in self.feet:
            if foot.mode == _Foot.DOWN:
                d = min(abs(foot.x - x - hipx), reach * 0.96)
                top = min(top, B.line / 2 + math.sqrt(reach * reach - d * d))
        v[_I["hy"]] = B.leg - top

    def _stand(self, mode, target, v, x, face, f, info, turning):
        attacking = info is not None
        swinging = any(ft.mode == _Foot.SWING for ft in self.feet)
        order = sorted((0, 1), key=lambda i: -abs(self.feet[i].x - (x + target[_FEET[i][0]] * face)))
        for i in order:
            foot, (ix, iy) = self.feet[i], _FEET[i]
            if mode in ("air", "slide") or target[iy] > 0.5:
                if foot.mode != _Foot.FREE:                # lifts off: start from where it stood
                    k = face if abs(face) > 0.35 else math.copysign(0.35, face)
                    self.off[ix] = max(-60.0, min(60.0, (foot.x - x) / k - target[ix]))
                    self.off[iy] = foot.lift - target[iy]
                    self.offv[ix] = self.offv[iy] = 0.0
                    v[ix], v[iy] = target[ix] + self.off[ix], target[iy] + self.off[iy]
                    foot.mode = _Foot.FREE
                if mode == "slide" and target[iy] <= 0.5:
                    v[iy] = max(0.0, v[iy])
                continue
            goal = x + target[ix] * face
            if foot.mode == _Foot.FREE:
                if foot.lift < 2.5:
                    foot.plant(foot.x)
                else:
                    foot.start_swing(3 if not attacking else 4)
                    swinging = True
            err = goal - foot.x
            if foot.mode == _Foot.DOWN:
                far = abs(err)
                limit = 7.0 if attacking else 5.0
                if f.state == S.HITSTUN or abs(f.velocity.x) > 0.5:
                    limit = 15.0
                if far > limit and not turning and (not swinging or attacking or far > 34):
                    if attacking:
                        left = info[2][0] - info[1]        # be there when the hit lands
                        dur = max(3.0, min(7.0, left)) if left > 0 else 7.0
                    else:
                        dur = 5.0 + min(4.0, far * 0.12)
                    foot.start_swing(dur)
                    swinging = True
            if foot.mode == _Foot.SWING:
                foot.t += 1
                u = min(1.0, foot.t / foot.dur)
                foot.x = foot.x0 + (goal - foot.x0) * _smooth(u)
                foot.lift = foot.lift0 * (1 - _smooth(u)) + min(9.0, 2.5 + abs(goal - foot.x0) * 0.16) * math.sin(math.pi * u)
                if u >= 1:
                    foot.plant(goal)

    def _gait_start(self, f, x):
        """Setting off, or doubling back: pick the point in the cycle that matches where the feet are."""
        s = self.style
        d = 1 if (f.velocity.x or (1 if f.facing_right else -1)) > 0 else -1
        if self.walking and self._dir == d:
            return
        # The foot in front keeps the weight, the other one leaves
        down = [i for i in (0, 1) if self.feet[i].mode == _Foot.DOWN] or [0, 1]
        lead = max(down, key=lambda i: (self.feet[i].x - x) * d)
        foot, other = self.feet[lead], self.feet[1 - lead]
        if foot.mode != _Foot.DOWN:
            foot.plant(foot.x)
        half = s.stride * s.duty / 2
        p = max(0.0, min(s.duty * 0.92, (half - (foot.x - x) * d) / s.stride))
        self.phase = (p - 0.5 * lead) % 1.0
        if other.mode == _Foot.FREE and other.lift < 1:
            other.plant(other.x)
        if other.mode != _Foot.DOWN:
            self._step(other, (p + 0.5) % 1.0)
        self.walking, self._dir = True, d
        self.key = None

    def _step(self, foot, p):
        """Lift a foot at gait phase p; it comes down in front of the body when its phase comes round."""
        foot.start_swing()                                 # dur and land are in cycles here, not frames
        if p < self.style.duty * 0.6:                      # should be down by now: a quick catch-up step
            foot.dur = 0.16
            foot.land = p + foot.dur
        else:
            foot.dur = max(0.1, 1.0 - p)
            foot.land = max(0.0, p + foot.dur - 1.0)

    def _walk(self, f, x, dx, v):
        s = self.style
        d = self._dir
        half = s.stride * s.duty / 2                       # a foot is down from half ahead to half behind
        step = abs(dx) / s.stride
        if any(ft.mode == _Foot.SWING for ft in self.feet):
            step = max(step, 1 / 64)                       # never freeze with a foot in the air
        self.phase = (self.phase + step) % 1.0
        for i, foot in enumerate(self.feet):
            p = (self.phase + 0.5 * i) % 1.0
            if foot.mode == _Foot.FREE:
                self._step(foot, p)
            if foot.mode == _Foot.DOWN:
                behind = (x - foot.x) * d
                if behind > half * 1.3 or (p >= s.duty and behind > 0 and self.feet[1 - i].mode == _Foot.DOWN):
                    self._step(foot, max(p, s.duty) if p > 0.3 else p)
            elif foot.mode == _Foot.SWING:
                foot.t += step
                u = min(1.0, foot.t / foot.dur)
                land = x + d * (half + ((1 - u) * foot.dur - foot.land) * s.stride)
                foot.x = foot.x0 + (land - foot.x0) * _smooth(u)
                if u >= 1:
                    foot.plant(foot.x)
                    continue
                arc = math.sin(math.pi * u) * (1 + 0.4 * math.cos(math.pi * u))
                foot.lift = max(0.0, foot.lift0 * (1 - u) ** 2 + s.lift * arc)
                # toes hang on the way up and lift to land
                v[_I["tf" if i == 0 else "tb"]] = 62 * (1 - u) ** 1.3 - 20 * u

    # ------------------------------------------------------------------ swooshes

    def _swoosh(self, sk, info, v, x, ground, face, feet, f_grounded):
        active = ()
        if info is not None:
            clip, t, (a0, a1, _), base = info
            if a0 - 1.6 <= t <= a1 + 1.5:
                active = clip.hit
        for limb in list(self.trails):
            tr = self.trails[limb]
            if limb not in active:
                for _ in range(3):
                    if tr:
                        tr.popleft()
                if not tr:
                    del self.trails[limb]
        if active:
            subs = []
            prev = self.prev
            # Fast swings get more in-between samples, so the ribbon follows the arc
            jump = max(min(abs(v[i] - self.v[i]), 200) for i in (_I["af"], _I["ab"], _I["rot"], _I["yaw"]))
            n = 3 if jump < 30 else 5 if jump < 70 else 8
            for k in [j / n for j in range(1, n)]:
                vv = [a + (_wrap(b - a) if i in ANGLES and abs(b - a) < 175 else b - a) * k
                      for i, (a, b) in enumerate(zip(self.v, v))]
                subs.append(solve(vv, self.build, prev.x + (x - prev.x) * k,
                                  prev.ground + (ground - prev.ground) * k, face, 1.0, feet, f_grounded))
            for limb in active:
                tr = self.trails.setdefault(limb, deque())
                tip, root = _LIMB[limb]
                for age in tr:
                    age[2] += 1
                while tr and tr[0][2] > 3:
                    tr.popleft()
                for s in subs + [sk]:
                    a, b = getattr(s, tip), getattr(s, root)
                    grow = 1 + self.build.line * 0.5 / max(8.0, math.hypot(a[0] - b[0], a[1] - b[1]))
                    outer = (b[0] + (a[0] - b[0]) * grow, b[1] + (a[1] - b[1]) * grow)
                    inner = (b[0] + (a[0] - b[0]) * 0.25, b[1] + (a[1] - b[1]) * 0.25)
                    if not tr or math.hypot(outer[0] - tr[-1][0][0], outer[1] - tr[-1][0][1]) > 2.2:
                        tr.append([outer, inner, 0])
        for tr in self.trails.values():
            pts = [(o, r) for o, r, _ in tr]
            if len(pts) < 4:
                continue
            length = sum(math.hypot(q[0][0] - p[0][0], q[0][1] - p[0][1]) for p, q in zip(pts, pts[1:]))
            if length < 26:
                continue
            n = len(pts) - 1
            ribbon = []
            for i, (o, r) in enumerate(pts):               # tapers to a point at the tail
                w = (i / n) ** 1.2
                ribbon.append((o, (o[0] + (r[0] - o[0]) * w, o[1] + (r[1] - o[1]) * w)))
            sk.swooshes.append(ribbon)


class StickAnimator:
    """All the actors in a match, held still through pauses and hit freezes."""

    def __init__(self):
        self.actors: Dict[int, Actor] = {}
        self._frame = None

    def reset(self):
        self.actors.clear()
        self._frame = None

    def skeletons(self, game_state) -> Dict[int, Skeleton]:
        freeze = game_state.hit_freeze_frames
        new_frame = game_state.frame != self._frame
        hold = game_state.paused or (freeze > 0 and not new_frame)
        self._frame = game_state.frame
        out = {}
        for f in game_state.fighters:
            char = f.stats.character_type or f.stats.name
            actor = self.actors.get(f.player_id)
            if actor is None or actor.char != char:
                actor = self.actors[f.player_id] = Actor(char)
                hold_this = False
            else:
                hold_this = hold and actor.sk is not None
            sk = actor.sk if hold_this else actor.update(f)
            if freeze > 0 and f.state == S.HITSTUN and not game_state.paused:
                sk = sk.transformed(dx=1.5 if freeze % 2 else -1.5)     # the one that got hit shudders
            out[f.player_id] = sk
        return out


# =============================================================================
# PUPPETS: figures outside a match (menus, results, title screen)
# =============================================================================

class _Puppet:
    """Looks enough like a Fighter to be animated."""

    def __init__(self, character_type: Optional[str]):
        from characters import get_character_attacks, get_character_by_name
        self.char = character_type
        ct = get_character_by_name(character_type) if character_type else None
        self.moveset = get_character_attacks(ct) if ct else {}
        zero = SimpleNamespace(x=0.0, y=-float(FOOT_OFFSET))
        self.position, self.velocity = zero, SimpleNamespace(x=0.0, y=0.0)
        self.facing_right = True
        self.grounded = True
        self.state, self.state_frame = S.IDLE, 0
        self.current_attack, self.attack_frame = None, 0
        self.dodge_type = None
        self.stocks, self.hitstun_frames, self.damage_percent = 1, 0, 0.0
        self.clip, self.clip_frame = None, 0


SHOWOFF = {
    "RUSH": (AttackType.NEUTRAL_SPECIAL, AttackType.UP_TILT, AttackType.DOWN_TILT, AttackType.FORWARD_TILT),
    "ZONE": (AttackType.FORWARD_TILT, AttackType.UP_TILT, AttackType.SIDE_SPECIAL, AttackType.DOWN_TILT),
    "GRAB": (AttackType.FORWARD_TILT, AttackType.DOWN_SPECIAL, AttackType.JAB, AttackType.UP_TILT),
    "FLEX": (AttackType.FORWARD_TILT, AttackType.UP_TILT, AttackType.DOWN_TILT, AttackType.SIDE_SPECIAL),
}


class Performer:
    """A character that performs on the spot: idle, attack, victory, defeat or guard."""

    def __init__(self, character_type: Optional[str]):
        self.puppet = _Puppet(character_type)
        self.actor = Actor(character_type)
        self.frame = None
        self.t = 0
        self.move = 0
        self.pose = None

    def skeleton(self, pose: str, frame: int, facing: int = 1) -> Skeleton:
        """Pose at the origin, feet on y = 0. Advances once per new frame number."""
        if self.frame == frame and self.actor.sk is not None and pose == self.pose:
            return self.actor.sk
        self.frame = frame
        p = self.puppet
        if pose != self.pose:
            self.pose, self.t = pose, 0
            p.clip = p.current_attack = None
            p.state = S.IDLE
        p.facing_right = facing > 0
        self.t += 1
        if pose in ("victory", "defeat"):
            p.clip = moves.VICTORY.get(p.char or "", moves.VICTORY["FLEX"]) if pose == "victory" else moves.DEFEAT
            p.clip_frame = self.t
        elif pose == "guard":
            p.state = S.SHIELDING
        elif pose == "attack":
            if p.current_attack is None:
                if self.t > (14 if self.move == 0 else 34):
                    todo = [a for a in SHOWOFF.get(p.char or "", SHOWOFF["FLEX"]) if a in p.moveset]
                    if todo:
                        p.current_attack = p.moveset[todo[self.move % len(todo)]]
                        p.attack_frame, p.state = 0, S.ATTACKING
                        self.move += 1
            else:
                p.attack_frame += 1
                if p.attack_frame >= p.current_attack.total_frames:
                    p.current_attack, p.state, self.t = None, S.IDLE, 0
        return self.actor.update(p, 0.0, 0.0)
