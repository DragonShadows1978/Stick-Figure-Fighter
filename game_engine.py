"""Stick Figure Fighter - Core Game Engine"""
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable, Tuple
from enum import Enum, auto
import numpy as np

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from characters import CharacterType


@dataclass
class GameConfig:
    """Global game configuration."""

    screen_width: int = 1280
    screen_height: int = 720
    target_fps: int = 60

    gravity: float = 0.6
    terminal_velocity: float = 18.0
    friction: float = 0.85
    air_friction: float = 0.95

    base_knockback: float = 4.0
    knockback_scaling: float = 0.12
    hitstun_multiplier: float = 0.4

    stock_count: int = 3

    blast_zone_left: float = -200
    blast_zone_right: float = 1480
    blast_zone_top: float = -200
    blast_zone_bottom: float = 920

    @property
    def frame_time(self) -> float:
        """Time per frame in seconds."""
        return 1.0 / self.target_fps

CONFIG = GameConfig()

FOOT_OFFSET = 40.0


class FighterState(Enum):
    """States a fighter can be in."""
    IDLE = auto()
    WALKING = auto()
    RUNNING = auto()
    JUMPING = auto()
    FALLING = auto()
    ATTACKING = auto()
    HITSTUN = auto()
    SHIELDING = auto()
    GRABBING = auto()
    GRABBED = auto()
    LEDGE = auto()
    SPECIAL = auto()
    DODGE = auto()
    LANDING = auto()
    CROUCH = auto()
    DODGING = auto()
    SHIELD_STUN = auto()
    COUNTER = auto()
    REFLECTING = auto()
    ENTERING = auto()


# Prior art — SFF GameLoop (2026) attack states, PS5 P1 (2026) carry during these states.
_ATTACK_STATES = (FighterState.ATTACKING, FighterState.SPECIAL, FighterState.COUNTER, FighterState.REFLECTING)


class AttackType(Enum):
    """Types of attacks."""
    NONE = auto()
    JAB = auto()
    FORWARD_TILT = auto()
    UP_TILT = auto()
    DOWN_TILT = auto()
    FORWARD_SMASH = auto()
    UP_SMASH = auto()
    DOWN_SMASH = auto()
    NEUTRAL_AIR = auto()
    FORWARD_AIR = auto()
    BACK_AIR = auto()
    UP_AIR = auto()
    DOWN_AIR = auto()
    NEUTRAL_SPECIAL = auto()
    SIDE_SPECIAL = auto()
    UP_SPECIAL = auto()
    DOWN_SPECIAL = auto()
    GRAB = auto()
    THROW_FORWARD = auto()
    THROW_BACK = auto()
    THROW_UP = auto()
    THROW_DOWN = auto()


class InputAction(Enum):
    """Abstract input actions."""
    NONE = auto()
    LEFT = auto()
    RIGHT = auto()
    UP = auto()
    DOWN = auto()
    JUMP = auto()
    ATTACK = auto()
    SPECIAL = auto()
    SHIELD = auto()
    GRAB = auto()


class DodgeType(Enum):
    """Types of dodge moves."""
    SPOT_DODGE = auto()
    ROLL_FORWARD = auto()
    ROLL_BACKWARD = auto()
    AIR_DODGE = auto()


@dataclass
class Vector2:
    """2D vector for positions and velocities."""
    x: float = 0.0
    y: float = 0.0

    def __add__(self, other: 'Vector2') -> 'Vector2':
        return Vector2(self.x + other.x, self.y + other.y)

    def __sub__(self, other: 'Vector2') -> 'Vector2':
        return Vector2(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar: float) -> 'Vector2':
        return Vector2(self.x * scalar, self.y * scalar)

    def __rmul__(self, scalar: float) -> 'Vector2':
        return self * scalar

    def magnitude(self) -> float:
        return np.sqrt(self.x ** 2 + self.y ** 2)

    def normalized(self) -> 'Vector2':
        mag = self.magnitude()
        if mag == 0:
            return Vector2(0, 0)
        return Vector2(self.x / mag, self.y / mag)

    def copy(self) -> 'Vector2':
        return Vector2(self.x, self.y)

    def to_tuple(self) -> Tuple[float, float]:
        return (self.x, self.y)


@dataclass
class AABB:
    """Axis-Aligned Bounding Box for collision detection."""
    x: float
    y: float
    width: float
    height: float

    @property
    def left(self) -> float:
        return self.x

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def top(self) -> float:
        return self.y

    @property
    def bottom(self) -> float:
        return self.y + self.height

    @property
    def center(self) -> Vector2:
        return Vector2(self.x + self.width / 2, self.y + self.height / 2)

    def intersects(self, other: 'AABB') -> bool:
        """Check if this AABB intersects with another."""
        return (self.left < other.right and
                self.right > other.left and
                self.top < other.bottom and
                self.bottom > other.top)

    def contains_point(self, x: float, y: float) -> bool:
        """Check if a point is inside this AABB."""
        return (self.left <= x <= self.right and
                self.top <= y <= self.bottom)


@dataclass
class Hitbox:
    """Hitbox for attack collision detection."""
    offset: Vector2
    width: float
    height: float
    damage: float
    knockback_base: float
    knockback_scaling: float
    angle: float
    active_frames: Tuple[int, int]

    def get_aabb(self, fighter_pos: Vector2, facing_right: bool) -> AABB:
        """Get the AABB for this hitbox given fighter position and facing."""
        x_offset = self.offset.x if facing_right else -self.offset.x - self.width
        return AABB(
            x=fighter_pos.x + x_offset,
            y=fighter_pos.y + self.offset.y,
            width=self.width,
            height=self.height
        )


@dataclass
class Hurtbox:
    """Hurtbox (vulnerable area) of a fighter."""
    offset: Vector2
    width: float
    height: float

    def get_aabb(self, fighter_pos: Vector2) -> AABB:
        """Get the AABB for this hurtbox given fighter position."""
        return AABB(
            x=fighter_pos.x + self.offset.x,
            y=fighter_pos.y + self.offset.y,
            width=self.width,
            height=self.height
        )


@dataclass
class AttackData:
    """Data for a single attack move."""
    attack_type: AttackType
    total_frames: int
    hitboxes: List[Hitbox]
    startup_frames: int
    recovery_frames: int
    landing_lag: int = 0
    spawns_projectile: bool = False
    super_armor: bool = False
    is_counter: bool = False
    is_reflector: bool = False


@dataclass
class Projectile:
    """A projectile in the game world."""
    owner_id: int
    position: Vector2
    velocity: Vector2
    hitbox: Hitbox
    lifetime: int
    active: bool = True
    has_gravity: bool = False
    reflected: bool = False

    width: float = 20.0
    height: float = 20.0
    color: Tuple[int, int, int] = (255, 200, 50)

    def get_aabb(self) -> AABB:
        """Get collision box at current position."""
        return AABB(
            x=self.position.x - self.width / 2,
            y=self.position.y - self.height / 2,
            width=self.width,
            height=self.height
        )

    def update(self, gravity: float = 0.0):
        """Update projectile for one frame."""
        if self.has_gravity:
            self.velocity.y += gravity * 0.5

        self.position = self.position + self.velocity
        self.lifetime -= 1

        if self.lifetime <= 0:
            self.active = False

    def reflect(self):
        """Reflect this projectile (reverses direction and ownership)."""
        self.velocity.x = -self.velocity.x
        self.velocity.y = -self.velocity.y * 0.5
        self.reflected = True

        self.hitbox.damage *= 1.25


@dataclass
class Platform:
    """A platform in the stage."""
    x: float
    y: float
    width: float
    height: float = 10
    passthrough: bool = True
    contact_offset: float = 5.0

    def get_aabb(self) -> AABB:
        return AABB(self.x, self.y, self.width, self.height)

    @property
    def surface_y(self) -> float:
        """Y position of the top surface."""
        return self.y

    # Prior art — SFF landing (2026), Ericson (2005) AABB intervals. PS4 shares contact across states.
    # Unverified — lead to check "Ericson Real-Time Collision Detection AABB overlap".
    @property
    def standing_y(self) -> float:
        return self.surface_y - FOOT_OFFSET

    def overlaps_x(self, hurtbox: AABB) -> bool:
        return hurtbox.right >= self.x and hurtbox.left <= self.x + self.width

    @property
    def contact_zone_y(self) -> float:
        """Y position of the contact detection zone (OGC offset volume)."""
        return self.y - self.contact_offset


@dataclass
class ParallaxLayer:
    """A parallax background layer."""
    depth: float
    elements: List[Dict]
    color: Tuple[int, int, int] = (50, 50, 60)


@dataclass
class Stage:
    """A stage definition."""
    name: str
    platforms: List[Platform]
    main_platform: Platform
    blast_zones: Dict[str, float]
    spawn_points: List[Vector2]
    parallax_layers: List[ParallaxLayer] = field(default_factory=list)

    @staticmethod
    def create_basic() -> 'Stage':
        """Create a basic Battlefield-style stage."""
        main = Platform(
            x=240, y=550, width=800, height=50, passthrough=False, contact_offset=5.0
        )
        left_plat = Platform(x=300, y=420, width=180, passthrough=True, contact_offset=5.0)
        right_plat = Platform(x=780, y=420, width=180, passthrough=True, contact_offset=5.0)
        top_plat = Platform(x=500, y=290, width=280, passthrough=True, contact_offset=5.0)

        far_layer = ParallaxLayer(
            depth=0.9,
            color=(30, 35, 50),
            elements=[

                {'type': 'triangle', 'x': 100, 'y': 600, 'width': 400, 'height': 250},
                {'type': 'triangle', 'x': 400, 'y': 600, 'width': 350, 'height': 200},
                {'type': 'triangle', 'x': 650, 'y': 600, 'width': 450, 'height': 280},
                {'type': 'triangle', 'x': 950, 'y': 600, 'width': 380, 'height': 220},
            ]
        )

        mid_layer = ParallaxLayer(
            depth=0.6,
            color=(40, 50, 45),
            elements=[

                {'type': 'rect', 'x': 50, 'y': 480, 'width': 30, 'height': 120},
                {'type': 'rect', 'x': 150, 'y': 450, 'width': 40, 'height': 150},
                {'type': 'rect', 'x': 280, 'y': 470, 'width': 35, 'height': 130},
                {'type': 'rect', 'x': 900, 'y': 460, 'width': 35, 'height': 140},
                {'type': 'rect', 'x': 1050, 'y': 480, 'width': 40, 'height': 120},
                {'type': 'rect', 'x': 1180, 'y': 440, 'width': 45, 'height': 160},
            ]
        )

        near_layer = ParallaxLayer(
            depth=0.3,
            color=(50, 60, 55),
            elements=[

                {'type': 'circle', 'x': -20, 'y': 580, 'radius': 25},
                {'type': 'circle', 'x': 1300, 'y': 570, 'radius': 30},
                {'type': 'rect', 'x': -50, 'y': 550, 'width': 60, 'height': 100},
                {'type': 'rect', 'x': 1260, 'y': 540, 'width': 70, 'height': 110},
            ]
        )

        return Stage(
            name="Battlefield",
            platforms=[left_plat, right_plat, top_plat],
            main_platform=main,
            blast_zones={
                'left': CONFIG.blast_zone_left,
                'right': CONFIG.blast_zone_right,
                'top': CONFIG.blast_zone_top,
                'bottom': CONFIG.blast_zone_bottom
            },
            spawn_points=[
                Vector2(480, 500),
                Vector2(800, 500)
            ],
            parallax_layers=[far_layer, mid_layer, near_layer]
        )

    @staticmethod
    def create_final_destination() -> 'Stage':
        """Create a Final Destination-style stage (flat, no platforms)."""
        main = Platform(
            x=200, y=550, width=880, height=50, passthrough=False, contact_offset=5.0
        )

        star_layer = ParallaxLayer(
            depth=0.95,
            color=(255, 255, 255),
            elements=[

                {'type': 'circle', 'x': 50, 'y': 100, 'radius': 2},
                {'type': 'circle', 'x': 200, 'y': 80, 'radius': 1},
                {'type': 'circle', 'x': 350, 'y': 150, 'radius': 2},
                {'type': 'circle', 'x': 500, 'y': 50, 'radius': 1},
                {'type': 'circle', 'x': 650, 'y': 120, 'radius': 2},
                {'type': 'circle', 'x': 800, 'y': 60, 'radius': 1},
                {'type': 'circle', 'x': 950, 'y': 140, 'radius': 2},
                {'type': 'circle', 'x': 1100, 'y': 90, 'radius': 1},
                {'type': 'circle', 'x': 1200, 'y': 180, 'radius': 2},
                {'type': 'circle', 'x': 100, 'y': 250, 'radius': 1},
                {'type': 'circle', 'x': 300, 'y': 300, 'radius': 2},
                {'type': 'circle', 'x': 600, 'y': 220, 'radius': 1},
                {'type': 'circle', 'x': 900, 'y': 280, 'radius': 2},
                {'type': 'circle', 'x': 1150, 'y': 350, 'radius': 1},
            ]
        )

        nebula_layer = ParallaxLayer(
            depth=0.7,
            color=(60, 40, 80),
            elements=[
                {'type': 'circle', 'x': 200, 'y': 300, 'radius': 80},
                {'type': 'circle', 'x': 800, 'y': 200, 'radius': 100},
                {'type': 'circle', 'x': 1100, 'y': 350, 'radius': 70},
            ]
        )

        debris_layer = ParallaxLayer(
            depth=0.4,
            color=(70, 70, 80),
            elements=[
                {'type': 'rect', 'x': -30, 'y': 400, 'width': 40, 'height': 20},
                {'type': 'rect', 'x': 1280, 'y': 380, 'width': 35, 'height': 25},
                {'type': 'circle', 'x': -50, 'y': 300, 'radius': 15},
                {'type': 'circle', 'x': 1320, 'y': 280, 'radius': 12},
            ]
        )

        return Stage(
            name="Final Destination",
            platforms=[],
            main_platform=main,
            blast_zones={
                'left': CONFIG.blast_zone_left,
                'right': CONFIG.blast_zone_right,
                'top': CONFIG.blast_zone_top,
                'bottom': CONFIG.blast_zone_bottom
            },
            spawn_points=[
                Vector2(440, 500),
                Vector2(840, 500)
            ],
            parallax_layers=[star_layer, nebula_layer, debris_layer]
        )


@dataclass
class InputState:
    """Current state of inputs for a player."""
    left: bool = False
    right: bool = False
    up: bool = False
    down: bool = False
    jump: bool = False
    attack: bool = False
    special: bool = False
    shield: bool = False
    grab: bool = False

    _prev_jump: bool = False
    _prev_attack: bool = False
    _prev_special: bool = False
    _prev_shield: bool = False
    _prev_grab: bool = False

    @property
    def jump_pressed(self) -> bool:
        """True only on the frame jump was first pressed."""
        return self.jump and not self._prev_jump

    @property
    def attack_pressed(self) -> bool:
        return self.attack and not self._prev_attack

    @property
    def special_pressed(self) -> bool:
        return self.special and not self._prev_special

    @property
    def shield_pressed(self) -> bool:
        return self.shield and not self._prev_shield

    @property
    def grab_pressed(self) -> bool:
        return self.grab and not self._prev_grab

    def update_prev(self):
        """Call at end of frame to update previous state."""
        self._prev_jump = self.jump
        self._prev_attack = self.attack
        self._prev_special = self.special
        self._prev_shield = self.shield
        self._prev_grab = self.grab

    def clear(self):
        """Clear all inputs."""
        self.left = False
        self.right = False
        self.up = False
        self.down = False
        self.jump = False
        self.attack = False
        self.special = False
        self.shield = False
        self.grab = False


@dataclass
class FighterStats:
    """Base stats for a fighter type."""
    name: str
    walk_speed: float = 3.0
    run_speed: float = 6.0
    air_speed: float = 4.0
    jump_force: float = 14.0
    double_jump_force: float = 12.0
    weight: float = 100.0
    fall_speed: float = 0.6
    fast_fall_speed: float = 1.2

    width: float = 50
    height: float = 80

    character_type: Optional[str] = None


class Fighter:
    """A fighter in the game."""

    def __init__(self, player_id: int, stats: FighterStats, spawn_pos: Vector2,
                 color: Optional[Tuple[int, int, int]] = None):
        self.player_id = player_id
        self.stats = stats

        self.position = spawn_pos.copy()
        self.velocity = Vector2(0, 0)
        self.facing_right = player_id == 0

        self.state = FighterState.IDLE
        self.state_frame = 0
        self.grounded = True
        self.can_double_jump = True

        self.damage_percent = 0.0
        self.stocks = CONFIG.stock_count
        self.current_attack: Optional[AttackData] = None
        self.attack_frame = 0

        self.hitstun_frames = 0
        self.knockback_vector = Vector2(0, 0)

        self.shield_health = 100.0
        self.shield_stun = 0
        self.shield_regen_delay = 0
        self.shield_broken = False

        self.invincible_frames = 0

        self.air_dodge_available = True
        self.dodge_type: Optional['DodgeType'] = None
        self.dodge_frames_remaining = 0
        self.dodge_velocity = 0.0

        self.counter_active = False
        self.counter_window_frames = 0
        self.counter_success = False

        self.reflector_active = False

        self.super_armor_active = False

        self.input = InputState()

        self.hurtbox = Hurtbox(
            offset=Vector2(-stats.width / 2, -stats.height),
            width=stats.width,
            height=stats.height
        )

        self.active_hitboxes: List[Hitbox] = []

        if color is not None:
            self.color = color
        else:
            self.color = (255, 100, 100) if player_id == 0 else (100, 100, 255)

        self._attack_data: Optional[Dict[AttackType, AttackData]] = None

    def get_hurtbox_aabb(self) -> AABB:
        """Get the current hurtbox as an AABB."""
        return self.hurtbox.get_aabb(self.position)

    def get_attack_data(self, attack_type: AttackType) -> Optional[AttackData]:
        """Get attack data for this fighter's character."""

        if self._attack_data is None and self.stats.character_type:
            try:
                from characters import get_character_attacks, CharacterType
                char_type = CharacterType[self.stats.character_type]
                self._attack_data = get_character_attacks(char_type)
            except (ImportError, KeyError):
                self._attack_data = {}

        if self._attack_data and attack_type in self._attack_data:
            return self._attack_data[attack_type]
        return None

    def get_active_hitbox_aabbs(self) -> List[AABB]:
        """Get AABBs for all currently active hitboxes."""
        return [hb.get_aabb(self.position, self.facing_right)
                for hb in self.active_hitboxes]

    def apply_knockback(self, knockback: Vector2, damage: float):
        """Apply knockback to this fighter."""
        if self.invincible_frames > 0:
            return

        self.damage_percent += damage

        kb_multiplier = 1.0 + (self.damage_percent * CONFIG.knockback_scaling)

        weight_mult = 200.0 / (self.stats.weight + 100)

        scaled_kb = knockback * kb_multiplier * weight_mult
        self.knockback_vector = scaled_kb
        self.velocity = scaled_kb.copy()

        self.hitstun_frames = int(scaled_kb.magnitude() * CONFIG.hitstun_multiplier)
        self.state = FighterState.HITSTUN
        self.state_frame = 0
        self.grounded = False

        self.current_attack = None
        self.active_hitboxes = []

    def respawn(self, spawn_pos: Vector2):
        """Respawn the fighter after losing a stock."""
        self.stocks -= 1
        self.position = spawn_pos.copy()
        self.velocity = Vector2(0, 0)
        self.damage_percent = 0.0
        self.state = FighterState.FALLING
        self.state_frame = 0
        self.grounded = False
        self.can_double_jump = True
        self.hitstun_frames = 0
        self.invincible_frames = 120
        self.current_attack = None
        self.active_hitboxes = []

    def is_dead(self) -> bool:
        """Check if fighter has been knocked out."""
        return self.stocks <= 0


class GameState:
    """Complete game state for a match."""

    def __init__(self, stage: Stage, fighter_stats: List[FighterStats],
                 fighter_colors: Optional[List[Optional[Tuple[int, int, int]]]] = None,
                 time_limit: int = 0):
        self.stage = stage
        self.fighters: List[Fighter] = []
        self.projectiles: List[Projectile] = []
        self.frame = 0
        self.match_over = False
        self.winner: Optional[int] = None

        self.time_limit = time_limit
        self.time_remaining = time_limit

        self.combo_counts = [0, 0]
        self.combo_timers = [0, 0]
        self.max_combos = [0, 0]

        self.paused = False

        self.hit_freeze_frames = 0

        self.damage_anim_frames = [0, 0]
        self.damage_anim_amount = [0.0, 0.0]
        self.last_damage = [0.0, 0.0]

        for i, stats in enumerate(fighter_stats):
            spawn_pos = stage.spawn_points[i % len(stage.spawn_points)]
            color = None
            if fighter_colors and i < len(fighter_colors):
                color = fighter_colors[i]
            fighter = Fighter(player_id=i, stats=stats, spawn_pos=spawn_pos, color=color)
            # Prior art — SFF landing height (2026), PS4 initial placement.
            fighter.position.y = stage.main_platform.standing_y
            self.fighters.append(fighter)

    def add_projectile(self, projectile: Projectile):
        """Add a projectile to the game."""
        self.projectiles.append(projectile)

    def remove_inactive_projectiles(self):
        """Remove all inactive projectiles."""
        self.projectiles = [p for p in self.projectiles if p.active]

    def register_hit(self, attacker_id: int, defender_id: int):
        """Register a successful hit for combo tracking."""

        self.combo_counts[attacker_id] += 1
        self.combo_timers[attacker_id] = 0

        if self.combo_counts[attacker_id] > self.max_combos[attacker_id]:
            self.max_combos[attacker_id] = self.combo_counts[attacker_id]

        self.combo_counts[defender_id] = 0

    def update_combos(self):
        """Update combo timers and drop combos that have expired."""
        COMBO_WINDOW = 45

        for i in range(len(self.combo_timers)):
            if self.combo_counts[i] > 0:
                self.combo_timers[i] += 1
                if self.combo_timers[i] > COMBO_WINDOW:

                    self.combo_counts[i] = 0
                    self.combo_timers[i] = 0

    def update_timer(self):
        """Update match timer. Returns True if time is up."""
        if self.time_limit > 0 and self.time_remaining > 0:
            self.time_remaining -= 1
            if self.time_remaining <= 0:
                return True
        return False

    def get_time_display(self) -> str:
        """Get formatted time remaining for display."""
        if self.time_limit == 0:
            return ""
        seconds = max(0, self.time_remaining) // 60
        return f"{seconds // 60}:{seconds % 60:02d}"

    def update_damage_animations(self):
        """Update damage percentage animations (Cycle 19)."""
        ANIM_DURATION = 20

        for i, fighter in enumerate(self.fighters):
            current_damage = fighter.damage_percent

            if current_damage > self.last_damage[i]:
                damage_taken = current_damage - self.last_damage[i]
                self.damage_anim_frames[i] = ANIM_DURATION
                self.damage_anim_amount[i] = damage_taken

            if self.damage_anim_frames[i] > 0:
                self.damage_anim_frames[i] -= 1

            self.last_damage[i] = current_damage

    def determine_time_up_winner(self):
        """Determine winner when time runs out based on stocks and damage."""
        p1 = self.fighters[0]
        p2 = self.fighters[1]

        if p1.stocks > p2.stocks:
            self.winner = 0
        elif p2.stocks > p1.stocks:
            self.winner = 1

        elif p1.damage_percent < p2.damage_percent:
            self.winner = 0
        elif p2.damage_percent < p1.damage_percent:
            self.winner = 1
        else:

            self.winner = None

        self.match_over = True

    def is_in_blast_zone(self, pos: Vector2) -> bool:
        """Check if a position is outside the blast zones."""
        bz = self.stage.blast_zones
        return (pos.x < bz['left'] or
                pos.x > bz['right'] or
                pos.y < bz['top'] or
                pos.y > bz['bottom'])

    def apply_hit_freeze(self, knockback_magnitude: float, damage: float):
        """Cycle 14: Apply hit freeze effect on significant hits."""

        if knockback_magnitude < 8 and damage < 10:
            return

        impact = max(knockback_magnitude / 5, damage / 8)
        freeze_frames = min(5, max(2, int(impact)))

        if freeze_frames > self.hit_freeze_frames:
            self.hit_freeze_frames = freeze_frames

    def get_spawn_point(self, player_id: int) -> Vector2:
        """Get spawn point for a player."""
        return self.stage.spawn_points[player_id % len(self.stage.spawn_points)]

    def check_match_over(self):
        """Check if the match is over."""
        alive_players = [f for f in self.fighters if not f.is_dead()]
        if len(alive_players) <= 1:
            self.match_over = True
            if alive_players:
                self.winner = alive_players[0].player_id


class GameLoop:
    """Main game loop with fixed timestep simulation."""

    def __init__(self, game_state: GameState, headless: bool = False):
        self.state = game_state
        self.headless = headless
        self.running = False

        self.on_frame_update: Optional[Callable[[GameState], None]] = None
        self.on_render: Optional[Callable[[GameState], None]] = None
        self.on_match_end: Optional[Callable[[GameState], None]] = None

        self.on_hit: Optional[Callable] = None

        self.on_projectile_hit: Optional[Callable] = None

        self.on_reflect: Optional[Callable] = None

        self.on_land: Optional[Callable] = None

        self.on_dodge: Optional[Callable] = None

        self.frame_time = CONFIG.frame_time
        self.accumulator = 0.0
        self.last_time = 0.0

        self.render_skip = 1
        self.frames_since_render = 0

    def step(self) -> bool:
        """Run a single simulation frame."""
        if self.state.match_over:
            return False

        if self.state.paused:
            return True

        if self.state.hit_freeze_frames > 0:
            self.state.hit_freeze_frames -= 1

            for fighter in self.state.fighters:
                fighter.input.update_prev()
            return True

        for fighter in self.state.fighters:
            self._update_fighter(fighter)

        self._update_projectiles()

        self._check_knockouts()

        self._process_combat()
        self._process_projectile_combat()

        self.state.remove_inactive_projectiles()

        self.state.update_combos()

        self.state.update_damage_animations()

        if self.state.update_timer():

            self.state.determine_time_up_winner()
            return False

        self.state.check_match_over()

        self.state.frame += 1

        for fighter in self.state.fighters:
            fighter.input.update_prev()

        return not self.state.match_over

    def _update_projectiles(self):
        """Update all active projectiles."""
        for projectile in self.state.projectiles:
            if projectile.active:
                projectile.update(CONFIG.gravity)

                if self.state.is_in_blast_zone(projectile.position):
                    projectile.active = False

    def _update_fighter(self, fighter: Fighter):
        """Update a single fighter for one frame."""

        if fighter.invincible_frames > 0:
            fighter.invincible_frames -= 1

        if fighter.hitstun_frames > 0:
            fighter.hitstun_frames -= 1
            if fighter.hitstun_frames == 0:
                fighter.state = FighterState.FALLING if not fighter.grounded else FighterState.IDLE

        if fighter.shield_regen_delay > 0:
            fighter.shield_regen_delay -= 1
        elif fighter.state != FighterState.SHIELDING and fighter.shield_health < 100.0:
            fighter.shield_health = min(100.0, fighter.shield_health + 0.15)

        if fighter.shield_stun > 0:
            fighter.shield_stun -= 1
            if fighter.shield_stun == 0 and fighter.state == FighterState.SHIELD_STUN:
                fighter.shield_broken = False
                fighter.state = FighterState.IDLE if fighter.grounded else FighterState.FALLING

        if fighter.counter_window_frames > 0:
            fighter.counter_window_frames -= 1
            if fighter.counter_window_frames == 0:
                fighter.counter_active = False

        if fighter.dodge_frames_remaining > 0:
            fighter.dodge_frames_remaining -= 1
            if fighter.dodge_frames_remaining == 0:
                fighter.invincible_frames = 0
                fighter.state = FighterState.IDLE if fighter.grounded else FighterState.FALLING

        if fighter.grounded and not fighter.air_dodge_available:
            fighter.air_dodge_available = True

        # Prior art — SFF _update_normal (2026) friction, PS5 P1 (2026) attack carry.
        # PSF (2023) Enum identity, unverified — lead to check "Python Enum members identity".
        state = fighter.state
        if fighter.grounded and fighter.velocity.x and state in _ATTACK_STATES:
            attack = fighter.current_attack
            if attack is not None and attack.attack_type is not AttackType.SIDE_SPECIAL:
                fighter.velocity.x = self._ground_speed(fighter.velocity.x)

        if state is FighterState.ATTACKING:
            self._update_attack(fighter)
        elif state is FighterState.SPECIAL:
            self._update_special(fighter)
        elif state is FighterState.HITSTUN:
            self._update_hitstun(fighter)
        elif state is FighterState.SHIELDING:
            self._update_shielding(fighter)
        elif state is FighterState.DODGING:
            self._update_dodge(fighter)
        elif state is FighterState.COUNTER:
            self._update_counter(fighter)
        elif state is FighterState.REFLECTING:
            self._update_reflector(fighter)
        elif state is not FighterState.SHIELD_STUN:
            self._update_normal(fighter)

        self._apply_physics(fighter)

        self._handle_platform_collision(fighter)

        fighter.state_frame += 1

    @staticmethod
    def _ground_speed(vx: float) -> float:
        vx *= CONFIG.friction
        return 0 if abs(vx) < 0.1 else vx

    def _update_normal(self, fighter: Fighter):
        """Update fighter in normal (non-hitstun) state."""
        inp = fighter.input
        previous_vx = fighter.velocity.x

        if inp.left and not inp.right:
            if fighter.grounded:
                fighter.velocity.x = -fighter.stats.walk_speed
                fighter.state = FighterState.WALKING
            else:
                fighter.velocity.x = max(
                    fighter.velocity.x - 0.3,
                    -fighter.stats.air_speed
                )
            fighter.facing_right = False
        elif inp.right and not inp.left:
            if fighter.grounded:
                fighter.velocity.x = fighter.stats.walk_speed
                fighter.state = FighterState.WALKING
            else:
                fighter.velocity.x = min(
                    fighter.velocity.x + 0.3,
                    fighter.stats.air_speed
                )
            fighter.facing_right = True
        elif fighter.grounded:
            fighter.velocity.x = self._ground_speed(previous_vx)
            if fighter.velocity.x == 0 and fighter.state == FighterState.WALKING:
                fighter.state = FighterState.IDLE

        if inp.jump_pressed:
            if fighter.grounded:
                fighter.velocity.y = -fighter.stats.jump_force
                fighter.grounded = False
                fighter.state = FighterState.JUMPING
            elif fighter.can_double_jump:
                fighter.velocity.y = -fighter.stats.double_jump_force
                fighter.can_double_jump = False
                fighter.state = FighterState.JUMPING

        if inp.down and not fighter.grounded and fighter.velocity.y > 0:
            fighter.velocity.y = max(fighter.velocity.y,
                                     fighter.stats.fast_fall_speed * 10)

        if inp.attack_pressed and fighter.state not in (FighterState.ATTACKING,):
            self._start_attack(fighter)

        if inp.special_pressed and fighter.state not in (FighterState.ATTACKING, FighterState.SPECIAL):
            self._start_special(fighter)

        if inp.shield and fighter.grounded and not fighter.shield_broken:
            if fighter.state not in (FighterState.SHIELDING, FighterState.DODGING,
                                     FighterState.ATTACKING, FighterState.SPECIAL):
                fighter.state = FighterState.SHIELDING
                fighter.state_frame = 0

        if inp.shield_pressed:
            if fighter.grounded:
                if inp.left or inp.right:

                    self._start_dodge(fighter, DodgeType.ROLL_BACKWARD if inp.left == fighter.facing_right else DodgeType.ROLL_FORWARD)
                elif inp.down and fighter.state == FighterState.SHIELDING:

                    self._start_dodge(fighter, DodgeType.SPOT_DODGE)
            else:

                if fighter.air_dodge_available:
                    self._start_dodge(fighter, DodgeType.AIR_DODGE)

        if (fighter.grounded and previous_vx and inp.left != inp.right
                and fighter.state in _ATTACK_STATES
                and fighter.current_attack.attack_type is not AttackType.SIDE_SPECIAL):
            fighter.velocity.x = self._ground_speed(previous_vx)

    def _update_hitstun(self, fighter: Fighter):
        """Update fighter in hitstun state."""

        if fighter.input.left:
            fighter.velocity.x -= 0.1
        elif fighter.input.right:
            fighter.velocity.x += 0.1

    def _update_attack(self, fighter: Fighter):
        """Update fighter during attack animation."""
        fighter.attack_frame += 1
        attack = fighter.current_attack

        if attack is None:
            fighter.state = FighterState.IDLE if fighter.grounded else FighterState.FALLING
            return

        fighter.active_hitboxes = []
        for hitbox in attack.hitboxes:
            start, end = hitbox.active_frames
            if start <= fighter.attack_frame <= end:
                fighter.active_hitboxes.append(hitbox)

        if fighter.attack_frame >= attack.total_frames:
            fighter.current_attack = None
            fighter.active_hitboxes = []
            fighter.state = FighterState.IDLE if fighter.grounded else FighterState.FALLING

    def _update_special(self, fighter: Fighter):
        """Update fighter during special move animation."""
        fighter.attack_frame += 1
        attack = fighter.current_attack

        if attack is None:
            fighter.state = FighterState.IDLE if fighter.grounded else FighterState.FALLING
            return

        fighter.active_hitboxes = []
        for hitbox in attack.hitboxes:
            start, end = hitbox.active_frames
            if start <= fighter.attack_frame <= end:
                fighter.active_hitboxes.append(hitbox)

        if fighter.attack_frame >= attack.total_frames:
            fighter.current_attack = None
            fighter.active_hitboxes = []
            fighter.super_armor_active = False
            fighter.counter_active = False
            fighter.reflector_active = False
            fighter.state = FighterState.IDLE if fighter.grounded else FighterState.FALLING

    def _update_shielding(self, fighter: Fighter):
        """Update fighter while shielding."""
        inp = fighter.input

        fighter.shield_health -= 0.1

        if fighter.shield_health <= 0:
            fighter.shield_health = 0
            fighter.shield_broken = True
            fighter.shield_stun = 180
            fighter.state = FighterState.SHIELD_STUN
            fighter.state_frame = 0
            return

        if not inp.shield:
            fighter.state = FighterState.IDLE
            fighter.shield_regen_delay = 60

        if inp.down:
            self._start_dodge(fighter, DodgeType.SPOT_DODGE)
        elif inp.left:
            self._start_dodge(fighter, DodgeType.ROLL_BACKWARD if fighter.facing_right else DodgeType.ROLL_FORWARD)
        elif inp.right:
            self._start_dodge(fighter, DodgeType.ROLL_FORWARD if fighter.facing_right else DodgeType.ROLL_BACKWARD)

    def _update_dodge(self, fighter: Fighter):
        """Update fighter during dodge animation."""

        if fighter.dodge_type in (DodgeType.ROLL_FORWARD, DodgeType.ROLL_BACKWARD):
            direction = 1 if fighter.dodge_type == DodgeType.ROLL_FORWARD else -1
            if not fighter.facing_right:
                direction = -direction
            fighter.velocity.x = direction * fighter.stats.run_speed * 0.8

        if fighter.dodge_type == DodgeType.AIR_DODGE:
            inp = fighter.input
            if inp.left:
                fighter.velocity.x = -fighter.stats.air_speed * 0.5
            elif inp.right:
                fighter.velocity.x = fighter.stats.air_speed * 0.5
            if inp.up:
                fighter.velocity.y = -fighter.stats.air_speed * 0.5
            elif inp.down:
                fighter.velocity.y = fighter.stats.air_speed * 0.5

    def _update_counter(self, fighter: Fighter):
        """Update fighter during counter stance."""
        fighter.attack_frame += 1
        attack = fighter.current_attack

        if attack is None:
            fighter.counter_active = False
            fighter.state = FighterState.IDLE if fighter.grounded else FighterState.FALLING
            return

        if fighter.counter_success:

            fighter.active_hitboxes = []
            for hitbox in attack.hitboxes:
                start, end = hitbox.active_frames
                if start <= fighter.attack_frame <= end:
                    fighter.active_hitboxes.append(hitbox)

        if fighter.attack_frame >= attack.total_frames:
            fighter.current_attack = None
            fighter.active_hitboxes = []
            fighter.counter_active = False
            fighter.counter_success = False
            fighter.state = FighterState.IDLE if fighter.grounded else FighterState.FALLING

    def _update_reflector(self, fighter: Fighter):
        """Update fighter during reflector active frames."""
        fighter.attack_frame += 1
        attack = fighter.current_attack

        if attack is None:
            fighter.reflector_active = False
            fighter.state = FighterState.IDLE if fighter.grounded else FighterState.FALLING
            return

        fighter.active_hitboxes = []
        for hitbox in attack.hitboxes:
            start, end = hitbox.active_frames
            if start <= fighter.attack_frame <= end:
                fighter.active_hitboxes.append(hitbox)
                fighter.reflector_active = True
            else:
                fighter.reflector_active = False

        if fighter.attack_frame >= attack.total_frames:
            fighter.current_attack = None
            fighter.active_hitboxes = []
            fighter.reflector_active = False
            fighter.state = FighterState.IDLE if fighter.grounded else FighterState.FALLING

    def _start_dodge(self, fighter: Fighter, dodge_type: 'DodgeType'):
        """Start a dodge move."""
        fighter.dodge_type = dodge_type
        fighter.state = FighterState.DODGING
        fighter.state_frame = 0

        if dodge_type == DodgeType.SPOT_DODGE:
            fighter.dodge_frames_remaining = 20
            fighter.invincible_frames = 15
        elif dodge_type in (DodgeType.ROLL_FORWARD, DodgeType.ROLL_BACKWARD):
            fighter.dodge_frames_remaining = 30
            fighter.invincible_frames = 20
        elif dodge_type == DodgeType.AIR_DODGE:
            fighter.dodge_frames_remaining = 25
            fighter.invincible_frames = 18
            fighter.air_dodge_available = False

        if self.on_dodge:
            self.on_dodge(fighter, dodge_type)

    def _start_attack(self, fighter: Fighter):
        """Start an attack based on current input and state."""
        inp = fighter.input

        if fighter.grounded:
            if inp.up:
                attack_type = AttackType.UP_TILT
            elif inp.down:
                attack_type = AttackType.DOWN_TILT
            elif inp.left or inp.right:
                attack_type = AttackType.FORWARD_TILT
            else:
                attack_type = AttackType.JAB
        else:
            if inp.up:
                attack_type = AttackType.UP_AIR
            elif inp.down:
                attack_type = AttackType.DOWN_AIR
            elif (inp.left and fighter.facing_right) or (inp.right and not fighter.facing_right):
                attack_type = AttackType.BACK_AIR
            elif (inp.right and fighter.facing_right) or (inp.left and not fighter.facing_right):
                attack_type = AttackType.FORWARD_AIR
            else:
                attack_type = AttackType.NEUTRAL_AIR

        attack = fighter.get_attack_data(attack_type)
        if attack is None:
            attack = self._get_attack_data(attack_type)

        fighter.current_attack = attack
        fighter.attack_frame = 0
        fighter.state = FighterState.ATTACKING

    def _start_special(self, fighter: Fighter):
        """Start a special move based on current input."""
        inp = fighter.input

        if inp.up:
            attack_type = AttackType.UP_SPECIAL

            if not fighter.grounded:
                fighter.velocity.y = -fighter.stats.jump_force * 0.8
                fighter.can_double_jump = False
        elif inp.down:
            attack_type = AttackType.DOWN_SPECIAL
        elif inp.left or inp.right:
            attack_type = AttackType.SIDE_SPECIAL

            direction = -1 if inp.left else 1
            fighter.facing_right = direction > 0
            fighter.velocity.x = direction * fighter.stats.run_speed * 0.5
        else:
            attack_type = AttackType.NEUTRAL_SPECIAL

        attack = fighter.get_attack_data(attack_type)
        if attack is None:
            attack = self._get_attack_data(attack_type)

        fighter.current_attack = attack
        fighter.attack_frame = 0

        char_type = fighter.stats.character_type

        if char_type == "RUSH" and attack_type == AttackType.DOWN_SPECIAL:
            fighter.state = FighterState.COUNTER
            fighter.counter_active = True
            fighter.counter_window_frames = 15
            fighter.counter_success = False
            return

        if char_type == "FLEX" and attack_type == AttackType.DOWN_SPECIAL:
            fighter.state = FighterState.REFLECTING
            fighter.reflector_active = True
            return

        if char_type == "GRAB" and attack_type == AttackType.NEUTRAL_SPECIAL:
            fighter.super_armor_active = True
            fighter.state = FighterState.SPECIAL
            return

        if char_type == "ZONE" and attack_type == AttackType.NEUTRAL_SPECIAL:
            self._spawn_zone_projectile(fighter, "neutral")
            fighter.state = FighterState.SPECIAL
            return

        if char_type == "ZONE" and attack_type == AttackType.SIDE_SPECIAL:
            self._spawn_zone_projectile(fighter, "side")
            fighter.state = FighterState.SPECIAL
            return

        if char_type == "FLEX" and attack_type == AttackType.NEUTRAL_SPECIAL:
            self._spawn_flex_fireball(fighter)
            fighter.state = FighterState.SPECIAL
            return

        fighter.state = FighterState.SPECIAL

    def _spawn_zone_projectile(self, fighter: Fighter, proj_type: str):
        """Spawn a projectile for ZONE character."""
        direction = 1 if fighter.facing_right else -1

        if proj_type == "neutral":

            projectile = Projectile(
                owner_id=fighter.player_id,
                position=Vector2(
                    fighter.position.x + direction * 50,
                    fighter.position.y - 50
                ),
                velocity=Vector2(direction * 8, 0),
                hitbox=Hitbox(
                    offset=Vector2(0, 0),
                    width=25,
                    height=25,
                    damage=8.0,
                    knockback_base=4.0,
                    knockback_scaling=0.08,
                    angle=25,
                    active_frames=(0, 999)
                ),
                lifetime=120,
                has_gravity=False,
                width=25,
                height=25,
                color=(80, 180, 255)
            )
        else:

            projectile = Projectile(
                owner_id=fighter.player_id,
                position=Vector2(
                    fighter.position.x + direction * 60,
                    fighter.position.y - 50
                ),
                velocity=Vector2(direction * 12, 0),
                hitbox=Hitbox(
                    offset=Vector2(0, 0),
                    width=40,
                    height=15,
                    damage=10.0,
                    knockback_base=4.5,
                    knockback_scaling=0.08,
                    angle=20,
                    active_frames=(0, 999)
                ),
                lifetime=90,
                has_gravity=False,
                width=40,
                height=15,
                color=(100, 200, 255)
            )

        self.state.add_projectile(projectile)

    def _spawn_flex_fireball(self, fighter: Fighter):
        """Spawn a fireball for FLEX character."""
        direction = 1 if fighter.facing_right else -1

        projectile = Projectile(
            owner_id=fighter.player_id,
            position=Vector2(
                fighter.position.x + direction * 45,
                fighter.position.y - 50
            ),
            velocity=Vector2(direction * 6, -2),
            hitbox=Hitbox(
                offset=Vector2(0, 0),
                width=22,
                height=22,
                damage=6.0,
                knockback_base=3.0,
                knockback_scaling=0.05,
                angle=30,
                active_frames=(0, 999)
            ),
            lifetime=150,
            has_gravity=True,
            width=22,
            height=22,
            color=(255, 120, 50)
        )

        self.state.add_projectile(projectile)

    def _get_attack_data(self, attack_type: AttackType) -> AttackData:
        """Get attack data for an attack type (simplified)."""

        if attack_type == AttackType.JAB:
            return AttackData(
                attack_type=attack_type,
                total_frames=20,
                hitboxes=[Hitbox(
                    offset=Vector2(20, -50),
                    width=40,
                    height=30,
                    damage=3.0,
                    knockback_base=2.0,
                    knockback_scaling=0.05,
                    angle=45,
                    active_frames=(5, 8)
                )],
                startup_frames=5,
                recovery_frames=12
            )
        elif attack_type in (AttackType.FORWARD_TILT, AttackType.FORWARD_AIR):
            return AttackData(
                attack_type=attack_type,
                total_frames=30,
                hitboxes=[Hitbox(
                    offset=Vector2(25, -55),
                    width=55,
                    height=35,
                    damage=8.0,
                    knockback_base=4.0,
                    knockback_scaling=0.08,
                    angle=40,
                    active_frames=(8, 12)
                )],
                startup_frames=8,
                recovery_frames=18
            )
        elif attack_type in (AttackType.UP_TILT, AttackType.UP_AIR):
            return AttackData(
                attack_type=attack_type,
                total_frames=28,
                hitboxes=[Hitbox(
                    offset=Vector2(-20, -90),
                    width=60,
                    height=40,
                    damage=7.0,
                    knockback_base=5.0,
                    knockback_scaling=0.1,
                    angle=85,
                    active_frames=(6, 10)
                )],
                startup_frames=6,
                recovery_frames=18
            )
        elif attack_type in (AttackType.DOWN_TILT, AttackType.DOWN_AIR):
            return AttackData(
                attack_type=attack_type,
                total_frames=25,
                hitboxes=[Hitbox(
                    offset=Vector2(15, -20),
                    width=50,
                    height=25,
                    damage=6.0,
                    knockback_base=3.0,
                    knockback_scaling=0.06,
                    angle=80 if attack_type == AttackType.DOWN_TILT else 270,
                    active_frames=(7, 10)
                )],
                startup_frames=7,
                recovery_frames=15
            )
        elif attack_type == AttackType.BACK_AIR:
            return AttackData(
                attack_type=attack_type,
                total_frames=32,
                hitboxes=[Hitbox(
                    offset=Vector2(-30, -55),
                    width=50,
                    height=35,
                    damage=12.0,
                    knockback_base=6.0,
                    knockback_scaling=0.12,
                    angle=35,
                    active_frames=(10, 14)
                )],
                startup_frames=10,
                recovery_frames=18
            )
        elif attack_type == AttackType.NEUTRAL_AIR:
            return AttackData(
                attack_type=attack_type,
                total_frames=26,
                hitboxes=[Hitbox(
                    offset=Vector2(-25, -60),
                    width=70,
                    height=60,
                    damage=6.0,
                    knockback_base=3.5,
                    knockback_scaling=0.07,
                    angle=45,
                    active_frames=(5, 18)
                )],
                startup_frames=5,
                recovery_frames=8
            )
        else:

            return AttackData(
                attack_type=attack_type,
                total_frames=20,
                hitboxes=[Hitbox(
                    offset=Vector2(20, -50),
                    width=40,
                    height=30,
                    damage=5.0,
                    knockback_base=3.0,
                    knockback_scaling=0.06,
                    angle=45,
                    active_frames=(5, 10)
                )],
                startup_frames=5,
                recovery_frames=10
            )

    def _compute_safe_displacement(self, fighter: Fighter) -> float:
        """OGC-inspired displacement bound calculation."""
        if fighter.velocity.y <= 0:
            return fighter.velocity.y

        hurtbox = fighter.get_hurtbox_aabb()
        foot_y = hurtbox.bottom
        max_displacement = fighter.velocity.y

        platforms_to_check = [self.state.stage.main_platform] + self.state.stage.platforms

        for platform in platforms_to_check:
            if not platform.overlaps_x(hurtbox):
                continue

            if platform.passthrough and fighter.input.down:
                continue

            if platform.passthrough and foot_y > platform.surface_y:
                continue

            distance_to_contact = platform.contact_zone_y - foot_y

            if distance_to_contact >= 0 and distance_to_contact < max_displacement:
                max_displacement = distance_to_contact

        return max_displacement

    def _apply_physics(self, fighter: Fighter):
        """Apply physics (gravity, velocity) to fighter."""

        if not fighter.grounded:
            fighter.velocity.y += CONFIG.gravity
            fighter.velocity.y = min(fighter.velocity.y, CONFIG.terminal_velocity)

            fighter.velocity.x *= CONFIG.air_friction

        safe_y_displacement = self._compute_safe_displacement(fighter)

        fighter.position.x += fighter.velocity.x
        fighter.position.y += safe_y_displacement

    def _handle_platform_collision(self, fighter: Fighter):
        """Handle collision between fighter and platforms."""
        # Prior art — SFF PS4 (2026) landing guard and support, Aho, Sethi & Ullman (1986) loop motion.
        # Unverified — lead to check "Aho Sethi Ullman loop invariant code motion short circuit Boolean".
        check_landing = not (fighter.velocity.y <= 0)
        if not check_landing and not fighter.grounded:
            return

        hurtbox = fighter.get_hurtbox_aabb()
        stage = self.state.stage
        platforms = (stage.main_platform, *stage.platforms)
        if check_landing:
            for platform in platforms:
                self._check_platform_landing(fighter, platform, hurtbox)

        if fighter.grounded:
            for p in platforms:
                if fighter.position.y == p.standing_y and p.overlaps_x(hurtbox):
                    return
            fighter.grounded = False
            if fighter.state in (FighterState.IDLE, FighterState.WALKING,
                                 FighterState.RUNNING, FighterState.LANDING):
                fighter.state = FighterState.FALLING
                fighter.state_frame = 0

    def _check_platform_landing(self, fighter: Fighter, platform: Platform,
                                 hurtbox: AABB):
        """Check if fighter lands on a platform."""
        if fighter.velocity.y <= 0:
            return

        foot_y = hurtbox.bottom
        prev_foot_y = foot_y - fighter.velocity.y

        if platform.passthrough:
            if prev_foot_y >= platform.surface_y:
                return

            if fighter.input.down:
                return

        if not platform.overlaps_x(hurtbox):
            return

        contact_zone_y = platform.contact_zone_y
        if prev_foot_y <= contact_zone_y <= foot_y:
            fighter.position.y = platform.standing_y
            fighter.velocity.y = 0
            fighter.grounded = True
            fighter.can_double_jump = True

            if fighter.state in (FighterState.JUMPING, FighterState.FALLING):
                fighter.state = FighterState.LANDING
                fighter.state_frame = 0

                if self.on_land:
                    self.on_land(fighter, fighter.position.x, fighter.position.y)
            elif fighter.state == FighterState.LANDING and fighter.state_frame > 4:
                fighter.state = FighterState.IDLE

    def _check_knockouts(self):
        """Check if any fighters are in blast zones."""
        for fighter in self.state.fighters:
            if self.state.is_in_blast_zone(fighter.position):
                spawn = self.state.get_spawn_point(fighter.player_id)
                fighter.respawn(spawn)

    def _process_combat(self):
        """Process hitbox vs hurtbox collisions."""
        fighters = self.state.fighters

        for attacker in fighters:
            if not attacker.active_hitboxes:
                continue

            for hitbox in attacker.active_hitboxes:
                hitbox_aabb = hitbox.get_aabb(attacker.position, attacker.facing_right)

                for defender in fighters:
                    if defender == attacker:
                        continue
                    if defender.invincible_frames > 0:
                        continue
                    if defender.state == FighterState.HITSTUN:
                        continue

                    hurtbox_aabb = defender.get_hurtbox_aabb()

                    if hitbox_aabb.intersects(hurtbox_aabb):

                        if defender.state == FighterState.SHIELDING:

                            shield_damage = hitbox.damage * 1.5
                            defender.shield_health -= shield_damage
                            defender.shield_regen_delay = 90

                            defender.shield_stun = int(hitbox.damage * 0.5)

                            if defender.shield_health <= 0:
                                defender.shield_health = 0
                                defender.shield_broken = True
                                defender.shield_stun = 180
                                defender.state = FighterState.SHIELD_STUN
                                defender.state_frame = 0

                            attacker.active_hitboxes.remove(hitbox)
                            break

                        if defender.counter_active and defender.counter_window_frames > 0:

                            defender.counter_success = True
                            defender.counter_window_frames = 0

                            defender.facing_right = attacker.position.x > defender.position.x

                            if defender.current_attack:
                                for hb in defender.current_attack.hitboxes:
                                    hb.damage *= 1.5
                                    hb.knockback_base *= 1.5

                            attacker.active_hitboxes.remove(hitbox)
                            break

                        if attacker.super_armor_active:

                            pass

                        if defender.super_armor_active:

                            defender.damage_percent += hitbox.damage
                            attacker.active_hitboxes.remove(hitbox)
                            break

                        angle_rad = np.radians(hitbox.angle)
                        if not attacker.facing_right:
                            angle_rad = np.pi - angle_rad

                        kb_magnitude = hitbox.knockback_base + (
                            defender.damage_percent * hitbox.knockback_scaling
                        )
                        knockback = Vector2(
                            np.cos(angle_rad) * kb_magnitude,
                            -np.sin(angle_rad) * kb_magnitude
                        )

                        contact_x = (hitbox_aabb.center.x + hurtbox_aabb.center.x) / 2
                        contact_y = (hitbox_aabb.center.y + hurtbox_aabb.center.y) / 2

                        defender.apply_knockback(knockback, hitbox.damage)

                        self.state.apply_hit_freeze(knockback.magnitude(), hitbox.damage)

                        self.state.register_hit(attacker.player_id, defender.player_id)

                        if self.on_hit:
                            self.on_hit(attacker, defender, hitbox, contact_x, contact_y,
                                       knockback.magnitude())

                        attacker.active_hitboxes.remove(hitbox)
                        break

    def _process_projectile_combat(self):
        """Process projectile collisions with fighters."""
        fighters = self.state.fighters

        for projectile in self.state.projectiles:
            if not projectile.active:
                continue

            proj_aabb = projectile.get_aabb()

            for fighter in fighters:

                if fighter.player_id == projectile.owner_id and not projectile.reflected:
                    continue
                if fighter.invincible_frames > 0:
                    continue

                hurtbox_aabb = fighter.get_hurtbox_aabb()

                if proj_aabb.intersects(hurtbox_aabb):

                    if fighter.state == FighterState.SHIELDING:
                        shield_damage = projectile.hitbox.damage * 1.5
                        fighter.shield_health -= shield_damage
                        fighter.shield_regen_delay = 90
                        projectile.active = False
                        break

                    if fighter.reflector_active:
                        reflect_x = projectile.position.x
                        reflect_y = projectile.position.y
                        projectile.reflect()
                        projectile.owner_id = fighter.player_id

                        if self.on_reflect:
                            self.on_reflect(projectile, fighter, reflect_x, reflect_y)
                        break

                    angle_rad = np.radians(projectile.hitbox.angle)
                    if projectile.velocity.x < 0:
                        angle_rad = np.pi - angle_rad

                    kb_magnitude = projectile.hitbox.knockback_base + (
                        fighter.damage_percent * projectile.hitbox.knockback_scaling
                    )
                    knockback = Vector2(
                        np.cos(angle_rad) * kb_magnitude,
                        -np.sin(angle_rad) * kb_magnitude
                    )

                    contact_x = projectile.position.x
                    contact_y = projectile.position.y

                    fighter.apply_knockback(knockback, projectile.hitbox.damage)

                    self.state.apply_hit_freeze(knockback.magnitude(), projectile.hitbox.damage)

                    self.state.register_hit(projectile.owner_id, fighter.player_id)

                    if self.on_projectile_hit:
                        self.on_projectile_hit(projectile, fighter, contact_x, contact_y,
                                              knockback.magnitude())

                    projectile.active = False
                    break

    def run(self, max_frames: int = 0):
        """Run the game loop."""
        self.running = True
        self.last_time = time.time()
        frames_run = 0

        while self.running and (max_frames == 0 or frames_run < max_frames):
            current_time = time.time()
            delta = current_time - self.last_time
            self.last_time = current_time
            self.accumulator += delta

            while self.accumulator >= self.frame_time:
                if not self.step():
                    self.running = False
                    break

                self.accumulator -= self.frame_time
                frames_run += 1

                if self.on_frame_update:
                    self.on_frame_update(self.state)

            if not self.headless and self.on_render:
                self.frames_since_render += 1
                if self.frames_since_render >= self.render_skip:
                    self.on_render(self.state)
                    self.frames_since_render = 0

        if self.on_match_end:
            self.on_match_end(self.state)

        return self.state

    def stop(self):
        """Stop the game loop."""
        self.running = False


def create_default_stats() -> List[FighterStats]:
    """Create default fighter stats for 2 players."""
    return [
        FighterStats(name="Player 1"),
        FighterStats(name="Player 2")
    ]


def create_game(stage_name: str = "battlefield",
                p1_character: Optional[str] = None,
                p2_character: Optional[str] = None,
                stock_count: int = 3,
                time_limit: int = 0) -> GameState:
    """Create a new game with optional character selection."""
    if stage_name.lower() == "final_destination":
        stage = Stage.create_final_destination()
    else:
        stage = Stage.create_basic()

    stats = []
    colors = []

    for i, char_name in enumerate([p1_character, p2_character]):
        if char_name:
            try:
                from characters import (
                    get_character_stats, get_character_color,
                    get_character_by_name
                )
                char_type = get_character_by_name(char_name)
                if char_type:
                    char_stats = get_character_stats(char_type)

                    fighter_stats = FighterStats(
                        name=char_stats.name,
                        walk_speed=char_stats.walk_speed,
                        run_speed=char_stats.run_speed,
                        air_speed=char_stats.air_speed,
                        jump_force=char_stats.jump_force,
                        double_jump_force=char_stats.double_jump_force,
                        weight=char_stats.weight,
                        fall_speed=char_stats.fall_speed,
                        fast_fall_speed=char_stats.fast_fall_speed,
                        width=char_stats.width,
                        height=char_stats.height,
                        character_type=char_type.name
                    )
                    stats.append(fighter_stats)
                    colors.append(get_character_color(char_type))
                else:
                    stats.append(FighterStats(name=f"Player {i + 1}"))
                    colors.append(None)
            except ImportError:
                stats.append(FighterStats(name=f"Player {i + 1}"))
                colors.append(None)
        else:
            stats.append(FighterStats(name=f"Player {i + 1}"))
            colors.append(None)

    game = GameState(stage, stats, colors, time_limit)

    for fighter in game.fighters:
        fighter.stocks = stock_count

    return game


def run_headless_match(game_state: GameState,
                       input_callback: Callable[[GameState, int], InputState],
                       max_frames: int = 10800) -> GameState:
    """Run a match in headless mode."""
    loop = GameLoop(game_state, headless=True)

    def frame_update(state: GameState):
        for fighter in state.fighters:
            fighter.input = input_callback(state, fighter.player_id)

    loop.on_frame_update = frame_update
    return loop.run(max_frames)


def get_observation(game_state: GameState, player_id: int) -> np.ndarray:
    """Get observation array for a player (for ML training)."""
    player = game_state.fighters[player_id]
    opponent = game_state.fighters[1 - player_id]

    px = player.position.x / CONFIG.screen_width
    py = player.position.y / CONFIG.screen_height
    ox = opponent.position.x / CONFIG.screen_width
    oy = opponent.position.y / CONFIG.screen_height

    pvx = player.velocity.x / 20.0
    pvy = player.velocity.y / 20.0
    ovx = opponent.velocity.x / 20.0
    ovy = opponent.velocity.y / 20.0

    p_dmg = player.damage_percent / 999.0
    o_dmg = opponent.damage_percent / 999.0

    p_stocks = player.stocks / CONFIG.stock_count
    o_stocks = opponent.stocks / CONFIG.stock_count

    state_vec = np.zeros(5)
    if player.state == FighterState.IDLE:
        state_vec[0] = 1
    elif player.state in (FighterState.WALKING, FighterState.RUNNING):
        state_vec[1] = 1
    elif player.state in (FighterState.JUMPING, FighterState.FALLING):
        state_vec[2] = 1
    elif player.state == FighterState.ATTACKING:
        state_vec[3] = 1
    elif player.state == FighterState.HITSTUN:
        state_vec[4] = 1

    facing = 1.0 if player.facing_right else -1.0
    o_facing = 1.0 if opponent.facing_right else -1.0

    grounded = 1.0 if player.grounded else 0.0
    o_grounded = 1.0 if opponent.grounded else 0.0

    obs = np.array([
        px, py, pvx, pvy,
        ox, oy, ovx, ovy,
        p_dmg, o_dmg,
        p_stocks, o_stocks,
        facing, o_facing,
        grounded, o_grounded,
        *state_vec
    ], dtype=np.float32)

    return obs


def get_action_from_index(action_idx: int) -> InputState:
    """Convert a discrete action index to InputState."""
    inp = InputState()

    if action_idx == 0:
        pass
    elif action_idx == 1:
        inp.left = True
    elif action_idx == 2:
        inp.right = True
    elif action_idx == 3:
        inp.up = True
        inp.jump = True
    elif action_idx == 4:
        inp.down = True
    elif action_idx == 5:
        inp.attack = True
    elif action_idx == 6:
        inp.left = True
        inp.attack = True
    elif action_idx == 7:
        inp.right = True
        inp.attack = True
    elif action_idx == 8:
        inp.up = True
        inp.attack = True
    elif action_idx == 9:
        inp.down = True
        inp.attack = True

    return inp

ACTION_SPACE_SIZE = 10
OBSERVATION_SIZE = 21

if __name__ == "__main__":

    print("Creating game...")
    game = create_game()
    print(f"Stage: {game.stage.name}")
    print(f"Fighters: {len(game.fighters)}")

    def random_input(state: GameState, player_id: int) -> InputState:
        inp = InputState()
        inp.right = np.random.random() > 0.5
        inp.attack = np.random.random() > 0.9
        inp.jump = np.random.random() > 0.95
        return inp

    final_state = run_headless_match(game, random_input, max_frames=300)
    print(f"Match ended at frame {final_state.frame}")
    print(f"P1 stocks: {final_state.fighters[0].stocks}, damage: {final_state.fighters[0].damage_percent:.1f}%")
    print(f"P2 stocks: {final_state.fighters[1].stocks}, damage: {final_state.fighters[1].damage_percent:.1f}%")
