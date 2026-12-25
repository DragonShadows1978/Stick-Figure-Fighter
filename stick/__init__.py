"""
Stick figure fighters.

    body.py    proportions, pose solving, limb curves
    moves.py   the animation data: stances, gaits and a clip for every move
    motion.py  what plays when, planted feet, blending and follow-through
"""
from .body import Build, Skeleton, build_for, solve  # noqa: F401
from .motion import Actor, StickAnimator, Performer  # noqa: F401
