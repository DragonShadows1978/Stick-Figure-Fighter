"""Stick Figure Fighter - X11 Rendering System"""
import ctypes
from ctypes import (
    c_void_p, c_int, c_uint, c_ulong, c_char_p, c_long, c_short, c_ubyte,
    POINTER, Structure, byref, cast
)
import math
import numpy as np
from typing import Tuple, List, Optional
from dataclasses import dataclass, field
from enum import Enum, auto

from art_surface import Surface
from fighter_art import FighterArt
from arena_art import Arena
from sprite_system import SpriteSystem, foot_line, FX_COLORS
from game_engine import (
    GameState, Fighter, Platform, FighterState, Projectile,
    CONFIG, Vector2, AABB, DodgeType, ParallaxLayer
)

class EffectType(Enum):
    """Types of visual effects."""
    HIT_SPARK = auto()
    DAMAGE_FLASH = auto()
    SHIELD_CRACK = auto()
    DODGE_AFTERIMAGE = auto()
    COUNTER_AURA = auto()
    REFLECTOR_HEX = auto()
    SUPER_ARMOR_GLOW = auto()
    LANDING_DUST = auto()
    KNOCKBACK_TRAIL = auto()
    FRAME_ADVANTAGE = auto()

@dataclass
class VisualEffect:
    """A temporary visual effect in the game world."""
    effect_type: EffectType
    x: float
    y: float
    duration: int
    frame: int = 0
    active: bool = True

    intensity: float = 1.0
    angle: float = 0.0
    color: Tuple[int, int, int] = (255, 255, 255)
    secondary_color: Tuple[int, int, int] = (255, 200, 100)

    def update(self):
        """Advance effect by one frame."""
        self.frame += 1
        if self.frame >= self.duration:
            self.active = False

    @property
    def progress(self) -> float:
        """Effect progress from 0.0 to 1.0."""
        return self.frame / max(1, self.duration)

    @property
    def alpha(self) -> float:
        """Fade-out alpha based on progress."""
        return 1.0 - self.progress

@dataclass
class ScreenShake:
    """Screen shake effect with decay."""
    magnitude: float = 0.0
    duration: int = 0
    decay: float = 0.85
    direction_x: float = 0.0
    direction_y: float = 0.0

    def apply(self, knockback_magnitude: float, direction_x: float = 0.0, direction_y: float = 0.0):
        """Apply shake based on knockback."""

        new_magnitude = min(knockback_magnitude * 0.8, 15.0)
        if new_magnitude > self.magnitude:
            self.magnitude = new_magnitude
            self.duration = int(min(knockback_magnitude * 0.5, 12))

            if knockback_magnitude > 15:
                self.direction_x = direction_x * 0.6
                self.direction_y = direction_y * 0.6

                self.duration = min(self.duration + 3, 15)
            else:
                self.direction_x = direction_x * 0.3
                self.direction_y = direction_y * 0.3

    def update(self) -> Tuple[int, int]:
        """Update shake and return offset (x, y)."""
        if self.magnitude < 0.5 or self.duration <= 0:
            self.magnitude = 0
            return (0, 0)

        offset_x = (np.random.random() * 2 - 1) * self.magnitude + self.direction_x
        offset_y = (np.random.random() * 2 - 1) * self.magnitude + self.direction_y

        self.magnitude *= self.decay
        self.direction_x *= self.decay
        self.direction_y *= self.decay
        self.duration -= 1

        return (int(offset_x), int(offset_y))

@dataclass
class TrailPoint:
    """A point in a trail history."""
    x: float
    y: float
    alpha: float = 1.0

_x11 = ctypes.CDLL("libX11.so.6")

Display = c_void_p
Window = c_ulong
Drawable = c_ulong
GC = c_void_p
Colormap = c_ulong
Pixmap = c_ulong
XID = c_ulong
Atom = c_ulong
Bool = c_int
Status = c_int
KeySym = c_ulong
KeyCode = c_uint

class XGCValues(Structure):
    _fields_ = [
        ("function", c_int),
        ("plane_mask", c_ulong),
        ("foreground", c_ulong),
        ("background", c_ulong),
        ("line_width", c_int),
        ("line_style", c_int),
        ("cap_style", c_int),
        ("join_style", c_int),
        ("fill_style", c_int),
        ("fill_rule", c_int),
        ("arc_mode", c_int),
        ("tile", Pixmap),
        ("stipple", Pixmap),
        ("ts_x_origin", c_int),
        ("ts_y_origin", c_int),
        ("font", XID),
        ("subwindow_mode", c_int),
        ("graphics_exposures", Bool),
        ("clip_x_origin", c_int),
        ("clip_y_origin", c_int),
        ("clip_mask", Pixmap),
        ("dash_offset", c_int),
        ("dashes", c_int),
    ]

class XWindowAttributes(Structure):
    _fields_ = [
        ("x", c_int),
        ("y", c_int),
        ("width", c_int),
        ("height", c_int),
        ("border_width", c_int),
        ("depth", c_int),
        ("visual", c_void_p),
        ("root", Window),
        ("class_", c_int),
        ("bit_gravity", c_int),
        ("win_gravity", c_int),
        ("backing_store", c_int),
        ("backing_planes", c_ulong),
        ("backing_pixel", c_ulong),
        ("save_under", Bool),
        ("colormap", Colormap),
        ("map_installed", Bool),
        ("map_state", c_int),
        ("all_event_masks", c_long),
        ("your_event_mask", c_long),
        ("do_not_propagate_mask", c_long),
        ("override_redirect", Bool),
        ("screen", c_void_p),
    ]

class XEvent(Structure):
    _fields_ = [("type", c_int), ("pad", c_long * 24)]

class XKeyEvent(Structure):
    _fields_ = [
        ("type", c_int),
        ("serial", c_ulong),
        ("send_event", Bool),
        ("display", Display),
        ("window", Window),
        ("root", Window),
        ("subwindow", Window),
        ("time", c_ulong),
        ("x", c_int),
        ("y", c_int),
        ("x_root", c_int),
        ("y_root", c_int),
        ("state", c_uint),
        ("keycode", c_uint),
        ("same_screen", Bool),
    ]

_x11.XOpenDisplay.argtypes = [c_char_p]
_x11.XOpenDisplay.restype = Display

_x11.XCloseDisplay.argtypes = [Display]
_x11.XCloseDisplay.restype = c_int

_x11.XDefaultScreen.argtypes = [Display]
_x11.XDefaultScreen.restype = c_int

_x11.XRootWindow.argtypes = [Display, c_int]
_x11.XRootWindow.restype = Window

_x11.XDefaultColormap.argtypes = [Display, c_int]
_x11.XDefaultColormap.restype = Colormap

_x11.XCreateSimpleWindow.argtypes = [
    Display, Window, c_int, c_int, c_uint, c_uint, c_uint, c_ulong, c_ulong
]
_x11.XCreateSimpleWindow.restype = Window

_x11.XMapWindow.argtypes = [Display, Window]
_x11.XMapWindow.restype = c_int

_x11.XUnmapWindow.argtypes = [Display, Window]
_x11.XUnmapWindow.restype = c_int

_x11.XDestroyWindow.argtypes = [Display, Window]
_x11.XDestroyWindow.restype = c_int

_x11.XSelectInput.argtypes = [Display, Window, c_long]
_x11.XSelectInput.restype = c_int

_x11.XCreateGC.argtypes = [Display, Drawable, c_ulong, POINTER(XGCValues)]
_x11.XCreateGC.restype = GC

_x11.XFreeGC.argtypes = [Display, GC]
_x11.XFreeGC.restype = c_int

_x11.XSetForeground.argtypes = [Display, GC, c_ulong]
_x11.XSetForeground.restype = c_int

_x11.XSetBackground.argtypes = [Display, GC, c_ulong]
_x11.XSetBackground.restype = c_int

_x11.XSetLineAttributes.argtypes = [Display, GC, c_uint, c_int, c_int, c_int]
_x11.XSetLineAttributes.restype = c_int

_x11.XDrawLine.argtypes = [Display, Drawable, GC, c_int, c_int, c_int, c_int]
_x11.XDrawLine.restype = c_int

_x11.XDrawArc.argtypes = [
    Display, Drawable, GC, c_int, c_int, c_uint, c_uint, c_int, c_int
]
_x11.XDrawArc.restype = c_int

_x11.XFillArc.argtypes = [
    Display, Drawable, GC, c_int, c_int, c_uint, c_uint, c_int, c_int
]
_x11.XFillArc.restype = c_int

_x11.XFillRectangle.argtypes = [
    Display, Drawable, GC, c_int, c_int, c_uint, c_uint
]
_x11.XFillRectangle.restype = c_int

_x11.XDrawRectangle.argtypes = [
    Display, Drawable, GC, c_int, c_int, c_uint, c_uint
]
_x11.XDrawRectangle.restype = c_int

_x11.XDrawString.argtypes = [Display, Drawable, GC, c_int, c_int, c_char_p, c_int]
_x11.XDrawString.restype = c_int

_x11.XClearWindow.argtypes = [Display, Window]
_x11.XClearWindow.restype = c_int

_x11.XFlush.argtypes = [Display]
_x11.XFlush.restype = c_int

_x11.XSync.argtypes = [Display, Bool]
_x11.XSync.restype = c_int

_x11.XCreatePixmap.argtypes = [Display, Drawable, c_uint, c_uint, c_uint]
_x11.XCreatePixmap.restype = Pixmap

_x11.XFreePixmap.argtypes = [Display, Pixmap]
_x11.XFreePixmap.restype = c_int

_x11.XCopyArea.argtypes = [
    Display, Drawable, Drawable, GC, c_int, c_int, c_uint, c_uint, c_int, c_int
]
_x11.XCopyArea.restype = c_int

_x11.XPending.argtypes = [Display]
_x11.XPending.restype = c_int

_x11.XNextEvent.argtypes = [Display, POINTER(XEvent)]
_x11.XNextEvent.restype = c_int

_x11.XKeycodeToKeysym.argtypes = [Display, KeyCode, c_int]
_x11.XKeycodeToKeysym.restype = KeySym

_x11.XLookupString.argtypes = [
    POINTER(XKeyEvent), c_char_p, c_int, POINTER(KeySym), c_void_p
]
_x11.XLookupString.restype = c_int

_x11.XGetWindowAttributes.argtypes = [Display, Window, POINTER(XWindowAttributes)]
_x11.XGetWindowAttributes.restype = Status

_x11.XDefaultDepth.argtypes = [Display, c_int]
_x11.XDefaultDepth.restype = c_int

_x11.XBlackPixel.argtypes = [Display, c_int]
_x11.XBlackPixel.restype = c_ulong

_x11.XWhitePixel.argtypes = [Display, c_int]
_x11.XWhitePixel.restype = c_ulong

_x11.XAllocColor.argtypes = [Display, Colormap, c_void_p]
_x11.XAllocColor.restype = Status

_x11.XStoreName.argtypes = [Display, Window, c_char_p]
_x11.XStoreName.restype = c_int

_x11.XSetWMProtocols.argtypes = [Display, Window, POINTER(Atom), c_int]
_x11.XSetWMProtocols.restype = Status

_x11.XInternAtom.argtypes = [Display, c_char_p, Bool]
_x11.XInternAtom.restype = Atom

_x11.XDefaultVisual.argtypes = [Display, c_int]
_x11.XDefaultVisual.restype = c_void_p

_x11.XCreateImage.argtypes = [
    Display,
    c_void_p,
    c_uint,
    c_int,
    c_int,
    c_void_p,
    c_uint,
    c_uint,
    c_int,
    c_int,
]
_x11.XCreateImage.restype = c_void_p

_x11.XPutImage.argtypes = [
    Display, Drawable, GC, c_void_p,
    c_int, c_int, c_int, c_int, c_uint, c_uint,
]
_x11.XPutImage.restype = c_int

_x11.XGetImage.argtypes = [
    Display, Drawable, c_int, c_int, c_uint, c_uint, c_ulong, c_int,
]
_x11.XGetImage.restype = c_void_p

class _XImageHeader(Structure):
    """Partial XImage layout — enough to read/write the `data` field safely."""
    _fields_ = [
        ("width", c_int),
        ("height", c_int),
        ("xoffset", c_int),
        ("format", c_int),
        ("data", c_void_p),
        ("byte_order", c_int),
        ("bitmap_unit", c_int),
        ("bitmap_bit_order", c_int),
        ("bitmap_pad", c_int),
        ("depth", c_int),
        ("bytes_per_line", c_int),
        ("bits_per_pixel", c_int),
        ("red_mask", c_ulong),
        ("green_mask", c_ulong),
        ("blue_mask", c_ulong),
    ]

AllPlanes = 0xFFFFFFFF

_x11.XFree.argtypes = [c_void_p]
_x11.XFree.restype = c_int

try:
    _x11.XDestroyImage.argtypes = [c_void_p]
    _x11.XDestroyImage.restype = c_int
    _HAS_X_DESTROY_IMAGE = True
except AttributeError:
    _HAS_X_DESTROY_IMAGE = False

ZPixmap = 2

class XColor(Structure):
    _fields_ = [
        ("pixel", c_ulong),
        ("red", c_short),
        ("green", c_short),
        ("blue", c_short),
        ("flags", c_int),
        ("pad", c_int),
    ]

KeyPressMask = (1 << 0)
KeyReleaseMask = (1 << 1)
ExposureMask = (1 << 15)
StructureNotifyMask = (1 << 17)

KeyPress = 2
KeyRelease = 3
Expose = 12
DestroyNotify = 17
ClientMessage = 33

def rgb_to_pixel(display: Display, screen: int, colormap: Colormap,
                 r: int, g: int, b: int) -> int:
    """Convert RGB values to X11 pixel value."""
    color = XColor()
    color.red = r * 257
    color.green = g * 257
    color.blue = b * 257
    color.flags = 7

    status = _x11.XAllocColor(display, colormap, byref(color))
    if status:
        return color.pixel
    else:
        return (r << 16) | (g << 8) | b

@dataclass
class StickFigurePose:
    """Pose data for stick figure animation."""

    head_y: float = -65
    head_radius: float = 12

    shoulder_y: float = -50
    hip_y: float = -10

    left_elbow: Tuple[float, float] = (-15, 5)
    left_hand: Tuple[float, float] = (-25, 20)
    right_elbow: Tuple[float, float] = (15, 5)
    right_hand: Tuple[float, float] = (25, 20)

    left_knee: Tuple[float, float] = (-10, 25)
    left_foot: Tuple[float, float] = (-15, 50)
    right_knee: Tuple[float, float] = (10, 25)
    right_foot: Tuple[float, float] = (15, 50)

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
    right_hand=(55, -20),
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
    left_hand=(5, 20),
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
    left_hand=(-10, 15),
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
    right_hand=(30, 5),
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
    left_hand=(-25, 35),
    right_elbow=(20, 20),
    right_hand=(25, 35),
    left_knee=(-8, 25),
    left_foot=(-10, 50),
    right_knee=(8, 25),
    right_foot=(10, 50)
)

POSE_LANDING_SQUASH = StickFigurePose(
    head_y=-50,
    head_radius=10,
    shoulder_y=-38,
    hip_y=-2,
    left_elbow=(-18, 8),
    left_hand=(-22, 22),
    right_elbow=(18, 8),
    right_hand=(22, 22),
    left_knee=(-15, 18),
    left_foot=(-20, 38),
    right_knee=(15, 18),
    right_foot=(20, 38)
)

POSE_JUMP_CROUCH = StickFigurePose(
    head_y=-52,
    head_radius=11,
    shoulder_y=-40,
    hip_y=-5,
    left_elbow=(-15, 10),
    left_hand=(-20, 25),
    right_elbow=(15, 10),
    right_hand=(20, 25),
    left_knee=(-12, 20),
    left_foot=(-15, 42),
    right_knee=(12, 20),
    right_foot=(15, 42)
)

POSE_JUMP_STRETCH = StickFigurePose(
    head_y=-78,
    head_radius=13,
    shoulder_y=-62,
    hip_y=-18,
    left_elbow=(-22, -10),
    left_hand=(-28, -20),
    right_elbow=(22, -10),
    right_hand=(28, -20),
    left_knee=(-10, 18),
    left_foot=(-12, 38),
    right_knee=(10, 18),
    right_foot=(12, 38)
)

POSE_ATTACK_WINDUP = StickFigurePose(
    head_y=-62,
    shoulder_y=-48,
    hip_y=-12,
    left_elbow=(-15, 5),
    left_hand=(-20, 15),
    right_elbow=(-10, 8),
    right_hand=(-15, 20),
    left_knee=(-10, 25),
    left_foot=(-15, 50),
    right_knee=(12, 25),
    right_foot=(18, 50)
)

POSE_ENTERING = StickFigurePose(
    head_y=-68,
    head_radius=12,
    shoulder_y=-52,
    hip_y=-12,
    left_elbow=(-22, -8),
    left_hand=(-35, -12),
    right_elbow=(22, -8),
    right_hand=(35, -12),
    left_knee=(-10, 22),
    left_foot=(-12, 48),
    right_knee=(10, 22),
    right_foot=(12, 48)
)

def get_pose_for_state(state: FighterState, frame: int, fighter=None) -> StickFigurePose:
    """Get the appropriate pose for a fighter state with game feel improvements (Cycle 4)."""

    if state == FighterState.IDLE:
        breath_cycle = math.sin(frame * 0.1) * 2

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

    elif state in (FighterState.WALKING, FighterState.RUNNING):
        walk_phase = math.sin(frame * 0.25)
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

    elif state == FighterState.JUMPING:
        if fighter is not None:
            vy = fighter.velocity.y
            state_frame = fighter.state_frame

            if state_frame < 3 and vy < -5:
                return POSE_JUMP_STRETCH

            elif vy < 0:
                return POSE_JUMPING

            elif abs(vy) < 3:
                return POSE_JUMP_STRETCH

            else:
                return POSE_FALLING
        return POSE_JUMPING

    elif state == FighterState.LANDING:
        if fighter is not None and fighter.state_frame < 4:
            return POSE_LANDING_SQUASH
        return POSE_IDLE

    elif state == FighterState.FALLING:
        return POSE_FALLING

    elif state == FighterState.ATTACKING:
        if fighter is not None and fighter.attack_frame < 3:
            attack_data = fighter.current_attack

            if attack_data is not None and attack_data.startup_frames > 5:
                return POSE_ATTACK_WINDUP
        return POSE_ATTACK

    elif state == FighterState.SPECIAL:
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

class X11Renderer:
    """X11-based renderer for the game."""

    def __init__(self, width: int = None, height: int = None,
                 display_name: str = None, title: str = "Stick Figure Fighter",
                 use_sprites: Optional[bool] = None, pose_source: str = 'gait'):
        self.width = width or CONFIG.screen_width
        self.height = height or CONFIG.screen_height

        display_bytes = display_name.encode() if display_name else None
        self.display = _x11.XOpenDisplay(display_bytes)
        if not self.display:
            raise RuntimeError(f"Cannot open display: {display_name or 'default'}")

        self.screen = _x11.XDefaultScreen(self.display)
        self.root = _x11.XRootWindow(self.display, self.screen)
        self.colormap = _x11.XDefaultColormap(self.display, self.screen)
        self.depth = _x11.XDefaultDepth(self.display, self.screen)

        self.black = _x11.XBlackPixel(self.display, self.screen)
        self.white = _x11.XWhitePixel(self.display, self.screen)

        self.window = _x11.XCreateSimpleWindow(
            self.display, self.root,
            100, 100,
            self.width, self.height,
            2,
            self.black,
            self.black
        )

        _x11.XStoreName(self.display, self.window, title.encode())

        self.wm_delete = _x11.XInternAtom(self.display, b"WM_DELETE_WINDOW", False)
        wm_protocols = (Atom * 1)(self.wm_delete)
        _x11.XSetWMProtocols(self.display, self.window, wm_protocols, 1)

        event_mask = KeyPressMask | KeyReleaseMask | ExposureMask | StructureNotifyMask
        _x11.XSelectInput(self.display, self.window, event_mask)

        self.gc = _x11.XCreateGC(self.display, self.window, 0, None)
        _x11.XSetLineAttributes(self.display, self.gc, 3, 0, 1, 1)

        self.buffer = _x11.XCreatePixmap(
            self.display, self.window,
            self.width, self.height, self.depth
        )

        # Prior art — MIT X11 (1987) XPutImage and XCopyArea, Cairo (Worth & Packard 2005).
        # PS1 retains a BGRA image across flips. Unverified — lead to check "Xlib XImage data XPutImage".
        self.canvas = Surface(self.width, self.height)
        self._image = _x11.XCreateImage(
            self.display, _x11.XDefaultVisual(self.display, self.screen), self.depth, ZPixmap,
            0, self.canvas.pixels.ctypes.data, self.width, self.height, 32, self.width * 4
        )
        if not self._image:
            raise RuntimeError('Cannot create X11 frame image')
        self.arena = None
        self.colors = {}
        self._allocate_colors()

        _x11.XMapWindow(self.display, self.window)
        _x11.XFlush(self.display)

        self.should_close = False

        self.show_hitboxes = False
        self.show_hurtboxes = False

        self.effects: List[VisualEffect] = []
        self.screen_shake = ScreenShake()
        self.shake_offset = (0, 0)

        self.projectile_trails: dict = {}

        self.fighter_afterimages: dict = {}

        self.sprite_system = SpriteSystem() if use_sprites is not False else None
        self.use_sprites = bool(self.sprite_system and self.sprite_system.enabled)

        self.rig = FighterArt(self.sprite_system, pose_source) if use_sprites is None else None

        self.knockback_trails: dict = {}

    def _allocate_colors(self):
        """Pre-allocate commonly used colors."""
        colors_to_alloc = {
            'black': (0, 0, 0),
            'white': (255, 255, 255),
            'red': (255, 80, 80),
            'blue': (80, 80, 255),
            'green': (80, 255, 80),
            'yellow': (255, 255, 80),
            'gray': (128, 128, 128),
            'dark_gray': (64, 64, 64),
            'platform': (100, 80, 60),
            'platform_pass': (80, 100, 80),
            'hitbox': (255, 0, 0),
            'hurtbox': (0, 255, 0),
            'p1': (255, 100, 100),
            'p2': (100, 100, 255),
            'damage_bar': (200, 50, 50),
            'stock': (255, 200, 50),

            'spark_white': (255, 255, 255),
            'spark_yellow': (255, 230, 100),
            'spark_orange': (255, 180, 80),
            'shield_green': (100, 200, 100),
            'shield_yellow': (200, 200, 100),
            'shield_red': (200, 100, 100),
            'counter_blue': (100, 150, 255),
            'reflector_cyan': (100, 255, 255),
            'armor_gold': (255, 200, 50),
            'trail_cyan': (80, 180, 255),
            'trail_orange': (255, 120, 50),
        }

        self.colors.update(colors_to_alloc)

    def set_color(self, color_name: str):
        self.canvas.color(self.colors.get(color_name, (255, 255, 255)))

    def set_color_rgb(self, r: int, g: int, b: int):
        self.canvas.color((r, g, b))

    def prepare_stage(self, stage):
        if self.use_sprites and (self.arena is None or self.arena.stage is not stage):
            self.arena = Arena(stage, self.width, self.height)

    def impact_color(self, fighter):
        if self.use_sprites:
            palette = self.sprite_system._resolve_palette(fighter)
            return FX_COLORS.get(palette, fighter.color)
        return fighter.color

    def add_hit_effect(self, x: float, y: float, knockback_magnitude: float,
                       angle: float = 0.0, attacker_color: Tuple[int, int, int] = (255, 255, 255),
                       damage: float = 0.0):
        """Add a hit spark effect at the specified position."""

        if damage >= 31:
            spark_color = (255, 100, 100)
        elif damage >= 21:
            spark_color = (255, 180, 80)
        elif damage >= 11:
            spark_color = (255, 255, 100)
        else:
            spark_color = (255, 255, 255)

        self.effects.append(VisualEffect(
            effect_type=EffectType.HIT_SPARK,
            x=x, y=y,
            duration=8,
            intensity=min(knockback_magnitude / 10.0, 1.5),
            angle=angle,
            color=spark_color,
            secondary_color=attacker_color
        ))

        direction_x = math.cos(math.radians(angle))
        direction_y = -math.sin(math.radians(angle))
        self.screen_shake.apply(knockback_magnitude, direction_x, direction_y)

    def add_damage_flash(self, fighter: Fighter):
        """Mark a fighter to flash white (stored on fighter, rendered in draw_stick_figure)."""

        fighter._damage_flash_frames = 4

    def add_reflect_effect(self, x: float, y: float):
        """Add reflector visual effect."""
        self.effects.append(VisualEffect(
            effect_type=EffectType.REFLECTOR_HEX,
            x=x, y=y,
            duration=10,
            intensity=1.0,
            color=(100, 255, 255)
        ))

    def update_effects(self):
        """Update all visual effects and remove inactive ones."""

        for effect in self.effects:
            effect.update()

        self.effects = [e for e in self.effects if e.active]

        self.shake_offset = self.screen_shake.update()

    # Prior art — SFF Full_Assets/app.jsx ImpactBurst (2026), alternating rays and expanding ring.
    # PS1 uses actual contact, damage tint, shake and the attacker's palette.
    def _impact(self, effect):
        x = effect.x + self.shake_offset[0]
        y = effect.y + self.shake_offset[1]
        u = effect.progress
        radius = 8 + u * 28 * (1 + .6 * min(effect.intensity, 1))
        rays = 10 if effect.intensity >= .5 else 6
        c = self.canvas
        c.save()
        c.color(effect.secondary_color, .35 * effect.alpha)
        c.circle(x, y, radius * .5, True)
        c.color(effect.secondary_color, effect.alpha)
        c.width(3)
        c.circle(x, y, radius)
        c.width(2.5)
        for i in range(rays):
            angle = math.tau * i / rays - math.radians(effect.angle)
            dx, dy = radius * math.cos(angle), radius * math.sin(angle)
            outer = 1.3 + .4 * (i % 2)
            c.line(x + .7*dx, y + .7*dy, x + outer*dx, y + outer*dy)
        c.color(effect.color, effect.alpha)
        if effect.frame < 3:
            c.circle(x, y, (3-effect.frame) * (2 + effect.intensity*3), True)
        if effect.intensity >= 1 and u < .5:
            c.color(effect.color, .6 * effect.alpha)
            c.polygon([(x+a*(1+u), y+b*(1+u)) for a, b in
                       ((0,-30),(8,-10),(30,-8),(12,4),(18,24),(0,14),(-18,24),(-12,4),(-30,-8),(-8,-10))])
        c.restore()

    def draw_hit_spark(self, effect: VisualEffect):
        """Draw a hit spark effect (radiating lines)."""
        if self.use_sprites:
            self._impact(effect)
            return
        cx = int(effect.x) + self.shake_offset[0]
        cy = int(effect.y) + self.shake_offset[1]

        num_lines = int(6 + effect.intensity * 4)
        base_length = 20 + effect.intensity * 30
        current_length = base_length * (1.0 - effect.progress * 0.5)

        progress = effect.progress
        fade = 1.0 - progress * 0.6
        r = int(effect.color[0] * fade)
        g = int(effect.color[1] * fade)
        b = int(effect.color[2] * fade)
        self.set_color_rgb(r, g, b)

        for i in range(num_lines):
            angle = effect.angle + (360.0 / num_lines) * i + (effect.frame * 5)
            rad = math.radians(angle)

            inner_dist = current_length * 0.3 * effect.progress
            outer_dist = current_length * (0.5 + 0.5 * (1.0 - effect.progress))

            x1 = cx + math.cos(rad) * inner_dist
            y1 = cy - math.sin(rad) * inner_dist
            x2 = cx + math.cos(rad) * outer_dist
            y2 = cy - math.sin(rad) * outer_dist

            self.draw_line(x1, y1, x2, y2)

        if effect.frame < 3:
            flash_r = min(255, int(effect.color[0] + 50))
            flash_g = min(255, int(effect.color[1] + 50))
            flash_b = min(255, int(effect.color[2] + 50))
            self.set_color_rgb(flash_r, flash_g, flash_b)
            radius = int((3 - effect.frame) * 5 * effect.intensity)
            self.draw_circle(cx, cy, max(1, radius), filled=True)

    def draw_reflector_hex(self, effect: VisualEffect):
        """Draw hexagonal reflector flash effect."""
        cx = int(effect.x) + self.shake_offset[0]
        cy = int(effect.y) + self.shake_offset[1]

        radius = 30 + effect.progress * 20
        alpha_mod = 1.0 - effect.progress

        self.set_color('reflector_cyan')

        points = []
        for i in range(6):
            angle = math.radians(60 * i - 30)
            px = cx + math.cos(angle) * radius
            py = cy + math.sin(angle) * radius
            points.append((px, py))

        for i in range(6):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % 6]
            self.draw_line(x1, y1, x2, y2)

        inner_radius = radius * 0.6
        for i in range(6):
            angle = math.radians(60 * i - 30)
            x1 = cx + math.cos(angle) * inner_radius
            y1 = cy + math.sin(angle) * inner_radius
            next_angle = math.radians(60 * ((i + 1) % 6) - 30)
            x2 = cx + math.cos(next_angle) * inner_radius
            y2 = cy + math.sin(next_angle) * inner_radius
            self.draw_line(x1, y1, x2, y2)

    def draw_all_effects(self):
        """Draw all active visual effects."""
        for effect in self.effects:
            if effect.effect_type == EffectType.HIT_SPARK:
                self.draw_hit_spark(effect)
            elif effect.effect_type == EffectType.REFLECTOR_HEX:
                self.draw_reflector_hex(effect)
            elif effect.effect_type == EffectType.LANDING_DUST:
                self.draw_landing_dust(effect)
            elif effect.effect_type == EffectType.FRAME_ADVANTAGE:
                self.draw_frame_advantage(effect)

    def draw_frame_advantage(self, effect: VisualEffect):
        """Cycle 13: Draw frame advantage indicator."""
        cx = int(effect.x) + self.shake_offset[0]
        cy = int(effect.y) + self.shake_offset[1]

        progress = effect.progress
        fade = max(0.3, 1.0 - progress)

        advantage = int(effect.intensity)

        if advantage > 0:
            text = f"+{advantage}"
        else:
            text = str(advantage)

        r = int(effect.color[0] * fade)
        g = int(effect.color[1] * fade)
        b = int(effect.color[2] * fade)
        self.set_color_rgb(r, g, b)

        float_y = cy - int(progress * 30)

        text_width = len(text) * 8
        self.draw_text(cx - text_width // 2, float_y, text)

    def add_frame_advantage_effect(self, x: float, y: float, advantage: int):
        """Cycle 13: Add a frame advantage display effect."""

        if advantage > 0:
            color = (100, 255, 100)
        elif advantage < 0:
            color = (255, 100, 100)
        else:
            color = (255, 255, 100)

        self.effects.append(VisualEffect(
            effect_type=EffectType.FRAME_ADVANTAGE,
            x=x, y=y,
            duration=60,
            intensity=advantage,
            color=color
        ))

    def draw_landing_dust(self, effect: VisualEffect):
        """Draw dust puff particles on landing."""
        cx = int(effect.x) + self.shake_offset[0]
        cy = int(effect.y) + self.shake_offset[1]

        progress = effect.frame / effect.duration
        if progress >= 1.0:
            return

        num_particles = 6
        base_spread = 15 + progress * 30
        fade = int(180 * (1.0 - progress))

        r = min(255, 180 + fade // 3)
        g = min(255, 150 + fade // 4)
        b = min(255, 100 + fade // 6)
        self.set_color_rgb(r, g, b)

        for i in range(num_particles):
            angle = (i / num_particles) * math.pi + math.pi * 0.1
            px = cx + math.cos(angle) * base_spread * (0.7 + 0.3 * (i % 2))
            py = cy - abs(math.sin(angle)) * base_spread * 0.5 - progress * 10

            size = int(4 * (1.0 - progress * 0.5))
            if size > 0:
                self.draw_circle(int(px), int(py), size, filled=True)

    def add_landing_dust(self, x: float, y: float):
        """Add landing dust effect at fighter's feet."""
        self.effects.append(VisualEffect(
            effect_type=EffectType.LANDING_DUST,
            x=x, y=y,
            duration=12
        ))

    def draw_dodge_afterimages(self, fighter: Fighter):
        """Draw ghost afterimages during dodge (Cycle 3, enhanced Cycle 10)."""
        if fighter.state != FighterState.DODGING:
            self.fighter_afterimages[fighter.player_id] = []
            return

        dodge_colors = {
            DodgeType.SPOT_DODGE: (150, 150, 255),
            DodgeType.ROLL_FORWARD: (150, 255, 150),
            DodgeType.ROLL_BACKWARD: (150, 255, 150),
            DodgeType.AIR_DODGE: (255, 200, 150),
        }
        afterimage_color = dodge_colors.get(fighter.dodge_type, (200, 200, 200))

        if fighter.player_id not in self.fighter_afterimages:
            self.fighter_afterimages[fighter.player_id] = []

        afterimages = self.fighter_afterimages[fighter.player_id]

        if fighter.state_frame % 3 == 0:
            afterimages.append({
                'x': fighter.position.x,
                'y': fighter.position.y,
                'frame': 0,
                'facing_right': fighter.facing_right,
                'state_frame': fighter.state_frame,
                'dodge_type': fighter.dodge_type
            })

        if len(afterimages) > 3:
            afterimages.pop(0)

        for i, img in enumerate(afterimages):
            alpha = 0.2 + (i / len(afterimages)) * 0.3

            ghost_x = img['x'] - fighter.position.x
            ghost_y = img['y'] - fighter.position.y

            img_color = dodge_colors.get(img.get('dodge_type'), afterimage_color)

            self.draw_stick_figure(fighter,
                                   offset_x=int(ghost_x),
                                   offset_y=int(ghost_y),
                                   alpha=alpha,
                                   is_afterimage=True,
                                   afterimage_color=img_color)

            img['frame'] += 1

    def _aura_center(self, fighter):
        sx, sy = self.shake_offset
        if self.use_sprites:
            y = foot_line(fighter, self.arena.stage if self.arena else None) - 63
        else:
            y = fighter.position.y - 40
        return fighter.position.x + sx, y + sy

    def draw_invincibility_glow(self, fighter: Fighter):
        """Draw pulsing glow effect during dodge invincibility (Cycle 10)."""
        if fighter.state != FighterState.DODGING:
            return

        if fighter.invincible_frames <= 0:
            return

        cx, cy = self._aura_center(fighter)

        pulse = 0.5 + 0.5 * math.sin(fighter.state_frame * 0.5)

        if fighter.dodge_type == DodgeType.SPOT_DODGE:
            base_color = (100, 150, 255)
        elif fighter.dodge_type in (DodgeType.ROLL_FORWARD, DodgeType.ROLL_BACKWARD):
            base_color = (100, 255, 150)
        elif fighter.dodge_type == DodgeType.AIR_DODGE:
            base_color = (255, 180, 100)
        else:
            base_color = (200, 200, 255)

        for i in range(3):
            radius = int(25 + i * 8 + pulse * 5)

            intensity = 1.0 - (i / 3) * 0.6
            r = int(base_color[0] * intensity)
            g = int(base_color[1] * intensity)
            b = int(base_color[2] * intensity)
            self.set_color_rgb(r, g, b)
            self.draw_circle(cx, cy, radius, filled=False)

    def draw_knockback_trails(self, fighter: Fighter):
        """Draw speed line trails for fighters in knockback/hitstun."""
        pid = fighter.player_id

        if fighter.state == FighterState.HITSTUN:
            if pid not in self.knockback_trails:
                self.knockback_trails[pid] = []

            trail = self.knockback_trails[pid]

            trail.append((fighter.position.x, fighter.position.y))

            if len(trail) > 8:
                trail.pop(0)

            velocity_mag = fighter.velocity.magnitude() if hasattr(fighter.velocity, 'magnitude') else 0

            if len(trail) >= 2:
                r, g, b = fighter.color
                shake_x, shake_y = self.shake_offset

                for i in range(len(trail) - 1):
                    alpha = (i + 1) / len(trail)
                    tr = int(r * alpha * 0.6)
                    tg = int(g * alpha * 0.6)
                    tb = int(b * alpha * 0.6)
                    self.set_color_rgb(tr, tg, tb)

                    x1 = int(trail[i][0]) + shake_x
                    y1 = int(trail[i][1]) + shake_y - 40
                    x2 = int(trail[i + 1][0]) + shake_x
                    y2 = int(trail[i + 1][1]) + shake_y - 40

                    for offset in [-2, 0, 2]:
                        self.draw_line(x1, y1 + offset, x2, y2 + offset)

                if velocity_mag > 18:
                    vx = fighter.velocity.x
                    vy = fighter.velocity.y
                    v_mag = max(0.1, velocity_mag)

                    dir_x = vx / v_mag
                    dir_y = vy / v_mag

                    perp_x = -dir_y
                    perp_y = dir_x

                    num_speed_lines = min(int((velocity_mag - 18) / 3) + 3, 7)

                    for s in range(num_speed_lines):
                        base_offset = 10 + s * 8 + int(np.random.random() * 5)
                        spawn_x = int(fighter.position.x - dir_x * base_offset) + shake_x
                        spawn_y = int(fighter.position.y - 40 - dir_y * base_offset) + shake_y

                        perp_offset = (np.random.random() - 0.5) * 20
                        spawn_x += int(perp_x * perp_offset)
                        spawn_y += int(perp_y * perp_offset)

                        line_len = 10 + int(np.random.random() * 5)

                        lx1 = spawn_x - int(perp_x * line_len / 2)
                        ly1 = spawn_y - int(perp_y * line_len / 2)
                        lx2 = spawn_x + int(perp_x * line_len / 2)
                        ly2 = spawn_y + int(perp_y * line_len / 2)

                        fade = 0.8 - (s / num_speed_lines) * 0.5
                        sr = int(r * fade)
                        sg = int(g * fade)
                        sb = int(b * fade)
                        self.set_color_rgb(sr, sg, sb)

                        self.draw_line(lx1, ly1, lx2, ly2)

                if velocity_mag > 12:
                    num_particles = min(int(velocity_mag / 4), 5)
                    for p in range(num_particles):
                        px = int(fighter.position.x) + shake_x + int((np.random.random() - 0.5) * 30)
                        py = int(fighter.position.y) + shake_y - 40 + int((np.random.random() - 0.5) * 30)

                        particle_size = max(2, min(int(velocity_mag / 6), 5))

                        self.set_color_rgb(255, 255 - p * 30, 200 - p * 40)
                        self.draw_circle(px, py, particle_size, filled=True)
        else:
            self.knockback_trails[pid] = []

    def draw_counter_aura(self, fighter: Fighter):
        """Draw counter stance visual aura (Cycle 3)."""
        if not fighter.counter_active:
            return

        cx, cy = self._aura_center(fighter)

        pulse = 0.5 + 0.5 * math.sin(fighter.state_frame * 0.3)
        radius = int((54 if self.use_sprites else 35) + pulse * 10)

        self.set_color('counter_blue')
        self.draw_circle(cx, cy, radius, filled=False)
        self.draw_circle(cx, cy, radius - 3, filled=False)

        self.set_color_rgb(100, 150, 255)
        self.draw_circle(cx, cy, radius - 6, filled=False)

    def draw_reflector_active(self, fighter: Fighter):
        """Draw active reflector shield (Cycle 3)."""
        if not fighter.reflector_active:
            return

        cx, cy = self._aura_center(fighter)

        radius = 64 if self.use_sprites else 40
        self.set_color('reflector_cyan')

        for i in range(6):
            angle1 = math.radians(60 * i - 30)
            angle2 = math.radians(60 * (i + 1) - 30)
            x1 = cx + math.cos(angle1) * radius
            y1 = cy + math.sin(angle1) * radius
            x2 = cx + math.cos(angle2) * radius
            y2 = cy + math.sin(angle2) * radius
            self.draw_line(x1, y1, x2, y2)

        inner_angle = fighter.state_frame * 5
        for i in range(3):
            angle = math.radians(inner_angle + 120 * i)
            x1 = cx + math.cos(angle) * 15
            y1 = cy + math.sin(angle) * 15
            x2 = cx + math.cos(angle) * 30
            y2 = cy + math.sin(angle) * 30
            self.draw_line(x1, y1, x2, y2)

    def cleanup_projectile_trails(self, active_projectiles):
        """Remove trail data for projectiles that no longer exist."""
        active_ids = {id(p) for p in active_projectiles}
        self.projectile_trails = {
            pid: trail for pid, trail in self.projectile_trails.items()
            if pid in active_ids
        }

    def clear(self):
        self.canvas.clear((0, 0, 0))

    def flip(self):
        self.canvas.flush()
        _x11.XPutImage(self.display, self.buffer, self.gc, self._image,
                       0, 0, 0, 0, self.width, self.height)
        _x11.XCopyArea(self.display, self.buffer, self.window, self.gc,
                       0, 0, self.width, self.height, 0, 0)
        _x11.XFlush(self.display)

    def draw_line(self, x1, y1, x2, y2):
        self.canvas.line(x1, y1, x2, y2)

    def draw_rect(self, x, y, w, h, filled=False):
        self.canvas.rect(x, y, w, h, filled)

    def draw_circle(self, cx, cy, radius, filled=False):
        self.canvas.circle(cx, cy, radius, filled)

    def draw_text(self, x, y, text):
        self.canvas.text(x, y, text)

    def blit_rgba(self, dst_x: int, dst_y: int, rgba: np.ndarray):
        if rgba is not None and rgba.size:
            self.canvas.image(Surface.from_rgba(rgba), dst_x, dst_y)

    def draw_fps_counter(self, frame_times: List[float]):
        """Draw FPS and mean frame time."""
        if not frame_times:
            return

        recent_frames = frame_times[-30:] if len(frame_times) >= 30 else frame_times
        avg_frame_time = sum(recent_frames) / len(recent_frames)
        fps = 1000 / avg_frame_time if avg_frame_time > 0 else 0

        if fps >= 55:
            r, g, b = 100, 255, 100
        elif fps >= 45:
            r, g, b = 255, 255, 100
        else:
            r, g, b = 255, 100, 100

        x = self.width // 2 - 85
        c = self.canvas
        c.color((10, 10, 20), .88)
        c.rect(x, 94, 170, 66)
        c.color((r, g, b))
        c.text(x+10, 115, f"{fps:.0f} FPS", 13, True)
        c.color((200, 196, 210))
        c.text(x+10, 134, f"{avg_frame_time:.1f} ms", 12)
        c.text(x+10, 151, "FRAME TIME", 10, True)

    def draw_frame_graph(self, frame_times: List[float]):
        """Draw the last sixty frame durations."""
        if not frame_times:
            return

        graph_x = self.width // 2 + 10
        graph_y = 102
        graph_width = 64
        graph_height = 50
        target_ms = 16.67
        max_ms = 33.33

        self.set_color_rgb(20, 20, 30)
        self.draw_rect(graph_x - 2, graph_y - 2, graph_width + 4, graph_height + 4, filled=True)

        self.set_color_rgb(60, 60, 80)
        self.draw_rect(graph_x - 2, graph_y - 2, graph_width + 4, graph_height + 4, filled=False)

        ref_y = graph_y + graph_height - int((target_ms / max_ms) * graph_height)
        self.set_color_rgb(100, 100, 100)
        self.draw_line(graph_x, ref_y, graph_x + 60, ref_y)

        frames_to_show = frame_times[-60:] if len(frame_times) >= 60 else frame_times
        bar_offset = 60 - len(frames_to_show)

        for i, ft in enumerate(frames_to_show):
            bar_height = min(int((ft / max_ms) * graph_height), graph_height)
            bar_y = graph_y + graph_height - bar_height

            if ft > target_ms:
                self.set_color_rgb(255, 100, 100)
            else:
                self.set_color_rgb(100, 255, 100)

            self.draw_rect(graph_x + bar_offset + i, bar_y, 1, bar_height, filled=True)

    def _resolve_sprite_tint(self, fighter: Fighter) -> Optional[Tuple[int, int, int]]:
        """Pick the RGB tint for a sprite based on fighter state flags."""
        if getattr(fighter, '_damage_flash_frames', 0) > 0:
            fighter._damage_flash_frames -= 1
            return (255, 255, 255)
        if fighter.super_armor_active:
            return (255, 200, 50)
        if fighter.counter_active:
            return (100, 150, 255)
        if fighter.invincible_frames > 0 and (fighter.invincible_frames // 4) % 2 == 0:
            return (255, 255, 255)
        return None

    def _draw_boxes(self, fighter):
        if self.show_hitboxes:
            self.set_color('hitbox')
            for box in fighter.get_active_hitbox_aabbs():
                self.draw_rect(box.x, box.y, box.width, box.height)
        if self.show_hurtboxes:
            self.set_color('hurtbox')
            box = fighter.get_hurtbox_aabb()
            self.draw_rect(box.x, box.y, box.width, box.height)

    def draw_stick_figure(self, fighter: Fighter, offset_x: int = 0, offset_y: int = 0,
                          alpha: float = 1.0, is_afterimage: bool = False,
                          afterimage_color: Optional[Tuple[int, int, int]] = None,
                          hit_freeze_active: bool = False, hit_freeze_frame: int = 0):
        """Draw a stick figure fighter."""
        pos = fighter.position
        facing = 1 if fighter.facing_right else -1

        shake_x, shake_y = self.shake_offset if not is_afterimage else (0, 0)
        offset_x += shake_x
        offset_y += shake_y

        stage = self.arena.stage if self.arena else None
        sprite = None
        if self.rig:
            hx, hy = self.rig.paint(self.canvas, fighter, stage, hit_freeze_frame, self.shake_offset,
                                    offset_x, offset_y, alpha, is_afterimage, afterimage_color)
        else:
            if hit_freeze_active and not is_afterimage:
                vibration = 3 if hit_freeze_frame % 2 == 0 else -3
                if fighter.grounded:
                    offset_x += vibration
                else:
                    offset_y += vibration

            tint = afterimage_color if is_afterimage else self._resolve_sprite_tint(fighter)
            sprite = self.sprite_system.pose(fighter, stage) if self.use_sprites else None
            if sprite is not None:
                ground = foot_line(fighter, stage)
                hx, hy = sprite.draw(self.canvas, pos.x + offset_x, ground + offset_y,
                                     fighter.facing_right, tint, alpha, outline=not is_afterimage)
        if self.rig or sprite is not None:
            if fighter.super_armor_active and not is_afterimage:
                self.canvas.save()
                self.canvas.width(2)
                for radius in (15, 18):
                    self.canvas.color(self.colors['armor_gold'], 1 if self.rig and radius == 15 else .55)
                    self.canvas.circle(hx, hy, radius)
                self.canvas.restore()
            if not is_afterimage:
                self._draw_boxes(fighter)
            return

        pose = get_pose_for_state(fighter.state, fighter.state_frame, fighter)
        self.canvas.color(tint or fighter.color, alpha)
        cx = int(pos.x) + offset_x
        cy = int(pos.y) + offset_y

        head_y = cy + int(pose.head_y)
        self.draw_circle(cx, head_y, int(pose.head_radius), filled=True)

        shoulder_y = cy + int(pose.shoulder_y)
        hip_y = cy + int(pose.hip_y)
        self.draw_line(cx, shoulder_y, cx, hip_y)

        self.draw_line(cx, head_y + int(pose.head_radius), cx, shoulder_y)

        left_elbow_x = cx + int(pose.left_elbow[0] * facing)
        left_elbow_y = shoulder_y + int(pose.left_elbow[1])
        left_hand_x = cx + int(pose.left_hand[0] * facing)
        left_hand_y = shoulder_y + int(pose.left_hand[1])
        self.draw_line(cx, shoulder_y, left_elbow_x, left_elbow_y)
        self.draw_line(left_elbow_x, left_elbow_y, left_hand_x, left_hand_y)

        right_elbow_x = cx + int(pose.right_elbow[0] * facing)
        right_elbow_y = shoulder_y + int(pose.right_elbow[1])
        right_hand_x = cx + int(pose.right_hand[0] * facing)
        right_hand_y = shoulder_y + int(pose.right_hand[1])
        self.draw_line(cx, shoulder_y, right_elbow_x, right_elbow_y)
        self.draw_line(right_elbow_x, right_elbow_y, right_hand_x, right_hand_y)

        left_knee_x = cx + int(pose.left_knee[0] * facing)
        left_knee_y = hip_y + int(pose.left_knee[1])
        left_foot_x = cx + int(pose.left_foot[0] * facing)
        left_foot_y = hip_y + int(pose.left_foot[1])
        self.draw_line(cx, hip_y, left_knee_x, left_knee_y)
        self.draw_line(left_knee_x, left_knee_y, left_foot_x, left_foot_y)

        right_knee_x = cx + int(pose.right_knee[0] * facing)
        right_knee_y = hip_y + int(pose.right_knee[1])
        right_foot_x = cx + int(pose.right_foot[0] * facing)
        right_foot_y = hip_y + int(pose.right_foot[1])
        self.draw_line(cx, hip_y, right_knee_x, right_knee_y)
        self.draw_line(right_knee_x, right_knee_y, right_foot_x, right_foot_y)

        if fighter.super_armor_active and not is_afterimage:
            self.set_color('armor_gold')

            for glow_offset in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
                gx, gy = glow_offset
                self.draw_circle(cx + gx, head_y + gy, int(pose.head_radius) + 1, filled=False)

        if not is_afterimage:
            self._draw_boxes(fighter)

    def draw_platform(self, platform: Platform):
        """Draw a platform (with screen shake - Cycle 3)."""

        shake_x, shake_y = self.shake_offset

        if platform.passthrough:
            self.set_color('platform_pass')
        else:
            self.set_color('platform')

        self.draw_rect(
            platform.x + shake_x, platform.y + shake_y,
            platform.width, platform.height,
            filled=True
        )

        self.set_color('white')
        self.draw_line(
            platform.x + shake_x, platform.y + shake_y,
            platform.x + platform.width + shake_x, platform.y + shake_y
        )

    def draw_projectile(self, projectile: Projectile):
        """Draw a projectile with trail effect (Cycle 3)."""
        if not projectile.active:
            return

        shake_x, shake_y = self.shake_offset

        r, g, b = projectile.color

        cx = int(projectile.position.x) + shake_x
        cy = int(projectile.position.y) + shake_y

        proj_id = id(projectile)
        if proj_id not in self.projectile_trails:
            self.projectile_trails[proj_id] = []

        trail = self.projectile_trails[proj_id]
        trail.append(TrailPoint(projectile.position.x, projectile.position.y))

        if len(trail) > 8:
            trail.pop(0)

        for i, point in enumerate(trail[:-1]):
            alpha = (i + 1) / len(trail)
            trail_r = int(r * alpha * 0.6)
            trail_g = int(g * alpha * 0.6)
            trail_b = int(b * alpha * 0.6)
            self.set_color_rgb(trail_r, trail_g, trail_b)

            trail_x = int(point.x) + shake_x
            trail_y = int(point.y) + shake_y
            trail_radius = max(int((projectile.width / 2) * alpha * 0.7), 2)
            self.draw_circle(trail_x, trail_y, trail_radius, filled=True)

        self.set_color_rgb(r, g, b)

        if projectile.width > projectile.height * 2:
            self.draw_rect(
                cx - int(projectile.width / 2),
                cy - int(projectile.height / 2),
                int(projectile.width),
                int(projectile.height),
                filled=True
            )

            if len(trail) > 1:
                self.set_color_rgb(r // 2, g // 2, b // 2)
                for i in range(1, min(4, len(trail))):
                    prev = trail[-i-1]
                    alpha = 1.0 - (i / 4.0)
                    trail_w = int(projectile.width * alpha)
                    trail_h = int(projectile.height * alpha)
                    self.draw_rect(
                        int(prev.x) + shake_x - trail_w // 2,
                        int(prev.y) + shake_y - trail_h // 2,
                        trail_w, trail_h, filled=True
                    )
        else:
            radius = max(int(projectile.width / 2), 5)
            self.draw_circle(cx, cy, radius, filled=True)

            self.set_color_rgb(r // 2, g // 2, b // 2)
            self.draw_circle(cx, cy, radius + 3, filled=False)

            self.set_color_rgb(min(255, r + 50), min(255, g + 50), min(255, b + 50))
            core_radius = max(radius // 2, 2)
            self.draw_circle(cx, cy, core_radius, filled=True)

    def draw_shield(self, fighter: 'Fighter'):
        """Draw a shield bubble around a shielding fighter (Cycle 3 enhanced)."""
        if fighter.state != FighterState.SHIELDING:
            return

        base_radius = 63 if self.use_sprites else 50
        shield_ratio = fighter.shield_health / 100.0
        radius = int(base_radius * (0.5 + 0.5 * shield_ratio))

        if shield_ratio > 0.6:
            t = (shield_ratio - 0.6) / 0.4
            r = int(100 + (100 * (1 - t)))
            g = 200
            b = int(100 * t)
        elif shield_ratio > 0.3:
            t = (shield_ratio - 0.3) / 0.3
            r = 200
            g = int(200 * t + 100 * (1 - t))
            b = int(100 * t)
        else:
            t = shield_ratio / 0.3
            r = 200
            g = int(100 * t)
            b = int(100 * t)

        cx, cy = self._aura_center(fighter)
        self.canvas.save()
        if self.use_sprites:
            self.canvas.color((r, g, b), .07)
            self.draw_circle(cx, cy, radius, filled=True)
            self.canvas.color((r, g, b), .18)
            self.canvas.width(6)
            self.draw_circle(cx, cy, radius - 1)
            self.canvas.width(2)
        self.set_color_rgb(r, g, b)
        self.draw_circle(cx, cy, radius)
        self.canvas.color((r, g, b), .38)
        self.canvas.width(1)
        self.draw_circle(cx, cy, radius - 4)

        if shield_ratio < 0.3:
            self.set_color('white')

            num_cracks = int((0.3 - shield_ratio) * 10) + 1
            for i in range(num_cracks):
                angle = (i * 73 + int(fighter.shield_health * 3)) % 360
                rad = math.radians(angle)

                inner_r = radius * 0.3
                outer_r = radius * 0.9

                x1 = cx + math.cos(rad) * inner_r
                y1 = cy + math.sin(rad) * inner_r
                x2 = cx + math.cos(rad) * outer_r
                y2 = cy + math.sin(rad) * outer_r

                self.draw_line(x1, y1, x2, y2)

                if i % 2 == 0:
                    branch_angle = rad + 0.4
                    x3 = x1 + math.cos(branch_angle) * (outer_r - inner_r) * 0.5
                    y3 = y1 + math.sin(branch_angle) * (outer_r - inner_r) * 0.5
                    mid_x = (x1 + x2) / 2
                    mid_y = (y1 + y2) / 2
                    self.draw_line(mid_x, mid_y, x3, y3)

        self.canvas.color((min(255, r+80), min(255, g+80), min(255, b+80)), .8)
        self.draw_circle(cx-radius*.61, cy-radius*.59, max(2, radius*.07), filled=True)
        self.canvas.restore()

    def _draw_stock_icon(self, x: int, y: int, fighter: 'Fighter', filled: bool = True):
        """Draw a stick figure silhouette as stock icon (Cycle 19 update)."""
        self.canvas.color(self._ink(fighter) if filled else (85, 78, 82))

        head_y = y - 6
        head_radius = 3
        self.draw_circle(x, head_y, head_radius, filled=filled)

        body_top = head_y + head_radius
        body_bottom = y + 4
        self.draw_line(x, body_top, x, body_bottom)

        arm_y = body_top + 3
        self.draw_line(x - 5, arm_y - 1, x + 5, arm_y - 1)

        self.draw_line(x, body_bottom, x - 4, y + 10)
        self.draw_line(x, body_bottom, x + 4, y + 10)

        if not filled:
            self.set_color_rgb(100, 40, 40)

            self.draw_line(x - 6, y - 10, x + 6, y + 10)
            self.draw_line(x + 6, y - 10, x - 6, y + 10)

    def _ink(self, fighter):
        if self.use_sprites:
            palette = self.sprite_system._resolve_palette(fighter)
            if palette:
                pose = self.sprite_system.cache.pose(palette, 'idle', 0)
                if pose:
                    return pose.inks[-1]
        return fighter.color

    # Prior art — SFF HUD (2026), Nintendo / HAL Laboratory (1999) overhead player markers.
    # PS1 labels mirror matches in palette ink. Unverified — lead to check "Smash Bros 1999 player indicators".
    def _mirror_labels(self, fighters):
        if len(fighters) != 2 or self._ink(fighters[0]) != self._ink(fighters[1]):
            return
        c = self.canvas
        first = None
        for f in fighters:
            x, y = self._aura_center(f)
            x, y = round(x), round(y - 91)
            if first and abs(x - first[0]) < 28 and abs(y - first[1]) < 20:
                y = first[1] - 20
            first = x, y
            c.color((10, 10, 15), .85)
            c.rect(x-13, y-1, 26, 16)
            c.color(self._ink(f))
            c.polygon([(x-4, y+14), (x+4, y+14), (x, y+18)])
            c.text(x, y+11, f'P{f.player_id+1}', 11, True, .5)

    # Prior art — SFF Full_Assets/app.jsx FighterHUD and styles.css (2026), mirrored color bars.
    # PS1 pairs the artwork with the game's damage animation, stocks, combos and shield state.
    def draw_hud(self, game_state: GameState):
        c = self.canvas
        mid = self.width / 2
        c.save()
        c.color((9, 10, 17), .42)
        c.rect(0, 0, self.width, 84)
        for i, f in enumerate(game_state.fighters):
            direction = 1 if i == 0 else -1
            edge = 36 if i == 0 else self.width-36
            inner = mid - direction * 96
            ink = self._ink(f)
            c.color(ink)
            c.rect(edge if i == 0 else edge-32, 23, 32, 24)
            c.color((13, 14, 20))
            c.text(edge + direction*16, 40, f'P{i+1}', 13, True, .5)
            c.color(ink)
            c.text(edge + direction*45, 42, f.stats.name, 20, True, i)
            c.width(2.4)
            for slot in range(max(CONFIG.stock_count, f.stocks)):
                self._draw_stock_icon(edge + direction*(152 + slot*22), 34, f, slot < f.stocks)
            self._draw_animated_damage(inner, 45, f.damage_percent, game_state.damage_anim_frames[i],
                                       game_state.damage_anim_amount[i], align=1-i)
            self._draw_shield_bar(edge, inner, 64, f, ink)
            self._draw_combo_counter(inner - direction*138, 41, game_state.combo_counts[i],
                                     game_state.combo_timers[i])
        urgent = 0 < game_state.time_limit and game_state.time_remaining <= 600
        c.color((255, 80, 80) if urgent and game_state.frame // 15 % 2 == 0 else (255, 248, 235))
        clock = game_state.get_time_display() if game_state.time_limit else '∞'
        c.text(mid, 44, clock, 28 if game_state.time_limit else 36, True, .5)
        c.color((193, 189, 194))
        c.text(mid, 66, f'FRAME  {game_state.frame:04}', 11, True, .5)
        c.restore()

    def _draw_combo_counter(self, x: int, y: int, combo_count: int, combo_timer: int):
        """Draw combo counter when active (Cycle 4)."""
        if combo_count <= 1:
            return

        alpha = max(0.3, 1.0 - (combo_timer / 45.0))

        if combo_count >= 10:
            r, g, b = 255, 50, 50
        elif combo_count >= 5:
            r, g, b = 255, 200, 50
        else:
            r, g, b = 100, 200, 255

        r = int(r * alpha)
        g = int(g * alpha)
        b = int(b * alpha)

        self.set_color_rgb(r, g, b)
        self.canvas.text(x, y, f"{combo_count} HITS!", 15, True, .5)

    def _get_damage_color(self, damage: float) -> Tuple[int, int, int]:
        """Get color for damage display based on percentage (Cycle 3)."""
        if damage < 50:
            return (255, 255, 255)
        elif damage < 100:
            t = (damage - 50) / 50
            return (255, 255, int(255 * (1 - t)))
        elif damage < 150:
            t = (damage - 100) / 50
            return (255, int(255 - 100 * t), 0)
        else:
            t = min((damage - 150) / 100, 1.0)
            return (255, int(155 - 155 * t), 0)

    def _draw_animated_damage(self, x: int, y: int, damage: float,
                               anim_frames: int, anim_amount: float, align=0):
        """Draw damage percentage with animation effects (Cycle 19)."""
        import math

        base_r, base_g, base_b = self._get_damage_color(damage)

        anim_intensity = anim_frames / 20.0 if anim_frames > 0 else 0.0

        offset_x = 0
        offset_y = 0

        if anim_intensity > 0:
            flash_amount = anim_intensity * 0.7
            r = int(base_r + (255 - base_r) * flash_amount)
            g = int(base_g + (255 - base_g) * flash_amount)
            b = int(base_b + (255 - base_b) * flash_amount)

            if anim_amount >= 30:
                shake_magnitude = min(4, int(anim_amount / 15)) * anim_intensity
                offset_x = int(math.sin(anim_frames * 2.5) * shake_magnitude)
                offset_y = int(math.cos(anim_frames * 3.0) * shake_magnitude * 0.5)
        else:
            r, g, b = base_r, base_g, base_b

        self.set_color_rgb(r, g, b)

        damage_text = f"{damage:.0f}%"

        if anim_intensity > 0.5 or damage >= 100:
            shadow_alpha = int(100 * max(anim_intensity, 0.3 if damage >= 100 else 0))
            if shadow_alpha > 20:
                self.set_color_rgb(r // 3, g // 3, b // 3)
                self.canvas.text(x + offset_x + 2, y + offset_y + 2, damage_text, 29, True, align)
                self.set_color_rgb(r, g, b)

        self.canvas.text(x + offset_x, y + offset_y, damage_text, 29, True, align)

    def _draw_shield_bar(self, edge, inner, y, fighter, ink):
        c = self.canvas
        c.width(7)
        c.color((75, 72, 80))
        c.line(edge, y, inner, y)
        health = fighter.shield_health
        if fighter.shield_broken:
            c.color((128, 50, 50))
            c.line(edge, y, inner, y)
        elif health > 0:
            c.color(ink if health > 60 else (250, 204, 84) if health > 30 else (220, 64, 68))
            c.line(edge, y, edge + (inner-edge)*health/100, y)

    def _draw_victory_screen(self, game_state: GameState):
        """Draw polished victory/KO screen overlay."""
        center_x = self.width // 2
        center_y = self.height // 2

        self.set_color_rgb(20, 20, 30)
        for y_off in range(-100, 101, 4):
            alpha = 1.0 - abs(y_off) / 100.0
            gray = int(20 * alpha)
            self.set_color_rgb(gray, gray, int(gray * 1.2))
            self.draw_line(0, center_y + y_off, self.width, center_y + y_off)

        if game_state.winner is not None:
            winner = game_state.fighters[game_state.winner]
            winner_name = winner.stats.name

            self.set_color_rgb(80, 80, 100)
            for i in range(12):
                angle = math.radians(i * 30)
                x1 = center_x + int(math.cos(angle) * 50)
                y1 = center_y - 60 + int(math.sin(angle) * 30)
                x2 = center_x + int(math.cos(angle) * 200)
                y2 = center_y - 60 + int(math.sin(angle) * 120)
                self.draw_line(x1, y1, x2, y2)

            self.set_color('white')
            self.draw_text(center_x - 35, center_y - 80, "GAME!")

            r, g, b = winner.color
            self.set_color_rgb(r, g, b)
            name_x = center_x - len(winner_name) * 4
            self.draw_text(name_x, center_y - 30, winner_name)

            self.set_color('yellow')
            self.draw_text(center_x - 30, center_y, "WINS!")

            self.set_color_rgb(180, 180, 180)
            match_time = game_state.frame / 60.0
            self.draw_text(center_x - 60, center_y + 40, f"Time: {match_time:.1f}s")

            for i, f in enumerate(game_state.fighters):
                side_x = 80 if i == 0 else self.width - 150
                y_pos = center_y + 60
                self.set_color_rgb(*f.color)
                self.draw_text(side_x, y_pos, f"{f.stats.name}")
                self.set_color('white')
                self.draw_text(side_x, y_pos + 20, f"{f.damage_percent:.0f}%")
                self.draw_text(side_x, y_pos + 40, f"{f.stocks} stocks")
        else:
            self.set_color('white')
            self.draw_text(center_x - 35, center_y - 60, "GAME!")
            self.set_color('yellow')
            self.draw_text(center_x - 30, center_y - 20, "DRAW!")

            self.set_color_rgb(180, 180, 180)
            match_time = game_state.frame / 60.0
            self.draw_text(center_x - 60, center_y + 30, f"Time: {match_time:.1f}s")

    def draw_frame_data_overlay(self, fighter: 'Fighter', x: int, y: int, training_manager):
        """Draw frame data overlay for a fighter (Cycle 5)."""
        lines = training_manager.get_frame_data_text(fighter)
        if not lines:
            return

        box_width = max(120, 7 * max(map(len, lines)) + 18)
        x = min(x, self.width - box_width - 10)
        box_height = 15 * len(lines) + 10
        self.set_color_rgb(20, 20, 40)
        self.draw_rect(x, y, box_width, box_height, filled=True)
        self.set_color_rgb(100, 100, 150)
        self.draw_rect(x, y, box_width, box_height, filled=False)

        self.set_color('white')
        for i, line in enumerate(lines):
            self.draw_text(x + 5, y + 12 + i * 15, line)

    def draw_training_mode_info(self, game_state: GameState, training_manager):
        """Draw training mode indicators (Cycle 6 enhanced + Cycle 16)."""
        if not training_manager:
            return

        if training_manager.cpu_controller.state.enabled:
            cpu_behavior = training_manager.cpu_controller.state.behavior.name
            cpu_level = training_manager.cpu_controller.state.difficulty.value
            self.set_color('yellow')
            self.draw_text(self.width // 2 - 60, self.height - 50, f"CPU: {cpu_behavior} Lv{cpu_level}")

        if training_manager.infinite_shields:
            self.set_color_rgb(100, 200, 255)
            self.draw_text(self.width // 2 + 95, self.height - 50, "InfShield")

        if training_manager.recording_state.is_recording:
            self.set_color_rgb(255, 80, 80)
            frames = len(training_manager.recording_state.recorded_inputs)
            self.draw_text(self.width // 2 - 40, self.height - 70, f"REC: {frames}f")
        elif training_manager.recording_state.is_playing:
            self.set_color_rgb(100, 255, 100)
            idx = training_manager.recording_state.playback_index
            total = len(training_manager.recording_state.recorded_inputs)
            self.draw_text(self.width // 2 - 40, self.height - 70, f"PLAY: {idx}/{total}")

        if training_manager.frame_data_overlay.enabled:
            self.draw_frame_data_overlay(
                game_state.fighters[0],
                10, self.height - 150,
                training_manager
            )

            self.draw_frame_data_overlay(
                game_state.fighters[1],
                self.width - 130, self.height - 150,
                training_manager
            )

        if training_manager.show_input_history:
            self._draw_input_history(game_state, training_manager)

        if training_manager.move_list.enabled:
            self._draw_move_list(training_manager)

        self._draw_enhanced_hitboxes(game_state, training_manager)

        self.draw_training_combo_counter(game_state, training_manager)

        c = self.canvas
        c.color((9, 10, 17), .6)
        c.rect(0, self.height-36, self.width, 36)
        keys = (('F1', 'CPU'), ('F2', 'Behavior'), ('F3', 'Frame data'), ('F4', 'Level'),
                ('F5', 'Inf. jumps'), ('F6', 'Advantage'), ('F7', 'Inputs'), ('F8', 'Moves'),
                ('Tab', 'Hitboxes'), ('R', 'Damage'), ('T', 'Position'))
        active = (training_manager.cpu_controller.state.enabled, False,
                  training_manager.frame_data_overlay.enabled, False, training_manager.infinite_jumps,
                  training_manager.show_frame_advantage, training_manager.show_input_history,
                  training_manager.move_list.enabled, training_manager.hitbox_viz.mode.name != 'NONE',
                  False, False)
        for i, ((key, label), on) in enumerate(zip(keys, active)):
            x = round(26 + i * (self.width - 36) / len(keys))
            if on:
                c.color((108, 213, 255))
                c.rect(x, self.height-36, 86, 2)
            c.color((240, 230, 211))
            c.text(x, self.height-14, key, 11, True)
            c.color((108, 213, 255) if on else (169, 165, 175))
            c.text(x + 27, self.height-14, label, 11)

    def _draw_input_history(self, game_state: GameState, training_manager):
        """Cycle 16: Draw input history timeline for each player."""

        p1_history = training_manager.input_history.get_p1_history()
        p1_x = 15
        p1_y = 103

        self._draw_input_history_panel(p1_x, p1_y, p1_history, "P1 Inputs")

        p2_history = training_manager.input_history.get_p2_history()
        p2_x = self.width - 100
        p2_y = 103

        self._draw_input_history_panel(p2_x, p2_y, p2_history, "P2 Inputs")

    def _draw_input_history_panel(self, x: int, y: int, history, title: str):
        """Draw a single input history panel."""
        entry_height = 16
        visible_entries = list(reversed(history[-12:]))
        c = self.canvas
        c.color((9, 10, 17), .44)
        c.rect(x, y, 81, 26 + len(visible_entries)*entry_height)
        c.color((216, 210, 214))
        c.text(x + 8, y + 17, title.upper(), 10, True)
        c.color((204, 204, 218), .3)
        c.rect(x, y, 2, 26 + len(visible_entries)*entry_height)
        for i, entry in enumerate(visible_entries):
            entry_y = y + 37 + i * entry_height
            active_inputs = entry.get_active_inputs()

            if active_inputs:
                input_str = " ".join(active_inputs)

                has_direction = any(c in input_str for c in '←→↑↓')
                has_button = any(c in input_str for c in 'JASGZ')

                if has_direction and has_button:
                    self.set_color_rgb(255, 200, 100)
                elif has_button:
                    self.set_color_rgb(100, 255, 100)
                else:
                    self.set_color_rgb(200, 200, 255)

                self.draw_text(x + 5, entry_y, input_str)

    def _draw_move_list(self, training_manager):
        """Cycle 16: Draw move list panel showing all available moves."""
        move_list = training_manager.move_list
        if not move_list._cached_moves:
            return

        panel_x = self.width - 280
        panel_y = 80
        panel_width = 265
        row_height = 18
        visible_moves = move_list.get_visible_moves()
        panel_height = 50 + len(visible_moves) * row_height

        self.set_color_rgb(25, 25, 45)
        self.draw_rect(panel_x, panel_y, panel_width, panel_height, filled=True)
        self.set_color_rgb(100, 100, 160)
        self.draw_rect(panel_x, panel_y, panel_width, panel_height, filled=False)

        char_name = move_list.current_character_type.name if move_list.current_character_type else "???"
        self.set_color('yellow')
        self.draw_text(panel_x + 5, panel_y + 15, f"{char_name} MOVES")

        self.set_color_rgb(150, 150, 180)
        self.draw_text(panel_x + 5, panel_y + 32, "Move")
        self.draw_text(panel_x + 75, panel_y + 32, "Input")
        self.draw_text(panel_x + 140, panel_y + 32, "Strt")
        self.draw_text(panel_x + 170, panel_y + 32, "Actv")
        self.draw_text(panel_x + 205, panel_y + 32, "Dmg")

        for i, move in enumerate(visible_moves):
            row_y = panel_y + 48 + i * row_height

            name_short = move.name[:8] if len(move.name) > 8 else move.name
            self.set_color('white')
            self.draw_text(panel_x + 5, row_y, name_short)

            self.set_color_rgb(200, 200, 100)
            self.draw_text(panel_x + 75, row_y, move.input_notation)

            self.set_color_rgb(100, 255, 100)
            self.draw_text(panel_x + 140, row_y, f"{move.startup_frames}f")

            self.set_color_rgb(255, 200, 100)
            self.draw_text(panel_x + 170, row_y, move.active_frames)

            self.set_color_rgb(255, 100, 100)
            self.draw_text(panel_x + 205, row_y, f"{move.damage:.0f}")

            if move.notes:
                self.set_color_rgb(150, 150, 255)
                self.draw_text(panel_x + 235, row_y, move.notes[:5])

        if move_list.can_scroll_up():
            self.set_color_rgb(200, 200, 200)
            self.draw_text(panel_x + panel_width - 15, panel_y + 15, "^")
        if move_list.can_scroll_down():
            self.set_color_rgb(200, 200, 200)
            self.draw_text(panel_x + panel_width - 15, panel_y + panel_height - 10, "v")

    def _draw_enhanced_hitboxes(self, game_state: GameState, training_manager):
        """Cycle 16: Draw enhanced hitbox visualization with collision markers."""
        hitbox_viz = training_manager.hitbox_viz

        if hitbox_viz.mode.name == 'NONE':
            return

        shake_x, shake_y = self.shake_offset

        for fighter in game_state.fighters:
            if hitbox_viz.show_hurtboxes:
                r, g, b = hitbox_viz.hurtbox_color
                self.set_color_rgb(r, g, b)
                hurtbox = fighter.get_hurtbox_aabb()
                self.draw_rect(
                    int(hurtbox.x) + shake_x, int(hurtbox.y) + shake_y,
                    int(hurtbox.width), int(hurtbox.height),
                    filled=False
                )

                cx = int(hurtbox.x + hurtbox.width / 2) + shake_x
                cy = int(hurtbox.y + hurtbox.height / 2) + shake_y
                self.draw_line(cx - 5, cy - 5, cx + 5, cy + 5)
                self.draw_line(cx - 5, cy + 5, cx + 5, cy - 5)

            if hitbox_viz.show_hitboxes:
                r, g, b = hitbox_viz.hitbox_color
                self.set_color_rgb(r, g, b)
                for hitbox_aabb in fighter.get_active_hitbox_aabbs():
                    self.draw_rect(
                        int(hitbox_aabb.x) + shake_x, int(hitbox_aabb.y) + shake_y,
                        int(hitbox_aabb.width), int(hitbox_aabb.height),
                        filled=False
                    )

                    cx = int(hitbox_aabb.x + hitbox_aabb.width / 2) + shake_x
                    cy = int(hitbox_aabb.y + hitbox_aabb.height / 2) + shake_y

                    self.draw_line(
                        int(hitbox_aabb.x) + shake_x, int(hitbox_aabb.y) + shake_y,
                        int(hitbox_aabb.x + hitbox_aabb.width) + shake_x,
                        int(hitbox_aabb.y + hitbox_aabb.height) + shake_y
                    )
                    self.draw_line(
                        int(hitbox_aabb.x + hitbox_aabb.width) + shake_x, int(hitbox_aabb.y) + shake_y,
                        int(hitbox_aabb.x) + shake_x,
                        int(hitbox_aabb.y + hitbox_aabb.height) + shake_y
                    )

        if hitbox_viz.show_collision_points:
            r, g, b = hitbox_viz.collision_color
            self.set_color_rgb(r, g, b)
            for cx, cy in hitbox_viz.get_active_collision_points(game_state.frame):
                icx = int(cx) + shake_x
                icy = int(cy) + shake_y

                self.draw_circle(icx, icy, 8, filled=False)
                self.draw_circle(icx, icy, 4, filled=True)

                self.draw_line(icx - 12, icy, icx + 12, icy)
                self.draw_line(icx, icy - 12, icx, icy + 12)

    def draw_training_combo_counter(self, game_state: GameState, training_manager):
        """Cycle 18: Draw enhanced combo counter display for training mode."""
        if not training_manager.show_combo_counter:
            return

        combo_counter = training_manager.combo_counter
        shake_x, shake_y = self.shake_offset

        for player_id in range(2):
            combo_data = combo_counter.get_combo_display(player_id)
            if not combo_data:
                continue

            defender_id = 1 - player_id
            if defender_id < len(game_state.fighters):
                defender = game_state.fighters[defender_id]
                display_x = int(defender.position.x) + shake_x
                display_y = int(defender.position.y - 100) + shake_y
            else:
                display_x = int(combo_data['position'][0]) + shake_x
                display_y = int(combo_data['position'][1] - 80) + shake_y

            alpha = combo_data['alpha']

            count = combo_data['count']
            damage = combo_data['damage']
            is_active = combo_data['is_active']
            is_dropping = combo_data.get('is_dropping', False)

            if is_active:
                if count >= 10:
                    r, g, b = 255, 80, 80
                elif count >= 5:
                    r, g, b = 255, 200, 50
                else:
                    r, g, b = 100, 200, 255

                if is_dropping:
                    pulse = int(abs(math.sin(game_state.frame * 0.3)) * 50)
                    r = min(255, r + pulse)
                    g = max(0, g - pulse)
            else:
                r, g, b = 200, 100, 100

            r = int(r * alpha)
            g = int(g * alpha)
            b = int(b * alpha)

            box_width = 120
            box_height = 50
            box_x = display_x - box_width // 2
            box_y = display_y - 20

            bg_alpha = int(30 * alpha)
            self.set_color_rgb(bg_alpha, bg_alpha, bg_alpha + 10)
            self.draw_rect(box_x, box_y, box_width, box_height, filled=True)

            self.set_color_rgb(r, g, b)

            if is_active:
                combo_text = f"{count} HITS!"
                text_x = display_x - len(combo_text) * 4
                self.draw_text(text_x, display_y, combo_text)

                dmg_text = f"{damage:.0f}%"
                self.set_color_rgb(int(200 * alpha), int(200 * alpha), int(200 * alpha))
                self.draw_text(display_x - len(dmg_text) * 3, display_y + 18, dmg_text)
            else:
                drop_text = f"{count}x DROPPED"
                text_x = display_x - len(drop_text) * 4
                self.draw_text(text_x, display_y, drop_text)

                dmg_text = f"({damage:.0f}%)"
                self.set_color_rgb(int(150 * alpha), int(150 * alpha), int(150 * alpha))
                self.draw_text(display_x - len(dmg_text) * 3, display_y + 18, dmg_text)

        self._draw_best_combo_stats(combo_counter)

    def _draw_best_combo_stats(self, combo_counter):
        """Draw best combo achieved in training session."""

        x = self.width // 2 - 60
        y = 65

        p1_best_count, p1_best_dmg = combo_counter.get_best_combo(0)
        p2_best_count, p2_best_dmg = combo_counter.get_best_combo(1)

        if p1_best_count <= 1 and p2_best_count <= 1:
            return

        self.set_color_rgb(20, 20, 30)
        self.draw_rect(x - 5, y - 12, 130, 35, filled=True)
        self.set_color_rgb(60, 60, 80)
        self.draw_rect(x - 5, y - 12, 130, 35, filled=False)

        self.set_color_rgb(150, 150, 180)
        self.draw_text(x, y - 2, "BEST COMBO")

        if p1_best_count > 1:
            self.set_color_rgb(255, 150, 150)
            self.draw_text(x, y + 12, f"P1:{p1_best_count}x/{p1_best_dmg:.0f}%")

        if p2_best_count > 1:
            self.set_color_rgb(150, 150, 255)
            self.draw_text(x + 70, y + 12, f"P2:{p2_best_count}x/{p2_best_dmg:.0f}%")

    def _draw_pause_menu(self, game_state: GameState):
        """Draw pause menu overlay (Cycle 4)."""
        center_x = self.width // 2
        center_y = self.height // 2

        self.set_color_rgb(20, 20, 30)
        for y_off in range(0, self.height, 2):
            self.draw_line(0, y_off, self.width, y_off)

        box_width = 200
        box_height = 150
        box_x = center_x - box_width // 2
        box_y = center_y - box_height // 2

        self.set_color_rgb(40, 40, 60)
        self.draw_rect(box_x, box_y, box_width, box_height, filled=True)

        self.set_color('white')
        self.draw_rect(box_x, box_y, box_width, box_height, filled=False)

        self.set_color('yellow')
        self.draw_text(center_x - 30, center_y - 40, "PAUSED")

        self.set_color('white')
        self.draw_text(center_x - 50, center_y, "Press P to Resume")
        self.draw_text(center_x - 55, center_y + 25, "Press ESC to Quit")

        self.set_color_rgb(180, 180, 180)
        match_time = game_state.frame / 60.0
        self.draw_text(center_x - 40, center_y + 60, f"Time: {match_time:.1f}s")

    def draw_parallax_background(self, game_state: GameState):
        """Draw parallax background layers based on camera position."""
        stage = game_state.stage

        if not stage.parallax_layers:
            return

        avg_x = sum(f.position.x for f in game_state.fighters) / len(game_state.fighters)
        avg_y = sum(f.position.y for f in game_state.fighters) / len(game_state.fighters)

        screen_center_x = self.width / 2
        screen_center_y = self.height / 2
        camera_offset_x = (avg_x - screen_center_x) * 0.1
        camera_offset_y = (avg_y - screen_center_y) * 0.05

        for layer in stage.parallax_layers:
            parallax_factor = 1.0 - layer.depth
            offset_x = camera_offset_x * parallax_factor
            offset_y = camera_offset_y * parallax_factor

            shake_x = int(self.shake_offset[0] * parallax_factor)
            shake_y = int(self.shake_offset[1] * parallax_factor)

            self.set_color_rgb(*layer.color)

            for elem in layer.elements:
                elem_x = elem['x'] - offset_x + shake_x
                elem_y = elem['y'] - offset_y + shake_y

                if elem['type'] == 'rect':
                    self.draw_rect(
                        int(elem_x), int(elem_y),
                        elem['width'], elem['height'],
                        filled=True
                    )
                elif elem['type'] == 'circle':
                    self.draw_circle(
                        int(elem_x), int(elem_y),
                        elem['radius'],
                        filled=True
                    )
                elif elem['type'] == 'triangle':
                    base_x = int(elem_x)
                    base_y = int(elem_y)
                    width = elem['width']
                    height = elem['height']

                    for h in range(height):
                        progress = h / height
                        line_width = int(width * (1.0 - progress * 0.8))
                        center_offset = (width - line_width) // 2
                        y_pos = base_y - h
                        x_start = base_x + center_offset
                        self.draw_line(x_start, y_pos, x_start + line_width, y_pos)
                elif elem['type'] == 'line':
                    self.draw_line(
                        int(elem_x), int(elem_y),
                        int(elem_x + elem.get('x2', 0)),
                        int(elem_y + elem.get('y2', 0))
                    )

    def render(self, game_state: GameState, *, present: bool = True):
        """Render the complete game state with visual effects (Cycle 3 + Cycle 4 pause)."""

        if not game_state.paused:
            self.update_effects()

        stage = game_state.stage
        if self.rig:
            self.rig.paused = game_state.paused
        if self.use_sprites:
            self.prepare_stage(stage)
            self.arena.draw(self.canvas, game_state.fighters, self.shake_offset)
        else:
            self.clear()
            self.draw_parallax_background(game_state)

        shake_x, shake_y = self.shake_offset
        self.set_color('dark_gray')
        bz = stage.blast_zones

        self.draw_line(int(bz['left']) + shake_x, 0, int(bz['left']) + shake_x, self.height)

        self.draw_line(int(bz['right']) + shake_x, 0, int(bz['right']) + shake_x, self.height)

        self.draw_line(0, int(bz['top']) + shake_y, self.width, int(bz['top']) + shake_y)

        self.draw_line(0, int(bz['bottom']) + shake_y, self.width, int(bz['bottom']) + shake_y)

        if not self.use_sprites:
            self.draw_platform(stage.main_platform)
            for platform in stage.platforms:
                self.draw_platform(platform)

        for fighter in game_state.fighters:
            self.draw_dodge_afterimages(fighter)

        for fighter in game_state.fighters:
            self.draw_knockback_trails(fighter)

        hit_freeze_active = game_state.hit_freeze_frames > 0
        hit_freeze_frame = game_state.hit_freeze_frames

        for fighter in game_state.fighters:
            self.draw_invincibility_glow(fighter)
            self.draw_counter_aura(fighter)
            self.draw_reflector_active(fighter)
            self.draw_stick_figure(fighter, hit_freeze_active=hit_freeze_active,
                                   hit_freeze_frame=hit_freeze_frame)
            self.draw_shield(fighter)

        if self.use_sprites:
            self._mirror_labels(game_state.fighters)

        for projectile in game_state.projectiles:
            self.draw_projectile(projectile)

        self.cleanup_projectile_trails(game_state.projectiles)

        self.draw_all_effects()

        self.draw_hud(game_state)

        if game_state.match_over:
            self._draw_victory_screen(game_state)

        if game_state.paused:
            self._draw_pause_menu(game_state)

        if present:
            self.flip()

    def process_events(self) -> List[Tuple[int, int, bool]]:
        """Process X11 events and return key events."""
        events = []

        while _x11.XPending(self.display) > 0:
            event = XEvent()
            _x11.XNextEvent(self.display, byref(event))

            if event.type == KeyPress or event.type == KeyRelease:
                key_event = cast(byref(event), POINTER(XKeyEvent)).contents
                keysym = _x11.XKeycodeToKeysym(self.display, key_event.keycode, 0)
                is_pressed = event.type == KeyPress
                events.append((key_event.keycode, keysym, is_pressed))

            elif event.type == ClientMessage:
                self.should_close = True

            elif event.type == Expose:
                pass

        return events

    def close(self):
        """Clean up X11 resources."""
        if getattr(self, '_image', None):
            _x11.XFree(self._image)
            self._image = None
        if hasattr(self, 'buffer') and self.buffer:
            _x11.XFreePixmap(self.display, self.buffer)
        if hasattr(self, 'gc') and self.gc:
            _x11.XFreeGC(self.display, self.gc)
        if hasattr(self, 'window') and self.window:
            _x11.XDestroyWindow(self.display, self.window)
        if hasattr(self, 'display') and self.display:
            _x11.XCloseDisplay(self.display)
        self.display = self.buffer = self.gc = self.window = None

    def __del__(self):
        try:
            self.close()
        except:
            pass

XK_Left = 0xff51
XK_Up = 0xff52
XK_Right = 0xff53
XK_Down = 0xff54
XK_space = 0x0020
XK_Return = 0xff0d
XK_Escape = 0xff1b
XK_Shift_L = 0xffe1
XK_Shift_R = 0xffe2
XK_Control_L = 0xffe3
XK_Control_R = 0xffe4

XK_a = 0x0061
XK_b = 0x0062
XK_c = 0x0063
XK_d = 0x0064
XK_e = 0x0065
XK_f = 0x0066
XK_g = 0x0067
XK_h = 0x0068
XK_i = 0x0069
XK_j = 0x006a
XK_k = 0x006b
XK_l = 0x006c
XK_m = 0x006d
XK_n = 0x006e
XK_o = 0x006f
XK_p = 0x0070
XK_q = 0x0071
XK_r = 0x0072
XK_s = 0x0073
XK_t = 0x0074
XK_u = 0x0075
XK_v = 0x0076
XK_w = 0x0077
XK_x = 0x0078
XK_y = 0x0079
XK_z = 0x007a

DEFAULT_KEY_MAP_P1 = {
    XK_a: 'left',
    XK_d: 'right',
    XK_w: 'up',
    XK_s: 'down',
    XK_space: 'jump',
    XK_j: 'attack',
    XK_k: 'special',
    XK_l: 'shield',
    XK_u: 'grab',
}

DEFAULT_KEY_MAP_P2 = {
    XK_Left: 'left',
    XK_Right: 'right',
    XK_Up: 'up',
    XK_Down: 'down',
    0xff8d: 'jump',
    0xffb1: 'attack',
    0xffb2: 'special',
    0xffb3: 'shield',
    0xffb0: 'grab',
}

DEFAULT_KEY_MAP_P2_ALT = {
    XK_Left: 'left',
    XK_Right: 'right',
    XK_Up: 'up',
    XK_Down: 'down',
    XK_Return: 'jump',
    0xffb1: 'attack',
    0xffb2: 'special',
    0xffb3: 'shield',
    XK_Shift_R: 'grab',
}

if __name__ == "__main__":
    from game_engine import create_game, GameLoop

    print("Creating renderer...")
    renderer = X11Renderer(display_name=":2", title="Stick Figure Fighter Test")
    renderer.show_hitboxes = True
    renderer.show_hurtboxes = True

    print("Creating game...")
    game = create_game()

    print("Running render test...")
    import time

    for frame in range(180):
        p1 = game.fighters[0]
        p2 = game.fighters[1]

        if frame < 60:
            p1.velocity.x = 3
            p1.state = FighterState.WALKING
        elif frame < 90:
            p1.velocity.y = -12
            p1.grounded = False
            p1.state = FighterState.JUMPING
        elif frame < 120:
            p1.state = FighterState.ATTACKING
        else:
            p1.state = FighterState.IDLE
            p1.velocity.x = 0

        for f in game.fighters:
            if not f.grounded:
                f.velocity.y += 0.6
            f.position.x += f.velocity.x
            f.position.y += f.velocity.y

            if f.position.y > 550:
                f.position.y = 550
                f.velocity.y = 0
                f.grounded = True

        game.frame = frame

        renderer.render(game)

        events = renderer.process_events()
        if renderer.should_close:
            break

        time.sleep(1/60)

    renderer.close()
    print("Test complete!")
