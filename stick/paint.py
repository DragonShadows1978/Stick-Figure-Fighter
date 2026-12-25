"""
Turning a Skeleton into fillable shapes, shared by every theme.

A figure is painted in three layers so it stays readable when limbs cross:
far arm and leg, then body (spine, near leg, head), then the near arm. Each
layer can be drawn a little fatter first for an outline.
"""
import math
from typing import List, Sequence, Tuple

import numpy as np

from gfx.context import Shape, _unit

from .body import Skeleton

FAR = ("back_arm", "back_leg")
BODY = ("spine", "front_leg")
ARM = ("front_arm",)
RING = 0.74         # ring-head line weight relative to the limbs


def stroke(shape: Shape, pts: Sequence[Tuple[float, float]], width: float) -> Shape:
    """
    One round-ended stroke of even width along a smooth polyline: a mitred
    strip, with round joins only at the ends and wherever it bends sharply.
    """
    p = np.asarray(pts, np.float64)
    d = p[1:] - p[:-1]
    n = np.hypot(d[:, 0], d[:, 1])
    keep = n > 0.05
    p = np.concatenate([p[:1], p[1:][keep]])
    d = d[keep] / n[keep][:, None]
    h = width / 2
    dots = p[[0, -1]]
    if len(d):
        nrm = np.stack([-d[:, 1], d[:, 0]], axis=1)
        a, b = nrm[:-1], nrm[1:]
        turn = np.sum(a * b, axis=1)
        smooth_join = turn > 0.9
        m = a + b
        m /= np.maximum(np.hypot(m[:, 0], m[:, 1]), 1e-6)[:, None]
        m /= np.maximum(np.sum(m * a, axis=1), 0.5)[:, None]
        start, end = nrm.copy(), nrm.copy()
        start[1:][smooth_join] = m[smooth_join]
        end[:-1][smooth_join] = m[smooth_join]
        start, end = start * h, end * h
        q, r = p[:-1], p[1:]
        p1, p2, p3, p4 = q + start, r + end, r - end, q - start
        shape.chunks.append(np.concatenate([p1, p2, p3], axis=1))
        shape.chunks.append(np.concatenate([p1, p3, p4], axis=1))
        dots = np.concatenate([dots, p[1:-1][~smooth_join]])
    k = max(10, min(28, int(width * 0.8) + 6))
    c, s = _unit(k)
    arr = np.empty((len(dots), k, 6))
    arr[:, :, 0], arr[:, :, 1] = dots[:, 0:1], dots[:, 1:2]
    x, y = dots[:, 0:1] + c * h, dots[:, 1:2] + s * h
    arr[:, :, 2], arr[:, :, 3], arr[:, :, 4], arr[:, :, 5] = x[:, :-1], y[:, :-1], x[:, 1:], y[:, 1:]
    shape.chunks.append(arr.reshape(-1, 6))
    return shape


def _move(pts, dx, dy):
    return pts if not (dx or dy) else [(x + dx, y + dy) for x, y in pts]


def layer(sk: Skeleton, names: Sequence[str], grow: float = 0.0, dx: float = 0.0, dy: float = 0.0,
          head: bool = False, width: float = 1.0) -> Shape:
    """The named limbs (plus the head) as one shape, fattened by grow on every side."""
    s = Shape()
    w = sk.line * width + 2 * grow
    for n in names:
        stroke(s, _move(sk.curves[n], dx, dy), w)
    if head:
        head_into(s, sk, grow, dx, dy)
    return s


def head_into(s: Shape, sk: Skeleton, grow: float = 0.0, dx: float = 0.0, dy: float = 0.0):
    x, y = sk.head[0] + dx, sk.head[1] + dy
    if sk.hollow:
        w = sk.line * RING
        s.ring(x, y, sk.head_r - w / 2, w + 2 * grow, 44)
    else:
        s.circle(x, y, sk.head_r + grow, 44)


def whole(sk: Skeleton, grow: float = 0.0, width: float = 1.0) -> Shape:
    return layer(sk, FAR + BODY + ARM, grow, head=True, width=width)


def shoulder(sk: Skeleton, reach: float = 0.0) -> Shape:
    """Top of the spine again, to hide the near arm's outline where it joins the body."""
    pts = sk.curves["spine"]
    s = Shape()
    need = sk.line + reach
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        if d >= need:
            t = need / max(d, 1e-6)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            break
        out.append(b)
        need -= d
    return stroke(s, out, sk.line)


def smooth(pts: List[Tuple[float, float]], per: int = 2) -> List[Tuple[float, float]]:
    """Catmull-Rom through the points."""
    n = len(pts)
    if n < 3:
        return list(pts)
    out = []
    for i in range(n - 1):
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(n - 1, i + 2)]
        for j in range(per):
            t = j / per
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t2
                                    + (3 * b - a - 3 * c + d) * t3) for a, b, c, d in zip(p0, p1, p2, p3)))
    out.append(pts[-1])
    return out


def swoosh(ribbon, depth: float = 1.0) -> Shape:
    """The crescent a fast hand or foot leaves behind. depth trims it toward its outer edge."""
    outer = smooth([o for o, _ in ribbon])
    inner = smooth([(o[0] + (i[0] - o[0]) * depth, o[1] + (i[1] - o[1]) * depth) for o, i in ribbon])
    s = Shape()
    for a, b, c, d in zip(outer, outer[1:], inner[1:], inner):
        s.quad(a[0], a[1], b[0], b[1], c[0], c[1], d[0], d[1])
    return s


def swoosh_edge(ribbon, width: float, inset: float = 0.0) -> Shape:
    """A tapered line along the crescent's leading edge."""
    pts = smooth([(o[0] + (i[0] - o[0]) * inset, o[1] + (i[1] - o[1]) * inset) for o, i in ribbon])
    s = Shape()
    n = len(pts) - 1
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        s.segment(a[0], a[1], b[0], b[1], width * k / n + 0.3, width * (k + 1) / n + 0.3, caps=False)
    return s
