"""
Pose table for the old procedural line renderer (--procedural).

Joint offsets relative to a fighter's position, and the state -> pose mapping.
The stick figures everything else draws live in the stick package.
"""
import math
from dataclasses import dataclass
from typing import Tuple

from engine import AttackType, FighterState


@dataclass
class StickFigurePose:
    """
    Pose data for stick figure animation.

    Coordinate System:
    - All pose coordinates are relative to fighter.position
    - hip_y=-10 means hip is 10 pixels ABOVE position.y
    - foot offsets are relative to hip (typically +50 from hip)
    - Actual feet render at: position.y + hip_y + foot_offset ≈ position.y + 40
    - FOOT_OFFSET constant in game_engine.py defines this rendering offset
    """
    # Head position (relative to center)
    head_y: float = -65
    head_radius: float = 12

    # Body (spine)
    shoulder_y: float = -50
    hip_y: float = -10

    # Arms (relative to shoulder)
    left_elbow: Tuple[float, float] = (-15, 5)
    left_hand: Tuple[float, float] = (-25, 20)
    right_elbow: Tuple[float, float] = (15, 5)
    right_hand: Tuple[float, float] = (25, 20)

    # Legs (relative to hip)
    left_knee: Tuple[float, float] = (-10, 25)
    left_foot: Tuple[float, float] = (-15, 50)
    right_knee: Tuple[float, float] = (10, 25)
    right_foot: Tuple[float, float] = (15, 50)

    # Horizontal offset of shoulders/head relative to hips (positive = forward).
    # Ignored by the classic renderer.
    lean: float = 0.0


# Pre-defined poses for different states
POSE_IDLE = StickFigurePose()

POSE_WALKING = StickFigurePose(
    left_elbow=(-12, 8),
    left_hand=(-18, 22),
    right_elbow=(18, 2),
    right_hand=(28, 15),
    left_knee=(-15, 22),
    left_foot=(-20, 48),
    right_knee=(8, 28),
    right_foot=(5, 52)
)

POSE_JUMPING = StickFigurePose(
    head_y=-70,
    shoulder_y=-55,
    hip_y=-15,
    left_elbow=(-20, -5),
    left_hand=(-25, -15),
    right_elbow=(20, -5),
    right_hand=(25, -15),
    left_knee=(-12, 15),
    left_foot=(-15, 35),
    right_knee=(12, 15),
    right_foot=(15, 35)
)

POSE_FALLING = StickFigurePose(
    head_y=-60,
    shoulder_y=-45,
    hip_y=-5,
    left_elbow=(-18, 10),
    left_hand=(-25, 25),
    right_elbow=(18, 10),
    right_hand=(25, 25),
    left_knee=(-8, 20),
    left_foot=(-12, 45),
    right_knee=(8, 20),
    right_foot=(12, 45)
)

POSE_ATTACK = StickFigurePose(
    left_elbow=(-10, 5),
    left_hand=(-15, 15),
    right_elbow=(25, -10),
    right_hand=(50, -5),
    left_knee=(-12, 25),
    left_foot=(-18, 48),
    right_knee=(8, 28),
    right_foot=(5, 52)
)

POSE_HITSTUN = StickFigurePose(
    head_y=-58,
    shoulder_y=-42,
    hip_y=-8,
    left_elbow=(-22, 15),
    left_hand=(-30, 30),
    right_elbow=(22, 15),
    right_hand=(30, 30),
    left_knee=(-15, 20),
    left_foot=(-22, 42),
    right_knee=(10, 22),
    right_foot=(8, 45)
)


POSE_SPECIAL = StickFigurePose(
    head_y=-68,
    shoulder_y=-52,
    hip_y=-12,
    left_elbow=(-8, -8),
    left_hand=(-12, -20),
    right_elbow=(30, -15),
    right_hand=(55, -20),  # Arm extended for special
    left_knee=(-8, 25),
    left_foot=(-10, 50),
    right_knee=(12, 22),
    right_foot=(15, 48)
)

POSE_SHIELDING = StickFigurePose(
    head_y=-60,
    shoulder_y=-45,
    hip_y=-8,
    left_elbow=(-5, 10),
    left_hand=(5, 20),  # Arms crossed in front
    right_elbow=(5, 10),
    right_hand=(-5, 20),
    left_knee=(-8, 22),
    left_foot=(-10, 48),
    right_knee=(8, 22),
    right_foot=(10, 48)
)

POSE_DODGING = StickFigurePose(
    head_y=-55,
    shoulder_y=-40,
    hip_y=-5,
    left_elbow=(-18, 12),
    left_hand=(-25, 25),
    right_elbow=(18, 12),
    right_hand=(25, 25),
    left_knee=(-15, 18),
    left_foot=(-20, 42),
    right_knee=(5, 25),
    right_foot=(0, 50)
)

POSE_COUNTER = StickFigurePose(
    head_y=-65,
    shoulder_y=-50,
    hip_y=-10,
    left_elbow=(-15, 0),
    left_hand=(-10, 15),  # Defensive stance
    right_elbow=(15, 0),
    right_hand=(10, 15),
    left_knee=(-12, 25),
    left_foot=(-18, 50),
    right_knee=(12, 25),
    right_foot=(18, 50)
)

POSE_REFLECTING = StickFigurePose(
    head_y=-65,
    shoulder_y=-50,
    hip_y=-10,
    left_elbow=(-20, -5),
    left_hand=(-30, 5),
    right_elbow=(20, -5),
    right_hand=(30, 5),  # Arms out creating reflector
    left_knee=(-8, 25),
    left_foot=(-12, 50),
    right_knee=(8, 25),
    right_foot=(12, 50)
)

POSE_SHIELD_STUN = StickFigurePose(
    head_y=-55,
    shoulder_y=-40,
    hip_y=-5,
    left_elbow=(-20, 20),
    left_hand=(-25, 35),  # Arms limp/dizzy
    right_elbow=(20, 20),
    right_hand=(25, 35),
    left_knee=(-8, 25),
    left_foot=(-10, 50),
    right_knee=(8, 25),
    right_foot=(10, 50)
)

# =============================================================================
# GAME FEEL POSES (Cycle 4)
# =============================================================================

# Landing squash - compressed pose for landing recovery
POSE_LANDING_SQUASH = StickFigurePose(
    head_y=-50,          # Head lower (squashed)
    head_radius=10,      # Slightly compressed head
    shoulder_y=-38,      # Shoulders compressed down
    hip_y=-2,            # Hips near ground
    left_elbow=(-18, 8),
    left_hand=(-22, 22),
    right_elbow=(18, 8),
    right_hand=(22, 22),
    left_knee=(-15, 18),   # Bent legs
    left_foot=(-20, 38),   # Feet closer to hip
    right_knee=(15, 18),
    right_foot=(20, 38)
)

# Jump anticipation - crouch before jump
POSE_JUMP_CROUCH = StickFigurePose(
    head_y=-52,          # Crouched
    head_radius=11,
    shoulder_y=-40,
    hip_y=-5,
    left_elbow=(-15, 10),
    left_hand=(-20, 25),
    right_elbow=(15, 10),
    right_hand=(20, 25),
    left_knee=(-12, 20),   # Bent knees for crouch
    left_foot=(-15, 42),
    right_knee=(12, 20),
    right_foot=(15, 42)
)

# Jump stretch - elongated at peak of jump
POSE_JUMP_STRETCH = StickFigurePose(
    head_y=-78,          # Head higher (stretched)
    head_radius=13,      # Slightly stretched head
    shoulder_y=-62,      # Shoulders stretched up
    hip_y=-18,           # Hips higher
    left_elbow=(-22, -10),
    left_hand=(-28, -20),
    right_elbow=(22, -10),
    right_hand=(28, -20),
    left_knee=(-10, 18),   # Legs slightly tucked
    left_foot=(-12, 38),
    right_knee=(10, 18),
    right_foot=(12, 38)
)

# Attack wind-up (anticipation frame)
POSE_ATTACK_WINDUP = StickFigurePose(
    head_y=-62,
    shoulder_y=-48,
    hip_y=-12,
    left_elbow=(-15, 5),
    left_hand=(-20, 15),
    right_elbow=(-10, 8),    # Arm pulled back for wind-up
    right_hand=(-15, 20),
    left_knee=(-10, 25),
    left_foot=(-15, 50),
    right_knee=(12, 25),
    right_foot=(18, 50)
)


# =============================================================================
# ENTRANCE POSES (Cycle 14)
# =============================================================================

# Entering pose - falling from sky with dramatic pose
POSE_ENTERING = StickFigurePose(
    head_y=-68,
    head_radius=12,
    shoulder_y=-52,
    hip_y=-12,
    left_elbow=(-22, -8),     # Arms spread wide
    left_hand=(-35, -12),
    right_elbow=(22, -8),
    right_hand=(35, -12),
    left_knee=(-10, 22),      # Legs together
    left_foot=(-12, 48),
    right_knee=(10, 22),
    right_foot=(12, 48)
)


def get_pose_for_state(state: FighterState, frame: int, fighter=None) -> StickFigurePose:
    """Get the appropriate pose for a fighter state with game feel improvements (Cycle 4)."""

    # ==========================================================================
    # IDLE with breathing animation (Cycle 4)
    # ==========================================================================
    if state == FighterState.IDLE:
        # Subtle breathing animation - head bobs slightly every ~60 frames
        breath_cycle = math.sin(frame * 0.1) * 2  # Subtle oscillation
        # Create a breathing variation of POSE_IDLE
        return StickFigurePose(
            head_y=POSE_IDLE.head_y + breath_cycle,
            head_radius=POSE_IDLE.head_radius,
            shoulder_y=POSE_IDLE.shoulder_y + breath_cycle * 0.5,
            hip_y=POSE_IDLE.hip_y,
            left_elbow=POSE_IDLE.left_elbow,
            left_hand=POSE_IDLE.left_hand,
            right_elbow=POSE_IDLE.right_elbow,
            right_hand=POSE_IDLE.right_hand,
            left_knee=POSE_IDLE.left_knee,
            left_foot=POSE_IDLE.left_foot,
            right_knee=POSE_IDLE.right_knee,
            right_foot=POSE_IDLE.right_foot
        )

    # ==========================================================================
    # Walking with smoother animation
    # ==========================================================================
    elif state in (FighterState.WALKING, FighterState.RUNNING):
        # Smoother walk cycle with arm swing
        walk_phase = math.sin(frame * 0.25)  # Smoother walk cycle
        if walk_phase > 0:
            return POSE_WALKING
        else:
            return StickFigurePose(
                left_elbow=(18, 2),
                left_hand=(28, 15),
                right_elbow=(-12, 8),
                right_hand=(-18, 22),
                left_knee=(8, 28),
                left_foot=(5, 52),
                right_knee=(-15, 22),
                right_foot=(-20, 48)
            )

    # ==========================================================================
    # Jump with squash/stretch (Cycle 4)
    # ==========================================================================
    elif state == FighterState.JUMPING:
        # Get vertical velocity if fighter is available
        if fighter is not None:
            vy = fighter.velocity.y
            state_frame = fighter.state_frame

            # First 3 frames: stretch as we leave ground (upward momentum)
            if state_frame < 3 and vy < -5:
                return POSE_JUMP_STRETCH

            # Rising: normal jump pose
            elif vy < 0:
                return POSE_JUMPING

            # Peak of jump: slight float pose
            elif abs(vy) < 3:
                return POSE_JUMP_STRETCH

            # Falling: transition to fall pose
            else:
                return POSE_FALLING
        return POSE_JUMPING

    # ==========================================================================
    # Landing with squash (Cycle 4)
    # ==========================================================================
    elif state == FighterState.LANDING:
        # Check landing frame for squash effect
        if fighter is not None and fighter.state_frame < 4:
            return POSE_LANDING_SQUASH
        return POSE_IDLE

    elif state == FighterState.FALLING:
        return POSE_FALLING

    # ==========================================================================
    # Attack with anticipation frames (Cycle 4)
    # ==========================================================================
    elif state == FighterState.ATTACKING:
        # First 2-3 frames: wind-up/anticipation
        if fighter is not None and fighter.attack_frame < 3:
            attack_data = fighter.current_attack
            # Only show wind-up for attacks with >5 frame startup
            if attack_data is not None and attack_data.startup_frames > 5:
                return POSE_ATTACK_WINDUP
        return POSE_ATTACK

    elif state == FighterState.SPECIAL:
        # Special moves also get anticipation on slow attacks
        if fighter is not None and fighter.attack_frame < 2:
            attack_data = fighter.current_attack
            if attack_data is not None and attack_data.startup_frames > 8:
                return POSE_ATTACK_WINDUP
        return POSE_SPECIAL

    elif state == FighterState.HITSTUN:
        return POSE_HITSTUN
    elif state == FighterState.SHIELDING:
        return POSE_SHIELDING
    elif state == FighterState.DODGING:
        return POSE_DODGING
    elif state == FighterState.COUNTER:
        return POSE_COUNTER
    elif state == FighterState.REFLECTING:
        return POSE_REFLECTING
    elif state == FighterState.SHIELD_STUN:
        return POSE_SHIELD_STUN
    elif state == FighterState.CROUCH:
        return POSE_JUMP_CROUCH
    elif state == FighterState.ENTERING:
        return POSE_ENTERING
    else:
        return POSE_IDLE
