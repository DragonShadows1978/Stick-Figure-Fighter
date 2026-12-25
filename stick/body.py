"""
The stick figure itself: proportions, joint solving and limb curves.

A figure is a handful of fixed-length bones posed by angles. Limbs never change
length by accident; they swing. Every limb is then drawn as one smooth curve
through its middle joint, at one line weight, which is what makes it read as a
stick figure rather than a jointed doll.

Local space: x points the way the fighter faces, y points down, the ground is
y = 0 and the standing hip is at y = -(leg length). Limb angles are degrees with
0 = hanging straight down, +90 = straight forward, 180 = straight up. Spine
angles are degrees of forward lean from vertical.
"""
import math
from dataclasses import dataclass, field, replace
from typing import Dict, List, Optional, Sequence, Tuple

Pt = Tuple[float, float]


@dataclass(frozen=True)
class Build:
    """Body proportions in pixels at scale 1."""
    name: str = "default"
    line: float = 8.6           # limb thickness, the same everywhere
    head: float = 16.0          # head radius (outer edge)
    hollow: bool = False        # ring head instead of a solid one
    torso: float = 35.0
    upper_arm: float = 21.0
    forearm: float = 21.0
    thigh: float = 28.0
    shin: float = 28.0
    foot: float = 6.5

    @property
    def leg(self) -> float:
        return self.thigh + self.shin

    @property
    def height(self) -> float:
        return self.leg + self.torso + self.head * 2


BUILDS: Dict[str, Build] = {
    # Light and compact, a little shorter than everyone else
    "RUSH": Build("RUSH", line=8.2, head=16.0, torso=33, upper_arm=20, forearm=20.5, thigh=27, shin=27),
    # Long and slender, ring head
    "ZONE": Build("ZONE", line=7.4, head=17.0, hollow=True, torso=37, upper_arm=23, forearm=23,
                  thigh=29.5, shin=30),
    # Big: thick line, long arms, short legs
    "GRAB": Build("GRAB", line=11.2, head=17.5, torso=40, upper_arm=25, forearm=25, thigh=26.5,
                  shin=26.5, foot=8.0),
    # The even one, ring head
    "FLEX": Build("FLEX", line=8.8, head=17.5, hollow=True),
}
DEFAULT_BUILD = Build()


def build_for(character_type: Optional[str]) -> Build:
    return BUILDS.get(character_type or "", DEFAULT_BUILD)


# =============================================================================
# POSE
# =============================================================================

# Everything needed to draw one body in local space. Legs are posed by where the
# feet are (the knees are solved), arms by angles (so hands travel in arcs).
FIELDS = (
    "hx", "hy",      # hip offset from its standing point (+x forward, +y lower)
    "rot",           # whole-body rotation about its middle (+ = forward roll)
    "yaw",           # spin about the vertical axis (180 = facing the other way)
    "sp", "sb",      # spine lean, and extra lean of the upper half (curls the spine)
    "hd",            # head tilt relative to the upper spine
    "af", "ef",      # front arm: shoulder angle, elbow flex
    "ab", "eb",      # back arm
    "fx", "fy",      # front foot (ankle): x from the body, height above the ground
    "bx", "by",      # back foot
    "tf", "tb",      # foot pitch (0 = flat, + = toes down)
    "st",            # spine/leg stretch (squash and stretch)
    "xf", "xb",      # front/back arm length scale (smears only)
)
INDEX = {name: i for i, name in enumerate(FIELDS)}
N = len(FIELDS)
ANGLES = frozenset(INDEX[k] for k in ("rot", "yaw", "sp", "sb", "hd", "af", "ef", "ab", "eb", "tf", "tb"))

REST: Tuple[float, ...] = tuple({
    "hx": 0, "hy": 3, "rot": 0, "yaw": 0, "sp": 3, "sb": 2, "hd": -4, "af": 12, "ef": 18, "ab": -10, "eb": 14,
    "fx": 9, "fy": 0, "bx": -9, "by": 0, "tf": 0, "tb": 0, "st": 1, "xf": 1, "xb": 1,
}[k] for k in FIELDS)

Vec = Sequence[float]


def lerp(a: Vec, b: Vec, t: float) -> List[float]:
    return [x + (y - x) * t for x, y in zip(a, b)]


def limb_dir(deg: float) -> Pt:
    r = math.radians(deg)
    return math.sin(r), math.cos(r)


def two_bone(root: Pt, end: Pt, l1: float, l2: float, bend: float) -> Tuple[Pt, Pt]:
    """
    Middle joint and reached end for a two-bone limb. bend = +1 puts the middle
    joint on the +x side (a knee), -1 on the other; values between foreshorten it,
    which is what a leg does while the body turns around.
    """
    dx, dy = end[0] - root[0], end[1] - root[1]
    d = math.hypot(dx, dy)
    full = l1 + l2
    if d < 1e-6:
        return (root[0] + l1 * 0.7 * bend, root[1] + l1 * 0.7), (root[0], root[1] + 0.01)
    ux, uy = dx / d, dy / d
    if d > full:                       # out of reach: straight, up to a little smear stretch
        k = min(d, full * 1.12)
        end = (root[0] + ux * k, root[1] + uy * k)
        return (root[0] + ux * k * l1 / full, root[1] + uy * k * l1 / full), end
    d = max(d, abs(l1 - l2) + 1e-3)
    along = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    side = math.sqrt(max(0.0, l1 * l1 - along * along)) * bend
    # (uy, -ux) is the +x side of a leg that points down
    return (root[0] + ux * along + uy * side, root[1] + uy * along - ux * side), end


def bend_curve(a: Pt, b: Pt, c: Pt, softness: float = 0.62, steps: int = 6) -> List[Pt]:
    """a -> c through joint b, with the corner rounded into a curve."""
    la, lc = math.hypot(b[0] - a[0], b[1] - a[1]), math.hypot(c[0] - b[0], c[1] - b[1])
    if la < 1e-3 or lc < 1e-3:
        return [a, c]
    r = min(la, lc) * softness
    p0 = (b[0] + (a[0] - b[0]) * r / la, b[1] + (a[1] - b[1]) * r / la)
    p2 = (b[0] + (c[0] - b[0]) * r / lc, b[1] + (c[1] - b[1]) * r / lc)
    # Push the control past the joint so the curve still passes close to it
    ctl = (b[0] + (b[0] - (p0[0] + p2[0]) / 2) * 0.35, b[1] + (b[1] - (p0[1] + p2[1]) / 2) * 0.35)
    pts = [a]
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        pts.append((u * u * p0[0] + 2 * u * t * ctl[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * ctl[1] + t * t * p2[1]))
    pts.append(c)
    return pts


# =============================================================================
# SKELETON
# =============================================================================

@dataclass
class Skeleton:
    """A posed figure in screen space. "front" is the side nearer the viewer."""
    head: Pt
    head_r: float
    neck: Pt
    hip: Pt
    back_elbow: Pt
    back_hand: Pt
    front_elbow: Pt
    front_hand: Pt
    back_knee: Pt
    back_foot: Pt
    front_knee: Pt
    front_foot: Pt
    facing: int = 1
    line: float = 8.6
    hollow: bool = False
    depth: float = 1.0          # 0 = edge-on to the viewer; scales how much the far limbs are shaded
    curves: Dict[str, List[Pt]] = field(default_factory=dict)
    # Motion ribbons behind fast hands/feet: each is a list of (outer, inner) edge points, oldest first
    swooshes: List[List[Tuple[Pt, Pt]]] = field(default_factory=list)

    ORDER = ("back_arm", "back_leg", "spine", "front_leg", "front_arm")

    def chains(self) -> List[Tuple[str, List[Pt]]]:
        """(name, smooth polyline) for each limb, farthest first."""
        return [(k, self.curves[k]) for k in self.ORDER]

    def joints(self) -> List[Pt]:
        return [self.head, self.neck, self.hip, self.back_elbow, self.back_hand, self.front_elbow,
                self.front_hand, self.back_knee, self.back_foot, self.front_knee, self.front_foot]

    @property
    def center(self) -> Pt:
        return ((self.neck[0] + self.hip[0]) / 2, (self.neck[1] + self.hip[1]) / 2)

    def transformed(self, dx: float = 0.0, dy: float = 0.0, angle: float = 0.0,
                    pivot: Optional[Pt] = None, scale: float = 1.0) -> "Skeleton":
        px, py = pivot or self.hip
        c, s = math.cos(angle), math.sin(angle)

        def f(p):
            x, y = (p[0] - px) * scale, (p[1] - py) * scale
            return (px + x * c - y * s + dx, py + x * s + y * c + dy)

        pts = {k: f(getattr(self, k)) for k in (
            "head", "neck", "hip", "back_elbow", "back_hand", "front_elbow", "front_hand",
            "back_knee", "back_foot", "front_knee", "front_foot")}
        return replace(self, head_r=self.head_r * scale, line=self.line * scale,
                       curves={k: [f(p) for p in v] for k, v in self.curves.items()},
                       swooshes=[[(f(a), f(b)) for a, b in r] for r in self.swooshes], **pts)


def solve(v: Vec, build: Build, x: float, ground: float, face: float = 1.0, scale: float = 1.0,
          feet: Sequence[Optional[Pt]] = (None, None), floor: bool = False) -> Skeleton:
    """
    Pose vector -> screen-space Skeleton standing at (x, ground).

    face is which way the body points: 1 = right, -1 = left, and everything
    between is the body part-way through turning, seen edge-on at 0. feet can
    give the near and far ankle directly as (screen x offset from x, height above
    ground), for feet that belong to the floor rather than to the pose. With
    floor, hands and knees rest on the ground instead of passing through it.
    """
    (hx, hy, rot, yaw, sp, sb, hd, af, ef, ab, eb, fx, fy, bx, by, tf, tb, st, xf, xb) = v
    B = build
    orbit = 0.0
    if yaw:
        # Seen slightly from above, so a spinning limb sweeps an ellipse
        orbit = 0.2 * math.sin(math.radians(yaw)) * abs(face) * scale
        face *= math.cos(math.radians(yaw))
    hip = (hx, -B.leg + hy)

    # Spine: lower half leans sp, upper half sp + sb, drawn as one curve
    half = B.torso * st / 2
    ux, uy = limb_dir(180 - sp)
    mid = (hip[0] + ux * half, hip[1] + uy * half)
    top = sp + sb
    vx, vy = limb_dir(180 - top)
    neck = (mid[0] + vx * half, mid[1] + vy * half)
    wx, wy = limb_dir(180 - (top + hd))
    reach = B.head * 0.95
    head = (neck[0] + wx * reach, neck[1] + wy * reach)
    # Arms hang from just under the head
    sh = (neck[0] - vx * B.line * 0.5, neck[1] - vy * B.line * 0.5)

    def arm(a, e, k):
        dx, dy = limb_dir(a)
        el = (sh[0] + dx * B.upper_arm * k, sh[1] + dy * B.upper_arm * k)
        dx, dy = limb_dir(a + e)
        return el, (el[0] + dx * B.forearm * k, el[1] + dy * B.forearm * k)

    f_el, f_ha = arm(af, ef, xf)
    b_el, b_ha = arm(ab, eb, xb)

    # Whole-body rotation about the middle of the figure, then foreshorten and place
    c, s = (math.cos(math.radians(rot)), math.sin(math.radians(rot))) if rot else (1.0, 0.0)
    cx, cy = (hip[0] + neck[0]) / 2, (hip[1] + neck[1]) / 2
    kx = face * scale

    def P(p):
        dx, dy = p[0] - cx, p[1] - cy
        lx = cx + dx * c - dy * s
        return x + lx * kx, ground + (cy + dx * s + dy * c) * scale + (lx - hx) * orbit

    # Legs are solved on screen so planted feet stay exactly where they are; the
    # knee's side shrinks through zero as the body turns edge-on.
    half_line = B.line / 2
    leg_k = (1 + (st - 1) * 0.6) * scale
    hip_s = P(hip)

    def leg(i, px, lift, pitch):
        world = feet[i]
        if world is not None:
            fxs, lift = world
            ankle = (x + fxs, ground - (lift + half_line) * scale)
            tilt = 0.0
        else:
            ankle = P((px, -half_line - lift))
            if floor:
                ankle = (ankle[0], min(ankle[1], ground - half_line * scale))
            tilt = rot
        l1, l2 = B.thigh * leg_k, B.shin * leg_k
        want = ankle
        knee, ankle = two_bone(hip_s, ankle, l1, l2, face)
        near = math.hypot(want[0] - hip_s[0], want[1] - hip_s[1]) / (l1 + l2)
        if near < 0.5:
            # Tucked right up to the hip, the knee's direction would whip around as
            # the foot goes by. It points forward and down instead, and the foot gives a little.
            w = near / 0.5
            w = w * w * (3 - 2 * w)
            t = math.radians(tilt + 40)
            gx = (knee[0] - hip_s[0]) * w + math.cos(t) * l1 * face * (1 - w)
            gy = (knee[1] - hip_s[1]) * w + math.sin(t) * l1 * (1 - w)
            g = math.hypot(gx, gy)
            if g > 1e-3:
                r = l1 * min(1.0, 0.15 + abs(face))
                knee = (hip_s[0] + gx / g * r, hip_s[1] + gy / g * r)
                dx, dy = want[0] - knee[0], want[1] - knee[1]
                g = math.hypot(dx, dy) or 1.0
                k = min(1.0, l2 / g)
                ankle = (knee[0] + dx * k, knee[1] + dy * k)
        if floor and knee[1] > ground - half_line * scale:
            knee = (knee[0], ground - half_line * scale)
        r = math.radians(pitch + tilt)
        toe = (ankle[0] + math.cos(r) * B.foot * kx, ankle[1] + math.sin(r) * B.foot * scale)
        if world is not None or floor:
            toe = (toe[0], min(toe[1], ground - half_line * scale))
        return knee, ankle, toe

    f_kn, f_an, f_to = leg(0, fx, fy, tf)
    b_kn, b_an, b_to = leg(1, bx, by, tb)

    sh_s, neck_s, mid_s = P(sh), P(neck), P(mid)
    f_el, f_ha, b_el, b_ha = P(f_el), P(f_ha), P(b_el), P(b_ha)
    if floor:
        limit = ground - half_line * scale
        if f_ha[1] > limit:
            f_el, f_ha = two_bone(sh_s, (f_ha[0], limit), B.upper_arm * xf * scale, B.forearm * xf * scale, -face)
        if b_ha[1] > limit:
            b_el, b_ha = two_bone(sh_s, (b_ha[0], limit), B.upper_arm * xb * scale, B.forearm * xb * scale, -face)
    curves = {
        "back_arm": bend_curve(sh_s, b_el, b_ha),
        "back_leg": bend_curve(hip_s, b_kn, b_an, 0.5) + [b_to],
        "spine": bend_curve(neck_s, mid_s, hip_s, 0.9),
        "front_leg": bend_curve(hip_s, f_kn, f_an, 0.5) + [f_to],
        "front_arm": bend_curve(sh_s, f_el, f_ha),
    }
    return Skeleton(P(head), B.head * scale, neck_s, hip_s, b_el, b_ha, f_el, f_ha, b_kn, b_an, f_kn, f_an,
                    1 if face >= 0 else -1, B.line * scale, B.hollow, min(1.0, abs(face) * 1.4), curves)
