"""
Animation data: stances, gaits and one clip per move per character.

A clip is a list of keys. Each key only lists what changes; everything else
carries over from the key before it, and the clip returns to the stance on its
own. Key times follow the move's real frame data:

    0..1  startup      (1 = first frame the hitbox is out)
    1..2  active       (2 = last frame the hitbox is out)
    2..3  recovery

so if somebody retunes a move, its animation stays in step. K() keys use that
clock; F() keys use plain frame numbers, for multi-hit moves.

The letter after the time is how the body travels INTO that key:
    s smooth   o fast then settling   i slow then accelerating
    x snap (almost all of it at once)   b settles past and back   l constant
"""
import math
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from engine import AttackType, DodgeType

from .body import ANGLES, INDEX, REST


def _ease_back(t):
    u = t - 1
    return 1 + 2.4 * u * u * u + 1.4 * u * u


EASES: Dict[str, Callable[[float], float]] = {
    "l": lambda t: t,
    "s": lambda t: t * t * (3 - 2 * t),
    "o": lambda t: 1 - (1 - t) ** 3,
    "i": lambda t: t * t * t * 0.7 + t * 0.3,
    "x": lambda t: 1 - (1 - t) ** 5,
    "b": _ease_back,
}


def vec(base: Sequence[float] = REST, **over) -> Tuple[float, ...]:
    v = list(base)
    for k, val in over.items():
        v[INDEX[k]] = val
    return tuple(v)


def K(t, ease="s", **pose):
    return ("k", float(t), ease, pose)


def F(frame, ease="s", **pose):
    return ("f", float(frame), ease, pose)


@dataclass
class Clip:
    keys: List[tuple]
    hit: Tuple[str, ...] = ()       # limbs that leave a swoosh: fh/bh hands, ff/bf feet, hd head
    air: bool = False               # authored around the airborne pose
    blend: float = 1.6              # how quickly the previous motion melts away (half-life, frames)
    slide: bool = False             # feet travel with the body instead of planting
    hop: float = 0.0                # leaves the floor this far when done from standing
    length: float = 0.0             # for clips with no frame data (dodges, victory...)
    loop: bool = False
    _cache: dict = field(default_factory=dict, repr=False)

    def track(self, base, timing: Optional[Tuple[float, float, float]]):
        """Resolve keys against a base pose and frame data -> [(frame, ease, full pose)]."""
        ck = (base, timing)
        tr = self._cache.get(ck)
        if tr is None:
            a0, a1, total = timing or (1.0, 2.0, self.length or 3.0)
            cur = list(base)
            tr = [(0.0, "l", tuple(cur))]
            for kind, t, ease, pose in self.keys:
                if kind == "k" and timing:
                    f = (t * a0 if t <= 1 else a0 + (t - 1) * (a1 - a0) if t <= 2
                         else a1 + (t - 2) * (total - a1))
                else:
                    f = t
                for k, val in pose.items():
                    cur[INDEX[k]] = val
                if f <= 0:
                    tr[0] = (0.0, "l", tuple(cur))
                else:
                    tr.append((f, ease, tuple(cur)))
            end = max(total, tr[-1][0] + 1)
            if self.loop:
                tr.append((end, "s", tr[0][2]))
            else:
                last = list(base)
                for i in ANGLES:     # come to rest by the short way round
                    last[i] = base[i] + 360.0 * round((cur[i] - base[i]) / 360.0)
                tr.append((end, "s", tuple(last)))
            self._cache[ck] = tr
        return tr

    def sample(self, frame: float, base, timing=None) -> List[float]:
        tr = self.track(base, timing)
        if self.loop:
            frame = frame % tr[-1][0]
        if frame <= 0:
            return list(tr[0][2])
        for i in range(1, len(tr)):
            f1, ease, p1 = tr[i]
            if frame <= f1:
                f0, _, p0 = tr[i - 1]
                k = EASES[ease]((frame - f0) / (f1 - f0))
                return [a + (b - a) * k for a, b in zip(p0, p1)]
        return list(tr[-1][2])


# =============================================================================
# STANCES, IDLES, GAITS
# =============================================================================

@dataclass(frozen=True)
class Style:
    """How a character stands and gets around."""
    stance: Tuple[float, ...]
    air: Tuple[float, ...]
    # gait: distance covered per full cycle, share of it each foot is down
    stride: float
    duty: float
    lean: float
    lift: float           # how high the swinging foot comes up
    bob: float
    low: float            # how much lower than standing the hips ride
    swing: float          # arm swing, degrees either side
    arm: float            # arm centre angle
    elbow: float
    twist: float = 5.0    # spine counter-rotation
    idle: Callable[[float, List[float]], None] = lambda t, v: None


def _bump(v, **d):
    for k, x in d.items():
        v[INDEX[k]] += x


def _idle_rush(t, v):
    # On the toes, boxing rhythm
    a = t * 0.21
    b = math.sin(a)
    _bump(v, hy=-2.4 * abs(b) + 1.2, hx=1.4 * math.sin(a * 0.5), af=5 * math.sin(a + 0.6), ef=-6 * b,
          ab=6 * math.sin(a * 0.5 + 1), eb=7 * math.sin(a + 1.9), sp=1.5 * math.sin(a * 0.5), hd=-2 * b)


def _idle_zone(t, v):
    a = t * 0.055
    _bump(v, hy=0.9 * math.sin(a), sp=1.2 * math.sin(a * 0.5), sb=1.5 * math.sin(a + 0.5),
          ab=6 * math.sin(a), eb=9 * math.sin(a - 0.9), af=3 * math.sin(a * 0.5 + 1), ef=4 * math.sin(a),
          hd=2 * math.sin(a * 0.5 + 2))


def _idle_grab(t, v):
    # Big slow breaths that lift the shoulders
    a = t * 0.06
    b = math.sin(a)
    _bump(v, hy=1.7 * b, sb=-4 * b, sp=-1.5 * b, hd=3 * b, af=5 * math.sin(a - 0.6), ab=5 * math.sin(a - 0.8),
          ef=-6 * b, eb=-6 * math.sin(a - 0.3))


def _idle_flex(t, v):
    a = t * 0.09
    b = math.sin(a)
    _bump(v, hy=1.4 * b, hx=1.0 * math.sin(a * 0.5), sb=-1.5 * b, ab=4 * math.sin(a - 0.5),
          eb=6 * math.sin(a - 1.1), af=3 * math.sin(a + 0.4), ef=5 * math.sin(a - 0.7), hd=1.2 * b)


STYLES: Dict[str, Style] = {
    "RUSH": Style(
        stance=vec(hy=8, sp=13, sb=9, hd=-14, af=24, ef=112, ab=58, eb=72, fx=-15, bx=14, tf=10),
        air=vec(hy=0, sp=10, sb=4, hd=-6, af=-28, ef=50, ab=64, eb=62, fx=-10, fy=24, bx=15, by=35, tf=60, tb=40),
        stride=104, duty=0.52, lean=20, lift=25, bob=3.2, low=9, swing=52, arm=12, elbow=86, twist=7,
        idle=_idle_rush),
    "ZONE": Style(
        stance=vec(hy=-1, sp=-3, sb=5, hd=2, af=-14, ef=24, ab=40, eb=72, fx=-9, bx=9),
        air=vec(hy=0, sp=2, sb=2, hd=-2, af=-42, ef=22, ab=58, eb=34, fx=-8, fy=14, bx=11, by=27, tf=65, tb=45),
        stride=112, duty=0.56, lean=9, lift=15, bob=2.6, low=7, swing=30, arm=2, elbow=30, twist=4,
        idle=_idle_zone),
    "GRAB": Style(
        stance=vec(hy=9, sp=20, sb=16, hd=-24, af=16, ef=36, ab=34, eb=40, fx=-21, bx=20),
        air=vec(hy=4, sp=14, sb=10, hd=-14, af=-50, ef=40, ab=78, eb=40, fx=-15, fy=18, bx=19, by=28, tf=45, tb=25),
        stride=92, duty=0.58, lean=19, lift=16, bob=3.6, low=9, swing=34, arm=14, elbow=44, twist=6,
        idle=_idle_grab),
    "FLEX": Style(
        stance=vec(hy=5, sp=4, sb=4, hd=-5, af=8, ef=88, ab=66, eb=46, fx=-14, bx=16),
        air=vec(hy=0, sp=6, sb=2, hd=-4, af=-36, ef=46, ab=60, eb=48, fx=-10, fy=20, bx=13, by=33, tf=60, tb=35),
        stride=104, duty=0.54, lean=13, lift=20, bob=2.8, low=8, swing=42, arm=6, elbow=64, twist=5,
        idle=_idle_flex),
}
DEFAULT_STYLE = STYLES["FLEX"]


def style_for(character_type: Optional[str]) -> Style:
    return STYLES.get(character_type or "", DEFAULT_STYLE)


# =============================================================================
# MOVES
# =============================================================================

A = AttackType
M: Dict[str, Dict[AttackType, Clip]] = {}

# ---------------------------------------------------------------- RUSH: boxer

M["RUSH"] = {
    A.JAB: Clip([
        K(.45, "o", ab=34, eb=112, hx=-3, sp=9),
        K(1, "x", ab=88, eb=2, hx=11, sp=19, sb=10, af=14, ef=126, xb=1.14, hd=-20),
        K(2, "s", ab=87, eb=5, xb=1.0),
        K(2.35, "s", ab=62, eb=92, hx=2),
    ], hit=("bh",), blend=1.0),
    A.FORWARD_TILT: Clip([
        K(.5, "o", af=-46, ef=112, sp=2, sb=0, hx=-9, hy=12, ab=84, eb=18),
        K(1, "x", af=91, ef=1, sp=27, sb=13, hd=-28, hx=21, hy=17, bx=40, fx=-20, tf=38, ab=6, eb=112, xf=1.2),
        K(2, "l", af=89, hx=23, xf=1.05),
        K(2.35, "s", af=70, ef=58, hx=16, hy=14, xf=1),
    ], hit=("fh",), blend=1.2),
    A.UP_TILT: Clip([
        K(.5, "o", hy=22, sp=24, af=-18, ef=74, ab=70, eb=60, hd=-18),
        K(1, "x", hy=-1, hx=5, sp=-7, sb=-9, hd=-16, af=163, ef=10, ab=-20, eb=70, xf=1.16, tf=40, tb=20),
        K(2, "o", af=176, ef=4, xf=1.0, sp=-9),
        K(2.4, "s", af=128, ef=78, hy=6, sp=4, sb=4),
    ], hit=("fh",), blend=1.1),
    A.DOWN_TILT: Clip([
        K(.45, "o", hy=26, hx=-5, fx=0, fy=9, sp=16, af=-20, ef=60),
        K(1, "x", hy=29, hx=-7, fx=52, fy=2, tf=-50, sp=-12, sb=12, hd=4, af=-58, ef=16, ab=74, eb=48),
        K(2, "l", fx=51),
        K(2.5, "s", fx=0, fy=8, tf=0, hy=20, sp=10, af=10, ef=90),
    ], hit=("ff",), blend=1.1),
    A.NEUTRAL_AIR: Clip([
        K(.6, "o", rot=-22, fx=20, fy=26, bx=24, by=30, sp=26, sb=30, af=56, ef=86, ab=66, eb=80),
        K(1, "o", rot=30, fx=44, fy=38, tf=30, bx=-12, by=24, tb=60, sp=12, sb=16, af=-60, ef=30, ab=110, eb=20),
        K(2, "l", rot=338, fx=40, fy=34),
        K(2.3, "o", rot=366, fx=2, fy=24, bx=10, by=30, af=30, ef=70),
    ], hit=("ff", "bh"), air=True),
    A.FORWARD_AIR: Clip([
        K(.55, "o", fx=-20, fy=16, bx=4, by=20, sp=-6, sb=-6, af=66, ef=80, ab=80, eb=60, hx=-5),
        K(1, "x", fx=33, fy=34, tf=80, bx=-24, by=4, tb=70, sp=16, sb=-6, hx=10, hy=-3, af=-52, ef=50, ab=46,
          eb=112),
        K(2, "l", hx=12),
        K(2.45, "s", fx=6, fy=26, bx=2, by=14, hx=2, af=10, ef=70),
    ], hit=("fk",), air=True, blend=1.2),
    A.BACK_AIR: Clip([
        K(.55, "o", fx=14, fy=42, bx=12, by=26, sp=26, sb=22, af=50, ef=90, hx=3),
        K(1, "x", fx=-58, fy=54, tf=-150, bx=12, by=28, sp=46, sb=-8, hd=-44, af=64, ef=60, ab=92, eb=42, hx=8),
        K(2, "l", fx=-57),
        K(2.4, "s", fx=-6, fy=28, tf=40, sp=14, sb=6, hd=-8, hx=0),
    ], hit=("ff",), air=True, blend=1.3),
    A.UP_AIR: Clip([
        K(.5, "o", rot=18, fx=2, fy=34, bx=10, by=36, sp=20, sb=16, af=30, ef=40),
        K(1, "o", rot=-52, fx=43, fy=78, tf=-60, bx=8, by=34, sp=-10, sb=-14, af=-30, ef=8, ab=-60, eb=8),
        K(2, "l", rot=-168, fx=30, fy=88),
        K(2.5, "o", rot=-330, fx=6, fy=30, bx=12, by=34, sp=16, sb=12, af=20, ef=60),
    ], hit=("ff",), air=True),
    A.DOWN_AIR: Clip([
        K(.6, "o", fx=6, fy=52, bx=12, by=56, hy=-8, sp=22, sb=16, af=128, ef=30, ab=146, eb=20),
        K(1, "x", fx=2, fy=-7, bx=9, by=-5, tf=70, tb=60, hy=0, sp=4, sb=-4, hd=6, af=-154, ef=0, ab=164, eb=8,
          st=1.1),
        K(2, "l", st=1.06),
        K(2.5, "s", fy=14, by=22, af=60, ef=40, ab=70, st=1),
    ], hit=("ff", "bf"), air=True),
    A.NEUTRAL_SPECIAL: Clip([       # four punches: lead, cross, lead, haymaker
        F(4, "o", ab=24, eb=118, hx=-5, sp=8, af=-10, ef=116),
        F(8, "x", ab=90, eb=0, hx=9, sp=20, sb=10, xb=1.15, af=-20, ef=120, hy=12, bx=22),
        F(10, "s", xb=1.0, ab=88),
        F(14, "x", af=90, ef=0, xf=1.15, ab=0, eb=122, hx=13, sp=25, sb=13),
        F(16, "s", xf=1.0, af=86),
        F(20, "x", ab=92, eb=0, xb=1.15, af=-24, ef=120, hx=11, sp=20, sb=9),
        F(22, "s", xb=1.0),
        F(25, "o", af=-84, ef=78, ab=72, eb=30, hx=-9, sp=-4, sb=-4, hy=15, hd=-6),
        F(28, "x", af=98, ef=0, xf=1.28, ab=-24, eb=104, hx=25, sp=31, sb=15, hd=-34, hy=19, bx=44, fx=-18, tf=40),
        F(31, "l", xf=1.04, af=94),
        F(37, "s", af=54, ef=92, hx=12, sp=20, ab=40, eb=80, xf=1),
    ], hit=("fh", "bh"), blend=1.2),
    A.SIDE_SPECIAL: Clip([          # flying side kick
        K(.55, "o", hy=21, hx=-6, sp=24, sb=14, af=-44, ef=60, ab=40, eb=80, fx=-10, fy=5),
        K(1, "x", hy=-10, hx=6, sp=-24, sb=-8, hd=22, fx=68, fy=52, tf=-50, bx=14, by=40, tb=50, af=-66, ef=26,
          ab=74, eb=74),
        K(2, "l", hy=-7, fx=68, fy=50),
        K(2.25, "i", hy=17, sp=12, sb=8, hd=-8, fx=26, fy=0, tf=0, bx=-18, by=0, tb=30, af=-40, ef=30, ab=80, eb=30),
        K(2.6, "s", hy=14, hx=0),
    ], hit=("ff",), slide=True, blend=1.1),
    A.UP_SPECIAL: Clip([            # corkscrew uppercut
        K(.6, "o", hy=25, sp=26, sb=10, af=-24, ef=70, ab=64, eb=70),
        K(1, "x", hy=-4, sp=-5, sb=-8, hd=-10, af=170, ef=4, xf=1.18, ab=-26, eb=44, fx=-5, fy=4, tf=78, bx=14, by=36,
          tb=60),
        K(2, "l", yaw=420, xf=1.04, af=175),
        K(2.35, "o", yaw=700, af=162, bx=10, by=24, xf=1),
        K(2.7, "s", yaw=720, af=60, ef=40, ab=70, eb=40),
    ], hit=("fh",), air=True, blend=1.1, hop=34),
    A.DOWN_SPECIAL: Clip([          # slip, wait, blow them away
        F(5, "o", hy=17, hx=-9, sp=-6, sb=14, hd=-2, af=46, ef=96, ab=86, eb=40, fx=-20, bx=18),
        F(17, "s", hy=20, hx=-12, sp=-9, af=-58, ef=96, ab=92, eb=26),
        F(20, "x", hx=22, hy=17, sp=28, sb=14, hd=-32, af=93, ef=0, xf=1.26, ab=-20, eb=108, bx=42, tf=40),
        F(28, "l", xf=1.03, hx=24),
        F(38, "s", af=60, ef=80, hx=10, sp=18, xf=1),
    ], hit=("fh",), blend=1.2),
}

# ----------------------------------------------- ZONE: long lines, economical

M["ZONE"] = {
    A.JAB: Clip([
        K(.5, "o", ab=66, eb=96, hx=-3, sp=-6),
        K(1, "x", ab=92, eb=0, hx=8, sp=8, sb=4, af=-44, ef=16, xb=1.12),
        K(2, "s", ab=90, eb=2, xb=1.02),
        K(2.4, "s", ab=62, eb=66, hx=2, xb=1),
    ], hit=("bh",), blend=1.2),
    A.FORWARD_TILT: Clip([          # full-length side kick
        K(.55, "o", hy=6, hx=-4, fx=16, fy=52, tf=20, sp=6, sb=10, af=30, ef=90, ab=50, eb=90),
        K(1, "x", hy=5, hx=20, bx=15, fx=84, fy=58, tf=-70, sp=-46, sb=-8, hd=40, af=-26, ef=8, ab=52, eb=64),
        K(2, "l", fx=83),
        K(2.4, "s", hx=6, fx=22, fy=42, tf=10, sp=-10, sb=4, hd=8),
        K(2.75, "s", hx=2, fx=-4, fy=5),
    ], hit=("ff",), blend=1.4),
    A.UP_TILT: Clip([               # arm sweeps a half circle overhead
        K(.5, "o", af=-88, ef=20, sp=12, sb=8, hy=9, ab=20, eb=60),
        K(1, "o", af=-150, ef=-0, xf=1.12, sp=-4, sb=-8, hd=-14, hy=-1, ab=-10, eb=50),
        K(2, "s", af=-262, ef=0, xf=1.05, sp=8, sb=6, hd=-6),
        K(2.5, "s", af=-330, ef=20, xf=1, hy=3),
        K(3, "s", af=-374, ef=24),
    ], hit=("fh",), blend=1.4),
    A.DOWN_TILT: Clip([
        K(.5, "o", hy=28, hx=-6, fx=-2, fy=6, sp=20, sb=12, af=10, ef=40),
        K(1, "x", hy=33, hx=-10, fx=57, fy=1, tf=-60, sp=-8, sb=24, hd=0, af=-34, ef=0, ab=64, eb=30),
        K(2, "l", fx=57),
        K(2.5, "s", hy=22, fx=2, fy=7, tf=0, sp=8, af=0),
    ], hit=("ff",), blend=1.3),
    A.NEUTRAL_AIR: Clip([           # arms and legs out, spinning like a top
        K(.6, "o", fx=2, fy=30, bx=8, by=34, sp=10, sb=16, af=30, ef=110, ab=40, eb=110),
        K(1, "o", yaw=60, fx=-30, fy=18, bx=32, by=22, sp=0, sb=0, af=-92, ef=0, ab=92, eb=0, xf=1.1, xb=1.1),
        K(2, "l", yaw=690),
        K(2.5, "o", yaw=720, xf=1, xb=1, af=-46, ef=20, ab=60, eb=34, fx=-10, fy=12, bx=10, by=20),
    ], hit=("fh", "bh"), air=True),
    A.FORWARD_AIR: Clip([           # long downward chop
        K(.6, "o", af=178, ef=26, sp=-14, sb=-10, hd=-4, ab=70, eb=40, fx=-16, fy=16, bx=4, by=14),
        K(1, "o", af=118, ef=0, xf=1.16, sp=10, sb=6),
        K(2, "o", af=34, ef=4, xf=1.06, sp=28, sb=16, hd=-20, fx=-22, fy=22, bx=8, by=26, ab=-30, eb=40),
        K(2.5, "s", af=0, ef=24, xf=1, sp=12, sb=6),
    ], hit=("fh",), air=True, blend=1.4),
    A.BACK_AIR: Clip([              # spinning back fist
        K(.6, "o", af=70, ef=70, sp=12, sb=10, ab=60, eb=80, fx=4, fy=20),
        K(1, "x", af=-94, ef=0, xf=1.16, sp=-14, sb=-12, hd=-20, ab=40, eb=100, fx=-6, fy=10, bx=16, by=34),
        K(2, "s", af=-100, xf=1.03),
        K(2.5, "s", af=-50, ef=24, sp=0, sb=2, hd=-4, xf=1),
    ], hit=("fh",), air=True, blend=1.4),
    A.UP_AIR: Clip([                # double palm to the sky
        K(.55, "o", af=60, ef=112, ab=70, eb=110, sp=14, sb=14, hy=6, fx=0, fy=28, bx=10, by=34),
        K(1, "x", af=174, ef=2, ab=-172, eb=0, xf=1.14, xb=1.14, sp=-2, sb=-4, hd=-12, hy=-3, fx=-4, fy=4, bx=7, by=10,
          tf=75, tb=70, st=1.06),
        K(2, "l", xf=1.03, xb=1.03),
        K(2.5, "s", af=80, ef=40, ab=-90, eb=20, xf=1, xb=1, st=1),
        K(2.98, "s", ab=58, eb=34),
    ], hit=("fh", "bh"), air=True, blend=1.3),
    A.DOWN_AIR: Clip([              # heel drop
        K(.6, "o", fx=34, fy=98, tf=-60, bx=0, by=14, sp=-10, sb=-4, af=-60, ef=10, ab=70, eb=30, hy=-4),
        K(1, "i", fx=20, fy=18, tf=20, sp=20, sb=10, hd=-14, af=-110, ef=0, ab=40, bx=-14, by=28),
        K(2, "o", fx=10, fy=-2, tf=60),
        K(2.5, "s", fx=0, fy=10, sp=6, sb=2, af=-50, ef=20),
    ], hit=("ff",), air=True),
    A.NEUTRAL_SPECIAL: Clip([       # both palms; the shot leaves on frame 1
        F(3, "x", af=86, ef=4, ab=94, eb=2, xf=1.12, xb=1.12, hx=9, hy=11, sp=12, sb=6, hd=-10, fx=-20, bx=22),
        F(6, "o", af=80, ef=22, ab=88, eb=20, xf=1, xb=1, hx=-3, sp=-2, sb=2, hd=-2),
        F(12, "s", af=86, ef=6, ab=92, eb=4, hx=4, sp=7),
        F(24, "l", af=84, ef=8, ab=90, eb=8, hx=3),
    ], hit=("fh", "bh"), blend=1.0),
    A.SIDE_SPECIAL: Clip([          # one-arm beam with recoil
        F(3, "x", ab=91, eb=0, xb=1.16, hx=8, hy=9, sp=6, sb=4, af=-64, ef=14, fx=-22, bx=20, hd=-6),
        F(6, "o", hx=-7, sp=-14, sb=-4, ab=100, xb=1.0, hd=10, af=-80, ef=20),
        F(14, "s", hx=-3, sp=-8, ab=92, eb=2),
        F(26, "l", hx=-5, sp=-10, ab=94),
        F(36, "s", ab=80, eb=40, hx=0, sp=-4, hd=2),
    ], hit=("bh",), blend=1.0),
    A.UP_SPECIAL: Clip([            # fold into a line, gone, unfold
        F(6, "i", st=1.18, hy=-2, sp=0, sb=0, hd=0, af=176, ef=4, ab=-176, eb=0, fx=0, bx=2, yaw=180),
        F(10, "l", st=1.24, yaw=540),
        F(20, "o", st=1, yaw=720, af=-70, ef=20, ab=74, eb=20, fx=-14, fy=16, bx=12, by=28, sp=4),
    ], air=True, blend=1.0),
    A.DOWN_SPECIAL: Clip([          # kneel and set the trap
        F(10, "s", hy=12, sp=16, sb=10, af=150, ef=30, hd=-16, hx=2, ab=50, eb=60),
        F(24, "i", hy=33, hx=8, sp=44, sb=16, hd=-34, af=32, ef=6, xf=1.05, ab=-50, eb=30, fx=-24, bx=22, tf=50),
        F(27, "o", hy=35, xf=1),
        F(40, "l", hy=34),
    ], hit=("fh",), blend=1.6),
}

# ---------------------------------------------------- GRAB: weight behind it all

M["GRAB"] = {
    A.JAB: Clip([                   # open-hand slap from way back
        K(.55, "o", af=-78, ef=40, sp=8, sb=4, hx=-9, hd=-10, ab=60, eb=40),
        K(1, "o", af=84, ef=6, xf=1.1, sp=30, sb=16, hd=-34, hx=13, hy=13, ab=4, eb=60, bx=28),
        K(2, "o", af=116, ef=26, xf=1, sp=33),
        K(2.5, "s", af=60, ef=50, hx=6, sp=24),
    ], hit=("fh",), blend=1.6),
    A.FORWARD_TILT: Clip([          # two-handed swing
        K(.6, "o", af=-128, ef=20, ab=-112, eb=20, sp=-8, sb=-10, hd=2, hx=-15, hy=13, fx=-22),
        K(1, "o", af=74, ef=4, ab=84, eb=2, xf=1.14, xb=1.14, sp=36, sb=20, hd=-44, hx=20, hy=19, bx=40, tf=40),
        K(2, "o", af=48, ef=6, ab=58, xf=1.02, xb=1.02, sp=44, hy=22),
        K(2.5, "s", af=26, ef=30, ab=40, eb=34, xf=1, xb=1, hx=10, sp=30),
    ], hit=("fh", "bh"), blend=1.8),
    A.UP_TILT: Clip([               # headbutt
        K(.6, "o", hy=29, sp=42, sb=30, hd=-14, af=-40, ef=60, ab=-20, eb=60),
        K(1, "x", hy=-3, hx=6, sp=-6, sb=-10, hd=4, st=1.18, af=-64, ef=20, ab=-40, eb=20, tf=44, tb=40),
        K(2, "o", st=1.06, sp=-10),
        K(2.5, "s", st=1, hy=12, sp=16, sb=12, af=0, ef=40, ab=30),
    ], hit=("hd",), blend=1.6),
    A.DOWN_TILT: Clip([             # low scything arm
        K(.55, "o", hy=27, sp=36, sb=20, hd=-40, af=-80, ef=16, hx=-6, ab=50, eb=70),
        K(1, "o", hy=30, sp=58, sb=22, hd=-62, af=42, ef=0, xf=1.14, hx=9, bx=32, ab=-40, eb=50),
        K(2, "o", af=80, ef=4, xf=1),
        K(2.6, "s", hy=18, sp=32, sb=18, hd=-34, af=40, ef=40, hx=2),
    ], hit=("fh",), blend=1.8),
    A.NEUTRAL_AIR: Clip([           # belly flop
        K(.6, "o", rot=-14, fx=0, fy=34, bx=10, by=38, sp=20, sb=16, af=110, ef=40, ab=120, eb=40),
        K(1, "o", rot=72, fx=-18, fy=2, bx=14, by=6, sp=-8, sb=-14, hd=-30, af=150, ef=4, ab=96, eb=4, xf=1.08, xb=1.08),
        K(2, "s", rot=84),
        K(2.6, "s", rot=0, sp=14, sb=10, hd=-14, af=-40, ef=40, ab=76, eb=40, fy=16, by=24, xf=1, xb=1),
    ], hit=("fh", "bh"), air=True),
    A.FORWARD_AIR: Clip([           # hammer fists
        K(.65, "o", af=196, ef=26, ab=204, eb=22, sp=-24, sb=-18, hd=0, fx=-24, fy=22, bx=-8, by=16),
        K(1, "i", af=112, ef=0, ab=118, eb=0, xf=1.14, xb=1.14, sp=18, sb=12),
        K(2, "o", af=30, ef=6, ab=38, eb=4, sp=50, sb=22, hd=-44, fx=4, fy=30, bx=18, by=34, xf=1.02, xb=1.02),
        K(2.6, "s", af=-10, ef=40, sp=22, sb=12, hd=-18, xf=1, xb=1),
    ], hit=("fh", "bh"), air=True, blend=1.8),
    A.BACK_AIR: Clip([              # reverse elbow
        K(.6, "o", af=86, ef=40, sp=30, sb=16, hd=-30, ab=80, eb=40, hx=5),
        K(1, "x", af=-98, ef=118, sp=-20, sb=-14, hd=-26, ab=-30, eb=60, hx=-10, fx=8, fy=12, bx=24, by=30),
        K(2, "s", af=-102),
        K(2.5, "s", af=-50, ef=60, sp=8, sb=6, hd=-14, hx=0),
    ], hit=("fe",), air=True, blend=1.6),
    A.UP_AIR: Clip([                # overhead clap
        K(.6, "o", af=-108, ef=10, ab=108, eb=10, sp=10, sb=6, hy=6, fx=-6, fy=26, bx=16, by=30),
        K(1, "x", af=-186, ef=4, ab=176, eb=4, xf=1.12, xb=1.12, sp=-4, sb=-6, hd=-10, hy=-4, fy=8, by=14),
        K(2, "s", af=-182, ab=172, xf=1, xb=1),
        K(2.6, "s", af=-90, ef=40, ab=90, eb=40, sp=12, sb=8),
    ], hit=("fh", "bh"), air=True, blend=1.6),
    A.DOWN_AIR: Clip([              # sit-down stomp
        K(.65, "o", fx=26, fy=50, bx=34, by=54, sp=12, sb=16, af=128, ef=20, ab=140, eb=20, hy=-6),
        K(1, "i", fx=40, fy=42, bx=44, by=46, tf=-50, tb=-50, sp=-22, sb=10, hd=0, af=-168, ef=0, ab=172, eb=0, hy=12,
          st=1.08),
        K(2, "l", hy=14, st=1.04),
        K(2.6, "s", fx=0, fy=16, bx=18, by=22, tf=30, tb=20, sp=14, sb=8, hy=4, st=1, af=-60, ef=40, ab=80, eb=40),
    ], hit=("ff", "bf"), air=True),
    A.NEUTRAL_SPECIAL: Clip([       # shoulder charge
        K(.55, "o", hy=19, hx=-17, sp=12, sb=8, hd=-14, af=-50, ef=80, ab=20, eb=96, fx=-25, bx=14),
        K(1, "i", hy=22, hx=22, sp=54, sb=14, hd=-48, af=-26, ef=74, ab=40, eb=122, bx=38, fx=-28, tf=50),
        K(1.5, "l", hx=27, sp=56, hy=20),
        K(2, "l", hx=25, sp=52, hy=22),
        K(2.5, "s", hx=8, sp=30, sb=16, hd=-30, hy=14, af=10, ef=50),
    ], hit=("be",), blend=1.8),
    A.SIDE_SPECIAL: Clip([          # lunge, clamp, slam
        K(.5, "o", af=-60, ef=30, ab=-40, eb=30, sp=6, sb=2, hx=-11, hy=15),
        K(1, "x", af=78, ef=2, ab=100, eb=0, xf=1.18, xb=1.18, sp=36, sb=12, hd=-40, hx=19, hy=18, bx=38, tf=40),
        K(2, "o", af=60, ef=74, ab=82, eb=66, xf=1, xb=1, hx=12, sp=24),
        K(2.25, "o", af=150, ef=50, ab=164, eb=44, sp=-20, sb=-14, hd=-4, hx=-6, hy=6),
        K(2.5, "i", af=34, ef=4, ab=44, eb=2, sp=54, sb=22, hd=-52, hx=14, hy=26),
        K(2.7, "s", hy=24),
    ], hit=("fh", "bh"), blend=1.6),
    A.UP_SPECIAL: Clip([            # lariat
        K(.6, "o", hy=26, sp=24, sb=14, af=-40, ef=60, ab=60, eb=70),
        K(1, "o", yaw=50, hy=-4, sp=0, sb=0, hd=-4, af=-94, ef=0, ab=94, eb=0, xf=1.12, xb=1.12, fx=-6, fy=6, bx=12,
          by=22, tf=60, tb=50),
        K(2, "l", yaw=1010),
        K(2.5, "o", yaw=1080, af=-100, ab=100, xf=1, xb=1),
    ], hit=("fh", "bh"), air=True, blend=1.4, hop=22),
    A.DOWN_SPECIAL: Clip([          # hop up, both fists into the floor
        F(8, "s", hy=26, sp=30, sb=14, af=-30, ef=40, ab=-10, eb=40, hd=-24),
        F(17, "o", hy=-26, sp=-18, sb=-16, hd=-4, af=184, ef=24, ab=196, eb=20, fx=-18, fy=38, bx=6, by=42, tf=60, tb=50),
        F(25, "i", hy=31, hx=9, sp=62, sb=26, hd=-66, af=22, ef=2, ab=32, eb=0, xf=1.05, xb=1.05, fx=-24, fy=0, bx=24, by=0,
          tf=30, tb=0),
        F(28, "o", hy=34, xf=1, xb=1),
        F(40, "l", hy=33),
        F(50, "s", hy=20, sp=34, sb=18, hd=-36, hx=3),
    ], hit=("fh", "bh"), blend=1.8),
}

# --------------------------------------------------------- FLEX: martial artist

M["FLEX"] = {
    A.JAB: Clip([
        K(.5, "o", af=-32, ef=108, ab=80, eb=16, hx=-4),
        K(1, "x", af=90, ef=0, xf=1.1, ab=12, eb=104, hx=9, sp=12, sb=8, hd=-14, hy=9),
        K(2, "s", af=88, xf=1),
        K(2.4, "s", af=48, ef=80, ab=50, eb=66, hx=3),
    ], hit=("fh",), blend=1.2),
    A.FORWARD_TILT: Clip([          # roundhouse
        K(.55, "o", hy=7, hx=1, fx=8, fy=44, tf=40, sp=6, sb=4, af=40, ef=70, ab=60, eb=70),
        K(1, "x", hy=2, hx=10, fx=69, fy=58, tf=-30, sp=-30, sb=-6, hd=26, af=-48, ef=10, ab=66, eb=58, tb=24),
        K(2, "o", fx=64, fy=70, sp=-32),
        K(2.4, "s", fx=16, fy=42, tf=40, hx=4, sp=-6, sb=2, hd=2, af=10, ef=60),
        K(2.75, "s", fx=-6, fy=6),
    ], hit=("ff",), blend=1.4),
    A.UP_TILT: Clip([               # vertical kick
        K(.5, "o", hy=12, hx=-2, fx=8, fy=36, tf=40, sp=12, sb=8, af=30, ef=70),
        K(1, "x", hy=1, hx=2, fx=17, fy=107, tf=-80, sp=-36, sb=-4, hd=26, af=-40, ef=8, ab=30, eb=60, tb=30),
        K(2, "s", fx=8, fy=108),
        K(2.4, "s", fx=22, fy=44, tf=20, sp=-6, sb=2, hd=2),
        K(2.75, "s", fx=-4, fy=6),
    ], hit=("ff",), blend=1.3),
    A.DOWN_TILT: Clip([
        K(.5, "o", hy=28, hx=-3, fx=30, fy=6, yaw=-100, sp=26, sb=14, hd=-24, af=30, ef=20, ab=60, eb=40),
        K(1, "o", yaw=-24, hy=32, hx=-6, fx=54, fy=1.5, tf=-10, sp=10, sb=22, hd=-18, af=-24, ef=0, ab=66, eb=40),
        K(2, "l", yaw=70),
        K(2.5, "o", yaw=300, fx=40, fy=4),
        K(2.8, "s", yaw=360, hy=22, fx=-6, fy=6, sp=12, sb=8, hd=-10, af=10, ef=50),
    ], hit=("ff",), blend=1.3),
    A.NEUTRAL_AIR: Clip([           # split kick with a turn
        K(.6, "o", fx=4, fy=38, bx=10, by=42, sp=14, sb=16, af=40, ef=90, ab=50, eb=90),
        K(1, "o", yaw=30, fx=-44, fy=44, bx=46, by=48, tf=0, tb=0, sp=4, sb=0, af=-70, ef=10, ab=84, eb=10),
        K(2, "l", yaw=344),
        K(2.4, "o", yaw=360, fx=-10, fy=22, bx=12, by=28, af=-36, ef=46, ab=60, eb=48),
    ], hit=("ff", "bf"), air=True),
    A.FORWARD_AIR: Clip([           # flying side kick
        K(.55, "o", fx=14, fy=48, tf=20, bx=4, by=34, sp=4, sb=8, af=40, ef=80, ab=60, eb=80, hx=-4),
        K(1, "x", fx=69, fy=52, tf=-60, bx=4, by=36, tb=60, sp=-32, sb=-6, hd=28, af=-46, ef=10, ab=54, eb=76, hx=8),
        K(2, "l", fx=68),
        K(2.5, "s", fx=16, fy=34, tf=30, sp=-4, sb=2, hd=2, af=-20, ef=40, hx=0),
    ], hit=("ff",), air=True, blend=1.3),
    A.BACK_AIR: Clip([              # spin into a back kick
        K(.55, "o", yaw=0, fx=12, fy=42, bx=12, by=28, sp=20, sb=18, af=40, ef=90),
        K(1, "x", fx=-60, fy=60, tf=-170, bx=10, by=22, sp=48, sb=-6, hd=-46, af=50, ef=60, ab=96, eb=20, hx=7),
        K(2, "l", fx=-59),
        K(2.5, "s", fx=-8, fy=28, tf=40, sp=12, sb=4, hd=-6, hx=0),
    ], hit=("ff",), air=True, blend=1.4),
    A.UP_AIR: Clip([                # flip kick
        K(.5, "o", rot=14, fx=0, fy=30, bx=10, by=36, sp=18, sb=12, af=40, ef=40, ab=50, eb=40),
        K(1, "o", rot=-46, fx=44, fy=76, tf=-60, bx=2, by=26, sp=-8, sb=-12, af=-40, ef=6, ab=-70, eb=6),
        K(2, "l", rot=-158, fx=34, fy=86),
        K(2.5, "o", rot=-326, fx=4, fy=30, bx=10, by=34, sp=16, sb=12, af=20, ef=60, ab=40, eb=60),
    ], hit=("ff",), air=True),
    A.DOWN_AIR: Clip([              # axe kick
        K(.6, "o", fx=24, fy=104, tf=-70, bx=-6, by=16, sp=-16, sb=-2, hd=8, af=-50, ef=20, ab=60, eb=50, hy=-4),
        K(1, "i", fx=44, fy=30, tf=-10, sp=14, sb=8, hd=-10, af=-90, ef=10, ab=20, eb=40, bx=-16, by=26),
        K(2, "o", fx=14, fy=-1, tf=50, sp=22),
        K(2.5, "s", fx=0, fy=14, sp=8, sb=2, af=-40, ef=40),
    ], hit=("ff",), air=True, blend=1.5),
    A.NEUTRAL_SPECIAL: Clip([       # fireball push
        F(3, "x", af=84, ef=2, ab=92, eb=0, xf=1.14, xb=1.14, hx=15, hy=18, sp=20, sb=10, hd=-22, fx=-24, bx=30, tf=36),
        F(7, "s", xf=1, xb=1, af=82, ef=6, ab=90, eb=4, hx=13),
        F(25, "l", hx=12, hy=17),
        F(31, "s", af=40, ef=80, ab=70, eb=50, hx=5, hy=10, sp=10, sb=5),
    ], hit=("fh", "bh"), blend=1.0),
    A.SIDE_SPECIAL: Clip([          # hurricane kick, two passes
        F(4, "o", hy=22, hx=-2, sp=20, sb=10, af=30, ef=90, ab=40, eb=90),
        F(8, "x", hy=-22, hx=4, sp=-6, sb=-4, hd=6, fx=60, fy=76, tf=-20, bx=2, by=22, tb=70, af=-74, ef=20, ab=60, eb=70),
        F(12, "l", yaw=100),
        F(18, "l", yaw=350),
        F(22, "l", yaw=460),
        F(28, "l", yaw=690, hy=-18),
        F(33, "s", yaw=720, hy=16, fx=10, fy=0, bx=-14, by=0, tf=0, tb=0, sp=12, sb=8, hd=-8, af=-40, ef=30, ab=70, eb=40),
    ], hit=("ff",), slide=True, blend=1.2),
    A.UP_SPECIAL: Clip([            # flash kick
        K(.6, "o", hy=28, sp=30, sb=20, hd=-20, af=-30, ef=60, ab=20, eb=80, fx=-6, bx=8),
        K(1, "o", rot=-34, hy=-4, sp=-12, sb=-14, hd=-6, fx=52, fy=60, tf=-40, bx=14, by=30, tb=40, af=-40, ef=10, ab=-70,
          eb=10),
        K(2, "l", rot=-250, fx=36, fy=84),
        K(2.35, "o", rot=-352, fx=4, fy=30, bx=12, by=36, sp=14, sb=12, af=40, ef=70, ab=60, eb=60),
        K(2.7, "s", rot=-360, fx=-10, fy=14, bx=12, by=26, sp=6, sb=2),
    ], hit=("ff",), air=True, blend=1.2, hop=40),
    A.DOWN_SPECIAL: Clip([          # circular block
        K(1, "o", af=-60, ef=30, ab=130, eb=20, hy=13, sp=2, sb=2, fx=-20, bx=20, hx=0),
        K(1.5, "l", af=-170, ab=20),
        K(2, "o", af=-268, ef=6, ab=-70, eb=20, hx=7, sp=9, xf=1.05),
        K(2.4, "s", af=-280, ef=30, ab=-280, eb=30, xf=1, hx=3),
        K(3, "s", af=-352, ef=88, ab=-294, eb=46),
    ], hit=("fh", "bh"), blend=1.0),
}

# Smash inputs aren't bound to buttons yet; if they get wired up they borrow the
# matching tilt, stretched over the smash's own timing.
for _table in M.values():
    _table.setdefault(A.FORWARD_SMASH, _table[A.FORWARD_TILT])
    _table.setdefault(A.UP_SMASH, _table[A.UP_TILT])
    _table.setdefault(A.DOWN_SMASH, _table[A.DOWN_TILT])

AIR_ATTACKS = frozenset({A.NEUTRAL_AIR, A.FORWARD_AIR, A.BACK_AIR, A.UP_AIR, A.DOWN_AIR})


def clip_for(character_type: Optional[str], attack_type: AttackType) -> Clip:
    table = M.get(character_type or "", M["FLEX"])
    return table.get(attack_type) or table[A.JAB]


# =============================================================================
# SHARED ACTIONS
# =============================================================================

_BALL = dict(sp=52, sb=58, hd=16, af=34, ef=92, ab=44, eb=96, fx=27, fy=8, bx=31, by=11, tf=40, tb=40)

DODGES: Dict[DodgeType, Clip] = {
    DodgeType.ROLL_FORWARD: Clip([
        F(7, "s", hy=22, hx=6, rot=80, **_BALL),
        F(18, "l", rot=330, hx=0),
        F(23, "o", rot=360, hy=24, sp=24, sb=12, hd=-16, fx=-12, fy=0, bx=18, by=0, tf=20, tb=0, af=20, ef=60, ab=50, eb=50),
    ], length=30, slide=True, blend=2.0),
    DodgeType.ROLL_BACKWARD: Clip([
        F(7, "s", hy=22, hx=-6, rot=-80, **_BALL),
        F(18, "l", rot=-330, hx=0),
        F(23, "o", rot=-360, hy=24, sp=22, sb=12, hd=-16, fx=-18, fy=0, bx=14, by=0, tf=20, tb=0, af=30, ef=60, ab=60, eb=50),
    ], length=30, slide=True, blend=2.0),
    DodgeType.SPOT_DODGE: Clip([    # slips back out of the way, turning side-on
        F(5, "o", hx=-13, hy=16, sp=-28, sb=-10, hd=22, af=-10, ef=70, ab=20, eb=84, yaw=48),
        F(13, "s", hx=-11, yaw=30),
    ], length=20, blend=1.4),
    DodgeType.AIR_DODGE: Clip([
        F(5, "o", rot=20, yaw=120, sp=20, sb=30, af=30, ef=110, ab=40, eb=112, fx=4, fy=36, bx=10, by=40),
        F(17, "l", rot=-10, yaw=345),
        F(21, "o", rot=0, yaw=360, sp=8, sb=4, af=-40, ef=30, ab=70, eb=30, fx=-10, fy=16, bx=12, by=24),
    ], length=25, air=True, blend=1.6),
}

GUARD = dict(hy=17, hx=-3, sp=14, sb=16, hd=-10, af=52, ef=94, ab=70, eb=84)
CROUCH = dict(hy=29, sp=30, sb=16, hd=-26, af=30, ef=70, ab=52, eb=60)

# Extra jump: light characters flip, ZONE twirls, GRAB heaves
JUMP2: Dict[str, Clip] = {
    "RUSH": Clip([
        F(3, "o", rot=40, sp=36, sb=40, af=46, ef=90, ab=56, eb=92, fx=10, fy=34, bx=16, by=38),
        F(15, "l", rot=320),
        F(20, "o", rot=360, sp=8, sb=2, af=-30, ef=40, ab=70, eb=40, fx=-12, fy=8, bx=12, by=22),
    ], length=24, air=True, blend=1.4),
    "FLEX": Clip([
        F(3, "o", rot=30, sp=28, sb=34, af=40, ef=90, ab=60, eb=80, fx=8, fy=32, bx=18, by=36),
        F(17, "l", rot=326),
        F(22, "o", rot=360, sp=6, sb=0, af=-50, ef=20, ab=80, eb=20, fx=-12, fy=6, bx=10, by=20),
    ], length=26, air=True, blend=1.4),
    "ZONE": Clip([
        F(3, "o", yaw=40, af=160, ef=10, ab=-164, eb=6, sp=0, sb=-4, fx=-3, fy=2, bx=5, by=14, st=1.06),
        F(16, "l", yaw=330, st=1),
        F(22, "o", yaw=360, af=-60, ef=16, ab=70, eb=16, fx=-12, fy=10, bx=10, by=22),
    ], length=26, air=True, blend=1.6),
    "GRAB": Clip([
        F(3, "o", hy=10, sp=26, sb=16, af=-110, ef=20, ab=-90, eb=20, fx=-4, fy=36, bx=22, by=40),
        F(9, "x", hy=-3, sp=-2, sb=-6, af=150, ef=10, ab=164, eb=8, fx=-10, fy=2, bx=8, by=12, st=1.05),
        F(16, "s", st=1),
    ], length=26, air=True, blend=1.4),
}

# Standing over the loser, and being the loser. Loops, for menus and results.
VICTORY: Dict[str, Clip] = {
    "RUSH": Clip([                  # hopping, fist pumping
        F(0, "l", hy=17, sp=16, sb=8, af=60, ef=110, ab=40, eb=90, fx=-13, bx=13),
        F(9, "o", hy=-17, sp=-6, sb=-8, hd=-12, af=172, ef=6, ab=10, eb=100, fx=-9, fy=16, bx=12, by=26, tf=60, tb=50),
        F(18, "i", hy=6, fy=0, by=0, tf=0, tb=0, fx=-13, bx=13, af=150, ef=40),
        F(24, "o", hy=17, sp=14, af=100, ef=90),
    ], length=34, loop=True),
    "ZONE": Clip([                  # slow bow, then arms folded
        F(0, "l", sp=-4, sb=2, hd=-6, af=38, ef=112, ab=52, eb=100),
        F(40, "s", sp=-6, sb=0, hd=-10, hy=1),
    ], length=80, loop=True),
    "GRAB": Clip([                  # both arms up, roaring
        F(0, "l", hy=13, sp=2, sb=-4, hd=-20, af=132, ef=54, ab=148, eb=50),
        F(10, "s", hy=9, sp=-8, sb=-10, hd=-26, af=140, ef=46, ab=156, eb=42),
        F(20, "s", hy=14, af=128, ef=60, ab=144, eb=56, hd=-18),
    ], length=30, loop=True),
    "FLEX": Clip([                  # flexes, of course
        F(0, "l", hy=4, sp=-2, sb=-2, hd=-4, af=-92, ef=0, ab=92, eb=88, fx=-15, bx=15),
        F(12, "o", hy=7, af=-86, ef=-0, ab=88, eb=112, sb=-6),
        F(34, "s", hy=5, ab=92, eb=96),
    ], length=60, loop=True),
}
DEFEAT = Clip([
    F(0, "l", hy=31, hx=-4, sp=34, sb=36, hd=26, af=14, ef=24, ab=30, eb=26, fx=-25, bx=20, tf=60),
    F(45, "s", hy=32, sb=40, hd=30),
], length=90, loop=True)


# =============================================================================
# IN THE AIR, GETTING HIT, WALKING: poses computed from what the body is doing
# =============================================================================

def air_pose(style: Style, vy: float, vx: float) -> List[float]:
    """Stretched on the way up, tucked at the top, arms floating on the way down."""
    base = style.air
    up = vec(base, sp=base[INDEX["sp"]] * 0.4, hy=0, fx=-13, fy=0, tf=78, bx=11, by=base[INDEX["by"]] - 6,
             tb=50, ab=base[INDEX["ab"]] + 62, eb=24)
    down = vec(base, fx=-9, fy=5, tf=58, bx=11, by=17, tb=30, af=-104, ef=34, ab=122, eb=26,
               sp=base[INDEX["sp"]] + 3, hd=base[INDEX["hd"]] - 6)
    if vy < 0:
        k, a, b = min(1.0, -vy / 9.0), base, up
    else:
        k, a, b = min(1.0, vy / 9.0), base, down
    k = k * k * (3 - 2 * k)
    v = [p + (q - p) * k for p, q in zip(a, b)]
    v[INDEX["rot"]] += max(-14.0, min(14.0, vx * 2.0))
    return v


def hit_pose(style: Style, push: float, power: float, t: float, grounded: bool) -> List[float]:
    """
    Reeling. push is the knockback direction in facing space (-1 = driven
    backward). Limbs trail behind the motion; hard hits tumble.
    """
    k = min(1.0, 0.45 + power / 12.0)
    wob = math.sin(t * 0.55) * 14 * math.exp(-t / 16)
    if push <= 0:
        v = vec(style.stance, sp=-30 * k, sb=-24 * k, hd=-26 * k, af=74 * k + wob, ef=34, ab=98 * k - wob, eb=26,
                hy=9 if grounded else 2, hx=-9 * k)
        legs = dict(fx=22, fy=20 + wob * .5, bx=32, by=30 - wob * .5, tf=-10, tb=-20)
    else:
        v = vec(style.stance, sp=30 * k, sb=26 * k, hd=24 * k, af=-84 * k + wob, ef=26, ab=-52 * k - wob, eb=30,
                hy=9 if grounded else 2, hx=9 * k)
        legs = dict(fx=-30, fy=28 + wob * .5, bx=-14, by=16 - wob * .5, tf=70, tb=60)
    if not grounded:
        v = vec(v, **legs)
    return list(v)


def gait_pose(style: Style, p: float) -> List[float]:
    """Upper body for walking; p is the near leg's phase (0 = its foot lands in front)."""
    s = style
    a = 2 * math.pi * p
    c = math.cos(a)
    late = math.cos(a - 0.55)          # forearms and head lag the swing
    v = list(s.stance)
    for k, x in dict(
            hx=2, hy=s.low - s.bob * math.cos(2 * (a - math.pi * s.duty)), rot=0, yaw=0,
            sp=s.lean + 1.5 * math.cos(2 * a), sb=2 + s.twist * 0.35 * math.cos(2 * a - 0.8), hd=-s.lean * 0.6 + 2 * late,
            af=s.arm - s.swing * c, ef=s.elbow * (1 - 0.32 * late),
            ab=s.arm + s.swing * c, eb=s.elbow * (1 + 0.32 * late), st=1, xf=1, xb=1).items():
        v[INDEX[k]] = x
    return v


def dizzy_pose(style: Style, t: float) -> List[float]:
    a = t * 0.09
    return list(vec(style.stance, hy=13 + 2 * math.sin(2 * a), hx=7 * math.sin(a), sp=16 + 12 * math.sin(a), sb=16,
                    hd=18 * math.sin(a + 1.3), af=4 + 14 * math.sin(a - 0.7), ef=12, ab=8 + 14 * math.sin(a - 1.0), eb=14))
